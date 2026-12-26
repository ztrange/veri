### 📊 Metrics — issue 6324

Wall time for the issue: 24255 s, summed over the run's launches, without the time between them.
Seconds the machine was not running inside that span: 0 s, excluded from it.
Steps done: 31 of 38 planned.
GitHub calls: 450; largest kinds: GET repos/{owner}/{repo}/issues/{n} 84, POST repos/{owner}/{repo}/issues/{n}/comments 59, GET repos/{owner}/{repo}/issues/{n}/comments?per_page={v}&page={v} 58
Outcome: the run bailed — needs-user, a process failure.
Lane: ready-for-agent
Bail: 1798299052 revise-exhausted
Bail: 1798322409 needs-user
Cost is every leaf of the run, and the conductor own spending.
Conductor own spending: $39.85 over 167 turns, in 3 sessions, on opus (estimate).
The Conductor own spending figure is estimated: the output tokens of a session without a result record are not yet known.
Conductor context: first turn 22131 tokens, largest 253458 tokens
Conductor context: first turn 22131 tokens, largest 139530 tokens
Conductor context: first turn 22133 tokens, largest 360044 tokens
The per-turn dollars are estimated: each turn's non-output usage priced, plus a share of the result record's remaining cost.

#### Conductor per turn

| turn | dollars | context |
| --- | ---: | ---: |
| 1 | $0.07 | 22131 |
| 2 | $-0.25 | 28057 |
| 3 | $-0.32 | 31234 |
| 4 | $-0.11 | 41329 |
| 5 | $0.37 | 66680 |
| 6 | $0.04 | 79993 |
| 7 | $0.47 | 106898 |
| 8 | $0.54 | 134633 |
| 9 | $0.62 | 164040 |
| 10 | $0.75 | 196047 |
| 11 | $0.55 | 219632 |
| 12 | $0.13 | 228466 |
| 13 | $0.08 | 234747 |
| 14 | $0.12 | 242261 |
| 15 | $0.04 | 246946 |
| 16 | $-0.02 | 249181 |
| 17 | $0.01 | 252379 |
| 18 | $-0.04 | 253458 |
| 19 | $-0.21 | 22131 |
| 20 | $-0.02 | 28175 |
| 21 | $-0.10 | 31359 |
| 22 | $0.14 | 42670 |
| 23 | $0.24 | 56258 |
| 24 | $-0.10 | 58193 |
| 25 | $0.31 | 73719 |
| 26 | $0.39 | 90890 |
| 27 | $0.16 | 99804 |
| 28 | $0.05 | 104198 |
| 29 | $0.00 | 107044 |
| 30 | $-0.06 | 107835 |
| 31 | $0.19 | 116659 |
| 32 | $0.43 | 133024 |
| 33 | $0.02 | 134993 |
| 34 | $0.08 | 139164 |
| 35 | $-0.02 | 139530 |
| 36 | $0.53 | 22133 |
| 37 | $0.20 | 27619 |
| 38 | $0.18 | 32308 |
| 39 | $0.55 | 49151 |
| 40 | $0.28 | 56163 |
| 41 | $0.13 | 57794 |
| 42 | $0.21 | 61966 |
| 43 | $0.19 | 65055 |
| 44 | $0.52 | 79004 |
| 45 | $0.25 | 83438 |
| 46 | $0.33 | 90313 |
| 47 | $0.18 | 91668 |
| 48 | $0.18 | 92975 |
| 49 | $0.16 | 93546 |
| 50 | $0.17 | 94406 |
| 51 | $0.16 | 95068 |
| 52 | $0.20 | 96857 |
| 53 | $0.16 | 97441 |
| 54 | $0.16 | 97984 |
| 55 | $0.16 | 98550 |
| 56 | $0.16 | 99093 |
| 57 | $0.17 | 99665 |
| 58 | $0.18 | 100776 |
| 59 | $0.53 | 113345 |
| 60 | $0.33 | 118621 |
| 61 | $0.58 | 131917 |
| 62 | $0.56 | 143885 |
| 63 | $0.32 | 147336 |
| 64 | $0.37 | 152158 |
| 65 | $0.28 | 153876 |
| 66 | $0.26 | 154794 |
| 67 | $0.25 | 155419 |
| 68 | $0.38 | 160192 |
| 69 | $0.30 | 162058 |
| 70 | $0.27 | 162957 |
| 71 | $0.25 | 163232 |
| 72 | $0.27 | 163987 |
| 73 | $0.32 | 166516 |
| 74 | $0.26 | 166835 |
| 75 | $0.27 | 167329 |
| 76 | $0.48 | 175105 |
| 77 | $0.30 | 176351 |
| 78 | $0.30 | 177375 |
| 79 | $0.28 | 177737 |
| 80 | $0.28 | 178053 |
| 81 | $0.33 | 180204 |
| 82 | $0.32 | 181772 |
| 83 | $0.31 | 183115 |
| 84 | $0.32 | 184564 |
| 85 | $0.29 | 184977 |
| 86 | $0.29 | 185552 |
| 87 | $0.62 | 197022 |
| 88 | $0.51 | 204147 |
| 89 | $0.44 | 208613 |
| 90 | $0.33 | 209313 |
| 91 | $0.38 | 211358 |
| 92 | $0.49 | 217206 |
| 93 | $0.47 | 222026 |
| 94 | $0.44 | 225533 |
| 95 | $0.47 | 230017 |
| 96 | $0.41 | 232086 |
| 97 | $0.51 | 237533 |
| 98 | $0.40 | 238927 |
| 99 | $0.47 | 242573 |
| 100 | $0.49 | 246684 |
| 101 | $0.47 | 249860 |
| 102 | $0.51 | 254490 |
| 103 | $0.44 | 256315 |
| 104 | $0.51 | 260637 |
| 105 | $0.58 | 267049 |
| 106 | $0.45 | 268855 |
| 107 | $0.45 | 270488 |
| 108 | $0.82 | 284134 |
| 109 | $0.56 | 288661 |
| 110 | $0.66 | 296161 |
| 111 | $0.49 | 297709 |
| 112 | $0.50 | 299591 |
| 113 | $0.53 | 302286 |
| 114 | $0.51 | 304082 |
| 115 | $0.84 | 316715 |
| 116 | $0.55 | 319067 |
| 117 | $0.53 | 320741 |
| 118 | $0.51 | 321772 |
| 119 | $0.52 | 323114 |
| 120 | $0.60 | 326961 |
| 121 | $0.67 | 332999 |
| 122 | $0.77 | 341944 |
| 123 | $0.93 | 355794 |
| 124 | $0.66 | 360044 |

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
| between | 81 | 25.83 |
| plan | 8 | 3.47 |
| untimed | 43 | 0.00 |
| refactor-loop | 8 | 2.35 |
| develop-red | 2 | 0.45 |
| verify-refactor | 2 | 0.46 |
| revise-green | 1 | 0.17 |
| develop-refactor | 2 | 0.43 |
| verify-red | 7 | 1.66 |
| develop-green | 4 | 1.02 |
| push | 1 | 0.30 |
| verify-diff | 3 | 1.23 |
| develop-diff | 1 | 0.51 |
| verify-transform | 1 | 0.47 |
| develop-structural | 1 | 0.42 |
| branch-checks | 1 | 0.52 |
| verify-green | 1 | 0.56 |

Models requested: VERI_MODEL unset, VERI_MODEL_DEVELOPER unset, VERI_MODEL_VERIFIER unset, VERI_MODEL_REVISE unset, VERI_MODEL_REVISE_GREEN unset, VERI_EFFORT_VERIFIER unset; models that answered: claude-opus-5-6, claude-sonnet-5-5, claude-sonnet-5-6.

#### By phase

