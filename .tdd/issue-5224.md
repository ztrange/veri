# Plan for #5224 — case_reader live_titles strips /* */ inside string literals, hiding JS test titles

- [x] `live_titles` (and so `file_defines`) still finds a JS test title that sits between a string literal holding `/*` (as in `'https://x/**'`) and a later string literal holding `*/` (as in `'**/y'`), in a small unit case in `skills/tdd/scripts/tests/py/unit/test_case_reader.py` ⟦criterion 1⟧ ⟂ refactor pending
- [ ] `live_titles` still does not find a JS test title that sits inside a real `/* … */` block comment, in a small unit case in `skills/tdd/scripts/tests/py/unit/test_case_reader.py` ⟦criterion 2⟧
