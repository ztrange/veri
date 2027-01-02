"""setting.sh's entry point: the one reader of a project's veri.toml.

A run reads the file at its recorded branch base.
"""
if __name__ == "__main__": __import__("runpy").run_path(__import__("sys").path[0] + "/pycache_prefix.py")
import json
import os
import re
import sys
import tomllib

import entry

FILE = "veri.toml"
COMMANDS = "commands"
USAGE = "usage: setting.sh <table>.<key> [repo-root]"


def held_at(root, commit, path):
    """The bytes <commit> holds at <path>, a symlink read through to the file it points to: one leading outside the
    tree to the file on disk, None when a symlink leads to no file."""
    import git

    shown = git.git("cat-file", "--batch", "--follow-symlinks", cwd=root, capture_output=True, check=True,
                    input=os.fsencode(commit) + b":" + os.fsencode(path) + b"\n")
    header, _, body = shown.stdout.partition(b"\n")
    if header.startswith(b"dangling "):
        return None
    if header.startswith(b"symlink "):
        target = os.path.join(root, os.fsdecode(body[:-1]))
        if not os.path.isfile(target):
            return None
        with open(target, "rb") as source:
            body = source.read()
    return body


def names_commit(root, commit):
    import git

    return git.ok("rev-parse", "--verify", "--quiet", commit + "^{commit}", cwd=root)


def held_at_base(root, path):
    """<path>'s bytes at the recorded branch base when <root> is a run's worktree holding a record, else None."""
    run = re.fullmatch(r"(.*)/\.tdd/wt/(\d+)", os.path.abspath(root))
    if not run or not os.path.exists(os.path.join(root, ".git")):
        return None
    import run_dir
    import run_pins

    try:
        base = run_pins.branch_base(run[2], run[1])
    except FileNotFoundError:
        return None
    if not names_commit(root, base):
        raise ValueError("%s names no commit git can resolve"
                         % run_dir.issue_file(run[1], run[2], run_pins.BRANCH_BASE))
    return held_at(root, base, path) or b""


def value_of(root, table, key):
    try:
        with open(os.path.join(root, FILE), "rb") as source:
            text = source.read()
    except FileNotFoundError:
        return None
    return value_in(text, table, key)


def value_in(text, table, key):
    section = tomllib.loads(text.decode()).get(table)
    return section.get(key) if isinstance(section, dict) else None


def main(argv):
    name = argv[0].split(".") if len(argv) in (1, 2) else []
    if len(name) != 2 or not all(name):
        return entry.refuse(usage=USAGE)
    table, key = name
    root = argv[1] if len(argv) > 1 else "."
    try:
        text = held_at_base(root, FILE)
        value = value_of(root, table, key) if text is None else value_in(text, table, key)
    except (tomllib.TOMLDecodeError, UnicodeDecodeError) as exc:
        return entry.refuse(f"{FILE}: {exc}")
    if value is None:
        return 3
    print(value if isinstance(value, str) else json.dumps(value))
    return 0


if __name__ == "__main__":
    entry.run(main, sys.argv[1:])
