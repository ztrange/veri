"""replan.sh's check, run in-process."""
if __name__ == "__main__": __import__("runpy").run_path(__import__("sys").path[0] + "/pycache_prefix.py")
import re
import sys

import entry
import event_log
import git
import run_dir
import tunables

USAGE = "usage: replan.sh left <n> | phased-base <n> <STEP>"


def git_stdout(*args):
    result = git.git(*args, capture_output=True, text=True)
    return result.stdout if result.returncode == 0 else None


def phased_base(n, step):
    if "⟦phases:" not in step:
        return entry.refuse(usage=USAGE)
    path = run_dir.ledger(".", n)
    log = git_stdout("log", "--format=%H", "--", path)
    if log is None:
        return 2
    for sha in log.split():
        shown = git_stdout("show", f"{sha}:{path}")
        if shown is None:
            return 2
        for line in shown.splitlines():
            if line.startswith("- [ ] " + step) and not re.search(r" ⟂ \S+ done", line):
                print(sha)
                return 0
    return entry.refuse(usage=USAGE)


def main(argv):
    if argv[:1] == ["phased-base"] and len(argv) == 3:
        return phased_base(argv[1], argv[2])
    if argv[:1] == ["left"]:
        for knob in ("VERI_REPLAN_BUDGET", "VERI_REPLAN_STEP_BUDGET"):
            if not tunables.parses(knob, tunables.get(knob)):
                return entry.refuse(f"{knob} must be a whole number >= 0")
        mine = [e for e in event_log.events(".", "replanned", "step-done") if [str(e.get("issue"))] == argv[1:]]
        replanned = [e for e in mine if e["event"] == "replanned"]
        last_done = max((i for i, e in enumerate(mine) if e["event"] == "step-done"), default=-1)
        this_step = [e for e in mine[last_done + 1:] if e["event"] == "replanned"]
        run_budget = int(tunables.get("VERI_REPLAN_BUDGET"))
        if len(replanned) < run_budget and len(this_step) < int(tunables.get("VERI_REPLAN_STEP_BUDGET")):
            return 0
        return 3
    return entry.refuse(usage=USAGE)


if __name__ == "__main__":
    entry.run(main, sys.argv[1:])
