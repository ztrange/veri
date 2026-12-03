# Plan for #5044 — run-step.sh reruns Red while an earlier call's leaf is alive

- [x] A `run-step.sh <n>` call with no `--from`, when `.tdd/issue-<n>-green-half-wait` (this conductor's) names a leaf and `.tdd/leaf.owner` names a live pid, calls `green-half.sh` first and never `red-half.sh` ⟦criterion 1⟧ ⟂ refactor pending
- [ ] A `run-step.sh <n>` call with no `--from`, when `.tdd/issue-<n>-green-half-wait` was written by another conductor, starts at `red-half.sh` ⟦criterion 1⟧
- [ ] A develop-red launch `supervise.sh` refuses because `.tdd/leaf.owner` names another live leaf leaves `.tdd/develop-red.out` as it was before the launch, non-empty ⟦criterion 2⟧
- [ ] A develop-red launch `supervise.sh` refuses because `.tdd/leaf.owner` names another live leaf leaves `.tdd/issue-<n>-step-start` byte-identical ⟦criterion 2⟧
- [ ] A `run-step.sh <n>` call, when `.tdd/leaf.owner` names a live leaf from an earlier call and no wait record resumes it, waits until that leaf's pid is gone, prints a `waited for leaf <name> (pid <p>)` line on stdout, and only then calls its first stage ⟦criterion 3⟧
