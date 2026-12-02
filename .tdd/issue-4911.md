# Plan for #4911 — tests-frozen.sh refuses a describe-qualified Jest red case (space-joined id) as no longer existing

- [x] `tests-frozen.sh record --red-case <file>::<describe> <it>` (Jest's space-joined full name) for an `it` case the test file defines inside that `describe` is accepted and records, where today it prints `no longer exists` and exits 1 (a small in-process unit case in `skills/tdd/scripts/tests/py/unit/test_tests_frozen.py`) ⟦criterion 1⟧ ⟂ refactor pending
- [ ] `tests-frozen.sh record --red-case <file>::<describe> <it>` whose space-joined `it` title the test file does not define is still refused: it prints `red case … no longer exists` and exits 1 (a small in-process unit case in `skills/tdd/scripts/tests/py/unit/test_tests_frozen.py`) ⟦criterion 2⟧
