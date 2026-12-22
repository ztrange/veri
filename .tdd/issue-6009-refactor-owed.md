### `refactor-owed.sh render` prints no line for a `taken | <candidate>` row of the owed file, so a candidate taken up in the run shows only as its own bullet under its step; `USAGE` stays unchanged in this step; pinned by a fast-tier case in `skills/tdd/scripts/tests/py/unit/test_refactor_owed.py`
- Long Function: Extract Function — `render` in `skills/tdd/scripts/veri/refactor_owed.py` has a 37-line body; extract the loop that splits the owed lines into kept and test-only
- Duplicated Code: Extract Function — `write` and `clear` in `skills/tdd/scripts/veri/refactor_owed.py` repeat the same `except OSError` block (print the file and `strerror`, return 1, then return 0); extract one helper for reporting the error
- Magic Literal: Replace Magic Literal — name the step-heading prefix `"### "`, written out in `append` and `render` of `skills/tdd/scripts/veri/refactor_owed.py`
- Magic Literal: Replace Magic Literal — name the bullet prefix `"- "` and its width `2` (`line[2:]`), written out repeatedly in `render` and `structural_lines` of `skills/tdd/scripts/veri/refactor_owed.py`
- test-only | Large Module: Extract Class — split `skills/tdd/scripts/tests/py/unit/test_refactor_owed.py`, which is 824 lines
- test-only | Long Function: Extract Function — `test_main_answers_every_refactor_owed_contract_case_outside_the_floor_as_the_bash_suite_asserts` has a 90-line body
