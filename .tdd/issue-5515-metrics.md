### 📊 Metrics — issue 5515

Wall time for the issue: 5883 s, from the last `resume`, or the first event of the log when there is none, to the mark that ended the run.
Seconds the machine was not running inside that span: 1 s, excluded from it.
Steps done: 9 of 9 planned.
Outcome: the run landed — its draft PR is https://github.com/ztrange/veri/pull/5560.
Lane: ready-for-agent
Cost is every leaf of the run, and the conductor own spending.
Conductor own spending: $7.72 over 143 turns, in 2 sessions, on opus (estimate).
The Conductor own spending figure is estimated: the output tokens of a session without a result record are not yet known.
Conductor context: first turn 85723 tokens, largest 151749 tokens
Conductor context: first turn 85722 tokens, largest 235064 tokens
The per-turn dollars are estimated: each turn's non-output usage priced, plus a share of the result record's remaining cost.

#### Conductor per turn

| turn | dollars | context |
| --- | ---: | ---: |
| 1 | $0.52 | 85723 |
| 2 | $0.05 | 88400 |
| 3 | $0.07 | 93380 |
| 4 | $0.03 | 94520 |
| 5 | $0.08 | 99785 |
| 6 | $0.05 | 102971 |
| 7 | $0.06 | 106760 |
| 8 | $0.13 | 118520 |
| 9 | $0.05 | 120563 |
| 10 | $0.05 | 122779 |
| 11 | $0.05 | 124488 |
| 12 | $0.05 | 126384 |
| 13 | $0.05 | 128112 |
| 14 | $0.07 | 132680 |
| 15 | $0.04 | 133047 |
| 16 | $0.08 | 137865 |
| 17 | $0.05 | 139619 |
| 18 | $0.04 | 140426 |
| 19 | $0.06 | 142740 |
| 20 | $0.10 | 150522 |
| 21 | $0.05 | 151432 |
| 22 | $0.04 | 151749 |
| 23 | $0.51 | 85722 |
| 24 | $0.04 | 88421 |
| 25 | $0.02 | 88970 |
| 26 | $0.06 | 93894 |
| 27 | $0.09 | 102385 |
| 28 | $0.03 | 102978 |
| 29 | $0.02 | 103333 |
| 30 | $0.04 | 105575 |
| 31 | $0.03 | 106644 |
| 32 | $0.05 | 109932 |
| 33 | $0.10 | 119536 |
| 34 | $0.07 | 125114 |
| 35 | $0.03 | 126322 |
| 36 | $0.03 | 126603 |
| 37 | $0.05 | 129693 |
| 38 | $0.03 | 130201 |
| 39 | $0.03 | 130605 |
| 40 | $0.03 | 130857 |
| 41 | $0.06 | 135467 |
| 42 | $0.05 | 138011 |
| 43 | $0.04 | 139546 |
| 44 | $0.03 | 140150 |
| 45 | $0.03 | 140687 |
| 46 | $0.04 | 141558 |
| 47 | $0.06 | 145949 |
| 48 | $0.03 | 146455 |
| 49 | $0.05 | 149596 |
| 50 | $0.03 | 150104 |
| 51 | $0.03 | 150146 |
| 52 | $0.03 | 150466 |
| 53 | $0.03 | 150650 |
| 54 | $0.05 | 152964 |
| 55 | $0.04 | 154110 |
| 56 | $0.06 | 158212 |
| 57 | $0.04 | 158914 |
| 58 | $0.04 | 159628 |
| 59 | $0.04 | 160397 |
| 60 | $0.03 | 160569 |
| 61 | $0.03 | 160750 |
| 62 | $0.04 | 162192 |
| 63 | $0.04 | 163571 |
| 64 | $0.04 | 164571 |
| 65 | $0.04 | 165348 |
| 66 | $0.04 | 166056 |
| 67 | $0.04 | 167342 |
| 68 | $0.04 | 168327 |
| 69 | $0.04 | 168810 |
| 70 | $0.04 | 169734 |
| 71 | $0.04 | 170463 |
| 72 | $0.04 | 171442 |
| 73 | $0.04 | 172005 |
| 74 | $0.04 | 172595 |
| 75 | $0.04 | 173120 |
| 76 | $0.04 | 173403 |
| 77 | $0.04 | 174311 |
| 78 | $0.04 | 175295 |
| 79 | $0.05 | 177567 |
| 80 | $0.04 | 178130 |
| 81 | $0.05 | 180131 |
| 82 | $0.04 | 180706 |
| 83 | $0.04 | 181070 |
| 84 | $0.04 | 181674 |
| 85 | $0.04 | 182662 |
| 86 | $0.05 | 183791 |
| 87 | $0.04 | 184448 |
| 88 | $0.04 | 185059 |
| 89 | $0.05 | 186114 |
| 90 | $0.04 | 186455 |
| 91 | $0.04 | 187080 |
| 92 | $0.04 | 187330 |
| 93 | $0.04 | 187511 |
| 94 | $0.04 | 187914 |
| 95 | $0.05 | 188854 |
| 96 | $0.05 | 189975 |
| 97 | $0.04 | 190744 |
| 98 | $0.04 | 191341 |
| 99 | $0.04 | 191791 |
| 100 | $0.05 | 193788 |
| 101 | $0.05 | 195095 |
| 102 | $0.05 | 196105 |
| 103 | $0.04 | 196745 |
| 104 | $0.05 | 197651 |
| 105 | $0.04 | 198060 |
| 106 | $0.04 | 198418 |
| 107 | $0.04 | 199054 |
| 108 | $0.05 | 199951 |
| 109 | $0.05 | 200671 |
| 110 | $0.06 | 202928 |
| 111 | $0.05 | 203905 |
| 112 | $0.05 | 205076 |
| 113 | $0.05 | 206151 |
| 114 | $0.05 | 206831 |
| 115 | $0.04 | 207108 |
| 116 | $0.05 | 207657 |
| 117 | $0.04 | 208023 |
| 118 | $0.05 | 208951 |
| 119 | $0.05 | 210224 |
| 120 | $0.05 | 211722 |
| 121 | $0.05 | 212287 |
| 122 | $0.05 | 213618 |
| 123 | $0.05 | 213992 |
| 124 | $0.05 | 215183 |
| 125 | $0.04 | 215416 |
| 126 | $0.05 | 216086 |
| 127 | $0.05 | 216620 |
| 128 | $0.05 | 217027 |
| 129 | $0.05 | 218056 |
| 130 | $0.05 | 218485 |
| 131 | $0.05 | 218758 |
| 132 | $0.05 | 219779 |
| 133 | $0.05 | 220040 |
| 134 | $0.08 | 224546 |
| 135 | $0.05 | 225479 |
| 136 | $0.05 | 226267 |
| 137 | $0.06 | 227562 |
| 138 | $0.07 | 230911 |
| 139 | $0.05 | 231432 |
| 140 | $0.05 | 231679 |
| 141 | $0.05 | 232595 |
| 142 | $0.05 | 233258 |
| 143 | $0.06 | 235064 |

