# Plan for #5234 — develop-rebase commits conflict markers in an intermediate commit and removes them later, costing a revise every rebase

- [x] `skills/tdd/scripts/prompts/develop-rebase.md` item 2 forbids staging (`git add`) or running `git rebase --continue` while any resolved file still holds a conflict marker, and tells the leaf to run a mechanical leftover-marker check (such as `git diff --check`) on the resolved files before each `git rebase --continue`, fixing every file it names first, graded by the issue's `## Requirements` row ⟦skill-edit⟧ ⟦criterion 1⟧