| phase | attempts | PASS | REJECT | kills | wall s | API s | turns | input | output | cache read | cache creation | $ |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| contradiction | 6 | 0 | 0 | 0 | 49 | 36 | 6 | 12 | 5519 | 6609 | 38988 | 0.15 |
| plan | 5 | 2 | 3 | 0 | 672 | 618 | 132 | 128 | 93680 | 6864485 | 775994 | 3.56 |
| red | 48 | 21 | 1 | 0 | 3712 | 1368 | 442 | 684 | 199383 | 9861970 | 1786150 | 8.05 |
| green | 46 | 20 | 2 | 0 | 5000 | 1493 | 529 | 706 | 216903 | 12398579 | 1924937 | 8.86 |
| refactor | 25 | 3 | 1 | 0 | 869 | 474 | 144 | 236 | 67276 | 2968553 | 801590 | 3.05 |
| diff | 16 | 6 | 2 | 0 | 2530 | 391 | 138 | 218 | 57353 | 2707771 | 471036 | 2.29 |
| pin | 1 | 1 | 0 | 0 | 15 | 9 | 3 | 6 | 1268 | 41765 | 16741 | 0.06 |
| red-contradicted | 1 | 0 | 0 | 0 | 47 | 32 | 9 | 18 | 4225 | 258453 | 32195 | 0.15 |
| prose | 16 | 0 | 0 | 0 | 246 | 216 | 16 | 32 | 38144 | 82519 | 244341 | 1.00 |
| skill-edit | 4 | 0 | 0 | 0 | 133 | 57 | 23 | 38 | 8679 | 585163 | 162091 | 0.55 |
| trace-rows | 4 | 0 | 0 | 0 | 65 | 53 | 25 | 38 | 7894 | 400450 | 84310 | 0.33 |
| predicate | 10 | 0 | 0 | 0 | 105 | 85 | 35 | 70 | 11044 | 500707 | 146450 | 0.53 |
| cover | 7 | 0 | 0 | 0 | 292 | 108 | 43 | 84 | 15936 | 791919 | 136944 | 0.58 |
| structural | 7 | 0 | 0 | 0 | 359 | 139 | 55 | 104 | 20526 | 1396121 | 173760 | 0.78 |
| transform | 6 | 6 | 0 | 0 | 490 | 75 | 32 | 58 | 10929 | 439393 | 83845 | 0.36 |
| test-quality | 1 | 0 | 0 | 0 | 57 | 55 | 14 | 16 | 8124 | 388825 | 86184 | 0.34 |
| branch | 1 | 0 | 1 | 0 | 293 | 71 | 21 | 22 | 11149 | 610669 | 81932 | 0.38 |

#### REJECT outcomes

| phase | REJECT | caught | flipped | overturned | unresolved | pending | untracked |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| plan | 3 | 3 | 0 | 0 | 0 | 0 | 0 |
| red | 1 | 1 | 0 | 0 | 0 | 0 | 0 |
| green | 2 | 2 | 0 | 0 | 0 | 0 | 0 |
| refactor | 1 | 1 | 0 | 0 | 0 | 0 | 0 |
| diff | 2 | 2 | 0 | 0 | 0 | 0 | 0 |
| branch | 1 | 0 | 0 | 0 | 1 | 0 | 0 |

#### By model

| role | model | attempts | PASS | REJECT | kills | wall s | API s | turns | input | output | cache read | cache creation | $ |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| verifier | claude-sonnet-5-6 | 73 | 59 | 10 | 0 | 7176 | 2068 | 621 | 852 | 305796 | 15522713 | 2803514 | 11.62 |
| developer | claude-sonnet-5-6 | 91 | 0 | 0 | 0 | 5615 | 2401 | 819 | 1314 | 350819 | 20258274 | 3149119 | 13.62 |
| developer | claude-opus-5-6 | 14 | 0 | 0 | 0 | 1715 | 502 | 182 | 222 | 69075 | 3848673 | 649435 | 4.07 |

#### Revise-green, by model

| model | leaves | PASS | REJECT |
| --- | ---: | ---: | ---: |
| claude-opus-5-6 | 3 | 3 | 0 |

#### Rework and waste, by phase

| phase | rework wall s | rework $ | waste wall s | waste $ |
| --- | ---: | ---: | ---: | ---: |
| contradiction | 0 | 0.00 | 0 | 0.00 |
| plan | 0 | 0.00 | 0 | 0.00 |
| red | 458 | 1.27 | 77 | 0.39 |
| green | 758 | 1.79 | 0 | 0.00 |
| refactor | 276 | 0.51 | 0 | 0.00 |
| diff | 2134 | 2.30 | 0 | 0.00 |
| pin | 0 | 0.00 | 0 | 0.00 |
| red-contradicted | 0 | 0.00 | 0 | 0.00 |
| prose | 0 | 0.00 | 0 | 0.00 |
| skill-edit | 0 | 0.00 | 0 | 0.00 |
| trace-rows | 0 | 0.00 | 0 | 0.00 |
| predicate | 0 | 0.00 | 105 | 0.53 |
| cover | 0 | 0.00 | 292 | 0.58 |
| structural | 0 | 0.00 | 359 | 0.78 |
| transform | 0 | 0.00 | 0 | 0.00 |
| test-quality | 0 | 0.00 | 0 | 0.00 |
| branch | 0 | 0.00 | 0 | 0.00 |

#### By step

