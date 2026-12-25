"""unwired.sh: the non-test files a range adds that no other non-test file names (PRD 032.6, WN1 to WN3)."""
if __name__ == "__main__": __import__("runpy").run_path(__import__("sys").path[0] + "/pycache_prefix.py")
import os
import re
import sys

import case_reader
import entry
import git
import stem_walk

USAGE = "usage: unwired.sh [--accepted <record>] <branch-base>"
NOT_CODE = frozenset((".md", ".txt", ".rst", ".yml", ".yaml", ".json", ".toml", ".ini", ".cfg", ".lock", ".csv"))
NOT_CODE_NAMES = frozenset(("GRADED",))
GO_SUFFIX = ".go"
GO_PACKAGE = re.compile(rb"^package\s+(\w+)", re.M)
GO_DECLARED = re.compile(rb"^(?:func\s+(?:\([^)]*\)\s*)?|(?:type|var|const)\s+)(\w+)", re.M)
GO_GROUP = re.compile(rb"^(?:type|var|const)\s*\((.*?)^\)", re.M | re.S)
GO_MODULE = re.compile(rb"^module\s+(\S+)", re.M)
GO_GROUPED = re.compile(rb"^[ \t]+(\w+)", re.M)


def code(path):
    """Whether <path> is code this gate checks: not a test file, not under `.tdd/` or `.github/`, and not of a prose,
    config or data extension nor a name in NOT_CODE_NAMES (`GRADED`), whatever its directory."""
    return (not path.startswith((".tdd/", ".github/")) and not case_reader.is_test_path(path)
            and os.path.splitext(path)[1] not in NOT_CODE and os.path.basename(path) not in NOT_CODE_NAMES)


def added(base):
    """The code paths <base>..HEAD adds."""
    listed = git.out("diff", "--diff-filter=A", "--name-only", "-z", base + "..HEAD")
    return [p for p in listed.split("\0") if p and code(p)]


def package_of(text):
    """The name the `package` clause of Go source <text> declares, or None without one."""
    found = GO_PACKAGE.search(text)
    return found and found.group(1)


def declared(text):
    """The names Go source <text> declares at the start of a line, and the leading name of each top-level line of a
    `type ( … )`, `var ( … )` or `const ( … )` block; the blank identifier `_` declares nothing."""
    grouped = [name for block in GO_GROUP.findall(text) for name in top_level(block)]
    return [s.decode() for s in GO_DECLARED.findall(text) + grouped if s != b"_"]


def top_level(block):
    """The leading name of each line of a declaration <block> outside any brace or parenthesis the block opens, so
    a struct's fields or an interface's methods are not declarations of the block."""
    names, depth = [], 0
    for line in block.splitlines():
        found = GO_GROUPED.match(line)
        if depth == 0 and found:
            names.append(found.group(1))
        depth += line.count(b"{") + line.count(b"(") - line.count(b"}") - line.count(b")")
    return names


def at_base(base, directory):
    """The paths of the files <base> holds directly in <directory> (the repository root when empty)."""
    spec = [directory + "/"] if directory else []
    return set(git.out("ls-tree", "--name-only", "-z", base, "--", *spec).split("\0"))


def go_text(path):
    """The source of <path> when it is a `.go` file, else None."""
    if not path.endswith(GO_SUFFIX):
        return None
    return dict(stem_walk.texts([path])).get(path, b"")


def package_called(path, sources, base):
    """Whether <path> is a `.go` file that a `.go` file among <sources> already in <base>, in its directory, declaring
    its `package`, or one another package imports and calls, reaches: by referencing a symbol <path> declares, as a
    whole word, directly or through further such files not in <base>. Go files of one package compile together and
    never name each other, so a stem walk cannot see them wired (#5015); files new in the range that neither such file
    reaches wire none of each other, or a new unimported package would pass."""
    text = go_text(path)
    package = None if text is None else package_of(text)
    if package is None:
        return False
    directory = os.path.dirname(path)
    existing = at_base(base, directory)
    siblings = [(s, t) for s, t in stem_walk.texts([s for s in sources
                                                    if s.endswith(GO_SUFFIX) and os.path.dirname(s) == directory])
                if package_of(t) == package]
    reached = [(s, t) for s, t in siblings if s in existing or imported_called(s, sources)]
    waiting = [w for w in siblings if w not in reached]
    while True:
        found = [(s, t) for s, t in waiting if stem_walk.naming_in(declared(t), reached)]
        if path in (s for s, _ in found):
            return True
        if not found:
            return False
        reached += found
        waiting = [w for w in waiting if w not in found]


