"""next-pending-refactor.sh's computation, run in-process."""
if __name__ == "__main__": __import__("runpy").run_path(__import__("sys").path[0] + "/pycache_prefix.py")
import sys

import entry
from ledger import print_first_step


def refactor_pending(record):
    return record.state == "done" and record.pending == "1"


USAGE = "usage: next-pending-refactor.sh (the ledger on stdin)"


def main(argv):
    refused = entry.no_arguments(argv, USAGE)
    if refused is not None:
        return refused
    return print_first_step(refactor_pending)


if __name__ == "__main__":
    entry.run(main, sys.argv[1:])
