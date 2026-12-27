### 📊 Metrics — issue 6324

Wall time for the issue: 35996 s, summed over the run's launches, without the time between them.
Seconds the machine was not running inside that span: 0 s, excluded from it.
Steps done: 60 of 60 planned.
GitHub calls: 765; largest kinds: GET repos/{owner}/{repo}/issues/{n} 161, POST repos/{owner}/{repo}/issues/{n}/comments 105, GET repos/{owner}/{repo}/issues/{n}/comments?per_page={v}&page={v} 96
Outcome: the run bailed — branch-rejected, a process failure.
Lane: ready-for-agent
Bail: 1798299052 revise-exhausted
Bail: 1798322409 needs-user
Bail: 1798328207 branch-rejected
Bail: 1798331402 branch-rejected
Bail: 1798334720 branch-rejected
Cost is every leaf of the run, and the conductor own spending.
Conductor own spending: $29.63 over 331 turns, in 6 sessions, on opus (estimate).
The Conductor own spending figure is estimated: the output tokens of a session without a result record are not yet known.
Conductor context: first turn 22131 tokens, largest 253458 tokens
Conductor context: first turn 22131 tokens, largest 139530 tokens
Conductor context: first turn 22133 tokens, largest 363579 tokens
Conductor context: first turn 22127 tokens, largest 169168 tokens
Conductor context: first turn 22127 tokens, largest 179503 tokens
Conductor context: first turn 22127 tokens, largest 223214 tokens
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
| 36 | $0.21 | 22133 |
| 37 | $-0.12 | 27619 |
| 38 | $-0.13 | 32308 |
| 39 | $0.24 | 49151 |
| 40 | $-0.04 | 56163 |
| 41 | $-0.18 | 57794 |
| 42 | $-0.10 | 61966 |
| 43 | $-0.14 | 65055 |
| 44 | $0.20 | 79004 |
| 45 | $-0.06 | 83438 |
| 46 | $0.02 | 90313 |
| 47 | $-0.15 | 91668 |
| 48 | $-0.13 | 92975 |
| 49 | $-0.16 | 93546 |
| 50 | $-0.15 | 94406 |
| 51 | $-0.16 | 95068 |
| 52 | $-0.12 | 96857 |
| 53 | $-0.15 | 97441 |
| 54 | $-0.16 | 97984 |
| 55 | $-0.15 | 98550 |
| 56 | $-0.15 | 99093 |
| 57 | $-0.15 | 99665 |
| 58 | $-0.14 | 100776 |
| 59 | $0.22 | 113345 |
| 60 | $0.01 | 118621 |
| 61 | $0.26 | 131917 |
| 62 | $0.24 | 143885 |
| 63 | $0.00 | 147336 |
| 64 | $0.05 | 152158 |
| 65 | $-0.03 | 153876 |
| 66 | $-0.06 | 154794 |
| 67 | $-0.07 | 155419 |
| 68 | $0.06 | 160192 |
| 69 | $-0.02 | 162058 |
| 70 | $-0.04 | 162957 |
| 71 | $-0.07 | 163232 |
| 72 | $-0.05 | 163987 |
| 73 | $0.01 | 166516 |
| 74 | $-0.06 | 166835 |
| 75 | $-0.05 | 167329 |
| 76 | $0.17 | 175105 |
| 77 | $-0.02 | 176351 |
| 78 | $-0.02 | 177375 |
| 79 | $-0.04 | 177737 |
| 80 | $-0.04 | 178053 |
| 81 | $0.02 | 180204 |
| 82 | $0.00 | 181772 |
| 83 | $0.00 | 183115 |
| 84 | $0.00 | 184564 |
| 85 | $-0.03 | 184977 |
| 86 | $-0.02 | 185552 |
| 87 | $0.30 | 197022 |
| 88 | $0.20 | 204147 |
| 89 | $0.12 | 208613 |
| 90 | $0.02 | 209313 |
| 91 | $0.06 | 211358 |
| 92 | $0.17 | 217206 |
| 93 | $0.16 | 222026 |
| 94 | $0.12 | 225533 |
| 95 | $0.16 | 230017 |
| 96 | $0.09 | 232086 |
| 97 | $0.19 | 237533 |
| 98 | $0.09 | 238927 |
| 99 | $0.15 | 242573 |
| 100 | $0.17 | 246684 |
| 101 | $0.15 | 249860 |
| 102 | $0.19 | 254490 |
| 103 | $0.12 | 256315 |
| 104 | $0.20 | 260637 |
| 105 | $0.27 | 267049 |
| 106 | $0.14 | 268855 |
| 107 | $0.13 | 270488 |
| 108 | $0.50 | 284134 |
| 109 | $0.25 | 288661 |
| 110 | $0.34 | 296161 |
| 111 | $0.17 | 297709 |
| 112 | $0.19 | 299591 |
| 113 | $0.21 | 302286 |
| 114 | $0.20 | 304082 |
| 115 | $0.51 | 316715 |
| 116 | $0.23 | 319067 |
| 117 | $0.22 | 320741 |
| 118 | $0.19 | 321772 |
| 119 | $0.21 | 323114 |
| 120 | $0.28 | 326961 |
| 121 | $0.36 | 332999 |
| 122 | $0.45 | 341944 |
| 123 | $0.61 | 355794 |
| 124 | $0.35 | 360044 |
| 125 | $0.30 | 362804 |
| 126 | $0.25 | 363579 |
| 127 | $0.29 | 22127 |
| 128 | $-0.03 | 27706 |
| 129 | $0.11 | 37754 |
| 130 | $0.06 | 45862 |
| 131 | $0.10 | 54755 |
| 132 | $-0.11 | 56008 |
| 133 | $0.02 | 61556 |
| 134 | $0.06 | 68579 |
| 135 | $0.04 | 74144 |
| 136 | $0.00 | 78294 |
| 137 | $-0.05 | 80561 |
| 138 | $-0.03 | 83402 |
| 139 | $0.09 | 89855 |
| 140 | $-0.01 | 92964 |
| 141 | $-0.05 | 94396 |
| 142 | $0.38 | 109973 |
| 143 | $0.16 | 117838 |
| 144 | $0.08 | 122283 |
| 145 | $0.18 | 130165 |
| 146 | $0.06 | 133431 |
| 147 | $0.36 | 146388 |
| 148 | $0.10 | 150212 |
| 149 | $0.06 | 152645 |
| 150 | $0.05 | 154492 |
| 151 | $0.08 | 157292 |
| 152 | $0.05 | 158904 |
| 153 | $0.05 | 160210 |
| 154 | $0.07 | 162643 |
| 155 | $0.09 | 165289 |
| 156 | $0.13 | 169168 |
| 157 | $0.26 | 22127 |
| 158 | $-0.04 | 28691 |
| 159 | $-0.01 | 36019 |
| 160 | $0.07 | 45414 |
| 161 | $0.06 | 54261 |
| 162 | $-0.14 | 55724 |
| 163 | $0.32 | 72873 |
| 164 | $0.17 | 83832 |
| 165 | $0.05 | 90197 |
| 166 | $-0.09 | 91786 |
| 167 | $0.28 | 105303 |
| 168 | $0.33 | 120207 |
| 169 | $0.01 | 123600 |
| 170 | $0.03 | 127259 |
| 171 | $0.15 | 134811 |
| 172 | $0.25 | 145414 |
| 173 | $0.01 | 147522 |
| 174 | $0.02 | 149788 |
| 175 | $0.02 | 151811 |
| 176 | $0.01 | 153683 |
| 177 | $0.00 | 154951 |
| 178 | $0.06 | 158127 |
| 179 | $0.28 | 168822 |
| 180 | $0.11 | 172824 |
| 181 | $0.04 | 174512 |
| 182 | $0.04 | 176156 |
| 183 | $0.10 | 179503 |
| 184 | $0.05 | 22127 |
| 185 | $0.19 | 27201 |
| 186 | $0.38 | 38507 |
| 187 | $0.60 | 56605 |
| 188 | $0.13 | 58066 |
| 189 | $0.14 | 59759 |
| 190 | $0.53 | 74324 |
| 191 | $0.30 | 80505 |
| 192 | $0.13 | 80863 |
| 193 | $0.15 | 81905 |
| 194 | $0.28 | 87263 |
| 195 | $0.19 | 89095 |
| 196 | $0.57 | 103625 |
| 197 | $0.68 | 121231 |
| 198 | $0.96 | 147179 |
| 199 | $0.27 | 148981 |
| 200 | $0.26 | 150170 |
| 201 | $0.38 | 155194 |
| 202 | $0.52 | 164810 |
| 203 | $0.65 | 178190 |
| 204 | $0.54 | 187413 |
| 205 | $0.43 | 192395 |
| 206 | $0.38 | 195536 |
| 207 | $0.42 | 199600 |
| 208 | $0.36 | 201501 |
| 209 | $0.37 | 203848 |
| 210 | $0.35 | 205271 |
| 211 | $0.52 | 212227 |
| 212 | $0.37 | 214021 |
| 213 | $0.43 | 217486 |
| 214 | $0.43 | 221066 |
| 215 | $0.37 | 222216 |
| 216 | $0.36 | 223214 |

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
| between | 167 | 25.07 |
| plan | 8 | 3.47 |
| untimed | 115 | 0.00 |
| refactor-loop | 9 | 0.20 |
| develop-red | 4 | -0.06 |
| verify-refactor | 2 | -0.18 |
| revise-green | 1 | -0.15 |
| develop-refactor | 2 | -0.21 |
| verify-red | 7 | -0.56 |
| develop-green | 4 | -0.25 |
| push | 1 | -0.02 |
| verify-diff | 3 | 0.27 |
| develop-diff | 1 | 0.19 |
| verify-transform | 1 | 0.16 |
| develop-structural | 1 | 0.09 |
| branch-checks | 1 | 0.20 |
| verify-green | 1 | 0.25 |
| structural | 1 | 0.43 |
| verify-branch | 2 | 0.73 |

