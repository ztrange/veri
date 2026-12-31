### 📊 Metrics — issue 6671

Wall time for the issue: 33876 s, summed over the run's launches, without the time between them.
Seconds the machine was not running inside that span: 0 s, excluded from it.
Steps done: 41 of 41 planned.
GitHub calls: 764; largest kinds: GET repos/{owner}/{repo}/issues/{n} 121, GET repos/{owner}/{repo}/issues/{n}/comments?per_page={v}&page={v} 82, GET repos/{owner}/{repo}/pulls?state={v}&per_page={v}&head={v}&page={v} 71
Outcome: the run landed — its draft PR is https://github.com/ztrange/veri/pull/6691.
Lane: ready-for-agent
Rework: rejected=3.53 repairs=5.53 lost=0.89 conductor=8.21 total=51.87
Cost is every leaf of the run, and the conductor own spending.
Conductor own spending: $23.45 over 507 turns, in 15 sessions, on opus (estimate).
The Conductor own spending figure is estimated: the output tokens of a session without a result record are not yet known.
Conductor context: first turn 22150 tokens, largest 55059 tokens
Conductor context: first turn 22150 tokens, largest 78176 tokens
Conductor context: first turn 22150 tokens, largest 131005 tokens
Conductor context: first turn 22150 tokens, largest 136119 tokens
Conductor context: first turn 22150 tokens, largest 148965 tokens
Conductor context: first turn 22150 tokens, largest 145568 tokens
Conductor context: first turn 22150 tokens, largest 181572 tokens
Conductor context: first turn 22150 tokens, largest 212299 tokens
Conductor context: first turn 22150 tokens, largest 132999 tokens
Conductor context: first turn 22150 tokens, largest 133444 tokens
Conductor context: first turn 22150 tokens, largest 151507 tokens
Conductor context: first turn 22150 tokens, largest 158252 tokens
Conductor context: first turn 22150 tokens, largest 150015 tokens
Conductor context: first turn 22150 tokens, largest 146489 tokens
Conductor context: first turn 22150 tokens, largest 122258 tokens
The per-turn dollars are estimated: each turn's non-output usage priced, plus a share of the result record's remaining cost.

#### Conductor per turn

