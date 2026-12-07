# Plan for #5369 — verify-branch MISSING_TEST on a flaky existing test routes a test-only branch-repair to Red, run bails untestable-criterion

- [x] The verify-branch prompt `skills/tdd/scripts/prompts/verify-branch.md` tells the verifier that a defect in an existing test's assertion or wait (a flaky existing test) is a REJECT with a plain reason and no `MISSING_TEST:` line (VB14 reworded) ⟦skill-edit⟧ ⟦criterion 1⟧
