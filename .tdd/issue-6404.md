# Plan for #6404 — A run idles up to 10 minutes after a step has ended

- [x] refactor_half.main, driven in-process on a ledger with a green tick in its history, prints to stdout no NUL byte and none of the ledger patches that fused_step.green_tick reads from its git log ⟦criterion 1⟧ ⟂ refactor pending
- [ ] refactor_half.main, driven in-process on a ledger with a green tick in its history, still prints the line that names green_tick's inner git log call and its exit code (`exit 0`) ⟦passes-at-base⟧ ⟦criterion 2⟧
- [ ] when green_tick's inner git log exits non-zero, refactor_half.main, driven in-process, still stops there with that exit code, its last line `stopped at 1` naming the git log call and its exit code, and launches no leaf ⟦passes-at-base⟧ ⟦criterion 2⟧
- [ ] the cases that already pin which commit green_tick finds, in skills/tdd/scripts/tests/py/unit/test_refactor_half.py and skills/tdd/scripts/tests/py/unit/test_step_close.py, are left unedited by the branch, which only adds cases beside them ⟦diff-checked⟧ ⟦criterion 3⟧