| step | attempts | PASS | REJECT | kills | retries | no-verdict | API s | turns | input | output | cache read | cache creation | $ | wall s | revise | refactor | stopped | crossed at | split | kind |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | --- | --- | --- | --- | --- | --- | --- |
| `replacement-proof.sh <n>` exits 2 with one stderr line, no probe run, when no group is ready to prove, a group being ready when its `⟦replacement⟧` steps are all done and its `⟦phases: migrate, contract-b⟧` step is the open one; one parametrized case over a ledger with no open migrate step of a replacement group and one whose group still has an open `⟦replacement⟧` step; the new script comes with its no-argument usage line and exit 2, its entry in `skills/tdd/SCRIPTS.md` and its line in `skills/tdd/scripts/veri/README.md` ⟦criterion 1⟧ | 5 | 2 | 0 | 0 | 0 | 0 | 137 | 45 | 74 | 20291 | 1178945 | 176748 | 0.76 | 571 | unknown | 0/5 | nothing-left |  |  | full |
| For a ready group `replacement-proof.sh <n>` exits 0 when every `MUTANT:` row of the leaf's report goes red: the report is read out of `.tdd/develop-breaks.out` as `extract_result.py` reads a leaf's output, and its rows run through `surround_mutants.py`'s own row reading and probing against the pytest files that the own commits of the group's `⟦replacement⟧` steps added cases to, through the repo's `veri: one test file:` command; the case's table holds `VERI_SURROUND_MUTANTS` rows, and it asserts the exit, not how the cases are named to the runner ⟦criterion 1⟧ | 5 | 2 | 0 | 0 | 0 | 0 | 178 | 50 | 66 | 25518 | 1143029 | 232867 | 0.95 | 605 | unknown | 0/5 | nothing-left |  |  | full |
| `replacement-proof.sh <n>` exits 1 when a row survived the component's own cases, its stdout naming each surviving row, and records no proof ⟦criterion 1⟧ | 5 | 2 | 0 | 0 | 0 | 0 | 78 | 29 | 50 | 11352 | 525502 | 133859 | 0.50 | 530 | unknown | 0/5 | nothing-left |  |  | full |
| `replacement-proof.sh <n>` exits 1 when every row that could be applied went red but they are fewer than `VERI_SURROUND_MUTANTS`, its last line `short <k> of <N>`, and records no proof ⟦criterion 1⟧ | 6 | 3 | 0 | 0 | 0 | 0 | 130 | 48 | 80 | 19047 | 995611 | 170957 | 0.72 | 690 | unknown | 1/5 | nothing-structural |  |  | full |
| `replacement-proof.sh <n>` exits 1, the row named as survived, when only a pin goes red on it: the rows run against the cases the `⟦replacement⟧` steps' own commits added, each by its `<file>::<case>` id, never a case of the group's `⟦phases: seam,surround⟧` step, one in the same pytest file included ⟦criterion 1⟧ | 7 | 2 | 1 | 0 | 0 | 0 | 207 | 65 | 94 | 27389 | 1306869 | 266847 | 1.33 | 1115 | 1/2 | 0/5 | nothing-left |  |  | full |
| A case that a `⟦replacement⟧` step's commit added and that is no longer at `HEAD` is not run by `replacement-proof.sh <n>`, so a table whose rows all go red on the cases left still exits 0 ⟦criterion 1⟧ | 5 | 2 | 0 | 0 | 0 | 0 | 101 | 34 | 58 | 13616 | 646984 | 139858 | 0.55 | 401 | unknown | 0/5 | nothing-left |  |  | full |
| When `replacement-proof.sh <n>` exits 0 it records the group as proven: the mark `ledger.mark("proof", "done")` ends the group's migrate line and the ledger is committed, so a resumed run reads it ⟦criterion 1⟧ | 5 | 2 | 0 | 0 | 0 | 0 | 188 | 59 | 88 | 28350 | 1582856 | 221356 | 1.00 | 671 | unknown | 0/5 | nothing-left |  |  | full |
| `replacement-proof.sh <n>` exits 2, no proof recorded, when the rows give no answer; one parametrized case over a report that cannot be read, a table of which no row can be applied, and a row `mutation-probe.sh` answers 2 ⟦criterion 1⟧ | 6 | 3 | 0 | 0 | 0 | 0 | 131 | 44 | 74 | 19591 | 1005940 | 200494 | 0.80 | 601 | unknown | 1/5 | nothing-structural |  |  | full |
| `replacement-proof.sh <n>` runs a JS or Go test file that a group's `⟦replacement⟧` steps added cases to as the whole file, once per row, since the `veri: one test file:` command takes no case id there ⟦criterion 1⟧ | 5 | 2 | 0 | 0 | 0 | 0 | 145 | 41 | 66 | 20456 | 1148394 | 199629 | 0.82 | 513 | unknown | 0/5 | nothing-left |  |  | full |
| `replacement-proof.sh <n>` exits 2 with one stderr line naming the file, no probe run, when such a JS or Go file also holds a case the group's `⟦phases: seam,surround⟧` step added, so a pin never counts as the component's own case ⟦criterion 1⟧ | 5 | 2 | 0 | 0 | 0 | 0 | 118 | 35 | 58 | 17480 | 725813 | 167651 | 0.67 | 516 | unknown | 0/5 | nothing-left |  |  | full |
| `classify-bail.sh replacement-unproven` prints `process`; the cause is added to `skills/tdd/scripts/veri/classify_bail.py`, to the `bail` line of `skills/tdd/scripts/veri/event_table.py` and to the `bail` row of `skills/tdd/JOURNAL.md`, which the committed cases of `unit/test_event_table.py` hold equal ⟦criterion 2⟧ | 5 | 2 | 0 | 0 | 0 | 0 | 54 | 24 | 42 | 8115 | 407559 | 112487 | 0.40 | 661 | unknown | 0/5 | nothing-left |  |  | full |
| When rows survived in a group that has had no rebuild round, `replacement-proof.sh <n>` appends one rebuild pair per surviving row directly before the group's migrate step, in one `plan:` commit made through `add_ledger_step.add` so `ledger-growth.sh` accepts it: a `⟦diff-checked⟧` step that removes the code behind the row, then a `⟦replacement⟧` step that builds that behaviour, each naming the row's file, old text and new text on one line with the ledger's own marks neutralised as `verify_branch.unmarked` does, both with the migrate step's criterion; it still exits 1 and starts no bail ⟦criterion 2⟧ | 9 | 2 | 1 | 0 | 0 | 0 | 400 | 106 | 146 | 54869 | 2698199 | 454067 | 2.43 | 655 | 2/2 | 0/5 | nothing-left |  |  | full |
| The older case `test_6324_ready_group_with_surviving_mutant_rows_exits_1_names_them_and_records_no_proof` of `skills/tdd/scripts/tests/py/unit/test_replacement_proof.py` lets steps be added before the group's migrate step when rows survive: its last assertion, that the whole ledger is unchanged, becomes one that the ledger's last line is still the open migrate line exactly as written, so it carries no proof mark; its exit and named-rows assertions stay as they are, the case holds both before and after the rebuild pairs exist, no other case changes and no production file changes ⟦diff-checked⟧ ⟦criterion 2⟧ | 2 | 1 | 0 | 0 | 0 | 0 | 30 | 14 | 22 | 4365 | 200419 | 37934 | 0.16 | 326 | n/a | n/a | n/a |  |  | full |
| `replacement-proof.sh <n>` exits 2 when it could not append a surviving row's rebuild pair, committing nothing: `append_rebuilds` ignores a non-zero return from `add_ledger_step.add`, so `replacement-proof.sh` would not answer 2 for a rebuild pair it could not append (for example while a verifier is running) ⟦added⟧ ⟦criterion 1⟧ | 5 | 2 | 0 | 0 | 0 | 0 | 105 | 40 | 56 | 15443 | 812175 | 181031 | 0.69 | 494 | unknown | 0/5 | nothing-left |  |  | full |
| When a row survives in a group whose ledger steps already hold a rebuild pair, `replacement-proof.sh <n>` calls `bail.sh <n> replacement-unproven` with a note naming each surviving row, appends no step and exits 1; one parametrized case, the second row a ledger whose rebuild pair belongs to an earlier group, where the pair is appended and no bail made ⟦criterion 2⟧ | 7 | 2 | 1 | 0 | 0 | 0 | 224 | 80 | 104 | 33218 | 1592965 | 258548 | 1.32 | 907 | 1/2 | 0/5 | nothing-left |  |  | full |
| `replacement-proof.sh <n>` reads only the ready group's own steps, those from the nearest `⟦phases: seam,surround⟧` step before its open migrate step, so its rows never run against an earlier group's cases nor are its files refused for an earlier group's pins: `ready_group` takes the `⟦replacement⟧` and surround steps of every group before the open migrate step, so a later group's proof also runs an earlier group's cases and checks them against earlier pins ⟦added⟧ ⟦criterion 1⟧ | 5 | 2 | 0 | 0 | 0 | 0 | 125 | 46 | 62 | 19172 | 717866 | 161936 | 0.67 | 564 | unknown | 0/5 | nothing-left |  |  | full |
| `run-step.sh` stops on `seam=none code=1 reason=unproven next=LEGACY.md`, calling no stage, when the open step is the `⟦phases: migrate, contract-b⟧` step of a replacement group (a `⟦replacement⟧` step stands between it and the nearest `⟦phases: seam,surround⟧` step before it) and its line carries no recorded proof ⟦criterion 2⟧ | 5 | 2 | 0 | 0 | 0 | 0 | 154 | 47 | 68 | 21925 | 1092545 | 195098 | 0.82 | 595 | unknown | 0/5 | nothing-left |  |  | full |
| `run-step.sh` hands over a `⟦phases: migrate, contract-b⟧` step as today, on the `reason=kind` line naming the phased procedure, when its line carries the recorded proof or it belongs to no replacement group; one parametrized case over the two ⟦passes-at-base⟧ ⟦criterion 2⟧ | 2 | 1 | 0 | 0 | 0 | 0 | 31 | 12 | 20 | 4546 | 245903 | 56050 | 0.21 | 175 | unknown | unknown | unknown |  |  | pin |
| In a run whose ledger holds a `⟦replacement⟧` step (`ledger.has_kind`), a `verify-branch` REJECT makes `verify-branch.sh` append, for each `UNPINNED:` line, a rebuild pair in place of the one `⟦passes-at-base⟧` step: a `⟦diff-checked⟧ ⟦branch-repair⟧` step that removes the code of that behaviour, then a `⟦replacement⟧ ⟦branch-repair⟧` step that builds it again, no step carrying `⟦passes-at-base⟧`, all in the one `plan: verify-branch repair step` commit; a run with no such step appends what it does today, as the committed `test_6164_each_branch_repair_step_of_two_unpinned_lines_carries_passes_at_base_in_its_trailing_marks` pins ⟦criterion 3⟧ | 8 | 3 | 1 | 0 | 0 | 0 | 169 | 60 | 96 | 25290 | 1280314 | 236473 | 1.04 | 813 | 1/2 | 1/5 | nothing-structural |  |  | full |
| `replacement-proof.sh <n> --files` prints, one per line, the non-test files that the own commits of the ready group's `⟦replacement⟧` steps added and that are still at `HEAD`, runs no probe and exits 0: the files the `develop-breaks` prompt names ⟦criterion 4⟧ | 5 | 2 | 0 | 0 | 0 | 0 | 174 | 62 | 86 | 25388 | 1527211 | 214518 | 0.94 | 694 | unknown | 0/5 | nothing-left |  |  | full |
| The older cases of `skills/tdd/scripts/tests/py/unit/test_build_develop_prompt.py` that compare the phase list and the usage line verbatim let a later phase be added: the file's `WANT_PHASES` and `USAGE` are read from the module, and the case that compares `PHASES` with the file's literal asserts that every phase of the literal is still in the module's list, in the literal's order; the cases stay green on the unchanged code, no other assertion changes and no production file changes ⟦diff-checked⟧ ⟦criterion 4⟧ | 2 | 1 | 0 | 0 | 0 | 0 | 41 | 13 | 24 | 6104 | 221651 | 40454 | 0.18 | 368 | n/a | n/a | n/a |  |  | full |
| `build-develop-prompt.sh breaks <spec-file> <step-text> <test-cmd> <component-files>` renders `skills/tdd/scripts/prompts/develop-breaks.md`, created here with the shared slot, the step and the component's files in it and a declared report format of `MUTANT:` lines with no suite owed; the same step adds the `## skills/tdd/scripts/prompts/develop-breaks.md` section, holding this issue's three BR rows, to `skills/tdd/scripts/prompts/REQUIREMENTS.md`, so the new prompt is a listed unit that only owes its grade until its skill-edit step ⟦criterion 4⟧ | 8 | 3 | 0 | 0 | 0 | 0 | 297 | 102 | 146 | 44532 | 2841932 | 358838 | 1.63 | 1426 | unknown | 0/5 | nothing-left |  |  | full |
| `skills/tdd/SCRIPTS.md` matches what this run built: the entries of `replacement-proof.sh`, `run-step.sh`, `verify-branch.sh`, `build-develop-prompt.sh` and `surround-mutants.sh` state the exits, the rebuild round, the bail, the unproven stop and the new phase as the code has them, and `CONTEXT.md` defines the rebuild pair beside the replacement group; no other file changes ⟦diff-checked⟧ ⟦criterion 4⟧ | 12 | 7 | 2 | 0 | 0 | 0 | 303 | 102 | 154 | 44260 | 2007841 | 358814 | 1.81 | 1320 | 2/2 | unknown | unknown |  |  | full |
| Magic Literal: Replace Magic Literal — name the verdict `"survived"` once in `skills/tdd/scripts/veri/surround_mutants.py`, and use that name in its `RESULTS` map, in its `main` and in the exit test of `skills/tdd/scripts/veri/replacement_proof.py` | 1 | 0 | 0 | 0 | 0 | 0 | 9 | 3 | 6 | 1381 | 41246 | 13918 | 0.05 | unknown | unknown | unknown | unknown |  |  | full |
| Leaky Scope: Move Statements into Function — in `skills/tdd/scripts/veri/replacement_proof.py`, the module-level `EACH_FILE` and `REPORT` are each used only by `main`. Left because it is not duplication removal. | 3 | 0 | 0 | 0 | 0 | 0 | 45 | 17 | 34 | 6503 | 320728 | 59343 | 0.25 | unknown | unknown | unknown | unknown |  |  | full |
| Leaky Scope: Move Statements into Function — in skills/tdd/scripts/veri/replacement_proof.py, move `CASE_NEEDLES` into `cases_added`, and `EACH_FILE` and `REPORT` into `main`; each is used by that one function only (left because it is not duplication removal) | 3 | 0 | 0 | 0 | 0 | 0 | 39 | 17 | 34 | 5674 | 375670 | 68279 | 0.27 | unknown | unknown | unknown | unknown |  |  | full |
| Magic Literal: Replace Magic Literal — the current-directory string `"."` is written out in `ready_group`, `record_proof`, `append_rebuilds` and `main` of `skills/tdd/scripts/veri/replacement_proof.py` | 3 | 0 | 0 | 0 | 0 | 0 | 33 | 15 | 30 | 4288 | 237737 | 41410 | 0.17 | unknown | unknown | unknown | unknown |  |  | full |
| Leaky Scope: Move Statements into Function — `USAGE`, `CASE_NEEDLES`, `EACH_FILE` and `REPORT` in `skills/tdd/scripts/veri/replacement_proof.py` are module-level names each used by one function only | 3 | 0 | 0 | 0 | 0 | 0 | 40 | 14 | 28 | 5916 | 241525 | 52807 | 0.22 | unknown | unknown | unknown | unknown |  |  | full |
| Leaky Scope: Move Statements into Function — `NOTE` in `skills/tdd/scripts/veri/replacement_proof.py` is used only by `bail_unproven`, so it could move inside that function | 3 | 0 | 0 | 0 | 0 | 0 | 38 | 18 | 36 | 5048 | 335133 | 51325 | 0.21 | unknown | unknown | unknown | unknown |  |  | full |
| Magic Literal: Replace Magic Literal — the repository root `"."` is written out at each `run_dir.ledger(".", n)` call in `skills/tdd/scripts/veri/replacement_proof.py` | 1 | 0 | 0 | 0 | 0 | 0 | 9 | 4 | 8 | 1045 | 54027 | 10220 | 0.04 | unknown | unknown | unknown | unknown |  |  | full |
| Magic Literal: Replace Magic Literal — the current-directory string `"."` is written out in `ready_group`, `record_proof`, `rebuilt`, `append_rebuilds` and `main` of `skills/tdd/scripts/veri/replacement_proof.py`; name it once (not applied: it is not duplication removal against code this step wrote) | 1 | 0 | 0 | 0 | 0 | 0 | 8 | 4 | 8 | 928 | 55202 | 12144 | 0.05 | unknown | unknown | unknown | unknown |  |  | full |
| Large Module: Extract Class — move the argument checking (`Refusal`, `Arguments`, `arguments()`) out of `skills/tdd/scripts/veri/build_develop_prompt.py`, now 401 lines, into its own module | 3 | 0 | 0 | 0 | 0 | 0 | 72 | 27 | 46 | 11131 | 764599 | 90183 | 0.41 | unknown | unknown | unknown | unknown |  |  | full |
| Long Function: Extract Function — pull the per-phase argument-name table out of `arguments()` in `skills/tdd/scripts/veri/build_develop_prompt.py` | 3 | 0 | 0 | 0 | 0 | 0 | 39 | 14 | 28 | 5592 | 262880 | 57525 | 0.23 | unknown | unknown | unknown | unknown |  |  | full |
| fix the branch checks failure (`make test PY_SELECT='-m tree_audit'`), without loosening either guard: `skills/tdd/scripts/tests/py/test_fast_tier_guard.py` — FAILED test_the_guard_with_the_real_exemption_table_finds_no_offence_in_the_fast_tier_as_committed_and_names_a_planted_one_by_file_and_line, test_1641_a_real_exemption_keyed_relative_to_tests_py_is_not_reported_stale_by_any_case_that_reads_the_real_table and test_every_guard_clean_pytest_file_lives_under_tests_py_unit_and_every_file_the_guard_names_stays_outside_it: `unit/test_replacement_proof.py` lines 87, 121, 158, 278 and 316 among others are reported as "runs a nested suite"; `skills/tdd/scripts/tests/py/unit/test_veri_interface_index.py` — FAILED test_every_module_is_in_exactly_one_group_of_the_index: modules in no group of veri/README.md: develop_arguments, and FAILED test_no_group_imports_against_the_directions_the_index_states: build_develop_prompt -> develop_arguments, replacement_proof -> verify_branch ⟦suite-repair⟧ ⟦criterion 4⟧ | 7 | 2 | 0 | 0 | 0 | 0 | 237 | 96 | 108 | 34765 | 2168104 | 441277 | 1.86 | 1453 | 1/2 | 0/5 | nothing-left |  |  | full |
| fix the weak-assertion case skills/tdd/scripts/tests/py/test_replacement_proof.py::test_6324_files_prints_the_non_test_files_the_group_replacement_commits_added_and_still_at_head_and_probes_nothing: the fake `git diff-tree` returns only added paths whatever its flags, so dropping `--diff-filter=A` would list modified old files such as `existing.py` as component files and the case would stay green; edit only that case, no production code ⟦test-quality⟧ ⟦diff-checked⟧ ⟦added⟧ ⟦criterion 4⟧ | 2 | 1 | 0 | 0 | 0 | 0 | 31 | 15 | 26 | 4540 | 250178 | 40495 | 0.17 | 368 | n/a | n/a | n/a |  |  | full |
| fix the weak-assertion case skills/tdd/scripts/tests/py/test_replacement_proof.py::test_6324_case_a_replacement_commit_added_that_is_gone_at_head_is_not_run_and_rows_red_on_the_rest_exit_0: the stubbed probe answers red when no case id is passed (`all([])`), so a bug that drops the kept case along with the gone one, running nothing and letting every row survive for real, would pass; edit only that case, no production code ⟦test-quality⟧ ⟦diff-checked⟧ ⟦added⟧ ⟦criterion 4⟧ | 2 | 1 | 0 | 0 | 0 | 0 | 28 | 11 | 22 | 4097 | 210322 | 41567 | 0.17 | 344 | n/a | n/a | n/a |  |  | full |
| fix the implementation-coupled case skills/tdd/scripts/tests/py/unit/test_build_develop_prompt.py::test_main_refuses_no_argument_an_unknown_phase_a_short_count_an_unknown_revise_phase_and_a_missing_fast_cmd_with_exit_2_and_its_message_then_the_usage_line: its expected usage line and phase list are the module's own `USAGE` and `WANT_PHASES`; edit only that case, no production code ⟦test-quality⟧ ⟦diff-checked⟧ ⟦added⟧ ⟦criterion 4⟧ | 2 | 1 | 0 | 0 | 0 | 0 | 33 | 15 | 28 | 4916 | 256753 | 35617 | 0.16 | 225 | n/a | n/a | n/a |  |  | full |
| fix what verify-branch rejected: UNPINNED: the five-break floor counts distinct breaks, so repeated `MUTANT:` rows do not satisfy `VERI_SURROUND_MUTANTS` or record the group as proven (the code currently gets this wrong) ⟦passes-at-base⟧ ⟦branch-repair⟧ ⟦criterion 4⟧ | 2 | 0 | 0 | 0 | 0 | 0 | 48 | 16 | 24 | 6826 | 273429 | 67208 | 0.39 | unknown | 1/2 | unknown | unknown |  |  | full |

