"""replacement-proof.sh's proof of a replacement group, run in-process."""
if __name__ == "__main__": __import__("runpy").run_path(__import__("sys").path[0] + "/pycache_prefix.py")
import sys

import entry

USAGE = "usage: replacement-proof.sh <n>"


def main(argv):
    if len(argv) != 1:
        return entry.refuse(usage=USAGE)
    return entry.refuse("replacement-proof.sh: no group is ready to prove")


if __name__ == "__main__":
    entry.run(main, sys.argv[1:])
