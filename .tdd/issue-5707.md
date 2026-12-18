# Plan for #5707 — PRD 052.3: prune test_parallel_conductors_outcome.py's rename-coupled cases

- [x] The fixture in `skills/tdd/scripts/tests/py/unit/test_parallel_conductors_outcome.py` stops monkeypatching `parallel_conductors._parked` (its tmp_path toplevel holds no `.tdd/parked/<n>.md`, so the real check answers not parked), so the file passes with `_parked` renamed in its module only; no production change ⟦diff-checked⟧ ⟦criterion 1⟧
- [x] Outside `skills/tdd/scripts/tests/` the branch's diff adds no line save import lines (it changes no production file) ⟦diff-checked⟧ ⟦criterion 2⟧
- [x] No top-level name or module under `skills/tdd/scripts/veri/` is deleted while still named by code (the branch deletes none) ⟦diff-checked⟧ ⟦criterion 3⟧
- [x] No case is deleted from `test_parallel_conductors_outcome.py`, so the PR body owes no deleted-case list; it states that none was deleted ⟦diff-checked⟧ ⟦criterion 4⟧
