# Plan for #5319 — Cover the behaviour #5250 refactors

- [x] `event.append` called with `journal_only_on_main=True` on a directory that is a main working tree (its `.git` a directory) writes the event line to the issue's journal and creates no `.tdd/events.jsonl` in that directory, so replacing `local = not (journal_only_on_main and main_working_tree(top))` with `local = True` turns the case red; a small in-process case, no production change ⟦criterion 1⟧
- [x] `event.append` called with `journal_only_on_main=True` on a directory whose `.git` is a file (a linked run worktree) still appends the event line to that directory's `.tdd/events.jsonl`; a small in-process case, no production change ⟦criterion 1⟧
