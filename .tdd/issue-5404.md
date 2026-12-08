# Plan for #5404 — run-finished.sh refuses a vish-fallback run: "not-done stale"

- [x] A run whose journal holds `bail`, then `step-added`, then `vish-handback outcome=pr-ready`, with no live conductor (status resolves `stale`) and a ticked ledger, makes `run-finished.sh N` exit 0 and print nothing (the committed stopped and closed handback cases stay red-free and unchanged) ⟦criterion 1⟧
- [x] A run whose journal holds `bail`, then `step-added`, then a `vish-handback` with an outcome other than `pr-ready`, with no live conductor, makes `run-finished.sh N` exit 1 printing `not-done stale` ⟦criterion 2⟧
- [x] A run with no `vish-handback` whose state is `stale` makes `run-finished.sh N` exit 1 printing `not-done stale` ⟦criterion 3⟧ ⟂ retired already holds
