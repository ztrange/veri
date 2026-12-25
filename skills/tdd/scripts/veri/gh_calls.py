"""gh-calls.sh's work, run in-process."""
if __name__ == "__main__": __import__("runpy").run_path(__import__("sys").path[0] + "/pycache_prefix.py")
import re
import sys

import entry

USAGE = "usage: gh-calls.sh [--minutes <n>]"


def main(argv):
    if argv and not (len(argv) == 2 and argv[0] == "--minutes" and re.fullmatch("[0-9]*[1-9][0-9]*", argv[1])):
        return entry.refuse(usage=USAGE)
    return 0


if __name__ == "__main__":
    entry.run(main, sys.argv[1:])
