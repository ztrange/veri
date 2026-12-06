# Plan for #5287 — vbail has no uncovered case: it resumes the run, which bails uncovered again until the coverage issue lands

- [ ] `skills/vbail/SKILL.md` *Classify first* routes an `uncovered` bail to neither resume, park nor fallback, naming the coverage issue its `## Blocked by` lists and `release-covered.sh <coverage issue>` as what re-queues it, with B5 and B81 reworded to except `uncovered`, graded by the issue's `## Requirements` rows ⟦skill-edit⟧ ⟦criterion 1⟧
