"""replan.sh's check, run in-process."""
if __name__ == "__main__": __import__("runpy").run_path(__import__("sys").path[0] + "/pycache_prefix.py")
import re
import subprocess
import sys

import entry
import event_log
import tunables

USAGE = "usage: replan.sh left <n> | phased-base <n> <STEP>"


def phased_base(n, step):
    if "⟦phases:" not in step:
        return entry.refuse(usage=USAGE)
    path = f".tdd/issue-{n}.md"
    log = subprocess.run(["git", "log", "--format=%H", "--", path], capture_output=True, text=True)
    if log.returncode != 0:
        return 2
    for sha in log.stdout.split():
        shown = subprocess.run(["git", "show", f"{sha}:{path}"], capture_output=True, text=True)
        if shown.returncode != 0:
            return 2
        for line in shown.stdout.splitlines():
            if line.startswith("- [ ] " + step) and not re.search(r" ⟂ \S+ done", line):
                print(sha)
                return 0
    return entry.refuse(usage=USAGE)


def main(argv):
    if argv[:1] == ["phased-base"] and len(argv) == 3:
        return phased_base(argv[1], argv[2])
    if argv[:1] == ["left"]:
        if not tunables.parses("VERI_REPLAN_BUDGET", tunables.get("VERI_REPLAN_BUDGET")):
            return entry.refuse("VERI_REPLAN_BUDGET must be a whole number >= 0")
        replanned = [e for e in event_log.events(".", "replanned") if [str(e.get("issue"))] == argv[1:]]
        if len(replanned) < int(tunables.get("VERI_REPLAN_BUDGET")):
            return 0
        return 3
    return entry.refuse(usage=USAGE)


if __name__ == "__main__":
    entry.run(main, sys.argv[1:])
