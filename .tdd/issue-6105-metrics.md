### 📊 Metrics — issue 6105

Wall time for the issue: 16440 s, from the last `resume`, or the first event of the log when there is none, to the mark that ended the run.
Seconds the machine was not running inside that span: 0 s, excluded from it.
Steps done: 26 of 27 planned.
Outcome: the run bailed — row-untraced, a process failure.
Lane: ready-for-agent
Cost is every leaf of the run, and the conductor own spending.
Conductor own spending: $36.07 over 112 turns, in 3 sessions, on opus (estimate).
The Conductor own spending figure is estimated: the output tokens of a session without a result record are not yet known.
Conductor context: first turn 21945 tokens, largest 48425 tokens
Conductor context: first turn 21945 tokens, largest 152933 tokens
Conductor context: first turn 21945 tokens, largest 337902 tokens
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
| 19 | $0.03 | 21945 |
| 20 | $0.19 | 27186 |
| 21 | $0.13 | 30240 |
| 22 | $0.34 | 40220 |
| 23 | $0.75 | 63158 |
| 24 | $0.79 | 86358 |
| 25 | $0.65 | 103666 |
| 26 | $0.62 | 119299 |
| 27 | $0.34 | 124741 |
| 28 | $0.31 | 128977 |
| 29 | $0.26 | 131100 |
| 30 | $0.24 | 132444 |
| 31 | $0.27 | 134775 |
| 32 | $0.25 | 136488 |
| 33 | $0.34 | 140992 |
| 34 | $0.29 | 143586 |
| 35 | $0.24 | 144265 |
| 36 | $0.63 | 157968 |
| 37 | $0.63 | 171204 |
| 38 | $0.44 | 177241 |
| 39 | $0.41 | 181925 |
| 40 | $0.54 | 190738 |
| 41 | $0.34 | 192369 |
| 42 | $0.40 | 196045 |
| 43 | $0.53 | 203989 |
| 44 | $0.43 | 208165 |
| 45 | $0.39 | 210707 |
| 46 | $0.40 | 213573 |
| 47 | $0.36 | 215046 |
| 48 | $0.35 | 215899 |
| 49 | $0.35 | 216897 |
| 50 | $0.42 | 219963 |
| 51 | $0.41 | 222734 |
| 52 | $0.46 | 226874 |
| 53 | $0.42 | 229582 |
| 54 | $0.40 | 231346 |
| 55 | $0.95 | 251319 |
| 56 | $0.56 | 257258 |
| 57 | $0.42 | 258333 |
| 58 | $0.45 | 260483 |
| 59 | $0.43 | 261955 |
| 60 | $0.44 | 263645 |
| 61 | $0.44 | 264963 |
| 62 | $0.49 | 267995 |
| 63 | $0.52 | 271968 |
| 64 | $0.46 | 273716 |
| 65 | $0.49 | 276212 |
| 66 | $0.45 | 277514 |
| 67 | $0.45 | 278646 |
| 68 | $0.45 | 279592 |
| 69 | $0.49 | 281845 |
| 70 | $0.49 | 284064 |
| 71 | $0.58 | 289290 |
| 72 | $0.51 | 291918 |
| 73 | $0.49 | 293692 |
| 74 | $0.48 | 295081 |
| 75 | $0.51 | 297241 |
| 76 | $0.47 | 297935 |
| 77 | $0.50 | 299578 |
| 78 | $0.52 | 301913 |
| 79 | $0.48 | 302768 |
| 80 | $0.54 | 305621 |
| 81 | $0.48 | 306309 |
| 82 | $0.54 | 309022 |
| 83 | $0.49 | 309754 |
| 84 | $0.55 | 312622 |
| 85 | $0.51 | 314113 |
| 86 | $0.64 | 319693 |
| 87 | $0.57 | 322655 |
| 88 | $0.51 | 323604 |
| 89 | $0.51 | 324537 |
| 90 | $0.51 | 325272 |
| 91 | $0.53 | 326560 |
| 92 | $0.83 | 337902 |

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
| between | 40 | 12.91 |
| untimed | 20 | 0.00 |
| preflight | 2 | 0.05 |
| plan | 11 | 4.96 |
| refactor-loop | 30 | 14.11 |
| develop-green | 2 | 0.81 |
| develop-red | 2 | 0.89 |
| verify-red | 2 | 0.87 |
| develop-refactor | 2 | 0.97 |
| verify-green | 1 | 0.52 |

Models requested: VERI_MODEL unset, VERI_MODEL_DEVELOPER unset, VERI_MODEL_VERIFIER unset, VERI_MODEL_REVISE unset, VERI_MODEL_REVISE_GREEN unset, VERI_EFFORT_VERIFIER unset; models that answered: claude-opus-5-6, claude-sonnet-5-5, claude-sonnet-5-6.

