# Plan for #5061 — vgroom labels an issue ready without requirements-preflight.sh, so a row contradicting a held row is caught only by a refused launch

- [x] `skills/vgroom/SKILL.md`: under `## Before labelling ready`, once `stale-rows.sh` exits 0 or 3, an issue with a `## Requirements` section has its body written to a file and passed to `$S/requirements-preflight.sh <body-file>`; exit 2 parks the issue with `$S/park-issue.sh`, the cause naming each stderr line, and it is not labelled ready; exit 0 goes on to the input check, meeting this issue's `## Requirements` row GR<next> ⟦skill-edit⟧ ⟦criterion 1⟧
- [x] `skills/tdd/scripts/prose-owed.sh .` exits 0 ⟦full-suite⟧ ⟦criterion 2⟧
