# Plan for #4899 — A MISSING_TEST for a later step's behaviour takes the missing route when verify-green omits LATER_STEP and paraphrases the step

- [ ] With a ledger holding an open current step 2 and an unticked later step 19 `The cursor pages a sorted list without repeating or skipping a draft ⟦criterion 6⟧`, and a verify-green reason holding only `MISSING_TEST: with sort=numeroEmpleado, the cursor of a first page continues the sorted list…` with no `LATER_STEP:` line, `wrong-test-route.sh` answers `later` naming step 19, not `missing` ⟦criterion 1⟧
- [ ] A verify-green reason whose `MISSING_TEST:` behaviour no later unticked ledger step owns (no `LATER_STEP:` line, sharing no paraphrase with any later step) still makes `wrong-test-route.sh` answer `missing` ⟦criterion 2⟧