#### Conductor comments, by family

| family | turns | output tokens | dollars |
| --- | ---: | ---: | ---: |
| ✅ Step done | 0 | 0 | $0.00 |
| ✅ Done | 0 | 0 | $0.00 |
| 🔴 Red | 0 | 0 | $0.00 |
| 🟢 Green | 0 | 0 | $0.00 |
| 🛠️ Refactor | 0 | 0 | $0.00 |
| 🔎 verify-green | 0 | 0 | $0.00 |
| 🔎 verify-refactor | 0 | 0 | $0.00 |
| 🔎 verify-<phase> (revised) | 0 | 0 | $0.00 |
| 🗺️ Plan | 0 | 0 | $0.00 |
| 🗺️ verify-plan | 0 | 0 | $0.00 |
| ▶️ Resuming | 0 | 0 | $0.00 |
| ⛔ Bailed | 0 | 0 | $0.00 |
| ⏹️ Stopped | 0 | 0 | $0.00 |
| Total | 0 | 0 | $0.00 |

#### Conductor by phase (estimated: each turn placed by its timestamp)

| phase | turns | $ |
| --- | ---: | ---: |
| between | 123 | 6.68 |
| plan | 9 | 0.56 |
| develop-green | 2 | 0.07 |
| develop-red | 1 | 0.04 |
| push | 2 | 0.08 |
| develop-diff | 2 | 0.09 |
| refactor-loop | 4 | 0.19 |

