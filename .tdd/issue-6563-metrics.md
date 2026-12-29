### 📊 Metrics — issue 6563

Wall time for the issue: 23094 s, summed over the run's launches, without the time between them.
Seconds the machine was not running inside that span: 0 s, excluded from it.
Steps done: 50 of 50 planned.
GitHub calls: 612; largest kinds: GET repos/{owner}/{repo}/issues/{n} 133, GET repos/{owner}/{repo}/issues/{n}/comments?per_page={v}&page={v} 79, GET repos/{owner}/{repo}/pulls?state={v}&per_page={v}&head={v}&page={v} 76
Outcome: the run landed — its draft PR is https://github.com/ztrange/veri/pull/6564.
Lane: ready-for-agent
Bail: 1798504686 revise-exhausted
Bail: 1798509438 needs-user
Bail: 1798524977 branch-rejected
Cost is every leaf of the run, and the conductor own spending.
Conductor own spending: $15.77 over 184 turns, in 4 sessions, on opus (estimate).
The Conductor own spending figure is estimated: the output tokens of a session without a result record are not yet known.
Conductor context: first turn 22135 tokens, largest 162913 tokens
Conductor context: first turn 22135 tokens, largest 151268 tokens
Conductor context: first turn 22135 tokens, largest 341473 tokens
Conductor context: first turn 22134 tokens, largest 126946 tokens
The per-turn dollars are estimated: each turn's non-output usage priced, plus a share of the result record's remaining cost.

#### Conductor per turn

| turn | dollars | context |
| --- | ---: | ---: |
| 1 | $0.23 | 22135 |
| 2 | $-0.18 | 25355 |
| 3 | $-0.04 | 32721 |
| 4 | $0.08 | 43616 |
| 5 | $0.23 | 59158 |
| 6 | $0.70 | 89812 |
| 7 | $0.30 | 105354 |
| 8 | $0.09 | 112942 |
| 9 | $0.12 | 121437 |
| 10 | $0.18 | 131506 |
| 11 | $-0.08 | 132159 |
| 12 | $0.00 | 135547 |
| 13 | $-0.02 | 138207 |
| 14 | $0.20 | 148115 |
| 15 | $0.04 | 151994 |
| 16 | $0.22 | 161647 |
| 17 | $-0.03 | 162913 |
| 18 | $-0.17 | 22135 |
| 19 | $0.03 | 28783 |
| 20 | $-0.10 | 30685 |
| 21 | $0.35 | 47670 |
| 22 | $0.05 | 53862 |
| 23 | $-0.06 | 55737 |
| 24 | $0.19 | 66083 |
| 25 | $0.08 | 72333 |
| 26 | $0.04 | 76684 |
| 27 | $0.02 | 80286 |
| 28 | $-0.06 | 81214 |
| 29 | $0.25 | 92127 |
| 30 | $0.19 | 100562 |
| 31 | $0.10 | 105840 |
| 32 | $0.25 | 115702 |
| 33 | $0.00 | 116644 |
| 34 | $-0.01 | 117061 |
| 35 | $0.03 | 118994 |
| 36 | $-0.01 | 119521 |
| 37 | $0.01 | 120554 |
| 38 | $0.02 | 122069 |
| 39 | $0.02 | 123402 |
| 40 | $0.00 | 123926 |
| 41 | $0.01 | 124790 |
| 42 | $0.05 | 127140 |
| 43 | $0.01 | 127708 |
| 44 | $0.00 | 128257 |
| 45 | $0.41 | 142349 |
| 46 | $0.22 | 149348 |
| 47 | $0.07 | 151012 |
| 48 | $0.04 | 151268 |
| 49 | $0.13 | 22135 |
| 50 | $-0.17 | 28547 |
| 51 | $-0.21 | 33552 |
| 52 | $0.39 | 58074 |
| 53 | $0.19 | 74902 |
| 54 | $-0.20 | 77669 |
| 55 | $0.12 | 91263 |
| 56 | $0.15 | 104897 |
| 57 | $0.05 | 114637 |
| 58 | $-0.19 | 115689 |
| 59 | $-0.01 | 122957 |
| 60 | $0.23 | 137701 |
| 61 | $-0.03 | 143034 |
| 62 | $0.07 | 151615 |
| 63 | $-0.12 | 153182 |
| 64 | $-0.14 | 154094 |
| 65 | $-0.15 | 154710 |
| 66 | $-0.14 | 155799 |
| 67 | $0.27 | 170131 |
| 68 | $-0.09 | 171951 |
| 69 | $0.23 | 184359 |
| 70 | $0.41 | 202028 |
| 71 | $0.57 | 224135 |
| 72 | $0.06 | 228148 |
| 73 | $0.12 | 234258 |
| 74 | $0.00 | 235826 |
| 75 | $0.02 | 237938 |
| 76 | $0.48 | 255147 |
| 77 | $0.10 | 259165 |
| 78 | $0.03 | 260325 |
| 79 | $0.02 | 261184 |
| 80 | $0.31 | 272014 |
| 81 | $0.21 | 278613 |
| 82 | $0.21 | 284956 |
| 83 | $0.21 | 290762 |
| 84 | $0.14 | 294184 |
| 85 | $0.19 | 299274 |
| 86 | $0.27 | 306598 |
| 87 | $0.09 | 307374 |
| 88 | $0.14 | 309963 |
| 89 | $0.16 | 313189 |
| 90 | $0.12 | 314755 |
| 91 | $0.09 | 315363 |
| 92 | $0.12 | 316912 |
| 93 | $0.35 | 325903 |
| 94 | $0.18 | 328782 |
| 95 | $0.13 | 330214 |
| 96 | $0.15 | 331765 |
| 97 | $0.12 | 332708 |
| 98 | $0.23 | 336841 |
| 99 | $0.24 | 341473 |
| 100 | $0.53 | 22134 |
| 101 | $0.23 | 28748 |
| 102 | $0.50 | 44051 |
| 103 | $0.35 | 53456 |
| 104 | $0.42 | 64786 |
| 105 | $0.17 | 67213 |
| 106 | $0.30 | 73965 |
| 107 | $0.38 | 82890 |
| 108 | $0.32 | 89276 |
| 109 | $0.38 | 97321 |
| 110 | $0.32 | 103088 |
| 111 | $0.20 | 104728 |
| 112 | $0.23 | 107315 |
| 113 | $0.51 | 118881 |
| 114 | $0.26 | 121559 |
| 115 | $0.24 | 123506 |
| 116 | $0.21 | 124248 |
| 117 | $0.27 | 126946 |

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
| between | 80 | 10.23 |
| preflight | 1 | -0.17 |
| plan | 5 | 1.40 |
| untimed | 67 | 0.00 |
| verify-green | 3 | 0.08 |
| develop-red | 6 | 0.29 |
| verify-refactor | 1 | 0.03 |
| develop-green | 3 | -0.26 |
| revise-refactor | 1 | 0.27 |
| refactor-loop | 5 | 1.39 |
| verify-red | 1 | 0.00 |
| verify-diff | 1 | 0.47 |
| verify-pin | 1 | 0.02 |
| structural | 4 | 1.14 |
| branch-checks | 1 | 0.12 |
| verify-branch | 4 | 0.75 |

