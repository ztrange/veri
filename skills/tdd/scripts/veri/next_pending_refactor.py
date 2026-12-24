"""next-pending-refactor.sh's computation, run in-process."""
if __name__ == "__main__": __import__("runpy").run_path(__import__("sys").path[0] + "/pycache_prefix.py")
import sys

import entry
from ledger import ledger_steps, read_ledger_stdin


def refactor_pending(record):
    return record.state == "done" and record.pending == "1"


USAGE = "usage: next-pending-refactor.sh (the ledger on stdin)"


def main(argv):
    refused = entry.no_arguments(argv, USAGE)
    if refused is not None:
        return refused
    text = read_ledger_stdin()
    if text is None:
        return 2
    for record in ledger_steps(text):
        if refactor_pending(record):
            sys.stdout.buffer.write((record.text + "\n").encode(errors="surrogateescape"))
            return 0
    return 3



if __name__ == "__main__":
    entry.run(main, sys.argv[1:])