Models requested: VERI_MODEL unset, VERI_MODEL_DEVELOPER unset, VERI_MODEL_VERIFIER unset, VERI_MODEL_REVISE unset, VERI_MODEL_REVISE_GREEN unset, VERI_EFFORT_VERIFIER unset; models that answered: claude-opus-5-5, claude-sonnet-5-5.

#### By phase

| phase | attempts | PASS | REJECT | kills | wall s | API s | turns | input | output | cache read | cache creation | $ |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| plan | 2 | 2 | 0 | 0 | 45 | 41 | 9 | 18 | 4759 | 267126 | 69326 | 0.25 |
| diff | 11 | 5 | 1 | 0 | 820 | 111 | 56 | 98 | 14291 | 955314 | 216085 | 0.87 |
| red | 20 | 9 | 1 | 0 | 1569 | 305 | 123 | 232 | 41005 | 2885828 | 523763 | 2.33 |
| green | 16 | 4 | 1 | 0 | 2064 | 261 | 119 | 212 | 37254 | 2782514 | 436708 | 1.85 |
| red-contradicted | 1 | 0 | 0 | 0 | 39 | 25 | 9 | 16 | 3245 | 205698 | 26085 | 0.12 |
| refactor | 4 | 0 | 0 | 0 | 24 | 16 | 9 | 18 | 1798 | 151058 | 92370 | 0.26 |
| pin | 1 | 1 | 0 | 0 | 12 | 5 | 2 | 4 | 731 | 28970 | 18332 | 0.06 |
| red-supersede | 1 | 0 | 0 | 0 | 57 | 26 | 7 | 14 | 3596 | 177429 | 28933 | 0.13 |
| test-quality | 1 | 0 | 0 | 0 | 12 | 10 | 2 | 4 | 1131 | 28506 | 25768 | 0.08 |
| branch | 1 | 1 | 0 | 0 | 81 | 9 | 4 | 8 | 1018 | 77677 | 20023 | 0.07 |

#### REJECT outcomes

| phase | REJECT | caught | flipped | overturned | unresolved | pending | untracked |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| diff | 1 | 1 | 0 | 0 | 0 | 0 | 0 |
| red | 1 | 1 | 0 | 0 | 0 | 0 | 0 |
| green | 1 | 1 | 0 | 0 | 0 | 0 | 0 |

#### By model

| role | model | attempts | PASS | REJECT | kills | wall s | API s | turns | input | output | cache read | cache creation | $ |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| verifier | claude-sonnet-5-5 | 25 | 22 | 3 | 0 | 1971 | 265 | 113 | 220 | 33621 | 2343548 | 543896 | 1.93 |
| developer | claude-opus-5-5 | 7 | 0 | 0 | 0 | 633 | 98 | 43 | 80 | 12664 | 926325 | 179602 | 0.86 |
| developer | claude-sonnet-5-5 | 26 | 0 | 0 | 0 | 2119 | 446 | 184 | 324 | 62543 | 4290247 | 733895 | 3.21 |

#### Revise-green, by model

| model | leaves | PASS | REJECT |
| --- | ---: | ---: | ---: |
| claude-opus-5-5 | 1 | 1 | 0 |

#### Rework and waste, by phase

| phase | rework wall s | rework $ | waste wall s | waste $ |
| --- | ---: | ---: | ---: | ---: |
| plan | 0 | 0.00 | 0 | 0.00 |
| diff | 353 | 0.41 | 0 | 0.00 |
| red | 659 | 0.92 | 0 | 0.00 |
| green | 654 | 0.74 | 0 | 0.00 |
| red-contradicted | 0 | 0.00 | 0 | 0.00 |
| refactor | 0 | 0.00 | 0 | 0.00 |
| pin | 0 | 0.00 | 0 | 0.00 |
| red-supersede | 0 | 0.00 | 0 | 0.00 |
| test-quality | 0 | 0.00 | 0 | 0.00 |
| branch | 0 | 0.00 | 0 | 0.00 |

