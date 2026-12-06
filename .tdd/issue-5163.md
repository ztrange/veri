# Plan for #5163 — PRD 049.2: the session record's reading rules

- [ ] `skills/tdd/SCRIPTS.md`'s `session-cost.sh` entry states that the lines are cumulative (a file's last line is its session's total) and no reader sums, subtracts or splits them by `issues` for a per-issue cost, that `/vdev --resume` starts a new session id and file so a piece of work's total over several sessions is the sum of each file's last line, and that spend before `/vdev` is invoked is not counted, graded by the issue's three `## Requirements` rows ⟦skill-edit⟧ ⟦criterion 1⟧
- [ ] `make test` passes ⟦full-suite⟧ ⟦criterion 2⟧
