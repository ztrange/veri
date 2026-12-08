# Plan for #5378 — dispatch's issue-states read treats `connection reset by peer` as a hard failure and ends the watch (exit 2)

- [x] `github.refusal_kind` returns `transient` for gh stderr holding `read: connection reset by peer`, `i/o timeout`, `TLS handshake timeout` or `unexpected EOF` (each returns `refused` on current main) ⟦criterion 1⟧
- [x] `github.refusal_kind` still returns `rate-limit` when gh stderr holding one of those network markers (`read: connection reset by peer`, `i/o timeout`, `TLS handshake timeout`, `unexpected EOF`) also holds a rate-limit marker ⟦criterion 1⟧
- [x] `github.refusal_kind` returns `transient` for gh stderr whose failed request ends in Go's bare `: EOF` (a dropped connection, e.g. `Get "https://api.github.com/…": EOF`) ⟂ refactor pending
- [ ] `dispatch_live`'s `issue_states`, with `github.gh_api` failing one page with `read: connection reset by peer` and then succeeding, retries and returns the states instead of ending the watch with exit 2 (`QueueUnreadable`); an in-process fake of `github.gh_api`, no real process, retry sleep set to 0 ⟦criterion 2⟧
