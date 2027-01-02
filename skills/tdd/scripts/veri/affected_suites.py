"""affected-suites.sh's computations, run in-process."""
if __name__ == "__main__": __import__("runpy").run_path(__import__("sys").path[0] + "/pycache_prefix.py")
import contextlib
import fnmatch
import io
import re
import subprocess
import sys

import entry
import foreign_suites
import markdown_sections
import run_line
import stem_walk
from git import git
from module_tests import PYTEST_DIRS, SCRIPTS, TREES, VERI_MODULES, basename, existing, pytest_files_of, suites
from paths import PY_TESTS

USAGE = "usage: affected-suites.sh <base>..<head>"
PYFLAKES_GATE = PY_TESTS + "/test_ruff_tree_audit_process.py"
INDEX_NAMES_AUDIT = PY_TESTS + "/unit/test_index_names_match_use.py"
LOCAL_STUB_AUDIT = PY_TESTS + "/unit/test_local_stub_scripts.py"
TREE_AUDITS = (PYFLAKES_GATE, INDEX_NAMES_AUDIT, LOCAL_STUB_AUDIT)
SKILL_DOCS = ("skills/tdd/SCRIPTS.md", "skills/tdd/STOPPING.md", "skills/tdd/RECONCILE.md",
              "skills/tdd/BAIL.md", "skills/tdd/PIN.md", "skills/tdd/RESUME.md",
              "skills/tdd/REVISE.md", "skills/tdd/SKILL-EDIT.md", "skills/tdd/STRUCTURAL.md",
              "skills/tdd/PHASED.md", "skills/tdd/REFACTOR-KIND.md", "skills/tdd/PREFLIGHT.md",
              "skills/tdd/DRAFT-PR.md", "skills/tdd/SUITE-REPAIR.md",
              "skills/tdd/DIFF-CHECKED.md", "skills/tdd/LEGACY.md")
SPACE = rb"[ \t\n\v\f\r]"


class Unplaced(Exception):
    pass


def has_line(path, pattern):
    text = stem_walk.read(path)
    return text is not None and any(pattern.search(line) for line in text.split(b"\n"))


def sourcing(lib, tail=b""):
    return re.compile(
        rb"^" + SPACE + rb"*(source|\.)" + SPACE + rb".*lib/" + lib + rb"\"?" + SPACE + rb"*" + tail + rb"$")


HUNK = re.compile(r"^@@ -\d+(?:,\d+)? \+(\d+)(?:,(\d+))? @@")


LEVELS = {"##": 2, "###": 3}


def split_heading(line):
    prefix, space, title = line.partition(" ")
    return (prefix, title) if space else (line, None)


def heading(line):
    prefix, title = split_heading(line)
    if title is None or prefix not in LEVELS:
        return None
    return LEVELS[prefix], title.strip()


def unfenced(lines):
    flat = "\n".join(" ".join(line.splitlines()) for line in lines)
    for line, fenced in zip(lines, markdown_sections.fenced_lines(flat), strict=False):
        if not fenced:
            yield line


def enclosing(lines):
    names = []
    for line in reversed(list(unfenced(lines))):
        parsed = heading(line)
        if parsed is None:
            continue
        if parsed[0] == 2:
            return tuple(names + [line])
        if not names:
            names.append(line)
    return None


def edited_section(f, revisions):
    code, diff = output("diff", "-U0", revisions, "--", f)
    text = stem_walk.read(f)
    if code != 0 or text is None:
        return None
    lines = text.decode(errors="replace").split("\n")
    numbers = []
    for line in diff.split("\n"):
        if line.startswith("-") and not line.startswith("--- ") and heading(line[1:]) is not None:
            return None
        hunk = HUNK.match(line)
        if hunk:
            start, count = int(hunk.group(1)), int(hunk.group(2) or "1")
            numbers += range(start, start + count) if count else [start]
    sections = set()
    for n in numbers:
        section = enclosing(lines[:n])
        if section is None or heading(lines[n - 1]) is not None:
            return None
        sections.add(section)
    return sections.pop() if len(sections) == 1 else None


def quoted(*names):
    return ["%s%s%s" % (q, n, q) for n in names for q in "'\""]


def forms(*lines):
    found = []
    for line in lines:
        prefix, title = split_heading(line)
        words = title.split()
        for k in range(1, len(words) + 1):
            form = " ".join(words[:k])
            found += quoted(form, prefix + " " + form)
    return found


def pytest_texts():
    return [(p, stem_walk.read(p) or b"") for d in PYTEST_DIRS for p in suites(d + "/test_*.py")]


SECTION_CALL = rb"section\("
ALIASED_SECTION_IMPORT = rb"\bsection\s+as\s+\w+"
OTHER_READ = rb"open\(|read_text\(|read_bytes\("
LITERAL_SECTION_CALL = rb"section\(\s*\w+,\s*(['\"])[^'\"]*\1\s*,?\s*\)"


def pytest_readers(needles):
    def names(text, forms_):
        return any(n.encode() in text for n in forms_)

    def all_literal(text):
        return (len(re.findall(SECTION_CALL, text)) == len(re.findall(LITERAL_SECTION_CALL, text))
                and not re.search(ALIASED_SECTION_IMPORT, text)
                and not re.search(OTHER_READ, text))

    return [p for p, text in pytest_texts()
            if (re.search(SECTION_CALL, text) or re.search(ALIASED_SECTION_IMPORT, text))
            and (names(text, needles) or not all_literal(text))]


def pytest_whole_readers():
    return [p for p, text in pytest_texts()
            if b"SKILL.md" in text
            and (not re.search(SECTION_CALL, text) or re.search(rb"open\(|read_text\(", text))]


def pytest_skill_readers():
    return [p for p, text in pytest_texts() if b"SKILL.md" in text or re.search(SECTION_CALL, text)]