def import_path(path):
    """The import path of the directory of Go file <path>: the module path of the nearest `go.mod` plus the
    directory, or None without a `go.mod` declaring a module."""
    directory = os.path.dirname(path)
    while True:
        try:
            with open(os.path.join(directory, "go.mod"), "rb") as handle:
                found = GO_MODULE.search(handle.read())
        except OSError:
            found = None
        if found:
            rest = os.path.relpath(os.path.dirname(path) or ".", directory or ".")
            return found.group(1).decode() + ("" if rest == "." else "/" + rest)
        if not directory:
            return None
        directory = os.path.dirname(directory)


def imported_called(path, sources):
    """Whether <path> is a `.go` file some other `.go` file among <sources> imports by its directory's import path
    and names, through that import, an exported identifier <path> declares."""
    text = go_text(path)
    if text is None:
        return False
    target = import_path(path)
    package = package_of(text)
    exported = [n for n in declared(text) if n[:1].isupper()]
    if target is None or package is None or not exported:
        return False
    quoted = re.compile(rb'(?:(?<!\w)(?!import\b)(\w+)\s+)?"' + re.escape(stem_walk.underscored(target).encode())
                        + rb'"')
    names = b"|".join(re.escape(n.encode()) for n in exported)
    for _, body in stem_walk.texts([s for s in sources if s.endswith(GO_SUFFIX) and s != path]):
        for imported in quoted.finditer(body):
            alias = imported.group(1) or package
            if re.search(rb"(?<!\w)" + re.escape(alias) + rb"\.(?:" + names + rb")(?!\w)", body):
                return True
    return False


def unnamed(paths, base):
    """The paths among <paths> whose stem no other non-test file git does not ignore holds as a whole word, and no
    Go file of their package already in <base> reaches by a symbol they declare."""
    sources = [p for p in stem_walk.tree_files() if not case_reader.is_test_path(p)]
    return [p for p in paths if not stem_walk.naming(stem_walk.stem(p), [s for s in sources if s != p])
            and not package_called(p, sources, base) and not imported_called(p, sources)]


def work_tree():
    """Whether git answers `true` for the current directory being inside a work tree (exit 0 alone is not enough:
    inside a `.git` directory it prints `false`)."""
    try:
        return git.out("rev-parse", "--is-inside-work-tree") == "true"
    except git.GitFailed:
        return False


def accepted(record):
    """The paths <record> lists, one per line; a missing record accepts none."""
    try:
        with open(record, errors="surrogateescape") as lines:
            return set(lines.read().splitlines())
    except FileNotFoundError:
        return set()


def main(argv):
    record = None
    if argv[:1] == ["--accepted"] and len(argv) > 1:
        record, argv = os.path.abspath(argv[1]), argv[2:]
    if len(argv) != 1 or not argv[0]:
        return entry.refuse(usage=USAGE)
    if not work_tree():
        return entry.refuse("unwired: not a git work tree")
    os.chdir(git.out("rev-parse", "--show-toplevel"))
    if not git.ok("rev-parse", "--verify", "--quiet", argv[0] + "^{commit}"):
        return entry.refuse("unwired: cannot resolve '%s'" % argv[0])
    paths = added(argv[0])
    if not paths:
        return 3
    found = unnamed(paths, argv[0])
    if record is not None:
        found = [p for p in found if p not in accepted(record)]
    sys.stdout.write("".join(p + "\n" for p in found))
    return 1 if found else 0


if __name__ == "__main__":
    entry.run(main, sys.argv[1:])
