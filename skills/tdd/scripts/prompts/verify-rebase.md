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
   A red run is a REJECT, unless every test file it names was already red on `{{PRE_REBASE_SHA}}`.
   To tell, rerun only those files there, alone, in a temporary worktree the call removes:

       {{PRE_EXISTING_RED}} pre-existing {{PRE_REBASE_SHA}} <each red test file>

   Its exit 0 means every red file was red before the rebase, so the resolution did not cause it:
   that red is no REJECT, and your reason names each of those files as red before the rebase, for
   the conductor's repair step to fix. Its exit 1 names each file the rebase turned red, and that red
   is a REJECT; so is its exit 2, which got no answer.
2. **Both sides survive.** The branch's own changes — `git diff {{ONTO_SHA}}...{{PRE_REBASE_SHA}}`
   shows them — and the default branch's changes — `git diff {{PRE_REBASE_SHA}}...{{ONTO_SHA}}`
   shows them — must both be present in `HEAD`, with their behaviour intact. A resolution
   that drops or weakens either side's change is a REJECT even when the suite is green, and
   the REJECT names the file and the change that was lost.

PASS only if the full test command is green on HEAD, or every test file its red run names was
already red on `{{PRE_REBASE_SHA}}` (check 1's `pre-existing` exit 0), and both the branch's changes
and the default branch's changes survived the resolution.
