# Plan for #5217 — A MISSING_TEST branch-repair step in a refactor-kind run is routed to the refactor-kind loop, which refuses the test it needs

- [ ] `run-step.sh <n>` in a refactor-kind run (spec has `## Refactor`) whose next open step is a ⟦branch-repair⟧ step as `verify_branch.repair` writes it for a `MISSING_TEST:` reason (no ⟦diff-checked⟧ mark) does not print `reason=kind next=REFACTOR_KIND` and goes on to the red half; a small in-process case in `skills/tdd/scripts/tests/py/unit/test_run_step.py` ⟦criterion 1⟧
- [ ] `run-step.sh <n>` in a refactor-kind run whose next open step is an ordinary step carrying no repair mark still prints `seam=none code=1 reason=kind next=REFACTOR-KIND.md` and calls no stage ⟦criterion 2⟧
