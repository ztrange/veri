# Plan for #5261 — step_cost.py: move LOG and USAGE into the functions that read them

- [ ] Move Statements into Function: the module-level `USAGE` in `skills/tdd/scripts/veri/step_cost.py` moves into `main`, its only reader, with its text unchanged; predicate `PYTHONPATH=skills/tdd/scripts/veri python3 -c 'import step_cost as s; assert not hasattr(s, "USAGE")'` exits 1 before and 0 after ⟦criterion 1⟧
- [ ] Move Statements into Function: the module-level `LOG` in `skills/tdd/scripts/veri/step_cost.py` moves into `step_costs`, its only reader, the unreadable-log message unchanged; predicate `PYTHONPATH=skills/tdd/scripts/veri python3 -c 'import step_cost as s; assert not hasattr(s, "LOG")'` exits 1 before and 0 after ⟦criterion 1⟧
- [ ] `step-cost.sh`'s usage line and its unreadable-log message are unchanged: `make test TESTS="skills/tdd/scripts/tests/py/unit/test_step_cost.py skills/tdd/scripts/tests/py/unit/test_missing_argument_cli.py"` exits 0 ⟦full-suite⟧ ⟦criterion 2⟧
