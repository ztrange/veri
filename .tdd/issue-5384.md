# Plan for #5384 — dispatch stalled <n> ignores a live test leg writing .tdd/test-runs/*.log

- [x] With the run's `.tdd/` journal older than `VERI_DISPATCH_STALL` and a `.tdd/test-runs/<started>-<tier>-<pid>.log` written within the window, the live world's `last_activity` (`veri/dispatch_live.py`) returns that test-run log's mtime, not the older journal mtime ⟦criterion 1⟧ ⟂ refactor pending
- [ ] Through `dispatch._stalled` with the live world, a run whose journal is older than `VERI_DISPATCH_STALL` but whose `.tdd/test-runs/*.log` was written within the window prints no `stalled <n>` line ⟦criterion 2⟧
- [ ] Through `dispatch._stalled` with the live world, a run whose journal and `.tdd/test-runs/*.log` are both older than `VERI_DISPATCH_STALL` prints `stalled <n>` ⟦criterion 2⟧