| turn | dollars | context |
| --- | ---: | ---: |
| 1 | $0.15 | 22150 |
| 2 | $0.04 | 24218 |
| 3 | $0.02 | 25466 |
| 4 | $0.04 | 28408 |
| 5 | $0.13 | 41376 |
| 6 | $0.10 | 51428 |
| 7 | $0.04 | 53752 |
| 8 | $0.03 | 55059 |
| 9 | $0.02 | 22150 |
| 10 | $0.07 | 28178 |
| 11 | $0.07 | 34475 |
| 12 | $0.17 | 52021 |
| 13 | $0.16 | 68529 |
| 14 | $0.09 | 76473 |
| 15 | $0.04 | 78176 |
| 16 | $0.02 | 22150 |
| 17 | $0.06 | 27619 |
| 18 | $0.05 | 32048 |
| 19 | $0.16 | 50514 |
| 20 | $0.06 | 54424 |
| 21 | $0.03 | 55933 |
| 22 | $0.08 | 62796 |
| 23 | $0.04 | 64635 |
| 24 | $0.19 | 85088 |
| 25 | $0.03 | 86349 |
| 26 | $0.05 | 88915 |
| 27 | $0.05 | 91284 |
| 28 | $0.05 | 93130 |
| 29 | $0.04 | 94437 |
| 30 | $0.08 | 100659 |
| 31 | $0.04 | 102545 |
| 32 | $0.16 | 118068 |
| 33 | $0.05 | 119528 |
| 34 | $0.04 | 120003 |
| 35 | $0.04 | 121442 |
| 36 | $0.04 | 122125 |
| 37 | $0.05 | 123018 |
| 38 | $0.04 | 123746 |
| 39 | $0.04 | 124939 |
| 40 | $0.05 | 125529 |
| 41 | $0.06 | 129248 |
| 42 | $0.05 | 131005 |
| 43 | $0.02 | 22150 |
| 44 | $0.06 | 27744 |
| 45 | $0.06 | 32311 |
| 46 | $0.10 | 42663 |
| 47 | $0.13 | 56458 |
| 48 | $0.18 | 75573 |
| 49 | $0.04 | 77028 |
| 50 | $0.05 | 78775 |
| 51 | $0.04 | 81011 |
| 52 | $0.13 | 92677 |
| 53 | $0.06 | 96209 |
| 54 | $0.05 | 98161 |
| 55 | $0.06 | 102115 |
| 56 | $0.05 | 104074 |
| 57 | $0.05 | 105768 |
| 58 | $0.07 | 110011 |
| 59 | $0.05 | 111918 |
| 60 | $0.05 | 113463 |
| 61 | $0.10 | 121875 |
| 62 | $0.06 | 123662 |
| 63 | $0.08 | 129574 |
| 64 | $0.05 | 131185 |
| 65 | $0.07 | 134787 |
| 66 | $0.05 | 136119 |
| 67 | $0.02 | 22150 |
| 68 | $0.04 | 24445 |
| 69 | $0.11 | 36132 |
| 70 | $0.09 | 43330 |
| 71 | $0.10 | 53681 |
| 72 | $0.04 | 54509 |
| 73 | $0.04 | 56380 |
| 74 | $0.06 | 60941 |
| 75 | $0.09 | 68311 |
| 76 | $0.04 | 70063 |
| 77 | $0.04 | 71029 |
| 78 | $0.05 | 73583 |
| 79 | $0.06 | 77143 |
| 80 | $0.14 | 90146 |
| 81 | $0.17 | 107682 |
| 82 | $0.15 | 121616 |
| 83 | $0.06 | 123859 |
| 84 | $0.07 | 127089 |
| 85 | $0.07 | 131232 |
| 86 | $0.07 | 134047 |
| 87 | $0.09 | 140178 |
| 88 | $0.07 | 143921 |
| 89 | $0.07 | 146609 |
| 90 | $0.06 | 148965 |
| 91 | $0.02 | 22150 |
| 92 | $0.07 | 28884 |
| 93 | $0.04 | 30469 |
| 94 | $0.15 | 46126 |
| 95 | $0.12 | 58413 |
| 96 | $0.03 | 59039 |
| 97 | $0.05 | 61026 |
| 98 | $0.05 | 63983 |
| 99 | $0.06 | 67874 |
| 100 | $0.09 | 75221 |
| 101 | $0.04 | 76594 |
| 102 | $0.04 | 78003 |
| 103 | $0.04 | 79306 |
| 104 | $0.21 | 101543 |
| 105 | $0.09 | 108307 |
| 106 | $0.09 | 114708 |
| 107 | $0.06 | 116819 |
| 108 | $0.07 | 120473 |
| 109 | $0.10 | 127983 |
| 110 | $0.07 | 131637 |
| 111 | $0.07 | 135135 |
| 112 | $0.07 | 138982 |
| 113 | $0.06 | 141045 |
| 114 | $0.07 | 144560 |
| 115 | $0.06 | 145568 |
| 116 | $0.02 | 22150 |
| 117 | $0.07 | 27454 |
| 118 | $0.06 | 32195 |
| 119 | $0.11 | 43246 |
| 120 | $0.14 | 58261 |
| 121 | $0.04 | 59083 |
| 122 | $0.04 | 60947 |
| 123 | $0.05 | 63592 |
| 124 | $0.06 | 67593 |
| 125 | $0.16 | 82780 |
| 126 | $0.07 | 87187 |
| 127 | $0.06 | 90561 |
| 128 | $0.06 | 93830 |
| 129 | $0.11 | 103373 |
| 130 | $0.07 | 107923 |
| 131 | $0.06 | 109814 |
| 132 | $0.06 | 113067 |
| 133 | $0.18 | 129642 |
| 134 | $0.10 | 136973 |
| 135 | $0.09 | 143275 |
| 136 | $0.08 | 147178 |
| 137 | $0.08 | 151185 |
| 138 | $0.08 | 155589 |
| 139 | $0.07 | 158654 |
| 140 | $0.07 | 161555 |
| 141 | $0.08 | 164354 |
| 142 | $0.13 | 174634 |
| 143 | $0.07 | 176721 |
| 144 | $0.08 | 180026 |
| 145 | $0.06 | 180891 |
| 146 | $0.05 | 181572 |
| 147 | $0.02 | 22150 |
| 148 | $0.03 | 24375 |
| 149 | $0.09 | 33144 |
| 150 | $0.11 | 43718 |
| 151 | $0.08 | 50618 |
| 152 | $0.03 | 52197 |
| 153 | $0.09 | 59574 |
| 154 | $0.22 | 83567 |
| 155 | $0.17 | 101741 |
| 156 | $0.05 | 103970 |
| 157 | $0.08 | 109172 |
| 158 | $0.09 | 115440 |
| 159 | $0.05 | 117018 |
| 160 | $0.14 | 130102 |
| 161 | $0.06 | 132355 |
| 162 | $0.05 | 133648 |
| 163 | $0.06 | 135610 |
| 164 | $0.05 | 136999 |
| 165 | $0.07 | 141105 |
| 166 | $0.08 | 146006 |
| 167 | $0.20 | 165467 |
| 168 | $0.12 | 174678 |
| 169 | $0.22 | 195033 |
| 170 | $0.08 | 199313 |
| 171 | $0.07 | 200645 |
| 172 | $0.09 | 205504 |
| 173 | $0.08 | 208841 |
| 174 | $0.08 | 211317 |
| 175 | $0.06 | 212299 |
| 176 | $0.02 | 22150 |
| 177 | $0.04 | 25009 |
| 178 | $0.05 | 29288 |
| 179 | $0.10 | 39574 |
| 180 | $0.09 | 48662 |
| 181 | $0.12 | 60463 |
| 182 | $0.07 | 66306 |
| 183 | $0.07 | 71976 |
| 184 | $0.15 | 87442 |
| 185 | $0.08 | 93465 |
| 186 | $0.08 | 100527 |
| 187 | $0.14 | 113375 |
| 188 | $0.11 | 123348 |
| 189 | $0.06 | 125181 |
| 190 | $0.05 | 127878 |
| 191 | $0.07 | 131809 |
| 192 | $0.05 | 132999 |
| 193 | $0.01 | 22150 |
| 194 | $0.04 | 24184 |
| 195 | $0.17 | 44249 |
| 196 | $0.04 | 47136 |
| 197 | $0.15 | 62895 |
| 198 | $0.04 | 64387 |
| 199 | $0.04 | 66510 |
| 200 | $0.04 | 68576 |
| 201 | $0.04 | 70785 |
| 202 | $0.10 | 80408 |
| 203 | $0.18 | 99301 |
| 204 | $0.03 | 99974 |
| 205 | $0.09 | 107287 |
| 206 | $0.06 | 109887 |
| 207 | $0.05 | 112395 |
| 208 | $0.06 | 116615 |
| 209 | $0.06 | 119694 |
| 210 | $0.04 | 120528 |
| 211 | $0.04 | 121261 |
| 212 | $0.05 | 121978 |
| 213 | $0.05 | 124897 |
| 214 | $0.05 | 125928 |
| 215 | $0.06 | 128836 |
| 216 | $0.06 | 131806 |
| 217 | $0.05 | 133444 |
| 218 | $0.16 | 22150 |
| 219 | $0.06 | 27595 |
| 220 | $0.08 | 34722 |
| 221 | $0.10 | 44312 |
| 222 | $0.09 | 51762 |
| 223 | $0.08 | 58211 |
| 224 | $0.13 | 70462 |
| 225 | $0.16 | 86695 |
| 226 | $0.17 | 103518 |
| 227 | $0.13 | 115018 |
| 228 | $0.15 | 129243 |
| 229 | $0.18 | 146498 |
| 230 | $0.08 | 150160 |
| 231 | $0.05 | 151507 |
| 232 | $0.02 | 22150 |
| 233 | $0.05 | 27218 |
| 234 | $0.06 | 32769 |
| 235 | $0.17 | 52047 |
| 236 | $0.09 | 60485 |
| 237 | $0.05 | 63234 |
| 238 | $0.06 | 68302 |
| 239 | $0.15 | 84007 |
| 240 | $0.04 | 85006 |
| 241 | $0.26 | 114658 |
| 242 | $0.06 | 117589 |
| 243 | $0.04 | 117957 |
| 244 | $0.08 | 123567 |
| 245 | $0.04 | 124352 |
| 246 | $0.11 | 133980 |
| 247 | $0.06 | 136303 |
| 248 | $0.14 | 149562 |
| 249 | $0.07 | 153439 |
| 250 | $0.07 | 156959 |
| 251 | $0.06 | 158252 |
| 252 | $0.02 | 22150 |
| 253 | $0.06 | 27224 |
| 254 | $0.11 | 38959 |
| 255 | $0.12 | 50922 |
| 256 | $0.13 | 63668 |
| 257 | $0.27 | 95218 |
| 258 | $0.14 | 107434 |
| 259 | $0.05 | 110323 |
| 260 | $0.13 | 121206 |
| 261 | $0.08 | 126476 |
| 262 | $0.07 | 130869 |
| 263 | $0.13 | 142324 |
| 264 | $0.07 | 144813 |
| 265 | $0.07 | 148250 |
| 266 | $0.05 | 149510 |
| 267 | $0.05 | 150015 |
| 268 | $0.02 | 22150 |
| 269 | $0.06 | 27765 |
| 270 | $0.03 | 29418 |
| 271 | $0.21 | 53888 |
| 272 | $0.11 | 63942 |
| 273 | $0.08 | 71702 |
| 274 | $0.12 | 82841 |
| 275 | $0.17 | 100148 |
| 276 | $0.19 | 120145 |
| 277 | $0.09 | 127252 |
| 278 | $0.10 | 134900 |
| 279 | $0.08 | 139401 |
| 280 | $0.07 | 143108 |
| 281 | $0.06 | 145576 |
| 282 | $0.05 | 146489 |
| 283 | $0.00 | 22150 |
| 284 | $0.03 | 25331 |
| 285 | $0.06 | 32771 |
| 286 | $0.08 | 41407 |
| 287 | $0.10 | 52713 |
| 288 | $0.03 | 54582 |
| 289 | $0.06 | 60392 |
| 290 | $0.03 | 62538 |
| 291 | $0.06 | 69024 |
| 292 | $0.12 | 82100 |
| 293 | $0.05 | 86585 |
| 294 | $0.04 | 88945 |
| 295 | $0.15 | 104948 |
| 296 | $0.09 | 114177 |
| 297 | $0.06 | 118228 |
| 298 | $0.06 | 122258 |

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
| 🗺️ Plan | 1 | 622 | $0.01 |
| 🗺️ verify-plan | 0 | 0 | $0.00 |
| ▶️ Resuming | 0 | 0 | $0.00 |
| ⛔ Bailed | 0 | 0 | $0.00 |
| ⏹️ Stopped | 0 | 0 | $0.00 |
| Total | 1 | 622 | $0.01 |

#### Conductor by phase (estimated: each turn placed by its timestamp)

| phase | turns | $ |
| --- | ---: | ---: |
| between | 231 | 18.06 |
| preflight | 1 | 0.03 |
| untimed | 209 | 0.00 |
| refactor-loop | 37 | 3.01 |
| develop-diff | 1 | 0.04 |
| develop-green | 1 | 0.04 |
| structural | 3 | 0.23 |
| verify-green | 2 | 0.16 |
| verify-branch | 21 | 1.84 |
| revise-diff | 1 | 0.04 |

#### Conductor by kind of turn (estimated)

| kind | turns | output tokens | $ |
| --- | ---: | ---: | ---: |
| other | 284 | 187966 | 22.45 |
| next | 7 | 4646 | 0.57 |
| read | 7 | 4134 | 0.43 |
| unseen | 209 | 0 | 0.00 |

Models requested: VERI_MODEL unset, VERI_MODEL_DEVELOPER unset, VERI_MODEL_VERIFIER unset, VERI_MODEL_REVISE unset, VERI_MODEL_REVISE_GREEN unset, VERI_EFFORT_VERIFIER unset; models that answered: claude-opus-5-6, claude-sonnet-5-6.

#### By phase

