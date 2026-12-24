### 📊 Metrics — issue 6105

Wall time for the issue: 921 s, from the last `resume`, or the first event of the log when there is none, to the mark that ended the run.
Seconds the machine was not running inside that span: 1 s, excluded from it.
Steps done: 31 of 31 planned.
Outcome: the run landed — its draft PR is https://github.com/ztrange/veri/pull/6192.
Lane: ready-for-agent
Cost is every leaf of the run, and the conductor own spending.
Conductor own spending: $16.10 over 212 turns, in 5 sessions, on opus (estimate).
The Conductor own spending figure is estimated: the output tokens of a session without a result record are not yet known.
Conductor context: first turn 21945 tokens, largest 48425 tokens
Conductor context: first turn 21945 tokens, largest 152933 tokens
Conductor context: first turn 21945 tokens, largest 341321 tokens
Conductor context: first turn 21945 tokens, largest 233282 tokens
Conductor context: first turn 21948 tokens, largest 80598 tokens
The per-turn dollars are estimated: each turn's non-output usage priced, plus a share of the result record's remaining cost.

#### Conductor per turn

| turn | dollars | context |
| --- | ---: | ---: |
| 1 | $0.31 | 21945 |
| 2 | $-0.05 | 26334 |
| 3 | $-0.07 | 29664 |
| 4 | $0.35 | 46867 |
| 5 | $-0.10 | 48425 |
| 6 | $-0.28 | 21945 |
| 7 | $-0.14 | 26615 |
| 8 | $-0.19 | 29347 |
| 9 | $0.03 | 39251 |
| 10 | $0.08 | 50551 |
| 11 | $0.77 | 84223 |
| 12 | $0.44 | 105036 |
| 13 | $0.52 | 127507 |
| 14 | $0.18 | 137527 |
| 15 | $0.11 | 145006 |
| 16 | $0.04 | 149366 |
| 17 | $-0.02 | 151641 |
| 18 | $-0.05 | 152933 |
| 19 | $-0.33 | 21945 |
| 20 | $-0.17 | 27186 |
| 21 | $-0.24 | 30240 |
| 22 | $-0.01 | 40220 |
| 23 | $0.38 | 63158 |
| 24 | $0.43 | 86358 |
| 25 | $0.28 | 103666 |
| 26 | $0.26 | 119299 |
| 27 | $-0.02 | 124741 |
| 28 | $-0.05 | 128977 |
| 29 | $-0.10 | 131100 |
| 30 | $-0.13 | 132444 |
| 31 | $-0.10 | 134775 |
| 32 | $-0.11 | 136488 |
| 33 | $-0.02 | 140992 |
| 34 | $-0.07 | 143586 |
| 35 | $-0.13 | 144265 |
| 36 | $0.26 | 157968 |
| 37 | $0.27 | 171204 |
| 38 | $0.08 | 177241 |
| 39 | $0.04 | 181925 |
| 40 | $0.17 | 190738 |
| 41 | $-0.03 | 192369 |
| 42 | $0.04 | 196045 |
| 43 | $0.17 | 203989 |
| 44 | $0.07 | 208165 |
| 45 | $0.02 | 210707 |
| 46 | $0.04 | 213573 |
| 47 | $0.00 | 215046 |
| 48 | $-0.02 | 215899 |
| 49 | $-0.01 | 216897 |
| 50 | $0.06 | 219963 |
| 51 | $0.05 | 222734 |
| 52 | $0.09 | 226874 |
| 53 | $0.06 | 229582 |
| 54 | $0.03 | 231346 |
| 55 | $0.59 | 251319 |
| 56 | $0.19 | 257258 |
| 57 | $0.05 | 258333 |
| 58 | $0.09 | 260483 |
| 59 | $0.07 | 261955 |
| 60 | $0.08 | 263645 |
| 61 | $0.07 | 264963 |
| 62 | $0.13 | 267995 |
| 63 | $0.15 | 271968 |
| 64 | $0.10 | 273716 |
| 65 | $0.12 | 276212 |
| 66 | $0.09 | 277514 |
| 67 | $0.09 | 278646 |
| 68 | $0.08 | 279592 |
| 69 | $0.13 | 281845 |
| 70 | $0.12 | 284064 |
| 71 | $0.22 | 289290 |
| 72 | $0.15 | 291918 |
| 73 | $0.13 | 293692 |
| 74 | $0.12 | 295081 |
| 75 | $0.14 | 297241 |
| 76 | $0.10 | 297935 |
| 77 | $0.13 | 299578 |
| 78 | $0.16 | 301913 |
| 79 | $0.11 | 302768 |
| 80 | $0.18 | 305621 |
| 81 | $0.12 | 306309 |
| 82 | $0.17 | 309022 |
| 83 | $0.13 | 309754 |
| 84 | $0.18 | 312622 |
| 85 | $0.15 | 314113 |
| 86 | $0.28 | 319693 |
| 87 | $0.20 | 322655 |
| 88 | $0.15 | 323604 |
| 89 | $0.15 | 324537 |
| 90 | $0.15 | 325272 |
| 91 | $0.16 | 326560 |
| 92 | $0.46 | 337902 |
| 93 | $0.22 | 340458 |
| 94 | $0.18 | 341321 |
| 95 | $0.24 | 21945 |
| 96 | $-0.08 | 27905 |
| 97 | $0.00 | 36113 |
| 98 | $0.14 | 48344 |
| 99 | $-0.13 | 51094 |
| 100 | $0.01 | 58375 |
| 101 | $-0.06 | 63063 |
| 102 | $-0.10 | 66196 |
| 103 | $0.06 | 74362 |
| 104 | $0.02 | 80761 |
| 105 | $0.23 | 94033 |
| 106 | $0.15 | 104028 |
| 107 | $0.02 | 109109 |
| 108 | $0.03 | 113913 |
| 109 | $0.46 | 133305 |
| 110 | $0.03 | 137226 |
| 111 | $0.02 | 140432 |
| 112 | $-0.03 | 142095 |
| 113 | $-0.03 | 143312 |
| 114 | $0.17 | 151405 |
| 115 | $0.02 | 154186 |
| 116 | $0.01 | 156274 |
| 117 | $0.06 | 159968 |
| 118 | $0.12 | 165662 |
| 119 | $0.06 | 168967 |
| 120 | $0.13 | 174238 |
| 121 | $0.02 | 175603 |
| 122 | $0.05 | 178259 |
| 123 | $0.36 | 190957 |
| 124 | $0.27 | 199729 |
| 125 | $0.12 | 203414 |
| 126 | $0.05 | 204375 |
| 127 | $0.07 | 206215 |
| 128 | $0.05 | 207101 |
| 129 | $0.08 | 208818 |
| 130 | $0.17 | 213513 |
| 131 | $0.17 | 218143 |
| 132 | $0.10 | 220300 |
| 133 | $0.41 | 232217 |
| 134 | $0.09 | 233282 |
| 135 | $0.52 | 21948 |
| 136 | $0.19 | 27075 |
| 137 | $0.09 | 28627 |
| 138 | $0.65 | 48772 |
| 139 | $0.28 | 55757 |
| 140 | $0.15 | 58110 |
| 141 | $0.13 | 59525 |
| 142 | $0.28 | 65893 |
| 143 | $0.17 | 68281 |
| 144 | $0.34 | 76363 |
| 145 | $0.24 | 80598 |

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
| between | 87 | 8.09 |
| untimed | 67 | 0.00 |
| preflight | 2 | -0.31 |
| plan | 11 | 3.50 |
| refactor-loop | 32 | 3.52 |
| develop-green | 2 | 0.08 |
| develop-red | 2 | 0.16 |
| verify-red | 2 | 0.13 |
| develop-refactor | 2 | 0.24 |
| verify-green | 1 | 0.16 |
| verify-transform | 2 | 0.49 |
| develop-cover | 2 | 0.05 |

Models requested: VERI_MODEL unset, VERI_MODEL_DEVELOPER unset, VERI_MODEL_VERIFIER unset, VERI_MODEL_REVISE unset, VERI_MODEL_REVISE_GREEN unset, VERI_EFFORT_VERIFIER unset; models that answered: claude-opus-5-6, claude-sonnet-5-5, claude-sonnet-5-6.

#### By phase

