# Plan for #6269 — An empty branch-checks timeout setting stops the run

- [x] With `VERI_BRANCH_CHECKS_TIMEOUT` set to the empty string, `pr-checks.sh` waits on the branch checks with `--total 1800`, the default an unset value takes, pinned by one small in-process case in `skills/tdd/scripts/tests/py/unit/test_pr_checks.py` ⟦criterion 1⟧ ⟂ refactor pending
