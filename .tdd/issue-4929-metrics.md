### 📊 Metrics — issue 4929

Wall time for the issue: 4161 s, from the last `resume`, or the first event of the log when there is none, to the mark that ended the run.
Seconds the machine was not running inside that span: 0 s, excluded from it.
Steps done: 5 of 10 planned.
Outcome: the run bailed — revise-exhausted, a process failure.
Lane: ready-for-agent
Cost is every leaf of the run, and the conductor own spending.
Conductor own spending: $10.70 over 187 turns, in 7 sessions, on opus (estimate).
The Conductor own spending figure is estimated: the output tokens of a session without a result record are not yet known.
Conductor context: first turn 85674 tokens, largest 91669 tokens
Conductor context: first turn 85659 tokens, largest 117179 tokens
Conductor context: first turn 85885 tokens, largest 115611 tokens
Conductor context: first turn 85805 tokens, largest 118122 tokens
Conductor context: first turn 65589 tokens, largest 68557 tokens
Conductor context: first turn 85804 tokens, largest 116454 tokens
Conductor context: first turn 41430 tokens, largest 47250 tokens
Conductor context: first turn 85860 tokens, largest 111263 tokens
Conductor context: first turn 112154 tokens, largest 115371 tokens
Conductor context: first turn 116002 tokens, largest 116842 tokens
Conductor context: first turn 33409 tokens, largest 70901 tokens
Conductor context: first turn 71553 tokens, largest 74133 tokens
Conductor context: first turn 74624 tokens, largest 74951 tokens
Conductor context: first turn 75321 tokens, largest 75853 tokens
Conductor context: first turn 76304 tokens, largest 88616 tokens
The per-turn dollars are estimated: each turn's non-output usage priced, plus a share of the result record's remaining cost.

#### Conductor per turn

