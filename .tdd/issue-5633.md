# Plan for #5633 — Refactor: one reader of the `<main>/.tdd/wt/<n>` layout, in run_dir.py

- [ ] Remove Duplicate (Inline Function): `redaction._sensitive` takes the main tree from `run_dir.main_of_worktree` (redaction.py imports `run_dir`) and `redaction._main_of_worktree` is deleted; predicate, false before and true after: `! grep -n 'def _main_of_worktree' skills/tdd/scripts/veri/redaction.py && grep -q 'run_dir.main_of_worktree' skills/tdd/scripts/veri/redaction.py` ⟦criterion 2⟧
- [ ] After the branch's diff, exactly one module under `skills/tdd/scripts/veri/` reads the `.tdd/wt` layout and it is `run_dir.py`: `test "$(grep -l '"wt"' skills/tdd/scripts/veri/*.py | tr '\n' ' ')" = "skills/tdd/scripts/veri/run_dir.py "` holds ⟦diff-checked⟧ ⟦criterion 1⟧
- [ ] The branch's diff adds no import of `redaction` to `run_dir.py`, so no import cycle returns: `! grep -nE '^\s*(import|from)\s+redaction' skills/tdd/scripts/veri/run_dir.py` holds ⟦diff-checked⟧ ⟦criterion 3⟧
