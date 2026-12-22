# Plan for #6040 — A cloud merge records no merged event: queued-merge skips record_merged when the tag push is refused

- [x] When the merge lands on a run's `tdd/<n>-<slug>` branch but no tag could be cut (the clone holds no `vN.M` tag to bump from), `queued-merge.sh`'s cleanup appends one `merged` event with `pr=<url>` and an empty tag and message before the worktree is removed
- [x] When the merge did not land (the PR never reads merged over the settle window), `queued-merge.sh` writes no `merged` event ⟦passes-at-base⟧ ⟦criterion 3⟧
- [x] When the merge lands and the tag push is refused in a cloud session (`CLAUDE_CODE_REMOTE=true`), cleanup appends one `merged` event with `pr=<url>`, the name of the tag that was cut before its push was refused (the tag that is owed) and its message ⟦criterion 1⟧
- [x] When the merge lands and the tag push is refused outside a cloud session (`CLAUDE_CODE_REMOTE` unset), cleanup appends the same one `merged` event: `pr=<url>`, the name of the tag that was cut before its push was refused and its message
- [x] When the tag publishes, cleanup records one `merged` event with `pr=<url>`, that published tag and its message, as today ⟦passes-at-base⟧ ⟦criterion 2⟧ ⟂ retired already holds
- [x] When the merge lands on a run's `tdd/<n>-<slug>` branch and the tag push is refused in a cloud session, `queued-merge.sh` still reports `merged, but cleanup failed: tag` on stderr ⟦passes-at-base⟧ ⟦criterion 1⟧
