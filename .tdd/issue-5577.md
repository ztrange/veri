# Plan for #5577 — Drop verify-green's check 4, the unrequired-code mutation probe

- [x] `skills/tdd/scripts/prompts/verify-green.md` loses check 4 (Only code a test requires) with its mutation-probe calls and survivor rule, check 3's and the closing paragraph's mentions of code check 4 asked removed, and the requirement rows stating check 4 or its probes, checks 1, 2, 3, 5 and 6 otherwise unchanged and keeping their numbers; the pin file `skills/tdd/scripts/tests/py/unit/test_build_verify_prompt.py` drops the two cases pinning the green prompt's mutation-probe commands ⟦skill-edit⟧ ⟦criterion 1⟧
- [x] mutation-probe.sh, its module and its uses outside verify-green (verify-cover-new, surround mutants, replaces-case survivors) and the MUTATION_PROBE and AFFECTED_RUN_LINE substitutions other prompts still use are unchanged on the branch ⟦diff-checked⟧ ⟦criterion 2⟧
- [ ] no doc, requirement row or test outside the historical ADRs still states verify-green's check 4 or its probes ⟦diff-checked⟧ ⟦criterion 3⟧
- [ ] prose-owed.sh is green ⟦full-suite⟧ ⟦criterion 3⟧
