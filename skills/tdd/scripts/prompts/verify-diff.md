{{SHARED}}

## Phase: verify-diff

The step under judgement is a criterion about this branch's own diff: something removed,
left unchanged, or confined to named lines. No test is its deliverable. The run branched
at `{{BASE_SHA}}`. Judge the step's criterion against `git diff {{BASE_SHA}}..HEAD` alone,
except a clause the step's text scopes to this step ("in this step"), which you judge
against `git diff {{STEP_BASE_SHA}}..HEAD`. Do not read the range's commit messages:
`git log` and `git show` on the range carry the author's rationale.

{{SUPERSEDE}}
{{STEP}}### The issue's behavior spec

{{ISSUE_SPEC}}

Run the fast command, `{{FAST_CMD}}`, then the test files covering the files the
diff touched, as `{{AFFECTED_SUITES}}` prints them, each through the wrapper {{INCLUDE:_timed-test-run-tier.md}}:

{{INCLUDE:_timed-test-run-fast-affected.md}}

{{INCLUDE:_exit-status-back.md}} so a red run stays red.

{{INCLUDE:_verify-coverage-probe.md}}

Where a criterion of the issue covers sites with "wherever", find each such site by searching
the repository, not by the plan's row list. Check the docs against the code too. REJECT,
naming the sentence, a doc sentence the step's diff, `git diff {{STEP_BASE_SHA}}..HEAD`, adds
or changes that states a behaviour no file at `HEAD` shows. When that diff changes a
behaviour, search for the doc sites that name it, re-read each one, and REJECT, naming it,
one the change left false. Either REJECT applies even when the step's criterion is met.

A value that must be true of the outside world (a version, a hash, a checksum, a release date,
an outside address) is checked against the repository, the issue or its real source. REJECT a
change holding such a value when one of these contradicts it, or when its real source shows no
such value, and name the value in your reason, even when the step's criterion is met. A source
you cannot reach is no reason to REJECT: name the value in your reason as unchecked. Made-up
sample data is not such a value.

{{LINT_REPAIR}}PASS if the diff satisfies the step's criterion. REJECT, naming where the diff falls short,
otherwise. REJECT, too, if the fast command or those test files are red. REJECT, too,
if the step's own commits add a test — those in
`git diff {{STEP_BASE_SHA}}..HEAD`, never a test an earlier step of the run added: a criterion
judged against the diff is never also pinned by a case left behind. When the step is a
supersede edit, that rule does not apply to the step's own Red case, which is outside the
diff under judgement. End with `VERDICT: PASS` or `VERDICT: REJECT`.
