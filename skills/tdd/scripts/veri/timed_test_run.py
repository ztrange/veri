"""timed-test-run.sh's command run, its report in place of the raw output and its one test-run event, run in-process.

The report is a declared quiet command's own output, a foreign tree's changed run's last TAIL lines, else the bounded
report."""
if __name__ == "__main__": __import__("runpy").run_path(__import__("sys").path[0] + "/pycache_prefix.py")
import os
import re
import subprocess
import sys
import time

import affected_suites
import ceiling
import entry
import event
import green_record
import red_half
import run_line
import tunables

TIERS = ("fast", "changed", "all", "target")
USAGE = "usage: timed-test-run.sh <tier> <suites> <cmd> [args …]\n"
CASES = 10
TAIL = 20
WIDTH = 300
SUMMARY = re.compile(r"^=* ?(.*\d+ (?:passed|failed|errors?)\b.*) in [0-9.]+s\b.*$")


def report(tier, code, seconds, output, path):
    """The bounded report that stands in for the output: one counts line, the first CASES failing cases, the cut, the
    path."""
    lines = output.decode(errors="replace").splitlines()
    summaries = [match.group(1) for match in map(SUMMARY.match, lines) if match]
    if summaries:
        found = dict((word.rstrip("s"), number) for number, word in re.findall(r"(\d+) (passed|failed|errors?)\b",
                                                                                summaries[-1]))
        counts = ", ".join(f"{found.get(word, '0')} {word}" for word in ("passed", "failed", "error"))
    else:
        counts = "counts not found"
    failing = [line[:WIDTH] for line in lines if line.startswith(("FAILED ", "ERROR "))]
    text = [f"timed-test-run.sh: tier {tier}, exit {code}, {seconds}s, {counts}", *failing[:CASES]]
    if len(failing) > CASES:
        text.append(f"\u2026 {len(failing) - CASES} more failing cases cut")
    return "\n".join(text + [f"full output: {os.path.abspath(path)}"]) + "\n"


def tail(tier, code, seconds, output, path):
    """A foreign tree's changed run: one header line, at most the output's last TAIL lines, the path."""
    lines = output.decode(errors="replace").splitlines()[-TAIL:]
    text = [f"timed-test-run.sh: tier {tier}, exit {code}, {seconds}s", *lines]
    return "\n".join(text + [f"full output: {os.path.abspath(path)}"]) + "\n"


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
    event.mark("", event.context(tunables.environment()), "test-run", [f"tier={tier}", f"suites={suites}",
                                                           "seconds=0", "status=0", "reused=1"])
    return 0


def step_base():
    """The step's range base: the start red-half.sh recorded for VERI_ISSUE's VERI_STEP, so a committed step's change
    is still listed (#4928); HEAD, the working tree's own change, when none is recorded for that step."""
    env = tunables.environment()
    issue, step = env.get("VERI_ISSUE", ""), env.get("VERI_STEP", "")
    top = event.toplevel()
    return (issue and step and top and red_half.step_start(top, issue, step)) or "HEAD"


def main(argv):
    if len(argv) < 3 or not argv[0] or not argv[2]:
        return entry.refuse(usage=USAGE)
    tier, suites, command = argv[0], argv[1], argv[2:]
    if tier not in TIERS:
        return entry.refuse(f"timed-test-run.sh: tier {tier!r} is not one of {', '.join(TIERS)}")
    if tier == "changed" and command[:2] == ["make", "test"] and not any(a.startswith("TESTS=") for a in command[2:]):
        return entry.refuse("timed-test-run.sh: changed tier refuses 'make test' naming no TESTS= suites")
    if tier == "changed":
        listed, paths = affected_suites.listing(step_base())
        if listed not in (0, 3):
            return entry.refuse(f"timed-test-run.sh: affected-suites.sh exited {listed}")
        missing = [path for path in paths if path not in suites.split()]
        if missing:
            return entry.refuse("timed-test-run.sh: suites omit the affected suites: " + " ".join(missing))
    top = event.toplevel()
    sha = lock = None
    if top:
        sha, lock = green_record.tree(top), green_record.lock(top)
        text = green_record.find(top, tier, command, sha, lock) if sha else None
        if text is not None:
            return reuse(tier, suites, sha, text)
    started = int(time.time())
    runs = os.path.join(top, ".tdd", "test-runs")
    os.makedirs(runs, exist_ok=True)
    path = os.path.join(runs, f"{started}-{tier}-{os.getpid()}.log")
    with open(path, "wb") as log:
        code = run(command, log)
    ended = int(time.time())
    quiet = run_line.quiet_prefix(top or ".")
    with open(path, "rb") as log:
        if quiet and command[:len(quiet)] == quiet:
            printed = log.read().decode(errors="surrogateescape")
            if code == 2:
                printed += "timed-test-run.sh: the quiet test command broke the run (exit 2): no test answer\n"
        elif tier == "changed" and not run_line.own_tree(top or "."):
            printed = tail(tier, code, ended - started, log.read(), path)
        else:
            printed = report(tier, code, ended - started, log.read(), path)
    sys.stdout.buffer.write(printed.encode(errors="surrogateescape"))
    sys.stdout.flush()
    if code == 0 and sha and green_record.tree(top) == sha:
        green_record.write(top, tier, command, sha, lock, printed)
    event.mark("", event.context(tunables.environment()), "test-run", [f"tier={tier}", f"suites={suites}",
                                                           f"seconds={ended - started}", f"status={code}"], ended)
    if tier in ("fast", "all"):
        idle = ceiling.read_idle(tier)
        if idle is not None and ended - started > 2 * idle:
            event.mark("", event.context(tunables.environment()), "test-stretch",
                       [f"tier={tier}", f"seconds={ended - started}", f"idle={idle}"], ended)
    return code


if __name__ == "__main__":
    import entry
    entry.run(main, sys.argv[1:])
