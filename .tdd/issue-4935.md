# Plan for #4935 — PRD 046.5: vdev grooms its own queue

- [x] `role-state.sh dev [--lane <lane>] set ended-since-groom <k>` records a whole number, the runs ended since vdev's last groom (set to 0 at a groom, read with `show`, the last line winning); any other value is exit 2 ⟦added⟧
- [ ] `skills/vdev/SKILL.md` states the groom cadence (`/vgroom` with no argument, in a subagent, when `solvable-issues.sh` prints nothing and after every 5 run ends since the last groom, whichever is first), the count in the role state file, the launches that continue during a groom and the `vjudge` pass on its questions (D9<reword>, D164), with D8 reworded to list a groom question `vjudge` surfaces, graded by the issue's `## Requirements` rows ⟦skill-edit⟧ ⟦criterion 1⟧
- [ ] `skills/tdd/scripts/prose-owed.sh .` exits 0 ⟦full-suite⟧ ⟦criterion 2⟧