Models requested: VERI_MODEL unset, VERI_MODEL_DEVELOPER unset, VERI_MODEL_VERIFIER unset, VERI_MODEL_REVISE unset, VERI_MODEL_REVISE_GREEN unset, VERI_EFFORT_VERIFIER unset; models that answered: claude-opus-5-6, claude-sonnet-5-5, claude-sonnet-5-6.

#### By phase

| phase | attempts | PASS | REJECT | kills | wall s | API s | turns | input | output | cache read | cache creation | $ |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| legacy | 1 | 0 | 0 | 0 | 48 | 21 | 6 | 10 | 3320 | 78396 | 30835 | 0.12 |
| plan | 7 | 3 | 4 | 0 | 621 | 593 | 70 | 72 | 85625 | 1807223 | 604747 | 2.55 |
| diff | 11 | 5 | 0 | 0 | 1143 | 211 | 82 | 144 | 30157 | 1435427 | 234793 | 1.03 |
| red | 65 | 21 | 0 | 0 | 3515 | 1632 | 598 | 966 | 236294 | 12606113 | 1970613 | 8.55 |
| green | 42 | 21 | 0 | 0 | 2700 | 819 | 304 | 506 | 116131 | 5491020 | 944910 | 4.07 |
| refactor | 29 | 2 | 3 | 0 | 1074 | 558 | 147 | 238 | 77959 | 2534199 | 841781 | 3.40 |
| pin | 23 | 23 | 0 | 0 | 472 | 290 | 104 | 188 | 40814 | 1698136 | 507330 | 1.85 |
| prose | 4 | 0 | 0 | 0 | 35 | 29 | 4 | 8 | 4146 | 8059 | 10741 | 0.07 |
| skill-edit | 1 | 0 | 0 | 0 | 10 | 7 | 4 | 6 | 1136 | 42045 | 19829 | 0.07 |
| trace-rows | 1 | 0 | 0 | 0 | 11 | 9 | 3 | 6 | 1178 | 39763 | 20034 | 0.07 |
| predicate | 11 | 0 | 0 | 0 | 112 | 89 | 38 | 74 | 11197 | 499832 | 126608 | 0.48 |
| cover | 7 | 0 | 0 | 0 | 163 | 92 | 36 | 66 | 13367 | 584997 | 136234 | 0.53 |
| structural | 7 | 0 | 0 | 0 | 334 | 97 | 44 | 84 | 13671 | 785271 | 127028 | 0.53 |
| transform | 5 | 5 | 0 | 0 | 382 | 46 | 30 | 50 | 6441 | 381826 | 65382 | 0.27 |
| test-quality | 1 | 0 | 0 | 0 | 43 | 41 | 7 | 8 | 5567 | 84275 | 75989 | 0.25 |
| branch | 4 | 1 | 3 | 0 | 2610 | 301 | 68 | 80 | 45666 | 1587507 | 445976 | 1.73 |

#### REJECT outcomes

| phase | REJECT | caught | flipped | overturned | unresolved | pending | untracked |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| plan | 4 | 4 | 0 | 0 | 0 | 0 | 0 |
| refactor | 3 | 3 | 0 | 0 | 0 | 0 | 0 |
| branch | 3 | 3 | 0 | 0 | 0 | 0 | 0 |

#### By model

| role | model | attempts | PASS | REJECT | kills | wall s | API s | turns | input | output | cache read | cache creation | $ |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| developer | claude-sonnet-5-6 | 117 | 0 | 0 | 0 | 5661 | 2556 | 927 | 1562 | 364247 | 19089443 | 3310667 | 13.83 |
| verifier | claude-sonnet-5-6 | 92 | 81 | 10 | 0 | 7279 | 2147 | 584 | 884 | 310169 | 10036016 | 2689311 | 10.83 |
| developer | claude-opus-5-6 | 5 | 0 | 0 | 0 | 288 | 96 | 26 | 46 | 12971 | 488526 | 132282 | 0.77 |

#### Rework and waste, by phase

