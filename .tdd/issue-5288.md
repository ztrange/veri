# Plan for #5288 — dispatch's overlap skip counts a bailed run's draft PR against the issue that run is blocked by, deadlocking the coverage issue

- [x] With issue A's open run draft PR (head `tdd/<A>-…`) changing `f.go` and A's body listing `#B` under `## Blocked by`, `overlap(B, …)` returns None and `launchable(B, …)` is true, so dispatch launches B instead of printing `skip B f.go <A's PR url>`; pinned by a fast-tier case in dispatch's unit tests ⟦criterion 1⟧ ⟂ refactor pending
- [ ] The same open run draft PR of A still makes `overlap(C, …)` return `("f.go", <A's PR url>)` for an issue C naming `f.go` that A's `## Blocked by` does not list; pinned by a fast-tier case in dispatch's unit tests ⟦criterion 2⟧
