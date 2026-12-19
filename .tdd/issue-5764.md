# Plan for #5764 — PRD 052.3: prune test_tick_ledger.py's rename-coupled cases

- [x] In `skills/tdd/scripts/tests/py/unit/test_tick_ledger.py`, the case `test_5252_after_write_of_an_already_holds_tick_returns_the_exit_code_of_its_event_write_when_it_fails` no longer patches `tick_ledger.tick_added` (the ledger's directory holds no added-steps record, so the real call writes nothing), keeping its assertion that the event write's exit code 2 is returned, so renaming `tick_added` in `tick_ledger` leaves the file passing; test-only, no production change ⟦diff-checked⟧ ⟦criterion 1⟧
- [ ] Outside `skills/tdd/scripts/tests/` and `.tdd/` the branch's diff adds no line except an import line ⟦diff-checked⟧ ⟦criterion 2⟧
- [ ] No top-level name or module the branch deletes from `skills/tdd/scripts/veri/*.py` is still named by code ⟦diff-checked⟧ ⟦criterion 3⟧
- [ ] Every case the branch deletes from `skills/tdd/scripts/tests/py/unit/test_tick_ledger.py` is named in the PR body with the entry-point case pinning its behaviour or the production code deleted with it (none is deleted: the one coupled case is rewritten) ⟦diff-checked⟧ ⟦criterion 4⟧
