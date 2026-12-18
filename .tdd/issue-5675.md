# Plan for #5675 — PRD 052.3: prune test_issue_decisions.py's rename-coupled cases

- [x] In `skills/tdd/scripts/tests/py/unit/test_issue_decisions.py`, the `decisions` fixture fakes the gh login through `github.authenticated_login` (the public name `github.trusted_comment` reads through) instead of `github._trusting_login`, so all 17 cases pass with `github._trusting_login` renamed in its module only; edit only that fixture line, no production change, no case deleted or added ⟦diff-checked⟧ ⟦criterion 1⟧
- [x] Outside `skills/tdd/scripts/tests/` the branch's diff only deletes lines, save import lines (the run changes nothing outside the test file) ⟦diff-checked⟧ ⟦criterion 2⟧
- [x] No top-level name or module under `skills/tdd/scripts/veri/` is deleted by the run while still named by code (the run deletes none) ⟦diff-checked⟧ ⟦criterion 3⟧
- [x] No case is deleted from `skills/tdd/scripts/tests/py/unit/test_issue_decisions.py`, so the PR body owes no deleted-case list and says so ⟦diff-checked⟧ ⟦criterion 4⟧
- [ ] fix the implementation-coupled case skills/tdd/scripts/tests/py/unit/test_issue_decisions.py::test_issue_4073_bad_arguments_exit_2_with_the_usage: the expected stderr is `issue_decisions.USAGE`, read from the code under test rather than written out literally; edit only that case, no production code ⟦test-quality⟧ ⟦diff-checked⟧ ⟦added⟧ ⟦criterion 4⟧
