"""gh-calls.sh's work, run in-process."""
if __name__ == "__main__": __import__("runpy").run_path(__import__("sys").path[0] + "/pycache_prefix.py")
import re
import sys
import time

import entry
import gh_call_log
import github
from status_snapshot import ISO_UTC

USAGE = "usage: gh-calls.sh [--minutes <n>]"


def main(argv):
    if argv and not (len(argv) == 2 and argv[0] == "--minutes" and re.fullmatch("[0-9]*[1-9][0-9]*", argv[1])):
        return entry.refuse(usage=USAGE)
    minutes = int(argv[1]) if argv else 60
    kinds, scripts = gh_call_log.counts_since(time.time() - minutes * 60)
    count = sum(kinds.values())
    if not count:
        entry.refuse("no calls noted in the last %d minutes" % minutes)
        return 3
    print("%d calls in the last %d minutes" % (count, minutes))
    for counts in (kinds, scripts):
        for name, calls in sorted(counts.items(), key=lambda item: (-item[1], item[0])):
            print("%d %s" % (calls, name))
    core = github.rate_limit_core()
    if core is None:
        print("the account's figure could not be read")
        return 0
    reset = time.strftime(ISO_UTC, time.gmtime(core["reset"]))
    print("used %d of %d, resets %s" % (core["used"], core["limit"], reset))
    return 0


if __name__ == "__main__":
    entry.run(main, sys.argv[1:])