| phase | attempts | PASS | REJECT | kills | wall s | API s | turns | input | output | cache read | cache creation | $ |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| contradiction | 5 | 0 | 0 | 0 | 29 | 20 | 5 | 10 | 2853 | 5960 | 26726 | 0.10 |
| plan | 5 | 3 | 2 | 0 | 253 | 216 | 41 | 48 | 33208 | 1053262 | 348240 | 1.31 |
| diff | 8 | 4 | 0 | 0 | 748 | 148 | 61 | 100 | 23022 | 1156337 | 213570 | 0.88 |
| red | 55 | 24 | 0 | 0 | 3206 | 1340 | 495 | 754 | 211544 | 10763872 | 1969311 | 9.00 |
| green | 52 | 25 | 1 | 0 | 4034 | 1304 | 431 | 708 | 200290 | 9627070 | 1586482 | 7.08 |
| refactor | 36 | 3 | 4 | 0 | 1444 | 801 | 233 | 326 | 123647 | 4124387 | 1532154 | 5.87 |
| cover | 28 | 0 | 0 | 0 | 703 | 322 | 163 | 304 | 50983 | 3093118 | 627053 | 2.39 |
| structural | 28 | 0 | 0 | 0 | 690 | 412 | 197 | 330 | 66711 | 3831427 | 780746 | 3.00 |
| exhausted | 1 | 0 | 0 | 0 | 11 | 8 | 3 | 4 | 993 | 21084 | 25152 | 0.15 |
| pin | 2 | 2 | 0 | 0 | 29 | 19 | 8 | 12 | 2952 | 87590 | 52705 | 0.17 |
| prose | 11 | 0 | 0 | 0 | 193 | 172 | 12 | 24 | 28314 | 75967 | 213662 | 0.82 |
| skill-edit | 4 | 0 | 0 | 0 | 190 | 73 | 27 | 46 | 10697 | 879734 | 164053 | 0.61 |
| trace-rows | 4 | 0 | 0 | 0 | 107 | 98 | 28 | 44 | 14103 | 565495 | 151946 | 0.58 |
| predicate | 30 | 0 | 0 | 0 | 338 | 270 | 117 | 226 | 39100 | 1700661 | 458253 | 1.71 |
| transform | 11 | 10 | 1 | 0 | 914 | 230 | 87 | 152 | 35473 | 1441822 | 247020 | 1.12 |
| test-quality | 1 | 0 | 0 | 0 | 27 | 26 | 7 | 6 | 4143 | 52568 | 66979 | 0.21 |
| branch | 4 | 2 | 2 | 0 | 770 | 213 | 63 | 70 | 32924 | 1677797 | 344437 | 1.36 |

#### REJECT outcomes

| phase | REJECT | caught | flipped | overturned | unresolved | pending | untracked |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| plan | 2 | 2 | 0 | 0 | 0 | 0 | 0 |
| green | 1 | 1 | 0 | 0 | 0 | 0 | 0 |
| refactor | 4 | 4 | 0 | 0 | 0 | 0 | 0 |
| transform | 1 | 1 | 0 | 0 | 0 | 0 | 0 |
| branch | 2 | 2 | 0 | 0 | 0 | 0 | 0 |

#### By model

| role | model | attempts | PASS | REJECT | kills | wall s | API s | turns | input | output | cache read | cache creation | $ |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| verifier | claude-sonnet-5-6 | 87 | 73 | 10 | 0 | 6276 | 2032 | 688 | 1056 | 313355 | 13869470 | 2935493 | 11.86 |
| developer | claude-sonnet-5-6 | 164 | 0 | 0 | 0 | 6306 | 2961 | 1113 | 1850 | 468004 | 22605968 | 4900932 | 19.35 |
| developer | claude-opus-5-6 | 14 | 0 | 0 | 0 | 692 | 414 | 133 | 178 | 57734 | 2721052 | 567623 | 3.62 |

#### Revise-green, by model

| model | leaves | PASS | REJECT |
| --- | ---: | ---: | ---: |
| claude-sonnet-5-6 | 1 | 1 | 0 |

#### Rework and waste, by phase

| phase | rework wall s | rework $ | waste wall s | waste $ |
| --- | ---: | ---: | ---: | ---: |
| contradiction | 0 | 0.00 | 0 | 0.00 |
| plan | 0 | 0.00 | 0 | 0.00 |
| diff | 0 | 0.00 | 0 | 0.00 |
| red | 0 | 0.00 | 0 | 0.00 |
| green | 544 | 1.06 | 0 | 0.00 |
| refactor | 1380 | 3.01 | 0 | 0.00 |
| cover | 0 | 0.00 | 0 | 0.00 |
| structural | 0 | 0.00 | 0 | 0.00 |
| exhausted | 0 | 0.00 | 0 | 0.00 |
| pin | 0 | 0.00 | 0 | 0.00 |
| prose | 0 | 0.00 | 0 | 0.00 |
| skill-edit | 0 | 0.00 | 0 | 0.00 |
| trace-rows | 0 | 0.00 | 0 | 0.00 |
| predicate | 0 | 0.00 | 0 | 0.00 |
| transform | 914 | 1.12 | 0 | 0.00 |
| test-quality | 0 | 0.00 | 0 | 0.00 |
| branch | 0 | 0.00 | 0 | 0.00 |

#### By step

