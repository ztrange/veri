# Plan for #6448 — A refactor budget of 0 makes every step stop and be closed by hand

- [x] With `VERI_REFACTOR_BUDGET=0` (`refactor-budget.sh 0` exits 3, so no refactor leaf is launched) and no `.tdd/develop-refactor.out`, `refactor-half.sh` settles the step with exit 0, where `comment.sh <n> refactor` exits 2 for want of that report as the real one does ⟦criterion 1⟧ ⟂ refactor pending
- [ ] With a budget above 0, a launched refactor leaf whose report `.tdd/develop-refactor.out` is missing still stops `refactor-half.sh` with exit 2; no production change ⟦passes-at-base⟧ ⟦criterion 2⟧
- [ ] The `refactor-half.sh` entry of `skills/tdd/SCRIPTS.md` says what the half does about the Refactor comment when the budget is 0 and no leaf ran, as the code on this branch does it; only that entry changes ⟦diff-checked⟧
