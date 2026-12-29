### 📊 Metrics — issue 6441

Wall time for the issue: 10849 s, summed over the run's launches, without the time between them.
Seconds the machine was not running inside that span: 0 s, excluded from it.
Steps done: 20 of 24 planned.
GitHub calls: 341; largest kinds: GET repos/{owner}/{repo}/issues/{n} 56, GET repos/{owner}/{repo}/issues/{n}/comments?per_page={v}&page={v} 42, GET repos/{owner}/{repo}/pulls?state={v}&per_page={v}&head={v}&page={v} 39
Outcome: the run bailed — row-untraced, a process failure.
Lane: ready-for-agent
Bail: 1798521446 row-untraced
Cost is every leaf of the run, and the conductor own spending.
Conductor own spending: $13.24 over 177 turns, in 4 sessions, on opus (estimate).
The Conductor own spending figure is estimated: the output tokens of a session without a result record are not yet known.
Conductor context: first turn 22126 tokens, largest 204689 tokens
Conductor context: first turn 22126 tokens, largest 129263 tokens
Conductor context: first turn 22126 tokens, largest 146310 tokens
Conductor context: first turn 22126 tokens, largest 122189 tokens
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
| 100 | $0.03 | 22126 |
| 101 | $0.26 | 29544 |
| 102 | $0.20 | 34740 |
| 103 | $0.47 | 48681 |
| 104 | $0.25 | 54542 |
| 105 | $0.12 | 55809 |
| 106 | $0.23 | 60622 |
| 107 | $0.26 | 66336 |
| 108 | $0.13 | 67222 |
| 109 | $0.60 | 84019 |
| 110 | $0.28 | 89171 |
| 111 | $0.18 | 90828 |
| 112 | $0.17 | 91976 |
| 113 | $0.16 | 92577 |
| 114 | $0.15 | 92972 |
| 115 | $0.19 | 94715 |
| 116 | $0.16 | 95225 |
| 117 | $0.17 | 95983 |
| 118 | $0.17 | 96814 |
| 119 | $0.17 | 97547 |
| 120 | $0.16 | 97980 |
| 121 | $0.22 | 100375 |
| 122 | $0.20 | 101969 |
| 123 | $0.16 | 102360 |
| 124 | $0.17 | 102977 |
| 125 | $0.23 | 105518 |
| 126 | $0.24 | 108277 |
| 127 | $0.26 | 111432 |
| 128 | $0.49 | 122189 |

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
| between | 68 | 8.46 |
| plan | 10 | 2.67 |
| untimed | 49 | 0.00 |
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
| contradiction | 12 | 0 | 0 | 0 | 98 | 77 | 12 | 24 | 10760 | 15028 | 40416 | 0.21 |
| legacy | 1 | 0 | 0 | 0 | 89 | 36 | 13 | 14 | 5475 | 243564 | 87505 | 0.30 |
| plan | 1 | 1 | 0 | 0 | 133 | 129 | 19 | 18 | 19268 | 929278 | 163670 | 0.69 |
| diff | 2 | 1 | 0 | 0 | 156 | 30 | 14 | 22 | 4379 | 255805 | 52886 | 0.20 |
| red | 29 | 14 | 0 | 0 | 1785 | 678 | 278 | 412 | 97185 | 6447947 | 1130703 | 4.44 |
| green | 28 | 14 | 0 | 0 | 2022 | 707 | 247 | 388 | 98310 | 5996626 | 974028 | 4.02 |
| refactor | 25 | 3 | 4 | 0 | 1590 | 667 | 183 | 298 | 93333 | 4294482 | 791004 | 3.97 |
| cover | 1 | 0 | 0 | 0 | 96 | 27 | 9 | 18 | 3607 | 178525 | 18216 | 0.10 |
| structural | 1 | 0 | 0 | 0 | 62 | 24 | 13 | 18 | 3464 | 202941 | 22729 | 0.11 |
| pin | 1 | 1 | 0 | 0 | 17 | 11 | 3 | 6 | 1482 | 49890 | 22861 | 0.08 |
| prose | 19 | 0 | 0 | 0 | 254 | 218 | 19 | 38 | 37484 | 68311 | 143551 | 0.74 |
| skill-edit | 5 | 0 | 0 | 0 | 306 | 77 | 31 | 46 | 10927 | 574205 | 157986 | 0.56 |
| trace-rows | 5 | 0 | 0 | 0 | 76 | 63 | 27 | 38 | 8587 | 309254 | 136130 | 0.46 |

#### REJECT outcomes

| phase | REJECT | caught | flipped | overturned | unresolved | pending | untracked |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| refactor | 4 | 4 | 0 | 0 | 0 | 0 | 0 |

#### By model

| role | model | attempts | PASS | REJECT | kills | wall s | API s | turns | input | output | cache read | cache creation | $ |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| developer | claude-sonnet-5-6 | 45 | 0 | 0 | 0 | 2890 | 1230 | 447 | 710 | 172393 | 12049360 | 1855319 | 7.57 |
| verifier | claude-sonnet-5-6 | 43 | 34 | 4 | 0 | 2652 | 922 | 298 | 440 | 132307 | 5603047 | 1321650 | 5.19 |
| developer | claude-opus-5-6 | 6 | 0 | 0 | 0 | 484 | 220 | 61 | 82 | 30390 | 1255905 | 222763 | 1.62 |

#### Rework and waste, by phase