| turn | dollars | context |
| --- | ---: | ---: |
| 1 | $0.54 | 85674 |
| 2 | $0.05 | 88180 |
| 3 | $0.02 | 88474 |
| 4 | $0.04 | 90234 |
| 5 | $0.03 | 91436 |
| 6 | $0.03 | 91669 |
| 7 | $0.55 | 85659 |
| 8 | $0.05 | 88186 |
| 9 | $0.07 | 93284 |
| 10 | $0.04 | 93967 |
| 11 | $0.05 | 96569 |
| 12 | $0.05 | 99401 |
| 13 | $0.05 | 100976 |
| 14 | $0.04 | 102165 |
| 15 | $0.04 | 103792 |
| 16 | $0.06 | 106969 |
| 17 | $0.04 | 107526 |
| 18 | $0.05 | 109816 |
| 19 | $0.04 | 110644 |
| 20 | $0.04 | 110878 |
| 21 | $0.03 | 111572 |
| 22 | $0.04 | 111872 |
| 23 | $0.04 | 112117 |
| 24 | $0.03 | 112485 |
| 25 | $0.06 | 114634 |
| 26 | $0.05 | 117179 |
| 27 | $0.16 | 36276 |
| 28 | $0.55 | 85885 |
| 29 | $0.05 | 88455 |
| 30 | $0.03 | 89125 |
| 31 | $0.09 | 97146 |
| 32 | $0.04 | 97442 |
| 33 | $0.03 | 97894 |
| 34 | $0.03 | 98374 |
| 35 | $0.06 | 101228 |
| 36 | $0.04 | 103293 |
| 37 | $0.05 | 105392 |
| 38 | $0.04 | 106123 |
| 39 | $0.05 | 108748 |
| 40 | $0.06 | 111901 |
| 41 | $0.04 | 112723 |
| 42 | $0.03 | 113255 |
| 43 | $0.04 | 113813 |
| 44 | $0.04 | 114529 |
| 45 | $0.04 | 115611 |
| 46 | $0.17 | 38200 |
| 47 | $0.03 | 39684 |
| 48 | $0.09 | 48201 |
| 49 | $0.02 | 48945 |
| 50 | $0.05 | 52128 |
| 51 | $0.04 | 54450 |
| 52 | $0.03 | 55801 |
| 53 | $0.03 | 56661 |
| 54 | $0.03 | 57821 |
| 55 | $0.04 | 60711 |
| 56 | $0.04 | 62034 |
| 57 | $0.03 | 62845 |
| 58 | $0.02 | 63078 |
| 59 | $0.03 | 63540 |
| 60 | $0.05 | 66977 |
| 61 | $0.02 | 67169 |
| 62 | $0.03 | 67958 |
| 63 | $0.04 | 70217 |
| 64 | $0.04 | 71380 |
| 65 | $0.02 | 71787 |
| 66 | $0.04 | 72750 |
| 67 | $0.03 | 74101 |
| 68 | $0.05 | 76643 |
| 69 | $0.03 | 77366 |
| 70 | $0.55 | 85805 |
| 71 | $0.05 | 88323 |
| 72 | $0.08 | 93905 |
| 73 | $0.04 | 95299 |
| 74 | $0.04 | 97299 |
| 75 | $0.08 | 103257 |
| 76 | $0.04 | 104306 |
| 77 | $0.04 | 105291 |
| 78 | $0.05 | 106899 |
| 79 | $0.04 | 107840 |
| 80 | $0.04 | 108456 |
| 81 | $0.04 | 108886 |
| 82 | $0.03 | 109271 |
| 83 | $0.11 | 118122 |
| 84 | $0.15 | 35393 |
| 85 | $0.03 | 37566 |
| 86 | $0.03 | 39024 |
| 87 | $0.04 | 41407 |
| 88 | $0.03 | 42110 |
| 89 | $0.08 | 50174 |
| 90 | $0.03 | 50506 |
| 91 | $0.02 | 51109 |
| 92 | $0.07 | 56900 |
| 93 | $0.04 | 58382 |
| 94 | $0.03 | 59312 |
| 95 | $0.03 | 60068 |
| 96 | $0.05 | 64268 |
| 97 | $0.03 | 64705 |
| 98 | $0.03 | 65171 |
| 99 | $0.03 | 65589 |
| 100 | $0.03 | 67460 |
| 101 | $0.03 | 68557 |
| 102 | $0.55 | 85804 |
| 103 | $0.04 | 87719 |
| 104 | $0.04 | 88373 |
| 105 | $0.03 | 88749 |
| 106 | $0.03 | 89781 |
| 107 | $0.10 | 98443 |
| 108 | $0.03 | 98880 |
| 109 | $0.04 | 99954 |
| 110 | $0.04 | 100488 |
| 111 | $0.05 | 103705 |
| 112 | $0.04 | 104246 |
| 113 | $0.03 | 104840 |
| 114 | $0.12 | 115984 |
| 115 | $0.04 | 116454 |
| 116 | $0.15 | 35767 |
| 117 | $0.02 | 36172 |
| 118 | $0.02 | 36398 |
| 119 | $0.02 | 36635 |
| 120 | $0.04 | 39867 |
| 121 | $0.02 | 40324 |
| 122 | $0.02 | 40470 |
| 123 | $0.03 | 40982 |
| 124 | $0.02 | 41430 |
| 125 | $0.02 | 42626 |
| 126 | $0.05 | 46453 |
| 127 | $0.02 | 47250 |
| 128 | $0.55 | 85860 |
| 129 | $0.04 | 88362 |
| 130 | $0.02 | 88933 |
| 131 | $0.10 | 97519 |
| 132 | $0.02 | 97872 |
| 133 | $0.07 | 103272 |
| 134 | $0.05 | 106127 |
| 135 | $0.03 | 107073 |
| 136 | $0.03 | 107571 |
| 137 | $0.03 | 107777 |
| 138 | $0.05 | 110899 |
| 139 | $0.03 | 111263 |
| 140 | $0.04 | 112154 |
| 141 | $0.04 | 114031 |
| 142 | $0.03 | 114851 |
| 143 | $0.04 | 115371 |
| 144 | $0.03 | 116002 |
| 145 | $0.03 | 116486 |
| 146 | $0.03 | 116842 |
| 147 | $0.13 | 33409 |
| 148 | $0.03 | 35092 |
| 149 | $0.03 | 35427 |
| 150 | $0.03 | 37760 |
| 151 | $0.08 | 44809 |
| 152 | $0.04 | 47147 |
| 153 | $0.03 | 48454 |
| 154 | $0.04 | 51380 |
| 155 | $0.05 | 54372 |
| 156 | $0.03 | 55183 |
| 157 | $0.03 | 56563 |
| 158 | $0.03 | 57603 |
| 159 | $0.09 | 65290 |
| 160 | $0.03 | 66741 |
| 161 | $0.03 | 67429 |
| 162 | $0.05 | 70500 |
| 163 | $0.03 | 70901 |
| 164 | $0.02 | 71553 |
| 165 | $0.04 | 73330 |
| 166 | $0.02 | 73806 |
| 167 | $0.02 | 74133 |
| 168 | $0.02 | 74624 |
| 169 | $0.02 | 74951 |
| 170 | $0.02 | 75321 |
| 171 | $0.02 | 75493 |
| 172 | $0.02 | 75853 |
| 173 | $0.02 | 76304 |
| 174 | $0.03 | 77536 |
| 175 | $0.04 | 80995 |
| 176 | $0.02 | 81650 |
| 177 | $0.02 | 81969 |
| 178 | $0.02 | 82723 |
| 179 | $0.02 | 83607 |
| 180 | $0.05 | 87227 |
| 181 | $0.03 | 88616 |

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
| 🗺️ Plan | 1 | 317 | $0.01 |
| 🗺️ verify-plan | 0 | 0 | $0.00 |
| ▶️ Resuming | 0 | 0 | $0.00 |
| ⛔ Bailed | 0 | 0 | $0.00 |
| ⏹️ Stopped | 0 | 0 | $0.00 |
| Total | 1 | 317 | $0.01 |

