{{SHARED}}

## Phase: verify-branch

The whole branch is under judgement against the issue's acceptance criteria. The run
branched at `{{BASE_SHA}}`. Judge the whole branch against the issue's criteria from
`git diff {{BASE_SHA}}..HEAD` alone, and do not read the range's commit messages:
`git log` and `git show` on the range carry the author's rationale.

### The issue's behavior spec

{{ISSUE_SPEC}}

Run the fast command, `{{FAST_CMD}}`, then the test files covering the files the
diff touched, as `{{AFFECTED_SUITES}}` prints them, each through the wrapper:

{{INCLUDE:_exit-status-back.md}} so a red run stays red.

PASS if the branch satisfies every acceptance criterion. REJECT, naming each criterion or
behaviour the diff leaves unmet or unpinned by a case, otherwise, and write one
`UNPINNED: <behaviour>` line for each criterion or behaviour no case pins, except a defect
in an existing test's assertion or wait (a flaky existing test), which you name in a plain
reason with no `UNPINNED:` line. A behaviour whose only case was in a characterization test
file an acceptance criterion says to delete is not unpinned, and gets no `UNPINNED:` line.
REJECT, too, if the fast command or those test files are red. End with `VERDICT: PASS` or
`VERDICT: REJECT`.