#### By phase

| phase | attempts | PASS | REJECT | kills | wall s | API s | turns | input | output | cache read | cache creation | $ |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| contradiction | 3 | 0 | 0 | 0 | 20 | 14 | 3 | 6 | 2048 | 3757 | 15464 | 0.06 |
| plan | 3 | 1 | 2 | 0 | 194 | 174 | 28 | 32 | 26701 | 784162 | 239355 | 0.94 |
| diff | 6 | 3 | 0 | 0 | 528 | 117 | 44 | 76 | 18271 | 912935 | 168774 | 0.70 |
| red | 50 | 22 | 0 | 0 | 2924 | 1244 | 461 | 688 | 196383 | 9982522 | 1826920 | 8.42 |
| green | 46 | 22 | 1 | 0 | 3649 | 1223 | 395 | 642 | 187480 | 8793605 | 1435481 | 6.49 |
| refactor | 33 | 3 | 4 | 0 | 1410 | 774 | 221 | 308 | 119339 | 3969626 | 1395643 | 5.47 |
| cover | 10 | 0 | 0 | 0 | 251 | 119 | 56 | 104 | 19092 | 1065598 | 220875 | 0.85 |
| structural | 10 | 0 | 0 | 0 | 282 | 180 | 85 | 126 | 29932 | 1496261 | 280702 | 1.15 |
| exhausted | 1 | 0 | 0 | 0 | 11 | 8 | 3 | 4 | 993 | 21084 | 25152 | 0.15 |
| pin | 2 | 2 | 0 | 0 | 29 | 19 | 8 | 12 | 2952 | 87590 | 52705 | 0.17 |
| prose | 7 | 0 | 0 | 0 | 138 | 125 | 8 | 16 | 20379 | 61855 | 182263 | 0.67 |
| skill-edit | 3 | 0 | 0 | 0 | 113 | 51 | 18 | 32 | 7536 | 686704 | 129778 | 0.47 |
| trace-rows | 3 | 0 | 0 | 0 | 79 | 72 | 21 | 34 | 10215 | 433541 | 111693 | 0.42 |

#### REJECT outcomes

| phase | REJECT | caught | flipped | overturned | unresolved | pending | untracked |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| plan | 2 | 2 | 0 | 0 | 0 | 0 | 0 |
| green | 1 | 1 | 0 | 0 | 0 | 0 | 0 |
| refactor | 4 | 4 | 0 | 0 | 0 | 0 | 0 |

#### By model

| role | model | attempts | PASS | REJECT | kills | wall s | API s | turns | input | output | cache read | cache creation | $ |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| verifier | claude-sonnet-5-6 | 63 | 53 | 7 | 0 | 4074 | 1423 | 476 | 738 | 219097 | 9457354 | 2028292 | 8.21 |
| developer | claude-sonnet-5-6 | 87 | 0 | 0 | 0 | 4591 | 2093 | 713 | 1110 | 334527 | 15368518 | 3161385 | 12.94 |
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
| issue | 19 | 7 | 16 | nothing-left 8, nothing-structural 1, structural-owed 10 |

#### Test-command seconds, by tier