| step | attempts | PASS | REJECT | kills | retries | no-verdict | API s | turns | input | output | cache read | cache creation | $ | wall s | revise | refactor | stopped | crossed at | split | kind |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | --- | --- | --- | --- | --- | --- | --- |
| The case `test_6104_the_first_of_two_redundant_findings_with_a_kept_case_stops_it_for_one_removal_step_with_the_budget_0` in `skills/tdd/scripts/tests/py/unit/test_pr_checks.py` records two `redundant` findings of which only the first, on `test_two`, qualifies, the second being on `test_added`, which the branch base does not define, so that it pins nothing about a second qualifying finding; in this step only that case's body changes, its name and its expected last line stay, and no production code changes ⟦diff-checked⟧ ⟦criterion 1⟧ | 2 | 1 | 0 | 0 | 0 | 0 | 24 | 12 | 20 | 3677 | 162367 | 30640 | 0.13 | 279 | n/a | n/a | n/a |  |  | full |
| `pr-checks.sh`'s removal-step stop names every qualifying `redundant` finding in recorded order, its last line `stopped at test-quality .tdd/issue-<n>-test-quality owes a removal step for <file>::<case> | <file>::<case> | <file>::<case>`, the cases joined by ` | `, passing over an unqualified finding recorded before or between them; two of the three qualifying ones are the instances `test_x[1]` and `test_x[2]` of one parametrized test, both kept by its instance `test_x[3]` (one small case in `skills/tdd/scripts/tests/py/unit/test_pr_checks.py`) ⟦criterion 1⟧ | 21 | 3 | 3 | 0 | 0 | 0 | 378 | 143 | 228 | 59259 | 2399528 | 509403 | 2.49 | 1249 | 3/2 | 4/5 | nothing-structural |  |  | full |
| With six qualifying `redundant` findings recorded, `pr-checks.sh`'s removal-step stop names the first five in recorded order and not the sixth, five being a constant and no knob (one small case in `skills/tdd/scripts/tests/py/unit/test_pr_checks.py`) ⟦criterion 1⟧ | 5 | 2 | 0 | 0 | 0 | 0 | 70 | 26 | 48 | 10922 | 467118 | 112402 | 0.44 | 340 | unknown | 0/5 | nothing-left |  |  | full |
| `pr-checks.sh`'s removal-step stop leaves out a qualifying `redundant` finding that would put a kept case among the named ones, whether its own kept case is already named or its case is the kept case of one already named (one small parametrized case, one row for each direction, in `skills/tdd/scripts/tests/py/unit/test_pr_checks.py`) ⟦criterion 1⟧ | 5 | 2 | 0 | 0 | 0 | 0 | 93 | 34 | 62 | 14404 | 671111 | 130485 | 0.54 | 378 | unknown | 0/5 | nothing-left |  |  | full |
| `pr-checks.sh`'s removal-step stop, in deciding whether a kept case is among the named ones, takes a parametrized test named whole, `test_x`, and one of its instances, `test_x[1]`, as the same case, so the later of two such findings is left out (one small case in `skills/tdd/scripts/tests/py/unit/test_pr_checks.py`) ⟦criterion 1⟧ | 5 | 2 | 0 | 0 | 0 | 0 | 103 | 34 | 64 | 15845 | 653242 | 120808 | 0.53 | 431 | unknown | 0/5 | nothing-left |  |  | full |
| `pr-checks.sh`'s removal-step stop names a case once when two qualifying `redundant` findings, with different kept cases, are recorded for it (one small case in `skills/tdd/scripts/tests/py/unit/test_pr_checks.py`) ⟦criterion 1⟧ | 5 | 2 | 0 | 0 | 0 | 0 | 69 | 31 | 56 | 10730 | 556571 | 110847 | 0.44 | 345 | unknown | 0/5 | nothing-left |  |  | full |
| The `pr-checks.sh` entry in `skills/tdd/SCRIPTS.md` says the removal-step stop names every qualifying `redundant` finding in recorded order, up to five, joined by ` | `, and which it leaves out: one whose naming would put a kept case among the named ones (a parametrized test and its instance counting as one case) and a case already named ⟦diff-checked⟧ ⟦criterion 1⟧ | 2 | 1 | 0 | 0 | 0 | 0 | 39 | 15 | 26 | 6067 | 306135 | 54664 | 0.23 | 334 | n/a | n/a | n/a |  |  | full |
| On a step `delete the redundant cases <file>::<case>, covered by kept <file>::<kept case>: <why>; <file>::<case>, covered by kept <file>::<kept case>: <why>; delete only those cases, no production code` marked `⟦redundant-case⟧ ⟦diff-checked⟧`, its two cases in two files and the leaf's report holding one `REMOVED:` line per case, `diff-step.sh` runs `mutation-parity.sh` once per row, each time on a table of that row alone and with both files as the step base holds them, and with both rows proven goes on to the blind `diff` verifier, its `--step` text naming both cases, and ticks the step with both deletions kept (one medium case over a real git repository, the leaf, the verifier and `mutation-parity.sh` faked, in `skills/tdd/scripts/tests/py/test_diff_step_redundant_process.py`) ⟦criterion 2⟧ | 5 | 2 | 0 | 0 | 0 | 0 | 155 | 48 | 74 | 25373 | 1087812 | 184110 | 0.82 | 516 | unknown | 0/5 | nothing-left |  |  | full |
| On a `⟦redundant-case⟧` step naming two cases of one file, one row proven and the other unproven, `diff-step.sh` keeps the leaf's commit and the proven deletion, puts the unproven case back with its text as the step base holds it, in a `test:` commit of its own, and goes on to the blind `diff` verifier (one medium case over a real git repository, parametrized over the unproven row: `mutation-parity.sh` exit 1, its exit 2, and no `REMOVED:` line for that case, in `skills/tdd/scripts/tests/py/test_diff_step_redundant_process.py`) ⟦criterion 2⟧ | 12 | 3 | 1 | 0 | 0 | 0 | 287 | 88 | 140 | 45516 | 1859416 | 390673 | 1.70 | 1089 | 1/2 | 1/5 | structural-owed |  |  | full |
| When a `⟦redundant-case⟧` step has one proven and one unproven case in one file, the proven case stays deleted whatever its form: an `async def`, a method of a test class that keeps other cases, and the only method of a test class, that class then staying deleted with it (one medium case over a real git repository, parametrized over the three forms, in `skills/tdd/scripts/tests/py/test_diff_step_redundant_process.py`) ⟦added⟧ ⟦criterion 2⟧ | 10 | 4 | 0 | 0 | 0 | 0 | 208 | 84 | 140 | 31673 | 1876475 | 326199 | 1.32 | 963 | unknown | 0/5 | structural-owed |  |  | full |
| When a `⟦redundant-case⟧` step has one proven and two unproven cases in one file, `diff-step.sh` puts each unproven case back in a `test:` commit of its own, two commits after the leaf's (one medium case over a real git repository in `skills/tdd/scripts/tests/py/test_diff_step_redundant_process.py`) ⟦added⟧ ⟦criterion 2⟧ | 10 | 3 | 0 | 0 | 0 | 0 | 219 | 83 | 118 | 35526 | 1516884 | 325953 | 1.32 | 803 | unknown | 2/5 | structural-owed |  |  | full |
| On a `⟦redundant-case⟧` step naming two instances of one parametrized test, `test_x[1]` proven and `test_x[2]` unproven, both kept by `test_x[3]` and both parameter values removed by the leaf's commit, `diff-step.sh` puts back `test_x[2]` alone: the test then collects `test_x[2]` and `test_x[3]`, its other text as the step base holds it, `test_x[1]` stays deleted, and the step goes on to the blind `diff` verifier; neither the whole test's restoring nor its still being defined in the tree stands in for the instance (one medium case over a real git repository in `skills/tdd/scripts/tests/py/test_diff_step_redundant_process.py`) ⟦criterion 2⟧ | 7 | 2 | 0 | 0 | 0 | 0 | 174 | 61 | 82 | 27958 | 1096419 | 244193 | 1.00 | 591 | unknown | 0/5 | structural-owed |  |  | full |
| When a `⟦redundant-case⟧` step names a proven parametrized instance in one file and an unproven case in another, `diff-step.sh` keeps the instance deleted in its own file and puts the unproven case back in the other, and goes on to the verifier (one medium case over a real git repository in `skills/tdd/scripts/tests/py/test_diff_step_redundant_process.py`) ⟦added⟧ ⟦criterion 2⟧ | 7 | 2 | 0 | 0 | 0 | 0 | 117 | 57 | 92 | 18378 | 1224777 | 230291 | 0.88 | 518 | unknown | 0/5 | structural-owed |  |  | full |
| When the proven one of two instances of one parametrized test takes its id from an `ids=` list, a `pytest.param(…, id=…)`, a tuple of values or a negative number in the decorator's own value list, `diff-step.sh` keeps that instance deleted, with its `ids=` entry when it has one, and puts back the unproven instance alone (one medium case over a real git repository, parametrized over the four forms, in `skills/tdd/scripts/tests/py/test_diff_step_redundant_process.py`) ⟦added⟧ ⟦criterion 2⟧ | 5 | 2 | 0 | 0 | 0 | 0 | 128 | 44 | 62 | 20556 | 956904 | 214330 | 0.84 | 564 | unknown | 0/5 | nothing-left |  |  | full |
| When a proven parametrized instance of a `⟦redundant-case⟧` step shares its file with an unproven case and its value cannot be singled out in the test's decorator (the value list is a name, or `parametrize` decorators are stacked), `diff-step.sh` takes that instance as unproven too and puts it back as the step base holds it, another proven case of the step staying deleted, and goes on to the verifier with no bail (one medium case over a real git repository, parametrized over the two forms, in `skills/tdd/scripts/tests/py/test_diff_step_redundant_process.py`) ⟦added⟧ ⟦criterion 2⟧ | 5 | 2 | 0 | 0 | 0 | 0 | 198 | 55 | 78 | 31961 | 1340439 | 220834 | 1.01 | 654 | unknown | 0/5 | structural-owed |  |  | full |
| The rule that a proven parametrized instance whose value cannot be singled out is taken as unproven and put back, with no bail, holds for every other form too, since `diff-step.sh` cuts an entry only when exactly one entry of one literal value list on the test itself gives the instance's id: `ids=` a name or a function, `parametrize` on the class, a `pytest.param` with no `id=`, a value that is no literal (`value0`), and two equal values whose ids pytest numbers (one medium case over a real git repository, parametrized over the five forms, in `skills/tdd/scripts/tests/py/test_diff_step_redundant_process.py`) ⟦added⟧ ⟦criterion 2⟧ | 10 | 4 | 0 | 0 | 0 | 0 | 288 | 89 | 138 | 45640 | 2136415 | 408732 | 1.69 | 1141 | unknown | 0/5 | structural-owed |  |  | full |
| When two unproven instances of one parametrized test, whose values cannot be singled out (`parametrize` on the class, or a value list given as a name), share a `⟦redundant-case⟧` step with a proven case, `diff-step.sh` puts both back as the step base holds them and goes on to the verifier with the proven deletion kept and no bail (one medium case over a real git repository, parametrized over the two forms, in `skills/tdd/scripts/tests/py/test_diff_step_redundant_process.py`) ⟦added⟧ ⟦criterion 2⟧ | 6 | 2 | 0 | 0 | 0 | 0 | 150 | 50 | 76 | 22939 | 1155850 | 261252 | 1.16 | 461 | 1/2 | 0/5 | structural-owed |  |  | full |
| When two entries of a parametrized test's value list both match the id of a proven instance, such as the name `x` and the string `"x"`, `diff-step.sh` cuts neither and puts the instance back, so an instance no step names is never deleted, another proven case of the step staying deleted (one medium case over a real git repository in `skills/tdd/scripts/tests/py/test_diff_step_redundant_process.py`) ⟦added⟧ ⟦criterion 2⟧ | 6 | 2 | 0 | 0 | 0 | 0 | 165 | 55 | 78 | 24718 | 1145821 | 242302 | 1.21 | 345 | 1/2 | 0/5 | structural-owed |  |  | full |
| On a `⟦redundant-case⟧` step with one proven and one unproven row, `diff-step.sh` hands the blind `diff` verifier a `--step` text that names the proven case with its kept case and why, and not the restored one, so the restored case is not judged a missing deletion; the ledger's step line stays as it is (one medium case over a real git repository in `skills/tdd/scripts/tests/py/test_diff_step_redundant_process.py`) ⟦criterion 2⟧ | 5 | 2 | 0 | 0 | 0 | 0 | 151 | 64 | 80 | 24801 | 1298390 | 235134 | 0.97 | 697 | unknown | 0/5 | nothing-left |  |  | full |
| When the leaf also deleted a helper of the file that the unproven case of a `⟦redundant-case⟧` step uses, `diff-step.sh` puts that helper back with the case, the proven case of the same file staying deleted (one medium case over a real git repository in `skills/tdd/scripts/tests/py/test_diff_step_redundant_process.py`) ⟦criterion 2⟧ | 2 | 1 | 0 | 0 | 0 | 0 | 39 | 14 | 20 | 6009 | 320713 | 91762 | 0.32 | unknown | unknown | unknown | unknown |  |  | pin |
| When a `⟦redundant-case⟧` step has one proven and one unproven case in one file and the leaf also deleted a helper of that file that only the proven case uses, `diff-step.sh` puts back the unproven case and leaves that helper deleted (one medium case over a real git repository in `skills/tdd/scripts/tests/py/test_diff_step_redundant_process.py`) ⟦criterion 2⟧ | 12 | 4 | 1 | 0 | 0 | 0 | 317 | 81 | 122 | 48157 | 1544007 | 484172 | 2.00 | 1549 | 1/2 | 0/5 | structural-owed |  |  | full |
| When an unproven case of a `⟦redundant-case⟧` step is still in the tree, the leaf never having deleted it, `diff-step.sh` makes no commit for it and goes on to the verifier with the proven deletion kept, with no bail (one medium case over a real git repository in `skills/tdd/scripts/tests/py/test_diff_step_redundant_process.py`) ⟦criterion 2⟧ | 2 | 1 | 0 | 0 | 0 | 0 | 50 | 18 | 28 | 8175 | 495524 | 89311 | 0.35 | unknown | unknown | unknown | unknown |  |  | pin |
| The `diff-step.sh` entry in `skills/tdd/SCRIPTS.md` states the removal step's path for several cases: the range check over the files of all the named cases, one `REMOVED:` line and one `mutation-parity.sh` run per case with those files as the step base holds them, each unproven case restored in a commit of its own (with a helper it uses, and with no commit when it was never deleted), the verifier's `--step` text naming the proven cases only, and the reset with a tick when no row is proven or the verifier rejects ⟦diff-checked⟧ ⟦criterion 2⟧ | 2 | 1 | 0 | 0 | 0 | 0 | 54 | 17 | 30 | 8527 | 444433 | 83470 | 0.34 | 351 | n/a | n/a | n/a |  |  | full |
| When a parametrized instance of a `⟦redundant-case⟧` step shares its file with an unproven case and its test passes the value list by keyword, `pytest.mark.parametrize("x", argvalues=[1, 2])`, `diff-step.sh` takes the instance as one whose value cannot be singled out: it puts it back as the step base holds it, keeps another proven case of the step deleted and goes on to the verifier with exit 0, where `value_lists` in `skills/tdd/scripts/veri/diff_step.py` now raises an IndexError (one medium case over a real git repository in `skills/tdd/scripts/tests/py/test_diff_step_redundant_process.py`) ⟦added⟧ ⟦criterion 2⟧ | 7 | 2 | 0 | 0 | 0 | 0 | 208 | 70 | 98 | 27631 | 1612870 | 304285 | 1.68 | 397 | 2/2 | 0/5 | nothing-left |  |  | full |
| `skills/tdd/DIFF-CHECKED.md` carries its Requirements rows CY140, CY142 and DC7 as this issue rewords them and the new DC row; change: the removal step paragraph says a step naming several cases takes one commit and one REMOVED: line per case, that diff-step.sh proves each row alone with mutation-parity.sh on the tree before the deletions, restores each unproven case in a commit of its own while the proven ones stay deleted, goes on to the blind verifier when at least one is proven, and with none proven or on a REJECT resets to the step base and ticks with nothing deleted, with no revise and no bail ⟦skill-edit⟧ ⟦criterion 3⟧ | 78 | 10 | 1 | 0 | 0 | 0 | 961 | 430 | 788 | 147386 | 7557737 | 1678474 | 6.43 | 205 | unknown | unknown | unknown |  |  | full |
| delete the redundant case skills/tdd/scripts/tests/py/unit/test_pr_checks.py::test_6104_a_redundant_finding_on_a_parametrized_case_id_stops_it_for_a_removal_step, covered by kept skills/tdd/scripts/tests/py/unit/test_pr_checks.py::test_6105_every_qualifying_redundant_finding_is_named_in_recorded_order_in_the_removal_step_stop: it already asserts exit 1 and a removal step naming the parametrized ids test_x[2] and test_x[1]; delete only that case, no production code ⟦redundant-case⟧ ⟦diff-checked⟧ ⟦added⟧ ⟦criterion 3⟧ | 2 | 1 | 0 | 0 | 0 | 0 | 31 | 17 | 24 | 4751 | 243402 | 44796 | 0.18 | 400 | n/a | n/a | n/a |  |  | full |
| fix the CI failure: `skills/tdd/scripts/tests/py/test_diff_step_redundant_process.py` — FAILED `test_6105_a_removal_step_keeps_the_proven_deletion_and_restores_the_unproven_case_in_a_test_commit[parity-exit-1]` and 29 other `test_6105_` cases of that file, `git commit -m test: restore an unproven redundant case -- tests/test_calc.py exit 128`, `fatal: empty ident name`, `assert 128 == 0`: the scratch repository `removal_repo` builds has no `user.name` and `user.email` of its own, so the commit `diff-step.sh` makes in it fails on a machine with no global git identity; the same 30 cases fail here with `HOME` set to a directory whose `.gitconfig` holds only `[user] useConfigOnly = true`, and pass once that repository sets its own identity, as `skills/tdd/scripts/tests/py/test_diff_step_process.py` does; no production code changes ⟦ci-repair⟧ ⟦criterion 3⟧ | 4 | 1 | 0 | 0 | 0 | 0 | 62 | 23 | 38 | 10277 | 412075 | 142823 | 0.50 | 1017 | unknown | 0/5 | nothing-left |  |  | full |
| fix what verify-branch rejected: UNPINNED: a redundant finding whose own deleted case contains, or is contained by, its kept case (a parametrized test and one of its instances) is not named in the removal step ⟦passes-at-base⟧ ⟦branch-repair⟧ ⟦criterion 3⟧ | 5 | 2 | 0 | 0 | 0 | 0 | 81 | 33 | 60 | 12575 | 768729 | 166689 | 0.62 | 616 | unknown | 0/5 | nothing-left |  |  | full |
| `pr-checks.sh`'s removal-step stop leaves out a qualifying `redundant` finding whose case overlaps one already named, a parametrized test `test_x` named whole and its instance `test_x[1]` being the same case, in either recorded order, another qualifying finding of the file still being named: `owed_removal` in `skills/tdd/scripts/veri/pr_checks.py` compares a finding's case with the named ones by `among`, as it does the kept cases, and not by equality, so `diff-step.sh` never gets a step naming both (one small case in `skills/tdd/scripts/tests/py/unit/test_pr_checks.py`, parametrized over the two orders) ⟦added⟧ ⟦criterion 1⟧ | 5 | 2 | 0 | 0 | 0 | 0 | 61 | 26 | 52 | 9427 | 588772 | 120391 | 0.45 | 578 | unknown | 0/5 | nothing-left |  |  | full |

