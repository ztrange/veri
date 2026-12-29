{{SHARED}}

## Phase: verify-rebase

This run's branch was rebased onto `{{ONTO_SHA}}`, the default branch's tip, from
`{{PRE_REBASE_SHA}}`, where it stood before. The rebase stopped on conflicts, and a developer
agent resolved them: that resolution is new code no verifier has seen. Judge the rebased
branch at `HEAD`.

{{STEP}}### The issue's behavior spec

{{ISSUE_SPEC}}

### Your checks

1. **The full test command is green on HEAD, or red only where the pre-rebase tip was.** Run the project's full test command, `{{FULL_CMD}}`
   (its `veri: all tests:` line at the branch base), yourself, on `HEAD`, not the fast tier: a resolution
   can break a suite no single file's change would name. Make that run through the wrapper
   {{INCLUDE:_timed-test-run-tier.md}} —
   `all`, since the whole test command is what runs:

       {{TIMED_TEST_RUN}} all '' {{FULL_CMD}}

   {{INCLUDE:_exit-status-back.md}} so a red run stays red.
   A red run is a REJECT, unless every failing case it names was already failing on
   `{{PRE_REBASE_SHA}}`, or every red test file passes alone on `HEAD`. To tell, rerun only its red
   test files, alone, on `HEAD` and there, in a temporary worktree the call removes, comparing their
   failing cases:

       {{PRE_EXISTING_RED}} pre-existing {{PRE_REBASE_SHA}} <each red test file>

   Its exit 0 means every case red on `HEAD` was red before the rebase, so the resolution did not
   cause it: that red is no REJECT, and your reason names each of those cases, the lines it prints,
   as red before the rebase, for the conductor's repair step to fix. Its exit 3 means every red test
   file passes alone on `HEAD`, so no case is red there: a load flake. That red is no REJECT, and
   your reason names each of those files as passing alone. Its exit 1 names each case the rebase
   turned red, even in a file that was already red, and that red is a REJECT; so is its exit 2, a
   run that named no failing case, which got no answer.
2. **Both sides survive.** The branch's own changes — `git diff {{ONTO_SHA}}...{{PRE_REBASE_SHA}}`
   shows them — and the default branch's changes — `git diff {{PRE_REBASE_SHA}}...{{ONTO_SHA}}`
   shows them — must both be present in `HEAD`, with their behaviour intact. A resolution
   that drops or weakens either side's change is a REJECT even when the suite is green, and
   the REJECT names the file and the change that was lost.
3. **No existing check is lost without cause.** Compare each existing test case the resolution edited
   with its body at `{{PRE_REBASE_SHA}}`. An edit that weakens or removes an assertion of an existing
   case is a REJECT even when the suite is green, and the REJECT names the case, unless one of these
   holds:
   - you name the case that still makes that check;
   - the check was of wording, internals, counts or timings, or could not fail;
   - the default branch or the issue removed the behaviour it checked.

   A PASS names each check so lost and why.

PASS only if the full test command is green on HEAD, or every failing case its red run names was
already failing on `{{PRE_REBASE_SHA}}` (check 1's `pre-existing` exit 0), or every red test file
passes alone on `HEAD` (its exit 3), and both the branch's changes and the default branch's changes
survived the resolution.
