"""build-verify-prompt.sh's and verify.sh's reading of commit names and the pin phase's test ids."""
import os
import re

import case_reader
import covering_tests
import git

HEX_SHA = re.compile(r"[0-9a-f]{7,40}")


def pin_ids(words):
    """<phase> <spec> <id>… as (the positionals `build` takes, the ids): the pin phase's test ids are every word after
    its spec file, the first two still its <test-path> and <target-test-id>; any other phase names no ids."""
    if words[:1] != ["pin"]:
        return words, ()
    return words[:4], tuple(words[2:])


def pin_ids_refusal(test_ids):
    """Why the pin phase's <test_ids> cannot be judged, or "" when they can: more than covering_tests.MOST of them, or
    one that is empty or spans lines (free text, not a test id), or one whose path (the part before `::`) is neither
    tracked nor an untracked, unignored file of the worktree (Red never stages the test it writes, and verify-pin runs
    before the step's `test: pin` commit, so a test in a new file is still a test id), or a `<path>::<case>` whose
    case is not one its file defines (#4891). Spaces are no refusal over a test file case_reader reads, since a Vitest
    id `<path>::<describe> > <title>` holds them: prose is kept out there by matching every part of the id against the
    file. Over a file it cannot read, an id holding whitespace is still free text."""
    if len(test_ids) > covering_tests.MOST:
        return f"build-verify-prompt: pin takes at most {covering_tests.MOST} test ids, got {len(test_ids)}"
    free_text = [test_id for test_id in test_ids if len(test_id.splitlines()) != 1 or not test_id.strip()
                 or _case_reader_reads(test_id) is None and test_id != "".join(test_id.split())]
    if free_text:
        return f"build-verify-prompt: pin argument '{free_text[0]}' is not a test id"
    if not test_ids:
        return ""
    try:
        tracked = set(git.out("ls-files", "-z", "--cached", "--others", "--exclude-standard").split("\0"))
    except git.GitFailed as failed:
        return f"build-verify-prompt: pin cannot list the tracked files: {failed}"
    for test_id in test_ids:
        path, _, case = test_id.partition("::")
        if path not in tracked:
            return f"build-verify-prompt: pin test id '{test_id}': {path} is not tracked or in the worktree"
        if _case_reader_reads(test_id) and not _defines(path, case):
            return f"build-verify-prompt: pin test id '{test_id}': {path} does not define {case}"
    return ""


def _case_reader_reads(test_id):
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


def _defines(path, case):
    """True when the test file at <path> defines <case>, by case_reader.file_defines: a Python `<class>::…::<name>`
    with its `[param]` cut, a Go `<Test>/<subtest>` by its Test function, a JS `<describe> > … > <title>` by its
    title, each of its describes a `describe(` title the file opens."""
    kind = _case_reader_reads(path + "::" + case)
    *outer, name = case.split("::")
    describes = []
    if kind == "go":
        name = name.partition("/")[0]
    elif kind == "js":
        *describes, name = case.split(" > ")
        outer = []
    try:
        if not case_reader.file_defines(path, case_reader.strip_param_suffix(name), tuple(outer)):
            return False
        with open(path, encoding="utf-8", errors="replace") as handle:
            text = handle.read()
    except OSError:
        return False
    return all(re.search(r"\bdescribe(?:\.\w+)*\(\s*(['\"`])%s\1" % re.escape(describe), text)
               for describe in describes)