The figure comparable across runs is turns, the same measurement on any model; dollars are not comparable, the same measurement only at the same VERI_MODEL, VERI_MODEL_DEVELOPER, VERI_MODEL_VERIFIER, VERI_MODEL_REVISE and VERI_MODEL_REVISE_GREEN.

#### By refactor pass

| step | pass | refactor | stopped | verdict | revise | wall s | $ |
| --- | ---: | ---: | --- | --- | ---: | ---: | ---: |
| `pr-checks.sh`'s removal-step stop names every qualifying `redundant` finding in recorded order, its last line `stopped at test-quality .tdd/issue-<n>-test-quality owes a removal step for <file>::<case> | <file>::<case> | <file>::<case>`, the cases joined by ` | `, passing over an unqualified finding recorded before or between them; two of the three qualifying ones are the instances `test_x[1]` and `test_x[2]` of one parametrized test, both kept by its instance `test_x[3]` (one small case in `skills/tdd/scripts/tests/py/unit/test_pr_checks.py`) ⟦criterion 1⟧ | 1 | 4/5 | nothing-structural | PASS | 3 | 521 | 1.21 |
| With six qualifying `redundant` findings recorded, `pr-checks.sh`'s removal-step stop names the first five in recorded order and not the sixth, five being a constant and no knob (one small case in `skills/tdd/scripts/tests/py/unit/test_pr_checks.py`) ⟦criterion 1⟧ | 1 | 0/5 | nothing-left | skipped | 0 | 22 | 0.12 |
| `pr-checks.sh`'s removal-step stop leaves out a qualifying `redundant` finding that would put a kept case among the named ones, whether its own kept case is already named or its case is the kept case of one already named (one small parametrized case, one row for each direction, in `skills/tdd/scripts/tests/py/unit/test_pr_checks.py`) ⟦criterion 1⟧ | 1 | 0/5 | nothing-left | skipped | 0 | 29 | 0.14 |
| `pr-checks.sh`'s removal-step stop, in deciding whether a kept case is among the named ones, takes a parametrized test named whole, `test_x`, and one of its instances, `test_x[1]`, as the same case, so the later of two such findings is left out (one small case in `skills/tdd/scripts/tests/py/unit/test_pr_checks.py`) ⟦criterion 1⟧ | 1 | 0/5 | nothing-left | skipped | 0 | 23 | 0.13 |
| `pr-checks.sh`'s removal-step stop names a case once when two qualifying `redundant` findings, with different kept cases, are recorded for it (one small case in `skills/tdd/scripts/tests/py/unit/test_pr_checks.py`) ⟦criterion 1⟧ | 1 | 0/5 | nothing-left | skipped | 0 | 22 | 0.13 |
| On a step `delete the redundant cases <file>::<case>, covered by kept <file>::<kept case>: <why>; <file>::<case>, covered by kept <file>::<kept case>: <why>; delete only those cases, no production code` marked `⟦redundant-case⟧ ⟦diff-checked⟧`, its two cases in two files and the leaf's report holding one `REMOVED:` line per case, `diff-step.sh` runs `mutation-parity.sh` once per row, each time on a table of that row alone and with both files as the step base holds them, and with both rows proven goes on to the blind `diff` verifier, its `--step` text naming both cases, and ticks the step with both deletions kept (one medium case over a real git repository, the leaf, the verifier and `mutation-parity.sh` faked, in `skills/tdd/scripts/tests/py/test_diff_step_redundant_process.py`) ⟦criterion 2⟧ | 1 | 0/5 | nothing-left | skipped | 0 | 17 | 0.13 |
| On a `⟦redundant-case⟧` step naming two cases of one file, one row proven and the other unproven, `diff-step.sh` keeps the leaf's commit and the proven deletion, puts the unproven case back with its text as the step base holds it, in a `test:` commit of its own, and goes on to the blind `diff` verifier (one medium case over a real git repository, parametrized over the unproven row: `mutation-parity.sh` exit 1, its exit 2, and no `REMOVED:` line for that case, in `skills/tdd/scripts/tests/py/test_diff_step_redundant_process.py`) ⟦criterion 2⟧ | 1 | 1/5 | structural-owed | PASS | 1 | 279 | 0.63 |
| When a `⟦redundant-case⟧` step has one proven and one unproven case in one file, the proven case stays deleted whatever its form: an `async def`, a method of a test class that keeps other cases, and the only method of a test class, that class then staying deleted with it (one medium case over a real git repository, parametrized over the three forms, in `skills/tdd/scripts/tests/py/test_diff_step_redundant_process.py`) ⟦added⟧ ⟦criterion 2⟧ | 1 | 0/5 | structural-owed | skipped | 0 | 56 | 0.35 |
| When a `⟦redundant-case⟧` step has one proven and two unproven cases in one file, `diff-step.sh` puts each unproven case back in a `test:` commit of its own, two commits after the leaf's (one medium case over a real git repository in `skills/tdd/scripts/tests/py/test_diff_step_redundant_process.py`) ⟦added⟧ ⟦criterion 2⟧ | 1 | 2/5 | structural-owed | PASS | 0 | 125 | 0.38 |
| On a `⟦redundant-case⟧` step naming two instances of one parametrized test, `test_x[1]` proven and `test_x[2]` unproven, both kept by `test_x[3]` and both parameter values removed by the leaf's commit, `diff-step.sh` puts back `test_x[2]` alone: the test then collects `test_x[2]` and `test_x[3]`, its other text as the step base holds it, `test_x[1]` stays deleted, and the step goes on to the blind `diff` verifier; neither the whole test's restoring nor its still being defined in the tree stands in for the instance (one medium case over a real git repository in `skills/tdd/scripts/tests/py/test_diff_step_redundant_process.py`) ⟦criterion 2⟧ | 1 | 0/5 | structural-owed | skipped | 0 | 26 | 0.15 |
| When a `⟦redundant-case⟧` step names a proven parametrized instance in one file and an unproven case in another, `diff-step.sh` keeps the instance deleted in its own file and puts the unproven case back in the other, and goes on to the verifier (one medium case over a real git repository in `skills/tdd/scripts/tests/py/test_diff_step_redundant_process.py`) ⟦added⟧ ⟦criterion 2⟧ | 1 | 0/5 | structural-owed | skipped | 0 | 25 | 0.15 |
| When the proven one of two instances of one parametrized test takes its id from an `ids=` list, a `pytest.param(…, id=…)`, a tuple of values or a negative number in the decorator's own value list, `diff-step.sh` keeps that instance deleted, with its `ids=` entry when it has one, and puts back the unproven instance alone (one medium case over a real git repository, parametrized over the four forms, in `skills/tdd/scripts/tests/py/test_diff_step_redundant_process.py`) ⟦added⟧ ⟦criterion 2⟧ | 1 | 0/5 | nothing-left | skipped | 0 | 25 | 0.19 |
| When a proven parametrized instance of a `⟦redundant-case⟧` step shares its file with an unproven case and its value cannot be singled out in the test's decorator (the value list is a name, or `parametrize` decorators are stacked), `diff-step.sh` takes that instance as unproven too and puts it back as the step base holds it, another proven case of the step staying deleted, and goes on to the verifier with no bail (one medium case over a real git repository, parametrized over the two forms, in `skills/tdd/scripts/tests/py/test_diff_step_redundant_process.py`) ⟦added⟧ ⟦criterion 2⟧ | 1 | 0/5 | structural-owed | skipped | 0 | 30 | 0.19 |
| The rule that a proven parametrized instance whose value cannot be singled out is taken as unproven and put back, with no bail, holds for every other form too, since `diff-step.sh` cuts an entry only when exactly one entry of one literal value list on the test itself gives the instance's id: `ids=` a name or a function, `parametrize` on the class, a `pytest.param` with no `id=`, a value that is no literal (`value0`), and two equal values whose ids pytest numbers (one medium case over a real git repository, parametrized over the five forms, in `skills/tdd/scripts/tests/py/test_diff_step_redundant_process.py`) ⟦added⟧ ⟦criterion 2⟧ | 1 | 0/5 | structural-owed | skipped | 0 | 80 | 0.46 |
| When two unproven instances of one parametrized test, whose values cannot be singled out (`parametrize` on the class, or a value list given as a name), share a `⟦redundant-case⟧` step with a proven case, `diff-step.sh` puts both back as the step base holds them and goes on to the verifier with the proven deletion kept and no bail (one medium case over a real git repository, parametrized over the two forms, in `skills/tdd/scripts/tests/py/test_diff_step_redundant_process.py`) ⟦added⟧ ⟦criterion 2⟧ | 1 | 0/5 | structural-owed | skipped | 0 | 16 | 0.18 |
| When two entries of a parametrized test's value list both match the id of a proven instance, such as the name `x` and the string `"x"`, `diff-step.sh` cuts neither and puts the instance back, so an instance no step names is never deleted, another proven case of the step staying deleted (one medium case over a real git repository in `skills/tdd/scripts/tests/py/test_diff_step_redundant_process.py`) ⟦added⟧ ⟦criterion 2⟧ | 1 | 0/5 | structural-owed | skipped | 0 | 28 | 0.16 |
| On a `⟦redundant-case⟧` step with one proven and one unproven row, `diff-step.sh` hands the blind `diff` verifier a `--step` text that names the proven case with its kept case and why, and not the restored one, so the restored case is not judged a missing deletion; the ledger's step line stays as it is (one medium case over a real git repository in `skills/tdd/scripts/tests/py/test_diff_step_redundant_process.py`) ⟦criterion 2⟧ | 1 | 0/5 | nothing-left | skipped | 0 | 21 | 0.20 |
| When a `⟦redundant-case⟧` step has one proven and one unproven case in one file and the leaf also deleted a helper of that file that only the proven case uses, `diff-step.sh` puts back the unproven case and leaves that helper deleted (one medium case over a real git repository in `skills/tdd/scripts/tests/py/test_diff_step_redundant_process.py`) ⟦criterion 2⟧ | 1 | 0/5 | structural-owed | skipped | 0 | 45 | 0.40 |
| When a parametrized instance of a `⟦redundant-case⟧` step shares its file with an unproven case and its test passes the value list by keyword, `pytest.mark.parametrize("x", argvalues=[1, 2])`, `diff-step.sh` takes the instance as one whose value cannot be singled out: it puts it back as the step base holds it, keeps another proven case of the step deleted and goes on to the verifier with exit 0, where `value_lists` in `skills/tdd/scripts/veri/diff_step.py` now raises an IndexError (one medium case over a real git repository in `skills/tdd/scripts/tests/py/test_diff_step_redundant_process.py`) ⟦added⟧ ⟦criterion 2⟧ | 1 | 0/5 | nothing-left | skipped | 0 | 20 | 0.16 |
| fix the CI failure: `skills/tdd/scripts/tests/py/test_diff_step_redundant_process.py` — FAILED `test_6105_a_removal_step_keeps_the_proven_deletion_and_restores_the_unproven_case_in_a_test_commit[parity-exit-1]` and 29 other `test_6105_` cases of that file, `git commit -m test: restore an unproven redundant case -- tests/test_calc.py exit 128`, `fatal: empty ident name`, `assert 128 == 0`: the scratch repository `removal_repo` builds has no `user.name` and `user.email` of its own, so the commit `diff-step.sh` makes in it fails on a machine with no global git identity; the same 30 cases fail here with `HOME` set to a directory whose `.gitconfig` holds only `[user] useConfigOnly = true`, and pass once that repository sets its own identity, as `skills/tdd/scripts/tests/py/test_diff_step_process.py` does; no production code changes ⟦ci-repair⟧ ⟦criterion 3⟧ | 1 | 0/5 | nothing-left | skipped | 0 | 12 | 0.17 |
| fix what verify-branch rejected: UNPINNED: a redundant finding whose own deleted case contains, or is contained by, its kept case (a parametrized test and one of its instances) is not named in the removal step ⟦passes-at-base⟧ ⟦branch-repair⟧ ⟦criterion 3⟧ | 1 | 0/5 | nothing-left | skipped | 0 | 11 | 0.14 |
| `pr-checks.sh`'s removal-step stop leaves out a qualifying `redundant` finding whose case overlaps one already named, a parametrized test `test_x` named whole and its instance `test_x[1]` being the same case, in either recorded order, another qualifying finding of the file still being named: `owed_removal` in `skills/tdd/scripts/veri/pr_checks.py` compares a finding's case with the named ones by `among`, as it does the kept cases, and not by equality, so `diff-step.sh` never gets a step naming both (one small case in `skills/tdd/scripts/tests/py/unit/test_pr_checks.py`, parametrized over the two orders) ⟦added⟧ ⟦criterion 1⟧ | 1 | 0/5 | nothing-left | skipped | 0 | 11 | 0.09 |

