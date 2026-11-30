# Plan for #4840 — Preflight step 1 counts a registered worktree nested in the clone as a dirty caller checkout

- [ ] Preflight step 1 passes when the caller checkout's only untracked path is a nested worktree registered with `git worktree add` (a `process` case with a real `git worktree add`) ⟦criterion 1⟧
- [ ] Preflight step 1 still refuses, `stopped at 1 git status --porcelain`, when the caller checkout holds an untracked directory that is not a registered worktree (a `process` case) ⟦criterion 2⟧