Models requested: VERI_MODEL unset, VERI_MODEL_DEVELOPER unset, VERI_MODEL_VERIFIER unset, VERI_MODEL_REVISE unset, VERI_MODEL_REVISE_GREEN unset, VERI_EFFORT_VERIFIER unset; models that answered: claude-opus-5-6, claude-sonnet-5-5, claude-sonnet-5-6.

#### By phase

| phase | attempts | PASS | REJECT | kills | wall s | API s | turns | input | output | cache read | cache creation | $ |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| contradiction | 12 | 0 | 0 | 0 | 76 | 51 | 12 | 24 | 7567 | 13218 | 78765 | 0.27 |
| plan | 10 | 5 | 5 | 0 | 880 | 790 | 172 | 180 | 120008 | 8217704 | 1145833 | 4.89 |
| red | 82 | 25 | 1 | 0 | 5306 | 2229 | 774 | 1232 | 330565 | 17542920 | 3016100 | 13.53 |
| green | 52 | 23 | 2 | 0 | 5411 | 1615 | 578 | 788 | 234261 | 13625796 | 2152770 | 9.72 |
| refactor | 28 | 3 | 1 | 0 | 922 | 520 | 158 | 258 | 73689 | 3166718 | 886419 | 3.34 |
| diff | 18 | 7 | 2 | 0 | 2832 | 430 | 154 | 244 | 63128 | 2984462 | 525389 | 2.51 |
| pin | 26 | 26 | 0 | 0 | 533 | 304 | 125 | 226 | 44517 | 1990887 | 543690 | 2.00 |
| red-contradicted | 1 | 0 | 0 | 0 | 47 | 32 | 9 | 18 | 4225 | 258453 | 32195 | 0.15 |
| prose | 16 | 0 | 0 | 0 | 246 | 216 | 16 | 32 | 38144 | 82519 | 244341 | 1.00 |
| skill-edit | 4 | 0 | 0 | 0 | 133 | 57 | 23 | 38 | 8679 | 585163 | 162091 | 0.55 |
| trace-rows | 4 | 0 | 0 | 0 | 65 | 53 | 25 | 38 | 7894 | 400450 | 84310 | 0.33 |
| predicate | 11 | 0 | 0 | 0 | 114 | 91 | 38 | 76 | 11841 | 540637 | 158623 | 0.57 |
| cover | 8 | 0 | 0 | 0 | 319 | 122 | 49 | 96 | 17913 | 889990 | 152562 | 0.65 |
| structural | 8 | 0 | 0 | 0 | 386 | 151 | 61 | 116 | 22289 | 1506965 | 190412 | 0.85 |
| transform | 7 | 7 | 0 | 0 | 556 | 84 | 38 | 68 | 12244 | 511169 | 94823 | 0.41 |
| test-quality | 1 | 0 | 0 | 0 | 57 | 55 | 14 | 16 | 8124 | 388825 | 86184 | 0.34 |
| branch | 7 | 0 | 7 | 0 | 2543 | 529 | 149 | 150 | 81113 | 4428472 | 716450 | 3.05 |

