"""discard-passing.sh: put each changed test file back as HEAD holds it."""
if __name__ == "__main__": __import__("runpy").run_path(__import__("sys").path[0] + "/pycache_prefix.py")
import sys

import case_history
import entry
import git

USAGE = "usage: discard-passing.sh <n>"


def main(argv):
    if len(argv) != 1 or not argv[0].isdigit():
        return entry.refuse(usage=USAGE)
    for name in case_history.changed_test_files():
        if git.ok("cat-file", "-e", "HEAD:" + name):
            git.out("checkout", "HEAD", name)
        else:
            git.out("reset", name)
            git.out("clean", "-fq", name)
    return 0


if __name__ == "__main__":
    entry.run(main, sys.argv[1:])
