# veri judges an already-passing test inside the run

Its rule that a passing test is kept is replaced by [ADR 0049](0049-a-test-that-passes-at-once-is-discarded.md).

PRD 064 D1 **replaces** PRD 050 D13: a plain step whose `PASSES` case also passes at the branch base
no longer bails `criterion-already-met` to `vjudge`. A blind verifier, verify-pin, settles it inside
the run.

## Context

PRD 064: a new test that passed at once was checked against the code from before the run, and the run
stopped when it passed there too or the check gave no readable result. That was 37 of the 52 test
stops from 2026-12-23 to 2026-12-26, 21 of them only because the result could not be read; the eight
recorded rulings all kept the test. The owner ruled that veri settles a question about a test.

## Decision

- `fails-at-base.sh` still runs, but its exit 1 and its exit 2 both go on to verify-pin, as its exit 0
  does.
- The step's pin comment says when the test passed before the run too, or when the check gave no
  result.
- verify-pin rejects a redundant added test, naming the existing case; the revise leaf deletes the
  test and reports `HOLDS` with that case.

## What changes in ADR 0045

- Its bail for unmarked steps is gone: a marked and an unmarked step take the same route to
  verify-pin.
- The `.tdd/issue-<n>-already-met-accepted` record no longer decides that route.
- `⟦passes-at-base⟧` stays a plan mark, and verify-plan's rules on it stay.

## Consequences

- No run on this veri bails `criterion-already-met`. A run on an older veri still can, and `vbail`
  resumes it on the newest skill.
- Whether an already-passing test is kept rests on verify-pin's verdict; the owner reads it in the pin
  comment instead of being asked.
