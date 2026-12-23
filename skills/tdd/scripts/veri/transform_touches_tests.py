"""transform-touches-tests.sh's range check, run in-process."""
if __name__ == "__main__": __import__("runpy").run_path(__import__("sys").path[0] + "/pycache_prefix.py")
import os
import re
import subprocess
import sys

import entry
import git
from case_reader import is_test_path
from refactor_touched import named_files

USAGE = "usage: transform-touches-tests.sh <base-sha> [<bound>] [--touched <list>] [--candidate <candidate>]"
TOUCHED_FLAG = "--touched"
CANDIDATE_FLAG = "--candidate"


def changed_paths(base):
    log = subprocess.run(["git", "log", "--format=", "--name-only", "--no-renames", f"{base}..HEAD"],
                         stdout=subprocess.PIPE)
    if log.returncode != 0:
        return None
    return log.stdout.split(b"\n")


def sorted_names(lines):
    matched = b"".join(line + b"\n" for line in lines)
    return subprocess.run(["sort", "-u"], input=matched, stdout=subprocess.PIPE).stdout.rstrip(b"\n").decode()


def split_files(argv, base, paths):
    """The paths new since `base` that a Large Module candidate may add beside a file it names."""
    if CANDIDATE_FLAG not in argv:
        return set()
    candidate = argv[argv.index(CANDIDATE_FLAG) + 1]
    if "Large Module" not in candidate:
        return set()

    def place(path):
        return os.path.dirname(path), os.path.splitext(path)[1]

    at_base = set(git.out("ls-tree", "-r", "--full-tree", "--name-only", "-z", base).split("\0"))
    unpunctuated = re.sub(r"\.+(?![\w./-])", "", candidate)
    places = {place(p.encode()) for p in named_files(unpunctuated, at_base)}
    return {p for p in paths if p.decode(errors="surrogateescape") not in at_base and place(p) in places}


def check_touched(argv, paths):
    value_at = argv.index(TOUCHED_FLAG) + 1
    if value_at >= len(argv):
        return entry.refuse(usage=USAGE)
    raw = argv[value_at]
    if not raw:
        return entry.refuse("transform-touches-tests.sh: --touched list is empty", usage=USAGE)
    touched_list = set(raw.encode().split(b","))
    if b"" in touched_list:
        return entry.refuse("transform-touches-tests.sh: --touched list has an empty entry", usage=USAGE)
    if not touched_list & set(paths):
        print("transform changed no file the issue touched")
        return 1
    return 0


def main(argv):
    base = argv[0] if argv else ""
    if not base or argv[-1] == CANDIDATE_FLAG:
        return entry.refuse(usage=USAGE)
    check = subprocess.run(["git", "rev-parse", "--verify", "--quiet", f"{base}^{{commit}}"],
                           stdout=subprocess.DEVNULL)
    if check.returncode != 0:
        return entry.refuse(f"transform-touches-tests.sh: base-sha does not resolve to a commit: {base}", usage=USAGE)
    paths = changed_paths(base)
    if paths is None:
        return 2
    touched = sorted_names(line for line in paths if is_test_path(line))
    if touched:
        print(f"transform changed a test file: {touched}")
        return 1
    given = len(argv) > 1 and argv[1] not in ("", TOUCHED_FLAG, CANDIDATE_FLAG)
    bound = set(argv[1].encode().split(b",")) if given else None
    if bound is not None:
        bound |= split_files(argv, base, paths)
        refactor_owed = re.compile(rb"\.tdd/issue-[0-9]+-refactor-owed\.md")
        outside = sorted_names(line for line in paths
                               if line and line not in bound and not refactor_owed.fullmatch(line))
        if outside:
            print(f"transform changed a file outside its bound: {outside}")
            return 1
    if TOUCHED_FLAG in argv:
        return check_touched(argv, paths)
    return 0


if __name__ == "__main__":
    entry.run(main, sys.argv[1:])
