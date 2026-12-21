# Plan for #5984 — skill-edit-step.sh exits 3 on a dirty tree when a step drops every row of a section

- [x] With every row of a claimed section listed `(dropped)` in the issue, `skill-edit-step.sh` exits 0, commits `REQUIREMENTS.md` without that section's rows, and leaves no `GRADED` line for the section ⟦criterion 1⟧ ⟂ refactor pending
- [ ] A step that drops only some of a claimed section's rows behaves as today: the kept rows stay listed, the unit is graded and committed with its `GRADED` line, and the exit code is the one it was before this run ⟦criterion 3⟧
- [ ] When the issue lists only `(dropped)` rows for a unit file that does not exist, `skill-edit-step.sh` exits 3 and leaves the tree as it was before it ran: no unit file created, `REQUIREMENTS.md` and `GRADED` byte-identical, nothing uncommitted ⟦criterion 2⟧
