### 📊 Metrics — issue 6661

Wall time for the issue: 22865 s, summed over the run's launches, without the time between them.
Seconds the machine was not running inside that span: 1 s, excluded from it.
Steps done: 29 of 29 planned.
GitHub calls: 391; largest kinds: GET repos/{owner}/{repo}/issues/{n} 70, GET repos/{owner}/{repo}/issues/{n}/comments?per_page={v}&page={v} 45, POST repos/{owner}/{repo}/issues/{n}/comments 45
Outcome: the run landed — its draft PR is https://github.com/ztrange/veri/pull/6686.
Lane: ready-for-agent
Rework: rejected=3.70 repairs=0.76 lost=0.00 conductor=2.48 total=33.29
Cost is every leaf of the run, and the conductor own spending.
Conductor own spending: $11.91 over 225 turns, in 6 sessions, on opus (estimate).
The Conductor own spending figure is estimated: the output tokens of a session without a result record are not yet known.
Conductor context: first turn 22134 tokens, largest 272371 tokens
Conductor context: first turn 22134 tokens, largest 131271 tokens
Conductor context: first turn 22134 tokens, largest 135264 tokens
Conductor context: first turn 22134 tokens, largest 70837 tokens
Conductor context: first turn 22149 tokens, largest 169881 tokens
Conductor context: first turn 22146 tokens, largest 163690 tokens
The per-turn dollars are estimated: each turn's non-output usage priced, plus a share of the result record's remaining cost.

#### Conductor per turn

| turn | dollars | context |
| --- | ---: | ---: |
| 1 | $0.17 | 22134 |
| 2 | $0.09 | 30201 |
| 3 | $0.09 | 36144 |
| 4 | $0.12 | 47150 |
| 5 | $0.09 | 53812 |
| 6 | $0.12 | 63461 |
| 7 | $0.20 | 84172 |
| 8 | $0.12 | 92876 |
| 9 | $0.31 | 125813 |
| 10 | $0.34 | 162162 |
| 11 | $0.22 | 181335 |
| 12 | $0.20 | 199026 |
| 13 | $0.16 | 210364 |
| 14 | $0.27 | 234677 |
| 15 | $0.13 | 241676 |
| 16 | $0.13 | 248046 |
| 17 | $0.08 | 249453 |
| 18 | $0.11 | 252680 |
| 19 | $0.10 | 256112 |
| 20 | $0.14 | 263519 |
| 21 | $0.13 | 269363 |
| 22 | $0.10 | 271456 |
| 23 | $0.09 | 272371 |
| 24 | $0.01 | 22134 |
| 25 | $0.08 | 29522 |
| 26 | $0.04 | 32749 |
| 27 | $0.19 | 54387 |
| 28 | $0.05 | 57811 |
| 29 | $0.04 | 60365 |
| 30 | $0.10 | 70107 |
| 31 | $0.10 | 79313 |
| 32 | $0.03 | 80448 |
| 33 | $0.06 | 84106 |
| 34 | $0.04 | 86376 |
| 35 | $0.04 | 86959 |
| 36 | $0.06 | 91337 |
| 37 | $0.11 | 101809 |
| 38 | $0.04 | 103214 |
| 39 | $0.04 | 103794 |
| 40 | $0.05 | 106412 |
| 41 | $0.04 | 107307 |
| 42 | $0.04 | 108864 |
| 43 | $0.04 | 109565 |
| 44 | $0.05 | 111475 |
| 45 | $0.04 | 112615 |
| 46 | $0.04 | 113781 |
| 47 | $0.04 | 114976 |
| 48 | $0.09 | 121291 |
| 49 | $0.06 | 125064 |
| 50 | $0.05 | 126373 |
| 51 | $0.06 | 129424 |
| 52 | $0.04 | 130192 |
| 53 | $0.04 | 130894 |
| 54 | $0.04 | 131271 |
| 55 | $0.02 | 22134 |
| 56 | $0.04 | 26105 |
| 57 | $0.09 | 34952 |
| 58 | $0.19 | 56529 |
| 59 | $0.04 | 57877 |
| 60 | $0.04 | 61122 |
| 61 | $0.06 | 65311 |
| 62 | $0.05 | 67597 |
| 63 | $0.08 | 74712 |
| 64 | $0.06 | 78659 |
| 65 | $0.05 | 81966 |
| 66 | $0.04 | 83300 |
| 67 | $0.08 | 89513 |
| 68 | $0.04 | 90920 |
| 69 | $0.06 | 95379 |
| 70 | $0.05 | 97511 |
| 71 | $0.07 | 101988 |
| 72 | $0.03 | 102496 |
| 73 | $0.04 | 103099 |
| 74 | $0.03 | 103352 |
| 75 | $0.05 | 104631 |
| 76 | $0.12 | 116478 |
| 77 | $0.06 | 118941 |
| 78 | $0.05 | 121409 |
| 79 | $0.04 | 121686 |
| 80 | $0.04 | 122359 |
| 81 | $0.09 | 128831 |
| 82 | $0.05 | 130473 |
| 83 | $0.06 | 133233 |
| 84 | $0.04 | 134205 |
| 85 | $0.05 | 135264 |
| 86 | $0.15 | 22134 |
| 87 | $0.06 | 26739 |
| 88 | $0.08 | 34389 |
| 89 | $0.26 | 63704 |
| 90 | $0.08 | 69607 |
| 91 | $0.03 | 70837 |
| 92 | $0.15 | 22149 |
| 93 | $0.07 | 29152 |
| 94 | $0.04 | 31928 |
| 95 | $0.21 | 55128 |
| 96 | $0.06 | 60856 |
| 97 | $0.04 | 62832 |
| 98 | $0.04 | 64072 |
| 99 | $0.12 | 76610 |
| 100 | $0.05 | 79411 |
| 101 | $0.04 | 80433 |
| 102 | $0.04 | 81892 |
| 103 | $0.03 | 82456 |
| 104 | $0.04 | 83338 |
| 105 | $0.03 | 83987 |
| 106 | $0.04 | 85508 |
| 107 | $0.03 | 86063 |
| 108 | $0.04 | 87087 |
| 109 | $0.04 | 88022 |
| 110 | $0.03 | 88878 |
| 111 | $0.13 | 101401 |
| 112 | $0.03 | 101609 |
| 113 | $0.04 | 102065 |
| 114 | $0.06 | 105057 |
| 115 | $0.27 | 135361 |
| 116 | $0.05 | 136945 |
| 117 | $0.10 | 144648 |
| 118 | $0.08 | 148787 |
| 119 | $0.09 | 155059 |
| 120 | $0.07 | 158576 |
| 121 | $0.07 | 161737 |
| 122 | $0.05 | 162978 |
| 123 | $0.07 | 166598 |
| 124 | $0.07 | 168819 |
| 125 | $0.05 | 169881 |
| 126 | $0.14 | 22146 |
| 127 | $0.06 | 29183 |
| 128 | $0.08 | 38706 |
| 129 | $0.15 | 56089 |
| 130 | $0.04 | 59618 |
| 131 | $0.04 | 63262 |
| 132 | $0.11 | 75538 |
| 133 | $0.28 | 108653 |
| 134 | $0.10 | 118483 |
| 135 | $0.08 | 126049 |
| 136 | $0.10 | 135248 |
| 137 | $0.04 | 137134 |
| 138 | $0.04 | 138529 |
| 139 | $0.04 | 140572 |
| 140 | $0.06 | 144853 |
| 141 | $0.05 | 146884 |
| 142 | $0.03 | 147447 |
| 143 | $0.03 | 147914 |
| 144 | $0.04 | 149309 |
| 145 | $0.05 | 151637 |
| 146 | $0.05 | 153529 |
| 147 | $0.04 | 155162 |
| 148 | $0.09 | 162746 |
| 149 | $0.04 | 163690 |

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
| between | 108 | 8.07 |
| plan | 12 | 2.29 |
| develop-legacy | 3 | 0.30 |
| untimed | 76 | 0.00 |
| verify-red | 2 | 0.07 |
| verify-green | 2 | 0.07 |
| verify-refactor | 4 | 0.17 |
| revise-refactor | 1 | 0.04 |
| refactor-loop | 4 | 0.27 |
| develop-green | 4 | 0.22 |
| develop-red | 1 | 0.04 |
| verify-diff | 2 | 0.07 |
| structural | 3 | 0.17 |
| develop-diff | 1 | 0.03 |
| verify-branch | 2 | 0.09 |

