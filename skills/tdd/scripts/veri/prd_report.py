"""report.sh's renderer, run in-process."""
if __name__ == "__main__": __import__("runpy").run_path(__import__("sys").path[0] + "/pycache_prefix.py")
import datetime
import fcntl
import json
import os
import re
import sys
import tempfile
from typing import NamedTuple

import issue_claims
import run_dir
import solvable_issues

USAGE = "usage: report.sh --report"
CACHE = ".tdd/report-cache.json"
OWED = "report-owed.json"


def _owed_path():
    """`<main working tree>/.tdd/report-owed.json`, whichever directory report.sh runs in."""
    return run_dir.main_file(run_dir.main_tree_from_files(), OWED)


def _utc(stamp):
    return datetime.datetime.strptime(stamp, "%Y-%m-%dT%H:%M:%SZ").replace(tzinfo=datetime.timezone.utc)


def _prd_number(title):
    match = re.match(r"PRD (\d+)", title)
    return match.group(1) if match else None


def _heads(opened):
    heads = {}
    for issue in opened:
        number = _prd_number(issue["title"])
        if number:
            known = heads.get(number)
            if known is None or issue["number"] < known["number"]:
                heads[number] = issue
    return heads


def _ordered_heads(opened):
    return sorted(_heads(opened).items(), key=lambda p: int(p[0]))


def _load(path):
    with open(path) as f:
        return json.load(f)


class _Malformed(Exception):
    """The stored owed file, or an entry of it, is not of the shape --store-owed writes."""


def _owed():
    """The stored answers, {} when no file is stored; _Malformed, naming the file, for one of another shape."""
    path = _owed_path()
    if not os.path.exists(path):
        return {}
    try:
        stored = _load(path)
    except (OSError, ValueError) as error:
        raise _Malformed("%s is unreadable or not JSON" % path) from error
    if not isinstance(stored, dict):
        raise _Malformed("%s is not a JSON object" % path)
    for prd, entry in stored.items():
        if not (isinstance(entry, dict) and isinstance(entry.get("updatedAt"), str)
                and ("answer" not in entry or _answer_shape(entry["answer"]))
                and isinstance(entry.get("computedAt", ""), str)):
            raise _Malformed("%s: the entry for PRD %s is malformed" % (path, prd))
    return stored


class _OwedPrd(NamedTuple):
    stored: dict
    nnn: str
    issue: dict


def _stale(prd):
    entry = prd.stored.get(prd.nnn, {})
    return "answer" not in entry or entry.get("updatedAt") != prd.issue["updatedAt"]


def _print_stale():
    snapshot = _load(CACHE)
    stored = _owed()
    opened = [o for o in snapshot["issues"] if o["state"] == "OPEN"]
    for nnn, issue in _ordered_heads(opened):
        if _stale(_OwedPrd(stored, nnn, issue)):
            print(nnn)
    return 0


def _answer(path):
    """The owed answer in <path>: a JSON object holding `count`, a whole number >= 0, and `sections`, a list of
    strings; None for anything else, an unreadable or unparseable file included."""
    try:
        answer = _load(path)
    except (OSError, ValueError):
        return None
    return answer if _answer_shape(answer) else None


def _answer_shape(answer):
    return (isinstance(answer, dict) and type(answer.get("count")) is int and answer["count"] >= 0
            and isinstance(answer.get("sections"), list) and all(isinstance(s, str) for s in answer["sections"]))


def _store_owed(prd, path):
    heads = _heads(_load(CACHE)["issues"])
    if prd not in heads:
        print("PRD %s is not in the snapshot" % prd, file=sys.stderr)
        return 2
    answer = _answer(path)
    if answer is None:
        print("%s: the answer must be a JSON object holding count, a whole number of 0 or more, and sections, "
              "a list of strings; nothing stored" % path, file=sys.stderr)
        return 2
    owed = _owed_path()
    os.makedirs(os.path.dirname(owed), exist_ok=True)
    # Read, modify and replace under one lock on a file beside it, never removed, so parallel stores all land.
    with open(owed + ".lock", "a") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX)
        return _replace_owed(owed, prd, heads[prd]["updatedAt"], answer)