| phase | rework wall s | rework $ | waste wall s | waste $ |
| --- | ---: | ---: | ---: | ---: |
| legacy | 0 | 0.00 | 0 | 0.00 |
| plan | 0 | 0.00 | 0 | 0.00 |
| diff | 0 | 0.00 | 0 | 0.00 |
| red | 0 | 0.00 | 0 | 0.00 |
| green | 0 | 0.00 | 0 | 0.00 |
| refactor | 971 | 1.68 | 0 | 0.00 |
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
| in `skills/tdd/scripts/tests/py/unit/test_break_check.py`, the fakes of `test_6558_a_row_whose_case_stays_green_with_its_break_is_applied_with_the_other_uncaught_rows_and_answered_by_the_command` and `test_6558_a_row_whose_case_is_red_without_its_break_too_is_applied_with_the_other_uncaught_rows_and_answered_by_the_command` answer a run of the whole test file `tests/test_first.py` as they answer a run of its case (green in the first, red in the second), since the later steps run the file a `case` names; the fakes only, every assertion stays as it is, both cases stay green, and no production code changes ⟦diff-checked⟧ ⟦criterion 1⟧ | 2 | 1 | 0 | 0 | 0 | 0 | 23 | 11 | 22 | 2950 | 187157 | 31431 | 0.13 | 205 | n/a | n/a | n/a |  |  | full |
| a `case` that several rows name is run with no break applied once in one call of `break-check.sh`: two rows red on one shared `case` are both `caught`, and that `case` runs once on the unbroken tree, a run count this criterion names; the case is small, in `skills/tdd/scripts/tests/py/unit/test_break_check.py`, as is every later case of this plan that names no other file ⟦criterion 1⟧ | 5 | 2 | 0 | 0 | 0 | 0 | 58 | 23 | 42 | 8676 | 370455 | 93844 | 0.36 | 358 | unknown | 0/5 | nothing-left |  |  | full |
| the run of one `case` with no break answers only for that `case`: of two rows naming different cases, both red with their breaks, the row whose case is green without it is `caught`, and the row whose case is red without it too is left to `<command…>` ⟦passes-at-base⟧ ⟦criterion 1⟧ | 2 | 1 | 0 | 0 | 0 | 0 | 45 | 16 | 26 | 6298 | 305122 | 52059 | 0.22 | 199 | unknown | unknown | unknown |  |  | pin |
| a shared `case` whose run with no break outlives the time bound is not run with no break a second time: both rows naming it, red with their breaks, are `no-answer`, exit 2 ⟦criterion 1⟧ | 5 | 2 | 0 | 0 | 0 | 0 | 73 | 29 | 50 | 10151 | 503783 | 102930 | 0.41 | 364 | unknown | 0/5 | nothing-left |  |  | full |
| the `<name>: caught` line of a row its own `case` answered is printed and flushed before the next run starts: it can be read from the script's stdout pipe while the later run of `<command…>` with the other rows' breaks applied is still going; the case is medium, marked `process`, on a real command that waits, in `skills/tdd/scripts/tests/py/test_break_check_process.py` ⟦criterion 2⟧ | 5 | 2 | 0 | 0 | 0 | 0 | 84 | 26 | 48 | 11809 | 446212 | 95530 | 0.40 | 381 | unknown | 0/5 | nothing-left |  |  | full |
| during the halving under `<command…>`, the answer of a row in the first half is printed before a run of the second half starts ⟦criterion 2⟧ | 5 | 2 | 0 | 0 | 0 | 0 | 103 | 40 | 58 | 14912 | 569908 | 129511 | 0.53 | 425 | unknown | 0/5 | nothing-left |  |  | full |
| two rows that share one `name` and get different answers are each printed exactly once, each with its own answer ⟦passes-at-base⟧ ⟦criterion 2⟧ | 2 | 1 | 0 | 0 | 0 | 0 | 29 | 13 | 20 | 4347 | 216321 | 50091 | 0.19 | 137 | unknown | unknown | unknown |  |  | pin |
| a row its own `case` did not answer, or that names none, is run alone against the test file another row's `case` names (the part before `::`), through the command that runs a `case`: red there with its break, that file green with no break, it is `caught`, and `<command…>` never runs with that break applied. The outcome when it is green there, answered by `<command…>`, is pinned by `test_6558_a_row_whose_case_stays_green_with_its_break_is_applied_with_the_other_uncaught_rows_and_answered_by_the_command` ⟦criterion 1⟧ | 8 | 3 | 1 | 0 | 0 | 0 | 194 | 60 | 96 | 26913 | 1068189 | 188211 | 0.95 | 721 | 1/2 | 1/5 | structural-owed |  |  | full |
| a test file that is red with no break applied catches no row: a row red there with its break is left to `<command…>`, and no run of that file is made with a break applied ⟦passes-at-base⟧ ⟦criterion 1⟧ | 5 | 2 | 0 | 0 | 0 | 0 | 101 | 32 | 48 | 14828 | 527414 | 141158 | 0.55 | 405 | unknown | 0/5 | nothing-left |  |  | full |
| a test file whose run with no break applied outlives the per-run time bound (`VERI_MUTATION_PROBE_TIMEOUT`, not `VERI_BREAK_CHECK_BUDGET`) is not tried: no break is run against it and its rows go on to `<command…>`, also when that file is a whole-file `case` whose own run with no break already outlived the bound, which is then not run again ⟦added⟧ ⟦criterion 1⟧ | 2 | 1 | 0 | 0 | 0 | 0 | 60 | 16 | 26 | 8994 | 309242 | 64713 | 0.28 | 179 | unknown | unknown | unknown |  |  | pin |
| of two test files the other rows name, one red with no break applied and one green, the green one is still tried, and a row red there is `caught` ⟦criterion 1⟧ | 2 | 1 | 0 | 0 | 0 | 0 | 37 | 14 | 24 | 5384 | 266410 | 50102 | 0.21 | 153 | unknown | unknown | unknown |  |  | pin |
| a `case` that is a whole test file and was already run with no break applied for its own row is not run with no break again when that file is tried for the other rows: the first result, green, is reused, and a row red there is `caught`, a run count this criterion names ⟦criterion 1⟧ | 2 | 1 | 0 | 0 | 0 | 0 | 44 | 19 | 28 | 6713 | 336552 | 53245 | 0.23 | 163 | unknown | unknown | unknown |  |  | pin |
| a `case` that is a whole test file and was red with no break applied for its own row is not run with no break again when that file comes up for the other rows: the file is not tried and `<command…>` answers them, a run count this criterion names ⟦passes-at-base⟧ ⟦criterion 1⟧ | 2 | 1 | 0 | 0 | 0 | 0 | 33 | 12 | 22 | 4707 | 224407 | 49823 | 0.19 | 267 | unknown | unknown | unknown |  |  | pin |
| a row is not tried against the file of its own `case` when no other row names that file: with one row, naming `tests/test_one.py::test_first` and green there, `tests/test_one.py` is never run and `<command…>` answers the row ⟦passes-at-base⟧ ⟦criterion 1⟧ | 5 | 2 | 0 | 0 | 0 | 0 | 95 | 38 | 58 | 12570 | 619567 | 114391 | 0.47 | 414 | unknown | 0/5 | nothing-left |  |  | full |
| a row whose own `case` is a whole test file is not tried against that file again when another row names it too ⟦passes-at-base⟧ ⟦criterion 1⟧ | 5 | 2 | 0 | 0 | 0 | 0 | 101 | 38 | 64 | 14521 | 757779 | 151349 | 0.60 | 558 | unknown | 0/5 | nothing-left |  |  | full |
| a row whose own `case` is a test id, green there with its break, is tried against the whole file of that `case` when another row's `case` names that file, and is `caught` when red there ⟦criterion 1⟧ | 2 | 1 | 0 | 0 | 0 | 0 | 46 | 17 | 30 | 6256 | 368498 | 61583 | 0.25 | 166 | unknown | unknown | unknown |  |  | pin |
| several rows left are applied together for the run of a test file other rows name, and that run green, no row of them is run there alone and all go on to `<command…>` ⟦criterion 1⟧ | 5 | 2 | 0 | 0 | 0 | 0 | 107 | 34 | 56 | 15802 | 626010 | 148021 | 0.59 | 485 | unknown | 0/5 | nothing-left |  |  | full |
| when the run of several rows together against such a test file is not green, the rows are run there one at a time, each red alone is `caught`, and the others go on to `<command…>`; one parametrized case over a combined run that is red and one that outlives the time bound ⟦criterion 1⟧ | 2 | 1 | 0 | 0 | 0 | 0 | 60 | 22 | 36 | 8465 | 541578 | 63276 | 0.30 | 171 | unknown | unknown | unknown |  |  | pin |
| rows that change the same text are never applied together against such a test file: they are run there one at a time, and each red alone is `caught` ⟦criterion 1⟧ | 5 | 2 | 0 | 0 | 0 | 0 | 87 | 33 | 50 | 12191 | 488232 | 119312 | 0.47 | 393 | unknown | 0/5 | nothing-left |  |  | full |
| a row is run alone against such a test file and, that run giving no answer, goes on to `<command…>`, settled neither as `caught` nor as `no-answer` by it; one parametrized case over a run that outlives the time bound and a run whose tests did not load ⟦criterion 1⟧ | 5 | 2 | 0 | 0 | 0 | 0 | 79 | 32 | 50 | 11337 | 588850 | 132839 | 0.50 | 373 | unknown | 0/5 | nothing-left |  |  | full |
| a row green against the first test file other rows name is tried against the next one too, and is `caught` when red there ⟦criterion 1⟧ | 2 | 1 | 0 | 0 | 0 | 0 | 38 | 13 | 24 | 5539 | 302762 | 58163 | 0.23 | 148 | unknown | unknown | unknown |  |  | pin |
| a row `caught` against one test file is not applied in the runs against the next one ⟦criterion 1⟧ | 2 | 1 | 0 | 0 | 0 | 0 | 44 | 16 | 26 | 6397 | 349110 | 63215 | 0.26 | 157 | unknown | unknown | unknown |  |  | pin |
| the answer of a row `caught` against a test file another row names is printed before the next row's run there starts ⟦criterion 2⟧ | 2 | 1 | 0 | 0 | 0 | 0 | 52 | 19 | 34 | 7319 | 456963 | 52911 | 0.25 | 168 | unknown | unknown | unknown |  |  | pin |
| a `VERI_BREAK_CHECK_BUDGET` that is not a whole number of at least 1 makes `break-check.sh` exit 2 with one stderr line naming it, before any run; one parametrized case over `0`, `1.5` and `soon`; the name joins `TUNABLES` in `skills/tdd/scripts/veri/tunables.py` with the default `1800`, and its row joins the `## tunables` table of `skills/tdd/scripts/veri/README.md` ⟦criterion 3⟧ | 5 | 2 | 0 | 0 | 0 | 0 | 119 | 50 | 70 | 18004 | 980186 | 164215 | 0.69 | 565 | unknown | 0/5 | nothing-left |  |  | full |
| a budget of `VERI_BREAK_CHECK_BUDGET` seconds that ends during the halving stops the run under way: the answers printed before stay as they are, every row with no answer yet is printed once as `unchecked`, the exit is 2, and `git status --porcelain` is empty with every file as it was; the case is medium, marked `process`, with a budget of a few seconds, on a real git repository built with `repo_builder.new_repo` and a real command that waits, in `skills/tdd/scripts/tests/py/test_break_check_process.py` ⟦criterion 3⟧ | 10 | 3 | 2 | 0 | 0 | 0 | 223 | 65 | 118 | 31978 | 1527828 | 262017 | 1.29 | 1012 | 2/2 | 1/5 | structural-owed |  |  | full |
| once the budget is spent no further run starts: a run that ends by itself after the budget's last second keeps the answer it gave, and every row still without one is `unchecked` with no run made for it ⟦criterion 3⟧ | 10 | 4 | 0 | 0 | 0 | 0 | 235 | 84 | 132 | 33570 | 1675755 | 273628 | 1.19 | 936 | unknown | 0/5 | nothing-left |  |  | full |
| a budget that ends during the first run of `<command…>`, the one with no break applied, prints every row as `unchecked`, applies no break and exits 2 ⟦criterion 3⟧ | 5 | 2 | 0 | 0 | 0 | 0 | 115 | 34 | 60 | 15776 | 684145 | 146800 | 0.59 | 447 | unknown | 0/5 | nothing-left |  |  | full |
| a budget that ends during the run of a row's own `case` makes that row `unchecked`, never `no-answer`, and every row after it `unchecked` too; one parametrized case over the run with the break and the run without it ⟦criterion 3⟧ | 5 | 2 | 0 | 0 | 0 | 0 | 122 | 37 | 62 | 17624 | 700746 | 142226 | 0.60 | 482 | unknown | 0/5 | nothing-left |  |  | full |
| a budget that ends during the runs against a test file other rows name prints the rows not caught by then as `unchecked`, and `<command…>` never runs with a break applied; one parametrized case over the run with no break, the run of the rows together and the run of one row alone ⟦criterion 3⟧ | 5 | 2 | 0 | 0 | 0 | 0 | 129 | 35 | 60 | 18070 | 656006 | 128622 | 0.57 | 497 | unknown | 0/5 | nothing-left |  |  | full |
| with `VERI_BREAK_CHECK_BUDGET` unset the budget is 1800 seconds: with `VERI_MUTATION_PROBE_TIMEOUT` set to 4000, no run is given more than what is left of 1800 seconds. That a run which outlives a shorter `VERI_MUTATION_PROBE_TIMEOUT` still makes its row `no-answer` is pinned by `test_6558_a_row_whose_own_case_run_outlives_the_probe_timeout_is_no_answer_the_other_rows_are_still_answered_and_it_exits_2` ⟦criterion 3⟧ | 2 | 1 | 0 | 0 | 0 | 0 | 44 | 14 | 24 | 6551 | 299555 | 58184 | 0.24 | 165 | unknown | unknown | unknown |  |  | pin |
| in `skills/tdd/scripts/tests/py/unit/test_break_check.py`, `test_6558_arguments_without_the_separator_or_with_no_command_after_it_exit_2_with_the_usage_line` asserts that stderr is one line that starts `usage: break-check.sh <breaks-file> ` and ends `-- <command…>`, so that the next step may name the test files in it; no production code changes ⟦diff-checked⟧ ⟦added⟧ ⟦criterion 5⟧ | 2 | 1 | 0 | 0 | 0 | 0 | 19 | 12 | 20 | 2960 | 153501 | 24889 | 0.11 | 182 | n/a | n/a | n/a |  |  | full |
| `break-check.sh <breaks-file> <test file>… -- <command…>` tries a row that names no `case`, in a breaks file where no row names one, against the given test file: red there with its break, that file green with no break, it is `caught`, and `<command…>` never runs with that break applied; the usage line reads `usage: break-check.sh <breaks-file> [<test file>…] -- <command…>` ⟦added⟧ ⟦criterion 5⟧ | 5 | 2 | 0 | 0 | 0 | 0 | 86 | 30 | 50 | 12761 | 539276 | 125342 | 0.49 | 455 | unknown | 0/5 | nothing-left |  |  | full |
| the given test files are run only after the files other rows name: a row green with its break against the file another row's `case` names is then tried against the given test file and is `caught` when red there, every run of the named file coming before the first run of the given one, an order this criterion names ⟦added⟧ ⟦criterion 5⟧ | 2 | 1 | 0 | 0 | 0 | 0 | 43 | 13 | 24 | 5433 | 270004 | 52078 | 0.21 | 156 | unknown | unknown | unknown |  |  | pin |
| when every row left by its own `case` is `caught` against the file another row's `case` names, no given test file is run at all, a run count this criterion names ⟦added⟧ ⟦criterion 5⟧ | 2 | 1 | 0 | 0 | 0 | 0 | 42 | 16 | 28 | 5619 | 337057 | 58603 | 0.24 | 170 | unknown | unknown | unknown |  |  | pin |
| several rows still unanswered are applied together for the run of a given test file, and that run green, no row of them is run there alone and all go on to `<command…>` ⟦added⟧ ⟦criterion 5⟧ | 2 | 1 | 0 | 0 | 0 | 0 | 36 | 14 | 24 | 4992 | 274546 | 50962 | 0.20 | 163 | unknown | unknown | unknown |  |  | pin |
| when the run of several rows together against a given test file is red, the rows are run there one at a time, each red alone is `caught`, and the others go on to `<command…>` ⟦added⟧ ⟦criterion 5⟧ | 2 | 1 | 0 | 0 | 0 | 0 | 40 | 17 | 28 | 5924 | 361610 | 50709 | 0.22 | 159 | unknown | unknown | unknown |  |  | pin |
| the given test files are tried from the quickest of their runs with no break applied to the slowest: of two, the slower given first, a row the quicker one catches is never run against the slower one with its break ⟦added⟧ ⟦criterion 5⟧ | 5 | 2 | 0 | 0 | 0 | 0 | 110 | 32 | 50 | 15407 | 608538 | 179606 | 0.66 | 477 | unknown | 0/5 | nothing-left |  |  | full |
| a given test file that is red, or outlives the per-run time bound, with no break applied is not tried, and the row goes on to `<command…>`; one parametrized case over the two ⟦added⟧ ⟦criterion 5⟧ | 2 | 1 | 0 | 0 | 0 | 0 | 52 | 20 | 34 | 6987 | 494366 | 70152 | 0.29 | 177 | unknown | unknown | unknown |  |  | pin |
| a given test file that a row's `case` names too is tried once, and is not run with no break applied a second time, a run count this criterion names ⟦added⟧ ⟦criterion 5⟧ | 2 | 1 | 0 | 0 | 0 | 0 | 59 | 22 | 32 | 8222 | 413530 | 55165 | 0.26 | 173 | unknown | unknown | unknown |  |  | pin |
| when every row is answered by its own `case`, no given test file is run at all, a run count this criterion names ⟦added⟧ ⟦criterion 5⟧ | 2 | 1 | 0 | 0 | 0 | 0 | 37 | 16 | 28 | 5207 | 349854 | 50638 | 0.21 | 158 | unknown | unknown | unknown |  |  | pin |
| a budget that ends during a given test file's run with no break applied prints every row still without an answer as `unchecked`, exit 2, and starts no further run ⟦added⟧ ⟦criterion 5⟧ | 2 | 1 | 0 | 0 | 0 | 0 | 40 | 13 | 24 | 5817 | 297670 | 56763 | 0.23 | 154 | unknown | unknown | unknown |  |  | pin |
| the `break-check.sh` entries of `skills/tdd/SCRIPTS.md` and `skills/tdd/scripts/veri/README.md`, and the header comment of `skills/tdd/scripts/break-check.sh`, state what the script does now: a `case` run with no break at most once a call, the pass over the test files other rows name and when it is skipped, the test files given before `--` and their order, quickest first, each line printed as soon as its answer is known (so not in the order of the rows), `VERI_BREAK_CHECK_BUDGET` with its default and its bad values, and `unchecked` with its exit 2; no code or test changes ⟦diff-checked⟧ ⟦added⟧ ⟦criterion 4⟧ | 2 | 1 | 0 | 0 | 0 | 0 | 73 | 17 | 26 | 10906 | 293643 | 60049 | 0.29 | 273 | n/a | n/a | n/a |  |  | full |
| `skills/tdd/scripts/prompts/verify-branch.md` meets its reworded row VB17; change: the paragraph on breaks has the verifier give the script the test files `{{AFFECTED_SUITES}}` prints, before the `--`, and says what an `unchecked` row is, one the script's time budget did not reach, that it is never taken as caught, and that its behaviour is unpinned unless the verifier can name its case by reading the tests ⟦skill-edit⟧ ⟦added⟧ ⟦criterion 4⟧ | 26 | 4 | 0 | 0 | 0 | 0 | 280 | 127 | 234 | 38278 | 1917574 | 393005 | 1.56 | 82 | unknown | unknown | unknown |  |  | full |
| Leaky Scope: Move Statements into Function — `USAGE` in `skills/tdd/scripts/veri/break_check.py` is read only by `main`; behaviour stays unchanged, no test assertion changes, and a test file changes only to follow a name this refactoring moved or changed ⟦owed-refactor⟧ ⟦diff-checked⟧ ⟦added⟧ ⟦criterion 4⟧ | 2 | 0 | 0 | 0 | 0 | 0 | 62 | 16 | 24 | 8445 | 237012 | 96680 | 0.35 | 172 | unknown | unknown | unknown |  |  | full |
| fix the weak-assertion case skills/tdd/scripts/tests/py/unit/test_break_check.py::test_6558_a_row_whose_own_case_run_outlives_the_probe_timeout_is_no_answer_the_other_rows_are_still_answered_and_it_exits_2: `7 in bounds` is satisfied by the unbroken command run, so a row's own case run that ignored VERI_MUTATION_PROBE_TIMEOUT (bounded only by the budget left) would pass; edit only that case, no production code ⟦test-quality⟧ ⟦diff-checked⟧ ⟦added⟧ ⟦criterion 4⟧ | 2 | 1 | 0 | 0 | 0 | 0 | 35 | 14 | 26 | 4684 | 286622 | 46338 | 0.19 | 485 | n/a | n/a | n/a |  |  | full |
| delete the redundant cases skills/tdd/scripts/tests/py/unit/test_break_check.py::test_6558_two_rows_that_name_one_file_by_different_paths_and_change_the_same_text_are_never_applied_in_one_run, covered by kept skills/tdd/scripts/tests/py/unit/test_break_check.py::test_6558_two_rows_that_name_one_file_by_relative_and_absolute_path_and_change_the_same_text_are_never_applied_in_one_run: it asserts the same states and answers with a stricter path spelling, since `Path` already equates `./one.py` with `one.py`; delete only those cases, no production code ⟦redundant-case⟧ ⟦diff-checked⟧ ⟦added⟧ ⟦criterion 4⟧ | 2 | 1 | 0 | 0 | 0 | 0 | 40 | 19 | 34 | 5779 | 361767 | 51395 | 0.22 | 274 | n/a | n/a | n/a |  |  | full |
| fix what verify-branch rejected: UNPINNED: a budget that ends during a `<command…>` run of a single row prints that row as `unchecked`, not `no-answer` (criterion 3) ⟦passes-at-base⟧ ⟦branch-repair⟧ ⟦criterion 4⟧ | 2 | 1 | 0 | 0 | 0 | 0 | 34 | 12 | 22 | 5017 | 262910 | 60007 | 0.23 | 150 | unknown | unknown | unknown |  |  | pin |
| fix what verify-branch rejected: UNPINNED: a test file given twice before `--` is tried only once (criterion 5) ⟦passes-at-base⟧ ⟦branch-repair⟧ ⟦criterion 4⟧ | 2 | 1 | 0 | 0 | 0 | 0 | 31 | 13 | 24 | 4427 | 305741 | 66726 | 0.24 | 154 | unknown | unknown | unknown |  |  | pin |
| fix what verify-branch rejected: UNPINNED: a test file named by several rows' `case` values is tried only once against the rows left (criterion 1) ⟦passes-at-base⟧ ⟦branch-repair⟧ ⟦criterion 4⟧ | 2 | 1 | 0 | 0 | 0 | 0 | 46 | 19 | 34 | 6848 | 472104 | 56458 | 0.26 | 161 | unknown | unknown | unknown |  |  | pin |
| a row whose break does not apply (its `old` is not exactly once in `file`) and that is reached only after the budget is spent is printed as `unchecked`, not `no-answer`; the same row reached before the budget ends is still `no-answer`, as an existing case pins ⟦added⟧ ⟦criterion 3⟧ | 9 | 3 | 0 | 0 | 0 | 0 | 130 | 56 | 94 | 19233 | 909029 | 181703 | 0.74 | 472 | unknown | 0/5 | nothing-left |  |  | full |

