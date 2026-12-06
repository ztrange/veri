# Plan for #5210 — run-finished.sh refuses a vish-fallback PR that vdev says merges like a Done run

- [x] A run whose journal has `vish-handback outcome=pr-ready` after its last `bail`, with a fully ticked ledger and a recorded PR whose body has no unticked ⟦human-owed⟧ line, makes `run-finished.sh <n>` exit 0 printing nothing (it exits 1 printing `not-done bailed` today) ⟦criterion 1⟧ ⟂ refactor pending
- [ ] The same bailed run with `vish-handback outcome=parked` after its last `bail` instead of `outcome=pr-ready` still makes `run-finished.sh <n>` exit 1 printing a line starting `not-done` ⟦criterion 2⟧
- [ ] The same `vish-handback outcome=pr-ready` run with an unchecked ledger step makes `run-finished.sh <n>` exit 1 printing `unchecked <step>`, as a `done` run does ⟦criterion 3⟧
