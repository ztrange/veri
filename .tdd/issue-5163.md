# Plan for #5163 — PRD 049.2: the session record's reading rules

- [x] `skills/tdd/SCRIPTS.md`'s `session-cost.sh` entry states that the lines are cumulative (a file's last line is its session's total) and no reader sums, subtracts or splits them by `issues` for a per-issue cost, that a session's file is named after the hook payload's `session_id` so work resumed in a new session (a `/vdev --resume` handoff) writes a new file and a piece of work's total over several sessions is the sum of each file's last line, and that each line prices the session's whole transcript so spend before `/vdev` was invoked is counted in it, graded by the issue's three `## Requirements` rows ⟦skill-edit⟧ ⟦criterion 1⟧
- [ ] `make test` passes ⟦full-suite⟧ ⟦criterion 2⟧
