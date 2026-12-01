# Plan for #4916 — suite_red_resume.GRADE_SUITES names two test files that no longer exist

- [ ] A case asserts that every basename in `GRADE_SUITES` (`skills/tdd/scripts/veri/suite_red_resume.py`) names an existing test file under `skills/tdd/scripts/tests/py/`, searched recursively so `unit/` counts; it fails when a basename names no file (both names exist under `tests/py/unit/` today, so the case is expected to pass against the unmodified code) ⟦criterion 1⟧
- [ ] `suite-red-resume.sh insert` given a branch red file naming only an existing `GRADE_SUITES` suite (`test_prd_015_prose_signed.py`) treats the red as graded-only and plans a `⟦skill-edit⟧` step naming a unit `prose_owed.owed_listed()` lists as owed ⟦criterion 2⟧