| tier | run 1 s | run 2 s | run 3 s | run 4 s | run 5 s | run 6 s | run 7 s | run 8 s | run 9 s | run 10 s | run 11 s | run 12 s | run 13 s | run 14 s | run 15 s | run 16 s | run 17 s | run 18 s | run 19 s | run 20 s | run 21 s | run 22 s | run 23 s | run 24 s | run 25 s | run 26 s | run 27 s | run 28 s | run 29 s | run 30 s | run 31 s | run 32 s | run 33 s | run 34 s | run 35 s | run 36 s | run 37 s | run 38 s | run 39 s | run 40 s | run 41 s | run 42 s | run 43 s | run 44 s | run 45 s | run 46 s | run 47 s | run 48 s | run 49 s | run 50 s | run 51 s | run 52 s | run 53 s | run 54 s | run 55 s | run 56 s | run 57 s | run 58 s | run 59 s | run 60 s | run 61 s | run 62 s | run 63 s | run 64 s | run 65 s | run 66 s | run 67 s | run 68 s | run 69 s | run 70 s | run 71 s | run 72 s | run 73 s | run 74 s | run 75 s | run 76 s | run 77 s | run 78 s | run 79 s | run 80 s | run 81 s | run 82 s | run 83 s | run 84 s | run 85 s | run 86 s | run 87 s | run 88 s | run 89 s | run 90 s | run 91 s | run 92 s | run 93 s | run 94 s | run 95 s | run 96 s | run 97 s | run 98 s | run 99 s | run 100 s | run 101 s | run 102 s | run 103 s | run 104 s | run 105 s | run 106 s | run 107 s | run 108 s | run 109 s | run 110 s | run 111 s | run 112 s | run 113 s | run 114 s | run 115 s | run 116 s | run 117 s | run 118 s | run 119 s | run 120 s | run 121 s | run 122 s | run 123 s | run 124 s | run 125 s | run 126 s | run 127 s | run 128 s | run 129 s | run 130 s | run 131 s | run 132 s | run 133 s | run 134 s | run 135 s | run 136 s | run 137 s | run 138 s | run 139 s | run 140 s | run 141 s | run 142 s | run 143 s | run 144 s | run 145 s | run 146 s | run 147 s | run 148 s | run 149 s | run 150 s | run 151 s | run 152 s | run 153 s | run 154 s |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| fast | 45 | 47 | 40 | 43 | 0 | 42 | 42 | 44 | 45 | 44 | 43 | 46 | 47 | 0 | 39 | 45 | 0 | 36 | 44 | 0 | 42 | 42 | 41 | 0 | 41 | 44 | 41 | 43 | 46 | 0 | 46 | 48 | 0 | 46 | 45 | 48 | 46 | 48 | 0 | 46 | 46 | 45 | 50 | 0 | 44 | 43 | 47 | 0 | 44 | 50 | 0 | 44 | 45 | 0 | 47 | 52 | 0 | 45 | 48 | 0 | 45 | 46 | 43 | 48 | 0 | 36 | 35 | 0 | 39 | 41 | 48 | 0 | 44 | 41 | 0 | 47 | 50 | 0 | 41 | 39 | 46 | 37 | 36 | 41 | 0 |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |
| changed | 8 | 10 | 8 | 9 | 9 | 10 | 0 | 7 | 6 | 8 | 6 | 8 | 6 | 10 | 10 | 10 | 10 | 9 | 7 | 9 | 6 | 10 | 7 | 9 | 8 | 10 | 11 | 10 | 0 | 7 | 10 | 8 | 9 | 0 | 5 | 8 | 9 | 9 | 0 | 11 | 7 | 10 | 10 | 9 | 0 | 23 | 28 | 9 | 9 | 10 | 11 | 0 | 9 | 11 | 11 | 11 | 31 | 9 | 9 | 10 | 10 | 9 | 9 | 11 | 10 | 11 | 11 | 33 | 10 | 10 | 11 | 12 | 10 | 11 | 11 | 11 | 31 | 9 | 9 | 9 | 8 | 11 | 9 | 10 | 9 | 12 | 12 | 0 | 9 | 9 | 10 | 10 | 12 | 0 | 10 | 10 | 9 | 12 | 12 | 33 | 10 | 11 | 13 | 13 | 33 | 10 | 11 | 13 | 12 | 34 | 11 | 11 | 14 | 15 | 11 | 10 | 10 | 15 | 14 | 0 | 9 | 10 | 10 | 11 | 11 | 0 | 9 | 9 | 14 | 14 | 12 | 33 | 11 | 13 | 10 | 14 | 13 | 34 | 15 | 16 | 19 | 12 | 11 | 13 | 15 | 13 | 23 | 29 | 9 | 9 | 10 | 14 | 14 | 0 |
| target | 2 | 3 | 0 | 3 | 2 | 3 | 3 | 5 | 0 | 3 | 3 | 4 | 3 | 2 | 6 | 0 | 3 | 0 | 4 | 0 | 3 | 0 | 3 | 2 | 3 | 2 | 3 | 3 | 3 | 3 | 2 | 2 |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |

#### Stages

| stage | runs | ok | failed | no answer | nothing | unended | wall s |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| preflight | 3 | 2 | 0 | 1 | 0 | 0 | 177 |
| baseline | 2 | 2 | 0 | 0 | 0 | 0 | 99 |
| plan | 2 | 1 | 0 | 1 | 0 | 0 | 193 |
| push | 52 | 52 | 0 | 0 | 0 | 0 | 65 |
| draft-pr | 1 | 1 | 0 | 0 | 0 | 0 | 2 |
| refactor-loop | 19 | 19 | 0 | 0 | 0 | 0 | 4626 |

#### Total

| run | turns | input | output | cache read | cache creation | $ |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| total | 1389 | 2118 | 655817 | 29518699 | 6259491 | 62.03 (estimate) |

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
| grader | claude-sonnet-5-5 | 10 | 185200 | 51787 | 18 |
| verifier | claude-sonnet-5-6 | 63 | 879116 | 403384 | 126 |
| developer | claude-sonnet-5-6 | 91 | 1030633 | 595170 | 182 |
| developer | claude-opus-5-6 | 10 | 147610 | 24580 | 20 |
| author | claude-sonnet-5-6 | 3 | 86871 | 16766 | 6 |

Gradings: 4, PASS 3, REJECT 1, cost $0.51, efforts default
