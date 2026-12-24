"""restore-production.sh's restore, run in-process."""
if __name__ == "__main__": __import__("runpy").run_path(__import__("sys").path[0] + "/pycache_prefix.py")
import functools
import os
import sys

import entry
import git
import pinned_scripts
import tests_frozen

USAGE = "usage: restore-production.sh <test-path>..."


refuse = functools.partial(entry.refuse, prefix="restore-production.sh: ")


def spared_tests():
    """Every changed or untracked path veri classifies as a test, and the wholly untracked directory holding it.

    git clean removes a wholly untracked directory as one unit, so excluding a file inside it is not enough.
    """
    listed = git.git("ls-files", "-z", capture_output=True, text=True)
    if listed.returncode:
        raise OSError("git ls-files failed: " + " ".join(listed.stderr.split()))
    names = tests_frozen.differing_tests()  # raises OSError when git cannot list them
    tracked = listed.stdout.split("\0")
    tracked_dirs = {parent for name in tracked for parent in _parents(name)}
    spared = set(names)
    for name in names:
        fresh = [parent for parent in _parents(name) if parent not in tracked_dirs]
        if fresh:
            spared.add(fresh[-1])
    return sorted(spared)


def _parents(name):
    parents = []
    while os.path.dirname(name):
        name = os.path.dirname(name)
        parents.append(name)
    return parents


def main(argv):
    if not argv:
        print(USAGE, file=sys.stderr)
        return 2
    for path in argv:
        if "::" in path:
            return refuse(f"{path}: a pytest node id, not a path")
        if path.startswith(":"):
            return refuse(f"{path}: a pathspec magic prefix, not a path")
    if git.git("rev-parse", "--show-prefix", capture_output=True, text=True).stdout.strip():
        return refuse("run it from the worktree root")
    keep = [f":(exclude,literal){path}" for path in argv]
    keep += [":(exclude,glob).tdd/issue-*.md", ":(exclude,glob)**/GRADED"]
    try:
        keep += [f":(exclude,literal){path}" for path in spared_tests()]
    except OSError as error:
        return refuse(f"{error}; nothing was touched")
    listing = ["diff-index", "-z", "--name-only", "--diff-filter=a", "HEAD", "--", ".", *keep]
    reverted = git.git(*listing, capture_output=True, text=True)
    for args in (["checkout", "HEAD", "--", ".", *keep], ["clean", "-fq", "--", ".", *keep]):
        done = git.git(*args, capture_output=True, text=True)
        if done.returncode:
            message = done.stderr.strip()
            if args[0] == "clean":
                message += "\nrestore-production.sh: partial restore: production reverted, untracked files not removed"
            return refuse(message)
    for path in reverted.stdout.split("\0")[:-1]:
        pinned_scripts.hand_to_leaf_user(path)
    return 0


if __name__ == "__main__":
    entry.run(main, sys.argv[1:])
