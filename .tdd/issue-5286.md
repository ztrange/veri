# Plan for #5286 — verify-refactor's check 4 guards only earlier steps' frozen cases, so a rewrite of the current step's assertions passes and rerecord-refactored bails needs-user

- [x] Check 4 of `skills/tdd/scripts/prompts/verify-refactor.md` covers a case frozen at any step, the current step's own case included, graded by the issue's VF19 reword row ⟦skill-edit⟧ ⟦criterion 1⟧
- [x] fix the CI failure: skills/tdd/scripts/tests/py/test_prd_014_1_removals.py — FAILED test_no_tracked_file_outside_the_record_names_the_removed_scripts - assert (0 == 1) ⟦ci-repair⟧ ⟦criterion 1⟧ ⟂ refactor pending