The figure comparable across runs is turns, the same measurement on any model; dollars are not comparable, the same measurement only at the same VERI_MODEL, VERI_MODEL_DEVELOPER, VERI_MODEL_VERIFIER, VERI_MODEL_REVISE and VERI_MODEL_REVISE_GREEN.

#### By refactor pass

| step | pass | refactor | stopped | verdict | revise | wall s | $ |
| --- | ---: | ---: | --- | --- | ---: | ---: | ---: |
| `replacement-proof.sh <n>` exits 2 with one stderr line, no probe run, when no group is ready to prove, a group being ready when its `⟦replacement⟧` steps are all done and its `⟦phases: migrate, contract-b⟧` step is the open one; one parametrized case over a ledger with no open migrate step of a replacement group and one whose group still has an open `⟦replacement⟧` step; the new script comes with its no-argument usage line and exit 2, its entry in `skills/tdd/SCRIPTS.md` and its line in `skills/tdd/scripts/veri/README.md` ⟦criterion 1⟧ | 1 | 0/5 | nothing-left | skipped | 0 | 13 | 0.07 |
| For a ready group `replacement-proof.sh <n>` exits 0 when every `MUTANT:` row of the leaf's report goes red: the report is read out of `.tdd/develop-breaks.out` as `extract_result.py` reads a leaf's output, and its rows run through `surround_mutants.py`'s own row reading and probing against the pytest files that the own commits of the group's `⟦replacement⟧` steps added cases to, through the repo's `veri: one test file:` command; the case's table holds `VERI_SURROUND_MUTANTS` rows, and it asserts the exit, not how the cases are named to the runner ⟦criterion 1⟧ | 1 | 0/5 | nothing-left | skipped | 0 | 20 | 0.12 |
| `replacement-proof.sh <n>` exits 1 when a row survived the component's own cases, its stdout naming each surviving row, and records no proof ⟦criterion 1⟧ | 1 | 0/5 | nothing-left | skipped | 0 | 13 | 0.08 |
| `replacement-proof.sh <n>` exits 1 when every row that could be applied went red but they are fewer than `VERI_SURROUND_MUTANTS`, its last line `short <k> of <N>`, and records no proof ⟦criterion 1⟧ | 1 | 1/5 | nothing-structural | PASS | 0 | 128 | 0.28 |
| `replacement-proof.sh <n>` exits 1, the row named as survived, when only a pin goes red on it: the rows run against the cases the `⟦replacement⟧` steps' own commits added, each by its `<file>::<case>` id, never a case of the group's `⟦phases: seam,surround⟧` step, one in the same pytest file included ⟦criterion 1⟧ | 1 | 0/5 | nothing-left | skipped | 0 | 16 | 0.10 |
| A case that a `⟦replacement⟧` step's commit added and that is no longer at `HEAD` is not run by `replacement-proof.sh <n>`, so a table whose rows all go red on the cases left still exits 0 ⟦criterion 1⟧ | 1 | 0/5 | nothing-left | skipped | 0 | 20 | 0.10 |
| When `replacement-proof.sh <n>` exits 0 it records the group as proven: the mark `ledger.mark("proof", "done")` ends the group's migrate line and the ledger is committed, so a resumed run reads it ⟦criterion 1⟧ | 1 | 0/5 | nothing-left | skipped | 0 | 16 | 0.12 |
| `replacement-proof.sh <n>` exits 2, no proof recorded, when the rows give no answer; one parametrized case over a report that cannot be read, a table of which no row can be applied, and a row `mutation-probe.sh` answers 2 ⟦criterion 1⟧ | 1 | 1/5 | nothing-structural | PASS | 0 | 135 | 0.28 |
| `replacement-proof.sh <n>` runs a JS or Go test file that a group's `⟦replacement⟧` steps added cases to as the whole file, once per row, since the `veri: one test file:` command takes no case id there ⟦criterion 1⟧ | 1 | 0/5 | nothing-left | skipped | 0 | 12 | 0.08 |
| `replacement-proof.sh <n>` exits 2 with one stderr line naming the file, no probe run, when such a JS or Go file also holds a case the group's `⟦phases: seam,surround⟧` step added, so a pin never counts as the component's own case ⟦criterion 1⟧ | 1 | 0/5 | nothing-left | skipped | 0 | 17 | 0.10 |
| `classify-bail.sh replacement-unproven` prints `process`; the cause is added to `skills/tdd/scripts/veri/classify_bail.py`, to the `bail` line of `skills/tdd/scripts/veri/event_table.py` and to the `bail` row of `skills/tdd/JOURNAL.md`, which the committed cases of `unit/test_event_table.py` hold equal ⟦criterion 2⟧ | 1 | 0/5 | nothing-left | skipped | 0 | 10 | 0.06 |
| When rows survived in a group that has had no rebuild round, `replacement-proof.sh <n>` appends one rebuild pair per surviving row directly before the group's migrate step, in one `plan:` commit made through `add_ledger_step.add` so `ledger-growth.sh` accepts it: a `⟦diff-checked⟧` step that removes the code behind the row, then a `⟦replacement⟧` step that builds that behaviour, each naming the row's file, old text and new text on one line with the ledger's own marks neutralised as `verify_branch.unmarked` does, both with the migrate step's criterion; it still exits 1 and starts no bail ⟦criterion 2⟧ | 1 | 0/5 | nothing-left | skipped | 0 | 29 | 0.15 |
| `replacement-proof.sh <n>` exits 2 when it could not append a surviving row's rebuild pair, committing nothing: `append_rebuilds` ignores a non-zero return from `add_ledger_step.add`, so `replacement-proof.sh` would not answer 2 for a rebuild pair it could not append (for example while a verifier is running) ⟦added⟧ ⟦criterion 1⟧ | 1 | 0/5 | nothing-left | skipped | 0 | 15 | 0.10 |
| When a row survives in a group whose ledger steps already hold a rebuild pair, `replacement-proof.sh <n>` calls `bail.sh <n> replacement-unproven` with a note naming each surviving row, appends no step and exits 1; one parametrized case, the second row a ledger whose rebuild pair belongs to an earlier group, where the pair is appended and no bail made ⟦criterion 2⟧ | 1 | 0/5 | nothing-left | skipped | 0 | 33 | 0.16 |
| `replacement-proof.sh <n>` reads only the ready group's own steps, those from the nearest `⟦phases: seam,surround⟧` step before its open migrate step, so its rows never run against an earlier group's cases nor are its files refused for an earlier group's pins: `ready_group` takes the `⟦replacement⟧` and surround steps of every group before the open migrate step, so a later group's proof also runs an earlier group's cases and checks them against earlier pins ⟦added⟧ ⟦criterion 1⟧ | 1 | 0/5 | nothing-left | skipped | 0 | 23 | 0.15 |
| `run-step.sh` stops on `seam=none code=1 reason=unproven next=LEGACY.md`, calling no stage, when the open step is the `⟦phases: migrate, contract-b⟧` step of a replacement group (a `⟦replacement⟧` step stands between it and the nearest `⟦phases: seam,surround⟧` step before it) and its line carries no recorded proof ⟦criterion 2⟧ | 1 | 0/5 | nothing-left | skipped | 0 | 20 | 0.10 |
| In a run whose ledger holds a `⟦replacement⟧` step (`ledger.has_kind`), a `verify-branch` REJECT makes `verify-branch.sh` append, for each `UNPINNED:` line, a rebuild pair in place of the one `⟦passes-at-base⟧` step: a `⟦diff-checked⟧ ⟦branch-repair⟧` step that removes the code of that behaviour, then a `⟦replacement⟧ ⟦branch-repair⟧` step that builds it again, no step carrying `⟦passes-at-base⟧`, all in the one `plan: verify-branch repair step` commit; a run with no such step appends what it does today, as the committed `test_6164_each_branch_repair_step_of_two_unpinned_lines_carries_passes_at_base_in_its_trailing_marks` pins ⟦criterion 3⟧ | 1 | 1/5 | nothing-structural | PASS | 1 | 276 | 0.51 |
| `replacement-proof.sh <n> --files` prints, one per line, the non-test files that the own commits of the ready group's `⟦replacement⟧` steps added and that are still at `HEAD`, runs no probe and exits 0: the files the `develop-breaks` prompt names ⟦criterion 4⟧ | 1 | 0/5 | nothing-left | skipped | 0 | 30 | 0.18 |
| `build-develop-prompt.sh breaks <spec-file> <step-text> <test-cmd> <component-files>` renders `skills/tdd/scripts/prompts/develop-breaks.md`, created here with the shared slot, the step and the component's files in it and a declared report format of `MUTANT:` lines with no suite owed; the same step adds the `## skills/tdd/scripts/prompts/develop-breaks.md` section, holding this issue's three BR rows, to `skills/tdd/scripts/prompts/REQUIREMENTS.md`, so the new prompt is a listed unit that only owes its grade until its skill-edit step ⟦criterion 4⟧ | 1 | 0/5 | nothing-left | skipped | 0 | 19 | 0.12 |
| fix the branch checks failure (`make test PY_SELECT='-m tree_audit'`), without loosening either guard: `skills/tdd/scripts/tests/py/test_fast_tier_guard.py` — FAILED test_the_guard_with_the_real_exemption_table_finds_no_offence_in_the_fast_tier_as_committed_and_names_a_planted_one_by_file_and_line, test_1641_a_real_exemption_keyed_relative_to_tests_py_is_not_reported_stale_by_any_case_that_reads_the_real_table and test_every_guard_clean_pytest_file_lives_under_tests_py_unit_and_every_file_the_guard_names_stays_outside_it: `unit/test_replacement_proof.py` lines 87, 121, 158, 278 and 316 among others are reported as "runs a nested suite"; `skills/tdd/scripts/tests/py/unit/test_veri_interface_index.py` — FAILED test_every_module_is_in_exactly_one_group_of_the_index: modules in no group of veri/README.md: develop_arguments, and FAILED test_no_group_imports_against_the_directions_the_index_states: build_develop_prompt -> develop_arguments, replacement_proof -> verify_branch ⟦suite-repair⟧ ⟦criterion 4⟧ | 1 | 0/5 | nothing-left | skipped | 0 | 24 | 0.19 |

