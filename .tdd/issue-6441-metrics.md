### 📊 Metrics — issue 6441

Wall time for the issue: 39014 s, summed over the run's launches, without the time between them.
Seconds the machine was not running inside that span: 2 s, excluded from it.
Steps done: 44 of 44 planned.
GitHub calls: 636; largest kinds: GET repos/{owner}/{repo}/issues/{n} 120, POST repos/{owner}/{repo}/issues/{n}/comments 82, GET repos/{owner}/{repo}/issues/{n}/comments?per_page={v}&page={v} 70
Outcome: the run bailed — branch-rejected, a process failure.
Lane: ready-for-agent
Bail: 1798521446 row-untraced
Bail: 1798522089 row-untraced
Bail: 1798532288 verify-timeout
Bail: 1798535547 branch-rejected
Bail: 1798549893 branch-rejected
Suite flakes: skills/tdd/scripts/tests/py/unit/test_idle_watch.py::test_4254_an_idle_leg_asks_one_worker_at_a_time_for_its_stacks_waiting_between_so_their_dumps_never_interleave.
Cost is every leaf of the run, and the conductor own spending.
Conductor own spending: $15.31 over 327 turns, in 7 sessions, on opus.
Conductor context: first turn 22126 tokens, largest 204689 tokens
Conductor context: first turn 22126 tokens, largest 129263 tokens
Conductor context: first turn 22126 tokens, largest 146310 tokens
Conductor context: first turn 22126 tokens, largest 124321 tokens
The per-turn dollars are estimated: each turn's non-output usage priced, plus a share of the result record's remaining cost.

#### Conductor per turn

| turn | dollars | context |
| --- | ---: | ---: |
| 1 | $0.15 | 22126 |
| 2 | $-0.12 | 29775 |
| 3 | $-0.14 | 36248 |
| 4 | $0.00 | 47048 |
| 5 | $0.12 | 61403 |
| 6 | $0.05 | 72689 |
| 7 | $0.63 | 102704 |
| 8 | $0.63 | 131242 |
| 9 | $0.46 | 152728 |
| 10 | $0.52 | 175315 |
| 11 | $0.07 | 181436 |
| 12 | $0.09 | 187849 |
| 13 | $0.09 | 194301 |
| 14 | $0.00 | 197284 |
| 15 | $0.01 | 200245 |
| 16 | $0.01 | 203255 |
| 17 | $-0.04 | 204689 |
| 18 | $-0.12 | 22126 |
| 19 | $0.12 | 29955 |
| 20 | $0.10 | 36639 |
| 21 | $0.38 | 52447 |
| 22 | $0.41 | 68727 |
| 23 | $0.00 | 70227 |
| 24 | $0.01 | 72001 |
| 25 | $0.10 | 76653 |
| 26 | $0.07 | 80292 |
| 27 | $0.03 | 81948 |
| 28 | $0.03 | 84128 |
| 29 | $0.02 | 85569 |
| 30 | $0.03 | 87051 |
| 31 | $0.00 | 87806 |
| 32 | $0.00 | 88286 |
| 33 | $-0.01 | 88495 |
| 34 | $-0.01 | 88967 |
| 35 | $0.00 | 89331 |
| 36 | $0.00 | 89883 |
| 37 | $0.00 | 90325 |
| 38 | $-0.01 | 90534 |
| 39 | $0.00 | 90958 |
| 40 | $-0.01 | 91169 |
| 41 | $0.00 | 91595 |
| 42 | $0.00 | 91807 |
| 43 | $0.00 | 92343 |
| 44 | $0.00 | 92572 |
| 45 | $0.00 | 92996 |
| 46 | $-0.01 | 93207 |
| 47 | $0.01 | 93638 |
| 48 | $-0.01 | 93871 |
| 49 | $0.01 | 94302 |
| 50 | $0.00 | 94513 |
| 51 | $0.00 | 94944 |
| 52 | $0.00 | 95159 |
| 53 | $0.01 | 95594 |
| 54 | $0.00 | 95809 |
| 55 | $0.01 | 96332 |
| 56 | $0.00 | 96577 |
| 57 | $0.01 | 96999 |
| 58 | $0.00 | 97208 |
| 59 | $0.01 | 97637 |
| 60 | $0.00 | 97848 |
| 61 | $0.01 | 98279 |
| 62 | $0.01 | 98491 |
| 63 | $0.01 | 99000 |
| 64 | $0.00 | 99244 |
| 65 | $0.02 | 99666 |
| 66 | $0.00 | 99875 |
| 67 | $0.02 | 100304 |
| 68 | $0.00 | 100513 |
| 69 | $0.02 | 100944 |
| 70 | $0.01 | 101155 |
| 71 | $0.01 | 101587 |
| 72 | $0.01 | 101847 |
| 73 | $0.60 | 121605 |
| 74 | $0.12 | 124616 |
| 75 | $0.06 | 125448 |
| 76 | $0.12 | 128223 |
| 77 | $0.08 | 129263 |
| 78 | $0.29 | 22126 |
| 79 | $0.01 | 29379 |
| 80 | $0.03 | 37005 |
| 81 | $0.12 | 47266 |
| 82 | $0.18 | 59093 |
| 83 | $-0.11 | 60198 |
| 84 | $-0.08 | 62733 |
| 85 | $0.47 | 83285 |
| 86 | $0.10 | 90447 |
| 87 | $0.14 | 98530 |
| 88 | $-0.04 | 100299 |
| 89 | $0.00 | 103548 |
| 90 | $0.06 | 108199 |
| 91 | $0.33 | 121942 |
| 92 | $-0.01 | 123597 |
| 93 | $0.07 | 127555 |
| 94 | $-0.01 | 128847 |
| 95 | $0.05 | 132366 |
| 96 | $0.01 | 133855 |
| 97 | $0.09 | 138347 |
| 98 | $0.17 | 145057 |
| 99 | $0.01 | 146310 |
| 100 | $-0.14 | 22126 |
| 101 | $0.09 | 29544 |
| 102 | $0.03 | 34740 |
| 103 | $0.30 | 48681 |
| 104 | $0.08 | 54542 |
| 105 | $-0.05 | 55809 |
| 106 | $0.06 | 60622 |
| 107 | $0.09 | 66336 |
| 108 | $-0.04 | 67222 |
| 109 | $0.43 | 84019 |
| 110 | $0.11 | 89171 |
| 111 | $0.02 | 90828 |
| 112 | $0.00 | 91976 |
| 113 | $-0.01 | 92577 |
| 114 | $-0.02 | 92972 |
| 115 | $0.02 | 94715 |
| 116 | $-0.01 | 95225 |
| 117 | $-0.01 | 95983 |
| 118 | $0.00 | 96814 |
| 119 | $0.00 | 97547 |
| 120 | $-0.01 | 97980 |
| 121 | $0.05 | 100375 |
| 122 | $0.03 | 101969 |
| 123 | $-0.01 | 102360 |
| 124 | $0.00 | 102977 |
| 125 | $0.07 | 105518 |
| 126 | $0.07 | 108277 |
| 127 | $0.08 | 111432 |
| 128 | $0.32 | 122189 |
| 129 | $0.07 | 123833 |
| 130 | $0.03 | 124321 |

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
| between | 70 | 3.56 |
| plan | 10 | 2.67 |
| untimed | 66 | 0.00 |
| develop-refactor | 3 | 0.02 |
| verify-refactor | 6 | 0.09 |
| develop-red | 5 | 0.03 |
| develop-green | 9 | 0.02 |
| verify-red | 5 | 0.02 |
| verify-green | 2 | -0.00 |
| refactor-loop | 19 | 1.93 |
| push | 1 | 0.00 |

