# Plan for #6069 — queued-merge.sh refuses a cloud-root run's worktree with dubious ownership

- [x] In a cloud-root session (effective uid 0 and `CLAUDE_CODE_REMOTE=true`), `queued-merge.sh` given a run worktree that git holds to be owned by another user, with no `safe.directory` set beforehand, runs its git calls in that worktree and its main clone without a dubious-ownership refusal and merges the pull request, pinned by a medium case that runs real git ⟦criterion 1⟧
- [x] Outside a cloud-root session `queued-merge.sh` adds no `safe.directory`: `queued_merge.main` adds the run worktree to `safe.directory` only when `pinned_scripts.cloud_root()` holds, pinned by a case ⟦added⟧ ⟦criterion 2⟧ ⟂ refactor pending
- [ ] Outside a cloud-root session (not uid 0, or `CLAUDE_CODE_REMOTE` not `true`) `queued-merge.sh` adds no `safe.directory` to the environment its git calls run in, pinned by a case, no production change ⟦passes-at-base⟧ ⟦criterion 2⟧
- [ ] No `queued-merge.sh` call, in a cloud-root session included, writes a `safe.directory` to a git config file (global or repository), pinned by a medium case that runs real git, no production change ⟦passes-at-base⟧ ⟦criterion 3⟧