#### Conductor by phase (estimated: each turn placed by its timestamp)

| phase | turns | $ |
| --- | ---: | ---: |
| between | 127 | 8.64 |
| plan | 2 | 0.09 |
| develop-green | 7 | 0.24 |
| untimed | 6 | 0.00 |
| refactor-loop | 30 | 1.29 |
| verify-refactor | 1 | 0.03 |
| verify-diff | 2 | 0.06 |
| verify-red | 3 | 0.13 |
| preflight | 1 | 0.04 |
| develop-red | 1 | 0.03 |
| revise-red | 1 | 0.03 |
| revise-green | 4 | 0.09 |
| verify-green | 1 | 0.02 |
| develop-exhausted | 1 | 0.02 |

Models requested: VERI_MODEL unset, VERI_MODEL_DEVELOPER unset, VERI_MODEL_VERIFIER unset, VERI_MODEL_REVISE unset, VERI_MODEL_REVISE_GREEN unset, VERI_EFFORT_VERIFIER unset; models that answered: claude-opus-5-5, claude-sonnet-5-5.

#### By phase

| phase | attempts | PASS | REJECT | kills | wall s | API s | turns | input | output | cache read | cache creation | $ |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| contradiction | 10 | 0 | 0 | 0 | 90 | 54 | 10 | 20 | 7685 | 12710 | 107994 | 0.35 |
| plan | 6 | 4 | 2 | 0 | 381 | 235 | 53 | 106 | 30420 | 2355760 | 290924 | 1.27 |
| red | 12 | 6 | 0 | 0 | 2211 | 207 | 71 | 138 | 25650 | 1699889 | 302685 | 1.33 |
| green | 14 | 4 | 3 | 0 | 3556 | 298 | 98 | 188 | 37309 | 2217502 | 368357 | 1.75 |
| refactor | 5 | 1 | 0 | 0 | 750 | 48 | 17 | 34 | 6027 | 324680 | 140368 | 0.44 |
| cover | 2 | 0 | 0 | 0 | 441 | 40 | 16 | 32 | 5352 | 348059 | 41938 | 0.19 |
| structural | 2 | 0 | 0 | 0 | 52 | 25 | 10 | 20 | 3613 | 216364 | 40002 | 0.16 |
| diff | 2 | 1 | 0 | 0 | 536 | 25 | 11 | 22 | 2933 | 198718 | 56352 | 0.19 |
| red-missing | 1 | 0 | 0 | 0 | 34 | 17 | 4 | 8 | 2417 | 84047 | 22344 | 0.09 |
| pin | 1 | 0 | 1 | 0 | 31 | 11 | 3 | 6 | 1405 | 52350 | 19283 | 0.07 |
| exhausted | 1 | 0 | 0 | 0 | 16 | 12 | 2 | 4 | 1167 | 21148 | 23266 | 0.14 |

#### REJECT outcomes

| phase | REJECT | caught | flipped | overturned | unresolved | pending | untracked |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| plan | 2 | 2 | 0 | 0 | 0 | 0 | 0 |
| green | 3 | 0 | 0 | 0 | 3 | 0 | 0 |
| pin | 1 | 0 | 0 | 0 | 1 | 0 | 0 |

#### By model