| phase | attempts | PASS | REJECT | kills | wall s | API s | turns | input | output | cache read | cache creation | $ |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| plan | 11 | 11 | 0 | 0 | 349 | 266 | 75 | 106 | 39306 | 2808877 | 593319 | 2.16 |
| red | 49 | 18 | 0 | 0 | 3141 | 1015 | 421 | 668 | 152838 | 8606336 | 1453718 | 6.34 |
| green | 37 | 18 | 0 | 0 | 3816 | 736 | 274 | 462 | 107698 | 5832972 | 1060053 | 4.50 |
| refactor | 21 | 3 | 0 | 0 | 678 | 393 | 116 | 184 | 56639 | 1995736 | 607012 | 2.28 |
| pin | 9 | 9 | 0 | 0 | 165 | 101 | 39 | 70 | 14840 | 586931 | 181844 | 0.66 |
| diff | 32 | 14 | 1 | 0 | 4407 | 843 | 307 | 468 | 124141 | 6305983 | 1037262 | 5.05 |
| cover | 8 | 0 | 0 | 0 | 328 | 118 | 47 | 90 | 17704 | 851866 | 163205 | 0.67 |
| structural | 8 | 0 | 0 | 0 | 440 | 192 | 70 | 126 | 29306 | 1624299 | 220021 | 1.01 |
| predicate | 4 | 0 | 0 | 0 | 38 | 27 | 12 | 24 | 3817 | 168448 | 60600 | 0.21 |
| transform | 2 | 2 | 0 | 0 | 194 | 23 | 11 | 20 | 3079 | 156353 | 29902 | 0.12 |
| test-quality | 1 | 0 | 0 | 0 | 80 | 77 | 23 | 16 | 11251 | 825787 | 328710 | 1.02 |
| branch | 5 | 1 | 4 | 0 | 10081 | 534 | 102 | 132 | 86822 | 3247308 | 1285678 | 4.41 |

#### REJECT outcomes

| phase | REJECT | caught | flipped | overturned | unresolved | pending | untracked |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| diff | 1 | 1 | 0 | 0 | 0 | 0 | 0 |
| branch | 4 | 4 | 0 | 0 | 0 | 0 | 0 |

#### By model

| role | model | attempts | PASS | REJECT | kills | wall s | API s | turns | input | output | cache read | cache creation | $ |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| verifier | claude-sonnet-5-6 | 81 | 76 | 5 | 0 | 16058 | 1860 | 572 | 864 | 283759 | 11857174 | 3395823 | 12.51 |
| developer | claude-sonnet-5-6 | 99 | 0 | 0 | 0 | 6523 | 2220 | 853 | 1404 | 332446 | 19514612 | 3310719 | 13.87 |
| developer | claude-opus-5-6 | 7 | 0 | 0 | 0 | 1136 | 245 | 72 | 98 | 31236 | 1639110 | 314782 | 2.03 |

#### Revise-green, by model

| model | leaves | PASS | REJECT |
| --- | ---: | ---: | ---: |
| claude-opus-5-6 | 1 | 1 | 0 |

#### Rework and waste, by phase

| phase | rework wall s | rework $ | waste wall s | waste $ |
| --- | ---: | ---: | ---: | ---: |
| plan | 0 | 0.00 | 0 | 0.00 |
| red | 0 | 0.00 | 181 | 0.89 |
| green | 0 | 0.00 | 0 | 0.00 |
| refactor | 0 | 0.00 | 0 | 0.00 |
| pin | 0 | 0.00 | 0 | 0.00 |
| diff | 683 | 0.99 | 0 | 0.00 |
| cover | 0 | 0.00 | 0 | 0.00 |
| structural | 0 | 0.00 | 0 | 0.00 |
| predicate | 0 | 0.00 | 0 | 0.00 |
| transform | 0 | 0.00 | 0 | 0.00 |
| test-quality | 0 | 0.00 | 0 | 0.00 |
| branch | 0 | 0.00 | 0 | 0.00 |

#### By step