#### By step

| step | attempts | PASS | REJECT | kills | retries | no-verdict | API s | turns | input | output | cache read | cache creation | $ | wall s | revise | refactor | stopped | crossed at | split | kind |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | --- | --- | --- | --- | --- | --- | --- |
| Tests only, no production change: the older preflight cases that pin a baseline `detach-command.sh wait` call's whole argv compare only its first two arguments (`wait` and the run name) — in `skills/tdd/scripts/tests/py/unit/test_preflight.py` the `fast_wait`/`full_wait` checks of `test_3771_h_after_the_claim_step_3_runs_setup_body_detect_fast_baseline_full_tier_and_records_the_time`, the last-call check of `test_3771_j_baseline_wait_exit_3_makes_no_later_call_exits_3_and_ends_on_waiting_on_the_run_name`, the first-call checks of `test_3771_l_called_again_after_the_baseline_wait_exit_3_continues_from_that_wait_with_no_second_claim_or_start` and `test_3771_n_called_again_after_the_full_tier_wait_exit_3_continues_from_that_wait_with_no_start_and_the_first_baseline_seconds` — and the assertions that no call carries `--alone` are dropped from `test_3771_h_…` and `test_3771_i_red_baseline_wait_exit_1_stops_at_3_with_no_later_call_no_flake_read_and_no_suite_flake_event`, everything else those cases pin unchanged, so the waits may carry `--alone <alone-cmd>`; `test_preflight_resume.py` needs no edit, since `test_4023_a_moved_branch_is_pushed_with_the_pinned_lease_after_the_green_fast_tier_and_before_the_full_tier` already compares only each call's first two arguments ⟦diff-checked⟧ | 4 | 1 | 1 | 0 | 0 | 0 | 46 | 21 | 40 | 5777 | 403618 | 86746 | 0.41 | unknown | 1/2 | unknown | unknown |  |  | full |
| On a fresh launch the `detach-command.sh wait preflight-fast-<n>` call `preflight_baseline.start_fast` makes carries `--alone <alone-cmd>`, the command `detect-test-command.sh --tier "one test file"` printed, detected once before the fast tier starts; pinned by a small in-process case in `skills/tdd/scripts/tests/py/unit/test_preflight.py` whose fake `run_script` records the calls ⟦criterion 1⟧ | 16 | 5 | 1 | 0 | 0 | 0 | 290 | 113 | 200 | 40843 | 2659410 | 421314 | 1.85 | unknown | 1/2 | 0/5 | nothing-left |  |  | full |
| Tests only, no production change: in `skills/tdd/scripts/tests/py/unit/test_preflight_resume.py`, `test_4023_a_red_tier_on_a_resume_stops_with_the_waits_code_and_runs_no_red_suite_path` (both parametrisations) checks only the first two arguments of the last `detach-command.sh wait` call (`wait` and the run name) instead of its whole argv, so it holds both before and after the baseline waits carry `--alone <alone-cmd>`, everything else it pins unchanged ⟦diff-checked⟧ ⟦added⟧ ⟦criterion 1⟧ | 2 | 1 | 0 | 0 | 0 | 0 | 15 | 9 | 18 | 1813 | 171203 | 35865 | 0.12 | unknown | n/a | n/a | n/a |  |  | full |
| Tests only, no production change: in `skills/tdd/scripts/tests/py/unit/test_preflight_resume.py`, the line `assert fake.calls[-1][:2] == ("detach-command.sh", ("wait", "preflight-%s-12" % tier))` of `test_4023_a_red_tier_on_a_resume_stops_with_the_waits_code_and_runs_no_red_suite_path` compares the last call's whole argv tuple (each recorded call is `(name, args, cwd, env)`, so `[:2]` is the name and every argument), and so goes red on its `[fast]` parametrisation once the fast-tier wait carries `--alone <alone-cmd>`; it is changed to compare the name and only the first two arguments, `(fake.calls[-1][0], fake.calls[-1][1][:2])`, so it holds both before and after the waits carry `--alone`, everything else the case pins unchanged ⟦diff-checked⟧ ⟦added⟧ ⟦criterion 1⟧ | 2 | 1 | 0 | 0 | 0 | 0 | 14 | 8 | 14 | 1663 | 123798 | 34417 | 0.12 | unknown | n/a | n/a | n/a |  |  | full |
| On a fresh launch the `detach-command.sh wait preflight-full-<n>` call carries the same `--alone <alone-cmd>`; pinned by a small in-process case in `skills/tdd/scripts/tests/py/unit/test_preflight.py` whose fake `run_script` records the calls ⟦criterion 1⟧ | 5 | 2 | 0 | 0 | 0 | 0 | 41 | 25 | 46 | 5597 | 493949 | 136780 | 0.45 | unknown | unknown | 0/5 | nothing-left |  |  | full |
| When the fake `detach-command.sh wait preflight-fast-<n>` answers 0 only when given `--alone <alone-cmd>` (1 otherwise), preflight goes on past the fast tier and reads the full tier's command (`detect-test-command.sh --tier all`) instead of stopping at step 3; pinned by a small in-process case in `skills/tdd/scripts/tests/py/unit/test_preflight.py` ⟦criterion 3⟧ | 2 | 1 | 0 | 0 | 0 | 0 | 28 | 10 | 18 | 3922 | 219321 | 46878 | 0.18 | unknown | unknown | unknown | unknown |  |  | pin |
| A preflight that exited 3 waiting on its fast tier and is called again passes the same `--alone <alone-cmd>` to its resumed `wait preflight-fast-<n>`, read from the pending record the first call saved, with no `detect-test-command.sh --tier "one test file"` call before that wait; pinned by a small in-process case in `skills/tdd/scripts/tests/py/unit/test_preflight_resume.py` ⟦criterion 2⟧ | 16 | 5 | 1 | 0 | 0 | 0 | 261 | 105 | 202 | 34389 | 2509119 | 418361 | 1.94 | unknown | red 1/2, green 1/2 | 0/5 | nothing-left |  |  | full |
| Tests only, no production change: three older cases are updated to hold both before and after a resumed fast-tier wait reads its alone command from the pending record and passes `--alone <alone-cmd>`, everything else each pins unchanged: in `skills/tdd/scripts/tests/py/unit/test_preflight.py`, `test_4228_a_preflight_called_again_after_a_wait_marks_both_stages_again_and_ends_them_with_its_code[a saved fast-tier wait]` saves the fast record with the alone command as its third line (`fast\nmake unit\nmake test TESTS=$1`, which today's reader, taking only the second line, accepts as well), and `test_3771_m_resumed_baseline_wait_exit_0_refetches_the_issue_body_runs_the_full_tier_with_it_and_measures_the_baseline` checks the first call's name and first two arguments only and that a `--tier all` detection is made, no longer that a `--tier "one test file"` detection is; in `skills/tdd/scripts/tests/py/unit/test_preflight_resume.py`, `test_4023_called_again_under_the_same_conductor_it_continues_from_the_wait` compares the first call's name and only its first two arguments (each recorded call is `(name, args, cwd, env)`, so `fake.calls[0][:2]` today compares every argument) ⟦diff-checked⟧ ⟦added⟧ ⟦criterion 2⟧ | 2 | 1 | 0 | 0 | 0 | 0 | 20 | 14 | 18 | 3034 | 179922 | 39920 | 0.15 | unknown | n/a | n/a | n/a |  |  | full |
| A preflight that exited 3 waiting on its full tier and is called again passes the `--alone <alone-cmd>` its pending record holds to its resumed `wait preflight-full-<n>`; pinned by a small in-process case in `skills/tdd/scripts/tests/py/unit/test_preflight_resume.py` ⟦criterion 2⟧ | 6 | 2 | 0 | 0 | 0 | 0 | 44 | 22 | 42 | 6013 | 454977 | 147763 | 0.48 | unknown | unknown | 0/5 | nothing-left |  |  | full |

The figure comparable across runs is turns, the same measurement on any model; dollars are not comparable, the same measurement only at the same VERI_MODEL, VERI_MODEL_DEVELOPER, VERI_MODEL_VERIFIER, VERI_MODEL_REVISE and VERI_MODEL_REVISE_GREEN.

#### By refactor pass

| step | pass | refactor | stopped | verdict | revise | wall s | $ |
| --- | ---: | ---: | --- | --- | ---: | ---: | ---: |
| On a fresh launch the `detach-command.sh wait preflight-fast-<n>` call `preflight_baseline.start_fast` makes carries `--alone <alone-cmd>`, the command `detect-test-command.sh --tier "one test file"` printed, detected once before the fast tier starts; pinned by a small in-process case in `skills/tdd/scripts/tests/py/unit/test_preflight.py` whose fake `run_script` records the calls ⟦criterion 1⟧ | 1 | 0/5 | nothing-left | skipped | 0 | 6 | 0.06 |
| On a fresh launch the `detach-command.sh wait preflight-full-<n>` call carries the same `--alone <alone-cmd>`; pinned by a small in-process case in `skills/tdd/scripts/tests/py/unit/test_preflight.py` whose fake `run_script` records the calls ⟦criterion 1⟧ | 1 | 0/5 | nothing-left | skipped | 0 | 7 | 0.07 |
| A preflight that exited 3 waiting on its fast tier and is called again passes the same `--alone <alone-cmd>` to its resumed `wait preflight-fast-<n>`, read from the pending record the first call saved, with no `detect-test-command.sh --tier "one test file"` call before that wait; pinned by a small in-process case in `skills/tdd/scripts/tests/py/unit/test_preflight_resume.py` ⟦criterion 2⟧ | 1 | 0/5 | nothing-left | skipped | 0 | 7 | 0.07 |
| A preflight that exited 3 waiting on its full tier and is called again passes the `--alone <alone-cmd>` its pending record holds to its resumed `wait preflight-full-<n>`; pinned by a small in-process case in `skills/tdd/scripts/tests/py/unit/test_preflight_resume.py` ⟦criterion 2⟧ | 1 | 0/5 | nothing-left | skipped | 0 | 4 | 0.06 |

#### Structural pass

Stopped: nothing-structural

#### Refactor totals

| step | passes | transforms | landed nothing | stopped |
| --- | ---: | ---: | ---: | --- |
| On a fresh launch the `detach-command.sh wait preflight-fast-<n>` call `preflight_baseline.start_fast` makes carries `--alone <alone-cmd>`, the command `detect-test-command.sh --tier "one test file"` printed, detected once before the fast tier starts; pinned by a small in-process case in `skills/tdd/scripts/tests/py/unit/test_preflight.py` whose fake `run_script` records the calls ⟦criterion 1⟧ | 1 | 0 | 1 | nothing-left 1 |
| On a fresh launch the `detach-command.sh wait preflight-full-<n>` call carries the same `--alone <alone-cmd>`; pinned by a small in-process case in `skills/tdd/scripts/tests/py/unit/test_preflight.py` whose fake `run_script` records the calls ⟦criterion 1⟧ | 1 | 0 | 1 | nothing-left 1 |
| A preflight that exited 3 waiting on its fast tier and is called again passes the same `--alone <alone-cmd>` to its resumed `wait preflight-fast-<n>`, read from the pending record the first call saved, with no `detect-test-command.sh --tier "one test file"` call before that wait; pinned by a small in-process case in `skills/tdd/scripts/tests/py/unit/test_preflight_resume.py` ⟦criterion 2⟧ | 1 | 0 | 1 | nothing-left 1 |
| A preflight that exited 3 waiting on its full tier and is called again passes the `--alone <alone-cmd>` its pending record holds to its resumed `wait preflight-full-<n>`; pinned by a small in-process case in `skills/tdd/scripts/tests/py/unit/test_preflight_resume.py` ⟦criterion 2⟧ | 1 | 0 | 1 | nothing-left 1 |
| issue | 5 | ? | ? | nothing-left 4, nothing-structural 1 |

#### Test-command seconds, by tier

| tier | run 1 s | run 2 s | run 3 s | run 4 s | run 5 s | run 6 s | run 7 s | run 8 s | run 9 s | run 10 s | run 11 s | run 12 s | run 13 s | run 14 s | run 15 s | run 16 s | run 17 s | run 18 s | run 19 s | run 20 s | run 21 s | run 22 s | run 23 s | run 24 s | run 25 s | run 26 s | run 27 s | run 28 s | run 29 s | run 30 s | run 31 s | run 32 s | run 33 s | run 34 s | run 35 s | run 36 s | run 37 s | run 38 s | run 39 s | run 40 s | run 41 s | run 42 s | run 43 s |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| fast | 46 | 75 | 53 | 103 | 88 | 62 | 61 | 45 | 51 | 46 | 43 | 47 | 0 | 76 | 64 | 0 | 47 | 0 | 48 | 47 | 49 | 54 | 42 | 48 | 0 | 44 | 49 | 0 | 61 | 53 | 0 |  |  |  |  |  |  |  |  |  |  |  |  |
| changed | 42 | 7 | 12 | 15 | 12 | 13 | 56 | 15 | 25 | 15 | 4 | 13 | 15 | 4 | 8 | 15 | 13 | 15 | 15 | 11 | 384 | 16 | 11 | 11 | 11 | 54 | 11 | 0 | 13 | 5 | 5 | 10 | 16 | 13 | 14 | 15 | 14 | 14 | 0 | 34 | 73 | 16 | 0 |
| target | 3 | 3 | 4 | 4 | 4 | 50 |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |

#### Stages

| stage | runs | ok | failed | no answer | nothing | unended | wall s |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| preflight | 2 | 2 | 0 | 0 | 0 | 0 | 200 |
| baseline | 2 | 2 | 0 | 0 | 0 | 0 | 151 |
| plan | 1 | 1 | 0 | 0 | 0 | 0 | 61 |
| push | 20 | 20 | 0 | 0 | 0 | 0 | 41 |
| draft-pr | 1 | 1 | 0 | 0 | 0 | 0 | 2 |
| rebase | 3 | 1 | 0 | 0 | 2 | 0 | 5 |
| refactor-loop | 4 | 4 | 0 | 0 | 0 | 0 | 125 |

#### Total

| run | turns | input | output | cache read | cache creation | $ |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| total | 362 | 670 | 120014 | 10123371 | 1586561 | 13.72 (estimate) |

Not counted: the CI wait after readying and `pr-finish.sh`, which run after this report is committed.

#### Green rejects

| step | attempt | route | check | reason |
| --- | ---: | --- | ---: | --- |
| A preflight that exited 3 waiting on its fast tier and is called again passes the same `--alone <alone-cmd>` to its resumed `wait preflight-fast-<n>`, read from the pending record the first call saved, with no `detect-test-command.sh --tier "one test file"` call before that wait; pinned by a small in-process case in `skills/tdd/scripts/tests/py/unit/test_preflight_resume.py` ⟦criterion 2⟧ | 1 | revise | 4 | The target test passes, `make unit` is green, and the 248 `changed` cases are green. `skills/tdd/scripts/veri/preflight_baseline.py` has two survivors, each green under both the `changed` and the fast probe: |

Green rejects by route: revise 1
Green rejects by check: 4 1, unnamed 0

#### Launch cost, by role

| role | model | leaves | first-turn cache creation | first-turn cache read | first-turn input |
| --- | --- | ---: | ---: | ---: | ---: |
| verifier | claude-sonnet-5-5 | 25 | 436656 | 166210 | 50 |
| developer | claude-sonnet-5-5 | 29 | 518065 | 171761 | 58 |
| developer | claude-opus-5-5 | 4 | 87388 | 5905 | 8 |
