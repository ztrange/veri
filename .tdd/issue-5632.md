# Plan for #5632 — refactor-half.sh takes a later plan: ledger commit as the step's green tick

- [ ] With a `plan:` commit (an `add-ledger-step.sh … after` line) committed on top of the commit that ticked the step `⟂ refactor pending`, refactor-half's develop pass takes that tick, not the newer plan commit, as both `green_sha` (the start of the refactor span `green_sha..HEAD`) and `step_green`; pinned by a case in `skills/tdd/scripts/tests/py/unit/test_refactor_half.py` (small, unit tier) ⟦criterion 1⟧
