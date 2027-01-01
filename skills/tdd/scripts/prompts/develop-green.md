{{SHARED}}

## Phase: develop-green

Write the **minimum** production code that makes the one failing test pass, and keep the
fast command and the test files covering the files you changed green.

### The step (this cycle's criterion)

{{STEP}}

### The failing test

- Test file: `{{TEST_PATH}}`
- Target case: `{{TARGET_TEST}}`
- Test command: `{{TEST_CMD}}`{{FREEZE_RULE}}{{REPLACES_CASE}}{{SUITE_REPAIR}}{{FIXTURE_REPAIR}}

### When the step is too big for one green

A step that needs more than one new behaviour at once has a third answer, and it is not a
weakened test or a half-written implementation. Report `SPLIT:` lines instead of an
{{INCLUDE:_develop-split.md}} a tree left carrying part of an implementation
nobody has written a test for would poison the first of them: leave the working tree
exactly as you found it.

A step that becomes one small change only after a behaviour-preserving restructuring of code
already committed has one more answer: make the change easy first. Leave the working tree
exactly as you found it and report one `TIDY_FIRST: <refactoring> | <file>::<symbol> | <why>`
line instead of `SPLIT:` lines or a `SUITE:` line, `<refactoring>` a refactoring the list
below names, spelt as it spells it, and `<file>::<symbol>` the committed code it restructures.
The conductor lands that refactoring as a step of its own, then starts this step again from Red.

{{SMELL_NAMES}}

### The issue's behavior spec (context — build only what the failing test demands)

{{ISSUE_SPEC}}

### What to do

0. **Check the step's size first.** If it needs more than one new behaviour at once, stop
   here and report `SPLIT:` lines as **When the step is too big for one green** above says
   — do not proceed to the steps below: with no implementation written, none of the runs
   they ask for has a question to answer.
1. Make the target case pass with the smallest change that genuinely implements the
   behaviour. No generality, options, flags or extra cases the test does not demand —
   later steps triangulate those. A behaviour you think the issue needs but the target case
   does not ask for is left out too.
2. Iterate against the suite that holds the target case, not the full suite: that one
   suite answers the only question each iteration asks, and answers it in a fraction of
   the time. Run one suite through {{INCLUDE:_run-suite-lead.md}}
   suite, {{INCLUDE:_run-suite-same-way.md}} the test command above and say so in your report.
   Before that run, probe each branch, guard, default, flag, parameter, `__main__` block,
   flush or encoding line you added this step, and each stop or message for a failed call,
   each argument or environment value you give a call, and each clause of a condition or
   part of a pattern that takes more than the test's example — the usual offenders for code
   no test requires. Copy the file beside itself (`cp <file> <file>.orig`, never in a shared
   directory), remove that code, and rerun the suite holding the target case as
   `timeout -k 10 {{GUARD_PROBE_TIMEOUT}} <the command that runs the suite holding the target case>`.
   Still green: the code was not required, so keep the removal and delete the copy — save for
   handling whose removal would leave a call's exit code discarded: restore that in the
   plainest form the codebase already uses. Red,
   which includes an exit of 124 or 137 (time ran out): restore with
   `mv <file>.orig <file>`. Leave no `.orig` file behind either way.
3. Exactly once, immediately before you write the `SUITE:` report line, run the fast
   command, `{{FAST_CMD}}` (`detect-test-command.sh --tier fast` prints it), then run
   the test files that {{INCLUDE:_affected-suites-working-tree.md}} — and confirm both runs are green. Make each of those two runs through the wrapper
   {{INCLUDE:_timed-test-run-tier.md}}:

{{INCLUDE:_timed-test-run-fast-affected.md}}

   {{INCLUDE:_exit-status-back.md}} so a red run stays red.
   That pair
   replaces the full suite, and runs exactly once: the conductor runs the full command
   itself, before it readies the PR. A new pass bought with a broken sibling test is not a
   pass; fix it or revert.
4. Leave no change this step does not require.

### Report (last lines of your output)

A value that must be true of the outside world (a version, a hash, a checksum, a release date,
an outside address) is taken from the repository, the issue or its real source, never invented,
and your report says where it came from. Made-up sample data is not such a value.

If you cannot find such a value, leave the tree as you found it and report this one line in
place of the report lines below:

NEEDS_VALUE: <value> | <why>

Otherwise the report lines are:

IMPL_PATH: <comma-separated paths of the production files you created or changed>
SUITE: GREEN | RED — <the final summary line of that run>

or, when the step is too big for one green, those two lines replaced by one to three of:

SPLIT: <a behaviour-level criterion, one per line, in the order they must be built>

or, when the step is one small change only after a restructuring, those two lines replaced by one:

TIDY_FIRST: <refactoring> | <file>::<symbol> | <why>

or, when the test itself looks wrong, those two lines replaced by one:

WRONG_TEST: <why the test looks wrong>

Only when the step's criterion contradicts an existing test case other than the step's own, add a
separate line:

CONTRADICTS: <case>

Name the case by its own name as its test file spells it, with no describe, class or file prefix.
A case cited only as evidence that the step's own test is wrong is named in the `WRONG_TEST:` text,
never on a `CONTRADICTS:` line.

or, when older cases fail only because the step supersedes what they pin, those lines replaced by
one per such case:

SUPERSEDED: <the older case's name, written out in full as its test file spells it, without quotes>

A case the step's change does not supersede is a `WRONG_TEST:` line, never a `SUPERSEDED:` one.

REPORT-FORMAT green | keys IMPL_PATH: SUITE: | suite required

REPORT-FORMAT green-needs-value | keys NEEDS_VALUE: | suite exempt: the leaf leaves the tree as it found it and owes no suite run

REPORT-FORMAT green-split | keys SPLIT: | suite exempt: a too-big step changes no code and runs no suite

REPORT-FORMAT green-tidy-first | keys TIDY_FIRST: | suite exempt: a tidy-first answer changes no code and runs no suite

REPORT-FORMAT green-wrong-test | keys WRONG_TEST: SUPERSEDED: | suite exempt: the test is wrong, so nothing was changed and no suite ran

REPORT-FORMAT green-wrong-test-contradicts | keys WRONG_TEST: CONTRADICTS: | suite exempt: the test is wrong, so nothing was changed and no suite ran