| phase | rework wall s | rework $ | waste wall s | waste $ |
| --- | ---: | ---: | ---: | ---: |
| contradiction | 0 | 0.00 | 0 | 0.00 |
| legacy | 0 | 0.00 | 0 | 0.00 |
| plan | 0 | 0.00 | 0 | 0.00 |
| diff | 0 | 0.00 | 0 | 0.00 |
| red | 0 | 0.00 | 0 | 0.00 |
| green | 0 | 0.00 | 0 | 0.00 |
| refactor | 1746 | 3.48 | 0 | 0.00 |
| cover | 0 | 0.00 | 0 | 0.00 |
| structural | 0 | 0.00 | 0 | 0.00 |
| pin | 0 | 0.00 | 0 | 0.00 |
| prose | 0 | 0.00 | 0 | 0.00 |
| skill-edit | 0 | 0.00 | 0 | 0.00 |
| trace-rows | 0 | 0.00 | 0 | 0.00 |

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
| issue | 14 | 6 | 11 | nothing-left 12, nothing-structural 1, structural-owed 1 |

#### Test-command seconds, by tier

| tier | run 1 s | run 2 s | run 3 s | run 4 s | run 5 s | run 6 s | run 7 s | run 8 s | run 9 s | run 10 s | run 11 s | run 12 s | run 13 s | run 14 s | run 15 s | run 16 s | run 17 s | run 18 s | run 19 s | run 20 s | run 21 s | run 22 s | run 23 s | run 24 s | run 25 s | run 26 s | run 27 s | run 28 s | run 29 s | run 30 s | run 31 s | run 32 s | run 33 s | run 34 s | run 35 s | run 36 s | run 37 s | run 38 s | run 39 s | run 40 s | run 41 s | run 42 s | run 43 s | run 44 s | run 45 s | run 46 s | run 47 s | run 48 s | run 49 s | run 50 s | run 51 s | run 52 s | run 53 s | run 54 s | run 55 s | run 56 s | run 57 s | run 58 s | run 59 s | run 60 s | run 61 s | run 62 s | run 63 s | run 64 s | run 65 s | run 66 s | run 67 s | run 68 s | run 69 s | run 70 s | run 71 s | run 72 s | run 73 s | run 74 s | run 75 s | run 76 s | run 77 s | run 78 s | run 79 s | run 80 s | run 81 s | run 82 s | run 83 s | run 84 s | run 85 s | run 86 s | run 87 s | run 88 s | run 89 s | run 90 s | run 91 s | run 92 s | run 93 s | run 94 s | run 95 s | run 96 s | run 97 s | run 98 s | run 99 s | run 100 s |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| fast | 57 | 43 | 44 | 84 | 0 | 44 | 44 | 43 | 44 | 44 | 46 | 77 | 0 | 46 | 48 | 76 | 0 | 46 | 77 | 0 | 48 | 47 | 78 | 0 | 47 | 75 | 0 | 42 | 83 | 0 | 44 | 44 | 46 | 46 | 47 | 47 | 47 | 90 | 0 | 43 | 73 | 0 | 44 | 75 | 0 | 45 | 44 | 74 | 0 | 47 | 78 | 0 | 49 | 82 | 0 | 48 | 80 | 0 |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |
| changed | 9 | 9 | 9 | 9 | 11 | 11 | 11 | 11 | 32 | 9 | 10 | 10 | 10 | 11 | 8 | 11 | 8 | 11 | 10 | 10 | 11 | 23 | 0 | 7 | 7 | 11 | 11 | 36 | 11 | 7 | 7 | 11 | 21 | 10 | 16 | 6 | 16 | 16 | 15 | 11 | 10 | 13 | 33 | 12 | 14 | 14 | 14 | 32 | 0 | 12 | 9 | 13 | 31 | 0 | 9 | 10 | 36 | 14 | 11 | 15 | 11 | 11 | 12 | 11 | 14 | 31 | 0 | 11 | 11 | 12 | 27 | 12 | 10 | 10 | 10 | 10 | 24 | 11 | 10 | 11 | 12 | 11 | 34 | 0 | 10 | 10 | 11 | 25 | 11 | 11 | 11 | 11 | 12 | 27 | 12 | 11 | 10 | 20 | 36 | 0 |
| target | 0 | 2 | 3 | 3 | 3 | 3 | 3 | 2 | 2 | 2 | 3 | 0 | 2 | 3 | 3 | 3 | 2 |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |

#### Stages

| stage | runs | ok | failed | no answer | nothing | unended | wall s |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| preflight | 4 | 4 | 0 | 0 | 0 | 0 | 537 |
| baseline | 4 | 4 | 0 | 0 | 0 | 0 | 336 |
| plan | 1 | 1 | 0 | 0 | 0 | 0 | 263 |
| push | 38 | 38 | 0 | 0 | 0 | 0 | 71 |
| draft-pr | 1 | 1 | 0 | 0 | 0 | 0 | 2 |
| rebase | 7 | 1 | 0 | 4 | 2 | 0 | 7 |
| refactor-loop | 14 | 14 | 0 | 0 | 0 | 0 | 2282 |

#### Total

| run | turns | input | output | cache read | cache creation | $ |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| total | 1016 | 1540 | 456310 | 28885985 | 4190205 | 29.13 (estimate) |

Not counted: the CI wait after readying and `pr-finish.sh`, which run after this report is committed.

Green rejects by route: none

#### Launch cost, by role

| role | model | leaves | first-turn cache creation | first-turn cache read | first-turn input |
| --- | --- | ---: | ---: | ---: | ---: |
| grader | claude-sonnet-5-5 | 31 | 183967 | 83339 | 62 |
| developer | claude-sonnet-5-6 | 47 | 570098 | 304198 | 94 |
| verifier | claude-sonnet-5-6 | 43 | 430275 | 338086 | 86 |
| developer | claude-opus-5-6 | 4 | 57074 | 12290 | 8 |
| author | claude-sonnet-5-6 | 5 | 82439 | 29986 | 10 |

Gradings: 9, PASS 4, REJECT 5, cost $0.55, efforts default