The figure comparable across runs is turns, the same measurement on any model; dollars are not comparable, the same measurement only at the same VERI_MODEL, VERI_MODEL_DEVELOPER, VERI_MODEL_VERIFIER, VERI_MODEL_REVISE and VERI_MODEL_REVISE_GREEN.

#### By refactor pass

| step | pass | refactor | stopped | verdict | revise | wall s | $ |
| --- | ---: | ---: | --- | --- | ---: | ---: | ---: |
| a `case` that several rows name is run with no break applied once in one call of `break-check.sh`: two rows red on one shared `case` are both `caught`, and that `case` runs once on the unbroken tree, a run count this criterion names; the case is small, in `skills/tdd/scripts/tests/py/unit/test_break_check.py`, as is every later case of this plan that names no other file ⟦criterion 1⟧ | 1 | 0/5 | nothing-left | skipped | 0 | 12 | 0.07 |
| a shared `case` whose run with no break outlives the time bound is not run with no break a second time: both rows naming it, red with their breaks, are `no-answer`, exit 2 ⟦criterion 1⟧ | 1 | 0/5 | nothing-left | skipped | 0 | 16 | 0.08 |
| the `<name>: caught` line of a row its own `case` answered is printed and flushed before the next run starts: it can be read from the script's stdout pipe while the later run of `<command…>` with the other rows' breaks applied is still going; the case is medium, marked `process`, on a real command that waits, in `skills/tdd/scripts/tests/py/test_break_check_process.py` ⟦criterion 2⟧ | 1 | 0/5 | nothing-left | skipped | 0 | 14 | 0.07 |
| during the halving under `<command…>`, the answer of a row in the first half is printed before a run of the second half starts ⟦criterion 2⟧ | 1 | 0/5 | nothing-left | skipped | 0 | 19 | 0.15 |
| a row its own `case` did not answer, or that names none, is run alone against the test file another row's `case` names (the part before `::`), through the command that runs a `case`: red there with its break, that file green with no break, it is `caught`, and `<command…>` never runs with that break applied. The outcome when it is green there, answered by `<command…>`, is pinned by `test_6558_a_row_whose_case_stays_green_with_its_break_is_applied_with_the_other_uncaught_rows_and_answered_by_the_command` ⟦criterion 1⟧ | 1 | 1/5 | structural-owed | PASS | 1 | 275 | 0.49 |
| a test file that is red with no break applied catches no row: a row red there with its break is left to `<command…>`, and no run of that file is made with a break applied ⟦passes-at-base⟧ ⟦criterion 1⟧ | 1 | 0/5 | nothing-left | skipped | 0 | 18 | 0.15 |
| a row is not tried against the file of its own `case` when no other row names that file: with one row, naming `tests/test_one.py::test_first` and green there, `tests/test_one.py` is never run and `<command…>` answers the row ⟦passes-at-base⟧ ⟦criterion 1⟧ | 1 | 0/5 | nothing-left | skipped | 0 | 21 | 0.10 |
| a row whose own `case` is a whole test file is not tried against that file again when another row names it too ⟦passes-at-base⟧ ⟦criterion 1⟧ | 1 | 0/5 | nothing-left | skipped | 0 | 23 | 0.18 |
| several rows left are applied together for the run of a test file other rows name, and that run green, no row of them is run there alone and all go on to `<command…>` ⟦criterion 1⟧ | 1 | 0/5 | nothing-left | skipped | 0 | 18 | 0.12 |
| rows that change the same text are never applied together against such a test file: they are run there one at a time, and each red alone is `caught` ⟦criterion 1⟧ | 1 | 0/5 | nothing-left | skipped | 0 | 22 | 0.12 |
| a row is run alone against such a test file and, that run giving no answer, goes on to `<command…>`, settled neither as `caught` nor as `no-answer` by it; one parametrized case over a run that outlives the time bound and a run whose tests did not load ⟦criterion 1⟧ | 1 | 0/5 | nothing-left | skipped | 0 | 16 | 0.09 |
| a `VERI_BREAK_CHECK_BUDGET` that is not a whole number of at least 1 makes `break-check.sh` exit 2 with one stderr line naming it, before any run; one parametrized case over `0`, `1.5` and `soon`; the name joins `TUNABLES` in `skills/tdd/scripts/veri/tunables.py` with the default `1800`, and its row joins the `## tunables` table of `skills/tdd/scripts/veri/README.md` ⟦criterion 3⟧ | 1 | 0/5 | nothing-left | skipped | 0 | 19 | 0.10 |
| a budget of `VERI_BREAK_CHECK_BUDGET` seconds that ends during the halving stops the run under way: the answers printed before stay as they are, every row with no answer yet is printed once as `unchecked`, the exit is 2, and `git status --porcelain` is empty with every file as it was; the case is medium, marked `process`, with a budget of a few seconds, on a real git repository built with `repo_builder.new_repo` and a real command that waits, in `skills/tdd/scripts/tests/py/test_break_check_process.py` ⟦criterion 3⟧ | 1 | 1/5 | structural-owed | PASS | 2 | 413 | 0.73 |
| once the budget is spent no further run starts: a run that ends by itself after the budget's last second keeps the answer it gave, and every row still without one is `unchecked` with no run made for it ⟦criterion 3⟧ | 2 | 0/5 | nothing-left | skipped | 0 | 42 | 0.18 |
| a budget that ends during the first run of `<command…>`, the one with no break applied, prints every row as `unchecked`, applies no break and exits 2 ⟦criterion 3⟧ | 1 | 0/5 | nothing-left | skipped | 0 | 27 | 0.12 |
| a budget that ends during the run of a row's own `case` makes that row `unchecked`, never `no-answer`, and every row after it `unchecked` too; one parametrized case over the run with the break and the run without it ⟦criterion 3⟧ | 1 | 0/5 | nothing-left | skipped | 0 | 21 | 0.11 |
| a budget that ends during the runs against a test file other rows name prints the rows not caught by then as `unchecked`, and `<command…>` never runs with a break applied; one parametrized case over the run with no break, the run of the rows together and the run of one row alone ⟦criterion 3⟧ | 1 | 0/5 | nothing-left | skipped | 0 | 21 | 0.09 |
| `break-check.sh <breaks-file> <test file>… -- <command…>` tries a row that names no `case`, in a breaks file where no row names one, against the given test file: red there with its break, that file green with no break, it is `caught`, and `<command…>` never runs with that break applied; the usage line reads `usage: break-check.sh <breaks-file> [<test file>…] -- <command…>` ⟦added⟧ ⟦criterion 5⟧ | 1 | 0/5 | nothing-left | skipped | 0 | 20 | 0.10 |
| the given test files are tried from the quickest of their runs with no break applied to the slowest: of two, the slower given first, a row the quicker one catches is never run against the slower one with its break ⟦added⟧ ⟦criterion 5⟧ | 1 | 0/5 | nothing-left | skipped | 0 | 24 | 0.22 |
| a row whose break does not apply (its `old` is not exactly once in `file`) and that is reached only after the budget is spent is printed as `unchecked`, not `no-answer`; the same row reached before the budget ends is still `no-answer`, as an existing case pins ⟦added⟧ ⟦criterion 3⟧ | 1 | 0/5 | nothing-left | skipped | 0 | 33 | 0.12 |