#### Structural pass

Stopped: nothing-structural

#### Refactor totals

| step | passes | transforms | landed nothing | stopped |
| --- | ---: | ---: | ---: | --- |
| `pr-checks.sh`'s removal-step stop names every qualifying `redundant` finding in recorded order, its last line `stopped at test-quality .tdd/issue-<n>-test-quality owes a removal step for <file>::<case> | <file>::<case> | <file>::<case>`, the cases joined by ` | `, passing over an unqualified finding recorded before or between them; two of the three qualifying ones are the instances `test_x[1]` and `test_x[2]` of one parametrized test, both kept by its instance `test_x[3]` (one small case in `skills/tdd/scripts/tests/py/unit/test_pr_checks.py`) ⟦criterion 1⟧ | 1 | 4 | 0 | nothing-structural 1 |
| With six qualifying `redundant` findings recorded, `pr-checks.sh`'s removal-step stop names the first five in recorded order and not the sixth, five being a constant and no knob (one small case in `skills/tdd/scripts/tests/py/unit/test_pr_checks.py`) ⟦criterion 1⟧ | 1 | 0 | 1 | nothing-left 1 |
| `pr-checks.sh`'s removal-step stop leaves out a qualifying `redundant` finding that would put a kept case among the named ones, whether its own kept case is already named or its case is the kept case of one already named (one small parametrized case, one row for each direction, in `skills/tdd/scripts/tests/py/unit/test_pr_checks.py`) ⟦criterion 1⟧ | 1 | 0 | 1 | nothing-left 1 |
| `pr-checks.sh`'s removal-step stop, in deciding whether a kept case is among the named ones, takes a parametrized test named whole, `test_x`, and one of its instances, `test_x[1]`, as the same case, so the later of two such findings is left out (one small case in `skills/tdd/scripts/tests/py/unit/test_pr_checks.py`) ⟦criterion 1⟧ | 1 | 0 | 1 | nothing-left 1 |
| `pr-checks.sh`'s removal-step stop names a case once when two qualifying `redundant` findings, with different kept cases, are recorded for it (one small case in `skills/tdd/scripts/tests/py/unit/test_pr_checks.py`) ⟦criterion 1⟧ | 1 | 0 | 1 | nothing-left 1 |
| On a step `delete the redundant cases <file>::<case>, covered by kept <file>::<kept case>: <why>; <file>::<case>, covered by kept <file>::<kept case>: <why>; delete only those cases, no production code` marked `⟦redundant-case⟧ ⟦diff-checked⟧`, its two cases in two files and the leaf's report holding one `REMOVED:` line per case, `diff-step.sh` runs `mutation-parity.sh` once per row, each time on a table of that row alone and with both files as the step base holds them, and with both rows proven goes on to the blind `diff` verifier, its `--step` text naming both cases, and ticks the step with both deletions kept (one medium case over a real git repository, the leaf, the verifier and `mutation-parity.sh` faked, in `skills/tdd/scripts/tests/py/test_diff_step_redundant_process.py`) ⟦criterion 2⟧ | 1 | 0 | 1 | nothing-left 1 |
| On a `⟦redundant-case⟧` step naming two cases of one file, one row proven and the other unproven, `diff-step.sh` keeps the leaf's commit and the proven deletion, puts the unproven case back with its text as the step base holds it, in a `test:` commit of its own, and goes on to the blind `diff` verifier (one medium case over a real git repository, parametrized over the unproven row: `mutation-parity.sh` exit 1, its exit 2, and no `REMOVED:` line for that case, in `skills/tdd/scripts/tests/py/test_diff_step_redundant_process.py`) ⟦criterion 2⟧ | 1 | 1 | 0 | structural-owed 1 |
| When a `⟦redundant-case⟧` step has one proven and one unproven case in one file, the proven case stays deleted whatever its form: an `async def`, a method of a test class that keeps other cases, and the only method of a test class, that class then staying deleted with it (one medium case over a real git repository, parametrized over the three forms, in `skills/tdd/scripts/tests/py/test_diff_step_redundant_process.py`) ⟦added⟧ ⟦criterion 2⟧ | 1 | 0 | 1 | structural-owed 1 |
| When a `⟦redundant-case⟧` step has one proven and two unproven cases in one file, `diff-step.sh` puts each unproven case back in a `test:` commit of its own, two commits after the leaf's (one medium case over a real git repository in `skills/tdd/scripts/tests/py/test_diff_step_redundant_process.py`) ⟦added⟧ ⟦criterion 2⟧ | 1 | 2 | 0 | structural-owed 1 |
| On a `⟦redundant-case⟧` step naming two instances of one parametrized test, `test_x[1]` proven and `test_x[2]` unproven, both kept by `test_x[3]` and both parameter values removed by the leaf's commit, `diff-step.sh` puts back `test_x[2]` alone: the test then collects `test_x[2]` and `test_x[3]`, its other text as the step base holds it, `test_x[1]` stays deleted, and the step goes on to the blind `diff` verifier; neither the whole test's restoring nor its still being defined in the tree stands in for the instance (one medium case over a real git repository in `skills/tdd/scripts/tests/py/test_diff_step_redundant_process.py`) ⟦criterion 2⟧ | 1 | 0 | 1 | structural-owed 1 |
| When a `⟦redundant-case⟧` step names a proven parametrized instance in one file and an unproven case in another, `diff-step.sh` keeps the instance deleted in its own file and puts the unproven case back in the other, and goes on to the verifier (one medium case over a real git repository in `skills/tdd/scripts/tests/py/test_diff_step_redundant_process.py`) ⟦added⟧ ⟦criterion 2⟧ | 1 | 0 | 1 | structural-owed 1 |
| When the proven one of two instances of one parametrized test takes its id from an `ids=` list, a `pytest.param(…, id=…)`, a tuple of values or a negative number in the decorator's own value list, `diff-step.sh` keeps that instance deleted, with its `ids=` entry when it has one, and puts back the unproven instance alone (one medium case over a real git repository, parametrized over the four forms, in `skills/tdd/scripts/tests/py/test_diff_step_redundant_process.py`) ⟦added⟧ ⟦criterion 2⟧ | 1 | 0 | 1 | nothing-left 1 |
| When a proven parametrized instance of a `⟦redundant-case⟧` step shares its file with an unproven case and its value cannot be singled out in the test's decorator (the value list is a name, or `parametrize` decorators are stacked), `diff-step.sh` takes that instance as unproven too and puts it back as the step base holds it, another proven case of the step staying deleted, and goes on to the verifier with no bail (one medium case over a real git repository, parametrized over the two forms, in `skills/tdd/scripts/tests/py/test_diff_step_redundant_process.py`) ⟦added⟧ ⟦criterion 2⟧ | 1 | 0 | 1 | structural-owed 1 |
| The rule that a proven parametrized instance whose value cannot be singled out is taken as unproven and put back, with no bail, holds for every other form too, since `diff-step.sh` cuts an entry only when exactly one entry of one literal value list on the test itself gives the instance's id: `ids=` a name or a function, `parametrize` on the class, a `pytest.param` with no `id=`, a value that is no literal (`value0`), and two equal values whose ids pytest numbers (one medium case over a real git repository, parametrized over the five forms, in `skills/tdd/scripts/tests/py/test_diff_step_redundant_process.py`) ⟦added⟧ ⟦criterion 2⟧ | 1 | 0 | 1 | structural-owed 1 |
| When two unproven instances of one parametrized test, whose values cannot be singled out (`parametrize` on the class, or a value list given as a name), share a `⟦redundant-case⟧` step with a proven case, `diff-step.sh` puts both back as the step base holds them and goes on to the verifier with the proven deletion kept and no bail (one medium case over a real git repository, parametrized over the two forms, in `skills/tdd/scripts/tests/py/test_diff_step_redundant_process.py`) ⟦added⟧ ⟦criterion 2⟧ | 1 | 0 | 1 | structural-owed 1 |
| When two entries of a parametrized test's value list both match the id of a proven instance, such as the name `x` and the string `"x"`, `diff-step.sh` cuts neither and puts the instance back, so an instance no step names is never deleted, another proven case of the step staying deleted (one medium case over a real git repository in `skills/tdd/scripts/tests/py/test_diff_step_redundant_process.py`) ⟦added⟧ ⟦criterion 2⟧ | 1 | 0 | 1 | structural-owed 1 |
| On a `⟦redundant-case⟧` step with one proven and one unproven row, `diff-step.sh` hands the blind `diff` verifier a `--step` text that names the proven case with its kept case and why, and not the restored one, so the restored case is not judged a missing deletion; the ledger's step line stays as it is (one medium case over a real git repository in `skills/tdd/scripts/tests/py/test_diff_step_redundant_process.py`) ⟦criterion 2⟧ | 1 | 0 | 1 | nothing-left 1 |
| When a `⟦redundant-case⟧` step has one proven and one unproven case in one file and the leaf also deleted a helper of that file that only the proven case uses, `diff-step.sh` puts back the unproven case and leaves that helper deleted (one medium case over a real git repository in `skills/tdd/scripts/tests/py/test_diff_step_redundant_process.py`) ⟦criterion 2⟧ | 1 | 0 | 1 | structural-owed 1 |
| When a parametrized instance of a `⟦redundant-case⟧` step shares its file with an unproven case and its test passes the value list by keyword, `pytest.mark.parametrize("x", argvalues=[1, 2])`, `diff-step.sh` takes the instance as one whose value cannot be singled out: it puts it back as the step base holds it, keeps another proven case of the step deleted and goes on to the verifier with exit 0, where `value_lists` in `skills/tdd/scripts/veri/diff_step.py` now raises an IndexError (one medium case over a real git repository in `skills/tdd/scripts/tests/py/test_diff_step_redundant_process.py`) ⟦added⟧ ⟦criterion 2⟧ | 1 | 0 | 1 | nothing-left 1 |
| fix the CI failure: `skills/tdd/scripts/tests/py/test_diff_step_redundant_process.py` — FAILED `test_6105_a_removal_step_keeps_the_proven_deletion_and_restores_the_unproven_case_in_a_test_commit[parity-exit-1]` and 29 other `test_6105_` cases of that file, `git commit -m test: restore an unproven redundant case -- tests/test_calc.py exit 128`, `fatal: empty ident name`, `assert 128 == 0`: the scratch repository `removal_repo` builds has no `user.name` and `user.email` of its own, so the commit `diff-step.sh` makes in it fails on a machine with no global git identity; the same 30 cases fail here with `HOME` set to a directory whose `.gitconfig` holds only `[user] useConfigOnly = true`, and pass once that repository sets its own identity, as `skills/tdd/scripts/tests/py/test_diff_step_process.py` does; no production code changes ⟦ci-repair⟧ ⟦criterion 3⟧ | 1 | 0 | 1 | nothing-left 1 |
| fix what verify-branch rejected: UNPINNED: a redundant finding whose own deleted case contains, or is contained by, its kept case (a parametrized test and one of its instances) is not named in the removal step ⟦passes-at-base⟧ ⟦branch-repair⟧ ⟦criterion 3⟧ | 1 | 0 | 1 | nothing-left 1 |
| `pr-checks.sh`'s removal-step stop leaves out a qualifying `redundant` finding whose case overlaps one already named, a parametrized test `test_x` named whole and its instance `test_x[1]` being the same case, in either recorded order, another qualifying finding of the file still being named: `owed_removal` in `skills/tdd/scripts/veri/pr_checks.py` compares a finding's case with the named ones by `among`, as it does the kept cases, and not by equality, so `diff-step.sh` never gets a step naming both (one small case in `skills/tdd/scripts/tests/py/unit/test_pr_checks.py`, parametrized over the two orders) ⟦added⟧ ⟦criterion 1⟧ | 1 | 0 | 1 | nothing-left 1 |
| issue | 23 | ? | ? | nothing-left 11, nothing-structural 2, structural-owed 10 |