#### REJECT outcomes

| phase | REJECT | caught | flipped | overturned | unresolved | pending | untracked |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| plan | 5 | 5 | 0 | 0 | 0 | 0 | 0 |
| red | 1 | 1 | 0 | 0 | 0 | 0 | 0 |
| green | 2 | 2 | 0 | 0 | 0 | 0 | 0 |
| refactor | 1 | 1 | 0 | 0 | 0 | 0 | 0 |
| diff | 2 | 2 | 0 | 0 | 0 | 0 | 0 |
| branch | 7 | 0 | 0 | 0 | 7 | 0 | 0 |

#### By model

| role | model | attempts | PASS | REJECT | kills | wall s | API s | turns | input | output | cache read | cache creation | $ |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| verifier | claude-sonnet-5-6 | 118 | 96 | 18 | 0 | 10866 | 3147 | 975 | 1348 | 468024 | 23884298 | 4615089 | 18.61 |
| developer | claude-sonnet-5-6 | 127 | 0 | 0 | 0 | 7208 | 3242 | 1155 | 1884 | 478524 | 28041560 | 4362881 | 18.71 |
| developer | claude-opus-5-6 | 18 | 0 | 0 | 0 | 1897 | 616 | 214 | 274 | 85263 | 4527590 | 807790 | 5.02 |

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
| fix what verify-branch rejected: UNPINNED: the five-break floor counts distinct breaks, so repeated `MUTANT:` rows do not satisfy `VERI_SURROUND_MUTANTS` or record the group as proven (the code currently gets this wrong) ⟦branch-repair⟧ ⟦criterion 4⟧ | 5 | 2 | 0 | 0 | 0 | 0 | 88 | 36 | 58 | 13047 | 716193 | 166769 | 0.62 | 564 | unknown | 0/5 | nothing-left |  |  | full |
| `replacement-proof.sh <n>` that exits 2 because one row got no answer from `mutation-probe.sh` appends no rebuild pair, commits nothing and runs no `bail.sh`, even when another row of the same report survived: today the surviving row is acted on although the exit says there is no answer ⟦added⟧ ⟦criterion 4⟧ | 5 | 2 | 0 | 0 | 0 | 0 | 96 | 46 | 68 | 13617 | 864104 | 158041 | 0.62 | 498 | unknown | 0/5 | nothing-left |  |  | full |
| the `replacement-proof.sh` entry of `skills/tdd/SCRIPTS.md` matches the two steps before this one: it no longer says that a repeated row is counted each time it appears towards `VERI_SURROUND_MUTANTS`, nor that on an exit 2 for a row with no answer the rows that survived beside it still get their rebuild pair or bail, and states what the code does instead; no other file changes ⟦diff-checked⟧ ⟦added⟧ ⟦criterion 4⟧ | 2 | 1 | 0 | 0 | 0 | 0 | 39 | 16 | 26 | 5775 | 276691 | 54353 | 0.22 | 376 | n/a | n/a | n/a |  |  | full |
| fix what verify-branch rejected: UNPINNED: a `develop-breaks` report with no `MUTANT:` row gets its stated exit from `replacement-proof.sh` and records no proof ⟦passes-at-base⟧ ⟦branch-repair⟧ ⟦criterion 4⟧ | 2 | 1 | 0 | 0 | 0 | 0 | 49 | 20 | 32 | 7404 | 453352 | 76364 | 0.31 | 249 | unknown | unknown | unknown |  |  | pin |
| fix what verify-branch rejected: UNPINNED: `replacement-proof.sh` exits 2 when the `bail.sh` it runs for `replacement-unproven` fails ⟦passes-at-base⟧ ⟦branch-repair⟧ ⟦criterion 4⟧ | 2 | 1 | 0 | 0 | 0 | 0 | 34 | 13 | 22 | 5267 | 277630 | 55960 | 0.22 | 180 | unknown | unknown | unknown |  |  | pin |
| fix what verify-branch rejected: UNPINNED: `replacement-proof.sh` refuses extra or unknown arguments with a usage line and exit 2 ⟦passes-at-base⟧ ⟦branch-repair⟧ ⟦criterion 4⟧ | 2 | 1 | 0 | 0 | 0 | 0 | 30 | 11 | 20 | 4513 | 222432 | 51628 | 0.20 | 158 | unknown | unknown | unknown |  |  | pin |
| fix what verify-branch rejected: UNPINNED: the proof runs a test method added inside a pytest class by its class-qualified id ⟦passes-at-base⟧ ⟦branch-repair⟧ ⟦criterion 4⟧ | 2 | 1 | 0 | 0 | 0 | 0 | 39 | 15 | 26 | 6062 | 280714 | 45759 | 0.20 | 164 | unknown | unknown | unknown |  |  | pin |
| fix what verify-branch rejected: UNPINNED: the proof finds an added pytest case defined inside a nested statement such as an `if` block ⟦passes-at-base⟧ ⟦branch-repair⟧ ⟦criterion 4⟧ | 2 | 1 | 0 | 0 | 0 | 0 | 33 | 17 | 30 | 4726 | 355067 | 55858 | 0.22 | 171 | unknown | unknown | unknown |  |  | pin |
| fix what verify-branch rejected: UNPINNED: `pytest_ids` returns no ids for a source that does not parse ⟦passes-at-base⟧ ⟦branch-repair⟧ ⟦criterion 4⟧ | 2 | 1 | 0 | 0 | 0 | 0 | 24 | 11 | 22 | 3508 | 211916 | 44272 | 0.17 | 154 | unknown | unknown | unknown |  |  | pin |
| fix what verify-branch rejected: UNPINNED: replacement-proof.sh's probe command actually runs every one of the group's own cases through the `veri: one test file:` command, so a break counts as survived only when all of them pass ⟦passes-at-base⟧ ⟦branch-repair⟧ ⟦criterion 4⟧ | 2 | 1 | 0 | 0 | 0 | 0 | 43 | 15 | 28 | 6475 | 362630 | 59935 | 0.25 | 184 | unknown | unknown | unknown |  |  | pin |
| fix what verify-branch rejected: UNPINNED: replacement-proof.sh's probe command stops at the first failing case and returns its failure, so a later passing case cannot hide it ⟦passes-at-base⟧ ⟦branch-repair⟧ ⟦criterion 4⟧ | 2 | 1 | 0 | 0 | 0 | 0 | 37 | 16 | 24 | 5898 | 339408 | 77668 | 0.29 | 178 | unknown | unknown | unknown |  |  | pin |
| fix what verify-branch rejected: UNPINNED: pytest_ids leaves out functions whose names do not start with `test`, so a helper added by a replacement step is not run as a case ⟦passes-at-base⟧ ⟦branch-repair⟧ ⟦criterion 4⟧ | 2 | 1 | 0 | 0 | 0 | 0 | 30 | 14 | 26 | 4489 | 296530 | 42429 | 0.18 | 174 | unknown | unknown | unknown |  |  | pin |
| fix what verify-branch rejected: UNPINNED: a case a replacement step added as an `async def` test is run by its id ⟦passes-at-base⟧ ⟦branch-repair⟧ ⟦criterion 4⟧ | 2 | 1 | 0 | 0 | 0 | 0 | 32 | 16 | 30 | 4676 | 314020 | 46527 | 0.19 | 167 | unknown | unknown | unknown |  |  | pin |
| fix what verify-branch rejected: UNPINNED: a case a replacement step added inside an `except` block is run by its id ⟦passes-at-base⟧ ⟦branch-repair⟧ ⟦criterion 4⟧ | 2 | 1 | 0 | 0 | 0 | 0 | 30 | 14 | 22 | 4923 | 213712 | 41207 | 0.17 | 158 | unknown | unknown | unknown |  |  | pin |
| fix what verify-branch rejected: UNPINNED: a case a replacement step added inside nested test classes is run by its full class-chain id ⟦passes-at-base⟧ ⟦branch-repair⟧ ⟦criterion 4⟧ | 2 | 1 | 0 | 0 | 0 | 0 | 33 | 14 | 26 | 4735 | 319437 | 55538 | 0.22 | 153 | unknown | unknown | unknown |  |  | pin |
| fix what verify-branch rejected: UNPINNED: replacement-proof.sh exits 2 and records no proof when VERI_SURROUND_MUTANTS is not a whole number of at least 1 and every row is red ⟦passes-at-base⟧ ⟦branch-repair⟧ ⟦criterion 4⟧ | 2 | 1 | 0 | 0 | 0 | 0 | 45 | 19 | 32 | 6876 | 488590 | 84790 | 0.33 | 167 | unknown | unknown | unknown |  |  | pin |
| fix what verify-branch rejected: UNPINNED: replacement-proof.sh's answer in a repository that declares no `veri: one test file:` command (today exit 2 from an internal error, with no probe run) ⟦passes-at-base⟧ ⟦branch-repair⟧ ⟦criterion 4⟧ | 2 | 1 | 0 | 0 | 0 | 0 | 40 | 14 | 26 | 6175 | 305459 | 61214 | 0.25 | 165 | unknown | unknown | unknown |  |  | pin |
| fix what verify-branch rejected: UNPINNED: the commit that appends the rebuild pairs also commits `.tdd/issue-<n>-added.md`, the record of the added steps ⟦passes-at-base⟧ ⟦branch-repair⟧ ⟦criterion 4⟧ | 2 | 1 | 0 | 0 | 0 | 0 | 41 | 12 | 20 | 6391 | 227854 | 67997 | 0.26 | 227 | unknown | unknown | unknown |  |  | pin |
| fix what verify-branch rejected: UNPINNED: the `replacement-unproven` bail passes `replacement-proof` as `bail.sh`'s phase argument ⟦passes-at-base⟧ ⟦branch-repair⟧ ⟦criterion 4⟧ | 2 | 1 | 0 | 0 | 0 | 0 | 37 | 15 | 24 | 5907 | 292636 | 55702 | 0.23 | 180 | unknown | unknown | unknown |  |  | pin |
| fix what verify-branch rejected: UNPINNED: the `replacement-unproven` bail's note writes each surviving row as a single line with ledger marks neutralised ⟦passes-at-base⟧ ⟦branch-repair⟧ ⟦criterion 4⟧ | 2 | 1 | 0 | 0 | 0 | 0 | 45 | 13 | 22 | 7096 | 250902 | 57510 | 0.24 | 200 | unknown | unknown | unknown |  |  | pin |
| fix what verify-branch rejected: UNPINNED: `build-develop-prompt.sh breaks` given fewer than 5 arguments is refused with "breaks needs 5 arguments" ⟦passes-at-base⟧ ⟦branch-repair⟧ ⟦criterion 4⟧ | 2 | 1 | 0 | 0 | 0 | 0 | 27 | 11 | 22 | 4010 | 253246 | 57224 | 0.21 | 180 | unknown | unknown | unknown |  |  | pin |
| fix what verify-branch rejected: UNPINNED: replacement-proof.sh treats a group as not ready, and probes and records nothing, while its open step is not the migrate step (for example a [replacement] step still open), with a test command declared and git answering, so the refusal is the only reason for exit 2 ⟦passes-at-base⟧ ⟦branch-repair⟧ ⟦criterion 4⟧ | 2 | 1 | 0 | 0 | 0 | 0 | 50 | 20 | 30 | 8280 | 426892 | 59739 | 0.27 | 197 | unknown | unknown | unknown |  |  | pin |
| fix what verify-branch rejected: UNPINNED: replacement-proof.sh runs the cases added by every [replacement] step of the group, not only the first step's ⟦passes-at-base⟧ ⟦branch-repair⟧ ⟦criterion 4⟧ | 2 | 1 | 0 | 0 | 0 | 0 | 51 | 22 | 36 | 8122 | 517178 | 60804 | 0.29 | 194 | unknown | unknown | unknown |  |  | pin |
| fix what verify-branch rejected: UNPINNED: replacement-proof.sh runs a JS test file whose added cases are written with it(...) ⟦passes-at-base⟧ ⟦branch-repair⟧ ⟦criterion 4⟧ | 2 | 1 | 0 | 0 | 0 | 0 | 47 | 17 | 28 | 6863 | 416395 | 67789 | 0.28 | 191 | unknown | unknown | unknown |  |  | pin |
| fix what verify-branch rejected: UNPINNED: an ordinary [diff-checked] step in a group, not a rebuild pair, does not spend the group's one rebuild round, so a first surviving row still appends a rebuild pair instead of bailing replacement-unproven ⟦passes-at-base⟧ ⟦branch-repair⟧ ⟦criterion 4⟧ | 3 | 1 | 0 | 0 | 0 | 0 | 64 | 20 | 32 | 9291 | 384325 | 100052 | 0.53 | 286 | 1/2 | unknown | unknown |  |  | pin |
| fix what verify-branch rejected: UNPINNED: the removal step `replacement-proof.sh` itself appends is recognised on the next proof as the spent rebuild round of its group, so a row that survives again after that bails `replacement-unproven` and appends no second pair; the case runs the script twice on one ledger the script itself wrote, never on a hand-written pair ⟦passes-at-base⟧ ⟦branch-repair⟧ ⟦criterion 4⟧ | 2 | 1 | 0 | 0 | 0 | 0 | 45 | 17 | 28 | 6569 | 393501 | 65257 | 0.27 | 266 | unknown | unknown | unknown |  |  | pin |
| fix what verify-branch rejected: UNPINNED: a `migrate` phase that belongs to no replacement group (a later interface-change step after a finished group) is handed over by `run-step.sh` without needing a proof; today it is stopped as `unproven` ⟦passes-at-base⟧ ⟦branch-repair⟧ ⟦criterion 4⟧ | 7 | 3 | 0 | 0 | 0 | 0 | 145 | 47 | 82 | 20508 | 1030558 | 220246 | 1.04 | 727 | 1/2 | 0/5 | nothing-left |  |  | full |
| fix what verify-branch rejected: UNPINNED: `[replacement]` steps with no `seam` step before the open migrate step form no group, so nothing is gated or proved ⟦passes-at-base⟧ ⟦branch-repair⟧ ⟦criterion 4⟧ | 2 | 1 | 0 | 0 | 0 | 0 | 51 | 16 | 28 | 7097 | 449891 | 74945 | 0.30 | 188 | unknown | unknown | unknown |  |  | pin |
| fix what verify-branch rejected: UNPINNED: `replacement-proof.sh <n> --files` exits 2 when no group is ready to prove ⟦passes-at-base⟧ ⟦branch-repair⟧ ⟦criterion 4⟧ | 6 | 2 | 0 | 0 | 0 | 0 | 79 | 37 | 68 | 11529 | 711503 | 113758 | 0.47 | 168 | unknown | unknown | unknown |  |  | pin |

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
| fix what verify-branch rejected: UNPINNED: the five-break floor counts distinct breaks, so repeated `MUTANT:` rows do not satisfy `VERI_SURROUND_MUTANTS` or record the group as proven (the code currently gets this wrong) ⟦branch-repair⟧ ⟦criterion 4⟧ | 1 | 0/5 | nothing-left | skipped | 0 | 20 | 0.11 |
| `replacement-proof.sh <n>` that exits 2 because one row got no answer from `mutation-probe.sh` appends no rebuild pair, commits nothing and runs no `bail.sh`, even when another row of the same report survived: today the surviving row is acted on although the exit says there is no answer ⟦added⟧ ⟦criterion 4⟧ | 1 | 0/5 | nothing-left | skipped | 0 | 14 | 0.10 |
| fix what verify-branch rejected: UNPINNED: a `migrate` phase that belongs to no replacement group (a later interface-change step after a finished group) is handed over by `run-step.sh` without needing a proof; today it is stopped as `unproven` ⟦passes-at-base⟧ ⟦branch-repair⟧ ⟦criterion 4⟧ | 1 | 0/5 | nothing-left | skipped | 0 | 19 | 0.08 |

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
| fix what verify-branch rejected: UNPINNED: the five-break floor counts distinct breaks, so repeated `MUTANT:` rows do not satisfy `VERI_SURROUND_MUTANTS` or record the group as proven (the code currently gets this wrong) ⟦branch-repair⟧ ⟦criterion 4⟧ | 1 | 0 | 1 | nothing-left 1 |
| `replacement-proof.sh <n>` that exits 2 because one row got no answer from `mutation-probe.sh` appends no rebuild pair, commits nothing and runs no `bail.sh`, even when another row of the same report survived: today the surviving row is acted on although the exit says there is no answer ⟦added⟧ ⟦criterion 4⟧ | 1 | 0 | 1 | nothing-left 1 |
| fix what verify-branch rejected: UNPINNED: a `migrate` phase that belongs to no replacement group (a later interface-change step after a finished group) is handed over by `run-step.sh` without needing a proof; today it is stopped as `unproven` ⟦passes-at-base⟧ ⟦branch-repair⟧ ⟦criterion 4⟧ | 1 | 0 | 1 | nothing-left 1 |
| issue | 24 | ? | ? | nothing-left 20, nothing-structural 4 |

