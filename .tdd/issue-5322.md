# Plan for #5322 — skill-edit-half.sh takes a backticked test directory as a pin file

- [x] `skill_edit_half.pins` given a step that backticks a tracked directory under the test tree (e.g. `skills/tdd/scripts/tests/py/`) after the unit returns no entry for that directory, while still returning a tracked test file backticked in the same step; pinned by one small case in `skills/tdd/scripts/tests/py/unit/test_skill_edit_half.py`, red on the current code ⟦criterion 1⟧ ⟂ refactor pending
