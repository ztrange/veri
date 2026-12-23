### `ci_decision.decide`, given an observation whose state is `cancelled` and whose failed names are the cancelled checks, exits 2 with one stderr line naming those checks and the word `cancelled`, and prints nothing on stdout ⟦criterion 3⟧
- Long Function: Extract Function — `decide` in `skills/tdd/scripts/veri/ci_decision.py` is longer than 30 lines; extract the queued-wait and deadline sections into their own functions
- Duplicated Code: Extract Function — the head, none and queued first-sighting blocks in `decide` repeat "read the mark or `now`, record it if absent"; extract one helper
- Long Parameter List: Introduce Parameter Object — `decide(obs, marks, now, loop, opts)` takes 5 parameters
- Magic Literal: Replace Magic Literal — exit code `2` is written out in 3 or more places in `ci_decision.py`
### `wait_ci.sha_state` answers `cancelled` with the cancelled checks' names, not `red`, for a head whose checks are all completed and whose only non-passing conclusions are `cancelled` ⟦criterion 1⟧
- Long Function: Extract Function — `sha_state` in `skills/tdd/scripts/veri/wait_ci.py` is over 30 lines; move the classification of check runs and statuses into its own function, apart from the two GitHub reads
- Large Module: Move Function — `skills/tdd/scripts/veri/wait_ci.py` is 451 lines; move the check-reading functions (`since_rerun`, `sha_state`) into their own module
- test-only | Large Module: Extract Class — `skills/tdd/scripts/tests/py/unit/test_wait_ci.py` is over 3700 lines; split its `sha_state` cases into their own test file
### `wait_ci.sha_state` answers `pending` for a head whose only non-passing conclusion is `cancelled` while another check of it has not completed, since GitHub refuses to re-run a run still in progress ⟦criterion 1⟧
- Long Function: Extract Function — `sha_state` in `skills/tdd/scripts/veri/wait_ci.py` is over 30 lines; move the classification of check runs and statuses into its own function, apart from the two GitHub reads
- test-only | Duplicated Code: Extract Function — the four `test_sha_state_*_issue_6121` cases in `skills/tdd/scripts/tests/py/unit/test_wait_ci.py` repeat the `chdir`, `bodies`, `fake_processes` setup; extract one helper that takes the check runs and statuses and returns `sha_state`'s answer, keeping each expected value literal in its test
- test-only | Large Module: Extract Class — `test_wait_ci.py` is over 3800 lines; split its `sha_state` cases into their own test file
