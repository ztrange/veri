"""replan.sh's check, run in-process."""
if __name__ == "__main__": __import__("runpy").run_path(__import__("sys").path[0] + "/pycache_prefix.py")
import sys

import entry
import event_log
import tunables

USAGE = "usage: replan.sh left <n>"


def main(argv):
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
