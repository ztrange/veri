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

Go through the whole diff first and list every behaviour it adds, changes or moves (each
attribute, each branch, each key or column of a table). Check for each whether a case pins
it, and only then write the verdict, so that one REJECT names every unpinned behaviour you
found, not the first few. A value the diff only gives a name, the value itself unchanged, is
not a behaviour to list, and needs neither a case nor a break.

A break is code you change on purpose to see whether a case goes red. A behaviour whose case
you can name by reading the tests needs no break. Write every other break as one JSON line with
`name`, `file`, `old` (text that occurs exactly once in `file`) and `new`, adding `case` (the
test file or node id you expect to catch it) when you can name one. Put all the lines in one
file outside the repository and check them with one call of
`{{BREAK_CHECK}} <that file> <test files> -- <command>`, where `<test files>` are the ones
`{{AFFECTED_SUITES}}` prints and `<command>` runs those test files and then the fast command,
`{{FAST_CMD}}` (join the two with `&&` inside one `sh -c`). Run no break by hand. A behaviour
whose row the script calls `unpinned` is unpinned; correct each `no-answer` row and give it to
the script again. An `unchecked` row is one the script's time budget did not reach: never take
it as caught. Its behaviour is unpinned unless you can name its case by reading the tests.
Never run the full test command once per break.

PASS if the branch satisfies every acceptance criterion. REJECT, naming each criterion or
behaviour the diff leaves unmet or unpinned by a case, otherwise, and write one
`UNPINNED: <behaviour>` line for each criterion or behaviour no case pins, except a defect
in an existing test's assertion or wait (a flaky existing test), which you name in a plain
reason with no `UNPINNED:` line. A behaviour of a replacement component whose only case was a
deleted characterization test is unpinned. REJECT, too, if the fast command or those test
files are red. End with `VERDICT: PASS` or `VERDICT: REJECT`.
