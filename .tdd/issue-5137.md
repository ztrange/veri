# Plan for #5137 — requirements-preflight.sh refuses a launch on the first grade-contradiction reply without a CONTRADICTION: line, never retrying under VERI_NO_VERDICT_RETRIES

- [x] With the grade-contradiction grader replying first without a `CONTRADICTION:` line and then `CONTRADICTION: none`, `requirements-preflight.sh` exits 0 under the default `VERI_NO_VERDICT_RETRIES` (the reply is retried) ⟦criterion 1⟧
- [x] With `VERI_NO_VERDICT_RETRIES=0` and the grader's first reply carrying no `CONTRADICTION:` line, `requirements-preflight.sh` still prints the unit's `the contradiction grader gave no answer` line and exits 2 ⟦criterion 2⟧ ⟂ refactor pending
- [ ] A grade-contradiction grader that never replies with a `CONTRADICTION:` line is launched exactly 1 + `VERI_NO_VERDICT_RETRIES` times (an in-process spy on the leaf launch wrapper, with `VERI_NO_VERDICT_RETRIES=2`), then `requirements-preflight.sh` exits 2 ⟦criterion 3⟧
- [ ] A grade-contradiction leaf that exits non-zero on its first launch and then replies `CONTRADICTION: none` is retried under the default `VERI_NO_VERDICT_RETRIES`, and `requirements-preflight.sh` exits 0
- [ ] A grade-contradiction reply whose `CONTRADICTION:` line is unreadable on the first launch, followed by `CONTRADICTION: none`, is retried under the default `VERI_NO_VERDICT_RETRIES`, and `requirements-preflight.sh` exits 0