| role | model | attempts | PASS | REJECT | kills | wall s | API s | turns | input | output | cache read | cache creation | $ |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| verifier | claude-sonnet-5-5 | 22 | 16 | 6 | 0 | 4276 | 495 | 146 | 288 | 62696 | 4401828 | 663994 | 2.73 |
| developer | claude-sonnet-5-5 | 18 | 0 | 0 | 0 | 2481 | 254 | 98 | 190 | 33220 | 2087427 | 470946 | 1.72 |
| developer | claude-opus-5-5 | 6 | 0 | 0 | 0 | 1251 | 169 | 41 | 80 | 20377 | 1029262 | 170579 | 1.18 |

#### Revise-green, by model

| model | leaves | PASS | REJECT |
| --- | ---: | ---: | ---: |
| claude-opus-5-5 | 2 | 0 | 2 |

#### Rework and waste, by phase

| phase | rework wall s | rework $ | waste wall s | waste $ |
| --- | ---: | ---: | ---: | ---: |
| contradiction | 0 | 0.00 | 0 | 0.00 |
| plan | 0 | 0.00 | 0 | 0.00 |
| red | 0 | 0.00 | 803 | 0.73 |
| green | 0 | 0.00 | 2164 | 1.18 |
| refactor | 0 | 0.00 | 708 | 0.22 |
| cover | 0 | 0.00 | 441 | 0.19 |
| structural | 0 | 0.00 | 52 | 0.16 |
| diff | 0 | 0.00 | 536 | 0.19 |
| red-missing | 0 | 0.00 | 34 | 0.09 |
| pin | 0 | 0.00 | 31 | 0.07 |
| exhausted | 0 | 0.00 | 16 | 0.14 |

#### By step

