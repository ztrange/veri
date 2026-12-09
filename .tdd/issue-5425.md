# Plan for #5425 — test-quality recorder rejects a case whose title has an escaped apostrophe, bailing a finished run

- [ ] A test-quality finding naming a JS case whose single-quoted source title contains an escaped apostrophe `\'` (e.g. `it('shows x while the list\'s first load has not answered', …)`) is recorded, matched against the title with `\'` unescaped to `'`, pinned by a case in `skills/tdd/scripts/tests/py/unit/test_quality_findings.py` ⟦criterion 1⟧
- [ ] A test-quality finding naming a JS case whose double-quoted source title contains an escaped double quote `\"` is recorded, matched against the title with `\"` unescaped to `"`, pinned by a case in `skills/tdd/scripts/tests/py/unit/test_quality_findings.py`
- [ ] A test-quality finding naming a JS case whose source title contains an escaped backslash `\\` is recorded, matched against the title with `\\` unescaped to a single `\`, pinned by a case in `skills/tdd/scripts/tests/py/unit/test_quality_findings.py`
