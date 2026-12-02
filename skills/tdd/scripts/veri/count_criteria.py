"""count-criteria.sh's count of a body's acceptance criteria, run in-process."""
if __name__ == "__main__": __import__("runpy").run_path(__import__("sys").path[0] + "/pycache_prefix.py")
import sys

import entry
import issue_body

USAGE = "usage: count-criteria.sh <body-file>"
MAX_CRITERIA = 4


def main(argv):
    if len(argv) != 1:
        return entry.refuse(usage=USAGE)
    with open(argv[0]) as f:
        count = len(issue_body.criteria(f.read()))
    print(count)
    return 0 if count <= MAX_CRITERIA else 1


if __name__ == "__main__":
    entry.run(main, sys.argv[1:])