| step | attempts | PASS | REJECT | kills | retries | no-verdict | API s | turns | input | output | cache read | cache creation | $ | wall s | revise | refactor | stopped | crossed at | split | kind |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | --- | --- | --- | --- | --- | --- | --- |
| `run_dir.main_tree`, asking real git, answers the checkout from a submodule checkout, from a submodule's linked worktree below the checkout and from one outside it, from a `--separate-git-dir` checkout and from a linked worktree below that checkout (one parametrized medium case, `@pytest.mark.process("git")`, in `test_run_dir_process.py`, reusing its `submodule` and `separate_git_dir` builders) ⟦criterion 1⟧ | 5 | 2 | 0 | 0 | 0 | 0 | 99 | 38 | 62 | 15028 | 751752 | 129742 | 0.55 | 542 | unknown | 0/5 | nothing-left |  |  | full |
| `run_dir.main_tree` answers the path git itself lists for a plain clone whose root holds a file named `HEAD`, the clone reached directly and through a symlink: such a file does not make the clone a git directory, so the symlinked spelling is never the answer (one parametrized medium case with real git in `test_run_dir_process.py`) ⟦added⟧ ⟦criterion 2⟧ | 5 | 2 | 0 | 0 | 0 | 0 | 77 | 34 | 56 | 11204 | 617079 | 116939 | 0.47 | 558 | unknown | 0/5 | nothing-left |  |  | full |
| Regression guard: in a plain clone and in a linked worktree of one, each from its root and from a directory below it, `run_dir.main_tree` answers the clone as before (one parametrized medium case with real git in `test_run_dir_process.py`) ⟦passes-at-base⟧ ⟦criterion 2⟧ | 2 | 1 | 0 | 0 | 0 | 0 | 36 | 14 | 24 | 5498 | 268006 | 42356 | 0.19 | 163 | unknown | unknown | unknown |  |  | pin |
| Regression guard: called with a `cwd` that reaches a plain clone through a symlink, `run_dir.main_tree` still answers the resolved path git itself lists, not the symlinked spelling (one medium case with real git in `test_run_dir_process.py`) ⟦passes-at-base⟧ ⟦criterion 2⟧ | 2 | 1 | 0 | 0 | 0 | 0 | 20 | 9 | 16 | 3179 | 125033 | 34044 | 0.13 | unknown | unknown | unknown | unknown |  |  | already-satisfied |
| `run_dir.main_tree` raises `NoMainTree`, its message naming the directory and saying its main working tree cannot be found, in a linked worktree of a bare repository and in one of a `--separate-git-dir` repository that sits outside its checkout (one parametrized medium case with real git in `test_run_dir_process.py`) ⟦criterion 2⟧ | 5 | 2 | 0 | 0 | 0 | 0 | 80 | 27 | 48 | 12112 | 465764 | 117177 | 0.46 | 417 | unknown | 0/5 | nothing-left |  |  | full |
| `run_dir.main_tree` returns the caller's `missing`, `""` and `None` included, instead of raising, in a linked worktree of a bare repository and in one of a `--separate-git-dir` repository that sits outside its checkout (one parametrized medium case with real git in `test_run_dir_process.py`) ⟦criterion 2⟧ | 6 | 3 | 0 | 0 | 0 | 0 | 117 | 47 | 78 | 17535 | 915241 | 146967 | 0.63 | 556 | unknown | 1/5 | nothing-structural |  |  | full |
| Outside any repository `run_dir.main_tree` still raises `NoMainTree`, or returns the caller's `missing`: already covered by the existing cases `test_main_tree_raises_no_main_tree_when_git_gives_no_answer` and `test_main_tree_returns_the_missing_value_the_caller_gave_instead_of_raising` of `unit/test_run_dir.py`, unchanged; no new case ⟦criterion 2⟧ | 2 | 1 | 0 | 0 | 0 | 0 | 20 | 8 | 14 | 3194 | 104021 | 30751 | 0.12 | unknown | unknown | unknown | unknown |  |  | already-satisfied |
| The cases that pin `issue_worktree.py`'s exact list of git calls hold both before and after the next step, which asks `run_dir.main_tree` and so may list the worktrees a second time: `test_main_hands_back_a_registered_worktree_by_n_alone_unless_its_pid_file_names_a_live_conductor` in `test_issue_worktree_process.py`, and in `unit/test_issue_worktree.py` `test_main_remove_refuses_a_dirty_worktree_and_removes_a_clean_one_without_force_at_the_unnormalised_registry_path`, `test_main_remove_returns_a_dying_gits_status_inside_0_to_3_as_it_is_and_maps_only_one_outside_to_2`, `test_main_hands_back_a_registered_worktree_whose_pid_file_holds_0_or_00_issue_819`, `test_main_hands_back_a_registered_worktree_whose_pid_file_open_cannot_read_issue_965`, `test_main_refuses_a_branch_any_registry_entry_has_checked_out_the_main_working_tree_included_before_any_cut`, `test_main_checks_out_a_local_branch_and_maps_a_dying_add_to_2` and `test_main_names_the_default_branch_from_origin_head_else_from_the_remotes_symref_and_refuses_when_neither_names_one` accept a repeated `git worktree list --porcelain` call and nothing else new; every other assertion is unchanged and no production code is edited ⟦diff-checked⟧ ⟦criterion 3⟧ | 2 | 1 | 0 | 0 | 0 | 0 | 74 | 25 | 34 | 12010 | 503819 | 73688 | 0.35 | 271 | n/a | n/a | n/a |  |  | full |
| `issue-worktree.sh <n> <slug>`, run in a submodule checkout and in a `--separate-git-dir` checkout, cuts and prints `<checkout>/.tdd/wt/<n>` (one parametrized medium case with real git in `test_issue_worktree_process.py`) ⟦criterion 3⟧ | 5 | 2 | 0 | 0 | 0 | 0 | 99 | 38 | 62 | 13909 | 809457 | 159379 | 0.62 | 575 | unknown | 0/5 | nothing-left |  |  | full |
| `issue-worktree.sh <n> <slug>`, run in a linked worktree of a bare repository, exits 2 with nothing on stdout, exactly one stderr line that starts `issue-worktree: ` and says the main working tree cannot be found, and no worktree added (one medium case with real git in `test_issue_worktree_process.py`) ⟦criterion 4⟧ | 7 | 2 | 0 | 0 | 0 | 0 | 122 | 52 | 88 | 17850 | 1032563 | 191662 | 0.76 | 684 | unknown | 0/5 | nothing-left |  |  | full |
| `fails_at_base.read_branch_base`, called for a submodule's linked worktree and for one below a `--separate-git-dir` checkout, neither holding a record of its own, reads the base recorded in the checkout's `.tdd/issue-<n>-branch-base` (one parametrized medium case with real git in `test_fails_at_base_process.py`) ⟦criterion 4⟧ | 5 | 2 | 0 | 0 | 0 | 0 | 110 | 45 | 64 | 16565 | 812691 | 140259 | 0.60 | 524 | unknown | 0/5 | nothing-left |  |  | full |
| `fails_at_base.read_branch_base`, called for a linked worktree of a bare repository that holds its own `.tdd/issue-<n>-branch-base` record, reads that record as before, instead of raising `NoMainTree` before the worktree's own record is tried (one medium case with real git in `test_fails_at_base_process.py`) ⟦added⟧ ⟦criterion 4⟧ | 5 | 2 | 0 | 0 | 0 | 0 | 73 | 32 | 50 | 11278 | 559793 | 118594 | 0.47 | 449 | unknown | 0/5 | nothing-left |  |  | full |
| `fails_at_base.read_branch_base`, called for a linked worktree of a bare repository that holds no record of its own, refuses with exit 2 and its `no .tdd/issue-<n>-branch-base record` line, reading none from the bare repository's directory even when one lies there (one medium case with real git in `test_fails_at_base_process.py`) ⟦criterion 4⟧ | 2 | 1 | 0 | 0 | 0 | 0 | 32 | 13 | 22 | 5062 | 263872 | 54950 | 0.21 | 166 | unknown | unknown | unknown |  |  | pin |
| The preflight cases whose fakes give the main working tree through `preflight_support.run_script`'s answer to `git worktree list --porcelain` give the same tree through `run_dir.main_tree` as well, by one shared fixture, so that they hold both before and after the next step: `unit/test_preflight.py`, `unit/test_preflight_baseline.py` and `unit/test_preflight_resume.py`; `test_3771_b_fresh_run_makes_front_calls_in_order_with_the_worktree_as_cwd` no longer requires that listing among the front calls; every other assertion is unchanged and no production code is edited ⟦diff-checked⟧ ⟦criterion 4⟧ | 2 | 1 | 0 | 0 | 0 | 0 | 104 | 25 | 42 | 15909 | 1071035 | 124683 | 0.58 | 404 | n/a | n/a | n/a |  |  | full |
| `preflight_readiness.check_readiness`, run in a submodule checkout and in a `--separate-git-dir` checkout, finds the permission record at `<checkout>/.tdd/permissions-checked` and skips the permission rows (one parametrized medium case, git real and `ready-check.sh` faked, in `test_preflight_process.py`) ⟦criterion 4⟧ | 5 | 2 | 0 | 0 | 0 | 0 | 95 | 36 | 62 | 14467 | 808487 | 137959 | 0.57 | unknown | unknown | 0/5 | nothing-left |  |  | full |
| `preflight_readiness.check_readiness`, run in a linked worktree of a bare repository, runs the permission rows and neither reads nor writes a permission record in the bare repository's directory (one medium case, git real and `ready-check.sh` faked, in `test_preflight_process.py`) ⟦criterion 4⟧ | 2 | 1 | 0 | 0 | 0 | 0 | 50 | 21 | 32 | 7693 | 430169 | 66078 | 0.29 | unknown | unknown | unknown | unknown |  |  | pin |
| `issue_worktree.py`, `fails_at_base.py` and `preflight_readiness.py` take the main working tree from `run_dir`, and none of them reads it from `git worktree list` itself; `issue_worktree.py`'s listing for registered paths and branch holders, and `only_registered_worktrees`' listing, stay ⟦diff-checked⟧ ⟦criterion 4⟧ | 2 | 1 | 0 | 0 | 0 | 0 | 32 | 15 | 26 | 4605 | 342429 | 61641 | 0.23 | unknown | n/a | n/a | n/a |  |  | full |
| `ready-check.sh` with no argument, run in a submodule checkout, checks that checkout, not the submodule's git directory (one medium case with real git in `test_ready_check_process.py`) | 14 | 3 | 0 | 0 | 0 | 0 | 309 | 116 | 194 | 46756 | 2528611 | 416855 | 1.76 | unknown | unknown | 2/5 | nothing-left |  |  | full |
| `ready-check.sh` with no argument, run in a linked worktree of a bare repository, exits 2 with nothing on stdout and a stderr line saying the main working tree cannot be found (one medium case with real git in `test_ready_check_process.py`) | 5 | 2 | 0 | 0 | 0 | 0 | 97 | 36 | 58 | 14497 | 721127 | 161388 | 0.62 | 606 | unknown | 0/5 | nothing-left |  |  | full |
| `github-outage.sh`, run in a submodule checkout, reads the outage file at `<checkout>/.tdd/github-outage` (one medium case with real git in `test_github_outage_process.py`) | 5 | 2 | 0 | 0 | 0 | 0 | 77 | 33 | 60 | 10967 | 677153 | 124202 | 0.49 | 434 | unknown | 0/5 | nothing-left |  |  | full |
| `github-outage.sh`, run in a linked worktree of a bare repository, exits 2 with its one `github-outage.sh: no main working tree: ` line on stderr (one medium case with real git in `test_github_outage_process.py`) | 2 | 1 | 0 | 0 | 0 | 0 | 34 | 13 | 22 | 4798 | 264173 | 49963 | 0.20 | 153 | unknown | unknown | unknown |  |  | pin |
| The case `test_6362_take_with_pr_and_worktree_on_a_dead_holders_lock_naming_this_pr_and_host_when_git_cannot_answer_in_the_worktree_exits_2_with_the_stale_lock_line_and_leaves_it` of `unit/test_merge_lock_take.py` holds both before and after the next step: its git fake also answers `git worktree list --porcelain` with its scratch tree; its assertions are unchanged and no production code is edited ⟦diff-checked⟧ | 2 | 1 | 0 | 0 | 0 | 0 | 52 | 20 | 34 | 7672 | 379296 | 48246 | 0.24 | 311 | n/a | n/a | n/a |  |  | full |
| `merge-lock.sh take`, run in a submodule checkout, takes the lock at `<checkout>/.tdd/merge.lock` (one medium case with real git in `test_merge_lock_process.py`) | 8 | 3 | 0 | 0 | 0 | 0 | 195 | 56 | 96 | 29627 | 1277948 | 245363 | 1.04 | 885 | unknown | 1/5 | nothing-left |  |  | full |
| `run_dir.main_tree` answers the checkout from a `--separate-git-dir` checkout whose git directory is itself named `.git` in another directory, and from a linked worktree below that checkout, as `run_dir.main_tree_from_files` does, not the directory that holds that `.git` (one parametrized medium case with real git in `test_run_dir_process.py`) ⟦added⟧ ⟦criterion 1⟧ | 5 | 2 | 0 | 0 | 0 | 0 | 82 | 27 | 48 | 11613 | 468067 | 112620 | 0.44 | 470 | unknown | 0/5 | nothing-left |  |  | full |
| `merge-lock.sh take`, run in a `--separate-git-dir` checkout whose git directory is itself named `.git` in another directory, takes the lock at `<checkout>/.tdd/merge.lock`, not beside that git directory (one medium case with real git in `test_merge_lock_process.py`) ⟦added⟧ ⟦criterion 1⟧ | 5 | 2 | 0 | 0 | 0 | 0 | 92 | 36 | 56 | 13165 | 650053 | 141141 | 0.55 | 536 | unknown | 0/5 | nothing-left |  |  | full |
| `merge-lock.sh release`, and a `take` that takes over a dead holder's lock, each run in a submodule checkout and in a `--separate-git-dir` checkout, remove the holder's `veri-merge-<pr>.token` from the git common directory, where `<checkout>/.git` is a file (one parametrized medium case with real git in `test_merge_lock_process.py`) ⟦added⟧ ⟦criterion 1⟧ | 5 | 2 | 0 | 0 | 0 | 0 | 90 | 39 | 60 | 13529 | 761056 | 147867 | 0.58 | 602 | unknown | 0/5 | nothing-left |  |  | full |
| `merge-lock.sh take`, run in a linked worktree of a bare repository, exits 2 saying the main working tree cannot be found and creates no `.tdd` beside the bare repository (one medium case with real git in `test_merge_lock_process.py`) | 2 | 1 | 0 | 0 | 0 | 0 | 41 | 19 | 34 | 6497 | 508545 | 58791 | 0.26 | 178 | unknown | unknown | unknown |  |  | pin |
| The `main_tree` entry of `skills/tdd/scripts/veri/README.md`, the docstrings of `run_dir.py`, and the `preflight.sh` entry of `skills/tdd/SCRIPTS.md` (which calls the main working tree "the first entry of `git worktree list`") say which layouts `main_tree` answers and that it refuses where git's files name none; no behaviour changes ⟦diff-checked⟧ | 12 | 3 | 0 | 0 | 0 | 0 | 196 | 89 | 138 | 29999 | 1463314 | 251770 | 1.08 | 1950 | unknown | unknown | unknown |  |  | full |
| skills/tdd/scripts/veri/issue_worktree.py | Magic Literal: Replace Magic Literal — use `run_dir.STATE_DIR` for the `.tdd` written out in `hand_back` and `seeded_log_set_aside`; behaviour stays unchanged; a test file changes only to follow a name this refactoring moved or changed; no assertion line changes, not even to follow such a name; if the refactoring needs one changed, it is not started and nothing is committed ⟦owed-refactor⟧ ⟦diff-checked⟧ ⟦added⟧ ⟦criterion 1⟧ | 2 | 1 | 0 | 0 | 0 | 0 | 30 | 15 | 26 | 4652 | 250069 | 48417 | 0.19 | unknown | n/a | n/a | n/a |  |  | full |
| skills/tdd/scripts/veri/ready_check.py | Long Function: Extract Function — `tier_run_row`'s body is over 30 lines; the branch that adds the worktree, writes the record and starts the run could be its own function; behaviour stays unchanged; a test file changes only to follow a name this refactoring moved or changed; no assertion line changes, not even to follow such a name; if the refactoring needs one changed, it is not started and nothing is committed ⟦owed-refactor⟧ ⟦diff-checked⟧ ⟦added⟧ ⟦criterion 1⟧ | 2 | 1 | 0 | 0 | 0 | 0 | 43 | 21 | 30 | 6975 | 383598 | 66072 | 0.27 | unknown | n/a | n/a | n/a |  |  | full |
| fix the branch checks failure of `make test PY_SELECT='-m tree_audit'`: skills/tdd/scripts/tests/py/unit/test_tests_py_readme.py::test_every_helper_module_has_a_line_in_the_readme_and_the_readme_lists_no_other - AssertionError: assert ['README.md h...elper modul...; skills/tdd/scripts/tests/py/unit/test_veri_interface_index.py::test_every_module_is_in_exactly_one_group_of_the_index - AssertionError: modules in no group of veri/README.md; skills/tdd/scripts/tests/py/unit/test_veri_interface_index.py::test_no_group_imports_against_the_directions_the_index_states - AssertionError: imports against veri/README.md's directions: ['...; skills/tdd/scripts/tests/py/unit/test_direct_git_init.py::test_no_test_file_outside_the_list_runs_git_init_directly - AssertionError: ['test_run_dir_process.py'] run git init directly: build... ⟦suite-repair⟧ | 7 | 2 | 0 | 0 | 0 | 0 | 242 | 73 | 92 | 34353 | 1903830 | 596562 | 2.21 | 4196 | 1/2 | 0/5 | nothing-left |  |  | full |
| fix the weak-assertion case skills/tdd/scripts/tests/py/unit/test_preflight_resume.py::test_4023_a_worktree_not_handed_back_runs_none_of_the_handed_back_calls: it looks only between `worktree-setup.sh` and the next `gh` call, so running `resume-clean.sh` or the rebase outside that window on a worktree that wasn't handed back would pass; edit only that case, no production code ⟦test-quality⟧ ⟦diff-checked⟧ ⟦added⟧ ⟦criterion 1⟧ | 2 | 1 | 0 | 0 | 0 | 0 | 41 | 18 | 30 | 5780 | 355111 | 55904 | 0.23 | unknown | n/a | n/a | n/a |  |  | full |
| fix the weak-assertion case skills/tdd/scripts/tests/py/unit/test_preflight_resume.py::test_a_resume_rebase_that_printed_no_pre_rebase_sha_writes_no_rebase_lease_6423: it never checks the exit code, so preflight crashing right after a rebase that printed no sha would pass, since no lease file gets written either; edit only that case, no production code ⟦test-quality⟧ ⟦diff-checked⟧ ⟦added⟧ ⟦criterion 1⟧ | 2 | 1 | 0 | 0 | 0 | 0 | 32 | 17 | 30 | 4382 | 307908 | 44911 | 0.19 | unknown | n/a | n/a | n/a |  |  | full |
| fix the weak-assertion case skills/tdd/scripts/tests/py/unit/test_preflight_baseline.py::test_push_workflow_name_is_none_for_a_lone_pull_request_workflow_with_a_trailing_push_comment_issue_5362: it asserts only that no `gh run list` was made, so preflight crashing on that workflow before it reached the CI check or started the baseline would pass; edit only that case, no production code ⟦test-quality⟧ ⟦diff-checked⟧ ⟦added⟧ ⟦criterion 1⟧ | 2 | 1 | 0 | 0 | 0 | 0 | 28 | 13 | 26 | 4052 | 217690 | 29177 | 0.14 | unknown | n/a | n/a | n/a |  |  | full |
| delete the extra code of what verify-branch rejected: UNPINNED: `run_dir.main_tree`, called with a symlinked path to a linked worktree below a plain clone, answers the path git lists, as before (criterion 2) ⟦diff-checked⟧ ⟦branch-repair⟧ | 3 | 1 | 0 | 0 | 0 | 0 | 76 | 22 | 34 | 9923 | 346145 | 88197 | 0.51 | unknown | 1/2 | unknown | unknown |  |  | full |
| fix what verify-branch rejected: UNPINNED: `run_dir.main_tree`, called with a symlinked path to a linked worktree below a plain clone, answers the path git lists, as before (criterion 2) ⟦branch-repair⟧ | 5 | 2 | 0 | 0 | 0 | 0 | 93 | 38 | 58 | 14458 | 708704 | 133419 | 0.55 | unknown | unknown | 0/5 | nothing-left |  |  | full |
| delete the extra code of what verify-branch rejected: UNPINNED: `run_dir.main_tree` from a subdirectory of a checkout whose `.git` is a file (submodule or `--separate-git-dir`) answers that checkout, because it looks for `.git` upward from `cwd` and not only in `cwd`; UNPINNED: `run_dir.main_tree` lets an `OSError` other than `FileNotFoundError` from reading git's files pass through, without raising `NoMainTree` or returning `missing`; UNPINNED: `merge_lock.main` takes the common directory's parent only when the common directory is named `.git`, and otherwise asks `run_dir.main_tree()` (for example when run inside a bare repository) ⟦diff-checked⟧ ⟦branch-repair⟧ | 5 | 1 | 1 | 0 | 0 | 0 | 163 | 48 | 66 | 21656 | 959216 | 189812 | 1.22 | unknown | 2/2 | unknown | unknown |  |  | full |
| `run_dir.main_tree`, called from a directory two levels below a submodule checkout and below a `--separate-git-dir` checkout, answers that checkout, as it does from the checkout's root; an earlier step of this plan already makes this hold, so the step adds its one case and changes no production code (one parametrized medium case with real git in `test_run_dir_process.py`) ⟦added⟧ ⟦criterion 1⟧ | 4 | 1 | 0 | 0 | 0 | 0 | 92 | 28 | 50 | 11974 | 581315 | 118902 | 0.64 | unknown | 1/2 | unknown | unknown |  |  | pin |
| delete the extra code of what verify-branch rejected: UNPINNED: `run_dir.main_tree` passes through an `OSError` other than `FileNotFoundError` from reading git's files, even when the caller gave `missing` ⟦diff-checked⟧ ⟦branch-repair⟧ ⟦criterion 1⟧ | 2 | 1 | 0 | 0 | 0 | 0 | 45 | 15 | 26 | 6521 | 314668 | 60815 | 0.25 | 258 | n/a | n/a | n/a |  |  | full |
| delete the extra code of what verify-branch rejected: UNPINNED: `run_dir.main_tree` lets an `OSError` other than `FileNotFoundError` from reading git's files pass through, rather than raising `NoMainTree` or returning `missing`; UNPINNED: `merge_lock.main`, run from a subdirectory of a checkout whose `.git` is a file (submodule or `--separate-git-dir`), looks for `.git` at the worktree root and takes the lock in that checkout ⟦diff-checked⟧ ⟦branch-repair⟧ ⟦criterion 1⟧ | 2 | 1 | 0 | 0 | 0 | 0 | 39 | 16 | 24 | 6127 | 273962 | 60689 | 0.24 | unknown | n/a | n/a | n/a |  |  | full |
| `merge-lock.sh take`, run from a directory two levels below a submodule checkout and below a `--separate-git-dir` checkout, takes the lock at `<checkout>/.tdd/merge.lock`, as it does from the checkout's root; an earlier step of this plan already makes this hold, so the step adds its one case and changes no production code (one parametrized medium case with real git in `test_merge_lock_process.py`) ⟦added⟧ ⟦criterion 1⟧ | 4 | 1 | 0 | 0 | 0 | 0 | 96 | 33 | 56 | 14242 | 771941 | 144375 | 0.73 | 171 | 1/2 | unknown | unknown |  |  | pin |

The figure comparable across runs is turns, the same measurement on any model; dollars are not comparable, the same measurement only at the same VERI_MODEL, VERI_MODEL_DEVELOPER, VERI_MODEL_VERIFIER, VERI_MODEL_REVISE and VERI_MODEL_REVISE_GREEN.

#### By refactor pass

| step | pass | refactor | stopped | verdict | revise | wall s | $ |
| --- | ---: | ---: | --- | --- | ---: | ---: | ---: |
| `run_dir.main_tree`, asking real git, answers the checkout from a submodule checkout, from a submodule's linked worktree below the checkout and from one outside it, from a `--separate-git-dir` checkout and from a linked worktree below that checkout (one parametrized medium case, `@pytest.mark.process("git")`, in `test_run_dir_process.py`, reusing its `submodule` and `separate_git_dir` builders) ⟦criterion 1⟧ | 1 | 0/5 | nothing-left | skipped | 0 | 18 | 0.09 |
| `run_dir.main_tree` answers the path git itself lists for a plain clone whose root holds a file named `HEAD`, the clone reached directly and through a symlink: such a file does not make the clone a git directory, so the symlinked spelling is never the answer (one parametrized medium case with real git in `test_run_dir_process.py`) ⟦added⟧ ⟦criterion 2⟧ | 1 | 0/5 | nothing-left | skipped | 0 | 12 | 0.07 |
| `run_dir.main_tree` raises `NoMainTree`, its message naming the directory and saying its main working tree cannot be found, in a linked worktree of a bare repository and in one of a `--separate-git-dir` repository that sits outside its checkout (one parametrized medium case with real git in `test_run_dir_process.py`) ⟦criterion 2⟧ | 1 | 0/5 | nothing-left | skipped | 0 | 17 | 0.09 |
| `run_dir.main_tree` returns the caller's `missing`, `""` and `None` included, instead of raising, in a linked worktree of a bare repository and in one of a `--separate-git-dir` repository that sits outside its checkout (one parametrized medium case with real git in `test_run_dir_process.py`) ⟦criterion 2⟧ | 1 | 1/5 | nothing-structural | PASS | 0 | 134 | 0.21 |
| `issue-worktree.sh <n> <slug>`, run in a submodule checkout and in a `--separate-git-dir` checkout, cuts and prints `<checkout>/.tdd/wt/<n>` (one parametrized medium case with real git in `test_issue_worktree_process.py`) ⟦criterion 3⟧ | 1 | 0/5 | nothing-left | skipped | 0 | 20 | 0.12 |
| `issue-worktree.sh <n> <slug>`, run in a linked worktree of a bare repository, exits 2 with nothing on stdout, exactly one stderr line that starts `issue-worktree: ` and says the main working tree cannot be found, and no worktree added (one medium case with real git in `test_issue_worktree_process.py`) ⟦criterion 4⟧ | 1 | 0/5 | nothing-left | skipped | 0 | 17 | 0.09 |
| `fails_at_base.read_branch_base`, called for a submodule's linked worktree and for one below a `--separate-git-dir` checkout, neither holding a record of its own, reads the base recorded in the checkout's `.tdd/issue-<n>-branch-base` (one parametrized medium case with real git in `test_fails_at_base_process.py`) ⟦criterion 4⟧ | 1 | 0/5 | nothing-left | skipped | 0 | 26 | 0.12 |
| `fails_at_base.read_branch_base`, called for a linked worktree of a bare repository that holds its own `.tdd/issue-<n>-branch-base` record, reads that record as before, instead of raising `NoMainTree` before the worktree's own record is tried (one medium case with real git in `test_fails_at_base_process.py`) ⟦added⟧ ⟦criterion 4⟧ | 1 | 0/5 | nothing-left | skipped | 0 | 20 | 0.11 |
| `preflight_readiness.check_readiness`, run in a submodule checkout and in a `--separate-git-dir` checkout, finds the permission record at `<checkout>/.tdd/permissions-checked` and skips the permission rows (one parametrized medium case, git real and `ready-check.sh` faked, in `test_preflight_process.py`) ⟦criterion 4⟧ | 1 | 0/5 | nothing-left | skipped | 0 | 20 | 0.09 |
| `ready-check.sh` with no argument, run in a submodule checkout, checks that checkout, not the submodule's git directory (one medium case with real git in `test_ready_check_process.py`) | 1 | 2/5 | nothing-left | PASS | 0 | 145 | 0.26 |
| `ready-check.sh` with no argument, run in a linked worktree of a bare repository, exits 2 with nothing on stdout and a stderr line saying the main working tree cannot be found (one medium case with real git in `test_ready_check_process.py`) | 1 | 0/5 | nothing-left | skipped | 0 | 19 | 0.12 |
| `github-outage.sh`, run in a submodule checkout, reads the outage file at `<checkout>/.tdd/github-outage` (one medium case with real git in `test_github_outage_process.py`) | 1 | 0/5 | nothing-left | skipped | 0 | 17 | 0.11 |
| `merge-lock.sh take`, run in a submodule checkout, takes the lock at `<checkout>/.tdd/merge.lock` (one medium case with real git in `test_merge_lock_process.py`) | 1 | 1/5 | nothing-left | PASS | 0 | 131 | 0.31 |
| `run_dir.main_tree` answers the checkout from a `--separate-git-dir` checkout whose git directory is itself named `.git` in another directory, and from a linked worktree below that checkout, as `run_dir.main_tree_from_files` does, not the directory that holds that `.git` (one parametrized medium case with real git in `test_run_dir_process.py`) ⟦added⟧ ⟦criterion 1⟧ | 1 | 0/5 | nothing-left | skipped | 0 | 14 | 0.08 |
| `merge-lock.sh take`, run in a `--separate-git-dir` checkout whose git directory is itself named `.git` in another directory, takes the lock at `<checkout>/.tdd/merge.lock`, not beside that git directory (one medium case with real git in `test_merge_lock_process.py`) ⟦added⟧ ⟦criterion 1⟧ | 1 | 0/5 | nothing-left | skipped | 0 | 23 | 0.13 |
| `merge-lock.sh release`, and a `take` that takes over a dead holder's lock, each run in a submodule checkout and in a `--separate-git-dir` checkout, remove the holder's `veri-merge-<pr>.token` from the git common directory, where `<checkout>/.git` is a file (one parametrized medium case with real git in `test_merge_lock_process.py`) ⟦added⟧ ⟦criterion 1⟧ | 1 | 0/5 | nothing-left | skipped | 0 | 19 | 0.13 |
| fix the branch checks failure of `make test PY_SELECT='-m tree_audit'`: skills/tdd/scripts/tests/py/unit/test_tests_py_readme.py::test_every_helper_module_has_a_line_in_the_readme_and_the_readme_lists_no_other - AssertionError: assert ['README.md h...elper modul...; skills/tdd/scripts/tests/py/unit/test_veri_interface_index.py::test_every_module_is_in_exactly_one_group_of_the_index - AssertionError: modules in no group of veri/README.md; skills/tdd/scripts/tests/py/unit/test_veri_interface_index.py::test_no_group_imports_against_the_directions_the_index_states - AssertionError: imports against veri/README.md's directions: ['...; skills/tdd/scripts/tests/py/unit/test_direct_git_init.py::test_no_test_file_outside_the_list_runs_git_init_directly - AssertionError: ['test_run_dir_process.py'] run git init directly: build... ⟦suite-repair⟧ | 1 | 0/5 | nothing-left | skipped | 0 | 12 | 0.08 |
| fix what verify-branch rejected: UNPINNED: `run_dir.main_tree`, called with a symlinked path to a linked worktree below a plain clone, answers the path git lists, as before (criterion 2) ⟦branch-repair⟧ | 1 | 0/5 | nothing-left | skipped | 0 | 14 | 0.08 |

#### Structural pass

Stopped: nothing-structural

#### Refactor totals

| step | passes | transforms | landed nothing | stopped |
| --- | ---: | ---: | ---: | --- |
| `run_dir.main_tree`, asking real git, answers the checkout from a submodule checkout, from a submodule's linked worktree below the checkout and from one outside it, from a `--separate-git-dir` checkout and from a linked worktree below that checkout (one parametrized medium case, `@pytest.mark.process("git")`, in `test_run_dir_process.py`, reusing its `submodule` and `separate_git_dir` builders) ⟦criterion 1⟧ | 1 | 0 | 1 | nothing-left 1 |
| `run_dir.main_tree` answers the path git itself lists for a plain clone whose root holds a file named `HEAD`, the clone reached directly and through a symlink: such a file does not make the clone a git directory, so the symlinked spelling is never the answer (one parametrized medium case with real git in `test_run_dir_process.py`) ⟦added⟧ ⟦criterion 2⟧ | 1 | 0 | 1 | nothing-left 1 |
| `run_dir.main_tree` raises `NoMainTree`, its message naming the directory and saying its main working tree cannot be found, in a linked worktree of a bare repository and in one of a `--separate-git-dir` repository that sits outside its checkout (one parametrized medium case with real git in `test_run_dir_process.py`) ⟦criterion 2⟧ | 1 | 0 | 1 | nothing-left 1 |
| `run_dir.main_tree` returns the caller's `missing`, `""` and `None` included, instead of raising, in a linked worktree of a bare repository and in one of a `--separate-git-dir` repository that sits outside its checkout (one parametrized medium case with real git in `test_run_dir_process.py`) ⟦criterion 2⟧ | 1 | 1 | 0 | nothing-structural 1 |
| `issue-worktree.sh <n> <slug>`, run in a submodule checkout and in a `--separate-git-dir` checkout, cuts and prints `<checkout>/.tdd/wt/<n>` (one parametrized medium case with real git in `test_issue_worktree_process.py`) ⟦criterion 3⟧ | 1 | 0 | 1 | nothing-left 1 |
| `issue-worktree.sh <n> <slug>`, run in a linked worktree of a bare repository, exits 2 with nothing on stdout, exactly one stderr line that starts `issue-worktree: ` and says the main working tree cannot be found, and no worktree added (one medium case with real git in `test_issue_worktree_process.py`) ⟦criterion 4⟧ | 1 | 0 | 1 | nothing-left 1 |
| `fails_at_base.read_branch_base`, called for a submodule's linked worktree and for one below a `--separate-git-dir` checkout, neither holding a record of its own, reads the base recorded in the checkout's `.tdd/issue-<n>-branch-base` (one parametrized medium case with real git in `test_fails_at_base_process.py`) ⟦criterion 4⟧ | 1 | 0 | 1 | nothing-left 1 |
| `fails_at_base.read_branch_base`, called for a linked worktree of a bare repository that holds its own `.tdd/issue-<n>-branch-base` record, reads that record as before, instead of raising `NoMainTree` before the worktree's own record is tried (one medium case with real git in `test_fails_at_base_process.py`) ⟦added⟧ ⟦criterion 4⟧ | 1 | 0 | 1 | nothing-left 1 |
| `preflight_readiness.check_readiness`, run in a submodule checkout and in a `--separate-git-dir` checkout, finds the permission record at `<checkout>/.tdd/permissions-checked` and skips the permission rows (one parametrized medium case, git real and `ready-check.sh` faked, in `test_preflight_process.py`) ⟦criterion 4⟧ | 1 | 0 | 1 | nothing-left 1 |
| `ready-check.sh` with no argument, run in a submodule checkout, checks that checkout, not the submodule's git directory (one medium case with real git in `test_ready_check_process.py`) | 1 | 2 | 0 | nothing-left 1 |
| `ready-check.sh` with no argument, run in a linked worktree of a bare repository, exits 2 with nothing on stdout and a stderr line saying the main working tree cannot be found (one medium case with real git in `test_ready_check_process.py`) | 1 | 0 | 1 | nothing-left 1 |
| `github-outage.sh`, run in a submodule checkout, reads the outage file at `<checkout>/.tdd/github-outage` (one medium case with real git in `test_github_outage_process.py`) | 1 | 0 | 1 | nothing-left 1 |
| `merge-lock.sh take`, run in a submodule checkout, takes the lock at `<checkout>/.tdd/merge.lock` (one medium case with real git in `test_merge_lock_process.py`) | 1 | 1 | 0 | nothing-left 1 |
| `run_dir.main_tree` answers the checkout from a `--separate-git-dir` checkout whose git directory is itself named `.git` in another directory, and from a linked worktree below that checkout, as `run_dir.main_tree_from_files` does, not the directory that holds that `.git` (one parametrized medium case with real git in `test_run_dir_process.py`) ⟦added⟧ ⟦criterion 1⟧ | 1 | 0 | 1 | nothing-left 1 |
| `merge-lock.sh take`, run in a `--separate-git-dir` checkout whose git directory is itself named `.git` in another directory, takes the lock at `<checkout>/.tdd/merge.lock`, not beside that git directory (one medium case with real git in `test_merge_lock_process.py`) ⟦added⟧ ⟦criterion 1⟧ | 1 | 0 | 1 | nothing-left 1 |
| `merge-lock.sh release`, and a `take` that takes over a dead holder's lock, each run in a submodule checkout and in a `--separate-git-dir` checkout, remove the holder's `veri-merge-<pr>.token` from the git common directory, where `<checkout>/.git` is a file (one parametrized medium case with real git in `test_merge_lock_process.py`) ⟦added⟧ ⟦criterion 1⟧ | 1 | 0 | 1 | nothing-left 1 |
| fix the branch checks failure of `make test PY_SELECT='-m tree_audit'`: skills/tdd/scripts/tests/py/unit/test_tests_py_readme.py::test_every_helper_module_has_a_line_in_the_readme_and_the_readme_lists_no_other - AssertionError: assert ['README.md h...elper modul...; skills/tdd/scripts/tests/py/unit/test_veri_interface_index.py::test_every_module_is_in_exactly_one_group_of_the_index - AssertionError: modules in no group of veri/README.md; skills/tdd/scripts/tests/py/unit/test_veri_interface_index.py::test_no_group_imports_against_the_directions_the_index_states - AssertionError: imports against veri/README.md's directions: ['...; skills/tdd/scripts/tests/py/unit/test_direct_git_init.py::test_no_test_file_outside_the_list_runs_git_init_directly - AssertionError: ['test_run_dir_process.py'] run git init directly: build... ⟦suite-repair⟧ | 1 | 0 | 1 | nothing-left 1 |
| fix what verify-branch rejected: UNPINNED: `run_dir.main_tree`, called with a symlinked path to a linked worktree below a plain clone, answers the path git lists, as before (criterion 2) ⟦branch-repair⟧ | 1 | 0 | 1 | nothing-left 1 |
| issue | 19 | ? | ? | nothing-left 17, nothing-structural 2 |

#### Test-command seconds, by tier

| tier | run 1 s | run 2 s | run 3 s | run 4 s | run 5 s | run 6 s | run 7 s | run 8 s | run 9 s | run 10 s | run 11 s | run 12 s | run 13 s | run 14 s | run 15 s | run 16 s | run 17 s | run 18 s | run 19 s | run 20 s | run 21 s | run 22 s | run 23 s | run 24 s | run 25 s | run 26 s | run 27 s | run 28 s | run 29 s | run 30 s | run 31 s | run 32 s | run 33 s | run 34 s | run 35 s | run 36 s | run 37 s | run 38 s | run 39 s | run 40 s | run 41 s | run 42 s | run 43 s | run 44 s | run 45 s | run 46 s | run 47 s | run 48 s | run 49 s | run 50 s | run 51 s | run 52 s | run 53 s | run 54 s | run 55 s | run 56 s | run 57 s | run 58 s | run 59 s | run 60 s | run 61 s | run 62 s | run 63 s | run 64 s | run 65 s | run 66 s | run 67 s | run 68 s | run 69 s | run 70 s | run 71 s | run 72 s | run 73 s | run 74 s | run 75 s | run 76 s | run 77 s | run 78 s | run 79 s | run 80 s | run 81 s | run 82 s | run 83 s | run 84 s | run 85 s | run 86 s | run 87 s | run 88 s | run 89 s | run 90 s | run 91 s | run 92 s | run 93 s | run 94 s | run 95 s | run 96 s | run 97 s | run 98 s | run 99 s | run 100 s | run 101 s | run 102 s | run 103 s | run 104 s | run 105 s | run 106 s | run 107 s | run 108 s | run 109 s | run 110 s | run 111 s | run 112 s | run 113 s | run 114 s | run 115 s | run 116 s | run 117 s | run 118 s | run 119 s | run 120 s | run 121 s | run 122 s | run 123 s | run 124 s | run 125 s | run 126 s | run 127 s | run 128 s | run 129 s | run 130 s | run 131 s | run 132 s | run 133 s | run 134 s | run 135 s | run 136 s | run 137 s | run 138 s | run 139 s | run 140 s | run 141 s | run 142 s | run 143 s | run 144 s | run 145 s | run 146 s | run 147 s | run 148 s | run 149 s | run 150 s | run 151 s | run 152 s | run 153 s | run 154 s | run 155 s | run 156 s | run 157 s | run 158 s | run 159 s | run 160 s | run 161 s | run 162 s | run 163 s | run 164 s | run 165 s | run 166 s | run 167 s | run 168 s | run 169 s | run 170 s | run 171 s | run 172 s |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| changed | 12 | 12 | 11 | 12 | 0 | 10 | 11 | 11 | 10 | 10 | 10 | 0 | 11 | 3 | 11 | 10 | 13 | 13 | 0 | 11 | 11 | 12 | 14 | 0 | 12 | 12 | 3 | 11 | 13 | 15 | 11 | 26 | 41 | 0 | 15 | 14 | 25 | 41 | 0 | 25 | 22 | 22 | 12 | 15 | 19 | 24 | 0 | 16 | 15 | 16 | 24 | 0 | 15 | 12 | 11 | 25 | 13 | 11 | 14 | 18 | 0 | 11 | 25 | 26 | 16 | 16 | 14 | 27 | 27 | 0 | 17 | 16 | 16 | 17 | 16 | 25 | 12 | 19 | 18 | 18 | 26 | 17 | 15 | 28 | 34 | 0 | 11 | 13 | 11 | 12 | 13 | 11 | 11 | 30 | 11 | 10 | 17 | 20 | 19 | 0 | 14 | 36 | 12 | 11 | 11 | 12 | 12 | 0 | 13 | 11 | 11 | 20 | 23 | 0 | 13 | 13 | 19 | 19 | 24 | 0 | 14 | 33 | 31 | 19 | 31 | 32 | 17 | 14 | 13 | 13 | 16 | 16 | 67 | 18 | 67 | 19 | 29 | 16 | 16 | 17 | 17 | 0 | 14 | 76 | 14 | 80 | 13 | 12 | 3 | 3 | 3 | 58 | 12 | 13 | 10 | 12 | 0 | 5 | 17 | 82 | 15 | 76 | 12 | 11 | 12 | 3 | 60 | 4 | 56 | 10 | 12 | 9 |
| fast | 61 | 61 | 85 | 0 | 64 | 63 | 65 | 71 | 0 | 63 | 77 | 0 | 62 | 73 | 0 | 61 | 66 | 64 | 62 | 76 | 0 | 64 | 90 | 0 | 64 | 74 | 0 | 57 | 69 | 0 | 61 | 60 | 55 | 54 | 85 | 0 | 61 | 63 | 61 | 66 | 0 | 65 | 64 | 93 | 0 | 60 | 65 | 0 | 60 | 58 | 54 | 51 | 64 | 0 | 53 | 55 | 85 | 0 | 62 | 79 | 0 | 69 | 78 | 0 | 61 | 66 | 66 | 67 | 69 | 65 | 62 | 78 | 62 | 79 | 77 | 81 | 0 | 86 | 77 | 90 | 71 | 68 | 75 | 60 | 53 | 52 | 49 | 62 | 0 | 69 | 69 | 82 | 67 | 71 | 71 | 48 | 50 | 50 | 58 |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |
| target | 0 | 3 | 4 | 4 | 3 | 3 | 0 | 3 | 3 | 2 | 3 | 2 | 0 | 3 | 3 | 3 | 0 | 2 | 3 | 3 | 3 | 3 | 3 | 3 | 2 | 3 | 3 | 3 | 6 | 2 | 2 | 2 |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |

#### Stages

| stage | runs | ok | failed | no answer | nothing | unended | wall s |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| preflight | 15 | 13 | 1 | 1 | 0 | 0 | 1328 |
| rebase | 36 | 10 | 0 | 14 | 12 | 0 | 106 |
| baseline | 14 | 13 | 1 | 0 | 0 | 0 | 994 |
| push | 71 | 71 | 0 | 0 | 0 | 0 | 113 |
| refactor-loop | 18 | 18 | 0 | 0 | 0 | 0 | 2066 |
| structural | 1 | 1 | 0 | 0 | 0 | 0 | 506 |
| branch-checks | 7 | 6 | 1 | 0 | 0 | 0 | 679 |

#### Total

| run | turns | input | output | cache read | cache creation | $ |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| total | 1988 | 2932 | 843799 | 58110762 | 8707377 | 51.87 (estimate) |

Not counted: the CI wait after readying and `pr-finish.sh`, which run after this report is committed.

Green rejects by route: none

#### Launch cost, by role

| role | model | leaves | first-turn cache creation | first-turn cache read | first-turn input |
| --- | --- | ---: | ---: | ---: | ---: |
| verifier | claude-sonnet-5-6 | 81 | 991421 | 600754 | 162 |
| developer | claude-sonnet-5-6 | 100 | 973225 | 654687 | 200 |
| developer | claude-opus-5-6 | 6 | 87063 | 6145 | 12 |
