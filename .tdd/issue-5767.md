# Plan for #5767 — PRD 052.3: prune test_wait_ci.py's rename-coupled cases

- [x] `test_4332_a_no_checks_pr_under_ci_on_pr_0_exits_0_with_stderr_naming_has_no_checks_the_text_pr_ready_wait_reads` in `skills/tdd/scripts/tests/py/unit/test_wait_ci.py` still drives `wait_ci` through `run_cli` but asserts the literal stderr text `has no checks` instead of reading `pr_ready_wait.NO_CHECKS` (its `importlib` import of `veri.pr_ready_wait` dropped), so the issue's rename check on `pr_ready_wait:NO_CHECKS` passes; no production change ⟦diff-checked⟧ ⟦criterion 1⟧
- [ ] Outside `skills/tdd/scripts/tests/` the branch's diff adds no line save import lines: the run changes no production file ⟦diff-checked⟧ ⟦criterion 2⟧
- [ ] No top-level name or module under `skills/tdd/scripts/veri/` is deleted by the run while code still names it: the run deletes nothing there ⟦diff-checked⟧ ⟦criterion 3⟧
- [ ] No case is deleted from `skills/tdd/scripts/tests/py/unit/test_wait_ci.py` (its one rename-coupled case is rewritten, not deleted), so the PR body owes no deleted-case entry and says so ⟦diff-checked⟧ ⟦criterion 4⟧