Models requested: VERI_MODEL unset, VERI_MODEL_DEVELOPER unset, VERI_MODEL_VERIFIER unset, VERI_MODEL_REVISE unset, VERI_MODEL_REVISE_GREEN unset, VERI_EFFORT_VERIFIER unset; models that answered: claude-opus-5-6, claude-sonnet-5-5, claude-sonnet-5-6.

#### By phase

| phase | attempts | PASS | REJECT | kills | wall s | API s | turns | input | output | cache read | cache creation | $ |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| contradiction | 24 | 0 | 0 | 0 | 154 | 112 | 24 | 48 | 15391 | 31866 | 80630 | 0.36 |
| legacy | 1 | 0 | 0 | 0 | 89 | 36 | 13 | 14 | 5475 | 243564 | 87505 | 0.30 |
| plan | 6 | 5 | 1 | 0 | 334 | 306 | 59 | 70 | 45819 | 2185914 | 531735 | 2.01 |
| diff | 14 | 6 | 1 | 0 | 1451 | 442 | 149 | 226 | 64010 | 4057133 | 564629 | 2.60 |
| red | 53 | 18 | 1 | 0 | 3086 | 1382 | 527 | 794 | 195020 | 12676376 | 2194546 | 9.36 |
| green | 38 | 18 | 1 | 0 | 2679 | 904 | 326 | 508 | 126736 | 7691580 | 1252451 | 5.24 |
| refactor | 32 | 4 | 5 | 0 | 1913 | 797 | 216 | 360 | 111371 | 5001553 | 1000262 | 4.81 |
| cover | 5 | 0 | 0 | 0 | 239 | 84 | 30 | 60 | 11480 | 586283 | 100551 | 0.42 |
| structural | 5 | 0 | 0 | 0 | 260 | 104 | 45 | 80 | 14200 | 1042846 | 138867 | 0.59 |
| pin | 14 | 13 | 1 | 0 | 342 | 222 | 76 | 138 | 30053 | 1429988 | 363204 | 1.35 |
| prose | 34 | 0 | 0 | 0 | 467 | 405 | 34 | 68 | 69690 | 135274 | 321293 | 1.51 |
| skill-edit | 11 | 0 | 0 | 0 | 451 | 147 | 65 | 96 | 20886 | 1203076 | 339160 | 1.18 |
| trace-rows | 11 | 0 | 0 | 0 | 181 | 153 | 63 | 100 | 20742 | 854101 | 305260 | 1.06 |
| predicate | 4 | 0 | 0 | 0 | 43 | 35 | 14 | 28 | 4783 | 218607 | 61448 | 0.22 |
| transform | 3 | 3 | 0 | 0 | 217 | 34 | 19 | 32 | 4403 | 258742 | 40540 | 0.17 |
| test-quality | 1 | 0 | 0 | 0 | 103 | 101 | 22 | 14 | 15274 | 502590 | 288162 | 0.92 |
| rebase | 2 | 1 | 0 | 0 | 683 | 23 | 9 | 16 | 3531 | 106231 | 96337 | 0.29 |
| branch | 9 | 0 | 6 | 0 | 9262 | 606 | 145 | 166 | 91461 | 4479741 | 1512648 | 5.14 |

#### REJECT outcomes

| phase | REJECT | caught | flipped | overturned | unresolved | pending | untracked |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| plan | 1 | 1 | 0 | 0 | 0 | 0 | 0 |
| diff | 1 | 1 | 0 | 0 | 0 | 0 | 0 |
| red | 1 | 1 | 0 | 0 | 0 | 0 | 0 |
| green | 1 | 1 | 0 | 0 | 0 | 0 | 0 |
| refactor | 5 | 5 | 0 | 0 | 0 | 0 | 0 |
| pin | 1 | 1 | 0 | 0 | 0 | 0 | 0 |
| branch | 6 | 0 | 0 | 0 | 6 | 0 | 0 |

#### By model

| role | model | attempts | PASS | REJECT | kills | wall s | API s | turns | input | output | cache read | cache creation | $ |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| developer | claude-sonnet-5-6 | 83 | 0 | 0 | 0 | 5048 | 2139 | 788 | 1262 | 301783 | 20671916 | 3410123 | 13.61 |
| verifier | claude-sonnet-5-6 | 98 | 68 | 16 | 0 | 14524 | 2486 | 757 | 1100 | 360557 | 16499558 | 4396697 | 16.25 |
| developer | claude-opus-5-6 | 17 | 0 | 0 | 0 | 1310 | 604 | 168 | 244 | 82018 | 4163775 | 731325 | 4.63 |

#### Revise-green, by model

| model | leaves | PASS | REJECT |
| --- | ---: | ---: | ---: |
| claude-opus-5-6 | 1 | 1 | 0 |

#### Rework and waste, by phase

| phase | rework wall s | rework $ | waste wall s | waste $ |
| --- | ---: | ---: | ---: | ---: |
| contradiction | 0 | 0.00 | 0 | 0.00 |
| legacy | 0 | 0.00 | 0 | 0.00 |
| plan | 0 | 0.00 | 0 | 0.00 |
| diff | 609 | 1.42 | 0 | 0.00 |
| red | 318 | 1.19 | 0 | 0.00 |
| green | 222 | 0.39 | 0 | 0.00 |
| refactor | 1993 | 3.93 | 0 | 0.00 |
| cover | 0 | 0.00 | 0 | 0.00 |
| structural | 0 | 0.00 | 0 | 0.00 |
| pin | 76 | 0.27 | 0 | 0.00 |
| prose | 0 | 0.00 | 0 | 0.00 |
| skill-edit | 0 | 0.00 | 0 | 0.00 |
| trace-rows | 0 | 0.00 | 0 | 0.00 |
| predicate | 0 | 0.00 | 0 | 0.00 |
| transform | 0 | 0.00 | 0 | 0.00 |
| test-quality | 0 | 0.00 | 0 | 0.00 |
| rebase | 0 | 0.00 | 0 | 0.00 |
| branch | 0 | 0.00 | 0 | 0.00 |

#### By step

