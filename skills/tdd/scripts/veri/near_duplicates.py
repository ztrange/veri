"""near-duplicates.sh's pairs of an added block and an older copy of it, run in-process."""
if __name__ == "__main__": __import__("runpy").run_path(__import__("sys").path[0] + "/pycache_prefix.py")
import re
import sys

import entry
import git
import refactor_touched
from case_reader import is_test_path

USAGE = "usage: near-duplicates.sh <commit>"
MINIMUM = 3
IDENTIFIER = re.compile(r"[A-Za-z_][A-Za-z0-9_]*")
HUNK = re.compile(r"^@@ -\S+ \+(\d+)(?:,(\d+))? @@")


def file_at_head(path):
    """The text of <path> at HEAD, empty when HEAD does not hold it (the commit deleted it) or it is not text."""
    try:
        return git.out("show", f"HEAD:{path}")
    except (git.GitFailed, UnicodeDecodeError):
        return ""


def added_lines(rev):
    """{path: the HEAD line numbers the diff from <rev>^ to HEAD added, whitespace ignored}."""
    added = {}
    path = None
    try:
        diff = git.out("diff", "-w", "-U0", "--no-color", "--no-renames", f"{rev}^", "HEAD", errors="replace")
    except git.GitFailed:
        return added
    for line in diff.splitlines():
        if line.startswith("+++ "):
            path = line[len("+++ b/"):] if line.startswith("+++ b/") else None
        elif path is not None and (hunk := HUNK.match(line)):
            start = int(hunk[1])
            count = 1 if hunk[2] is None else int(hunk[2])
            added.setdefault(path, set()).update(range(start, start + count))
    return added


def counting_lines(text, added):
    """(HEAD line number, normalised text, added?) per line holding a letter or a digit."""
    return [(number, re.sub(r"\s", "", IDENTIFIER.sub("X", line)), number in added)
            for number, line in enumerate(text.splitlines(), 1) if re.search(r"[A-Za-z0-9]", line)]


def run_length(lines, i, others, j):
    """How many counting lines from lines[i] on are added and equal to those from others[j] on."""
    length = 0
    while (i + length < len(lines) and j + length < len(others) and lines[i + length][2]
           and lines[i + length][1] == others[j + length][1]):
        length += 1
    return length


def matches(path, lines, i, files):
    """The pair lines whose first block starts at lines[i] of <path>."""
    found = []
    text = lines[i][1]
    for other_path, others in files:
        for j, (_, other, _) in enumerate(others):
            if other != text or (other_path == path and j == i):
                continue
            if i and j and lines[i - 1][2] and lines[i - 1][1] == others[j - 1][1]:
                continue
            length = run_length(lines, i, others, j)
            if length < MINIMUM or (other_path == path and i < j + length and j < i + length):
                continue
            if len({entry_text for _, entry_text, _ in lines[i:i + length]}) == 1:
                continue
            found.append(f"{path}:{lines[i][0]}-{lines[i + length - 1][0]} "
                         f"{other_path}:{others[j][0]}-{others[j + length - 1][0]}")
    return found


def pairs(files):
    """The `<file>:<first>-<last> <file>:<first>-<last>` lines, over [(path, counting lines)] in touched order."""
    found = []
    for path, lines in files:
        for i, (_, _, is_added) in enumerate(lines):
            if is_added:
                found.extend(matches(path, lines, i, files))
    return found


def main(argv):
    if not argv or not argv[0]:
        return entry.refuse(usage=USAGE)
    rev = argv[0]
    if not git.ok("rev-parse", "--verify", "--quiet", f"{rev}^{{commit}}"):
        return entry.refuse(f"near-duplicates: cannot resolve commit '{rev}'", usage=USAGE)
    added = added_lines(rev)
    files = [(path, counting_lines(file_at_head(path), added.get(path, set())))
             for path in refactor_touched.touched_files([f"{rev}^", rev]) if not is_test_path(path)]
    found = pairs(files)
    for line in found:
        print(line)
    return 0 if found else 3


if __name__ == "__main__":
    entry.run(main, sys.argv[1:])
