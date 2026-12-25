"""A red report's `COVERING_TESTS:` line, the ids of the existing tests a `HOLDS` report says already cover the step's
criterion (PRD 044.2, D7, D8)."""

import os
import re

import case_reader

MOST = 5


def ids(line, tracked, root=""):
    """The ids <line> holds, separated by ` | ` (space, pipe, space), each kept whole with its spaces; ValueError,
    naming the line, when it holds none, more than MOST, or one whose path (the part before `::`) is not in
    <tracked>, the paths `git ls-files` lists, or a `<path>::<case>` whose case is not one its file, under <root>,
    defines, where case_reader reads its kind."""
    found = [found_id.strip() for found_id in line.split(" | ")] if line.strip() else []
    if not found:
        raise ValueError("COVERING_TESTS: holds no id")
    if len(found) > MOST:
        raise ValueError("COVERING_TESTS: holds %d ids, at most %d" % (len(found), MOST))
    for found_id in found:
        path, _, case = found_id.partition("::")
        if path not in tracked:
            raise ValueError("COVERING_TESTS: %s is not tracked" % path)
        if undefined_case(found_id, root):
            raise ValueError("COVERING_TESTS: %s does not define %s" % (path, case))
    return found


def undefined_case(test_id, root=""):
    """True when <test_id> is a `<path>::<case>` whose path case_reader reads (case_kind) and whose file, under
    <root>, does not define its case."""
    path, _, case = test_id.partition("::")
    return bool(case_kind(test_id)) and not defines(os.path.join(root, path), case)


def case_kind(test_id):
    """For a `<path>::<case>` <test_id>, whether case_reader reads its path's kind of test file: "py", "go" or "js",
    or None (a bare path, or a kind it cannot read)."""
    path, sep, _ = test_id.partition("::")
    root, name = os.path.split(path)
    if not sep:
        return None
    if case_reader.is_test_file(name):
        return "py"
    if case_reader.is_go_test_file(name):
        return "go"
    return "js" if case_reader.is_js_test_file(name, root) else None


def split_case(kind, case):
    """<case>, the part of an id after `::`, of a <kind> case_kind names, as (describes, classes, name)."""
    *outer, name = case.split("::")
    describes = []
    if kind == "go":
        name = name.partition("/")[0]
    elif kind == "js":
        *describes, name = case.split(" > ")
        outer = []
    return describes, tuple(outer), case_reader.strip_param_suffix(name)


def defines(path, case):
    """True when the test file at <path> defines <case>, by case_reader.file_defines: a Python `<class>::…::<name>`
    with its `[param]` cut, a Go `<Test>/<subtest>` by its Test function, a JS `<describe> > … > <title>` by its
    title, each of its describes a `describe(` title the file opens."""
    describes, outer, name = split_case(case_kind(path + "::" + case), case)
    try:
        if not case_reader.file_defines(path, name, outer):
            return False
        with open(path, encoding="utf-8", errors="replace") as handle:
            text = handle.read()
    except OSError:
        return False
    return all(re.search(r"\bdescribe(?:\.\w+)*\(\s*(['\"`])%s\1" % re.escape(describe), text)
               for describe in describes)
