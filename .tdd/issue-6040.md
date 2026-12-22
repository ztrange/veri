# Plan for #6040 — A cloud merge records no merged event: queued-merge skips record_merged when the tag push is refused

- [ ] When the merge lands on a run's `tdd/<n>-<slug>` branch but no tag could be cut (the clone holds no `vN.M` tag to bump from), `queued-merge.sh`'s cleanup appends one `merged` event with `pr=<url>` and an empty tag and message before the worktree is removed, and still exits 2 reporting `cleanup failed: tag`
- [ ] When the merge did not land (the PR never reads merged over the settle window), `queued-merge.sh` writes no `merged` event ⟦passes-at-base⟧ ⟦criterion 3⟧
- [ ] When the merge lands and the tag push is refused (a cloud session, `CLAUDE_CODE_REMOTE=true`), cleanup appends one `merged` event with `pr=<url>` and the name of the tag that was cut before its push was refused (the tag that is owed) with its message, and still exits 2 reporting `cleanup failed: tag` ⟦criterion 1⟧
- [ ] When the tag publishes, cleanup records one `merged` event with `pr=<url>`, that published tag and its message, as today ⟦passes-at-base⟧ ⟦criterion 2⟧
