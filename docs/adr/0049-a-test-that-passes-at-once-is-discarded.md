# A test that passes at once is discarded

This **replaces** [ADR 0045](0045-a-planned-passes-at-base-step-is-pinned-without-a-bail.md), and the
rule of [ADR 0048](0048-veri-judges-an-already-passing-test-inside-the-run.md) that a passing test is
kept (PRD 070 D1).

## Context

When a plain step's new test passed before any code was written, the run kept and committed it. The
owner's rule is that no unit test is written after its code: such a test drives nothing new and makes
the suite harder to change. In the 15 runs started after #6660 landed (read 2026-12-31), 23 new tests
passed at once, against about 111 that failed first.

## Decision

- A plain step's test that passes at once is discarded once verify-pin has judged it, and the step is
  retired. The code that made it pass is kept, unless this run wrote it ahead of the test: such code is
  deleted and written again test first
  ([ADR 0050](0050-code-written-ahead-of-its-test-is-written-again.md)).
- verify-pin still judges the test first: its PASS, or its recorded skip, is the proof that the
  criterion holds. A REJECT is revised as before.
- The step's comment names the discarded test and says whether the code was there before the run, was
  written by this run, or could not be told.
- No plan mark asks for a passing case: the one ADR 0045 introduced is gone, with verify-plan's rules
  on it, and no step is planned to add a case for behaviour the code already gives.
- Unchanged: `HOLDS`, `⟦replaces-case⟧` and `⟦ci-repair⟧` steps, a legacy region's pins, a
  refactoring's cover, and the rejection of a passing test on `⟦replacement⟧` and red/green
  `⟦branch-repair⟧` steps.

## What stays from ADR 0048

veri still judges an already-passing test inside the run: `fails-at-base.sh` exit 1 and exit 2 go on
to verify-pin as exit 0 does, and no run bails `criterion-already-met`.
