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
### On a cancelled-only head whose cancelled checks belong to one Actions run (read from their `details_url`), with the run's issue known (`VERI_ISSUE`, else `VERI_STATE_LABEL_ISSUE`) and a re-run left, `wait-ci.sh` re-runs that run's failed or cancelled jobs once with `gh run rerun <run-id> --failed`, writes a `ci-rerun` event (`head`, `run`, `files` the cancelled checks' names) and goes on waiting, so the re-run's green checks end it with exit 0 ⟦criterion 2⟧
- Long Parameter List: Introduce Parameter Object — `wait_ci.sha_state` now takes 5 parameters (`repo`, `sha`, `on_limit`, `draft`, `cancelled`), where `cancelled` is a list filled for the caller
- Long Function: Extract Function — `wait_ci.sha_state` is over 30 lines; move the reading of check runs and statuses into its own function
- Long Function: Extract Function — `wait_ci.wait` is over 30 lines; split the argument and tunable setup from the polling loop
- Large Module: Extract Class — `wait_ci.py` is over 400 lines; move the CI-bound and workflow-lookup functions into their own module
- Magic Literal: Replace Magic Literal — `"ci-rerun"` is written out in `wait_ci.since_rerun`, `ci_flake.no_rerun_left` and `ci_flake.rerun_failed`
- Magic Literal: Replace Magic Literal — `"cancelled"` is written out 3 or more times across `wait_ci.sha_state`, `wait_ci.wait` and `ci_decision.decide`
- Long Function: Extract Function — `ci_decision.decide` is over 30 lines; move the deadline handling into its own function
- Long Function: Extract Function — `ci_flake.main` is over 30 lines; move argument and budget checking into its own function
### On a cancelled-only head with `VERI_CI_FLAKE_RERUNS` set to a value that is not a whole number, `wait-ci.sh` makes no `gh run rerun` call and exits 2 naming `VERI_CI_FLAKE_RERUNS` and that value, as `ci-flake.sh` does, instead of comparing the re-runs made with no budget ⟦added⟧ ⟦criterion 2⟧
- Long Function: Extract Function — move the cancelled-only budget check and re-run out of `wait_ci.wait`
- Large Module: Extract Class — `wait_ci.py` is over 400 lines; move the check-state reading (`since_rerun`, `sha_state`) into its own module
- Magic Literal: Replace Magic Literal — name the `"cancelled"` conclusion written out repeatedly in `wait_ci.py`
- test-only | Duplicated Code: Extract Function — share the cancelled-only head setup (tmp `.tdd`, `VERI_ISSUE`, the `PULL`, `PAGE_2`, `STATUS` and `date` bodies) between the two `test_main_*_issue_6121` cases in `test_wait_ci.py`
### When `gh run rerun` refuses the re-run of a cancelled-only head, `wait-ci.sh` exits 2 naming the check and `cancelled`, the attempt still written as a `ci-rerun` event so it is counted against the budget
- Magic Literal: Replace Magic Literal — name the `"cancelled"` conclusion once in `wait_ci.py`; it is written out in `sha_state` and again in `wait`
- Long Function: Extract Function — move `wait`'s cancelled-only re-run block (budget, refusal, `rerun_cancelled`) and its other stages out of its body
- Long Function: Extract Function — split `sha_state` into reading the checks and statuses, and classifying them
- Large Module: Move Function — `wait_ci.py` is 492 lines; move the CI bound lookup (`ci_bound`, `pull_request_workflow_name`, `fall_back`) into its own module
- test-only | Duplicated Code: Extract Function — a shared fixture in `test_wait_ci.py` for the #6121 cases' repeated setup (`.tdd` mkdir, chdir, `VERI_ISSUE`, the `delenv` loop)
- test-only | Duplicated Code: Extract Function — a helper in `test_wait_ci.py` for the cancelled check run and the pull, check-runs and status bodies those cases rebuild
- test-only | Large Module: Extract Class — `test_wait_ci.py` is about 3980 lines; move the cancelled re-run cases into their own test file
### After `gh run rerun` refused the re-run of a cancelled-only head, a later `wait-ci.sh` on the same head exits 2 naming the check and `cancelled`, instead of dropping the cancelled checks as stale (`since_rerun`) and answering `pending` ⟦added⟧ ⟦criterion 3⟧
- Magic Literal: Replace Magic Literal — name the `"cancelled"` conclusion once in `skills/tdd/scripts/veri/wait_ci.py`; `sha_state` and `wait` write it out repeatedly
- Long Function: Extract Function — split `wait_ci.sha_state` into reading the checks and statuses, and classifying them
- Long Function: Extract Function — move the cancelled-only budget check and re-run out of `wait_ci.wait`
- Large Module: Move Function — `wait_ci.py` is over 400 lines; move `since_rerun` and `sha_state` into their own module
- test-only | Duplicated Code: Extract Function — `test_main_exits_2_naming_the_check_and_cancelled_and_counts_the_attempt_when_gh_refuses_the_rerun_issue_6121` and `test_main_exits_2_naming_the_check_and_cancelled_on_a_later_call_after_gh_refused_the_rerun_issue_6121` in `skills/tdd/scripts/tests/py/unit/test_wait_ci.py` repeat the `.tdd`/env setup, `check`, `bodies`, `clock` and `answer` block; extract one helper that sets up the refused re-run, keeping the expected values literal in each test
- test-only | Large Module: Extract Class — `test_wait_ci.py` is over 400 lines; move the cancelled re-run cases into their own test file
### When the `ci-rerun` event of a cancelled-only head's re-run cannot be written, `wait-ci.sh` exits 2 saying so instead of waiting on, since an uncounted re-run could be made again
- Duplicated Code: Extract Function — `read_observation` in `wait_ci.py` repeats the `except NoAnswer` block (`permanent` returns `unreadable(...)`, `slice` returns 3) around both the `pr_head` and `sha_state` reads; an earlier step of this run placed it there, not this one
- Magic Literal: Replace Magic Literal — `"cancelled"` is written out in `sha_state`, `rerun_cancelled`'s caller `wait` and the conclusion filter of `wait_ci.py`; name it once
- test-only | Duplicated Code: Extract Function — the `cancelled` cases in `test_wait_ci.py`, including this step's new one, repeat the same `.tdd` and environment setup and the same `PULL`/`PAGE_2`/`STATUS`/`date +%s` response bodies; share a helper
### After it re-runs a cancelled-only head, `wait-ci.sh` waits on a fresh deadline: a CI deadline recorded for the head before the re-run and already past does not end the wait on the re-run's pending checks ⟦criterion 2⟧
- Long Function: Extract Function — `wait_ci.wait` is over 30 lines; move the cancelled-only budget check, re-run and deadline reset, and the argument and tunable setup, out of its body
- Long Function: Extract Function — `wait_ci.sha_state` is over 30 lines; separate the two GitHub reads from the classification of check runs and statuses
- Large Module: Move Function — `wait_ci.py` is over 400 lines; move the check-state reading (`since_rerun`, `sha_state`) into its own module
- Magic Literal: Replace Magic Literal — `"cancelled"` is written out in `sha_state` and `wait` in `wait_ci.py`; name it once
- Duplicated Code: Extract Function — `read_observation` repeats the `except NoAnswer` block (`permanent` returns `unreadable(...)`, `slice` returns 3) around both the `pr_head` and `sha_state` reads; left because an earlier step wrote it, not this cycle
- test-only | Duplicated Code: Extract Function — this step's new test in `test_wait_ci.py` repeats the `.tdd` and environment setup and the `PULL`/`PAGE_2`/`STATUS`/`date +%s` response bodies of the earlier `cancelled` cases; share a helper, keeping expected values literal
- test-only | Large Module: Extract Class — `test_wait_ci.py` is over 4000 lines; move the cancelled re-run cases into their own test file
taken | Long Function: Extract Function — `sha_state` in `skills/tdd/scripts/veri/wait_ci.py` is over 30 lines; move the classification of check runs and statuses into its own function, apart from the two GitHub reads
applied | 1be2c0c4fce0afb619c5f66b84ec8cac2de499a0 | Long Function: Extract Function — `sha_state` in `skills/tdd/scripts/veri/wait_ci.py` is over 30 lines; move the classification of check runs and statuses into its own function, apart from the two GitHub reads	refactor: Extract Function: classify_checks out of wait_ci.sha_state (#6121)
taken | Long Function: Extract Function — move the cancelled-only budget check and re-run out of `wait_ci.wait`
applied | 1a2c121728507608f347871f2e8f5c6d0930065d | Long Function: Extract Function — move the cancelled-only budget check and re-run out of `wait_ci.wait`	refactor: Extract Function: rerun_if_cancelled out of wait_ci.wait (#6121)
taken | Long Function: Extract Function — `decide` in `skills/tdd/scripts/veri/ci_decision.py` is longer than 30 lines; extract the queued-wait and deadline sections into their own functions
applied | 9f182778b6f728993d2daeb3d707459d60e6e2df | Long Function: Extract Function — `decide` in `skills/tdd/scripts/veri/ci_decision.py` is longer than 30 lines; extract the queued-wait and deadline sections into their own functions	refactor: Extract Function: queued-wait and deadline sections out of ci_decision.decide (#6121)
taken | Duplicated Code: Extract Function — the head, none and queued first-sighting blocks in `decide` repeat "read the mark or `now`, record it if absent"; extract one helper
applied | 4ee0a63b9b774d230c4437b072b89142e2c91bd6 | Duplicated Code: Extract Function — the head, none and queued first-sighting blocks in `decide` repeat "read the mark or `now`, record it if absent"; extract one helper	refactor: Extract Function: _first_sighting for the head, none and queued marks in ci_decision.decide (#6121)
taken | Long Parameter List: Introduce Parameter Object — `decide(obs, marks, now, loop, opts)` takes 5 parameters
not-done | transform-rejected | Long Parameter List: Introduce Parameter Object — `decide(obs, marks, now, loop, opts)` takes 5 parameters
taken | Magic Literal: Replace Magic Literal — exit code `2` is written out in 3 or more places in `ci_decision.py`
applied | 05e4244d100ca469d801d2594f0606c1e1a3875e | Magic Literal: Replace Magic Literal — exit code `2` is written out in 3 or more places in `ci_decision.py`	refactor: Replace Magic Literal: NO_ANSWER for exit code 2 in ci_decision (#6121)
taken | Large Module: Move Function — `skills/tdd/scripts/veri/wait_ci.py` is 451 lines; move the check-reading functions (`since_rerun`, `sha_state`) into their own module
not-done | transform-rejected | Large Module: Move Function — `skills/tdd/scripts/veri/wait_ci.py` is 451 lines; move the check-reading functions (`since_rerun`, `sha_state`) into their own module
taken | Long Parameter List: Introduce Parameter Object — `wait_ci.sha_state` now takes 5 parameters (`repo`, `sha`, `on_limit`, `draft`, `cancelled`), where `cancelled` is a list filled for the caller
not-done | transform-rejected | Long Parameter List: Introduce Parameter Object — `wait_ci.sha_state` now takes 5 parameters (`repo`, `sha`, `on_limit`, `draft`, `cancelled`), where `cancelled` is a list filled for the caller
taken | Long Function: Extract Function — `wait_ci.sha_state` is over 30 lines; move the reading of check runs and statuses into its own function
applied | 1e747f812630203ee37c9b60b2a988d09edc56e4 | Long Function: Extract Function — `wait_ci.sha_state` is over 30 lines; move the reading of check runs and statuses into its own function	chore: record the structural pass's taken candidate (#6121)
taken | Long Function: Extract Function — `wait_ci.wait` is over 30 lines; split the argument and tunable setup from the polling loop
applied | 10fbddc555b35b03a3dbde74557769e541c9e64e | Long Function: Extract Function — `wait_ci.wait` is over 30 lines; split the argument and tunable setup from the polling loop	refactor: split wait_ci.wait's setup from its polling loop (#6121)
taken | Large Module: Extract Class — `wait_ci.py` is over 400 lines; move the CI-bound and workflow-lookup functions into their own module
not-done | transform-rejected | Large Module: Extract Class — `wait_ci.py` is over 400 lines; move the CI-bound and workflow-lookup functions into their own module
taken | Magic Literal: Replace Magic Literal — `"ci-rerun"` is written out in `wait_ci.since_rerun`, `ci_flake.no_rerun_left` and `ci_flake.rerun_failed`
applied | 1c308a2dc9cf0226fbb66684e8f832384c647ff1 | Magic Literal: Replace Magic Literal — `"ci-rerun"` is written out in `wait_ci.since_rerun`, `ci_flake.no_rerun_left` and `ci_flake.rerun_failed`	refactor: name the ci-rerun event once as ci_flake.RERUN_EVENT (#6121)
taken | Magic Literal: Replace Magic Literal — `"cancelled"` is written out 3 or more times across `wait_ci.sha_state`, `wait_ci.wait` and `ci_decision.decide`
applied | 2be957abfbe5f7a4634b5a15d7dffd06c27311e0 | Magic Literal: Replace Magic Literal — `"cancelled"` is written out 3 or more times across `wait_ci.sha_state`, `wait_ci.wait` and `ci_decision.decide`	refactor: name the cancelled conclusion once as ci_decision.CANCELLED (#6121)
taken | Long Function: Extract Function — `ci_decision.decide` is over 30 lines; move the deadline handling into its own function
applied | d2d34858adda4646fd16f1d320bf81b1effc4579 | Long Function: Extract Function — `ci_decision.decide` is over 30 lines; move the deadline handling into its own function	refactor: Extract Function _deadline_poll from ci_decision.decide (#6121)
taken | Long Function: Extract Function — `ci_flake.main` is over 30 lines; move argument and budget checking into its own function
applied | 425d2689ee7c2937fede51a8506a5fdd7d72f365 | Long Function: Extract Function — `ci_flake.main` is over 30 lines; move argument and budget checking into its own function	refactor: Extract Function checked_budget from ci_flake.main (#6121)
not-done | budget-spent | Large Module: Extract Class — `wait_ci.py` is over 400 lines; move the check-state reading (`since_rerun`, `sha_state`) into its own module
not-done | budget-spent | Magic Literal: Replace Magic Literal — name the `"cancelled"` conclusion written out repeatedly in `wait_ci.py`
not-done | budget-spent | Magic Literal: Replace Magic Literal — name the `"cancelled"` conclusion once in `wait_ci.py`; it is written out in `sha_state` and again in `wait`
not-done | budget-spent | Long Function: Extract Function — move `wait`'s cancelled-only re-run block (budget, refusal, `rerun_cancelled`) and its other stages out of its body
not-done | budget-spent | Long Function: Extract Function — split `sha_state` into reading the checks and statuses, and classifying them
not-done | budget-spent | Large Module: Move Function — `wait_ci.py` is 492 lines; move the CI bound lookup (`ci_bound`, `pull_request_workflow_name`, `fall_back`) into its own module
not-done | budget-spent | Magic Literal: Replace Magic Literal — name the `"cancelled"` conclusion once in `skills/tdd/scripts/veri/wait_ci.py`; `sha_state` and `wait` write it out repeatedly
not-done | budget-spent | Long Function: Extract Function — split `wait_ci.sha_state` into reading the checks and statuses, and classifying them
not-done | budget-spent | Large Module: Move Function — `wait_ci.py` is over 400 lines; move `since_rerun` and `sha_state` into their own module
not-done | budget-spent | Duplicated Code: Extract Function — `read_observation` in `wait_ci.py` repeats the `except NoAnswer` block (`permanent` returns `unreadable(...)`, `slice` returns 3) around both the `pr_head` and `sha_state` reads; an earlier step of this run placed it there, not this one
not-done | budget-spent | Magic Literal: Replace Magic Literal — `"cancelled"` is written out in `sha_state`, `rerun_cancelled`'s caller `wait` and the conclusion filter of `wait_ci.py`; name it once
not-done | budget-spent | Long Function: Extract Function — `wait_ci.wait` is over 30 lines; move the cancelled-only budget check, re-run and deadline reset, and the argument and tunable setup, out of its body
not-done | budget-spent | Long Function: Extract Function — `wait_ci.sha_state` is over 30 lines; separate the two GitHub reads from the classification of check runs and statuses
not-done | budget-spent | Large Module: Move Function — `wait_ci.py` is over 400 lines; move the check-state reading (`since_rerun`, `sha_state`) into its own module
not-done | budget-spent | Magic Literal: Replace Magic Literal — `"cancelled"` is written out in `sha_state` and `wait` in `wait_ci.py`; name it once
not-done | budget-spent | Duplicated Code: Extract Function — `read_observation` repeats the `except NoAnswer` block (`permanent` returns `unreadable(...)`, `slice` returns 3) around both the `pr_head` and `sha_state` reads; left because an earlier step wrote it, not this cycle
### fix what verify-branch rejected: UNPINNED: after a cancelled-only head is re-run, the wait goes on even when the first attempt left a queued mark older than `VERI_CI_QUEUE_WAIT` and the re-run's checks are queued ⟦branch-repair⟧
- Duplicated Code: Extract Function — `read_observation` in `skills/tdd/scripts/veri/wait_ci.py` repeats the `except NoAnswer` handling (`permanent` returns `unreadable(...)`, `slice` returns 3) around both the `pr_head` and `sha_state` reads; left because an earlier step wrote it, not this cycle
- Large Module: Move Function — `skills/tdd/scripts/veri/wait_ci.py` is 567 lines; move the check-state reading (`since_rerun`, `sha_state`, `classify_checks`) into its own module
- Magic Literal: Replace Magic Literal — the mark kind `"deadline"` is written out in 3 or more places in `skills/tdd/scripts/veri/wait_ci.py`; name it once
- test-only | Duplicated Code: Extract Function — `test_main_waits_on_the_reruns_queued_checks_past_a_queued_mark_left_before_the_rerun_issue_6121` repeats the setup and `answer` block of the pending-checks, past-deadline case in `skills/tdd/scripts/tests/py/unit/test_wait_ci.py`; extract one helper taking the mark kind and the re-run's first status, keeping expected values literal in each test
- test-only | Large Module: Extract Class — `skills/tdd/scripts/tests/py/unit/test_wait_ci.py` is over 4000 lines; move the cancelled re-run cases into their own test file
not-done | budget-spent | Duplicated Code: Extract Function — `read_observation` in `skills/tdd/scripts/veri/wait_ci.py` repeats the `except NoAnswer` handling (`permanent` returns `unreadable(...)`, `slice` returns 3) around both the `pr_head` and `sha_state` reads; left because an earlier step wrote it, not this cycle
not-done | budget-spent | Large Module: Move Function — `skills/tdd/scripts/veri/wait_ci.py` is 567 lines; move the check-state reading (`since_rerun`, `sha_state`, `classify_checks`) into its own module
not-done | budget-spent | Magic Literal: Replace Magic Literal — the mark kind `"deadline"` is written out in 3 or more places in `skills/tdd/scripts/veri/wait_ci.py`; name it once
