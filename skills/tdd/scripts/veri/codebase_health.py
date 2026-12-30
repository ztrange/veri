"""codebase-health.sh's measurement of a repository, run in-process."""
if __name__ == "__main__": __import__("runpy").run_path(__import__("sys").path[0] + "/pycache_prefix.py")
import json
import sys

import entry
import git

USAGE = "usage: codebase-health.sh"


def main(argv):
    refused = entry.no_arguments(argv, USAGE)
    if refused is not None:
        return refused
    print(json.dumps({"commit": git.out("rev-parse", "HEAD")}))


if __name__ == "__main__":
    entry.run(main, sys.argv[1:])