#### Conductor by kind of turn (estimated)

| kind | turns | output tokens | $ |
| --- | ---: | ---: | ---: |
| other | 145 | 87146 | 11.59 |
| read | 3 | 2564 | 0.26 |
| unseen | 76 | 0 | 0.00 |
| next | 1 | 762 | 0.06 |

Models requested: VERI_MODEL unset, VERI_MODEL_DEVELOPER unset, VERI_MODEL_VERIFIER unset, VERI_MODEL_REVISE unset, VERI_MODEL_REVISE_GREEN unset, VERI_EFFORT_VERIFIER unset; models that answered: claude-opus-5-6, claude-sonnet-5-5, claude-sonnet-5-6.

#### By phase

| phase | attempts | PASS | REJECT | kills | wall s | API s | turns | input | output | cache read | cache creation | $ |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| legacy | 1 | 0 | 0 | 0 | 876 | 46 | 10 | 16 | 6735 | 296329 | 151306 | 0.48 |
| plan | 2 | 2 | 0 | 0 | 170 | 152 | 32 | 34 | 21501 | 1385310 | 233287 | 0.94 |
| diff | 20 | 9 | 1 | 0 | 4016 | 467 | 175 | 266 | 66000 | 3722526 | 651097 | 2.78 |
| red | 30 | 9 | 2 | 0 | 3020 | 1137 | 345 | 536 | 157807 | 10618697 | 1495884 | 6.76 |
| green | 18 | 8 | 0 | 0 | 2992 | 806 | 241 | 322 | 113782 | 7517281 | 880548 | 4.09 |
| red-repair | 1 | 0 | 0 | 0 | 44 | 22 | 9 | 16 | 2771 | 216822 | 37107 | 0.14 |
| refactor | 12 | 2 | 1 | 0 | 1064 | 336 | 94 | 146 | 43475 | 2274991 | 459498 | 1.92 |
| pin | 9 | 9 | 0 | 0 | 244 | 160 | 49 | 84 | 20601 | 874885 | 273317 | 0.98 |
| prose | 12 | 0 | 0 | 0 | 93 | 70 | 12 | 24 | 11640 | 29948 | 43657 | 0.23 |
| skill-edit | 3 | 0 | 0 | 0 | 54 | 42 | 19 | 28 | 5507 | 206113 | 65148 | 0.24 |
| trace-rows | 3 | 0 | 0 | 0 | 61 | 52 | 19 | 32 | 6523 | 305965 | 80063 | 0.30 |
| predicate | 3 | 0 | 0 | 0 | 25 | 19 | 9 | 18 | 2384 | 123382 | 38962 | 0.13 |
| cover | 2 | 0 | 0 | 0 | 111 | 32 | 11 | 22 | 4460 | 197090 | 35781 | 0.15 |
| structural | 2 | 0 | 0 | 0 | 116 | 40 | 19 | 32 | 5215 | 350577 | 44830 | 0.20 |
| transform | 1 | 1 | 0 | 0 | 145 | 11 | 6 | 10 | 1353 | 74840 | 11737 | 0.05 |
| test-quality | 1 | 0 | 0 | 0 | 70 | 68 | 24 | 10 | 10774 | 247949 | 317116 | 0.93 |
| branch | 1 | 1 | 0 | 0 | 1159 | 150 | 35 | 46 | 20520 | 2186923 | 263083 | 1.08 |

#### REJECT outcomes