#### Structural pass

Stopped: nothing-structural

#### Refactor totals

| step | passes | transforms | landed nothing | stopped |
| --- | ---: | ---: | ---: | --- |
| `replacement-proof.sh <n>` exits 2 with one stderr line, no probe run, when no group is ready to prove, a group being ready when its `⟦replacement⟧` steps are all done and its `⟦phases: migrate, contract-b⟧` step is the open one; one parametrized case over a ledger with no open migrate step of a replacement group and one whose group still has an open `⟦replacement⟧` step; the new script comes with its no-argument usage line and exit 2, its entry in `skills/tdd/SCRIPTS.md` and its line in `skills/tdd/scripts/veri/README.md` ⟦criterion 1⟧ | 1 | 0 | 1 | nothing-left 1 |
| For a ready group `replacement-proof.sh <n>` exits 0 when every `MUTANT:` row of the leaf's report goes red: the report is read out of `.tdd/develop-breaks.out` as `extract_result.py` reads a leaf's output, and its rows run through `surround_mutants.py`'s own row reading and probing against the pytest files that the own commits of the group's `⟦replacement⟧` steps added cases to, through the repo's `veri: one test file:` command; the case's table holds `VERI_SURROUND_MUTANTS` rows, and it asserts the exit, not how the cases are named to the runner ⟦criterion 1⟧ | 1 | 0 | 1 | nothing-left 1 |
| `replacement-proof.sh <n>` exits 1 when a row survived the component's own cases, its stdout naming each surviving row, and records no proof ⟦criterion 1⟧ | 1 | 0 | 1 | nothing-left 1 |
| `replacement-proof.sh <n>` exits 1 when every row that could be applied went red but they are fewer than `VERI_SURROUND_MUTANTS`, its last line `short <k> of <N>`, and records no proof ⟦criterion 1⟧ | 1 | 1 | 0 | nothing-structural 1 |
| `replacement-proof.sh <n>` exits 1, the row named as survived, when only a pin goes red on it: the rows run against the cases the `⟦replacement⟧` steps' own commits added, each by its `<file>::<case>` id, never a case of the group's `⟦phases: seam,surround⟧` step, one in the same pytest file included ⟦criterion 1⟧ | 1 | 0 | 1 | nothing-left 1 |
| A case that a `⟦replacement⟧` step's commit added and that is no longer at `HEAD` is not run by `replacement-proof.sh <n>`, so a table whose rows all go red on the cases left still exits 0 ⟦criterion 1⟧ | 1 | 0 | 1 | nothing-left 1 |
| When `replacement-proof.sh <n>` exits 0 it records the group as proven: the mark `ledger.mark("proof", "done")` ends the group's migrate line and the ledger is committed, so a resumed run reads it ⟦criterion 1⟧ | 1 | 0 | 1 | nothing-left 1 |
| `replacement-proof.sh <n>` exits 2, no proof recorded, when the rows give no answer; one parametrized case over a report that cannot be read, a table of which no row can be applied, and a row `mutation-probe.sh` answers 2 ⟦criterion 1⟧ | 1 | 1 | 0 | nothing-structural 1 |
| `replacement-proof.sh <n>` runs a JS or Go test file that a group's `⟦replacement⟧` steps added cases to as the whole file, once per row, since the `veri: one test file:` command takes no case id there ⟦criterion 1⟧ | 1 | 0 | 1 | nothing-left 1 |
| `replacement-proof.sh <n>` exits 2 with one stderr line naming the file, no probe run, when such a JS or Go file also holds a case the group's `⟦phases: seam,surround⟧` step added, so a pin never counts as the component's own case ⟦criterion 1⟧ | 1 | 0 | 1 | nothing-left 1 |
| `classify-bail.sh replacement-unproven` prints `process`; the cause is added to `skills/tdd/scripts/veri/classify_bail.py`, to the `bail` line of `skills/tdd/scripts/veri/event_table.py` and to the `bail` row of `skills/tdd/JOURNAL.md`, which the committed cases of `unit/test_event_table.py` hold equal ⟦criterion 2⟧ | 1 | 0 | 1 | nothing-left 1 |
| When rows survived in a group that has had no rebuild round, `replacement-proof.sh <n>` appends one rebuild pair per surviving row directly before the group's migrate step, in one `plan:` commit made through `add_ledger_step.add` so `ledger-growth.sh` accepts it: a `⟦diff-checked⟧` step that removes the code behind the row, then a `⟦replacement⟧` step that builds that behaviour, each naming the row's file, old text and new text on one line with the ledger's own marks neutralised as `verify_branch.unmarked` does, both with the migrate step's criterion; it still exits 1 and starts no bail ⟦criterion 2⟧ | 1 | 0 | 1 | nothing-left 1 |
| `replacement-proof.sh <n>` exits 2 when it could not append a surviving row's rebuild pair, committing nothing: `append_rebuilds` ignores a non-zero return from `add_ledger_step.add`, so `replacement-proof.sh` would not answer 2 for a rebuild pair it could not append (for example while a verifier is running) ⟦added⟧ ⟦criterion 1⟧ | 1 | 0 | 1 | nothing-left 1 |
| When a row survives in a group whose ledger steps already hold a rebuild pair, `replacement-proof.sh <n>` calls `bail.sh <n> replacement-unproven` with a note naming each surviving row, appends no step and exits 1; one parametrized case, the second row a ledger whose rebuild pair belongs to an earlier group, where the pair is appended and no bail made ⟦criterion 2⟧ | 1 | 0 | 1 | nothing-left 1 |
| `replacement-proof.sh <n>` reads only the ready group's own steps, those from the nearest `⟦phases: seam,surround⟧` step before its open migrate step, so its rows never run against an earlier group's cases nor are its files refused for an earlier group's pins: `ready_group` takes the `⟦replacement⟧` and surround steps of every group before the open migrate step, so a later group's proof also runs an earlier group's cases and checks them against earlier pins ⟦added⟧ ⟦criterion 1⟧ | 1 | 0 | 1 | nothing-left 1 |
| `run-step.sh` stops on `seam=none code=1 reason=unproven next=LEGACY.md`, calling no stage, when the open step is the `⟦phases: migrate, contract-b⟧` step of a replacement group (a `⟦replacement⟧` step stands between it and the nearest `⟦phases: seam,surround⟧` step before it) and its line carries no recorded proof ⟦criterion 2⟧ | 1 | 0 | 1 | nothing-left 1 |
| In a run whose ledger holds a `⟦replacement⟧` step (`ledger.has_kind`), a `verify-branch` REJECT makes `verify-branch.sh` append, for each `UNPINNED:` line, a rebuild pair in place of the one `⟦passes-at-base⟧` step: a `⟦diff-checked⟧ ⟦branch-repair⟧` step that removes the code of that behaviour, then a `⟦replacement⟧ ⟦branch-repair⟧` step that builds it again, no step carrying `⟦passes-at-base⟧`, all in the one `plan: verify-branch repair step` commit; a run with no such step appends what it does today, as the committed `test_6164_each_branch_repair_step_of_two_unpinned_lines_carries_passes_at_base_in_its_trailing_marks` pins ⟦criterion 3⟧ | 1 | 1 | 0 | nothing-structural 1 |
| `replacement-proof.sh <n> --files` prints, one per line, the non-test files that the own commits of the ready group's `⟦replacement⟧` steps added and that are still at `HEAD`, runs no probe and exits 0: the files the `develop-breaks` prompt names ⟦criterion 4⟧ | 1 | 0 | 1 | nothing-left 1 |
| `build-develop-prompt.sh breaks <spec-file> <step-text> <test-cmd> <component-files>` renders `skills/tdd/scripts/prompts/develop-breaks.md`, created here with the shared slot, the step and the component's files in it and a declared report format of `MUTANT:` lines with no suite owed; the same step adds the `## skills/tdd/scripts/prompts/develop-breaks.md` section, holding this issue's three BR rows, to `skills/tdd/scripts/prompts/REQUIREMENTS.md`, so the new prompt is a listed unit that only owes its grade until its skill-edit step ⟦criterion 4⟧ | 1 | 0 | 1 | nothing-left 1 |
| fix the branch checks failure (`make test PY_SELECT='-m tree_audit'`), without loosening either guard: `skills/tdd/scripts/tests/py/test_fast_tier_guard.py` — FAILED test_the_guard_with_the_real_exemption_table_finds_no_offence_in_the_fast_tier_as_committed_and_names_a_planted_one_by_file_and_line, test_1641_a_real_exemption_keyed_relative_to_tests_py_is_not_reported_stale_by_any_case_that_reads_the_real_table and test_every_guard_clean_pytest_file_lives_under_tests_py_unit_and_every_file_the_guard_names_stays_outside_it: `unit/test_replacement_proof.py` lines 87, 121, 158, 278 and 316 among others are reported as "runs a nested suite"; `skills/tdd/scripts/tests/py/unit/test_veri_interface_index.py` — FAILED test_every_module_is_in_exactly_one_group_of_the_index: modules in no group of veri/README.md: develop_arguments, and FAILED test_no_group_imports_against_the_directions_the_index_states: build_develop_prompt -> develop_arguments, replacement_proof -> verify_branch ⟦suite-repair⟧ ⟦criterion 4⟧ | 1 | 0 | 1 | nothing-left 1 |
| issue | 21 | ? | ? | nothing-left 17, nothing-structural 4 |

