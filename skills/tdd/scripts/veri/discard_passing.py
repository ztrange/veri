"""discard-passing.sh's arguments, checked in-process."""
if __name__ == "__main__": __import__("runpy").run_path(__import__("sys").path[0] + "/pycache_prefix.py")
import sys

import entry

USAGE = "usage: discard-passing.sh <n>"


def main(argv):
    if len(argv) != 1 or not argv[0].isdigit():
        return entry.refuse(usage=USAGE)
    return 0


if __name__ == "__main__":
    entry.run(main, sys.argv[1:])
