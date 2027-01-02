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

USAGE = "usage: file-length.sh --idle <days> | [--unrecorded] <base>"
NUL = "\0"
NUL_TERMINATED = "-z"
NAMES_ONLY = "--name-only"


def listed(base):
    diff = ("diff", NUL_TERMINATED, "--find-renames")
    for name in git.out(*diff, NAMES_ONLY, "--diff-filter=A", base).split(NUL):
        yield None, name
    fields = iter(git.out(*diff, "--name-status", "--diff-filter=MR", base).split(NUL))
    for status in filter(None, fields):
        old = next(fields)
        yield old, next(fields) if status.startswith("R") else old


def overrun(base, old, name, limits):
    code_limit, test_limit, old_code_limit, old_test_limit = limits
    test = codebase_health.is_test_file(name)
    length = codebase_health.line_count(name)
    if old is None:
        limit = reach = test_limit if test else code_limit
        tail = ()
    else:
        before = git.git("cat-file", "blob", base + ":" + old, capture_output=True, check=True).stdout
        with open(name, "rb") as source:
            if source.read() == before:
                return None
        limit, cut = (old_test_limit, 200) if test else (old_code_limit, 100)
        reach = max(limit, len(io.BytesIO(before).readlines()) - cut)
        tail = ("reach", reach)
    return (name, length, limit, *tail) if length > reach else None


def recorded(base):
    names = set()
    for _, record in listed(base):
        if re.fullmatch(r"\.tdd/issue-\d+-file-length", record):
            with open(record) as lines:
                names.update(line.split(" | ")[0] for line in lines)
    return names


def generated(name):
    return git.out("check-attr", NUL_TERMINATED, "linguist-generated", name).split(NUL)[2] in ("set", "true")


def declared_limits():
    marker = b"veri: file length:"
    refusal = b"file-length.sh: not a file length line: " + marker
    claude_md = detect_test_command.CLAUDE_MD
    declared = detect_test_command.declared_in(claude_md, marker) if os.path.isfile(claude_md) else None
    if detect_test_command.declares(claude_md, rb"^" + marker + rb"\s*(``)?\s*$"):
        return None, refusal
    limits = (300, 500, 400, 1000)
    if declared:
        form = re.fullmatch(rb"new (\d+)/(\d+), existing (\d+)/(\d+)", declared)
        if not form:
            return None, refusal + b" " + declared
        limits = tuple(map(int, form.groups()))
    return limits, None


def idle(days, head, code_limit, test_limit):
    since = f"--since={days}.days.ago"
    shallow = git.out("rev-parse", "--is-shallow-repository") == "true"
    if shallow and git.out("rev-list", "--max-parents=0", since, "HEAD"):
        return entry.refuse(f"file-length.sh: shallow clone: its history does not reach back {days} days")
    log = ("log", NUL_TERMINATED, NAMES_ONLY, "--format=", "--first-parent")
    changed = set(git.out(*log, since, head).split(NUL))
    over = []
    for name in git.out("ls-tree", "-r", NUL_TERMINATED, NAMES_ONLY, "HEAD").split(NUL):
        if name in changed or not name.endswith(codebase_health.SOURCE_SUFFIXES):
            continue
        blob = git.git("cat-file", "blob", f"{head}:{name}", capture_output=True, check=True).stdout
        length = len(io.BytesIO(blob).readlines())
        limit = test_limit if codebase_health.is_test_file(name) else code_limit
        if length > limit and not generated(name):
            over.append((length, name, limit))
    for length, name, limit in sorted(over, reverse=True):
        print(name, length, limit)
    return 1 if over else 0


def main(argv):
    idle_form = argv[:1] == ["--idle"]
    unrecorded = argv[:1] == ["--unrecorded"]
    if idle_form or unrecorded:
        del argv[0]
    if len(argv) != 1 or idle_form and not (argv[0].isdecimal() and int(argv[0])):
        return entry.refuse(usage=USAGE)
    default = git.required_default_branch() if idle_form else None
    limits, refusal = declared_limits()
    if refusal:
        return entry.refuse(refusal)
    if idle_form:
        return idle(argv[0], f"origin/{default}", *limits[2:])
    found = 0
    left_out = recorded(argv[0]) if unrecorded else set()
    for old, name in listed(argv[0]):
        if not name.endswith(codebase_health.SOURCE_SUFFIXES) or os.path.islink(name):
            continue
        if generated(name):
            continue
        over = overrun(argv[0], old, name, limits)
        if over and (old is None or name not in left_out):
            print(*over)
            found = 1
    return found

if __name__ == "__main__":
    entry.run(main, sys.argv[1:])
