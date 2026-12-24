"""next-unchecked.sh's computation, run in-process."""
if __name__ == "__main__": __import__("runpy").run_path(__import__("sys").path[0] + "/pycache_prefix.py")
import sys

import entry
from ledger import handed_out, print_first_step

USAGE = "usage: next-unchecked.sh (the ledger on stdin)"


def main(argv):
    refused = entry.no_arguments(argv, USAGE)
    if refused is not None:
        return refused
    return print_first_step(handed_out)


if __name__ == "__main__":
    entry.run(main, sys.argv[1:])
