# Plan for #5761 — PRD 052.3: prune test_suite_red_resume.py's rename-coupled cases

- [x] In `skills/tdd/scripts/tests/py/unit/test_suite_red_resume.py`, the case `test_insert_appends_a_step_that_ledger_steps_has_mark_skill_edit_finds_so_graded_changed_does_not_bail_it_3009` checks the inserted step through `veri.ledger_steps`'s entry point (`run_cli` with `["has-mark", "skill-edit"]` and the ledger on stdin, exit 0) instead of calling `has_mark` directly, so renaming `has_mark` in `add_ledger_step` and `ledger_steps` leaves the file passing; test-only, no production change ⟦diff-checked⟧ ⟦criterion 1⟧
- [x] Outside `skills/tdd/scripts/tests/` and `.tdd/` the branch's diff adds no line except an import line ⟦diff-checked⟧ ⟦criterion 2⟧
- [x] No top-level name or module the branch deletes from `skills/tdd/scripts/veri/*.py` is still named by code ⟦diff-checked⟧ ⟦criterion 3⟧
- [ ] Every case the branch deletes from `skills/tdd/scripts/tests/py/unit/test_suite_red_resume.py` is named in the PR body with the entry-point case pinning its behaviour or the production code deleted with it (none is deleted: the one coupled case is rewritten) ⟦diff-checked⟧ ⟦criterion 4⟧
