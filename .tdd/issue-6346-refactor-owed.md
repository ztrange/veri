### A preflight call that picks up a saved baseline wait whose suite then ends, green or red, leaves no `.tdd/issue-<n>-preflight-wait` when it returns ⟦criterion 3⟧
- test-only | Large Module: Extract Class — `skills/tdd/scripts/tests/py/unit/test_preflight_resume.py` is longer than 400 lines; move its `Fake` stand-ins into a helper under `tests/`
- test-only | Magic Literal: Replace Magic Literal — the answer `{("detach-command.sh", "wait"): (3, "")}` is written out in more than 3 places in `test_preflight_resume.py`
- test-only | restore the space in `BOTH =pytest.mark.parametrize(...)` in `test_preflight_resume.py`, lost when this cycle inserted its case above that line (formatting only)
not-done | transform-rejected | Long Parameter List: Introduce Parameter Object — `start_fast`, `recorded_green`, `baseline_suite`, `resumed_tiers`, `fresh_tiers` and `finish` each take more than 4 parameters; this predates the cycle