| step | attempts | PASS | REJECT | kills | retries | no-verdict | API s | turns | input | output | cache read | cache creation | $ | wall s | revise | refactor | stopped | crossed at | split | kind |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | --- | --- | --- | --- | --- | --- | --- |
| `wrong-test-route.sh` on a green report whose `SUPERSEDED:` lines name two or more older cases, one of them defined in no test file or in several (the `supersede` route's `None in where` refusal), exits 2 and writes a non-empty stderr reason naming that case ⟦criterion 1⟧ | 5 | 2 | 0 | 0 | 0 | 0 | 53 | 23 | 44 | 6632 | 473345 | 105709 | 0.38 | unknown | unknown | 0/5 | nothing-left |  |  | full |
| `wrong-test-route.sh` on a green report whose routed contradicted case (named without a `<file>::` prefix) is defined in no test file or in several (the `where is None` refusal), exits 2 and writes a non-empty stderr reason naming that case ⟦criterion 1⟧ | 10 | 3 | 0 | 0 | 0 | 0 | 127 | 49 | 98 | 16121 | 990891 | 257406 | 0.90 | unknown | unknown | 1/5 | nothing-left |  |  | full |
| Test-only, no production change: in `skills/tdd/scripts/tests/py/unit/test_wrong_test_route.py`, the three committed cases `test_main_3785_exits_2_with_nothing_on_stdout_for_a_contradicted_case_that_resolves_to_no_test_once_the_step_log_holds_a_reroute_event`, `test_main_3785_exits_2_with_nothing_on_stdout_for_a_superseded_case_that_resolves_to_no_test_once_the_step_log_holds_a_reroute_event` and `test_main_3785_exits_2_with_nothing_on_stdout_for_a_superseded_case_defined_in_more_than_one_test_file_once_the_step_log_holds_a_reroute_event` keep asserting exit 2 and an empty stdout but no longer pin an empty stderr, every other assertion unchanged ⟦diff-checked⟧ ⟦criterion 1⟧ | 2 | 1 | 0 | 0 | 0 | 0 | 25 | 11 | 22 | 2933 | 198718 | 56352 | 0.19 | unknown | n/a | n/a | n/a |  |  | full |
| `wrong-test-route.sh` on a green report whose `CONTRADICTS:` line names a `test_`-spelled case that is not the step's own case and is defined in no test file, exits 2 and writes a non-empty stderr reason naming that case ⟦criterion 1⟧ | 5 | 2 | 0 | 0 | 0 | 0 | 77 | 31 | 60 | 9667 | 697564 | 141996 | 0.52 | unknown | unknown | 0/5 | nothing-left |  |  | full |
| `wrong-test-route.sh` on a green report whose superseded cases cannot be resolved (the `_unresolved_superseded` refusal), exits 2 and writes a non-empty stderr reason naming what it could not resolve ⟦criterion 1⟧ | 5 | 2 | 0 | 0 | 0 | 0 | 83 | 33 | 60 | 10810 | 716898 | 122050 | 0.49 | unknown | unknown | 0/5 | nothing-left |  |  | full |
| `wrong-test-route.sh` on a green report whose `CONTRADICTS:` value holds only prose (a quoted phrase, no `test_`/`Test` name) and whose `WRONG_TEST:` line names a case defined in a test file, routes on that named case (exit 0) instead of exiting 2 ⟦criterion 2⟧ | 13 | 2 | 4 | 0 | 0 | 0 | 318 | 85 | 168 | 39710 | 2085341 | 331082 | 1.88 | unknown | red 1/2, green 2/2 | unknown | unknown |  |  | full |

The figure comparable across runs is turns, the same measurement on any model; dollars are not comparable, the same measurement only at the same VERI_MODEL, VERI_MODEL_DEVELOPER, VERI_MODEL_VERIFIER, VERI_MODEL_REVISE and VERI_MODEL_REVISE_GREEN.

#### By refactor pass

| step | pass | refactor | stopped | verdict | revise | wall s | $ |
| --- | ---: | ---: | --- | --- | ---: | ---: | ---: |
| `wrong-test-route.sh` on a green report whose `SUPERSEDED:` lines name two or more older cases, one of them defined in no test file or in several (the `supersede` route's `None in where` refusal), exits 2 and writes a non-empty stderr reason naming that case ⟦criterion 1⟧ | 1 | 0/5 | nothing-left | skipped | 0 | 6 | 0.05 |
| `wrong-test-route.sh` on a green report whose routed contradicted case (named without a `<file>::` prefix) is defined in no test file or in several (the `where is None` refusal), exits 2 and writes a non-empty stderr reason naming that case ⟦criterion 1⟧ | 1 | 1/5 | nothing-left | PASS | 0 | 708 | 0.22 |
| `wrong-test-route.sh` on a green report whose `CONTRADICTS:` line names a `test_`-spelled case that is not the step's own case and is defined in no test file, exits 2 and writes a non-empty stderr reason naming that case ⟦criterion 1⟧ | 1 | 0/5 | nothing-left | skipped | 0 | 21 | 0.10 |
| `wrong-test-route.sh` on a green report whose superseded cases cannot be resolved (the `_unresolved_superseded` refusal), exits 2 and writes a non-empty stderr reason naming what it could not resolve ⟦criterion 1⟧ | 1 | 0/5 | nothing-left | skipped | 0 | 15 | 0.08 |

#### Refactor totals

| step | passes | transforms | landed nothing | stopped |
| --- | ---: | ---: | ---: | --- |
| `wrong-test-route.sh` on a green report whose `SUPERSEDED:` lines name two or more older cases, one of them defined in no test file or in several (the `supersede` route's `None in where` refusal), exits 2 and writes a non-empty stderr reason naming that case ⟦criterion 1⟧ | 1 | 0 | 1 | nothing-left 1 |
| `wrong-test-route.sh` on a green report whose routed contradicted case (named without a `<file>::` prefix) is defined in no test file or in several (the `where is None` refusal), exits 2 and writes a non-empty stderr reason naming that case ⟦criterion 1⟧ | 1 | 1 | 0 | nothing-left 1 |
| `wrong-test-route.sh` on a green report whose `CONTRADICTS:` line names a `test_`-spelled case that is not the step's own case and is defined in no test file, exits 2 and writes a non-empty stderr reason naming that case ⟦criterion 1⟧ | 1 | 0 | 1 | nothing-left 1 |
| `wrong-test-route.sh` on a green report whose superseded cases cannot be resolved (the `_unresolved_superseded` refusal), exits 2 and writes a non-empty stderr reason naming what it could not resolve ⟦criterion 1⟧ | 1 | 0 | 1 | nothing-left 1 |
| issue | 4 | 1 | 3 | nothing-left 4 |

#### Test-command seconds, by tier

| tier | run 1 s | run 2 s | run 3 s | run 4 s | run 5 s | run 6 s | run 7 s | run 8 s | run 9 s | run 10 s | run 11 s | run 12 s | run 13 s | run 14 s | run 15 s | run 16 s | run 17 s | run 18 s | run 19 s | run 20 s | run 21 s | run 22 s | run 23 s | run 24 s | run 25 s | run 26 s | run 27 s | run 28 s | run 29 s | run 30 s | run 31 s | run 32 s | run 33 s | run 34 s | run 35 s | run 36 s | run 37 s | run 38 s | run 39 s | run 40 s | run 41 s | run 42 s | run 43 s | run 44 s |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| changed | 22 | 21 | 24 | 13 | 39 | 9 | 18 | 351 | 224 | 43 | 14 | 172 | 17 | 68 | 68 | 13 | 447 | 158 | 11 | 27 | 294 | 189 | 29 | 0 | 13 | 5 | 16 | 25 | 9 | 0 | 13 | 157 | 19 | 13 | 0 | 11 | 8 | 14 | 10 | 12 | 9 | 117 | 15 | 0 |
| fast | 115 | 156 | 0 | 175 | 350 | 0 | 227 | 194 | 130 | 144 | 274 | 0 | 152 | 135 | 130 | 278 | 254 | 0 | 248 | 143 | 0 | 103 | 151 | 131 | 0 |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |
| target | 144 | 57 | 84 | 7 | 8 | 8 | 8 | 7 | 45 |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |

#### Stages

| stage | runs | ok | failed | no answer | nothing | unended | wall s |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| preflight | 6 | 5 | 1 | 0 | 0 | 0 | 1803 |
| baseline | 5 | 5 | 0 | 0 | 0 | 0 | 965 |
| plan | 1 | 1 | 0 | 0 | 0 | 0 | 9 |
| push | 17 | 17 | 0 | 0 | 0 | 0 | 38 |
| draft-pr | 1 | 1 | 0 | 0 | 0 | 0 | 2 |
| refactor-loop | 4 | 4 | 0 | 0 | 0 | 0 | 1632 |
| rebase | 4 | 2 | 2 | 0 | 0 | 0 | 20 |

#### Total

| run | turns | input | output | cache read | cache creation | $ |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| total | 295 | 578 | 123978 | 7531227 | 1413513 | 16.68 (estimate) |

Not counted: the CI wait after readying and `pr-finish.sh`, which run after this report is committed.

#### Green rejects

| step | attempt | route | check | reason |
| --- | ---: | --- | ---: | --- |
| `wrong-test-route.sh` on a green report whose `CONTRADICTS:` value holds only prose (a quoted phrase, no `test_`/`Test` name) and whose `WRONG_TEST:` line names a case defined in a test file, routes on that named case (exit 0) instead of exiting 2 ⟦criterion 2⟧ | 1 | missing | 3 | MISSING_TEST: a green report whose `CONTRADICTS:` line names a `test_`-spelled case defined in no test file still exits 2 with a stderr reason even when its `WRONG_TEST:` line names a case defined in a test file |
| `wrong-test-route.sh` on a green report whose `CONTRADICTS:` value holds only prose (a quoted phrase, no `test_`/`Test` name) and whose `WRONG_TEST:` line names a case defined in a test file, routes on that named case (exit 0) instead of exiting 2 ⟦criterion 2⟧ | 1 | revise | 4 | The target test, `make unit` and the changed files are all green, but two pieces of new code in skills/tdd/scripts/veri/wrong_test_route.py can be removed with every changed-file test staying green (mutation-probe.sh exit 1). Remove or simplify each: |
| `wrong-test-route.sh` on a green report whose `CONTRADICTS:` value holds only prose (a quoted phrase, no `test_`/`Test` name) and whose `WRONG_TEST:` line names a case defined in a test file, routes on that named case (exit 0) instead of exiting 2 ⟦criterion 2⟧ | 1 | bail | 4 | Target, `make unit` (10610 passed) and the changed tier (264 passed) are green, and removing the guard turns the target red, but `wrong_test_route.py:486-487` (`if _existing_other(_wrong_test_cases(argv[0]), argv[1]): ghosts = []`) also drops `test_`/`Test`-spelled names that match no test: narrowing it to `ghosts = [g for g in ghosts if re.match(r"test_\|Test[A-Z]", g)]` kept all 264 changed-tier cases green, so no test needs that extra reach, which goes beyond the prose-only criterion and silently routes away from the `:488-490` exit 2 for a `test_`-spelled name matching no test. Narrow the guard to drop only prose names. |

Green rejects by route: bail 1, missing 1, revise 1
Green rejects by check: 3 1, 4 2, unnamed 0

#### Launch cost, by role

| role | model | leaves | first-turn cache creation | first-turn cache read | first-turn input |
| --- | --- | ---: | ---: | ---: | ---: |
| grader | claude-sonnet-5-5 | 10 | 107994 | 12710 | 20 |
| verifier | claude-sonnet-5-5 | 22 | 481506 | 131013 | 44 |
| developer | claude-sonnet-5-5 | 20 | 342975 | 119125 | 40 |
| developer | claude-opus-5-5 | 4 | 79481 | 11888 | 8 |
