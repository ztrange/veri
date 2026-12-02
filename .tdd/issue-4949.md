# Plan for #4949 — skills/tdd/SKILL.md says scope-check leaves a spec with no ## Requirements unchecked, but it refuses its skill-edit step (exit 2)

- [x] `skills/tdd/SKILL.md#2. Scope & plan → the ledger` states that `scope-check.sh` exits 2, naming the unit, for a `⟦skill-edit⟧` step when the spec has no `## Requirements` section at all, as when that section lacks the unit's `### <unit>` heading, and no longer says a spec with no `## Requirements` is not checked; no case pins the wording and `scope_check.py` is unchanged ⟦skill-edit⟧ ⟦criterion 1⟧
- [x] fix what verify-branch rejected: `make unit` is red: the SKILL.md edit grows the file to 139700 bytes, over the 139698-byte cap that `test_skill_md_is_at_least_30000_bytes_smaller_than_before_draft_pr_moved_3174` pins. The prose change itself is accurate and `scope_check.py` is untouched. ⟦diff-checked⟧ ⟦branch-repair⟧ ⟦criterion 1⟧
- [ ] regrade `skills/tdd/SKILL.md#2. Scope & plan → the ledger` ⟦skill-edit⟧ ⟦added⟧ ⟦criterion 1⟧
