# Plan for #5331 — Cover the behaviour #5252 refactors

- [x] `fused_step.refresh` writes each `record-refreshed` event with `new=` holding exactly the value the key was rewritten to (a case in `unit/test_fused_step.py` reading the event log, red if `new=` gains a trailing "X"; no production change) ⟦criterion 1⟧
- [ ] `fused_step.gain` writes each `record-refreshed` event with `new=` holding exactly the value it added (a case in `unit/test_fused_step.py` reading the event log, red if `new=` gains a trailing "X"; no production change) ⟦criterion 1⟧
