# Plan for #5426 — tests-frozen: a later step that only adds cases to the same file invalidates an earlier step's record

- [ ] With an earlier step's frozen record holding a JS/TS `it(…)` case A in a `.test.ts` file, a later step that only adds an `it(…)` case B to that same file after A, leaving A's lines untouched, leaves `tests-frozen.sh check-earlier` passing (exit 0) for the earlier step, pinned by a case in `skills/tdd/scripts/tests/py/unit/test_tests_frozen_check_earlier.py` (no production change outside the frozen check) ⟦criterion 1⟧