#### Test-command seconds, by tier

| tier | run 1 s | run 2 s | run 3 s | run 4 s | run 5 s | run 6 s | run 7 s | run 8 s | run 9 s | run 10 s | run 11 s | run 12 s | run 13 s | run 14 s | run 15 s | run 16 s | run 17 s | run 18 s | run 19 s | run 20 s | run 21 s | run 22 s | run 23 s | run 24 s | run 25 s | run 26 s | run 27 s | run 28 s | run 29 s | run 30 s | run 31 s | run 32 s | run 33 s | run 34 s | run 35 s | run 36 s | run 37 s | run 38 s | run 39 s | run 40 s | run 41 s | run 42 s | run 43 s | run 44 s | run 45 s | run 46 s | run 47 s | run 48 s | run 49 s | run 50 s | run 51 s | run 52 s | run 53 s | run 54 s | run 55 s | run 56 s | run 57 s | run 58 s | run 59 s | run 60 s | run 61 s | run 62 s | run 63 s | run 64 s | run 65 s | run 66 s | run 67 s | run 68 s | run 69 s | run 70 s | run 71 s | run 72 s | run 73 s | run 74 s | run 75 s | run 76 s | run 77 s | run 78 s | run 79 s | run 80 s | run 81 s | run 82 s | run 83 s | run 84 s | run 85 s | run 86 s | run 87 s | run 88 s | run 89 s | run 90 s | run 91 s | run 92 s | run 93 s | run 94 s | run 95 s | run 96 s | run 97 s | run 98 s | run 99 s | run 100 s | run 101 s | run 102 s | run 103 s | run 104 s | run 105 s | run 106 s | run 107 s | run 108 s | run 109 s | run 110 s | run 111 s | run 112 s | run 113 s | run 114 s | run 115 s | run 116 s | run 117 s | run 118 s | run 119 s | run 120 s | run 121 s | run 122 s | run 123 s | run 124 s | run 125 s | run 126 s | run 127 s | run 128 s | run 129 s | run 130 s | run 131 s | run 132 s | run 133 s | run 134 s | run 135 s | run 136 s | run 137 s | run 138 s | run 139 s | run 140 s | run 141 s | run 142 s | run 143 s | run 144 s | run 145 s | run 146 s | run 147 s | run 148 s | run 149 s | run 150 s | run 151 s | run 152 s | run 153 s | run 154 s | run 155 s | run 156 s | run 157 s | run 158 s | run 159 s | run 160 s | run 161 s | run 162 s | run 163 s | run 164 s | run 165 s | run 166 s | run 167 s | run 168 s | run 169 s | run 170 s | run 171 s | run 172 s | run 173 s | run 174 s | run 175 s | run 176 s | run 177 s | run 178 s | run 179 s | run 180 s | run 181 s | run 182 s | run 183 s | run 184 s | run 185 s | run 186 s | run 187 s | run 188 s | run 189 s | run 190 s | run 191 s | run 192 s | run 193 s | run 194 s | run 195 s | run 196 s | run 197 s | run 198 s | run 199 s | run 200 s | run 201 s | run 202 s | run 203 s | run 204 s | run 205 s | run 206 s | run 207 s | run 208 s | run 209 s | run 210 s | run 211 s |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| fast | 45 | 47 | 40 | 43 | 0 | 42 | 42 | 44 | 45 | 44 | 43 | 46 | 47 | 0 | 39 | 45 | 0 | 36 | 44 | 0 | 42 | 42 | 41 | 0 | 41 | 44 | 41 | 43 | 46 | 0 | 46 | 48 | 0 | 46 | 45 | 48 | 46 | 48 | 0 | 46 | 46 | 45 | 50 | 0 | 44 | 43 | 47 | 0 | 44 | 50 | 0 | 44 | 45 | 0 | 47 | 52 | 0 | 45 | 48 | 0 | 45 | 46 | 43 | 48 | 0 | 36 | 35 | 0 | 39 | 41 | 48 | 0 | 44 | 41 | 0 | 47 | 50 | 0 | 41 | 39 | 46 | 37 | 36 | 41 | 0 | 50 | 49 | 51 | 50 | 50 | 48 | 47 | 49 | 47 | 51 | 49 | 51 | 50 | 48 | 50 | 55 | 54 | 0 | 48 | 51 | 0 |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |
| changed | 8 | 10 | 8 | 9 | 9 | 10 | 0 | 7 | 6 | 8 | 6 | 8 | 6 | 10 | 10 | 10 | 10 | 9 | 7 | 9 | 6 | 10 | 7 | 9 | 8 | 10 | 11 | 10 | 0 | 7 | 10 | 8 | 9 | 0 | 5 | 8 | 9 | 9 | 0 | 11 | 7 | 10 | 10 | 9 | 0 | 23 | 28 | 9 | 9 | 10 | 11 | 0 | 9 | 11 | 11 | 11 | 31 | 9 | 9 | 10 | 10 | 9 | 9 | 11 | 10 | 11 | 11 | 33 | 10 | 10 | 11 | 12 | 10 | 11 | 11 | 11 | 31 | 9 | 9 | 9 | 8 | 11 | 9 | 10 | 9 | 12 | 12 | 0 | 9 | 9 | 10 | 10 | 12 | 0 | 10 | 10 | 9 | 12 | 12 | 33 | 10 | 11 | 13 | 13 | 33 | 10 | 11 | 13 | 12 | 34 | 11 | 11 | 14 | 15 | 11 | 10 | 10 | 15 | 14 | 0 | 9 | 10 | 10 | 11 | 11 | 0 | 9 | 9 | 14 | 14 | 12 | 33 | 11 | 13 | 10 | 14 | 13 | 34 | 15 | 16 | 19 | 12 | 11 | 13 | 15 | 13 | 23 | 29 | 9 | 9 | 10 | 14 | 14 | 0 | 7 | 7 | 6 | 11 | 11 | 11 | 8 | 7 | 7 | 7 | 9 | 7 | 9 | 8 | 7 | 12 | 11 | 11 | 10 | 11 | 10 | 11 | 10 | 10 | 10 | 11 | 11 | 11 | 11 | 11 | 11 | 10 | 10 | 10 | 10 | 10 | 11 | 11 | 10 | 11 | 11 | 7 | 66 | 12 | 12 | 12 | 11 | 6 | 7 | 11 | 11 | 0 | 10 | 9 | 10 | 10 | 0 |
| target | 2 | 3 | 0 | 3 | 2 | 3 | 3 | 5 | 0 | 3 | 3 | 4 | 3 | 2 | 6 | 0 | 3 | 0 | 4 | 0 | 3 | 0 | 3 | 2 | 3 | 2 | 3 | 3 | 3 | 3 | 2 | 2 | 2 | 0 | 3 | 0 | 2 |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |

