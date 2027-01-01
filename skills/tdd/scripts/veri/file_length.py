"""file-length.sh's entry point, run in-process."""
if __name__ == "__main__": __import__("runpy").run_path(__import__("sys").path[0] + "/pycache_prefix.py")
import os
import re
import sys

import codebase_health
import detect_test_command
import entry
import git

USAGE = "usage: file-length.sh <base>"


def main(argv):
    if len(argv) != 1:
        return entry.refuse(usage=USAGE)
    found = 0
    claude_md = detect_test_command.CLAUDE_MD
    declared = detect_test_command.declared_in(claude_md, b"veri: file length:") if os.path.isfile(claude_md) else None
    if detect_test_command.declares(claude_md, rb"^veri: file length:$"):
        return entry.refuse("file-length.sh: not a file length line: veri: file length:")
    code_limit, test_limit = 300, 500
    if declared:
        form = re.fullmatch(rb"new (\d+)/(\d+), existing \d+/\d+", declared)
        if not form:
            return entry.refuse(b"file-length.sh: not a file length line: veri: file length: " + declared)
        code_limit, test_limit = map(int, form.groups())
    for name in git.out("diff", "--name-only", "-z", "--find-renames", "--diff-filter=A", argv[0]).split("\0"):
        if not name.endswith(codebase_health.SOURCE_SUFFIXES) or os.path.islink(name):
            continue
        if git.out("check-attr", "-z", "linguist-generated", name).split("\0")[2] in ("set", "true"):
            continue
        limit = test_limit if codebase_health.is_test_file(name) else code_limit
        length = codebase_health.line_count(name)
        if length > limit:
            print(name, length, limit)
            found = 1
    return found


if __name__ == "__main__":
    entry.run(main, sys.argv[1:])
