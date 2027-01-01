# Code written ahead of its test is deleted and written again

This **narrows** the rule of [ADR 0049](0049-a-test-that-passes-at-once-is-discarded.md) that the code
behind a discarded test is kept (PRD 070 D1).

## Context

A run sometimes writes more code than the open test asks for. The next step's test then passes at
once, and ADR 0049 discards it, so that code stays with no test and was never driven by one. Of the 23
new tests that passed at once in the 15 runs started after #6660 landed (read 2026-12-31), 18 covered
code written earlier in the same run.

## Decision

- Code a run wrote ahead of its test is deleted, and then written again with a failing test first.
- "This run wrote it" is `fails-at-base.sh` exit 0. On exit 1, and on exit 2 (no answer), the test is
  discarded and nothing is deleted, since a deletion could take out code from before the run.
- After verify-pin's PASS, or its recorded skip, one `⟦early-code⟧ ⟦diff-checked⟧` step is inserted
  before the open step, which stays open and runs its Red again afterwards.
- Only code that can go with every existing test green is early. Its developer adds no test and commits
  nothing when there is none, and a blind verifier rejects any other change.
- At most once per step: a test that passes again is discarded and the step retired. The ledger's
  `⟦early-code⟧` step is the record, so this holds after a resume.

## Consequences

- Such a step costs a deletion leaf, its verifier and a second Red.
- The insertion posts no comment: the comment that gives `fails-at-base.sh`'s answer is the step's
  retire comment, posted only if the step is later retired.
