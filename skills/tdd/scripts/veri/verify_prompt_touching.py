"""build-verify-prompt.sh's search for the test cases touching the files a plan names."""
import os
import re

import case_reader
import git
import tunables
from ledger import ledger_steps
from prompt_template import read as _read

TOUCHING_HEADING = b"### Test cases touching the files the plan names"
SKIPPED_DIRS = {".git", ".tdd", ".venv", "node_modules"}


def _tree_files():
    """The files git tracks under the current directory, relative to it, none under a SKIPPED_DIRS directory."""
    for path in sorted(name for name in git.out("ls-files", "-z").split("\0") if name):
        if not SKIPPED_DIRS.intersection(path.split("/")[:-1]):
            yield path


READ_LANGUAGES = re.compile(r"\.(?:py|go)$|" + case_reader.JS_EXT)
TEST_LOOKING = re.compile(r"(?i:(?:^|[._-])(?:test|spec)s?(?:[._-]|$))|Tests?\.\w+$")
UNREADABLE = "unreadable"
NO_TOUCHING = "No test case touches a file the plan names."
NONE_READ = ("No case name could be read from the test files touching the files the plan names; "
             "read these in the repository:")


def _hits(stems, text):
    return sum(len(re.findall(r"(?<!\w)" + re.escape(stem) + r"(?!\w)", text)) for stem in stems)


def _touching_names(path, stems, full_stems):
    """((rank, names) for the test file at `path`: names [] unless it holds one of `stems` as a whole word, `-` read as
    `_`, and UNREADABLE for a file that cannot be read, or that touches one and whose cases cannot be cut: a call that
    never closes, or a test-looking file in a language the reader does not read. The rank puts first a file holding
    a stem of a path a step gives in full, then the one with more hits."""
    try:
        with open(path, "rb") as handle:
            text = handle.read().decode(errors="replace").replace("-", "_")
    except OSError:
        return (1, 0), UNREADABLE
    hits = _hits(stems, text)
    rank = (0 if _hits(full_stems, text) else 1, -hits)
    if not hits:
        return rank, []
    if not READ_LANGUAGES.search(path):
        return rank, UNREADABLE if TEST_LOOKING.search(os.path.basename(path)) else []
    try:
        return rank, [name for name, _ in case_reader.cut_cases(text)]
    except case_reader.UnclosedCase:
        return rank, UNREADABLE


def _stem(path):
    return os.path.splitext(os.path.basename(path))[0].replace("-", "_")


def touching_cases(ledger):
    """The section naming, under each touching test file, its case names: computed from the ledger and the tree only."""
    files = list(_tree_files())
    words = {word.rstrip(".") for step in ledger_steps(_read(ledger).decode(errors="replace"))
             for word in re.findall(r"[\w./-]+", step.text)}
    stems = {_stem(path) for path in files if path in words or os.path.basename(path) in words}
    full_stems = {_stem(path) for path in files if path in words}
    candidates = [path for path in files if stems and case_reader.is_test_path(path) and not os.path.islink(path)]
    ranked = sorted(((*_touching_names(path, stems, full_stems), path) for path in candidates),
                    key=lambda found: (found[0], found[2]))
    lines, more, unread_more, room = [], [], 0, int(tunables.get("VERI_PLAN_TOUCHING_CASES"))
    read_any = False
    for _, names, path in ranked:
        if names == UNREADABLE:
            if room > 0:
                lines.append(f"{path}: cases not readable")
                room -= 1
            else:
                unread_more += 1
            continue
        shown, room = names[:room], room - len(names[:room])
        read_any = read_any or bool(names)
        if shown:
            lines += [path, *(f"- {name}" for name in shown), ""]
        if len(names) > len(shown):
            more.append(f"{path}: {len(names) - len(shown)} more cases")
    if unread_more:
        more.append(f"{unread_more} more test files whose cases are not readable")
    listing = "\n".join(lines + more).rstrip("\n")
    if listing and not read_any:
        listing = NONE_READ + "\n\n" + listing
    return TOUCHING_HEADING + b"\n\n" + (listing or NO_TOUCHING).encode()
