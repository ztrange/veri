"""detect-test-command.sh's computations, run in-process.

A tier's command is taken from `[commands]` of veri.toml, then the CLAUDE.md line, then inference where there is one.
A run reads both files at its recorded branch base (held_at_base).
"""
if __name__ == "__main__": __import__("runpy").run_path(__import__("sys").path[0] + "/pycache_prefix.py")
import collections
import glob
import os
import re
import sys

import setting

SPACE = b" \t\n\v\f\r"
CLAUDE_MD = "CLAUDE.md"
PACKAGE_JSON = "package.json"
QUIET_TIER = "quiet test files"
ONE_FILE_TIER = "one test file"
BRANCH_CHECKS_TIER = "branch checks"
ALL_TIER = "all"
# A root, with the bytes of its CLAUDE.md and veri.toml; one left None is read at the root.
Project = collections.namedtuple("Project", "root claude_md veri_toml", defaults=(None, None))


def project_of(root):
    return root if isinstance(root, Project) else Project(root)


class Answer(Exception):
    def __init__(self, command):
        self.command = command


def read(path):
    with open(path, "rb") as f:
        return f.read()


def lines_of(path):
    lines = read(path).split(b"\n")
    if lines[-1] == b"":
        lines.pop()
    return lines


def unwrapped(text):
    if text.startswith(b"`"):
        return text[1:].split(b"`", 1)[0]
    return text


def answer_from(line, marker):
    rest, seen = line, b""
    while marker in rest:
        before, rest = rest.split(marker, 1)
        seen += before
        if seen.count(b"`") % 2 == 1:
            continue
        command = unwrapped(rest.lstrip(SPACE))
        if command:
            raise Answer(command)


def answer_from_file(path, marker):
    for line in lines_of(path):
        answer_from(line, marker)


def answered(call, *args):
    try:
        call(*args)
    except Answer as found:
        return found.command
    return None


def declared_in_text(text, marker):
    def scan():
        for line in text.split(b"\n"):
            answer_from(line, marker)

    return answered(scan)


def declared_in(path, marker):
    return declared_in_text(read(path), marker)


def declares(path, pattern):
    if not os.path.isfile(path):
        return False
    return re.search(pattern, read(path), re.M) is not None


def selects_subset(command, root):
    declared = toml_command(root, ALL_TIER)
    if declared is not None:
        declared = os.fsencode(declared)
    else:
        declared = declared_in_text(claude_md_of(root) or b"", b"veri: all tests:")
    return declared is not None and command.startswith(declared + b" TESTS=")


# The tiers a repo only declares, in veri.toml or its CLAUDE.md: never inferred, never from the issue.
DECLARED_ONLY = (ONE_FILE_TIER, "lint", BRANCH_CHECKS_TIER)
# The tiers an issue's `Test command:` never answers.
NEVER_FROM_ISSUE = ("fast", QUIET_TIER) + DECLARED_ONLY


def at(root, name):
    return root + "/" + name


def has(root, name):
    return os.path.isfile(at(root, name))


def pytest_configured(root):
    return (has(root, "pytest.ini")
            or declares(at(root, "pyproject.toml"), rb"^\[tool\.pytest")
            or declares(at(root, "setup.cfg"), rb"^\[tool:pytest\]"))


def infer(root):
    if has(root, PACKAGE_JSON) and re.search(rb'"scripts":\{[^}]*"test":',
                                              bytes(b for b in read(at(root, PACKAGE_JSON)) if b not in SPACE)):
        if has(root, "pnpm-lock.yaml"):
            raise Answer(b"pnpm test")
        if has(root, "yarn.lock"):
            raise Answer(b"yarn test")
        raise Answer(b"npm test")
    if declares(at(root, "Makefile"), rb"^test[ \t\v\f\r]*:"):
        raise Answer(b"make test")
    if pytest_configured(root):
        raise Answer(b"pytest -q")
    if has(root, "go.mod"):
        raise Answer(b"go test ./...")
    if has(root, "Cargo.toml"):
        raise Answer(b"cargo test")
    if any(os.path.isfile(f) for f in glob.glob(glob.escape(root) + "/tests/test_*.py")):
        raise Answer(b"python3 -m unittest discover -q")


def held_at(root, commit, path):
    """The bytes <commit> holds at <path>, a symlink read through to the file it points to: one leading outside the
    tree to the file on disk, None when there is no such file."""
    import git

    shown = git.git("cat-file", "--batch", "--follow-symlinks", cwd=root, capture_output=True, check=True,
                    input=os.fsencode(commit) + b":" + os.fsencode(path) + b"\n")
    header, _, body = shown.stdout.partition(b"\n")
    if header.startswith(b"symlink "):
        target = os.path.join(root, os.fsdecode(body[:-1]))
        return read(target) if os.path.isfile(target) else None
    return body


def names_commit(root, commit):
    import git

    return git.ok("rev-parse", "--verify", "--quiet", commit + "^{commit}", cwd=root)


def held_at_base(root, path):
    """<path>'s bytes at the recorded branch base when <root> is a run's worktree holding a record, else None."""
    run = re.fullmatch(r"(.*)/\.tdd/wt/(\d+)", os.path.abspath(root))
    if not run or not os.path.exists(at(root, ".git")):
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


