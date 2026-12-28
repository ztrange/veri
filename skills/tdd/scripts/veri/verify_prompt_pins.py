"""build-verify-prompt.sh's and verify.sh's reading of commit names and the pin phase's test ids."""
import re

import covering_tests
import git

HEX_SHA = re.compile(r"[0-9a-f]{7,40}")
TEST_CHANGE = "test-change"


def pin_ids(words):
    """<phase> <spec> <id>… as (the positionals `build` takes, the ids): the pin and test-change phases' ids are every
    word after the spec file, the first two still <test-path> and <target-test-id>; any other phase names no ids."""
    if words[:1] not in (["pin"], [TEST_CHANGE]):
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
                 or covering_tests.case_kind(test_id) is None and test_id != "".join(test_id.split())]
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
        if covering_tests.undefined_case(test_id):
            return f"build-verify-prompt: pin test id '{test_id}': {path} does not define {case}"
    return ""