#### Test-command seconds, by tier

| tier | run 1 s | run 2 s | run 3 s | run 4 s | run 5 s | run 6 s | run 7 s | run 8 s | run 9 s | run 10 s | run 11 s | run 12 s | run 13 s | run 14 s | run 15 s | run 16 s | run 17 s | run 18 s | run 19 s | run 20 s | run 21 s | run 22 s | run 23 s | run 24 s | run 25 s | run 26 s | run 27 s | run 28 s | run 29 s | run 30 s | run 31 s | run 32 s | run 33 s | run 34 s | run 35 s | run 36 s | run 37 s | run 38 s | run 39 s | run 40 s | run 41 s | run 42 s | run 43 s | run 44 s | run 45 s | run 46 s | run 47 s | run 48 s | run 49 s | run 50 s | run 51 s | run 52 s | run 53 s | run 54 s | run 55 s | run 56 s | run 57 s | run 58 s | run 59 s | run 60 s | run 61 s | run 62 s | run 63 s | run 64 s | run 65 s | run 66 s | run 67 s | run 68 s | run 69 s | run 70 s | run 71 s | run 72 s | run 73 s | run 74 s | run 75 s | run 76 s | run 77 s | run 78 s | run 79 s | run 80 s | run 81 s | run 82 s | run 83 s | run 84 s | run 85 s | run 86 s | run 87 s | run 88 s | run 89 s | run 90 s | run 91 s | run 92 s | run 93 s | run 94 s | run 95 s | run 96 s | run 97 s | run 98 s | run 99 s | run 100 s | run 101 s | run 102 s | run 103 s | run 104 s | run 105 s | run 106 s | run 107 s | run 108 s | run 109 s | run 110 s | run 111 s | run 112 s | run 113 s | run 114 s | run 115 s | run 116 s | run 117 s | run 118 s | run 119 s | run 120 s | run 121 s | run 122 s | run 123 s | run 124 s | run 125 s | run 126 s | run 127 s | run 128 s | run 129 s | run 130 s | run 131 s | run 132 s | run 133 s | run 134 s | run 135 s | run 136 s | run 137 s | run 138 s | run 139 s | run 140 s | run 141 s | run 142 s | run 143 s | run 144 s | run 145 s | run 146 s | run 147 s | run 148 s | run 149 s | run 150 s | run 151 s | run 152 s | run 153 s | run 154 s | run 155 s | run 156 s | run 157 s | run 158 s | run 159 s | run 160 s | run 161 s | run 162 s | run 163 s | run 164 s | run 165 s | run 166 s | run 167 s | run 168 s | run 169 s | run 170 s | run 171 s | run 172 s |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| changed | 9 | 6 | 31 | 56 | 31 | 10 | 9 | 34 | 61 | 33 | 16 | 12 | 33 | 59 | 33 | 12 | 14 | 41 | 69 | 0 | 8 | 8 | 13 | 12 | 10 | 11 | 15 | 10 | 57 | 205 | 0 | 8 | 7 | 9 | 11 | 0 | 8 | 8 | 33 | 32 | 61 | 0 | 11 | 10 | 15 | 12 | 0 | 8 | 13 | 11 | 10 | 11 | 15 | 0 | 13 | 12 | 14 | 14 | 0 | 13 | 15 | 45 | 97 | 41 | 18 | 17 | 15 | 13 | 13 | 95 | 16 | 13 | 13 | 14 | 0 | 14 | 13 | 11 | 14 | 0 | 14 | 11 | 14 | 15 | 0 | 16 | 17 | 0 | 4 | 16 | 15 | 12 | 16 | 0 | 13 | 14 | 11 | 11 | 12 | 0 | 11 | 8 | 10 | 12 | 12 | 0 | 12 | 18 | 9 | 15 | 12 | 11 | 11 | 32 | 60 | 0 | 14 | 110 | 12 | 11 | 24 | 11 | 12 | 50 | 96 | 47 | 30 | 120 | 20 | 38 | 123 | 23 | 43 | 131 | 9 | 8 | 9 | 8 | 8 | 7 | 9 | 8 | 8 | 9 | 9 | 8 | 9 | 8 | 8 | 8 | 15 | 15 | 50 | 15 | 17 | 20 | 14 | 13 | 25 | 21 | 27 | 32 | 30 | 28 | 26 | 14 | 124 | 10 | 124 | 11 | 11 | 10 |
| fast | 44 | 90 | 0 | 52 | 78 | 0 | 51 | 91 | 0 | 59 | 102 | 0 | 53 | 55 | 61 | 91 | 0 | 57 | 99 | 0 | 47 | 75 | 0 | 50 | 45 | 84 | 0 | 57 | 91 | 0 | 53 | 53 | 85 | 0 | 60 | 96 | 0 | 72 | 119 | 0 | 62 | 62 | 57 | 99 | 0 | 56 | 90 | 0 | 52 | 101 | 0 | 66 | 113 | 0 | 62 | 103 | 0 | 55 | 50 | 81 | 0 | 55 | 93 | 0 | 59 | 66 | 51 | 48 | 83 | 0 | 58 | 66 | 54 | 60 | 65 | 91 | 0 | 55 | 59 | 52 | 50 | 57 | 55 | 54 | 51 | 59 | 55 | 64 | 46 | 50 | 57 | 94 | 0 | 58 | 48 | 45 | 46 | 45 | 46 |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |
| target | 3 | 3 | 3 | 4 | 4 | 3 | 2 | 3 | 3 | 3 | 4 | 3 | 4 | 4 | 4 | 4 | 4 | 3 | 2 | 3 | 3 | 4 | 5 |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |

