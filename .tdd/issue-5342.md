# Plan for #5342 — PRD 050.1: verify-green asks every survivor removed, no test-after from green

- [x] `skills/tdd/scripts/prompts/verify-green.md`: check 4 asks removal of every survivor, inside the step's criterion or outside it, and the prompt drops every `MISSING_TEST:` and `LATER_STEP:` paragraph (rows VG32, VG18, VG16, CY131, VG30, VG26 reworded) ⟦skill-edit⟧ ⟦criterion 1⟧
- [ ] `skills/tdd/scripts/prompts/verify-green.md`: verify-green never REJECTs a behaviour no test of the step requires, such as the crash a survivor's removal leaves on an untested input, the acceptance criteria being verify-branch's to judge (row VG<next>) ⟦skill-edit⟧ ⟦criterion 2⟧
- [ ] `skills/tdd/scripts/prompts/develop-revise.md`: revise-green has no `OUTCOME: IMPOSSIBLE` + `MISSING_TEST:` exit and meets a removal REJECT by removing the code, reporting `REWRITTEN` (rows DV5, DV51 reworded) ⟦skill-edit⟧ ⟦criterion 3⟧
- [ ] `skills/tdd/REVISE.md`: a revise of green's report is no longer routed as `missing`; the route stays for a verify-green or mutation-parity reason carrying a `MISSING_TEST:` line (row RV7 reworded) ⟦skill-edit⟧ ⟦criterion 4⟧
