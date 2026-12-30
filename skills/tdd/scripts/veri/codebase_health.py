"""codebase-health.sh's measurement of a repository, run in-process."""
if __name__ == "__main__": __import__("runpy").run_path(__import__("sys").path[0] + "/pycache_prefix.py")
import sys

import entry

USAGE = "usage: codebase-health.sh"


def main(argv):
    return entry.no_arguments(argv, USAGE)


if __name__ == "__main__":
    entry.run(main, sys.argv[1:])