#### Stages

| stage | runs | ok | failed | no answer | nothing | unended | wall s |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| preflight | 4 | 3 | 0 | 1 | 0 | 0 | 269 |
| baseline | 4 | 4 | 0 | 0 | 0 | 0 | 226 |
| plan | 2 | 1 | 0 | 1 | 0 | 0 | 193 |
| push | 67 | 67 | 0 | 0 | 0 | 0 | 89 |
| draft-pr | 1 | 1 | 0 | 0 | 0 | 0 | 2 |
| refactor-loop | 22 | 22 | 0 | 0 | 0 | 0 | 4853 |
| rebase | 7 | 4 | 1 | 1 | 1 | 0 | 40 |
| structural | 1 | 1 | 0 | 0 | 0 | 0 | 2469 |
| ready | 1 | 1 | 0 | 0 | 0 | 0 | 2 |
| ci-wait | 2 | 1 | 1 | 0 | 0 | 0 | 771 |

#### Total

| run | turns | input | output | cache read | cache creation | $ |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| total | 2179 | 3434 | 1006521 | 63887756 | 9531106 | 52.45 (estimate) |

Not counted: the CI wait after readying and `pr-finish.sh`, which run after this report is committed.

#### Green rejects

| step | attempt | route | check | reason |
| --- | ---: | --- | ---: | --- |
| When a `⟦redundant-case⟧` step has one proven and one unproven case in one file and the leaf also deleted a helper of that file that only the proven case uses, `diff-step.sh` puts back the unproven case and leaves that helper deleted (one medium case over a real git repository in `skills/tdd/scripts/tests/py/test_diff_step_redundant_process.py`) ⟦criterion 2⟧ | 1 | revise | 3 | Tests are green, but `orphaned_helpers` (`skills/tdd/scripts/veri/diff_step.py:356-363`) ignores fixture requests by parameter name, so it deletes a fixture that a restored or unnamed surviving case still needs (reproduced: `fixture 'seeded' not found`). |

Green rejects by route: revise 1
Green rejects by check: 3 1, unnamed 0

#### Launch cost, by role

| role | model | leaves | first-turn cache creation | first-turn cache read | first-turn input |
| --- | --- | ---: | ---: | ---: | ---: |
| grader | claude-sonnet-5-5 | 16 | 227861 | 68102 | 30 |
| verifier | claude-sonnet-5-6 | 87 | 1218917 | 548870 | 174 |
| developer | claude-sonnet-5-6 | 168 | 1748174 | 1091145 | 336 |
| developer | claude-opus-5-6 | 10 | 147610 | 24580 | 20 |
| author | claude-sonnet-5-6 | 4 | 101221 | 23379 | 8 |

Gradings: 6, PASS 4, REJECT 2, cost $0.64, efforts default