#### Test-command seconds, by tier

| tier | run 1 s | run 2 s | run 3 s | run 4 s | run 5 s | run 6 s | run 7 s | run 8 s | run 9 s | run 10 s | run 11 s | run 12 s | run 13 s | run 14 s | run 15 s | run 16 s | run 17 s | run 18 s | run 19 s | run 20 s | run 21 s | run 22 s | run 23 s | run 24 s | run 25 s | run 26 s | run 27 s | run 28 s | run 29 s | run 30 s | run 31 s | run 32 s | run 33 s | run 34 s | run 35 s | run 36 s | run 37 s | run 38 s | run 39 s | run 40 s | run 41 s | run 42 s | run 43 s | run 44 s | run 45 s | run 46 s | run 47 s | run 48 s | run 49 s | run 50 s | run 51 s | run 52 s | run 53 s | run 54 s | run 55 s | run 56 s | run 57 s | run 58 s | run 59 s | run 60 s | run 61 s | run 62 s | run 63 s | run 64 s | run 65 s | run 66 s | run 67 s | run 68 s | run 69 s | run 70 s | run 71 s | run 72 s | run 73 s | run 74 s | run 75 s | run 76 s | run 77 s | run 78 s | run 79 s | run 80 s | run 81 s | run 82 s | run 83 s | run 84 s | run 85 s | run 86 s | run 87 s | run 88 s | run 89 s | run 90 s | run 91 s | run 92 s | run 93 s | run 94 s | run 95 s | run 96 s | run 97 s | run 98 s | run 99 s | run 100 s | run 101 s | run 102 s | run 103 s | run 104 s | run 105 s | run 106 s | run 107 s | run 108 s | run 109 s | run 110 s | run 111 s | run 112 s | run 113 s | run 114 s | run 115 s | run 116 s | run 117 s | run 118 s | run 119 s | run 120 s | run 121 s | run 122 s | run 123 s | run 124 s | run 125 s | run 126 s | run 127 s | run 128 s | run 129 s | run 130 s | run 131 s | run 132 s | run 133 s | run 134 s | run 135 s | run 136 s | run 137 s | run 138 s | run 139 s | run 140 s | run 141 s | run 142 s | run 143 s | run 144 s | run 145 s | run 146 s | run 147 s | run 148 s | run 149 s | run 150 s | run 151 s | run 152 s | run 153 s | run 154 s | run 155 s | run 156 s | run 157 s | run 158 s | run 159 s | run 160 s | run 161 s | run 162 s | run 163 s | run 164 s | run 165 s | run 166 s | run 167 s | run 168 s | run 169 s | run 170 s | run 171 s | run 172 s | run 173 s | run 174 s | run 175 s | run 176 s | run 177 s | run 178 s | run 179 s | run 180 s | run 181 s | run 182 s | run 183 s | run 184 s | run 185 s | run 186 s | run 187 s | run 188 s | run 189 s | run 190 s | run 191 s | run 192 s | run 193 s | run 194 s | run 195 s | run 196 s | run 197 s | run 198 s | run 199 s | run 200 s | run 201 s | run 202 s | run 203 s | run 204 s | run 205 s | run 206 s | run 207 s | run 208 s | run 209 s | run 210 s | run 211 s | run 212 s | run 213 s | run 214 s | run 215 s | run 216 s | run 217 s | run 218 s | run 219 s | run 220 s |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| changed | 9 | 6 | 31 | 56 | 31 | 10 | 9 | 34 | 61 | 33 | 16 | 12 | 33 | 59 | 33 | 12 | 14 | 41 | 69 | 0 | 8 | 8 | 13 | 12 | 10 | 11 | 15 | 10 | 57 | 205 | 0 | 8 | 7 | 9 | 11 | 0 | 8 | 8 | 33 | 32 | 61 | 0 | 11 | 10 | 15 | 12 | 0 | 8 | 13 | 11 | 10 | 11 | 15 | 0 | 13 | 12 | 14 | 14 | 0 | 13 | 15 | 45 | 97 | 41 | 18 | 17 | 15 | 13 | 13 | 95 | 16 | 13 | 13 | 14 | 0 | 14 | 13 | 11 | 14 | 0 | 14 | 11 | 14 | 15 | 0 | 16 | 17 | 0 | 4 | 16 | 15 | 12 | 16 | 0 | 13 | 14 | 11 | 11 | 12 | 0 | 11 | 8 | 10 | 12 | 12 | 0 | 12 | 18 | 9 | 15 | 12 | 11 | 11 | 32 | 60 | 0 | 14 | 110 | 12 | 11 | 24 | 11 | 12 | 50 | 96 | 47 | 30 | 120 | 20 | 38 | 123 | 23 | 43 | 131 | 9 | 8 | 9 | 8 | 8 | 7 | 9 | 8 | 8 | 9 | 9 | 8 | 9 | 8 | 8 | 8 | 15 | 15 | 50 | 15 | 17 | 20 | 14 | 13 | 25 | 21 | 27 | 32 | 30 | 28 | 26 | 14 | 124 | 10 | 124 | 11 | 11 | 10 | 10 | 9 | 31 | 58 | 33 | 10 | 10 | 13 | 16 | 0 | 28 | 123 | 10 | 12 | 10 | 11 | 10 | 10 | 11 | 10 | 13 | 8 | 10 | 11 | 9 | 7 | 7 | 10 | 9 | 10 | 7 | 10 | 9 | 10 | 10 | 13 | 11 | 10 | 11 | 11 | 10 | 12 | 8 | 10 | 10 | 9 | 12 | 8 |
| fast | 44 | 90 | 0 | 52 | 78 | 0 | 51 | 91 | 0 | 59 | 102 | 0 | 53 | 55 | 61 | 91 | 0 | 57 | 99 | 0 | 47 | 75 | 0 | 50 | 45 | 84 | 0 | 57 | 91 | 0 | 53 | 53 | 85 | 0 | 60 | 96 | 0 | 72 | 119 | 0 | 62 | 62 | 57 | 99 | 0 | 56 | 90 | 0 | 52 | 101 | 0 | 66 | 113 | 0 | 62 | 103 | 0 | 55 | 50 | 81 | 0 | 55 | 93 | 0 | 59 | 66 | 51 | 48 | 83 | 0 | 58 | 66 | 54 | 60 | 65 | 91 | 0 | 55 | 59 | 52 | 50 | 57 | 55 | 54 | 51 | 59 | 55 | 64 | 46 | 50 | 57 | 94 | 0 | 58 | 48 | 45 | 46 | 45 | 46 | 45 | 90 | 0 | 53 | 88 | 0 | 47 | 51 | 50 | 82 | 0 | 46 |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |
| target | 3 | 3 | 3 | 4 | 4 | 3 | 2 | 3 | 3 | 3 | 4 | 3 | 4 | 4 | 4 | 4 | 4 | 3 | 2 | 3 | 3 | 4 | 5 | 2 | 3 | 3 | 5 | 4 | 3 | 2 | 3 | 3 | 2 | 3 | 3 | 3 | 2 | 3 | 3 | 3 | 3 | 3 | 2 | 2 | 3 | 3 | 2 | 2 | 2 | 3 | 3 | 3 | 3 | 3 | 3 |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |

