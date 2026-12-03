# Plan for #5044 — run-step.sh reruns Red while an earlier call's leaf is alive

- [x] A `run-step.sh <n>` call with no `--from`, when `.tdd/issue-<n>-green-half-wait` (this conductor's) names a leaf and `.tdd/leaf.owner` names a live pid, calls `green-half.sh` first and never `red-half.sh` ⟦criterion 1⟧
- [x] A `run-step.sh <n>` call with no `--from`, when `.tdd/issue-<n>-green-half-wait` was written by another conductor, starts at `red-half.sh` ⟦criterion 1⟧
- [x] A develop-red launch `supervise.sh` refuses because `.tdd/leaf.owner` names another live leaf leaves `.tdd/develop-red.out` as it was before the launch, non-empty ⟦criterion 2⟧
- [x] A develop-red launch `supervise.sh` refuses because `.tdd/leaf.owner` names another live leaf leaves `.tdd/issue-<n>-step-start` byte-identical ⟦criterion 2⟧
- [ ] The case `test_5044_a_call_without_from_while_another_conductors_green_half_wait_names_a_live_leaf_starts_at_red_half` in `skills/tdd/scripts/tests/py/unit/test_run_step.py` writes a `.tdd/leaf.owner` naming a dead pid instead of the test's own live pid, still asserting `red-half.sh` is called first; test-only, no production change ⟦diff-checked⟧ ⟦criterion 3⟧
- [ ] A `run-step.sh <n>` call, when `.tdd/leaf.owner` names a live leaf from an earlier call and no wait record resumes it, waits until that leaf's pid is gone, prints a `waited for leaf <name> (pid <p>)` line on stdout, and only then calls its first stage ⟦criterion 3⟧