#### Structural pass

Stopped: nothing-structural

#### Refactor totals

| step | passes | transforms | landed nothing | stopped |
| --- | ---: | ---: | ---: | --- |
| a `case` that several rows name is run with no break applied once in one call of `break-check.sh`: two rows red on one shared `case` are both `caught`, and that `case` runs once on the unbroken tree, a run count this criterion names; the case is small, in `skills/tdd/scripts/tests/py/unit/test_break_check.py`, as is every later case of this plan that names no other file ⟦criterion 1⟧ | 1 | 0 | 1 | nothing-left 1 |
| a shared `case` whose run with no break outlives the time bound is not run with no break a second time: both rows naming it, red with their breaks, are `no-answer`, exit 2 ⟦criterion 1⟧ | 1 | 0 | 1 | nothing-left 1 |
| the `<name>: caught` line of a row its own `case` answered is printed and flushed before the next run starts: it can be read from the script's stdout pipe while the later run of `<command…>` with the other rows' breaks applied is still going; the case is medium, marked `process`, on a real command that waits, in `skills/tdd/scripts/tests/py/test_break_check_process.py` ⟦criterion 2⟧ | 1 | 0 | 1 | nothing-left 1 |
| during the halving under `<command…>`, the answer of a row in the first half is printed before a run of the second half starts ⟦criterion 2⟧ | 1 | 0 | 1 | nothing-left 1 |
| a row its own `case` did not answer, or that names none, is run alone against the test file another row's `case` names (the part before `::`), through the command that runs a `case`: red there with its break, that file green with no break, it is `caught`, and `<command…>` never runs with that break applied. The outcome when it is green there, answered by `<command…>`, is pinned by `test_6558_a_row_whose_case_stays_green_with_its_break_is_applied_with_the_other_uncaught_rows_and_answered_by_the_command` ⟦criterion 1⟧ | 1 | 1 | 0 | structural-owed 1 |
| a test file that is red with no break applied catches no row: a row red there with its break is left to `<command…>`, and no run of that file is made with a break applied ⟦passes-at-base⟧ ⟦criterion 1⟧ | 1 | 0 | 1 | nothing-left 1 |
| a row is not tried against the file of its own `case` when no other row names that file: with one row, naming `tests/test_one.py::test_first` and green there, `tests/test_one.py` is never run and `<command…>` answers the row ⟦passes-at-base⟧ ⟦criterion 1⟧ | 1 | 0 | 1 | nothing-left 1 |
| a row whose own `case` is a whole test file is not tried against that file again when another row names it too ⟦passes-at-base⟧ ⟦criterion 1⟧ | 1 | 0 | 1 | nothing-left 1 |
| several rows left are applied together for the run of a test file other rows name, and that run green, no row of them is run there alone and all go on to `<command…>` ⟦criterion 1⟧ | 1 | 0 | 1 | nothing-left 1 |
| rows that change the same text are never applied together against such a test file: they are run there one at a time, and each red alone is `caught` ⟦criterion 1⟧ | 1 | 0 | 1 | nothing-left 1 |
| a row is run alone against such a test file and, that run giving no answer, goes on to `<command…>`, settled neither as `caught` nor as `no-answer` by it; one parametrized case over a run that outlives the time bound and a run whose tests did not load ⟦criterion 1⟧ | 1 | 0 | 1 | nothing-left 1 |
| a `VERI_BREAK_CHECK_BUDGET` that is not a whole number of at least 1 makes `break-check.sh` exit 2 with one stderr line naming it, before any run; one parametrized case over `0`, `1.5` and `soon`; the name joins `TUNABLES` in `skills/tdd/scripts/veri/tunables.py` with the default `1800`, and its row joins the `## tunables` table of `skills/tdd/scripts/veri/README.md` ⟦criterion 3⟧ | 1 | 0 | 1 | nothing-left 1 |
| a budget of `VERI_BREAK_CHECK_BUDGET` seconds that ends during the halving stops the run under way: the answers printed before stay as they are, every row with no answer yet is printed once as `unchecked`, the exit is 2, and `git status --porcelain` is empty with every file as it was; the case is medium, marked `process`, with a budget of a few seconds, on a real git repository built with `repo_builder.new_repo` and a real command that waits, in `skills/tdd/scripts/tests/py/test_break_check_process.py` ⟦criterion 3⟧ | 1 | 1 | 0 | structural-owed 1 |
| once the budget is spent no further run starts: a run that ends by itself after the budget's last second keeps the answer it gave, and every row still without one is `unchecked` with no run made for it ⟦criterion 3⟧ | 1 | 0 | 1 | nothing-left 1 |
| a budget that ends during the first run of `<command…>`, the one with no break applied, prints every row as `unchecked`, applies no break and exits 2 ⟦criterion 3⟧ | 1 | 0 | 1 | nothing-left 1 |
| a budget that ends during the run of a row's own `case` makes that row `unchecked`, never `no-answer`, and every row after it `unchecked` too; one parametrized case over the run with the break and the run without it ⟦criterion 3⟧ | 1 | 0 | 1 | nothing-left 1 |
| a budget that ends during the runs against a test file other rows name prints the rows not caught by then as `unchecked`, and `<command…>` never runs with a break applied; one parametrized case over the run with no break, the run of the rows together and the run of one row alone ⟦criterion 3⟧ | 1 | 0 | 1 | nothing-left 1 |
| `break-check.sh <breaks-file> <test file>… -- <command…>` tries a row that names no `case`, in a breaks file where no row names one, against the given test file: red there with its break, that file green with no break, it is `caught`, and `<command…>` never runs with that break applied; the usage line reads `usage: break-check.sh <breaks-file> [<test file>…] -- <command…>` ⟦added⟧ ⟦criterion 5⟧ | 1 | 0 | 1 | nothing-left 1 |
| the given test files are tried from the quickest of their runs with no break applied to the slowest: of two, the slower given first, a row the quicker one catches is never run against the slower one with its break ⟦added⟧ ⟦criterion 5⟧ | 1 | 0 | 1 | nothing-left 1 |
| a row whose break does not apply (its `old` is not exactly once in `file`) and that is reached only after the budget is spent is printed as `unchecked`, not `no-answer`; the same row reached before the budget ends is still `no-answer`, as an existing case pins ⟦added⟧ ⟦criterion 3⟧ | 1 | 0 | 1 | nothing-left 1 |
| issue | 21 | ? | ? | nothing-left 18, nothing-structural 1, structural-owed 2 |