def toml_command(root, key, text=None):
    if text is None:
        text = held_at_base(root, setting.FILE)
    if text is None:
        return setting.value_of(root, "commands", key)
    return setting.value_in(text, "commands", key)


def claude_md_of(root, path=None):
    """The CLAUDE.md bytes <root>'s lines are read from: held_at_base's, else its working tree's, else None."""
    path = path or at(root, CLAUDE_MD)
    text = held_at_base(root, CLAUDE_MD)
    return read(path) if text is None and os.path.isfile(path) else text


def declared_command(tier, root):
    project = project_of(root)
    toml_keys = {ONE_FILE_TIER: "one_file", QUIET_TIER: "quiet", BRANCH_CHECKS_TIER: "branch_checks"}
    declared = toml_command(project.root, toml_keys.get(tier, tier), project.veri_toml)
    if declared is not None:
        return os.fsencode(declared)
    if not tier:
        return None
    claude_md = claude_md_of(project.root) if project.claude_md is None else project.claude_md
    if claude_md is None:
        return None
    # The tiers whose CLAUDE.md marker ends in a bare colon, `veri: <tier>: <command>`, not ` tests:`.
    colon_marked = DECLARED_ONLY + (QUIET_TIER,)
    suffix = b":" if tier in colon_marked else b" tests:"
    return declared_in_text(claude_md, b"veri: " + os.fsencode(tier) + suffix)


def decide(tier, issue, root):
    project = project_of(root)
    root = project.root
    if tier not in NEVER_FROM_ISSUE and issue and os.path.isfile(issue):
        try:
            answer_from_file(issue, b"Test command:")
        except Answer as found:
            if found.command != resolved("fast", issue, root) and not selects_subset(found.command, root):
                raise
    declared = declared_command(tier, project)
    if declared is not None:
        raise Answer(declared)
    if tier in DECLARED_ONLY or project.claude_md is not None:
        return
    if tier == QUIET_TIER:
        if pytest_configured(root):
            raise Answer(b"pytest -q --no-header -rf")
        if declares(at(root, PACKAGE_JSON), rb'"scripts"\s*:\s*\{[^}]*"test"\s*:\s*"[^"]*\bjest\b'):
            raise Answer(b"npx jest --silent")
        return
    infer(root)


def resolved(tier, issue, root):
    return answered(decide, tier, issue, root)


def issue_line(root):
    command = resolved(ALL_TIER, "", root)
    return "" if command is None else "\nTest command: %s\n" % os.fsdecode(command)


def options(args):
    given = {}
    for flag in ("--tier", "--issue", "--at"):
        if args[:1] == [flag]:
            if len(args) < 2:
                return None
            given[flag], args = args[1], args[2:]
    return given, args


USAGE = ('usage: detect-test-command.sh [--tier fast|all|"one test file"|"quiet test files"|lint|"branch checks"]'
         ' [--issue <body-file>] [--at <commit>] [repo-root]')

class Unresolved(Exception):
    """<commit> names no commit git resolves in <root>."""


def at_commit(tier, issue, root, commit):
    """resolved(), its every repo file read from the tree <commit> holds in <root>'s repository, never from <root>'s
    working tree (#4263): the files decide() reads are copied out of <commit> into a scratch directory, which stands in
    for <root>. Raises Unresolved when git resolves no such commit there."""
    import tempfile  # git pulls subprocess, tempfile random and shutil: only this path needs either

    import git

    if not names_commit(root, commit):
        raise Unresolved(commit)
    # Every file decide() reads at a root, besides the tests/ directory's test_*.py files.
    read_at = (setting.FILE, CLAUDE_MD, PACKAGE_JSON, "pnpm-lock.yaml", "yarn.lock", "Makefile", "pytest.ini",
               "pyproject.toml", "setup.cfg", "go.mod", "Cargo.toml")
    with tempfile.TemporaryDirectory() as snapshot:
        os.mkdir(os.path.join(snapshot, "tests"))
        listed = git.git("ls-tree", "-z", commit, "--", *read_at, "tests/", cwd=root, capture_output=True).stdout
        for entry in filter(None, listed.split(b"\0")):
            meta, path = entry.split(b"\t", 1)
            _, kind, _ = meta.split()
            if kind != b"blob":
                continue
            held = held_at(root, commit, path)
            if held is None:
                continue
            with open(os.path.join(snapshot, os.fsdecode(path)), "wb") as f:
                f.write(held)
        return resolved(tier, issue, snapshot)


def main(argv):
    parsed = options(list(argv))
    if parsed is None:
        return 2
    given, args = parsed
    tier, issue, commit = given.get("--tier", ""), given.get("--issue", ""), given.get("--at")
    root = args[0] if args and args[0] else "."
    if commit is not None:
        try:
            command = at_commit(tier, issue, root, commit)
        except Unresolved:
            print("detect-test-command.sh: --at %r names no commit git can resolve in %s" % (commit, root),
                  file=sys.stderr)
            return 2
    else:
        command = resolved(tier, issue, root)
    if command is None:
        return 3
    sys.stdout.buffer.write(command + b"\n")
    sys.stdout.buffer.flush()
    return 0


if __name__ == "__main__":
    import entry
    entry.run(main, sys.argv[1:])
