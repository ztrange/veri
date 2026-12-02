"""count-criteria.sh's count of a body's acceptance criteria, run in-process."""
if __name__ == "__main__": __import__("runpy").run_path(__import__("sys").path[0] + "/pycache_prefix.py")
import sys

import entry
import issue_body

USAGE = "usage: count-criteria.sh <body-file>"


def main(argv):
    if not argv:
        return entry.refuse(usage=USAGE)
    with open(argv[0]) as f:
        print(len(issue_body.criteria(f.read())))
    return 0


if __name__ == "__main__":
    entry.run(main, sys.argv[1:])
