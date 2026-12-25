# Plan for #6284 — Keep two metrics tables inside the code that reads them

- [ ] Move Statements into Function: in `skills/tdd/scripts/veri/metrics.py` the module-level tables `LANE_EVENTS` and `JSON_KEYS` each move into the one function that reads it, `journal_fields` and `json_row`, their contents and both functions' results unchanged, `JSON` staying at module level; predicate `! grep -nE '^(LANE_EVENTS|JSON_KEYS)\b' skills/tdd/scripts/veri/metrics.py` exits 1 before and 0 after ⟦criterion 1⟧
- [ ] No test's assertion changes: the branch's diff touches no file under `skills/tdd/scripts/tests/` ⟦diff-checked⟧ ⟦criterion 2⟧
- [ ] `make test` passes ⟦full-suite⟧ ⟦criterion 2⟧
