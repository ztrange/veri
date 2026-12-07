# Plan for #5354 — develop-green prompt: a compound fast command escapes timed-test-run.sh at its first &&

- [x] A develop-green prompt built by `build-develop-prompt.sh` with the fast command `npm run lint && npm run typecheck && npm test` shows its `timed-test-run.sh fast ''` line as one wrapped command (`sh -c '<fast command>'`), so following the line literally runs all three parts under `timed-test-run.sh` ⟦criterion 1⟧ ⟂ refactor pending
- [ ] A develop-green prompt built with a fast command holding no shell operators (`make unit`) renders its `timed-test-run.sh fast ''` line exactly as before, unwrapped ⟦criterion 2⟧