| step | attempts | PASS | REJECT | kills | retries | no-verdict | API s | turns | input | output | cache read | cache creation | $ | wall s | revise | refactor | stopped | crossed at | split | kind |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | --- | --- | --- | --- | --- | --- | --- |
| The existing case `test_4026_passes_or_untestable_stops_it_with_exit_1` in `skills/tdd/scripts/tests/py/unit/test_red_half.py` keeps pinning that `red-half.sh` stops with exit 1 right after the report, its last call `extract-result.sh`, for `UNTESTABLE` on a plain step, and now drives `PASSES` on a `⟦ci-repair⟧` step and on a `⟦replaces-case⟧` step instead of on a plain one, so it holds before and after the next step's change; edit only that case, no production change ⟦diff-checked⟧ ⟦criterion 1⟧ | 2 | 1 | 0 | 0 | 0 | 0 | 30 | 14 | 22 | 4379 | 255805 | 52886 | 0.20 | 182 | n/a | n/a | n/a |  |  | full |
| On `AGAINST_UNMODIFIED: PASSES` of a step carrying none of `⟦replaces-case⟧`, `⟦ci-repair⟧` and `⟦replacement⟧`, `red-half.sh` runs `fails-at-base.sh <n> '<target-test-id>'` and, whether that exits 0, 1 or 2, with or without `⟦passes-at-base⟧` on the step, launches `verdict-pin` over the target test (one small parametrized case; the kinds it leaves out are pinned by the step above and by the `test_6323_…` case of `unit/test_red_half.py`) ⟦criterion 1⟧ | 10 | 3 | 2 | 0 | 0 | 0 | 340 | 102 | 148 | 50956 | 2671874 | 398745 | 2.05 | 1131 | 2/2 | 2/5 | structural-owed |  |  | full |
| When that `verdict-pin` answers PASS, `red-half.sh` stops with exit 1 on the last line `stopped at 2 verify-pin PASS: <target-test-id>`, launching no `verdict-red`, recording no frozen test and posting no Red comment, so the pin's own landing in `PIN.md` goes next ⟦criterion 1⟧ | 5 | 2 | 0 | 0 | 0 | 0 | 101 | 41 | 60 | 13270 | 769751 | 179842 | 0.66 | 404 | unknown | 0/5 | nothing-left |  |  | full |
| When that `verdict-pin` answers REJECT, `red-half.sh` leaves the pin's reason in `.tdd/verify-red.reason` beside its rejected record, so `revise.sh <n> red` revises on the pin's reason ⟦criterion 1⟧ | 5 | 2 | 0 | 0 | 0 | 0 | 130 | 60 | 84 | 19162 | 1340213 | 204698 | 0.84 | 572 | unknown | 0/5 | nothing-left |  |  | full |
| With `pin` in `.tdd/issue-<n>-skip-verify`, `red-half.sh` on such a `PASSES` launches no `verdict-pin`: it marks `verify-pin-skipped reason=switched-off`, writes `skipped` to `.tdd/verdict-pin.exit` and stops on the same `verify-pin PASS` line ⟦criterion 1⟧ | 6 | 3 | 0 | 0 | 0 | 0 | 175 | 60 | 96 | 25925 | 1661417 | 252528 | 1.06 | 708 | unknown | 3/5 | nothing-structural |  |  | full |
| `run-step.sh` answers a `red-half.sh` stop on its `verify-pin PASS` line with `seam=red-half code=1 next=PIN.md`, and never calls `revise.sh` for it even when an earlier attempt left `1` in `.tdd/verdict-red.exit` (any other `red-half.sh` stop keeps the answer the committed cases of `unit/test_run_step.py` pin) ⟦criterion 1⟧ | 5 | 2 | 0 | 0 | 0 | 0 | 104 | 42 | 68 | 14514 | 1202433 | 176649 | 0.71 | 450 | unknown | 0/5 | nothing-left |  |  | full |
| `fails-at-base.sh` called with a case id leaves its answer in `.tdd/fails-at-base.record` of the run's worktree: the open ledger step's text, the case id and the answer 0, 1 or 2, replacing an earlier record, so a call by hand and one from `red-half.sh` leave the same (a medium case, the script run for real in a throwaway repository) ⟦criterion 2⟧ | 5 | 2 | 0 | 0 | 0 | 0 | 136 | 42 | 68 | 19492 | 922820 | 160749 | 0.69 | 542 | unknown | 0/5 | nothing-left |  |  | full |
| A `fails-at-base.sh` call with a case id that exits 2 through an unexpected exception in `judge` records the answer 2 in `.tdd/fails-at-base.record`, replacing the earlier record, instead of leaving that earlier record in place ⟦added⟧ ⟦criterion 2⟧ | 12 | 3 | 2 | 0 | 0 | 0 | 284 | 92 | 150 | 38787 | 1780618 | 299464 | 1.67 | 1230 | 2/2 | 1/5 | nothing-left |  |  | full |
| `comment.sh <n> pin` says, beside the verifier's reason, that the test passed before the run too when `.tdd/fails-at-base.record` holds answer 1 for the step just pinned ⟦criterion 2⟧ | 5 | 2 | 0 | 0 | 0 | 0 | 104 | 34 | 58 | 14640 | 667251 | 136145 | 0.55 | 471 | unknown | 0/5 | nothing-left |  |  | full |
| `comment.sh <n> pin` says, beside the verifier's reason, that the check against the code from before the run gave no result when `.tdd/fails-at-base.record` holds answer 2 for the step just pinned ⟦criterion 2⟧ | 5 | 2 | 0 | 0 | 0 | 0 | 61 | 23 | 44 | 8402 | 436955 | 113027 | 0.41 | 393 | unknown | 0/5 | nothing-left |  |  | full |
| `comment.sh <n> pin` posts the comment as it does today, with neither sentence, when `.tdd/fails-at-base.record` holds answer 0 for the step just pinned or an answer 1 or 2 for another step ⟦passes-at-base⟧ ⟦criterion 2⟧ | 2 | 1 | 0 | 0 | 0 | 0 | 37 | 13 | 20 | 5182 | 216157 | 47805 | 0.19 | 176 | unknown | unknown | unknown |  |  | pin |
| A red revise of a step carrying none of `⟦replaces-case⟧`, `⟦ci-repair⟧` and `⟦replacement⟧` whose report says `AGAINST_UNMODIFIED: PASSES` runs `fails-at-base.sh` on the revised case before its verify-pin, which `revise.sh` launches whether that exits 0, 1 or 2, so the pin comment speaks of the test that was kept ⟦criterion 2⟧ | 5 | 2 | 0 | 0 | 0 | 0 | 137 | 48 | 74 | 18977 | 1186806 | 212522 | 0.84 | 480 | unknown | 0/5 | nothing-left |  |  | full |
| A red revise of a `⟦replaces-case⟧` or `⟦ci-repair⟧` step whose report says `AGAINST_UNMODIFIED: PASSES` launches its verify-pin with no `fails-at-base.sh` call ⟦passes-at-base⟧ ⟦criterion 2⟧ | 5 | 2 | 0 | 0 | 0 | 0 | 99 | 38 | 60 | 13488 | 829394 | 157214 | 0.61 | 503 | unknown | 0/5 | nothing-left |  |  | full |
| After a verify-pin REJECT naming an existing case, a red revise that deleted the added test and reports `AGAINST_UNMODIFIED: HOLDS` with that case in `COVERING_TESTS:` ends `revise.sh` with exit 0 on its verify-pin PASS, with no `tests-frozen.sh record` of the deleted test (a revised `PASSES` still records its test, as the committed cases of `unit/test_revise.py` pin) ⟦criterion 3⟧ | 5 | 2 | 0 | 0 | 0 | 0 | 143 | 46 | 72 | 18538 | 1233208 | 222186 | 0.86 | 510 | unknown | 0/5 | nothing-left |  |  | full |
| Called again after a red revise's verify-pin PASS, `red-half.sh` stops with exit 1 on `stopped at 2 verify-pin PASS: <id> | <id>…`, naming the `COVERING_TESTS:` ids of a revised `HOLDS` or the revised target test of a revised `PASSES`, and settles no `against_unmodified=FAILS` record, so no Green runs and the step is retired or pinned from `PIN.md` ⟦criterion 3⟧ | 5 | 2 | 0 | 0 | 0 | 0 | 167 | 55 | 80 | 21940 | 1479755 | 238542 | 0.96 | 566 | unknown | 0/5 | nothing-left |  |  | full |
| A revise prompt for green or refactor, built from a template whose report section holds a `COVERING_TESTS:` line and whose `REPORT-FORMAT revise` key list declares `COVERING_TESTS:?` after `TARGET_TEST:?`, carries neither, as it carries none of the other keys only a red redo reports, while the red prompt keeps both (one small case over a planted template in a temp scripts tree, never the repository's own `develop-revise.md`) ⟦criterion 3⟧ | 5 | 2 | 0 | 0 | 0 | 0 | 96 | 37 | 58 | 14108 | 771759 | 159425 | 0.62 | 487 | unknown | 0/5 | nothing-left |  |  | full |
| `skills/tdd/JOURNAL.md`, `skills/tdd/SCRIPTS.md` and `CONTEXT.md` match what this run built: the `bail` row says only a run on an older veri writes `criterion-already-met` (its cause list unchanged); the entries of `red-half.sh`, `run-step.sh`, `revise.sh`, `fails-at-base.sh` and `comment.sh` state the base check, the pin verdict, its stop line and seam, the record and the comment's two sentences; the glossary's already-holding step says a redundant added test is dropped for the case that covers it; and a new ADR under `docs/adr/` records that PRD 064 D1 replaces PRD 050 D13 and what that changes in ADR 0045; prose only, no code or test change ⟦diff-checked⟧ ⟦criterion 4⟧ | 10 | 2 | 1 | 0 | 0 | 0 | 393 | 121 | 152 | 58730 | 3043366 | 659910 | 2.68 | 670 | 1/2 | unknown | unknown |  |  | full |
| fix the weak-assertion case skills/tdd/scripts/tests/py/unit/test_comment.py::test_pin_says_the_test_passed_before_the_run_too_when_the_record_holds_answer_1_for_the_pinned_step: the ledger has one done step, so matching the record against the first done step instead of the one just pinned passes, and real runs would lose the sentence on every later step; edit only that case, no production code ⟦test-quality⟧ ⟦diff-checked⟧ ⟦added⟧ ⟦criterion 4⟧ | 2 | 1 | 0 | 0 | 0 | 0 | 27 | 10 | 20 | 3238 | 176151 | 33850 | 0.13 | 190 | n/a | n/a | n/a |  |  | full |
| fix the weak-assertion case skills/tdd/scripts/tests/py/unit/test_comment.py::test_pin_says_the_check_gave_no_result_when_the_record_holds_answer_2_for_the_pinned_step: the ledger has one done step, so the same first-done-step bug passes and the "gave no result" sentence would be lost on every later step; edit only that case, no production code ⟦test-quality⟧ ⟦diff-checked⟧ ⟦added⟧ ⟦criterion 4⟧ | 2 | 1 | 0 | 0 | 0 | 0 | 26 | 13 | 26 | 3565 | 247459 | 36470 | 0.15 | 183 | n/a | n/a | n/a |  |  | full |
| fix the weak-assertion case skills/tdd/scripts/tests/py/unit/test_comment.py::test_pin_adds_neither_sentence_when_the_record_holds_answer_0_or_answers_for_another_step: the "other step" is not in the ledger, so matching the record against any done step passes and an earlier step's stale record would put a false sentence on this step's comment; edit only that case, no production code ⟦test-quality⟧ ⟦diff-checked⟧ ⟦added⟧ ⟦criterion 4⟧ | 2 | 1 | 0 | 0 | 0 | 0 | 32 | 12 | 24 | 4317 | 245892 | 42696 | 0.17 | 252 | n/a | n/a | n/a |  |  | full |
| delete the redundant cases skills/tdd/scripts/tests/py/unit/test_run_step.py::test_a_reroutes_route_revise_green_calls_revise_green_then_green_half_again_4434, covered by kept skills/tdd/scripts/tests/py/unit/test_run_step.py::test_a_half_stopped_by_a_verdict_reject_calls_revise_then_the_stage_again_on_its_0_4433: its revised=0 row drives the same answers and asserts the same call list, `("12", "green")` argument and `next=cycle`; skills/tdd/scripts/tests/py/unit/test_run_step.py::test_5217_a_missing_test_branch_repair_step_under_a_refactor_spec_runs_the_red_half_not_the_refactor_kind_seam, covered by kept skills/tdd/scripts/tests/py/unit/test_run_step.py::test_4707_a_branch_repair_step_without_diff_checked_runs_the_red_green_series_not_diff_step: its second half uses the same spec and step text and asserts exit 0 with all four stages, which implies both assertions here; skills/tdd/scripts/tests/py/unit/test_revise.py::test_4779_a_revised_holds_gates_against_the_steps_start_not_the_head_an_earlier_attempt_committed, covered by kept skills/tdd/scripts/tests/py/unit/test_revise.py::test_4779_a_revised_holds_runs_the_holds_step_gate_on_the_steps_start_before_verify_pin: it asserts the same holds-step.sh arguments while the fake's default HEAD already differs from the step start; skills/tdd/scripts/tests/py/unit/test_revise.py::test_4692_a_revised_red_reporting_bare_against_unmodified_passes_re_verifies_as_pin_not_exit_1, covered by kept skills/tdd/scripts/tests/py/unit/test_revise.py::test_6441_a_plain_steps_revised_red_reporting_passes_runs_fails_at_base_on_the_revised_case_then_verify_pin: it takes the same bare PASSES report to verify-pin with exit 0, and a divergence gate there would spend the attempt and break its call list; skills/tdd/scripts/tests/py/unit/test_revise.py::test_5042_a_revised_pin_with_no_missing_reroute_passes_no_missing_test, covered by kept skills/tdd/scripts/tests/py/unit/test_revise.py::test_5042_a_reroute_of_another_kind_passes_no_missing_test: it asserts the same verify-pin words and the same absence of `--missing-test`, a flag the production code never emits; delete only those cases, no production code ⟦redundant-case⟧ ⟦diff-checked⟧ ⟦added⟧ ⟦criterion 4⟧ | 4 | 2 | 0 | 0 | 0 | 0 | 113 | 33 | 56 | 16225 | 1094766 | 213844 | 0.81 | 270 | unknown | unknown | unknown |  |  | full |
| fix what verify-branch rejected: UNPINNED: with `pin` switched off, a red revise reporting `PASSES` (or `HOLDS`) must end on the pin path when `red-half.sh` is called again; it currently settles as a `FAILS` Red (`skills/tdd/scripts/veri/red_half.py`, `run`) ⟦passes-at-base⟧ ⟦branch-repair⟧ ⟦criterion 4⟧ | 8 | 2 | 1 | 0 | 0 | 0 | 302 | 93 | 122 | 42231 | 2388262 | 417918 | 2.17 | 871 | 2/2 | 0/5 | nothing-left |  |  | full |
| fix what verify-branch rejected: UNPINNED: `red-half.sh` runs `fails-at-base.sh` in the run worktree (`cwd=wt`) ⟦passes-at-base⟧ ⟦branch-repair⟧ ⟦criterion 4⟧ | 2 | 1 | 0 | 0 | 0 | 0 | 29 | 14 | 20 | 4463 | 245739 | 63230 | 0.23 | 171 | unknown | unknown | unknown |  |  | pin |
| fix what verify-branch rejected: UNPINNED: an `AGAINST_UNMODIFIED` value other than the recognised ones still stops `red-half.sh` with exit 2 ⟦passes-at-base⟧ ⟦branch-repair⟧ ⟦criterion 4⟧ | 2 | 1 | 0 | 0 | 0 | 0 | 36 | 18 | 28 | 5341 | 350780 | 66189 | 0.25 | 145 | unknown | unknown | unknown |  |  | pin |
| fix what verify-branch rejected: UNPINNED: the pin comment puts the "passed before the run too" or "gave no result" sentence ahead of the verifier's reason ⟦passes-at-base⟧ ⟦branch-repair⟧ ⟦criterion 4⟧ | 2 | 1 | 0 | 0 | 0 | 0 | 32 | 12 | 24 | 4442 | 256982 | 47784 | 0.19 | 149 | unknown | unknown | unknown |  |  | pin |
| fix what verify-branch rejected: UNPINNED: a plain step's first-try `PASSES` with verify-pin switched off still runs `fails-at-base.sh`, so the pin comment can say whether the test passed before the run or the check gave no result ⟦passes-at-base⟧ ⟦branch-repair⟧ ⟦criterion 4⟧ | 2 | 1 | 0 | 0 | 0 | 0 | 35 | 13 | 24 | 5045 | 314581 | 65273 | 0.25 | 180 | unknown | unknown | unknown |  |  | pin |
| fix what verify-branch rejected: UNPINNED: a plain step's revised-red `PASSES` with verify-pin switched off still runs `fails-at-base.sh` on the revised case ⟦passes-at-base⟧ ⟦branch-repair⟧ ⟦criterion 4⟧ | 2 | 1 | 0 | 0 | 0 | 0 | 36 | 15 | 24 | 5032 | 367907 | 83078 | 0.29 | 158 | unknown | unknown | unknown |  |  | pin |
| When a plain step's `PASSES` report names a bare `TARGET_TEST:`, `red-half.sh` hands `fails-at-base.sh` the full `<test-path>::<case>` id, the bare name joined to the report's `TEST_PATH:` ⟦added⟧ ⟦criterion 2⟧ | 10 | 3 | 1 | 0 | 0 | 0 | 167 | 61 | 104 | 24029 | 1233961 | 270666 | 1.11 | 1002 | 1/2 | 1/5 | nothing-structural |  |  | full |
| When a plain step's revised red reports `PASSES` with a bare `TARGET_TEST:`, `revise.sh` hands `fails-at-base.sh` the full `<test-path>::<case>` id, the bare name joined to the report's `TEST_PATH:` ⟦added⟧ ⟦criterion 2⟧ | 5 | 2 | 0 | 0 | 0 | 0 | 88 | 38 | 60 | 12748 | 816798 | 178256 | 0.65 | 483 | unknown | 0/5 | nothing-left |  |  | full |
| When a plain step's `PASSES` report names a bare `TARGET_TEST:`, `red-half.sh` launches `verdict-pin` over that name joined to the report's `TEST_PATH:` ⟦added⟧ ⟦criterion 2⟧ | 2 | 1 | 0 | 0 | 0 | 0 | 42 | 15 | 28 | 5550 | 378868 | 54348 | 0.23 | 164 | unknown | unknown | unknown |  |  | pin |
| `red-half.sh` puts the pin's reason in `.tdd/verify-red.reason` only on a `verdict-pin` REJECT (exit 1): on its exit 2, no answer, that file stays as it was ⟦passes-at-base⟧ ⟦added⟧ ⟦criterion 2⟧ | 2 | 1 | 0 | 0 | 0 | 0 | 44 | 17 | 32 | 5559 | 473110 | 69146 | 0.28 | 142 | unknown | unknown | unknown |  |  | pin |
| `fails-at-base.sh`, which `red-half.sh` now calls, is one of the inner calls `red_half.CALLS` lists, in the order it is made ⟦added⟧ ⟦criterion 2⟧ | 6 | 2 | 0 | 0 | 0 | 0 | 105 | 36 | 70 | 13340 | 744479 | 131484 | 0.54 | 148 | unknown | unknown | unknown |  |  | pin |
| fix what verify-branch rejected: UNPINNED: after `red-half.sh` waits on a passing `verdict-pin`, it runs the step's cost check (`step-cost.sh`) before stopping on `verify-pin PASS` ⟦passes-at-base⟧ ⟦branch-repair⟧ ⟦criterion 2⟧ | 2 | 1 | 0 | 0 | 0 | 0 | 41 | 16 | 28 | 5523 | 437300 | 80551 | 0.30 | 137 | unknown | unknown | unknown |  |  | pin |
| fix what verify-branch rejected: UNPINNED: a `verdict-pin` wait that does not exit 0 (REJECT, no answer or call again) stops under stage label `2` (`stopped at 2 wait-leaf.sh verdict-pin exit N`) ⟦passes-at-base⟧ ⟦branch-repair⟧ ⟦criterion 2⟧ | 4 | 1 | 1 | 0 | 0 | 0 | 142 | 35 | 60 | 17826 | 820350 | 151959 | 0.83 | 397 | 1/2 | unknown | unknown |  |  | pin |
| When a revised red reports `AGAINST_UNMODIFIED: HOLDS — <why>`, the reason following on the same line as `develop-revise.md` writes it, `revise.sh` takes the same route as on a bare `HOLDS`: `holds-step.sh` over the `COVERING_TESTS:` ids, then verify-pin over them, with no `red-divergence.sh` ⟦added⟧ ⟦criterion 3⟧ | 7 | 2 | 1 | 0 | 0 | 0 | 148 | 52 | 84 | 20974 | 1143276 | 203528 | 0.90 | 871 | 1/2 | 0/5 | nothing-left |  |  | full |
| fix what verify-branch rejected: UNPINNED: `red-half.sh` resumed on its own saved `verdict-pin` wait must wait for the verdict before reporting `verify-pin PASS` (a REJECT or no answer on resume must not pass) ⟦passes-at-base⟧ ⟦branch-repair⟧ ⟦criterion 2⟧ | 2 | 1 | 0 | 0 | 0 | 0 | 54 | 22 | 34 | 7938 | 547412 | 79736 | 0.33 | 173 | unknown | unknown | unknown |  |  | pin |
| fix what verify-branch rejected: UNPINNED: a switched-off `verify-branch` records its skip event with an empty step (moved into `fused_step.skip_verdict`) ⟦passes-at-base⟧ ⟦branch-repair⟧ ⟦criterion 2⟧ | 6 | 2 | 0 | 0 | 0 | 0 | 92 | 40 | 74 | 12985 | 818274 | 138654 | 0.56 | 141 | unknown | unknown | unknown |  |  | pin |

The figure comparable across runs is turns, the same measurement on any model; dollars are not comparable, the same measurement only at the same VERI_MODEL, VERI_MODEL_DEVELOPER, VERI_MODEL_VERIFIER, VERI_MODEL_REVISE and VERI_MODEL_REVISE_GREEN.

#### By refactor pass

| step | pass | refactor | stopped | verdict | revise | wall s | $ |
| --- | ---: | ---: | --- | --- | ---: | ---: | ---: |
| On `AGAINST_UNMODIFIED: PASSES` of a step carrying none of `⟦replaces-case⟧`, `⟦ci-repair⟧` and `⟦replacement⟧`, `red-half.sh` runs `fails-at-base.sh <n> '<target-test-id>'` and, whether that exits 0, 1 or 2, with or without `⟦passes-at-base⟧` on the step, launches `verdict-pin` over the target test (one small parametrized case; the kinds it leaves out are pinned by the step above and by the `test_6323_…` case of `unit/test_red_half.py`) ⟦criterion 1⟧ | 1 | 2/5 | structural-owed | PASS | 2 | 574 | 1.23 |
| When that `verdict-pin` answers PASS, `red-half.sh` stops with exit 1 on the last line `stopped at 2 verify-pin PASS: <target-test-id>`, launching no `verdict-red`, recording no frozen test and posting no Red comment, so the pin's own landing in `PIN.md` goes next ⟦criterion 1⟧ | 1 | 0/5 | nothing-left | skipped | 0 | 20 | 0.12 |
| When that `verdict-pin` answers REJECT, `red-half.sh` leaves the pin's reason in `.tdd/verify-red.reason` beside its rejected record, so `revise.sh <n> red` revises on the pin's reason ⟦criterion 1⟧ | 1 | 0/5 | nothing-left | skipped | 0 | 17 | 0.12 |
| With `pin` in `.tdd/issue-<n>-skip-verify`, `red-half.sh` on such a `PASSES` launches no `verdict-pin`: it marks `verify-pin-skipped reason=switched-off`, writes `skipped` to `.tdd/verdict-pin.exit` and stops on the same `verify-pin PASS` line ⟦criterion 1⟧ | 1 | 3/5 | nothing-structural | PASS | 0 | 305 | 0.46 |
| `run-step.sh` answers a `red-half.sh` stop on its `verify-pin PASS` line with `seam=red-half code=1 next=PIN.md`, and never calls `revise.sh` for it even when an earlier attempt left `1` in `.tdd/verdict-red.exit` (any other `red-half.sh` stop keeps the answer the committed cases of `unit/test_run_step.py` pin) ⟦criterion 1⟧ | 1 | 0/5 | nothing-left | skipped | 0 | 18 | 0.11 |
| `fails-at-base.sh` called with a case id leaves its answer in `.tdd/fails-at-base.record` of the run's worktree: the open ledger step's text, the case id and the answer 0, 1 or 2, replacing an earlier record, so a call by hand and one from `red-half.sh` leave the same (a medium case, the script run for real in a throwaway repository) ⟦criterion 2⟧ | 1 | 0/5 | nothing-left | skipped | 0 | 29 | 0.15 |
| A `fails-at-base.sh` call with a case id that exits 2 through an unexpected exception in `judge` records the answer 2 in `.tdd/fails-at-base.record`, replacing the earlier record, instead of leaving that earlier record in place ⟦added⟧ ⟦criterion 2⟧ | 1 | 1/5 | nothing-left | PASS | 2 | 485 | 1.04 |
| `comment.sh <n> pin` says, beside the verifier's reason, that the test passed before the run too when `.tdd/fails-at-base.record` holds answer 1 for the step just pinned ⟦criterion 2⟧ | 1 | 0/5 | nothing-left | skipped | 0 | 18 | 0.09 |
| `comment.sh <n> pin` says, beside the verifier's reason, that the check against the code from before the run gave no result when `.tdd/fails-at-base.record` holds answer 2 for the step just pinned ⟦criterion 2⟧ | 1 | 0/5 | nothing-left | skipped | 0 | 16 | 0.08 |
| A red revise of a step carrying none of `⟦replaces-case⟧`, `⟦ci-repair⟧` and `⟦replacement⟧` whose report says `AGAINST_UNMODIFIED: PASSES` runs `fails-at-base.sh` on the revised case before its verify-pin, which `revise.sh` launches whether that exits 0, 1 or 2, so the pin comment speaks of the test that was kept ⟦criterion 2⟧ | 1 | 0/5 | nothing-left | skipped | 0 | 25 | 0.14 |
| A red revise of a `⟦replaces-case⟧` or `⟦ci-repair⟧` step whose report says `AGAINST_UNMODIFIED: PASSES` launches its verify-pin with no `fails-at-base.sh` call ⟦passes-at-base⟧ ⟦criterion 2⟧ | 1 | 0/5 | nothing-left | skipped | 0 | 23 | 0.11 |
| After a verify-pin REJECT naming an existing case, a red revise that deleted the added test and reports `AGAINST_UNMODIFIED: HOLDS` with that case in `COVERING_TESTS:` ends `revise.sh` with exit 0 on its verify-pin PASS, with no `tests-frozen.sh record` of the deleted test (a revised `PASSES` still records its test, as the committed cases of `unit/test_revise.py` pin) ⟦criterion 3⟧ | 1 | 0/5 | nothing-left | skipped | 0 | 16 | 0.10 |
| Called again after a red revise's verify-pin PASS, `red-half.sh` stops with exit 1 on `stopped at 2 verify-pin PASS: <id> | <id>…`, naming the `COVERING_TESTS:` ids of a revised `HOLDS` or the revised target test of a revised `PASSES`, and settles no `against_unmodified=FAILS` record, so no Green runs and the step is retired or pinned from `PIN.md` ⟦criterion 3⟧ | 1 | 0/5 | nothing-left | skipped | 0 | 25 | 0.11 |
| A revise prompt for green or refactor, built from a template whose report section holds a `COVERING_TESTS:` line and whose `REPORT-FORMAT revise` key list declares `COVERING_TESTS:?` after `TARGET_TEST:?`, carries neither, as it carries none of the other keys only a red redo reports, while the red prompt keeps both (one small case over a planted template in a temp scripts tree, never the repository's own `develop-revise.md`) ⟦criterion 3⟧ | 1 | 0/5 | nothing-left | skipped | 0 | 19 | 0.11 |
| fix what verify-branch rejected: UNPINNED: with `pin` switched off, a red revise reporting `PASSES` (or `HOLDS`) must end on the pin path when `red-half.sh` is called again; it currently settles as a `FAILS` Red (`skills/tdd/scripts/veri/red_half.py`, `run`) ⟦passes-at-base⟧ ⟦branch-repair⟧ ⟦criterion 4⟧ | 1 | 0/5 | nothing-left | skipped | 0 | 14 | 0.10 |
| When a plain step's `PASSES` report names a bare `TARGET_TEST:`, `red-half.sh` hands `fails-at-base.sh` the full `<test-path>::<case>` id, the bare name joined to the report's `TEST_PATH:` ⟦added⟧ ⟦criterion 2⟧ | 1 | 1/5 | nothing-structural | PASS | 1 | 247 | 0.45 |
| When a plain step's revised red reports `PASSES` with a bare `TARGET_TEST:`, `revise.sh` hands `fails-at-base.sh` the full `<test-path>::<case>` id, the bare name joined to the report's `TEST_PATH:` ⟦added⟧ ⟦criterion 2⟧ | 1 | 0/5 | nothing-left | skipped | 0 | 26 | 0.15 |
| When a revised red reports `AGAINST_UNMODIFIED: HOLDS — <why>`, the reason following on the same line as `develop-revise.md` writes it, `revise.sh` takes the same route as on a bare `HOLDS`: `holds-step.sh` over the `COVERING_TESTS:` ids, then verify-pin over them, with no `red-divergence.sh` ⟦added⟧ ⟦criterion 3⟧ | 1 | 0/5 | nothing-left | skipped | 0 | 36 | 0.14 |

#### Structural pass

Stopped: nothing-structural

#### Refactor totals

| step | passes | transforms | landed nothing | stopped |
| --- | ---: | ---: | ---: | --- |
| On `AGAINST_UNMODIFIED: PASSES` of a step carrying none of `⟦replaces-case⟧`, `⟦ci-repair⟧` and `⟦replacement⟧`, `red-half.sh` runs `fails-at-base.sh <n> '<target-test-id>'` and, whether that exits 0, 1 or 2, with or without `⟦passes-at-base⟧` on the step, launches `verdict-pin` over the target test (one small parametrized case; the kinds it leaves out are pinned by the step above and by the `test_6323_…` case of `unit/test_red_half.py`) ⟦criterion 1⟧ | 1 | 2 | 0 | structural-owed 1 |
| When that `verdict-pin` answers PASS, `red-half.sh` stops with exit 1 on the last line `stopped at 2 verify-pin PASS: <target-test-id>`, launching no `verdict-red`, recording no frozen test and posting no Red comment, so the pin's own landing in `PIN.md` goes next ⟦criterion 1⟧ | 1 | 0 | 1 | nothing-left 1 |
| When that `verdict-pin` answers REJECT, `red-half.sh` leaves the pin's reason in `.tdd/verify-red.reason` beside its rejected record, so `revise.sh <n> red` revises on the pin's reason ⟦criterion 1⟧ | 1 | 0 | 1 | nothing-left 1 |
| With `pin` in `.tdd/issue-<n>-skip-verify`, `red-half.sh` on such a `PASSES` launches no `verdict-pin`: it marks `verify-pin-skipped reason=switched-off`, writes `skipped` to `.tdd/verdict-pin.exit` and stops on the same `verify-pin PASS` line ⟦criterion 1⟧ | 1 | 3 | 0 | nothing-structural 1 |
| `run-step.sh` answers a `red-half.sh` stop on its `verify-pin PASS` line with `seam=red-half code=1 next=PIN.md`, and never calls `revise.sh` for it even when an earlier attempt left `1` in `.tdd/verdict-red.exit` (any other `red-half.sh` stop keeps the answer the committed cases of `unit/test_run_step.py` pin) ⟦criterion 1⟧ | 1 | 0 | 1 | nothing-left 1 |
| `fails-at-base.sh` called with a case id leaves its answer in `.tdd/fails-at-base.record` of the run's worktree: the open ledger step's text, the case id and the answer 0, 1 or 2, replacing an earlier record, so a call by hand and one from `red-half.sh` leave the same (a medium case, the script run for real in a throwaway repository) ⟦criterion 2⟧ | 1 | 0 | 1 | nothing-left 1 |
| A `fails-at-base.sh` call with a case id that exits 2 through an unexpected exception in `judge` records the answer 2 in `.tdd/fails-at-base.record`, replacing the earlier record, instead of leaving that earlier record in place ⟦added⟧ ⟦criterion 2⟧ | 1 | 1 | 0 | nothing-left 1 |
| `comment.sh <n> pin` says, beside the verifier's reason, that the test passed before the run too when `.tdd/fails-at-base.record` holds answer 1 for the step just pinned ⟦criterion 2⟧ | 1 | 0 | 1 | nothing-left 1 |
| `comment.sh <n> pin` says, beside the verifier's reason, that the check against the code from before the run gave no result when `.tdd/fails-at-base.record` holds answer 2 for the step just pinned ⟦criterion 2⟧ | 1 | 0 | 1 | nothing-left 1 |
| A red revise of a step carrying none of `⟦replaces-case⟧`, `⟦ci-repair⟧` and `⟦replacement⟧` whose report says `AGAINST_UNMODIFIED: PASSES` runs `fails-at-base.sh` on the revised case before its verify-pin, which `revise.sh` launches whether that exits 0, 1 or 2, so the pin comment speaks of the test that was kept ⟦criterion 2⟧ | 1 | 0 | 1 | nothing-left 1 |
| A red revise of a `⟦replaces-case⟧` or `⟦ci-repair⟧` step whose report says `AGAINST_UNMODIFIED: PASSES` launches its verify-pin with no `fails-at-base.sh` call ⟦passes-at-base⟧ ⟦criterion 2⟧ | 1 | 0 | 1 | nothing-left 1 |
| After a verify-pin REJECT naming an existing case, a red revise that deleted the added test and reports `AGAINST_UNMODIFIED: HOLDS` with that case in `COVERING_TESTS:` ends `revise.sh` with exit 0 on its verify-pin PASS, with no `tests-frozen.sh record` of the deleted test (a revised `PASSES` still records its test, as the committed cases of `unit/test_revise.py` pin) ⟦criterion 3⟧ | 1 | 0 | 1 | nothing-left 1 |
| Called again after a red revise's verify-pin PASS, `red-half.sh` stops with exit 1 on `stopped at 2 verify-pin PASS: <id> | <id>…`, naming the `COVERING_TESTS:` ids of a revised `HOLDS` or the revised target test of a revised `PASSES`, and settles no `against_unmodified=FAILS` record, so no Green runs and the step is retired or pinned from `PIN.md` ⟦criterion 3⟧ | 1 | 0 | 1 | nothing-left 1 |
| A revise prompt for green or refactor, built from a template whose report section holds a `COVERING_TESTS:` line and whose `REPORT-FORMAT revise` key list declares `COVERING_TESTS:?` after `TARGET_TEST:?`, carries neither, as it carries none of the other keys only a red redo reports, while the red prompt keeps both (one small case over a planted template in a temp scripts tree, never the repository's own `develop-revise.md`) ⟦criterion 3⟧ | 1 | 0 | 1 | nothing-left 1 |
| fix what verify-branch rejected: UNPINNED: with `pin` switched off, a red revise reporting `PASSES` (or `HOLDS`) must end on the pin path when `red-half.sh` is called again; it currently settles as a `FAILS` Red (`skills/tdd/scripts/veri/red_half.py`, `run`) ⟦passes-at-base⟧ ⟦branch-repair⟧ ⟦criterion 4⟧ | 1 | 0 | 1 | nothing-left 1 |
| When a plain step's `PASSES` report names a bare `TARGET_TEST:`, `red-half.sh` hands `fails-at-base.sh` the full `<test-path>::<case>` id, the bare name joined to the report's `TEST_PATH:` ⟦added⟧ ⟦criterion 2⟧ | 1 | 1 | 0 | nothing-structural 1 |
| When a plain step's revised red reports `PASSES` with a bare `TARGET_TEST:`, `revise.sh` hands `fails-at-base.sh` the full `<test-path>::<case>` id, the bare name joined to the report's `TEST_PATH:` ⟦added⟧ ⟦criterion 2⟧ | 1 | 0 | 1 | nothing-left 1 |
| When a revised red reports `AGAINST_UNMODIFIED: HOLDS — <why>`, the reason following on the same line as `develop-revise.md` writes it, `revise.sh` takes the same route as on a bare `HOLDS`: `holds-step.sh` over the `COVERING_TESTS:` ids, then verify-pin over them, with no `red-divergence.sh` ⟦added⟧ ⟦criterion 3⟧ | 1 | 0 | 1 | nothing-left 1 |
| issue | 19 | ? | ? | nothing-left 15, nothing-structural 3, structural-owed 1 |

#### Test-command seconds, by tier

| tier | run 1 s | run 2 s | run 3 s | run 4 s | run 5 s | run 6 s | run 7 s | run 8 s | run 9 s | run 10 s | run 11 s | run 12 s | run 13 s | run 14 s | run 15 s | run 16 s | run 17 s | run 18 s | run 19 s | run 20 s | run 21 s | run 22 s | run 23 s | run 24 s | run 25 s | run 26 s | run 27 s | run 28 s | run 29 s | run 30 s | run 31 s | run 32 s | run 33 s | run 34 s | run 35 s | run 36 s | run 37 s | run 38 s | run 39 s | run 40 s | run 41 s | run 42 s | run 43 s | run 44 s | run 45 s | run 46 s | run 47 s | run 48 s | run 49 s | run 50 s | run 51 s | run 52 s | run 53 s | run 54 s | run 55 s | run 56 s | run 57 s | run 58 s | run 59 s | run 60 s | run 61 s | run 62 s | run 63 s | run 64 s | run 65 s | run 66 s | run 67 s | run 68 s | run 69 s | run 70 s | run 71 s | run 72 s | run 73 s | run 74 s | run 75 s | run 76 s | run 77 s | run 78 s | run 79 s | run 80 s | run 81 s | run 82 s | run 83 s | run 84 s | run 85 s | run 86 s | run 87 s | run 88 s | run 89 s | run 90 s | run 91 s | run 92 s | run 93 s | run 94 s | run 95 s | run 96 s | run 97 s | run 98 s | run 99 s | run 100 s | run 101 s | run 102 s | run 103 s | run 104 s | run 105 s | run 106 s | run 107 s | run 108 s | run 109 s | run 110 s | run 111 s | run 112 s | run 113 s | run 114 s | run 115 s | run 116 s | run 117 s | run 118 s | run 119 s | run 120 s | run 121 s | run 122 s | run 123 s | run 124 s | run 125 s | run 126 s | run 127 s | run 128 s | run 129 s | run 130 s | run 131 s | run 132 s | run 133 s | run 134 s | run 135 s | run 136 s | run 137 s | run 138 s | run 139 s | run 140 s | run 141 s | run 142 s | run 143 s | run 144 s | run 145 s | run 146 s | run 147 s | run 148 s | run 149 s | run 150 s | run 151 s | run 152 s | run 153 s | run 154 s | run 155 s | run 156 s | run 157 s | run 158 s | run 159 s | run 160 s | run 161 s | run 162 s | run 163 s | run 164 s | run 165 s | run 166 s | run 167 s | run 168 s | run 169 s | run 170 s | run 171 s |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| fast | 57 | 43 | 44 | 84 | 0 | 44 | 44 | 43 | 44 | 44 | 46 | 77 | 0 | 46 | 48 | 76 | 0 | 46 | 77 | 0 | 48 | 47 | 78 | 0 | 47 | 75 | 0 | 42 | 83 | 0 | 44 | 44 | 46 | 46 | 47 | 47 | 47 | 90 | 0 | 43 | 73 | 0 | 44 | 75 | 0 | 45 | 44 | 74 | 0 | 47 | 78 | 0 | 49 | 82 | 0 | 48 | 80 | 0 | 54 | 41 | 42 | 42 | 40 | 41 | 40 | 41 | 40 | 40 | 40 | 41 | 43 | 41 | 42 | 72 | 0 | 46 | 91 | 0 | 46 | 46 | 45 | 47 | 82 | 0 | 48 | 48 | 83 | 0 | 57 | 93 | 0 | 53 |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |
| changed | 9 | 9 | 9 | 9 | 11 | 11 | 11 | 11 | 32 | 9 | 10 | 10 | 10 | 11 | 8 | 11 | 8 | 11 | 10 | 10 | 11 | 23 | 0 | 7 | 7 | 11 | 11 | 36 | 11 | 7 | 7 | 11 | 21 | 10 | 16 | 6 | 16 | 16 | 15 | 11 | 10 | 13 | 33 | 12 | 14 | 14 | 14 | 32 | 0 | 12 | 9 | 13 | 31 | 0 | 9 | 10 | 36 | 14 | 11 | 15 | 11 | 11 | 12 | 11 | 14 | 31 | 0 | 11 | 11 | 12 | 27 | 12 | 10 | 10 | 10 | 10 | 24 | 11 | 10 | 11 | 12 | 11 | 34 | 0 | 10 | 10 | 11 | 25 | 11 | 11 | 11 | 11 | 12 | 27 | 12 | 11 | 10 | 20 | 36 | 0 | 24 | 62 | 25 | 59 | 12 | 11 | 12 | 9 | 9 | 10 | 10 | 10 | 59 | 9 | 9 | 10 | 10 | 10 | 10 | 10 | 9 | 11 | 10 | 32 | 11 | 6 | 6 | 10 | 7 | 10 | 7 | 7 | 11 | 23 | 10 | 7 | 65 | 11 | 7 | 7 | 7 | 10 | 11 | 26 | 0 | 3 | 7 | 7 | 6 | 39 | 8 | 7 | 7 | 7 | 6 | 10 | 10 | 9 | 11 | 28 | 13 | 12 | 28 | 0 | 7 | 11 | 10 | 10 | 10 | 9 | 10 |
| target | 0 | 2 | 3 | 3 | 3 | 3 | 3 | 2 | 2 | 2 | 3 | 0 | 2 | 3 | 3 | 3 | 2 | 3 | 3 | 2 | 3 | 2 | 3 | 2 | 3 | 3 | 3 | 4 | 3 | 3 | 3 | 3 | 3 | 3 | 3 | 3 | 3 | 3 | 3 | 3 | 3 |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |
| all | 325 | 313 |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |

#### Stages

| stage | runs | ok | failed | no answer | nothing | unended | wall s |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| preflight | 8 | 8 | 0 | 0 | 0 | 0 | 1110 |
| baseline | 8 | 8 | 0 | 0 | 0 | 0 | 711 |
| plan | 1 | 1 | 0 | 0 | 0 | 0 | 263 |
| push | 62 | 62 | 0 | 0 | 0 | 0 | 125 |
| draft-pr | 1 | 1 | 0 | 0 | 0 | 0 | 2 |
| rebase | 38 | 4 | 2 | 17 | 15 | 0 | 96 |
| refactor-loop | 18 | 18 | 0 | 0 | 0 | 0 | 3030 |
| structural | 3 | 3 | 0 | 0 | 0 | 0 | 619 |
| branch-checks | 10 | 10 | 0 | 0 | 0 | 0 | 1096 |

#### Total

| run | turns | input | output | cache read | cache creation | $ |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| total | 2163 | 3256 | 987554 | 65631927 | 10276499 | 52.85 |

Not counted: the CI wait after readying and `pr-finish.sh`, which run after this report is committed.

#### Green rejects

| step | attempt | route | check | reason |
| --- | ---: | --- | ---: | --- |
| When a revised red reports `AGAINST_UNMODIFIED: HOLDS — <why>`, the reason following on the same line as `develop-revise.md` writes it, `revise.sh` takes the same route as on a bare `HOLDS`: `holds-step.sh` over the `COVERING_TESTS:` ids, then verify-pin over them, with no `red-divergence.sh` ⟦added⟧ ⟦criterion 3⟧ | 1 | revise | 5 | Tests are green and the behaviour is genuine, but `skills/tdd/scripts/veri/revise_checks.py:80` adds a disallowed explanatory comment (`# the answer, bare or followed by its why`), which is neither a contract header nor a shell-hazard warning; delete it. |

Green rejects by route: revise 1
Green rejects by check: 5 1, unnamed 0

#### Launch cost, by role

| role | model | leaves | first-turn cache creation | first-turn cache read | first-turn input |
| --- | --- | ---: | ---: | ---: | ---: |
| grader | claude-sonnet-5-5 | 58 | 401923 | 167140 | 116 |
| developer | claude-sonnet-5-6 | 90 | 1053303 | 581944 | 180 |
| verifier | claude-sonnet-5-6 | 95 | 1088171 | 682921 | 190 |
| developer | claude-opus-5-6 | 10 | 155638 | 18435 | 20 |
| author | claude-sonnet-5-6 | 11 | 209950 | 66582 | 22 |

Gradings: 16, PASS 7, REJECT 9, cost $1.16, efforts default
