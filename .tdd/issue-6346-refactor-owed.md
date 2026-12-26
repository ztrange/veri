### A preflight call that picks up a saved baseline wait whose suite then ends, green or red, leaves no `.tdd/issue-<n>-preflight-wait` when it returns ⟦criterion 3⟧
- test-only | Large Module: Extract Class — `skills/tdd/scripts/tests/py/unit/test_preflight_resume.py` is longer than 400 lines; move its `Fake` stand-ins into a helper under `tests/`
- test-only | Magic Literal: Replace Magic Literal — the answer `{("detach-command.sh", "wait"): (3, "")}` is written out in more than 3 places in `test_preflight_resume.py`
- test-only | restore the space in `BOTH =pytest.mark.parametrize(...)` in `test_preflight_resume.py`, lost when this cycle inserted its case above that line (formatting only)
not-done | transform-rejected | Long Parameter List: Introduce Parameter Object — `start_fast`, `recorded_green`, `baseline_suite`, `resumed_tiers`, `fresh_tiers` and `finish` each take more than 4 parameters; this predates the cycle
### The fast suite's wait record exists before the wait on it starts, so a first preflight call killed during that wait (the faked `detach-command.sh wait` raises) leaves the record naming the fast suite ⟦criterion 1⟧
- Long Parameter List: Introduce Parameter Object — `detached` in `skills/tdd/scripts/veri/preflight_support.py` takes 6 parameters (`name, cmd, wt, env, alone, started`); group the job's `wt, env, alone` into one object
- test-only | Duplicated Code: Extract Function — in `test_preflight_resume.py`, the picked-up-wait tests repeat the same block (choose the waiting fake for the tier, drive the first call, assert `(3, True)`)
- test-only | Duplicated Code: Extract Function — in `test_preflight_resume.py`, the list comprehension picking waited or started job names from `fake.calls` is repeated across tests; this is a repeated single line, so it is below the 3-line threshold unless taken with its neighbouring lines
- test-only | Large Module: Move Function — `test_preflight_resume.py` is 870 lines; move the wait-record cases into their own test module
not-done | transform-rejected | Long Parameter List: Introduce Parameter Object — `start_fast`, `finish`, `baseline_suite` and `fresh_tiers` each take more than 4 parameters
