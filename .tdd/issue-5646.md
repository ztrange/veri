# Plan for #5646 — Cover the behaviour #5633 refactors

- [ ] A run directory inside `<main>/.tdd/wt/<n>` has its main tree's path redacted to `<repo>` too: a string naming a file under the main clone (outside the worktree) comes out as `<repo>/…` from the redaction of that run, so a case goes red when `redaction._main_of_worktree` returns `None`; a small unit case, no production change ⟦criterion 1⟧