| phase | REJECT | caught | flipped | overturned | unresolved | pending | untracked |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| diff | 1 | 1 | 0 | 0 | 0 | 0 | 0 |
| red | 2 | 2 | 0 | 0 | 0 | 0 | 0 |
| refactor | 1 | 1 | 0 | 0 | 0 | 0 | 0 |

#### By model

| role | model | attempts | PASS | REJECT | kills | wall s | API s | turns | input | output | cache read | cache creation | $ |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| developer | claude-sonnet-5-6 | 50 | 0 | 0 | 0 | 6454 | 1860 | 579 | 868 | 260108 | 18018526 | 2632476 | 10.99 |
| verifier | claude-sonnet-5-6 | 48 | 41 | 4 | 0 | 6473 | 1320 | 402 | 580 | 180824 | 9543347 | 1935809 | 7.60 |
| developer | claude-opus-5-6 | 8 | 0 | 0 | 0 | 1186 | 318 | 97 | 142 | 42969 | 2831694 | 405331 | 2.33 |

#### Rework and waste, by phase

| phase | rework wall s | rework $ | waste wall s | waste $ |
| --- | ---: | ---: | ---: | ---: |
| legacy | 0 | 0.00 | 0 | 0.00 |
| plan | 0 | 0.00 | 0 | 0.00 |
| diff | 1210 | 1.07 | 0 | 0.00 |
| red | 835 | 1.81 | 0 | 0.00 |
| green | 0 | 0.00 | 0 | 0.00 |
| red-repair | 0 | 0.00 | 0 | 0.00 |
| refactor | 702 | 0.82 | 0 | 0.00 |
| pin | 0 | 0.00 | 0 | 0.00 |
| prose | 0 | 0.00 | 0 | 0.00 |
| skill-edit | 0 | 0.00 | 0 | 0.00 |
| trace-rows | 0 | 0.00 | 0 | 0.00 |
| predicate | 0 | 0.00 | 0 | 0.00 |
| cover | 0 | 0.00 | 0 | 0.00 |
| structural | 0 | 0.00 | 0 | 0.00 |
| transform | 0 | 0.00 | 0 | 0.00 |
| test-quality | 0 | 0.00 | 0 | 0.00 |
| branch | 0 | 0.00 | 0 | 0.00 |

#### By step