#### Test-command seconds, by tier

| tier | run 1 s | run 2 s | run 3 s | run 4 s | run 5 s | run 6 s | run 7 s | run 8 s | run 9 s | run 10 s | run 11 s | run 12 s | run 13 s | run 14 s | run 15 s | run 16 s | run 17 s | run 18 s | run 19 s | run 20 s | run 21 s | run 22 s | run 23 s | run 24 s | run 25 s | run 26 s | run 27 s | run 28 s | run 29 s | run 30 s | run 31 s | run 32 s | run 33 s | run 34 s | run 35 s | run 36 s | run 37 s | run 38 s | run 39 s | run 40 s | run 41 s | run 42 s | run 43 s | run 44 s | run 45 s | run 46 s | run 47 s | run 48 s | run 49 s | run 50 s | run 51 s | run 52 s | run 53 s | run 54 s | run 55 s | run 56 s | run 57 s | run 58 s | run 59 s | run 60 s | run 61 s | run 62 s | run 63 s | run 64 s | run 65 s | run 66 s | run 67 s | run 68 s | run 69 s | run 70 s | run 71 s | run 72 s | run 73 s | run 74 s | run 75 s | run 76 s | run 77 s | run 78 s | run 79 s | run 80 s | run 81 s | run 82 s | run 83 s | run 84 s | run 85 s | run 86 s | run 87 s | run 88 s | run 89 s | run 90 s | run 91 s | run 92 s | run 93 s | run 94 s | run 95 s | run 96 s | run 97 s | run 98 s | run 99 s | run 100 s | run 101 s | run 102 s | run 103 s | run 104 s | run 105 s | run 106 s | run 107 s | run 108 s | run 109 s | run 110 s | run 111 s | run 112 s | run 113 s | run 114 s | run 115 s | run 116 s | run 117 s | run 118 s | run 119 s | run 120 s | run 121 s | run 122 s | run 123 s | run 124 s | run 125 s | run 126 s | run 127 s | run 128 s | run 129 s | run 130 s | run 131 s | run 132 s | run 133 s | run 134 s | run 135 s | run 136 s | run 137 s | run 138 s | run 139 s | run 140 s | run 141 s | run 142 s | run 143 s | run 144 s | run 145 s | run 146 s | run 147 s | run 148 s | run 149 s | run 150 s | run 151 s | run 152 s | run 153 s | run 154 s | run 155 s | run 156 s | run 157 s | run 158 s | run 159 s | run 160 s | run 161 s | run 162 s | run 163 s | run 164 s | run 165 s | run 166 s | run 167 s | run 168 s |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| fast | 52 | 43 | 48 | 89 | 0 | 47 | 76 | 0 | 46 | 70 | 0 | 47 | 84 | 0 | 46 | 74 | 0 | 45 | 50 | 47 | 46 | 72 | 0 | 44 | 78 | 0 | 45 | 47 | 84 | 0 | 44 | 46 | 77 | 0 | 44 | 71 | 0 | 43 | 68 | 0 | 44 | 46 | 45 | 73 | 0 | 44 | 74 | 0 | 44 | 44 | 45 | 43 | 45 | 45 | 77 | 0 | 47 | 45 | 42 | 72 | 0 | 44 | 76 | 0 | 47 | 73 | 0 | 44 | 44 | 44 | 74 | 0 | 46 | 75 | 0 | 42 | 46 | 55 | 59 | 54 | 64 | 58 | 52 | 59 | 59 | 59 | 58 | 44 | 90 | 0 | 51 |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |
| changed | 9 | 8 | 9 | 8 | 9 | 14 | 0 | 9 | 10 | 9 | 11 | 12 | 0 | 11 | 9 | 10 | 11 | 0 | 9 | 9 | 9 | 13 | 0 | 9 | 10 | 9 | 10 | 12 | 0 | 10 | 6 | 6 | 6 | 10 | 9 | 9 | 11 | 0 | 9 | 10 | 9 | 11 | 9 | 9 | 10 | 11 | 10 | 2 | 12 | 10 | 9 | 11 | 11 | 0 | 10 | 9 | 9 | 9 | 9 | 12 | 0 | 10 | 8 | 9 | 10 | 11 | 0 | 9 | 9 | 10 | 11 | 0 | 9 | 9 | 9 | 9 | 9 | 22 | 22 | 0 | 13 | 12 | 10 | 14 | 0 | 10 | 6 | 6 | 10 | 6 | 10 | 10 | 9 | 10 | 15 | 11 | 9 | 9 | 11 | 10 | 9 | 8 | 10 | 14 | 0 | 9 | 11 | 10 | 15 | 0 | 10 | 11 | 9 | 14 | 0 | 9 | 10 | 21 | 9 | 10 | 10 | 15 | 10 | 8 | 9 | 12 | 10 | 10 | 10 | 10 | 15 | 0 | 10 | 8 | 12 | 9 | 26 | 34 | 8 | 9 | 41 | 9 | 45 | 6 | 8 | 42 | 8 | 6 | 40 | 8 | 7 | 8 | 10 | 44 | 9 | 41 | 9 | 11 | 9 | 9 | 9 | 10 | 14 | 0 | 3 | 14 | 38 | 7 |
| target | 3 | 2 | 3 | 3 | 3 | 2 | 3 | 2 | 2 | 3 | 2 | 3 | 2 | 3 | 3 | 2 | 2 | 3 | 2 | 2 | 3 | 3 | 0 | 2 | 5 | 2 | 2 | 2 | 3 | 0 | 2 | 3 | 3 | 2 | 3 | 3 | 3 | 2 | 2 | 3 | 2 | 3 | 2 | 3 | 2 | 3 | 2 |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |

