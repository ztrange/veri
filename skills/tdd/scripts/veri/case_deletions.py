"""The diff step's search for test cases it deleted, or renamed and changed."""
import re
import sys
from typing import NamedTuple

import entry
import leaf_tree_guard
import renamed_case
from case_reader import is_js_test_file
from js_tests import CALL

CASE_PATTERNS = (
    ("_test.go", r"^func[ \t]+(Test\w+)"),
)
JS_CASE_PATTERN = r"^[ \t]*" + CALL + r"([\"'`])(.+?)\1"
PY_CASE_PATTERN = r"^[ \t]*(?:async[ \t]+)?def[ \t]+(test_\w+)"


def case_pattern(name):
    for suffix, pattern in CASE_PATTERNS:
        if name.endswith(suffix):
            return pattern
    if is_js_test_file(name):
        return JS_CASE_PATTERN
    if name.startswith("test_") and name.endswith(".py"):
        return PY_CASE_PATTERN
    return None


def pytest_cases(sha):
    listed = leaf_tree_guard.git("ls-tree", "-r", "-z", "--name-only", sha)
    if listed.returncode != 0:
        return None
    cases = set()
    for path in listed.stdout.decode().split("\0"):
        pattern = case_pattern(path.rsplit("/", 1)[-1])
        if pattern is None:
            continue
        shown = leaf_tree_guard.git("show", "%s:%s" % (sha, path))
        if shown.returncode != 0:
            return None
        for found in re.finditer(pattern, shown.stdout.decode(), re.M):
            cases.add((path, found.group(found.lastindex)))
    return cases


class RenameSearch(NamedTuple):
    step_base: str
    taken: set
    tip: str


def deleted_cases(branch_base, step_base, tip="HEAD"):
    before, middle, after = (pytest_cases(sha) for sha in (branch_base, step_base, tip))
    if None in (before, middle, after):
        return None
    kept = {case for _, case in after}
    search = RenameSearch(step_base, {other for _, other in middle}, tip)
    return sorted(case for case in sorted(middle - before)
                  if case[1] not in kept and not was_renamed(case, search))


def rename_of(find, case, search):
    path, name = case
    old = leaf_tree_guard.git("show", "%s:%s" % (search.step_base, path))
    new = leaf_tree_guard.git("show", "%s:%s" % (search.tip, path))
    return find(name, old.stdout.decode(), new.stdout.decode(), search.taken)


def was_renamed(case, search):
    return rename_of(renamed_case.renamed_to, case, search) is not None


def changed_rename(case, search):
    return rename_of(renamed_case.renamed_and_changed_to, case, search)


def diff_gate(words, options, usage):
    """The exit code when the diff step deleted or renamed-and-changed an earlier test case, else None."""
    if leaf_tree_guard.git("rev-parse", "--git-dir").returncode:
        return None
    tip = "HEAD"
    if options["--supersede-base"]:
        tip = leaf_tree_guard.in_temp_index("write-tree")
    if options["--frozen-edit"]:
        tip = options["--frozen-edit"]
    branch, step_base = options["--branch-base"], words[2]
    deleted = deleted_cases(branch, step_base, tip)
    if deleted is None:
        return entry.refuse("verify: cannot read the test files at %s, %s or HEAD" % (branch, step_base), usage=usage)
    if deleted:
        search = RenameSearch(step_base, {other for _, other in pytest_cases(step_base)}, tip)
        changed = [(case, changed_rename(case, search)) for case in deleted]
        pairs = [(case, other) for case, other in changed if other]
        if pairs:
            entry.write(sys.stdout, "step renamed and changed test cases, so the step must be split: "
                   + ", ".join("%s::%s -> %s" % (case + (other,)) for case, other in pairs))
            return 1
        entry.write(sys.stdout, "step deleted test cases an earlier step added: "
               + ", ".join("%s::%s" % case for case in deleted))
        return 1
    return None