| step | attempts | PASS | REJECT | kills | retries | no-verdict | API s | turns | input | output | cache read | cache creation | $ | wall s | revise | refactor | stopped | crossed at | split | kind |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | --- | --- | --- | --- | --- | --- | --- |
| test-only, no production change: the older cases that pin an `unpinned` caller break as a REJECT go, since such a break no longer rejects the step and nothing they assert holds both before and after: `test_6574_diff_step_rejects_a_retire_pins_step_when_no_case_left_notices_a_caller_break` in `skills/tdd/scripts/tests/py/test_caller_breaks_process.py`, `test_6574_an_unpinned_caller_break_rejects_the_step_even_when_another_row_is_no_answer` in `skills/tdd/scripts/tests/py/unit/test_diff_step.py` and `test_6574_diff_a_revised_retire_pins_caller_break_nobody_notices_spends_the_attempt_with_no_verifier` in `skills/tdd/scripts/tests/py/unit/test_revise.py`; no other case changes; later steps of this plan pin what happens instead ⟦diff-checked⟧ ⟦criterion 1⟧ | 2 | 1 | 0 | 0 | 0 | 0 | 25 | 14 | 22 | 3630 | 223722 | 48312 | 0.18 | 296 | n/a | n/a | n/a |  |  | full |
| On a `⟦retire-pins⟧` step whose breaks leave two rows about the same caller `unpinned`, no test file that was not run yet naming that caller, `diff-step.sh` goes on to its verdict-diff, and once that passes the ledger holds, directly after the `⟦retire-pins⟧` step and before any later step, committed in one `plan:` commit, a pair per row, the first row's pair whole before the second's: a `⟦diff-checked⟧` step that replaces the row's `<old>` with its `<new>` in the caller and says that the old behaviour is missing on purpose until the next step restores it, then a `⟦replacement⟧` step whose text holds the caller's old behaviour and asks for it to be built again; the steps go in through `add_ledger_step`, and a revise's later report replaces the rows an earlier one left (a process case beside those of `skills/tdd/scripts/tests/py/test_caller_breaks_process.py`) ⟦criterion 1⟧ | 12 | 4 | 1 | 0 | 0 | 0 | 664 | 200 | 264 | 94640 | 6724885 | 672510 | 3.41 | 2625 |  0/?, refactor 1/2 | 1/5 | structural-owed |  |  | full |
| On a `⟦retire-pins⟧` step whose breaks are all `caught`, `diff-step.sh` adds no step to the ledger and makes no `plan:` commit when the step passes ⟦passes-at-base⟧ ⟦criterion 1⟧ | 2 | 1 | 0 | 0 | 0 | 0 | 59 | 21 | 32 | 7428 | 713629 | 124716 | 0.46 | 275 | unknown | unknown | unknown |  |  | pin |
| On a `⟦retire-pins⟧` step with one row `unpinned` and another `no-answer`, `diff-step.sh` stops with exit 2, launching no verdict-diff and adding no step: a row with no answer is never taken for one nobody notices ⟦criterion 1⟧ | 2 | 1 | 0 | 0 | 0 | 0 | 63 | 21 | 34 | 8312 | 554988 | 85880 | 0.35 | 260 | unknown | unknown | unknown |  |  | pin |
| On a `⟦retire-pins⟧` step, a break the first run leaves `unpinned` and that only a slow test file notices, one that names the caller's module or script and is in neither the first run's test files nor the fast command, adds no step: `diff-step.sh` runs it once more through `break-check.sh` against that file, and it is `caught` there (a process case with the real `break-check.sh`) ⟦criterion 1⟧ | 6 | 3 | 0 | 0 | 0 | 0 | 370 | 80 | 116 | 49439 | 2873963 | 360168 | 1.68 | 1591 | unknown | 1/5 | nothing-structural |  |  | full |
| On a `⟦retire-pins⟧` step, a break left `unpinned` by the second run too, a slow test file naming the caller having run green with it, still gets its pair of steps once the step passes, while a row of the same step that the second run finds `caught` gets none ⟦criterion 1⟧ | 2 | 1 | 0 | 0 | 0 | 0 | 71 | 21 | 38 | 9181 | 749147 | 102326 | 0.42 | 271 | unknown | unknown | unknown |  |  | pin |
| The second run is given only the rows the first left `unpinned`, and exactly the test files of the tree that name the caller's module or script as a whole word, `-` and `_` alike (`stem_walk.naming`), and that were not given to the first run: a test file already run and one that names no such caller are not among them ⟦criterion 1⟧ | 5 | 2 | 0 | 0 | 0 | 0 | 169 | 53 | 78 | 23732 | 1349300 | 190763 | 0.85 | 998 | unknown | 0/5 | nothing-left |  |  | full |
| The second run's wait is sliced: `diff-step.sh` ends on a `waiting on` line with exit 3 while it still runs, and the next call only waits on it, starting neither run again (a small case in `skills/tdd/scripts/tests/py/unit/test_diff_step.py`) ⟦criterion 1⟧ | 2 | 1 | 0 | 0 | 0 | 0 | 77 | 21 | 36 | 9664 | 723117 | 87108 | 0.39 | 238 | unknown | unknown | unknown |  |  | pin |
| A row the second run gives `no-answer`, or no answer at all, stops `diff-step.sh` with exit 2, with no verdict-diff launched and no step added ⟦criterion 1⟧ | 2 | 1 | 0 | 0 | 0 | 0 | 58 | 18 | 28 | 8131 | 431882 | 86554 | 0.34 | 233 | unknown | unknown | unknown |  |  | pin |
| A row the second run answers `unchecked`, its budget spent, is not noticed there, so it still gets its pair of steps once the step passes ⟦criterion 1⟧ | 7 | 2 | 1 | 0 | 0 | 0 | 178 | 58 | 94 | 24969 | 1334371 | 283360 | 1.23 | 1081 | 1/2 | 0/5 | nothing-left |  |  | full |
| On a `⟦retire-pins⟧` step, a row the first run answers `unchecked` is printed and gets no pair of steps, for only a row the first run leaves `unpinned` is one nobody noticed: the outcome is the same when no second run starts and when another row, left `unpinned`, starts one, that other row alone getting its pair (small cases in `skills/tdd/scripts/tests/py/unit/test_diff_step.py`) ⟦added⟧ ⟦criterion 1⟧ | 5 | 2 | 0 | 0 | 0 | 0 | 125 | 37 | 62 | 16934 | 979332 | 195817 | 0.76 | 901 | unknown | 0/5 | nothing-left |  |  | full |
| A `CALLER_BREAK:` row that cannot be applied, and a file that owes a row and has none, still reject the `⟦retire-pins⟧` step before any break is run; already held by the committed `test_6574_a_caller_break_row_that_cannot_be_applied_rejects_the_step_before_any_break_is_run` and `test_6574_the_rejection_lists_every_file_that_owes_a_caller_break_row` in `skills/tdd/scripts/tests/py/unit/test_diff_step.py` and `test_6574_diff_step_rejects_a_retire_pins_step_when_a_file_owing_a_caller_break_row_has_none` in `skills/tdd/scripts/tests/py/test_caller_breaks_process.py` ⟦criterion 1⟧ | 2 | 1 | 0 | 0 | 0 | 0 | 29 | 12 | 18 | 3627 | 170168 | 50168 | 0.18 | unknown | unknown | unknown | unknown |  |  | already-satisfied |
| `revise.sh <n> diff` on a `⟦retire-pins⟧` step whose `revise-diff-<k>` report has a break that neither run notices goes on to its verdict-diff, spending no attempt on the break, and once that passes and `diff-step.sh` finishes the step the ledger holds that row's pair and none for a row only the rejected first report had ⟦criterion 1⟧ | 2 | 1 | 0 | 0 | 0 | 0 | 67 | 21 | 28 | 9044 | 504477 | 106967 | 0.41 | 290 | unknown | unknown | unknown |  |  | pin |
| `revise.sh <n> diff` waits on the second run in slices as `diff-step.sh` does: exit 3 with a `waiting on` line while it runs, and the next call only waits on it, relaunching no leaf and starting neither run again ⟦criterion 1⟧ | 2 | 1 | 0 | 0 | 0 | 0 | 75 | 20 | 32 | 9727 | 751498 | 96554 | 0.41 | 277 | unknown | unknown | unknown |  |  | pin |
| test-only, no production change: the older cases that pin a kept pin are brought to what holds both before and after `KEPT_PIN:` goes. In `skills/tdd/scripts/tests/py/test_caller_breaks_process.py` these go: `test_6574_diff_step_goes_on_to_the_verdict_diff_when_the_leaf_keeps_one_pin_and_names_it`, `test_6574_revise_diff_goes_on_to_the_verdict_diff_when_the_revise_leaf_keeps_one_pin_and_the_break_is_caught`, `test_6574_diff_step_catches_a_caller_break_only_a_kept_pin_outside_the_fast_command_notices`, and of `test_6574_diff_step_rejects_a_retire_pins_step_whose_kept_pin_line_names_no_pin_at_head` the two rows whose pin the leaf deleted, the moved-pin row staying. In `skills/tdd/scripts/tests/py/test_retire_pins_process.py` the cases that only judge a kept pin's line or body go (`test_6574_a_kept_pin_line_naming_a_deleted_pin_is_rejected`, `test_6574_a_kept_pin_with_a_rewritten_body_is_rejected`, `test_6574_a_rewritten_kept_pin_with_its_title_on_the_line_after_the_call_is_rejected`, `test_6574_a_kept_pin_rewritten_where_the_line_reader_misses_its_body_is_rejected`, `test_6574_an_unchanged_kept_pin_with_an_escaped_quote_in_its_title_is_accepted`, `test_6574_a_kept_pin_whose_call_never_closes_at_head_is_rejected`, `test_6574_a_kept_pin_with_only_an_added_decorator_is_rejected`), and the three `test_6574_an_unchanged_…_kept_pin_…_and_a_renamed_…_is_detected` cases keep their names and only their renamed-pin half, with every other pin deleted and `pins_left` called without a third argument. In `skills/tdd/scripts/tests/py/unit/test_diff_step.py`, `test_6574_a_kept_pin_or_caller_break_marker_counts_only_at_the_start_of_a_report_line` keeps its name and asserts the `CALLER_BREAK:` half alone ⟦diff-checked⟧ ⟦criterion 2⟧ | 2 | 1 | 0 | 0 | 0 | 0 | 68 | 22 | 32 | 10448 | 549095 | 90652 | 0.39 | 395 | n/a | n/a | n/a |  |  | full |
| `diff-step.sh` rejects a `⟦retire-pins⟧` step that left one pin at `HEAD`, before any verdict-diff, the reason naming the case, although the report names that pin on a `KEPT_PIN: <test file>::<case>` line and has a `CALLER_BREAK:` row only that pin notices; the code that reads `KEPT_PIN:` lines is gone from `skills/tdd/scripts/veri/retire_pins.py` and `skills/tdd/scripts/veri/caller_breaks.py`, `pins_left` and `reject_wrong_deletions` keeping their names ⟦criterion 2⟧ | 5 | 2 | 0 | 0 | 0 | 0 | 126 | 45 | 70 | 18306 | 1086137 | 193169 | 0.77 | 961 | unknown | 0/5 | nothing-left |  |  | full |
| `revise.sh <n> diff` spends its attempt, with no verdict-diff, the reason naming the case, on a `⟦retire-pins⟧` step whose revise leaf left one pin at `HEAD` and named it on a `KEPT_PIN:` line ⟦criterion 2⟧ | 2 | 1 | 0 | 0 | 0 | 0 | 47 | 12 | 20 | 7276 | 223838 | 69316 | 0.27 | 244 | unknown | unknown | unknown |  |  | pin |
| test-only, no production change: the older cases that pin the retire-pins fragment of the verifier's prompt go or stop asking for it: `test_diff_prompt_of_a_retire_pins_step_alone_carries_the_fragment_listing_its_own_regions_pins_at_head_from_git_6574` in `skills/tdd/scripts/tests/py/test_build_verify_prompt_process.py` and, in `skills/tdd/scripts/tests/py/unit/test_build_verify_prompt.py`, `test_diff_prompt_of_a_retire_pins_step_fills_the_kept_pins_slot_with_none_when_no_pin_of_its_region_is_at_head_6574` and `test_diff_prompt_of_a_retire_pins_step_lists_the_kept_pins_in_sorted_order_6574` go; `test_diff_prompt_of_a_retire_pins_step_judged_against_a_supersede_base_keeps_the_supersede_paragraph_6574` there keeps its name and its supersede assertion alone ⟦diff-checked⟧ ⟦criterion 3⟧ | 2 | 1 | 0 | 0 | 0 | 0 | 31 | 13 | 22 | 4175 | 251809 | 50292 | 0.19 | 336 | n/a | n/a | n/a |  |  | full |
| `build-verify-prompt.sh diff` renders for a `⟦retire-pins⟧ ⟦diff-checked⟧` step the prompt it renders for a plain `⟦diff-checked⟧` step, the step's own text aside: it lists no pin and reads none from git, and the code that filled the `KEPT_PINS` slot is gone from `skills/tdd/scripts/veri/build_verify_prompt.py` ⟦criterion 3⟧ | 5 | 2 | 0 | 0 | 0 | 0 | 95 | 29 | 52 | 12894 | 656588 | 145745 | 0.56 | 684 | unknown | 0/5 | nothing-left |  |  | full |
| The docs no longer state the kept pin and state what happens instead and why: `docs/adr/0047-untested-code-is-replaced-not-moved.md` (its decision and the exception its rejected alternatives point to); the *Region*, *Seam*, *Characterization test* and *Replacement group* entries of `CONTEXT.md`; the `diff-step.sh`, `revise.sh`, `verify.sh` (a pin an earlier region's step kept), `build-develop-prompt.sh` and `build-verify-prompt.sh` entries of `skills/tdd/SCRIPTS.md`; and the entries of `skills/tdd/scripts/veri/README.md` for `caller_breaks`, `retire_pins`, `diff-step.sh`, `revise_checks`, both prompt builders and any other module this run touched. They say that every pin is deleted, that a break nobody notices is run once more against the test files naming the caller that were not run yet, and that each one still unnoticed adds the two steps, since a pin is a test written after its code; no other file changes ⟦diff-checked⟧ ⟦criterion 4⟧ | 4 | 1 | 1 | 0 | 0 | 0 | 162 | 55 | 62 | 23613 | 1286925 | 236681 | 1.07 | 1285 | 1/2 | unknown | unknown |  |  | full |
| `skills/tdd/scripts/prompts/_verify-diff-retire-pins.md` is deleted, with its `## skills/tdd/scripts/prompts/_verify-diff-retire-pins.md` section (both its rows) in `skills/tdd/scripts/prompts/REQUIREMENTS.md` and its line in `skills/tdd/GRADED`, all in one commit, and nothing under `skills/tdd/` but row VD121 names it afterwards; no other production change. A deletion, not a `⟦skill-edit⟧` step: a skill-edit step empties a unit's list but leaves its file, which `prose-owed.sh` then reports as having no rows, and it comes last because once the file is gone the issue's heading for it names no existing unit, which makes `skill-edit-step.sh` refuse every later skill-edit step ⟦diff-checked⟧ ⟦criterion 3⟧ | 5 | 1 | 0 | 0 | 0 | 0 | 81 | 35 | 58 | 11552 | 588177 | 102996 | 0.43 | 296 | unknown | unknown | unknown |  |  | full |
| On a `⟦retire-pins⟧` step whose report has only `CALLER_BREAK: <file> | none` lines, or no `CALLER_BREAK:` line owed at all, so that no break check was ever started and `.tdd/caller-breaks.out` does not exist, `diff-step.sh` finishes the step once its verdict-diff passes: exit 0, the step ticked, no step added and no `plan:` commit (a small case in `skills/tdd/scripts/tests/py/unit/test_diff_step.py`) ⟦added⟧ ⟦criterion 1⟧ | 13 | 3 | 1 | 0 | 0 | 0 | 313 | 118 | 160 | 43033 | 2314435 | 684189 | 2.61 | 1160 | 1/2 | 0/5 | nothing-left |  |  | full |
| fix the weak-assertion case skills/tdd/scripts/tests/py/test_caller_breaks_process.py::test_6661_diff_step_adds_a_pair_of_steps_per_unnoticed_break_after_the_retire_pins_step: `old` and `new` are only checked as present in the removal step, so a step reading "replace `<new>` with `<old>`", which cannot apply the break, would pass; edit only that case, no production code ⟦test-quality⟧ ⟦diff-checked⟧ ⟦added⟧ ⟦criterion 1⟧ | 2 | 1 | 0 | 0 | 0 | 0 | 29 | 11 | 22 | 3565 | 192183 | 33775 | 0.14 | 569 | n/a | n/a | n/a |  |  | full |
| fix the weak-assertion case skills/tdd/scripts/tests/py/test_caller_breaks_process.py::test_6661_diff_step_adds_the_pair_only_for_the_break_a_slow_test_file_naming_the_caller_runs_green_with: the removal step is checked only for containing both strings, so swapping the direction of the replacement would pass; edit only that case, no production code ⟦test-quality⟧ ⟦diff-checked⟧ ⟦added⟧ ⟦criterion 1⟧ | 2 | 1 | 0 | 0 | 0 | 0 | 27 | 11 | 22 | 3556 | 189651 | 32098 | 0.13 | 472 | n/a | n/a | n/a |  |  | full |
| fix the implementation-coupled case skills/tdd/scripts/tests/py/unit/test_revise.py::test_6660_a_revised_extra_code_steps_verifier_is_handed_the_revise_reports_lines_not_the_first_attempts: the expected `--step` text is computed with `extra_code.judged`, the function that produces it; edit only that case, no production code ⟦test-quality⟧ ⟦diff-checked⟧ ⟦added⟧ ⟦criterion 1⟧ | 2 | 1 | 0 | 0 | 0 | 0 | 37 | 15 | 30 | 4676 | 385781 | 48418 | 0.21 | 526 | n/a | n/a | n/a |  |  | full |
| delete the redundant cases skills/tdd/scripts/tests/py/test_caller_breaks_process.py::test_6574_diff_step_rejects_a_retire_pins_step_that_changed_the_body_of_a_kept_pin, covered by kept skills/tdd/scripts/tests/py/test_caller_breaks_process.py::test_6661_diff_step_rejects_a_pin_left_at_head_though_a_kept_pin_line_names_it_and_only_it_notices_a_break: asserts the same exit 1, no verdict-diff, rejected record and pin named; a pin left is judged by its name, so the changed body adds nothing; skills/tdd/scripts/tests/py/test_caller_breaks_process.py::test_6574_diff_step_rejects_a_retire_pins_step_whose_kept_pin_line_names_no_pin_at_head, covered by kept skills/tdd/scripts/tests/py/test_retire_pins_process.py::test_6323_diff_step_rejects_a_retire_pins_step_that_moved_a_pin_to_another_file: asserts that a moved pin rejects the step and is named at its new file; the `KEPT_PIN:` line this case adds is no longer read; delete only those cases, no production code ⟦redundant-case⟧ ⟦diff-checked⟧ ⟦added⟧ ⟦criterion 1⟧ | 2 | 1 | 0 | 0 | 0 | 0 | 52 | 19 | 30 | 7070 | 409942 | 67343 | 0.28 | 530 | n/a | n/a | n/a |  |  | full |

The figure comparable across runs is turns, the same measurement on any model; dollars are not comparable, the same measurement only at the same VERI_MODEL, VERI_MODEL_DEVELOPER, VERI_MODEL_VERIFIER, VERI_MODEL_REVISE and VERI_MODEL_REVISE_GREEN.

#### By refactor pass

| step | pass | refactor | stopped | verdict | revise | wall s | $ |
| --- | ---: | ---: | --- | --- | ---: | ---: | ---: |
| On a `⟦retire-pins⟧` step whose breaks leave two rows about the same caller `unpinned`, no test file that was not run yet naming that caller, `diff-step.sh` goes on to its verdict-diff, and once that passes the ledger holds, directly after the `⟦retire-pins⟧` step and before any later step, committed in one `plan:` commit, a pair per row, the first row's pair whole before the second's: a `⟦diff-checked⟧` step that replaces the row's `<old>` with its `<new>` in the caller and says that the old behaviour is missing on purpose until the next step restores it, then a `⟦replacement⟧` step whose text holds the caller's old behaviour and asks for it to be built again; the steps go in through `add_ledger_step`, and a revise's later report replaces the rows an earlier one left (a process case beside those of `skills/tdd/scripts/tests/py/test_caller_breaks_process.py`) ⟦criterion 1⟧ | 1 | 1/5 | structural-owed | PASS | 1 | 702 | 0.82 |
| On a `⟦retire-pins⟧` step, a break the first run leaves `unpinned` and that only a slow test file notices, one that names the caller's module or script and is in neither the first run's test files nor the fast command, adds no step: `diff-step.sh` runs it once more through `break-check.sh` against that file, and it is `caught` there (a process case with the real `break-check.sh`) ⟦criterion 1⟧ | 1 | 1/5 | nothing-structural | PASS | 0 | 229 | 0.34 |
| The second run is given only the rows the first left `unpinned`, and exactly the test files of the tree that name the caller's module or script as a whole word, `-` and `_` alike (`stem_walk.naming`), and that were not given to the first run: a test file already run and one that names no such caller are not among them ⟦criterion 1⟧ | 1 | 0/5 | nothing-left | skipped | 0 | 19 | 0.10 |
| A row the second run answers `unchecked`, its budget spent, is not noticed there, so it still gets its pair of steps once the step passes ⟦criterion 1⟧ | 1 | 0/5 | nothing-left | skipped | 0 | 28 | 0.15 |
| On a `⟦retire-pins⟧` step, a row the first run answers `unchecked` is printed and gets no pair of steps, for only a row the first run leaves `unpinned` is one nobody noticed: the outcome is the same when no second run starts and when another row, left `unpinned`, starts one, that other row alone getting its pair (small cases in `skills/tdd/scripts/tests/py/unit/test_diff_step.py`) ⟦added⟧ ⟦criterion 1⟧ | 1 | 0/5 | nothing-left | skipped | 0 | 21 | 0.13 |
| `diff-step.sh` rejects a `⟦retire-pins⟧` step that left one pin at `HEAD`, before any verdict-diff, the reason naming the case, although the report names that pin on a `KEPT_PIN: <test file>::<case>` line and has a `CALLER_BREAK:` row only that pin notices; the code that reads `KEPT_PIN:` lines is gone from `skills/tdd/scripts/veri/retire_pins.py` and `skills/tdd/scripts/veri/caller_breaks.py`, `pins_left` and `reject_wrong_deletions` keeping their names ⟦criterion 2⟧ | 1 | 0/5 | nothing-left | skipped | 0 | 18 | 0.11 |
| `build-verify-prompt.sh diff` renders for a `⟦retire-pins⟧ ⟦diff-checked⟧` step the prompt it renders for a plain `⟦diff-checked⟧` step, the step's own text aside: it lists no pin and reads none from git, and the code that filled the `KEPT_PINS` slot is gone from `skills/tdd/scripts/veri/build_verify_prompt.py` ⟦criterion 3⟧ | 1 | 0/5 | nothing-left | skipped | 0 | 25 | 0.14 |
| On a `⟦retire-pins⟧` step whose report has only `CALLER_BREAK: <file> | none` lines, or no `CALLER_BREAK:` line owed at all, so that no break check was ever started and `.tdd/caller-breaks.out` does not exist, `diff-step.sh` finishes the step once its verdict-diff passes: exit 0, the step ticked, no step added and no `plan:` commit (a small case in `skills/tdd/scripts/tests/py/unit/test_diff_step.py`) ⟦added⟧ ⟦criterion 1⟧ | 1 | 0/5 | nothing-left | skipped | 0 | 22 | 0.14 |

#### Structural pass

Stopped: nothing-structural

#### Refactor totals

| step | passes | transforms | landed nothing | stopped |
| --- | ---: | ---: | ---: | --- |
| On a `⟦retire-pins⟧` step whose breaks leave two rows about the same caller `unpinned`, no test file that was not run yet naming that caller, `diff-step.sh` goes on to its verdict-diff, and once that passes the ledger holds, directly after the `⟦retire-pins⟧` step and before any later step, committed in one `plan:` commit, a pair per row, the first row's pair whole before the second's: a `⟦diff-checked⟧` step that replaces the row's `<old>` with its `<new>` in the caller and says that the old behaviour is missing on purpose until the next step restores it, then a `⟦replacement⟧` step whose text holds the caller's old behaviour and asks for it to be built again; the steps go in through `add_ledger_step`, and a revise's later report replaces the rows an earlier one left (a process case beside those of `skills/tdd/scripts/tests/py/test_caller_breaks_process.py`) ⟦criterion 1⟧ | 1 | 1 | 0 | structural-owed 1 |
| On a `⟦retire-pins⟧` step, a break the first run leaves `unpinned` and that only a slow test file notices, one that names the caller's module or script and is in neither the first run's test files nor the fast command, adds no step: `diff-step.sh` runs it once more through `break-check.sh` against that file, and it is `caught` there (a process case with the real `break-check.sh`) ⟦criterion 1⟧ | 1 | 1 | 0 | nothing-structural 1 |
| The second run is given only the rows the first left `unpinned`, and exactly the test files of the tree that name the caller's module or script as a whole word, `-` and `_` alike (`stem_walk.naming`), and that were not given to the first run: a test file already run and one that names no such caller are not among them ⟦criterion 1⟧ | 1 | 0 | 1 | nothing-left 1 |
| A row the second run answers `unchecked`, its budget spent, is not noticed there, so it still gets its pair of steps once the step passes ⟦criterion 1⟧ | 1 | 0 | 1 | nothing-left 1 |
| On a `⟦retire-pins⟧` step, a row the first run answers `unchecked` is printed and gets no pair of steps, for only a row the first run leaves `unpinned` is one nobody noticed: the outcome is the same when no second run starts and when another row, left `unpinned`, starts one, that other row alone getting its pair (small cases in `skills/tdd/scripts/tests/py/unit/test_diff_step.py`) ⟦added⟧ ⟦criterion 1⟧ | 1 | 0 | 1 | nothing-left 1 |
| `diff-step.sh` rejects a `⟦retire-pins⟧` step that left one pin at `HEAD`, before any verdict-diff, the reason naming the case, although the report names that pin on a `KEPT_PIN: <test file>::<case>` line and has a `CALLER_BREAK:` row only that pin notices; the code that reads `KEPT_PIN:` lines is gone from `skills/tdd/scripts/veri/retire_pins.py` and `skills/tdd/scripts/veri/caller_breaks.py`, `pins_left` and `reject_wrong_deletions` keeping their names ⟦criterion 2⟧ | 1 | 0 | 1 | nothing-left 1 |
| `build-verify-prompt.sh diff` renders for a `⟦retire-pins⟧ ⟦diff-checked⟧` step the prompt it renders for a plain `⟦diff-checked⟧` step, the step's own text aside: it lists no pin and reads none from git, and the code that filled the `KEPT_PINS` slot is gone from `skills/tdd/scripts/veri/build_verify_prompt.py` ⟦criterion 3⟧ | 1 | 0 | 1 | nothing-left 1 |
| On a `⟦retire-pins⟧` step whose report has only `CALLER_BREAK: <file> | none` lines, or no `CALLER_BREAK:` line owed at all, so that no break check was ever started and `.tdd/caller-breaks.out` does not exist, `diff-step.sh` finishes the step once its verdict-diff passes: exit 0, the step ticked, no step added and no `plan:` commit (a small case in `skills/tdd/scripts/tests/py/unit/test_diff_step.py`) ⟦added⟧ ⟦criterion 1⟧ | 1 | 0 | 1 | nothing-left 1 |
| issue | 9 | ? | ? | nothing-left 6, nothing-structural 2, structural-owed 1 |

#### Test-command seconds, by tier

| tier | run 1 s | run 2 s | run 3 s | run 4 s | run 5 s | run 6 s | run 7 s | run 8 s | run 9 s | run 10 s | run 11 s | run 12 s | run 13 s | run 14 s | run 15 s | run 16 s | run 17 s | run 18 s | run 19 s | run 20 s | run 21 s | run 22 s | run 23 s | run 24 s | run 25 s | run 26 s | run 27 s | run 28 s | run 29 s | run 30 s | run 31 s | run 32 s | run 33 s | run 34 s | run 35 s | run 36 s | run 37 s | run 38 s | run 39 s | run 40 s | run 41 s | run 42 s | run 43 s | run 44 s | run 45 s | run 46 s | run 47 s | run 48 s | run 49 s | run 50 s | run 51 s | run 52 s | run 53 s | run 54 s | run 55 s | run 56 s | run 57 s | run 58 s | run 59 s | run 60 s | run 61 s | run 62 s | run 63 s | run 64 s | run 65 s | run 66 s | run 67 s | run 68 s | run 69 s | run 70 s | run 71 s | run 72 s | run 73 s | run 74 s | run 75 s | run 76 s | run 77 s | run 78 s | run 79 s | run 80 s | run 81 s | run 82 s | run 83 s | run 84 s | run 85 s | run 86 s | run 87 s | run 88 s | run 89 s | run 90 s | run 91 s | run 92 s | run 93 s | run 94 s | run 95 s | run 96 s | run 97 s | run 98 s |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| fast | 109 | 93 | 94 | 129 | 93 | 121 | 0 | 108 | 103 | 117 | 105 | 102 | 131 | 0 | 94 | 95 | 124 | 0 | 102 | 123 | 0 | 100 | 122 | 0 | 109 | 101 | 99 | 99 | 117 | 0 | 101 | 100 | 103 | 119 | 0 | 114 | 108 | 105 | 100 | 103 | 96 | 100 | 99 | 139 | 0 | 96 | 103 | 110 | 95 | 93 | 100 | 96 | 102 | 96 | 104 |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |
| changed | 17 | 17 | 20 | 19 | 25 | 20 | 19 | 34 | 34 | 38 | 177 | 35 | 36 | 38 | 40 | 33 | 42 | 25 | 15 | 21 | 20 | 20 | 39 | 39 | 195 | 0 | 37 | 38 | 24 | 22 | 24 | 23 | 44 | 209 | 45 | 13 | 13 | 14 | 12 | 11 | 13 | 41 | 207 | 0 | 16 | 13 | 42 | 199 | 39 | 4 | 16 | 11 | 13 | 21 | 37 | 21 | 21 | 38 | 37 | 170 | 0 | 14 | 17 | 43 | 17 | 14 | 43 | 53 | 0 | 61 | 55 | 126 | 10 | 123 | 8 | 9 | 34 | 34 | 14 | 12 | 13 | 16 | 40 | 166 | 37 | 37 | 34 | 34 | 25 | 124 | 13 | 20 | 14 | 21 | 16 | 111 | 22 | 116 |
| target | 4 | 4 | 3 | 4 | 6 | 4 | 6 | 3 | 3 | 4 | 4 | 4 | 4 | 3 | 4 | 4 | 4 | 3 | 3 | 3 | 3 |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |

#### Stages

| stage | runs | ok | failed | no answer | nothing | unended | wall s |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| preflight | 6 | 5 | 1 | 0 | 0 | 0 | 824 |
| baseline | 6 | 5 | 1 | 0 | 0 | 0 | 658 |
| plan | 1 | 1 | 0 | 0 | 0 | 0 | 232 |
| push | 40 | 40 | 0 | 0 | 0 | 0 | 83 |
| draft-pr | 1 | 1 | 0 | 0 | 0 | 0 | 2 |
| rebase | 14 | 4 | 0 | 6 | 4 | 0 | 49 |
| refactor-loop | 8 | 8 | 0 | 0 | 0 | 0 | 1338 |
| structural | 2 | 1 | 0 | 0 | 1 | 0 | 482 |
| branch-checks | 4 | 4 | 0 | 0 | 0 | 0 | 546 |

#### Total

| run | turns | input | output | cache read | cache creation | $ |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| total | 1310 | 1892 | 591214 | 43299149 | 5803353 | 33.29 (estimate) |

Not counted: the CI wait after readying and `pr-finish.sh`, which run after this report is committed.

Green rejects by route: none

#### Launch cost, by role

| role | model | leaves | first-turn cache creation | first-turn cache read | first-turn input |
| --- | --- | ---: | ---: | ---: | ---: |
| developer | claude-sonnet-5-6 | 54 | 609984 | 342087 | 108 |
| verifier | claude-sonnet-5-6 | 48 | 550193 | 305122 | 96 |
| developer | claude-opus-5-6 | 4 | 68597 | 0 | 8 |
| grader | claude-sonnet-5-5 | 12 | 43657 | 29948 | 24 |
| author | claude-sonnet-5-6 | 3 | 29901 | 13220 | 6 |

Gradings: 6, PASS 3, REJECT 3, cost $0.16, efforts default
