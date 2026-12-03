# Plan for #4986 — affected-suites.sh never lists the unit tree audits a change can break

- [x] A range changing only a file outside `skills/tdd/scripts/veri/` (a `.sh` shim) does not list `tests/py/unit/test_index_names_match_use.py` (a case in `tests/py/unit/test_affected_suites.py`) ⟦criterion 1⟧
- [x] In veri's own tree, a range changing only `skills/tdd/scripts/veri/<m>.py` makes affected-suites list `skills/tdd/scripts/tests/py/unit/test_index_names_match_use.py` (a case in `tests/py/unit/test_affected_suites.py` in the style of `test_main_also_lists_the_pyflakes_gate_case_for_a_changed_veri_module`) ⟦criterion 1⟧
- [ ] In veri's own tree, a range changing only `skills/tdd/scripts/veri/README.md` makes affected-suites list `skills/tdd/scripts/tests/py/unit/test_index_names_match_use.py` (a case in `tests/py/unit/test_affected_suites.py`) ⟦criterion 1⟧
- [ ] In veri's own tree, a range changing only a `skills/tdd/scripts/tests/py/test_*_process.py` file makes affected-suites list `skills/tdd/scripts/tests/py/unit/test_local_stub_scripts.py` (a case in `tests/py/unit/test_affected_suites.py`) ⟦criterion 2⟧
- [ ] A range changing only a `skills/tdd/scripts/veri/<m>.py` module, no test file, does not list `tests/py/unit/test_local_stub_scripts.py` (a case in `tests/py/unit/test_affected_suites.py`) ⟦criterion 2⟧
- [ ] In veri's own tree, a range changing only a `skills/tdd/scripts/tests/py/unit/test_*.py` file makes affected-suites list `skills/tdd/scripts/tests/py/unit/test_local_stub_scripts.py` (a case in `tests/py/unit/test_affected_suites.py`) ⟦criterion 2⟧
