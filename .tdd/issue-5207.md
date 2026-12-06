# Plan for #5207 — unwired.sh flags a skill's GRADED signature file, which has no extension, so a skill-edit run bails unwired

- [x] `unwired.sh <base>` over a range that adds only `.claude/skills/x/GRADED` prints nothing and exits 3, since a skill's `GRADED` grader signature file is not code (it prints the path and exits 1 today) ⟦criterion 1⟧ ⟂ refactor pending
- [ ] `unwired.sh <base>` over a range that adds `.claude/skills/x/GRADED` and an unnamed `x.py` still prints only `x.py` and exits 1 ⟦criterion 2⟧
