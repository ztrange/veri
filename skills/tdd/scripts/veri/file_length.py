"""file-length.sh's entry point, run in-process."""
if __name__ == "__main__": __import__("runpy").run_path(__import__("sys").path[0] + "/pycache_prefix.py")
import os
import sys

import codebase_health
import entry
import git

USAGE = "usage: file-length.sh <base>"


def main(argv):
    if len(argv) != 1:
        return entry.refuse(usage=USAGE)
    found = 0
    for name in git.out("diff", "--name-only", "-z", "--find-renames", "--diff-filter=A", argv[0]).split("\0"):
        if not name.endswith(codebase_health.SOURCE_SUFFIXES) or os.path.islink(name):
            continue
        if git.out("check-attr", "-z", "linguist-generated", name).split("\0")[2] in ("set", "true"):
            continue
        limit = 500 if codebase_health.is_test_file(name) else 300
        length = codebase_health.line_count(name)
        if length > limit:
            print(name, length, limit)
            found = 1
    return found


if __name__ == "__main__":
    entry.run(main, sys.argv[1:])