#### Stages

| stage | runs | ok | failed | no answer | nothing | unended | wall s |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| preflight | 6 | 6 | 0 | 0 | 0 | 0 | 804 |
| baseline | 6 | 6 | 0 | 0 | 0 | 0 | 574 |
| plan | 1 | 1 | 0 | 0 | 0 | 0 | 170 |
| push | 87 | 87 | 0 | 0 | 0 | 0 | 178 |
| draft-pr | 1 | 1 | 0 | 0 | 0 | 0 | 2 |
| rebase | 28 | 1 | 0 | 16 | 11 | 0 | 21 |
| refactor-loop | 23 | 23 | 0 | 0 | 0 | 0 | 1686 |
| structural | 2 | 2 | 0 | 0 | 0 | 0 | 1639 |
| branch-checks | 9 | 8 | 1 | 0 | 0 | 0 | 1056 |

#### Total

| run | turns | input | output | cache read | cache creation | $ |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| total | 2693 | 3968 | 1236534 | 84059101 | 11334832 | 73.80 (estimate) |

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
| grader | claude-sonnet-5-5 | 28 | 323106 | 95737 | 56 |
| verifier | claude-sonnet-5-6 | 118 | 1598886 | 782469 | 236 |
| developer | claude-sonnet-5-6 | 134 | 1406227 | 872916 | 268 |
| developer | claude-opus-5-6 | 11 | 171063 | 12290 | 22 |
| author | claude-sonnet-5-6 | 4 | 108772 | 19830 | 8 |

Gradings: 8, PASS 4, REJECT 4, cost $0.80, efforts default
