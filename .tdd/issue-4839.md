# Plan for #4839 — run_step.REFUSAL misses most skill-edit-step exit-2 refusals, so they bail as no-verdict

- [ ] `run_step.refused` reads yes for a `.tdd/skill-edit-<n>.out` holding any one of the issue's seven missed skill-edit-step refusals (row ID none of <prefix><digits>, rows resolving to the same ID twice, row ID already held with different text, VERI_SKILL_EDIT_BUDGET not a whole number >= 1, added step naming a unit no requirements list claims, added step graded PASS before any author ran, the guard's bare stray-path line), one parametrized unit case with one parameter per message ⟦criterion 1⟧
- [ ] A unit case collects every exit-2 refusal message literal `skill_edit_step.py` prints and fails naming any one `run_step.REFUSAL` does not match, so a new refusal added without a pattern turns it red ⟦criterion 2⟧

## Owed steps

- `run_step.refused` reads yes for a `.tdd/skill-edit-<n>.out` holding any one of the six prefixed skill-edit-step refusals (row ID none of <prefix><digits>, rows resolving to the same ID twice, row ID already held with different text, VERI_SKILL_EDIT_BUDGET not a whole number >= 1, added step naming a unit no requirements list claims, added step graded PASS before any author ran), one parametrized unit case with one parameter per message
- `skill_edit_step.py` prints each stray path the guard finds on stderr behind a fixed `skill-edit-step.sh: stray path: ` prefix (root-level paths such as `stray.txt` included), still exiting 2 with no author launched
- `run_step.refused` reads yes for an out file holding a `skill-edit-step.sh: stray path: <path>` line and no for one holding only unprefixed lines (a traceback, a git `fatal:` line, a bare path)
