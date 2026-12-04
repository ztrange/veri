# Plan for #5060 — vfile files a new Requirements row under a concrete ID another run can take before launch, so preflight refuses it

- [ ] ⟦skill-edit⟧ `skills/vfile/SKILL.md` writes a row new to a unit as `<prefix><next>` only, never a concrete ID, and *Before filing* step 4 fixes a clashing new row by rewriting it to `<prefix><next>`; graded PASS against rows F14, F20 and F24 as this issue rewords them ⟦criterion 1⟧
- [ ] `skills/tdd/scripts/prose-owed.sh .` exits 0 ⟦full-suite⟧ ⟦criterion 2⟧