#### Stages

| stage | runs | ok | failed | no answer | nothing | unended | wall s |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| preflight | 4 | 4 | 0 | 0 | 0 | 0 | 382 |
| baseline | 4 | 4 | 0 | 0 | 0 | 0 | 263 |
| plan | 1 | 1 | 0 | 0 | 0 | 0 | 127 |
| push | 75 | 75 | 0 | 0 | 0 | 0 | 158 |
| draft-pr | 1 | 1 | 0 | 0 | 0 | 0 | 2 |
| rebase | 23 | 2 | 1 | 9 | 11 | 0 | 65 |
| refactor-loop | 20 | 20 | 0 | 0 | 0 | 0 | 2110 |
| structural | 2 | 2 | 0 | 0 | 0 | 0 | 1200 |
| branch-checks | 8 | 8 | 0 | 0 | 0 | 0 | 961 |

#### Total

| run | turns | input | output | cache read | cache creation | $ |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| total | 1711 | 2706 | 786339 | 44959045 | 6786733 | 41.33 (estimate) |

Not counted: the CI wait after readying and `pr-finish.sh`, which run after this report is committed.

Green rejects by route: none

#### Launch cost, by role

| role | model | leaves | first-turn cache creation | first-turn cache read | first-turn input |
| --- | --- | ---: | ---: | ---: | ---: |
| developer | claude-sonnet-5-6 | 119 | 1282918 | 773721 | 238 |
| verifier | claude-sonnet-5-6 | 92 | 1048161 | 639821 | 184 |
| developer | claude-opus-5-6 | 3 | 43498 | 6145 | 6 |
| grader | claude-sonnet-5-5 | 4 | 10741 | 8059 | 8 |
| author | claude-sonnet-5-6 | 1 | 7655 | 5078 | 2 |

Gradings: 2, PASS 1, REJECT 1, cost $0.05, efforts default
