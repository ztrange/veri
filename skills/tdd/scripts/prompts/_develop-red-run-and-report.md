2. **Predict the failure before you run anything.** Read the case you just wrote against
   the production code it will run against, and write — to `.tdd/red-prediction.md`, before
   you run any suite — which assertion fires first and the observed-versus-expected values it
   fires on. You may add the shape of the message the suite will print, but only as a hint: the
   run is not compared on the message. It is formed from the test and the code,
   never from the output: a prediction written after the run is a transcription of it, and
   answers nothing.
3. Run the test files {{INCLUDE:_affected-suites-working-tree.md}} — not the full suite, and not one suite picked by hand — against the **unmodified** production code, and record whether
   the new case FAILS or PASSES. The only question this phase asks is whether that one case
   fails; the suite holding the new case is among those it prints, and the others read the
   same files, and must stay green. Run one suite through
   {{INCLUDE:_run-suite-lead.md}} suite, {{INCLUDE:_develop-run-suite-same-way.md}}
   the test command above and say so in your report.
   Make that run through the wrapper {{INCLUDE:_timed-test-run.md}}
   and names the tier it belongs to:

       {{TIMED_TEST_RUN}} changed '<the test files {{AFFECTED_SUITES}} printed>' <the command that runs them>

   {{INCLUDE:_exit-status-back.md}} so a red run stays red —
   and red is the answer this phase is after.
   Save that run's output to `.tdd/red-run-output.txt`, the file `red-divergence.sh` dates your
   prediction file against.
4. **Compare what it printed against what you predicted**, and report which it was.
   *Matched* means the same assertion fired on the same observed and expected values,
   whatever the message text says. *Diverged* means a different assertion, different
   values, or a different kind of failure (an error where you predicted an assertion, or
   the reverse). *Matched* — carry on. *Diverged* — the test is the suspect, not the prediction: the case
   failed for a reason you did not write it to catch, which is how a typo'd fixture path, a
   helper this suite does not have, or an assertion on the wrong value all reach Green
   looking red. Revise the **test**, predict again and re-run, until the observed failure is
   the predicted one or you can say precisely why the two cannot be reconciled. Never adjust
   the prediction to fit what you saw — that is the whole of the discipline.
5. **There are three answers: `FAILS`, `PASSES` and `HOLDS`.** `FAILS`: the case fails
   against the unmodified code. `PASSES`: the case you wrote passes there, and is reported as it
   stands, production code left untouched. `HOLDS`: existing tests already cover the criterion,
   named on `COVERING_TESTS:`; report it only when no file changed. **Each answer is acceptable,
   and must be reported truthfully**: a criterion that earlier work already satisfies has a
   dedicated path. Do not bend the test to force a failure.
6. Leave no change to any file other than the test file, and no change in it outside the named case.

### Report (last lines of your output)

A value that must be true of the outside world (a version, a hash, a checksum, a release date,
an outside address) is taken from the repository, the issue or its real source, never invented,
and your report says where it came from. Made-up sample data is not such a value.

If you cannot find such a value, leave the tree as you found it and report this one line in
place of the report lines below:

NEEDS_VALUE: <value> | <why>

Otherwise the report lines are:

TEST_PATH: <path of the test file, or NONE on UNTESTABLE>
TARGET_TEST: <the exact case name string you used, or NONE on UNTESTABLE>
AGAINST_UNMODIFIED: FAILS | PASSES | HOLDS | UNTESTABLE
COVERING_TESTS: <HOLDS only — 1 to 5 ids of the existing tests that cover the criterion, separated by ` | ` (space, pipe, space), each a tracked path or `<path>::<node>` kept whole with its spaces>
WHY: <UNTESTABLE only — which rule (1, 2 or 3) the only available test would break, and why>
FAIL_OUTPUT: <the failure line from the unmodified code, or NONE when the case passes>
PREDICTED_FAILURE: <the missing name, when the predicted failure is an error on the name the step introduces rather than an assertion; otherwise the assertion and the observed and expected values it fires on, plus the message shape only as a hint the run is not compared on — as predicted before running>
PREDICTION: MATCHED | DIVERGED
PREDICTION_NOTE: <on DIVERGED, what actually happened and why it could not be reconciled>
SETUP: <n> | <what> — <n> the number of stubs, fakes, spies and fixtures the case needed beyond the code under test (0 when none), <what> naming them (`none` when 0)

On `HOLDS` leave out the `TEST_PATH:` and `FAIL_OUTPUT:` lines: no test file was written and none failed.

REPORT-FORMAT red | keys TEST_PATH: TARGET_TEST: AGAINST_UNMODIFIED: COVERING_TESTS:? WHY: FAIL_OUTPUT: PREDICTED_FAILURE: PREDICTION: PREDICTION_NOTE: SETUP:? | suite exempt: a red step's test is meant to fail
REPORT-FORMAT red-needs-value | keys NEEDS_VALUE: | suite exempt: the leaf leaves the tree as it found it and owes no suite run
