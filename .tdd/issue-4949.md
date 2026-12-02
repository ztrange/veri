# Plan for #4949 — skills/tdd/SKILL.md says scope-check leaves a spec with no ## Requirements unchecked, but it refuses its skill-edit step (exit 2)

- [ ] `skills/tdd/SKILL.md#2. Scope & plan → the ledger` states that `scope-check.sh` exits 2, naming the unit, for a `⟦skill-edit⟧` step when the spec has no `## Requirements` section at all, as when that section lacks the unit's `### <unit>` heading, and no longer says a spec with no `## Requirements` is not checked; no case pins the wording and `scope_check.py` is unchanged ⟦skill-edit⟧ ⟦criterion 1⟧
