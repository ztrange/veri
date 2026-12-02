# Plan for #4996 — develop-exhausted has no answer for a known fix: a leaf that names the exact fix still bails

- [ ] `skills/tdd/scripts/prompts/develop-exhausted.md` offers the fix answer (a `FIX:` line stating a concrete change the step's phase may make, never beside SPLIT:/NEEDS_USER:/STEP_AHEAD:) and declares `FIX:` in its REPORT-FORMAT keys, rewording XH7 and adding XH<next> ⟦skill-edit⟧ ⟦criterion 3⟧
- [ ] `exhausted-outcome.sh --fix` exits 0 and prints the statement when the develop-exhausted output's only answer is a `FIX:` line, pinned by a case in skills/tdd/scripts/tests/py/unit/test_exhausted_outcome.py that fails on the current code ⟦criterion 1⟧
- [ ] `exhausted-outcome.sh --fix` exits 3 printing nothing when the output holds no `FIX:` line, pinned in skills/tdd/scripts/tests/py/unit/test_exhausted_outcome.py ⟦criterion 1⟧
- [ ] `exhausted-outcome.sh --fix` exits 2 when a `FIX:` line sits beside a `SPLIT:`, `NEEDS_USER:` or `STEP_AHEAD:` line, pinned in skills/tdd/scripts/tests/py/unit/test_exhausted_outcome.py ⟦criterion 1⟧
- [ ] `skills/tdd/REVISE.md`'s exit-3 branch reads `exhausted-outcome.sh --fix` once `--step-ahead` exits 3; on exit 0 it launches exactly one more `revise-green` attempt whose prompt carries the fix statement, once per step, and a second exhaustion bails as today ⟦skill-edit⟧ ⟦criterion 2⟧
