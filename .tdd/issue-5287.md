# Plan for #5287 — vbail has no uncovered case: it resumes the run, which bails uncovered again until the coverage issue lands

- [x] `skills/vbail/SKILL.md` *Classify first* routes an `uncovered` bail to neither resume, park nor fallback, naming the coverage issue its `## Blocked by` lists and `release-covered.sh <coverage issue>` as what re-queues it, with B5 and B81 reworded to except `uncovered`, graded by the issue's `## Requirements` rows ⟦skill-edit⟧ ⟦criterion 1⟧
- [x] fix the CI failure: skills/tdd/scripts/tests/py/test_prd_014_1_removals.py — FAILED test_no_tracked_file_outside_the_record_names_the_removed_scripts: skills/vbail/REQUIREMENTS.md names the removed word in a Why cell ⟦ci-repair⟧ ⟦criterion 1⟧ ⟂ refactor pending
