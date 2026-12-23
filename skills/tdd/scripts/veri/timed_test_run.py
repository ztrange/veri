"""timed-test-run.sh's command run, its report in place of the raw output and its one test-run event, run in-process.

The report is a declared quiet command's own output, a foreign tree's changed run's last TAIL lines, else the bounded
report."""
if __name__ == "__main__": __import__("runpy").run_path(__import__("sys").path[0] + "/pycache_prefix.py")
import os
import re
import subprocess
import sys
import time
from typing import NamedTuple

import affected_suites
import ceiling
import entry
import event
import green_record
import run_line
import tunables

TIERS = ("fast", "changed", "all", "target")
USAGE = "usage: timed-test-run.sh <tier> <suites> <cmd> [args …]\n"
CASES = 10
TAIL = 20
WIDTH = 300
SUMMARY = re.compile(r"^=* ?(.*\d+ (?:passed|failed|errors?)\b.*) in [0-9.]+s\b.*$")


class Finished(NamedTuple):
    tier: str
    code: int
    seconds: int
    output: bytes
    path: str


class Run(NamedTuple):
    suites: str
    sha: str | None
    printed: str
    code: int
    seconds: int
    ended: int


def report(finished):
    """The bounded report that stands in for the output: one counts line, the first CASES failing cases, the cut, the
    path."""
    lines = finished.output.decode(errors="replace").splitlines()
    summaries = [match.group(1) for match in map(SUMMARY.match, lines) if match]
    if summaries:
        found = dict((word.rstrip("s"), number) for number, word in re.findall(r"(\d+) (passed|failed|errors?)\b",
                                                                                summaries[-1]))
        counts = ", ".join(f"{found.get(word, '0')} {word}" for word in ("passed", "failed", "error"))
    else:
        counts = "counts not found"
    failing = [line[:WIDTH] for line in lines if line.startswith(("FAILED ", "ERROR "))]
    text = [f"timed-test-run.sh: tier {finished.tier}, exit {finished.code}, {finished.seconds}s, {counts}",
            *failing[:CASES]]
    if len(failing) > CASES:
        text.append(f"\u2026 {len(failing) - CASES} more failing cases cut")
    return "\n".join(text + [f"full output: {os.path.abspath(finished.path)}"]) + "\n"


def tail(finished):
    """A foreign tree's changed run: one header line, at most the output's last TAIL lines, the path."""
    lines = finished.output.decode(errors="replace").splitlines()[-TAIL:]
    text = [f"timed-test-run.sh: tier {finished.tier}, exit {finished.code}, {finished.seconds}s", *lines]
    return "\n".join(text + [f"full output: {os.path.abspath(finished.path)}"]) + "\n"


def run(command, log):
    """Runs the command with its output into the open log; its status, 127 when it is missing, 126 when not executable,
    128 + n when signal n killed it."""
    try:
        code = subprocess.call(command, stdout=log, stderr=subprocess.STDOUT)
    except FileNotFoundError:
        return 127
    except PermissionError:
        return 126
    return 128 - code if code < 0 else code


def reuse(tier, suites, sha, text):
    """Prints a recorded green run's text and the reuse line and writes its test-run event, running nothing; exit 0."""
    sys.stdout.buffer.write(text.encode(errors="surrogateescape"))
    sys.stdout.write(f"timed-test-run.sh: reused the green run recorded for tree {sha}\n")
    sys.stdout.flush()
    place = event.RunPlace("", event.context(tunables.environment()))
    event.mark_at(place, "test-run", [f"tier={tier}", f"suites={suites}", "seconds=0", "status=0", "reused=1"])
    return 0


def refusal(argv):
    """The exit code of the first argument refusal, which it prints; None when the arguments are accepted."""
    if len(argv) < 3 or not argv[0] or not argv[2]:
        return entry.refuse(usage=USAGE)
    tier, suites, command = argv[0], argv[1], argv[2:]
    if tier not in TIERS:
        return entry.refuse(f"timed-test-run.sh: tier {tier!r} is not one of {', '.join(TIERS)}")
    if tier == "changed" and command[:2] == ["make", "test"] and not any(a.startswith("TESTS=") for a in command[2:]):
        return entry.refuse("timed-test-run.sh: changed tier refuses 'make test' naming no TESTS= suites")
    if tier == "changed":
        listed, paths = affected_suites.listing("HEAD")
        if listed not in (0, 3):
            return entry.refuse(f"timed-test-run.sh: affected-suites.sh exited {listed}")
        missing = [path for path in paths if path not in suites.split()]
        if missing:
            return entry.refuse("timed-test-run.sh: suites omit the affected suites: " + " ".join(missing))
    return None


def leaf_text(top, command, tier, code, seconds, path):
    """The text the leaf is shown for the run whose output is saved at path."""
    quiet = run_line.quiet_prefix(top or ".")
    with open(path, "rb") as log:
        if quiet and command[:len(quiet)] == quiet:
            printed = log.read().decode(errors="surrogateescape")
            if code == 2:
                printed += "timed-test-run.sh: the quiet test command broke the run (exit 2): no test answer\n"
            return printed
        render = tail if tier == "changed" and not run_line.own_tree(top or ".") else report
        return render(Finished(tier, code, seconds, log.read(), path))


def record_run(top, key, run):
    """Records a green run for reuse and writes its test-run event, and a test-stretch event when it ran long."""
    tier = key.tier
    if run.code == 0 and run.sha:
        after = green_record.tree(top)
        if after and (after == run.sha or green_record.only_adds(top, run.sha, after)):
            try:
                green_record.write(top, key, after, run.printed, run.sha)
            except OSError as error:
                sys.stderr.write(f"timed-test-run.sh: green record not kept: {error}\n")
    place = event.RunPlace("", event.context(tunables.environment()))
    event.mark_at(place, "test-run",
                  [f"tier={tier}", f"suites={run.suites}", f"seconds={run.seconds}", f"status={run.code}"], run.ended)
    if tier in ("fast", "all"):
        idle = ceiling.read_idle(tier)
        if idle is not None and run.seconds > 2 * idle:
            event.mark_at(place, "test-stretch", [f"tier={tier}", f"seconds={run.seconds}", f"idle={idle}"], run.ended)


def main(argv):
    refused = refusal(argv)
    if refused is not None:
        return refused
    tier, suites, command = argv[0], argv[1], argv[2:]
    top = event.toplevel()
    sha = green_record.tree(top) if top else None
    key = green_record.RunKey(tier, command, green_record.lock(top) if top else None)
    if top:
        text = green_record.find(top, key, sha) if sha else None
        if text is not None:
            return reuse(tier, suites, sha, text)
    started = int(time.time())
    runs = os.path.join(top, ".tdd", "test-runs")
    os.makedirs(runs, exist_ok=True)
    path = os.path.join(runs, f"{started}-{tier}-{os.getpid()}.log")
    with open(path, "wb") as log:
        code = run(command, log)
    ended = int(time.time())
    printed = leaf_text(top, command, tier, code, ended - started, path)
    sys.stdout.buffer.write(printed.encode(errors="surrogateescape"))
    sys.stdout.flush()
    record_run(top, key, Run(suites, sha, printed, code, ended - started, ended))
    return code


if __name__ == "__main__":
    entry.run(main, sys.argv[1:])
