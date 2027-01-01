"""file-length.sh's entry point, run in-process."""
if __name__ == "__main__": __import__("runpy").run_path(__import__("sys").path[0] + "/pycache_prefix.py")
import io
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
    marker = b"veri: file length:"
    refusal = b"file-length.sh: not a file length line: " + marker
    claude_md = detect_test_command.CLAUDE_MD
    declared = detect_test_command.declared_in(claude_md, marker) if os.path.isfile(claude_md) else None
    if detect_test_command.declares(claude_md, rb"^" + marker + rb"\s*(``)?\s*$"):
        return entry.refuse(refusal)
    code_limit, test_limit = 300, 500
    if declared:
        form = re.fullmatch(rb"new (\d+)/(\d+), existing \d+/\d+", declared)
        if not form:
            return entry.refuse(refusal + b" " + declared)
        code_limit, test_limit = map(int, form.groups())
    for status in ("A", "M"):
        for name in git.out("diff", "--name-only", "-z", "--find-renames", "--diff-filter=" + status,
                            argv[0]).split("\0"):
            if not name.endswith(codebase_health.SOURCE_SUFFIXES) or os.path.islink(name):
                continue
            if git.out("check-attr", "-z", "linguist-generated", name).split("\0")[2] in ("set", "true"):
                continue
            test = codebase_health.is_test_file(name)
            length = codebase_health.line_count(name)
            if status == "A":
                limit = reach = test_limit if test else code_limit
                tail = ()
            else:
                before = git.git("cat-file", "blob", argv[0] + ":" + name, capture_output=True, check=True).stdout
                with open(name, "rb") as source:
                    if source.read() == before:
                        continue
                limit, cut = (1000, 200) if test else (400, 100)
                reach = max(limit, len(io.BytesIO(before).readlines()) - cut)
                tail = ("reach", reach)
            if length > reach:
                print(name, length, limit, *tail)
                found = 1
    return found

if __name__ == "__main__":
    entry.run(main, sys.argv[1:])