#### Stages

| stage | runs | ok | failed | no answer | nothing | unended | wall s |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| preflight | 3 | 3 | 0 | 0 | 0 | 0 | 434 |
| baseline | 3 | 3 | 0 | 0 | 0 | 0 | 312 |
| plan | 1 | 1 | 0 | 0 | 0 | 0 | 170 |
| push | 55 | 55 | 0 | 0 | 0 | 0 | 115 |
| draft-pr | 1 | 1 | 0 | 0 | 0 | 0 | 2 |
| rebase | 12 | 1 | 0 | 7 | 4 | 0 | 18 |
| refactor-loop | 20 | 20 | 0 | 0 | 0 | 0 | 1510 |
| structural | 1 | 1 | 0 | 0 | 0 | 0 | 1455 |
| branch-checks | 3 | 2 | 1 | 0 | 0 | 0 | 378 |

#### Total

| run | turns | input | output | cache read | cache creation | $ |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| total | 1745 | 2542 | 819980 | 44221588 | 7413537 | 70.86 (estimate) |

Not counted: the CI wait after readying and `pr-finish.sh`, which run after this report is committed.

#### Green rejects

| step | attempt | route | check | reason |
| --- | ---: | --- | ---: | --- |
| `replacement-proof.sh <n>` exits 1, the row named as survived, when only a pin goes red on it: the rows run against the cases the `⟦replacement⟧` steps' own commits added, each by its `<file>::<case>` id, never a case of the group's `⟦phases: seam,surround⟧` step, one in the same pytest file included ⟦criterion 1⟧ | 1 | revise | 3 | Target, `make unit` and covering files are green, but `cases_added` (skills/tdd/scripts/veri/replacement_proof.py:29-35) drops the class from a method case's id (`file::test_new` instead of `file::TestNew::test_new`), so with real pytest every row is `no-answer` and `replacement-proof.sh` exits 0, proving a group whose breaks were never run against its cases. |
| When a row survives in a group whose ledger steps already hold a rebuild pair, `replacement-proof.sh <n>` calls `bail.sh <n> replacement-unproven` with a note naming each surviving row, appends no step and exits 1; one parametrized case, the second row a ledger whose rebuild pair belongs to an earlier group, where the pair is appended and no bail made ⟦criterion 2⟧ | 1 | revise |  | Tests are green, but `discarded-exit.sh` flags `skills/tdd/scripts/veri/replacement_proof.py:63`, where `bail_unproven` ignores the exit status of `bail.sh` and the spec does not allow that, so a failed bail would still be reported as exit 1. |

Green rejects by route: revise 2
Green rejects by check: 3 1, unnamed 1

#### Launch cost, by role

| role | model | leaves | first-turn cache creation | first-turn cache read | first-turn input |
| --- | --- | ---: | ---: | ---: | ---: |
| grader | claude-sonnet-5-5 | 22 | 283329 | 89128 | 44 |
| verifier | claude-sonnet-5-6 | 73 | 959263 | 511336 | 146 |
| developer | claude-sonnet-5-6 | 96 | 1003926 | 621622 | 192 |
| developer | claude-opus-5-6 | 9 | 137405 | 12290 | 18 |
| author | claude-sonnet-5-6 | 4 | 108772 | 19830 | 8 |

Gradings: 8, PASS 4, REJECT 4, cost $0.80, efforts default