def skill_suites(f, revisions):
    if f != "skills/tdd/SKILL.md" or not revisions:
        return []
    section = edited_section(f, revisions)
    if section:
        return pytest_readers(forms(*section)) + pytest_whole_readers()
    return pytest_skill_readers()


def prompt_suites():
    names = ("py/test_build_develop_prompt_process.py", "py/test_build_verify_prompt_process.py",
             "py/unit/test_build_develop_prompt.py", "py/unit/test_build_verify_prompt.py")
    renderers = [existing(SCRIPTS + "/tests/" + n) for n in names]
    split = [suites("%s/test_build_%s_prompt_*.py" % (PYTEST_DIRS[1], n)) for n in ("develop", "verify")]
    return [s for found in renderers + split for s in found]


def lib_suites(f):
    line = sourcing(basename(f).encode(), rb"(\\)?")
    found = []
    for script in suites(SCRIPTS + "/*.sh"):
        if has_line(script, line):
            found += suite_of(script)
    return found


def suite_of(f, revisions=None):
    def match(*patterns):
        return any(fnmatch.fnmatchcase(f, p) for p in patterns)

    if match("CLAUDE.md", "Makefile", "skills/*/SKILL.md"):
        return skill_suites(f, revisions)
    if f == "README.md":
        return [p for p, text in pytest_texts() if b"README.md" in text]
    if f == SCRIPTS + "/veri/README.md":
        return existing(INDEX_NAMES_AUDIT)
    if f in SKILL_DOCS:
        name = basename(f).encode()
        return [p for p, text in pytest_texts() if name in text]
    if match(*[d + "/test_*.py" for d in PYTEST_DIRS]):
        return existing(f)
    if match(SCRIPTS + "/tests/fixtures/*"):
        return []
    if match(SCRIPTS + "/prompts/*.md"):
        return prompt_suites()
    if match(SCRIPTS + "/lib/*.sh"):
        return lib_suites(f)
    if match(VERI_MODULES, SCRIPTS + "/tests/leg/*.py"):  # tests/leg/: the pytest leg, out of veri/ (#4051)
        name = basename(f, ".py")
        return pytest_files_of(name)
    if match(SCRIPTS + "/*.sh"):
        return pytest_files_of(stem_walk.underscored(basename(f, ".sh")))
    if match(".tdd/*"):
        return []
    raise Unplaced(f)


def output(*args):
    out = git(*args, stdout=subprocess.PIPE, text=True)
    return out.returncode, out.stdout.rstrip("\n")


def changed(revisions, *args):
    return output("diff", "--name-only", *args[:1], revisions, *args[1:])


def untracked(*args):
    return output("ls-files", "--others", "--exclude-standard", *args)


def unquoted(path):
    """<path> as git names it with core.quotePath on: a name holding a non-ASCII byte, a quote, a backslash or a control
    character comes double-quoted with C escapes (`"tests/test_caf\\303\\251.py"`); any other name is unchanged."""
    if len(path) < 2 or not (path.startswith('"') and path.endswith('"')):
        return path
    raw = path[1:-1].encode("latin-1", "backslashreplace").decode("unicode_escape").encode("latin-1")
    return raw.decode("utf-8", "surrogateescape")


def audits_for(path):
    audits = []
    if path.endswith(".py"):  # the pyflakes gate checks every .py file, a test file's included (#4746)
        audits += existing(PYFLAKES_GATE)
    if fnmatch.fnmatch(path, VERI_MODULES):
        audits += existing(INDEX_NAMES_AUDIT)
    if any(fnmatch.fnmatch(path, PY_TESTS + p) for p in ("/test_*.py", "/unit/test_*.py")):
        audits += existing(LOCAL_STUB_AUDIT)
    return audits


def placements(files, revisions):
    placed, unplaced = [], []
    for f in files:
        placed += audits_for(unquoted(f))
        try:
            placed += suite_of(f, revisions)
        except Unplaced:
            unplaced.append(f)
    return placed, unplaced


def unresolved(revisions):
    for rev in revisions.split("..", 1):
        if git("rev-parse", "--verify", "--quiet", rev + "^{commit}", stdout=subprocess.DEVNULL).returncode != 0:
            return rev
    return None


def listed_files(revisions):
    code, files = changed(revisions)
    if code == 0 and ".." not in revisions:
        _, new = untracked()
        files = "\n".join(f for f in [files, new] if f)
    return code, files


def main(argv):
    if not argv or not argv[0]:
        return entry.refuse(usage=USAGE)
    TREES.clear()
    revisions = argv[0]
    rev = unresolved(revisions)
    if rev is not None:
        return entry.refuse("affected-suites: cannot resolve revision '%s'" % rev, usage=USAGE)

    base = revisions.split("..", 1)[0]
    revisions = revisions.replace("..", "...", 1)
    code, files = listed_files(revisions)
    if code != 0:
        return entry.to_contract(code)
    if not files:
        return 3

    if not run_line.own_tree_at(base):
        return foreign_suites.foreign([unquoted(f) for f in files.split("\n")])

    placed, unplaced = placements(files.split("\n"), revisions)
    if unplaced:
        print("affected-suites: no rule places %s; no test file covers them, so the full suite at the PR runs them"
              % ",".join(unplaced), file=sys.stderr)
    if not placed:
        return 3
    sys.stdout.write("".join(s + "\n" for s in sorted(set(placed))))
    return 0


def listing(revisions):
    """The suites affected-suites.sh prints for `revisions`: (exit code, paths)."""
    printed = io.StringIO()
    with contextlib.redirect_stdout(printed):
        code = main([revisions])
    return code, printed.getvalue().split()


if __name__ == "__main__":
    entry.run(main, sys.argv[1:])
