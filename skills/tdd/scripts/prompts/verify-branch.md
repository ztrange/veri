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
found, not the first few. Two things are not behaviours to list, and need neither a case nor
a break: a value the diff only gives a name, the value itself unchanged; and an exception that
a call can raise and that no code of the diff raises or catches, unless an acceptance
criterion is about it.

A break is code you change on purpose to see whether a case goes red. A behaviour whose case
you can name by reading the tests needs no break. Write every other break as one JSON line with
`name`, `file`, `old` (text that occurs exactly once in `file`) and `new`, adding `case` (the
test file or node id you expect to catch it) when you can name one. Put all the lines in one
file outside the repository and check them with one call of
`{{BREAK_CHECK}} <that file> <test files> -- <command>`, where `<test files>` are the ones
`{{AFFECTED_SUITES}}` prints and `<command>` runs those test files and then the fast command,
`{{FAST_CMD}}` (join the two with `&&` inside one `sh -c`). Run no break by hand. A behaviour
whose row the script calls `unpinned` is unpinned; correct each `no-answer` row and give it to
the script again. An `unchecked` row is one the script's time budget did not reach. It is no
answer, neither caught nor unpinned: look for its case by reading the tests. List a behaviour
whose case you cannot name on a line of its own, `UNCHECKED: <behaviour>`, under a PASS and a
REJECT alike, and never on an `UNPINNED:` line. An acceptance criterion about behaviour is the
exception: it is unpinned when you cannot name its case. Never run the full test command once
per break.

A behaviour no case pins, in code the diff moves unchanged, is listed on a line of its own,
`MOVED_GAP: <file> | <symbol> | <behaviour>`, the file and symbol being where the code is at
`HEAD`. List every such gap, not the first few, under a PASS and a REJECT alike. Code is moved
unchanged only when its lines are the same at both places but for indentation and for the names
and imports the move itself forces. Code you cannot tell is unchanged counts as changed, so its
gap is an `UNPINNED:` line. An acceptance criterion or a behaviour of a replacement component
never gets a `MOVED_GAP:` line.

An acceptance criterion about text (what a document, a prompt or a comment says) or about the
branch's own diff (something removed, left unchanged or kept to named lines) needs no case:
judge it by reading the diff, and it is met when the diff does what it says. A criterion that
also asks for behaviour of the code still needs a case for that behaviour.

PASS if the branch satisfies every acceptance criterion. REJECT, naming each criterion or
behaviour the diff leaves unmet or unpinned by a case, otherwise, and write one
`UNPINNED: <behaviour>` line for each criterion or behaviour no case pins, except a criterion
about text or about the diff itself, which needs no case and, when the diff does not meet it,
is named in a plain reason with no `UNPINNED:` line, and except a defect in an existing test's
assertion or wait (a flaky existing test), which you name in a plain reason with no
`UNPINNED:` line, and except an unpinned behaviour of code the diff moves unchanged, which gets
a `MOVED_GAP:` line and is no reason to REJECT, and except a behaviour that gets an
`UNCHECKED:` line, which is no reason to REJECT either. A behaviour of a replacement component
whose only case was a deleted characterization test is unpinned. REJECT, too, if the fast
command or those test files are red. End with `VERDICT: PASS` or `VERDICT: REJECT`.
