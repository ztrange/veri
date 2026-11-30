# Plan for #4840 — Preflight step 1 counts a registered worktree nested in the clone as a dirty caller checkout

- [x] Preflight step 1 passes when the caller checkout's only untracked path is a worktree registered with `git worktree add` directly under the repository root, e.g. `.claude-wt-x/` (a `process` case with a real `git worktree add`) ⟦criterion 1⟧
- [x] Preflight step 1 passes when the only untracked content is a registered worktree below an otherwise untracked parent directory, e.g. `sub/wt`, which plain `git status --porcelain` collapses to `?? sub/` (a `process` case with a real `git worktree add sub/wt`) ⟦criterion 1⟧
- [x] Preflight step 1 refuses the dirty caller when the `git status --porcelain -z --untracked-files=all` call used to expand untracked directories fails (non-zero exit)
- [x] Preflight step 1 still refuses, `stopped at 1 git status --porcelain`, when the caller checkout holds an untracked directory that is not a registered worktree (a `process` case) ⟦criterion 2⟧
- [x] Preflight step 1 run from a subdirectory of the caller checkout passes a worktree registered under its root, the untracked paths read against `git rev-parse --show-toplevel`, never the current directory (a `process` case)