def _replace_owed(owed, prd, updated, answer):
    stored = _owed()
    stored[prd] = {"updatedAt": updated, "answer": answer,
                   "computedAt": datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")}
    fd, temp = tempfile.mkstemp(dir=os.path.dirname(owed), prefix="report-owed.json.", suffix=".tmp")
    try:
        with os.fdopen(fd, "w") as f:
            json.dump(stored, f)
        os.replace(temp, owed)
    except OSError as error:
        os.unlink(temp)
        print("could not store %s: %s" % (owed, error), file=sys.stderr)
        return 2
    except BaseException:
        os.unlink(temp)
        raise
    return 0


def _is_child(other, nnn, issue):
    title = _prd_number(other["title"])
    return title == nnn or other["number"] in issue["links"] and not title


def _print_solved(snapshot, nnn, issue, now):
    children = [o for o in snapshot["issues"] if o["state"] == "CLOSED" and _is_child(o, nnn, issue)]
    week = now - datetime.timedelta(days=7)
    recent = [c for c in children if _utc(c["closedAt"]) >= week]
    print("solved: %d (%d in the last 7 days)" % (len(children), len(recent)))


def _print_left(nnn, issue, opened, open_children):
    open_numbers = {o["number"] for o in opened}
    solvable = 0
    for label in sorted({label_row["name"] for o in open_children for label_row in o["labels"]}):
        listed = solvable_issues.solvable(label)[1]
        solvable += sum(1 for o in open_children if o["number"] in listed)
    waiting = [(o["number"], b) for o in open_children
               for b in o["blockedBy"] if b in open_numbers]
    unheld = sum(1 for o in open_children
                 if not any(label_row["name"].split(":")[0] == "ready-for-agent" for label_row in o["labels"])
                 and not issue_claims.remote_issue_branch("tdd/%d" % o["number"]))
    print("left: solvable now %d, waiting %d on %s, held by no lane %d" % (
        solvable, len({n for n, _ in waiting}),
        ", ".join("#%d" % b for b in sorted({b for _, b in waiting})), unheld))


def _print_owed(prd):
    if _stale(prd):
        print("owed: stale")
    else:
        answer = prd.stored[prd.nnn]["answer"]
        print("owed: none" if not answer["count"] else "owed: %d (%s)" % (
            answer["count"], ", ".join(answer["sections"])))


def _lane_rates(closed):
    fast_rates = []
    slow_rates = []
    for lane in {o["lane"] for o in closed}:
        walls = sorted(o["wallSeconds"] for o in closed if o["lane"] == lane)
        fast_rates.append(86400 / walls[(len(walls) - 1) // 4])
        slow_rates.append(86400 / walls[-1 - (len(walls) - 1) // 4])
    return max(fast_rates), min(slow_rates)


def _print_eta(snapshot, opened, open_children, now):
    week = now - datetime.timedelta(days=7)
    lanes = {o["lane"] for o in open_children if o["lane"]}
    if not lanes:
        print("ETA: no lane: no ETA")
        return
    closed = [o for o in snapshot["issues"] if o["state"] == "CLOSED"
              and o["lane"] in lanes and _utc(o["closedAt"]) >= week]
    if len(closed) < 3:
        print("ETA: no rate yet")
        return
    fastest, slowest = _lane_rates(closed)
    by_number = {o["number"]: o for o in opened}

    def chain(number):
        return 1 + max([chain(b) for b in by_number[number]["blockedBy"] if b in by_number],
                       default=0)

    longest = max([len(open_children)] + [chain(o["number"]) for o in open_children])
    print("ETA: %.2f to %.2f days" % (len(open_children) / fastest, longest / slowest))


class _Report(NamedTuple):
    snapshot: dict
    opened: list
    stored: dict
    now: datetime.datetime


def _print_prd(report, nnn, issue):
    print("PRD %s (#%d) — %s" % (nnn, issue["number"], issue["title"]))
    _print_solved(report.snapshot, nnn, issue, report.now)
    open_children = [o for o in report.opened if _prd_number(o["title"]) == nnn]
    _print_left(nnn, issue, report.opened, open_children)
    _print_owed(_OwedPrd(report.stored, nnn, issue))
    eta_children = [o for o in report.opened if o is not issue and _is_child(o, nnn, issue)]
    _print_eta(report.snapshot, report.opened, eta_children, report.now)


def _print_report():
    if not os.path.exists(CACHE):
        print("no snapshot: %s is missing" % CACHE, file=sys.stderr)
        return 2
    snapshot = _load(CACHE)
    stored = _owed()
    now = datetime.datetime.now(datetime.timezone.utc)
    hours = int((now - _utc(snapshot["fetched_at"])).total_seconds() // 3600)
    print("snapshot age: %d hours" % hours)
    opened = [o for o in snapshot["issues"] if o["state"] == "OPEN"]
    report = _Report(snapshot, opened, stored, now)
    for nnn, issue in _ordered_heads(opened):
        _print_prd(report, nnn, issue)
    return 0


def main(argv):
    try:
        return _main(argv)
    except _Malformed as malformed:
        print(malformed, file=sys.stderr)
        return 2


def _main(argv):
    if argv == ["--stale"]:
        return _print_stale()
    if not argv:
        print("usage: report.sh --report | --stale | --store-owed <prd> <file>", file=sys.stderr)
        return 2
    if argv[0] == "--store-owed":
        return _store_owed(argv[1], argv[2])
    if argv == ["--report"]:
        return _print_report()
    print(USAGE, file=sys.stderr)
    return 2


if __name__ == "__main__":
    import entry
    entry.run(main, sys.argv[1:])
