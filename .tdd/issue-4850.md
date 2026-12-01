# Plan for #4850 — verify-plan names every gap it finds in one REJECT

- [x] `skills/tdd/scripts/prompts/verify-plan.md` requires a REJECT to list, in one `REASON:` line, every gap the verifier finds in the plan — each criterion it fails on with the part no step covers in the criterion's own words, and each REJECT paragraph the plan meets with the steps it names — and tells the verifier to apply every check and REJECT paragraph to the whole plan before its verdict, never stopping at the first gap or holding one back; rewords VL38 and adds VL101, regraded and signed in `skills/tdd/GRADED` ⟦skill-edit⟧ ⟦criterion 1⟧
- [x] `skills/tdd/scripts/prose-owed.sh .` exits 0 ⟦full-suite⟧ ⟦criterion 2⟧
