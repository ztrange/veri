### 📊 Metrics — issue 6569

Wall time for the issue: 61249 s, summed over the run's launches, without the time between them.
Seconds the machine was not running inside that span: 6 s, excluded from it.
Steps done: 79 of 79 planned.
GitHub calls: 978; largest kinds: GET repos/{owner}/{repo}/issues/{n} 217, POST repos/{owner}/{repo}/issues/{n}/comments 103, GET repos/{owner}/{repo}/issues/{n}/comments?per_page={v}&page={v} 102
Outcome: the run landed — its draft PR is https://github.com/ztrange/veri/pull/6573.
Lane: ready-for-agent
Bail: 1798580571 branch-rejected
Suite flakes: skills/tdd/scripts/tests/py/unit/test_idle_watch.py::test_4254_a_leg_idle_for_the_window_terms_its_workers_kills_those_alive_5_s_later_by_pid_and_exits_2_naming_the_last_case.
Cost is every leaf of the run, and the conductor own spending.
Conductor own spending: $30.57 over 525 turns, in 13 sessions, on opus (estimate).
The Conductor own spending figure is estimated: the output tokens of a session without a result record are not yet known.
Conductor context: first turn 22134 tokens, largest 190607 tokens
Conductor context: first turn 22134 tokens, largest 147338 tokens
Conductor context: first turn 22134 tokens, largest 132370 tokens
Conductor context: first turn 22134 tokens, largest 194543 tokens
Conductor context: first turn 22134 tokens, largest 133756 tokens
Conductor context: first turn 22134 tokens, largest 132821 tokens
Conductor context: first turn 22134 tokens, largest 161424 tokens
Conductor context: first turn 22134 tokens, largest 134270 tokens
Conductor context: first turn 22134 tokens, largest 149416 tokens
Conductor context: first turn 22134 tokens, largest 134369 tokens
Conductor context: first turn 22134 tokens, largest 185266 tokens
Conductor context: first turn 22128 tokens, largest 144473 tokens
Conductor context: first turn 22128 tokens, largest 124143 tokens
The per-turn dollars are estimated: each turn's non-output usage priced, plus a share of the result record's remaining cost.

#### Conductor per turn

| turn | dollars | context |
| --- | ---: | ---: |
| 1 | $0.16 | 22134 |
| 2 | $-0.14 | 29042 |
| 3 | $-0.15 | 34790 |
| 4 | $0.03 | 46610 |
| 5 | $0.37 | 68879 |
| 6 | $0.50 | 94580 |
| 7 | $0.61 | 122500 |
| 8 | $0.29 | 138231 |
| 9 | $0.44 | 158536 |
| 10 | $0.09 | 166092 |
| 11 | $0.14 | 174758 |
| 12 | $0.03 | 179320 |
| 13 | $0.11 | 186462 |
| 14 | $-0.01 | 189222 |
| 15 | $-0.07 | 189782 |
| 16 | $-0.06 | 190607 |
| 17 | $-0.19 | 22134 |
| 18 | $0.02 | 29372 |
| 19 | $0.02 | 36029 |
| 20 | $0.21 | 48785 |
| 21 | $0.02 | 54502 |
| 22 | $-0.08 | 56827 |
| 23 | $0.15 | 66350 |
| 24 | $0.36 | 82775 |
| 25 | $0.01 | 86302 |
| 26 | $0.18 | 95460 |
| 27 | $0.00 | 98352 |
| 28 | $0.07 | 103231 |
| 29 | $0.11 | 109428 |
| 30 | $-0.01 | 111228 |
| 31 | $0.25 | 121494 |
| 32 | $0.03 | 123974 |
| 33 | $-0.02 | 124543 |
| 34 | $0.02 | 126583 |
| 35 | $0.42 | 141689 |
| 36 | $0.11 | 145880 |
| 37 | $0.04 | 147338 |
| 38 | $-0.18 | 22134 |
| 39 | $0.07 | 30487 |
| 40 | $-0.03 | 35100 |
| 41 | $0.37 | 52669 |
| 42 | $0.34 | 68408 |
| 43 | $-0.04 | 70838 |
| 44 | $-0.01 | 74014 |
| 45 | $-0.06 | 75390 |
| 46 | $0.00 | 78677 |
| 47 | $-0.07 | 79459 |
| 48 | $0.23 | 90223 |
| 49 | $0.21 | 99811 |
| 50 | $0.08 | 104867 |
| 51 | $-0.02 | 105823 |
| 52 | $0.47 | 123213 |
| 53 | $-0.01 | 123975 |
| 54 | $0.05 | 126428 |
| 55 | $0.00 | 127340 |
| 56 | $0.10 | 131452 |
| 57 | $0.01 | 132370 |
| 58 | $-0.19 | 22134 |
| 59 | $0.00 | 28863 |
| 60 | $0.03 | 36113 |
| 61 | $0.48 | 57615 |
| 62 | $-0.11 | 58674 |
| 63 | $0.03 | 64587 |
| 64 | $0.21 | 75751 |
| 65 | $0.14 | 84182 |
| 66 | $0.08 | 90415 |
| 67 | $0.05 | 95017 |
| 68 | $-0.01 | 97735 |
| 69 | $-0.02 | 99724 |
| 70 | $0.09 | 105251 |
| 71 | $-0.03 | 106652 |
| 72 | $-0.05 | 107224 |
| 73 | $-0.04 | 108058 |
| 74 | $-0.05 | 108569 |
| 75 | $-0.06 | 108992 |
| 76 | $-0.05 | 109440 |
| 77 | $-0.05 | 109806 |
| 78 | $-0.03 | 110772 |
| 79 | $-0.01 | 112500 |
| 80 | $-0.03 | 113518 |
| 81 | $-0.05 | 113916 |
| 82 | $-0.05 | 114215 |
| 83 | $-0.05 | 114451 |
| 84 | $-0.02 | 115459 |
| 85 | $0.16 | 122665 |
| 86 | $0.37 | 136559 |
| 87 | $0.37 | 149643 |
| 88 | $0.24 | 157697 |
| 89 | $0.43 | 171765 |
| 90 | $0.32 | 181467 |
| 91 | $0.22 | 187328 |
| 92 | $0.11 | 189167 |
| 93 | $0.18 | 193353 |
| 94 | $0.10 | 194543 |
| 95 | $0.32 | 22134 |
| 96 | $0.08 | 30456 |
| 97 | $-0.01 | 35621 |
| 98 | $0.24 | 48788 |
| 99 | $-0.03 | 51946 |
| 100 | $0.10 | 59606 |
| 101 | $-0.10 | 60222 |
| 102 | $-0.05 | 62278 |
| 103 | $0.30 | 76288 |
| 104 | $0.04 | 80646 |
| 105 | $0.17 | 88995 |
| 106 | $0.34 | 102930 |
| 107 | $0.00 | 104538 |
| 108 | $0.04 | 107357 |
| 109 | $0.06 | 110976 |
| 110 | $-0.02 | 111754 |
| 111 | $-0.03 | 112066 |
| 112 | $-0.02 | 112473 |
| 113 | $0.03 | 114783 |
| 114 | $0.05 | 117488 |
| 115 | $-0.02 | 117928 |
| 116 | $0.07 | 121067 |
| 117 | $-0.01 | 121690 |
| 118 | $-0.01 | 122261 |
| 119 | $0.13 | 127125 |
| 120 | $0.03 | 128672 |
| 121 | $0.10 | 132514 |
| 122 | $0.03 | 133756 |
| 123 | $0.27 | 22134 |
| 124 | $0.02 | 29839 |
| 125 | $-0.17 | 31430 |
| 126 | $0.08 | 40755 |
| 127 | $0.25 | 55579 |
| 128 | $-0.14 | 56684 |
| 129 | $-0.09 | 58982 |
| 130 | $-0.10 | 61327 |
| 131 | $0.17 | 72370 |
| 132 | $0.27 | 86113 |
| 133 | $0.58 | 109670 |
| 134 | $0.35 | 124176 |
| 135 | $0.00 | 126355 |
| 136 | $0.06 | 130701 |
| 137 | $-0.02 | 131982 |
| 138 | $-0.03 | 132821 |
| 139 | $-0.19 | 22134 |
| 140 | $0.03 | 29582 |
| 141 | $-0.04 | 34375 |
| 142 | $0.15 | 45224 |
| 143 | $0.15 | 55668 |
| 144 | $-0.11 | 56573 |
| 145 | $-0.03 | 60265 |
| 146 | $-0.10 | 61471 |
| 147 | $0.28 | 75577 |
| 148 | $-0.01 | 78824 |
| 149 | $-0.05 | 80747 |
| 150 | $0.01 | 84533 |
| 151 | $-0.02 | 87182 |
| 152 | $0.03 | 91547 |
| 153 | $0.41 | 108119 |
| 154 | $0.40 | 123790 |
| 155 | $0.33 | 136149 |
| 156 | $0.07 | 139030 |
| 157 | $0.14 | 144247 |
| 158 | $0.14 | 149225 |
| 159 | $0.06 | 151567 |
| 160 | $0.03 | 152505 |
| 161 | $0.20 | 159121 |
| 162 | $0.08 | 161424 |
| 163 | $-0.17 | 22134 |
| 164 | $0.04 | 29198 |
| 165 | $-0.02 | 33919 |
| 166 | $0.27 | 48286 |
| 167 | $0.15 | 57599 |
| 168 | $-0.06 | 59525 |
| 169 | $0.29 | 73108 |
| 170 | $0.01 | 76648 |
| 171 | $-0.02 | 79265 |
| 172 | $0.04 | 83247 |
| 173 | $0.35 | 97707 |
| 174 | $-0.03 | 98678 |
| 175 | $0.02 | 101327 |
| 176 | $0.00 | 103020 |
| 177 | $0.01 | 105271 |
| 178 | $0.02 | 107516 |
| 179 | $0.27 | 117896 |
| 180 | $0.17 | 124613 |
| 181 | $0.05 | 126784 |
| 182 | $0.05 | 128963 |
| 183 | $0.10 | 132781 |
| 184 | $0.04 | 134270 |
| 185 | $-0.16 | 22134 |
| 186 | $0.03 | 28835 |
| 187 | $-0.03 | 32916 |
| 188 | $0.15 | 42717 |
| 189 | $0.27 | 56144 |
| 190 | $-0.01 | 59513 |
| 191 | $-0.04 | 61855 |
| 192 | $-0.07 | 63144 |
| 193 | $0.30 | 76590 |
| 194 | $0.11 | 82842 |
| 195 | $0.11 | 89008 |
| 196 | $0.01 | 91585 |
| 197 | $0.05 | 95213 |
| 198 | $0.10 | 100425 |
| 199 | $0.02 | 102582 |
| 200 | $0.06 | 105968 |
| 201 | $0.01 | 107452 |
| 202 | $0.23 | 116336 |
| 203 | $0.02 | 117733 |
| 204 | $-0.01 | 118285 |
| 205 | $0.05 | 120608 |
| 206 | $0.00 | 121242 |
| 207 | $0.01 | 121778 |
| 208 | $0.01 | 122624 |
| 209 | $0.20 | 129997 |
| 210 | $0.11 | 133595 |
| 211 | $0.07 | 135809 |
| 212 | $0.18 | 141600 |
| 213 | $0.08 | 143867 |
| 214 | $0.05 | 144918 |
| 215 | $0.06 | 146184 |
| 216 | $0.07 | 147631 |
| 217 | $0.05 | 148712 |
| 218 | $0.05 | 149416 |
| 219 | $0.28 | 22134 |
| 220 | $0.02 | 29804 |
| 221 | $-0.03 | 35449 |
| 222 | $0.57 | 60640 |
| 223 | $-0.02 | 64972 |
| 224 | $-0.10 | 66459 |
| 225 | $0.25 | 79649 |
| 226 | $0.07 | 86268 |
| 227 | $0.20 | 96587 |
| 228 | $-0.02 | 99378 |
| 229 | $-0.03 | 101472 |
| 230 | $0.14 | 109214 |
| 231 | $-0.02 | 110986 |
| 232 | $0.18 | 119464 |
| 233 | $0.03 | 122690 |
| 234 | $0.03 | 125795 |
| 235 | $0.03 | 128565 |
| 236 | $0.08 | 132938 |
| 237 | $0.00 | 134369 |
| 238 | $-0.21 | 22134 |
| 239 | $0.02 | 29736 |
| 240 | $0.16 | 41876 |
| 241 | $0.01 | 48178 |
| 242 | $-0.08 | 50970 |
| 243 | $0.00 | 56825 |
| 244 | $-0.07 | 59550 |
| 245 | $0.19 | 71117 |
| 246 | $0.04 | 76975 |
| 247 | $0.19 | 87502 |
| 248 | $0.04 | 92648 |
| 249 | $0.82 | 123546 |
| 250 | $-0.02 | 124813 |
| 251 | $0.10 | 129756 |
| 252 | $0.10 | 134960 |
| 253 | $0.02 | 136786 |
| 254 | $0.03 | 139196 |
| 255 | $0.05 | 142010 |
| 256 | $0.05 | 144652 |
| 257 | $0.03 | 146560 |
| 258 | $0.07 | 149540 |
| 259 | $0.14 | 154685 |
| 260 | $0.00 | 155356 |
| 261 | $0.08 | 158151 |
| 262 | $0.01 | 158694 |
| 263 | $0.01 | 159305 |
| 264 | $0.02 | 160039 |
| 265 | $0.10 | 163398 |
| 266 | $0.02 | 164066 |
| 267 | $0.02 | 164726 |
| 268 | $0.03 | 165382 |
| 269 | $0.27 | 174260 |
| 270 | $0.04 | 175105 |
| 271 | $0.05 | 176237 |
| 272 | $0.19 | 181575 |
| 273 | $0.05 | 182304 |
| 274 | $0.07 | 183871 |
| 275 | $0.08 | 185266 |
| 276 | $0.29 | 22128 |
| 277 | $0.02 | 29211 |
| 278 | $0.12 | 39525 |
| 279 | $0.03 | 46274 |
| 280 | $0.04 | 53150 |
| 281 | $0.00 | 58061 |
| 282 | $0.13 | 67294 |
| 283 | $0.21 | 78787 |
| 284 | $0.11 | 86386 |
| 285 | $-0.05 | 88068 |
| 286 | $0.04 | 92762 |
| 287 | $0.06 | 97872 |
| 288 | $0.03 | 101822 |
| 289 | $0.01 | 104621 |
| 290 | $0.08 | 109708 |
| 291 | $0.04 | 113353 |
| 292 | $0.36 | 127633 |
| 293 | $0.04 | 130124 |
| 294 | $-0.02 | 130767 |
| 295 | $-0.01 | 131712 |
| 296 | $0.08 | 135442 |
| 297 | $0.18 | 142412 |
| 298 | $0.04 | 144473 |
| 299 | $0.53 | 22128 |
| 300 | $0.24 | 29141 |
| 301 | $0.16 | 33017 |
| 302 | $0.33 | 42313 |
| 303 | $0.20 | 46706 |
| 304 | $0.20 | 51160 |
| 305 | $0.29 | 58296 |
| 306 | $0.23 | 63106 |
| 307 | $0.20 | 66621 |
| 308 | $0.23 | 70937 |
| 309 | $0.55 | 85824 |
| 310 | $0.28 | 91011 |
| 311 | $0.15 | 91501 |
| 312 | $0.17 | 92622 |
| 313 | $0.15 | 93033 |
| 314 | $0.18 | 94256 |
| 315 | $0.31 | 99889 |
| 316 | $0.22 | 102141 |
| 317 | $0.29 | 106715 |
| 318 | $0.30 | 111273 |
| 319 | $0.22 | 113176 |
| 320 | $0.21 | 114557 |
| 321 | $0.32 | 119656 |
| 322 | $0.20 | 120257 |
| 323 | $0.19 | 120717 |
| 324 | $0.26 | 123271 |
| 325 | $0.20 | 123673 |
| 326 | $0.20 | 124143 |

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
| between | 260 | 20.49 |
| plan | 6 | 2.30 |
| untimed | 199 | 0.00 |
| refactor-loop | 15 | 3.42 |
| develop-green | 8 | -0.16 |
| develop-red | 3 | 0.51 |
| verify-green | 2 | -0.03 |
| verify-red | 1 | -0.05 |
| develop-refactor | 1 | -0.05 |
| develop-structural | 1 | 0.14 |
| verify-transform | 1 | 0.14 |
| verify-branch | 25 | 3.76 |
| structural | 3 | 0.10 |

Models requested: VERI_MODEL unset, VERI_MODEL_DEVELOPER unset, VERI_MODEL_VERIFIER unset, VERI_MODEL_REVISE unset, VERI_MODEL_REVISE_GREEN unset, VERI_EFFORT_VERIFIER unset; models that answered: claude-opus-5-6, claude-sonnet-5-5, claude-sonnet-5-6.

#### By phase

| phase | attempts | PASS | REJECT | kills | wall s | API s | turns | input | output | cache read | cache creation | $ |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| contradiction | 26 | 0 | 0 | 0 | 199 | 151 | 26 | 52 | 20241 | 29544 | 366794 | 1.12 |
| legacy | 1 | 0 | 0 | 0 | 50 | 25 | 5 | 8 | 3969 | 94296 | 49769 | 0.17 |
| plan | 10 | 6 | 4 | 0 | 572 | 508 | 81 | 108 | 73846 | 2788274 | 726379 | 2.83 |
| red | 110 | 33 | 1 | 0 | 6105 | 2473 | 857 | 1508 | 356241 | 20200225 | 3557781 | 14.68 |
| green | 68 | 33 | 1 | 0 | 4406 | 1320 | 452 | 782 | 181843 | 9353772 | 1793870 | 7.37 |
| refactor | 35 | 2 | 0 | 0 | 962 | 647 | 182 | 316 | 88356 | 3574850 | 1088354 | 3.96 |
| pin | 42 | 42 | 0 | 0 | 879 | 508 | 191 | 362 | 71410 | 3368245 | 920365 | 3.35 |
| prose | 9 | 0 | 0 | 0 | 217 | 198 | 9 | 18 | 33130 | 55859 | 247385 | 0.96 |
| skill-edit | 2 | 0 | 0 | 0 | 30 | 23 | 10 | 16 | 3600 | 286842 | 95651 | 0.30 |
| trace-rows | 2 | 0 | 0 | 0 | 25 | 16 | 7 | 14 | 2072 | 87684 | 30497 | 0.11 |
| diff | 6 | 3 | 0 | 0 | 1089 | 197 | 63 | 104 | 26931 | 1517763 | 213562 | 0.96 |
| predicate | 17 | 0 | 0 | 0 | 208 | 163 | 62 | 124 | 19988 | 933003 | 249629 | 0.92 |
| cover | 5 | 0 | 0 | 0 | 168 | 72 | 28 | 56 | 10008 | 543159 | 102131 | 0.41 |
| structural | 5 | 0 | 0 | 0 | 255 | 106 | 40 | 72 | 15585 | 810175 | 114209 | 0.52 |
| transform | 5 | 5 | 0 | 0 | 510 | 54 | 26 | 46 | 7052 | 360585 | 79299 | 0.30 |
| test-quality | 1 | 0 | 0 | 0 | 54 | 52 | 14 | 10 | 8009 | 192529 | 164734 | 0.51 |
| branch | 8 | 1 | 5 | 0 | 12944 | 595 | 128 | 170 | 89853 | 4540715 | 1477006 | 5.05 |

#### REJECT outcomes

| phase | REJECT | caught | flipped | overturned | unresolved | pending | untracked |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| plan | 4 | 4 | 0 | 0 | 0 | 0 | 0 |
| red | 1 | 1 | 0 | 0 | 0 | 0 | 0 |
| green | 1 | 1 | 0 | 0 | 0 | 0 | 0 |
| branch | 5 | 5 | 0 | 0 | 0 | 0 | 0 |

#### By model

| role | model | attempts | PASS | REJECT | kills | wall s | API s | turns | input | output | cache read | cache creation | $ |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| developer | claude-sonnet-5-6 | 171 | 0 | 0 | 0 | 8307 | 3713 | 1231 | 2230 | 521828 | 29652727 | 5535702 | 22.03 |
| verifier | claude-sonnet-5-6 | 140 | 125 | 11 | 0 | 19609 | 2903 | 869 | 1390 | 417916 | 17827185 | 4876419 | 18.16 |
| developer | claude-opus-5-6 | 4 | 0 | 0 | 0 | 311 | 120 | 36 | 60 | 15419 | 885363 | 155464 | 0.97 |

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
| red | 361 | 0.84 | 24 | 0.15 |
| green | 253 | 0.58 | 0 | 0.00 |
| refactor | 0 | 0.00 | 0 | 0.00 |
| pin | 0 | 0.00 | 22 | 0.10 |
| prose | 0 | 0.00 | 0 | 0.00 |
| skill-edit | 0 | 0.00 | 0 | 0.00 |
| trace-rows | 0 | 0.00 | 0 | 0.00 |
| diff | 0 | 0.00 | 0 | 0.00 |
| predicate | 0 | 0.00 | 0 | 0.00 |
| cover | 0 | 0.00 | 0 | 0.00 |
| structural | 0 | 0.00 | 0 | 0.00 |
| transform | 0 | 0.00 | 0 | 0.00 |
| test-quality | 0 | 0.00 | 0 | 0.00 |
| branch | 0 | 0.00 | 0 | 0.00 |

#### By step

| step | attempts | PASS | REJECT | kills | retries | no-verdict | API s | turns | input | output | cache read | cache creation | $ | wall s | revise | refactor | stopped | crossed at | split | kind |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | --- | --- | --- | --- | --- | --- | --- |
| in the `branch` phase a `MOVED_GAP:` line written before the verdict line is kept in the reason together with the reason that follows the verdict; the case is small, in `skills/tdd/scripts/tests/py/unit/test_verify.py`, driven through `verify.main` with the phase `branch`, as is every later case of criterion 1 ⟦criterion 1⟧ | 5 | 2 | 0 | 0 | 0 | 0 | 81 | 34 | 60 | 10903 | 765084 | 139663 | 0.53 | 425 | unknown | 0/5 | nothing-left |  |  | full |
| in the `green` phase a `MOVED_GAP:` line before the verdict line is left out of the reason that follows the verdict ⟦passes-at-base⟧ ⟦criterion 1⟧ | 5 | 2 | 0 | 0 | 0 | 0 | 96 | 32 | 56 | 13413 | 605409 | 128416 | 0.52 | 570 | unknown | 0/5 | nothing-left |  |  | full |
| in the `green` phase a `MOVED_GAP:` line before a verdict line that has no reason after it is left out of the reason, as it was before this run ⟦added⟧ ⟦criterion 1⟧ | 5 | 2 | 0 | 0 | 0 | 0 | 80 | 29 | 52 | 11705 | 649368 | 139844 | 0.53 | 392 | unknown | 0/5 | nothing-left |  |  | full |
| in the `branch` phase a `MOVED_GAP:` line before the verdict line is kept in the reason when it is written in another case, with leading space, as a list bullet or behind an opening backtick, the leniency `verify-branch.sh` gives `UNPINNED:`; one parametrized case ⟦criterion 1⟧ | 5 | 2 | 0 | 0 | 0 | 0 | 83 | 33 | 54 | 12258 | 621092 | 123561 | 0.49 | 522 | unknown | 0/5 | nothing-left |  |  | full |
| in the `branch` phase an `UNPINNED:` line before the verdict line is kept in the reason when it is written as a list bullet or behind an opening backtick; one parametrized case ⟦criterion 1⟧ | 5 | 2 | 0 | 0 | 0 | 0 | 73 | 27 | 50 | 10283 | 561807 | 128453 | 0.48 | unknown | unknown | 0/5 | nothing-left |  |  | full |
| in the `green` phase an `UNPINNED:` line before the verdict line, written as a list bullet or behind an opening backtick, is left out of the reason that follows the verdict; one parametrized case ⟦passes-at-base⟧ ⟦criterion 1⟧ | 2 | 1 | 0 | 0 | 0 | 0 | 27 | 9 | 18 | 3904 | 188598 | 45616 | 0.17 | unknown | unknown | unknown | unknown |  |  | pin |
| in the `branch` phase `MOVED_GAP:` lines that follow the verdict line are kept in the reason, for a PASS and for a REJECT that also holds an `UNPINNED:` line; one parametrized case over the two ⟦passes-at-base⟧ ⟦criterion 1⟧ | 2 | 1 | 0 | 0 | 0 | 0 | 31 | 14 | 24 | 4469 | 249339 | 45497 | 0.18 | unknown | unknown | unknown | unknown |  |  | pin |
| in the `branch` phase a `REASON:` block before a REJECT verdict line is kept in the reason when only `MOVED_GAP:` lines follow that verdict line ⟦criterion 1⟧ | 5 | 2 | 0 | 0 | 0 | 0 | 92 | 28 | 52 | 13669 | 534621 | 119384 | 0.49 | unknown | unknown | 0/5 | nothing-left |  |  | full |
| in the `branch` phase a reason written on the verdict line itself (`VERDICT: REJECT — <reason>`) is kept in the reason when only `MOVED_GAP:` lines follow it ⟦criterion 1⟧ | 5 | 2 | 0 | 0 | 0 | 0 | 92 | 26 | 46 | 12917 | 482504 | 123507 | 0.49 | unknown | unknown | 0/5 | nothing-left |  |  | full |
| in the `branch` phase a PASS whose reply holds an `UNPINNED:` line is relaunched under `VERI_NO_VERDICT_RETRIES`, the relaunch journalled with `cause=no-verdict`, and the next reply's verdict stands ⟦criterion 1⟧ | 5 | 2 | 0 | 0 | 0 | 0 | 118 | 35 | 62 | 16338 | 805207 | 159695 | 0.64 | unknown | unknown | 0/5 | nothing-left |  |  | full |
| in the `green` phase a PASS whose reply holds an `UNPINNED:` line stays a PASS and is not relaunched ⟦passes-at-base⟧ ⟦criterion 1⟧ | 2 | 1 | 0 | 0 | 0 | 0 | 43 | 21 | 32 | 6813 | 479005 | 66154 | 0.28 | unknown | unknown | unknown | unknown |  |  | pin |
| in the `branch` phase a PASS whose `UNPINNED:` line is written in another case, with leading space, as a list bullet or behind an opening backtick is relaunched as one with the plain label is; one parametrized case ⟦criterion 1⟧ | 2 | 1 | 0 | 0 | 0 | 0 | 36 | 14 | 28 | 5143 | 350929 | 57799 | 0.23 | unknown | unknown | unknown | unknown |  |  | pin |
| in the `branch` phase a PASS with a `MOVED_GAP:` line whose behaviour text itself quotes `UNPINNED:` stays a PASS and is not relaunched ⟦passes-at-base⟧ ⟦criterion 1⟧ | 2 | 1 | 0 | 0 | 0 | 0 | 36 | 14 | 28 | 5252 | 325773 | 55712 | 0.22 | 176 | unknown | unknown | unknown |  |  | pin |
| in the `branch` phase a REJECT whose reason holds nothing but `MOVED_GAP:` lines is relaunched under `VERI_NO_VERDICT_RETRIES`, the relaunch journalled with `cause=no-verdict` ⟦criterion 1⟧ | 5 | 2 | 0 | 0 | 0 | 0 | 88 | 32 | 52 | 13389 | 594883 | 141639 | 0.55 | 604 | unknown | 0/5 | nothing-left |  |  | full |
| in the `green` phase a REJECT whose reason holds nothing but `MOVED_GAP:` lines stays a REJECT and is not relaunched ⟦passes-at-base⟧ ⟦criterion 1⟧ | 2 | 1 | 0 | 0 | 0 | 0 | 45 | 17 | 32 | 6670 | 450267 | 58736 | 0.26 | 182 | unknown | unknown | unknown |  |  | pin |
| in the `branch` phase a REJECT whose reason holds nothing but `MOVED_GAP:` lines written in another case, with leading space, as list bullets or behind an opening backtick is relaunched as one with the plain label is; one parametrized case ⟦criterion 1⟧ | 2 | 1 | 0 | 0 | 0 | 0 | 38 | 12 | 22 | 4890 | 229519 | 44423 | 0.18 | 169 | unknown | unknown | unknown |  |  | pin |
| in the `branch` phase a REJECT that holds `MOVED_GAP:` lines and a plain reason after its verdict line stays a REJECT and is not relaunched ⟦passes-at-base⟧ ⟦criterion 1⟧ | 2 | 1 | 0 | 0 | 0 | 0 | 33 | 12 | 22 | 4523 | 288765 | 64220 | 0.23 | 169 | unknown | unknown | unknown |  |  | pin |
| in the `branch` phase a REJECT with no reason and no `MOVED_GAP:` line at all stays a REJECT and is not relaunched ⟦passes-at-base⟧ ⟦criterion 1⟧ | 2 | 1 | 0 | 0 | 0 | 0 | 47 | 15 | 30 | 6165 | 416796 | 57064 | 0.25 | 179 | unknown | unknown | unknown |  |  | pin |
| in the `branch` phase a contradictory verdict that comes back once the `VERI_NO_VERDICT_RETRIES` budget is spent exits 2, its verdict event `malformed` with `cause=no-verdict`; one parametrized case over a PASS with an `UNPINNED:` line and a REJECT with only `MOVED_GAP:` lines. That `verify-branch.sh` adds no repair step on that exit 2 is pinned by `test_4472_a_verdict_branch_leaf_ending_with_no_verdict_exits_2_appends_no_step_and_records_no_branch_rejected_bail` ⟦criterion 1⟧ | 5 | 2 | 0 | 0 | 0 | 0 | 82 | 32 | 56 | 11579 | 703008 | 155455 | 0.57 | 589 | unknown | 0/5 | nothing-left |  |  | full |
| a REJECT whose reason holds an `UNPINNED:` line and a `MOVED_GAP:` line appends a repair step for the `UNPINNED:` line alone; the case is small, in `skills/tdd/scripts/tests/py/unit/test_verify_branch.py`, driven through `verify_branch.main` with GitHub faked, as is every later case of criterion 2 ⟦passes-at-base⟧ ⟦criterion 2⟧ | 2 | 1 | 0 | 0 | 0 | 0 | 31 | 12 | 20 | 4919 | 221117 | 50857 | 0.20 | 157 | unknown | unknown | unknown |  |  | pin |
| a REJECT whose reason holds a plain reason and `MOVED_GAP:` lines appends one `⟦diff-checked⟧` repair step that carries the plain reason and none of the `MOVED_GAP:` lines ⟦criterion 2⟧ | 5 | 2 | 0 | 0 | 0 | 0 | 104 | 44 | 68 | 15521 | 976370 | 137577 | 0.60 | 522 | unknown | 0/5 | nothing-left |  |  | full |
| a REJECT whose reason holds a plain reason and a `MOVED_GAP:` line written in another case, with leading space, as a list bullet or behind an opening backtick appends a repair step that carries none of that line; one parametrized case ⟦criterion 2⟧ | 2 | 1 | 0 | 0 | 0 | 0 | 29 | 11 | 20 | 4521 | 206976 | 47957 | 0.19 | 151 | unknown | unknown | unknown |  |  | pin |
| a REJECT with `MOVED_GAP:` lines writes no `.tdd/issue-<n>-moved-gaps.md` and files no issue ⟦passes-at-base⟧ ⟦criterion 2⟧ | 2 | 1 | 0 | 0 | 0 | 0 | 40 | 12 | 24 | 6219 | 336442 | 62518 | 0.25 | 171 | unknown | unknown | unknown |  |  | pin |
| a PASS with no `MOVED_GAP:` line writes no `.tdd/issue-<n>-moved-gaps.md` and makes no GitHub call ⟦passes-at-base⟧ ⟦criterion 2⟧ | 2 | 1 | 0 | 0 | 0 | 0 | 46 | 16 | 28 | 6873 | 367608 | 70228 | 0.28 | 171 | unknown | unknown | unknown |  |  | pin |
| a PASS whose reason holds `MOVED_GAP:` lines writes every one of them, its file, symbol and behaviour, to `.tdd/issue-<n>-moved-gaps.md` in the worktree and exits 0; a new module this step adds under `skills/tdd/scripts/veri/` gets its entry in `skills/tdd/scripts/veri/README.md` in the same step, and the case fakes the GitHub calls the later steps add (list, label, create) ⟦criterion 2⟧ | 5 | 2 | 0 | 0 | 0 | 0 | 97 | 32 | 54 | 14345 | 636233 | 145118 | 0.57 | 468 | unknown | 0/5 | nothing-left |  |  | full |
| a PASS whose `MOVED_GAP:` line is written in another case, with leading space, as a list bullet or behind an opening backtick writes that gap to `.tdd/issue-<n>-moved-gaps.md`; one parametrized case ⟦criterion 2⟧ | 2 | 1 | 0 | 0 | 0 | 0 | 38 | 11 | 22 | 5064 | 239050 | 50044 | 0.20 | 163 | unknown | unknown | unknown |  |  | pin |
| a PASS with `MOVED_GAP:` lines, run with a `VERI_LABEL` that names a lane, files one issue titled `Replace the untested code #<n> moved`, labelled exactly `legacy`, `candidate` and `filed-by:<lane>`, the lane as `tunables.lane_of` reads it from `VERI_LABEL`, so neither the opt-in label nor `refactor` ⟦criterion 2⟧ | 5 | 2 | 0 | 0 | 0 | 0 | 129 | 38 | 60 | 16902 | 821327 | 189825 | 0.73 | 500 | unknown | 0/5 | nothing-left |  |  | full |
| a PASS with `MOVED_GAP:` lines, run with a `VERI_LABEL` that names no lane, files that issue with `filed-by:main` as its lane label ⟦criterion 2⟧ | 2 | 1 | 0 | 0 | 0 | 0 | 31 | 10 | 20 | 4275 | 205410 | 50906 | 0.19 | 152 | unknown | unknown | unknown |  |  | pin |
| a label of that issue the repository lacks (`legacy`) is created before the issue is filed ⟦criterion 2⟧ | 5 | 2 | 0 | 0 | 0 | 0 | 89 | 31 | 54 | 12435 | 693454 | 159534 | 0.59 | 512 | unknown | 0/5 | nothing-left |  |  | full |
| a label of that issue the repository already has does not stop the issue from being filed ⟦criterion 2⟧ | 2 | 1 | 0 | 0 | 0 | 0 | 28 | 12 | 20 | 3747 | 253963 | 73468 | 0.25 | unknown | unknown | unknown | unknown |  |  | already-satisfied |
| the filed issue's body lists each gap, has one acceptance criterion (the listed code is replaced by a component built with TDD and deleted, and its pins are gone), a `## Blocked by` section with `- #<n>`, and the `Test command:` line of the repository's all-tests command ⟦criterion 2⟧ | 6 | 3 | 0 | 0 | 0 | 0 | 147 | 46 | 72 | 20127 | 1005039 | 202958 | 0.81 | 751 | unknown | 1/5 | nothing-structural |  |  | full |
| when no all-tests command resolves, the filed issue's body has no `Test command:` line and the issue is still filed ⟦criterion 2⟧ | 2 | 1 | 0 | 0 | 0 | 0 | 42 | 14 | 26 | 5914 | 305792 | 57311 | 0.23 | 176 | unknown | unknown | unknown |  |  | pin |
| the filed issue's body carries no local path of the run or the home directory, a `MOVED_GAP:` line naming one being redacted as `refactor_candidates.py` redacts its rows ⟦criterion 2⟧ | 5 | 2 | 0 | 0 | 0 | 0 | 96 | 33 | 58 | 11370 | 662511 | 137042 | 0.52 | 509 | unknown | 0/5 | nothing-left |  |  | full |
| a gap whose file and symbol the body of another open `legacy` issue names is left out of the filed issue's body, the other gaps staying in it ⟦criterion 2⟧ | 7 | 2 | 1 | 0 | 0 | 0 | 155 | 47 | 78 | 19592 | 936267 | 208583 | 0.94 | 823 | 1/2 | 0/5 | nothing-left |  |  | full |
| a gap of which another open `legacy` issue names the file but not the symbol stays in the filed issue's body ⟦criterion 2⟧ | 2 | 1 | 0 | 0 | 0 | 0 | 40 | 14 | 28 | 5460 | 314927 | 52995 | 0.22 | 173 | unknown | unknown | unknown |  |  | pin |
| a gap whose symbol or file is only part of a longer name in another open `legacy` issue's body (`run` in `run_pr`) stays in the filed issue's body ⟦criterion 2⟧ | 10 | 4 | 0 | 0 | 0 | 0 | 176 | 53 | 98 | 23853 | 1016797 | 230698 | 0.92 | 1007 | unknown | 0/5 | nothing-left |  |  | full |
| a `MOVED_GAP:` line without its three `|` parts is listed whole in the filed issue, and is never left out as held by another issue ⟦criterion 2⟧ | 5 | 2 | 0 | 0 | 0 | 0 | 80 | 28 | 50 | 10845 | 555660 | 139007 | 0.51 | 528 | unknown | 0/5 | nothing-left |  |  | full |
| when other open `legacy` issues name every gap, no issue is filed and the stage exits 0 ⟦criterion 2⟧ | 5 | 2 | 0 | 0 | 0 | 0 | 77 | 27 | 46 | 10769 | 493174 | 137638 | 0.50 | 519 | unknown | 0/5 | nothing-left |  |  | full |
| an open `legacy` issue with an empty (null) body counts as naming no gap: a PASS with `MOVED_GAP:` lines still files the issue with its gaps and exits 0 ⟦added⟧ ⟦criterion 2⟧ | 5 | 2 | 0 | 0 | 0 | 0 | 75 | 28 | 54 | 10143 | 621690 | 129497 | 0.49 | 515 | unknown | 0/5 | nothing-left |  |  | full |
| `.tdd/issue-<n>-moved-gaps.md` records beside each gap the number of the issue that names it: the filed one, or the other open `legacy` issue that holds it ⟦criterion 2⟧ | 5 | 2 | 0 | 0 | 0 | 0 | 116 | 39 | 70 | 15426 | 936089 | 160889 | 0.65 | 617 | unknown | 0/5 | nothing-left |  |  | full |
| a second PASS of the same run, on a new tip, replaces the body of its open issue of that title with that PASS's gaps and files no other, that open issue never counting as another issue that holds them ⟦criterion 2⟧ | 5 | 2 | 0 | 0 | 0 | 0 | 112 | 38 | 58 | 15336 | 735449 | 158291 | 0.62 | 559 | unknown | 0/5 | nothing-left |  |  | full |
| a second PASS that leaves no gap to list, none found or every one held by another issue, replaces the body of the run's open issue by one line saying so; one parametrized case over the two ⟦criterion 2⟧ | 5 | 2 | 0 | 0 | 0 | 0 | 113 | 38 | 62 | 15636 | 750048 | 145298 | 0.59 | 584 | unknown | 0/5 | nothing-left |  |  | full |
| a second PASS with no `MOVED_GAP:` line removes the `.tdd/issue-<n>-moved-gaps.md` an earlier PASS of the run wrote ⟦criterion 2⟧ | 5 | 2 | 0 | 0 | 0 | 0 | 81 | 27 | 48 | 10817 | 511190 | 118942 | 0.46 | 521 | unknown | 0/5 | nothing-left |  |  | full |
| when GitHub gives no answer while the gaps are filed, the stage exits 2 ⟦criterion 2⟧ | 2 | 1 | 0 | 0 | 0 | 0 | 47 | 16 | 30 | 6671 | 400935 | 78189 | 0.30 | 233 | unknown | unknown | unknown |  |  | pin |
| called again on the same tip after that exit 2, the stage files the issue without launching the reviewer again and exits 0 ⟦criterion 2⟧ | 5 | 2 | 0 | 0 | 0 | 0 | 98 | 33 | 56 | 13764 | 736295 | 142460 | 0.57 | 575 | unknown | 0/5 | nothing-left |  |  | full |
| called again on the same tip once the issue is filed, the stage launches no reviewer and writes nothing to GitHub ⟦criterion 2⟧ | 2 | 1 | 0 | 0 | 0 | 0 | 48 | 18 | 32 | 7081 | 386969 | 53547 | 0.24 | 207 | unknown | unknown | unknown |  |  | pin |
| when a secondary rate limit refuses the filing, the issue is queued with its title, body and three labels through `github_queue.queue_issue`, as `refactor-candidates.sh` does, and the stage exits 0 ⟦criterion 2⟧ | 6 | 3 | 0 | 0 | 0 | 0 | 192 | 53 | 88 | 27152 | 1261921 | 216793 | 0.94 | 887 | unknown | 1/5 | nothing-structural |  |  | full |
| when the moved-gaps issue is queued on a secondary rate limit, `.tdd/issue-<n>-moved-gaps.md` records each gap no other issue holds as named by a queued issue, never as `#None` ⟦added⟧ ⟦criterion 3⟧ | 5 | 2 | 0 | 0 | 0 | 0 | 74 | 27 | 46 | 10634 | 506171 | 134149 | 0.49 | 568 | unknown | 0/5 | nothing-left |  |  | full |
| `pr-body.sh` ends the run's own section of the body, inside its markers, with `## Untested code this run only moved` when `.tdd/issue-<n>-moved-gaps.md` lies beside the body file it is given, listing every gap, those another issue names included, each with the number of the issue that names it; the case is small, in `skills/tdd/scripts/tests/py/unit/test_pr_body.py`, as is every later case of criterion 3. That the body without that file is as today is pinned by `test_main_on_a_body_with_no_run_part_writes_the_file_as_the_run_part_so_the_next_write_keeps_appended_notes_3453` ⟦criterion 3⟧ | 5 | 2 | 0 | 0 | 0 | 0 | 114 | 35 | 58 | 16628 | 743719 | 176863 | 0.68 | 595 | unknown | 0/5 | nothing-left |  |  | full |
| that section is written too when the body file beside `.tdd/issue-<n>-moved-gaps.md` is `.tdd/green-half-pr-body.md`, whose name holds no issue number ⟦criterion 3⟧ | 5 | 2 | 0 | 0 | 0 | 0 | 87 | 30 | 54 | 12933 | 605548 | 136675 | 0.53 | 538 | unknown | 0/5 | nothing-left |  |  | full |
| a gap whose issue is only queued, so has no number yet, is listed in that section as named by a queued issue ⟦criterion 3⟧ | 2 | 1 | 0 | 0 | 0 | 0 | 29 | 11 | 22 | 4344 | 283856 | 56854 | 0.21 | 198 | unknown | unknown | unknown |  |  | pin |
| a second `pr-body.sh` write over a body that already holds the section leaves it there once ⟦criterion 3⟧ | 2 | 1 | 0 | 0 | 0 | 0 | 30 | 10 | 20 | 4057 | 196592 | 47939 | 0.18 | 220 | unknown | unknown | unknown |  |  | pin |
| the `verify-branch.sh`, `pr-body.sh` and `parse-verdict.sh` entries of `skills/tdd/SCRIPTS.md`, the entries of the modules this run touched or added in `skills/tdd/scripts/veri/README.md`, and the header comments of `skills/tdd/scripts/verify-branch.sh`, `skills/tdd/scripts/pr-body.sh` and `skills/tdd/scripts/parse-verdict.sh` state the `MOVED_GAP:` and `UNPINNED:` lines of the `branch` phase and the contradictory verdicts, the file `.tdd/issue-<n>-moved-gaps.md`, the issue with its labels, the exit 2 and the queued filing, and the section of the body; no code or test changes ⟦diff-checked⟧ ⟦criterion 4⟧ | 31 | 5 | 0 | 0 | 0 | 0 | 515 | 178 | 310 | 70392 | 3285672 | 765797 | 2.95 | 482 | unknown | unknown | unknown |  |  | full |
| fix the weak-assertion case skills/tdd/scripts/tests/py/unit/test_verify_branch.py::test_6569_a_gap_whose_file_and_symbol_another_open_legacy_issue_names_is_left_out_of_the_filed_issues_body: `gh_issue_list` is faked to ignore its arguments, so dropping `label:legacy` or `--state open` from the query would pass, and a closed or unlabelled issue naming the file and symbol would silently remove the gap; edit only that case, no production code ⟦test-quality⟧ ⟦diff-checked⟧ ⟦added⟧ ⟦criterion 4⟧ | 2 | 1 | 0 | 0 | 0 | 0 | 51 | 17 | 30 | 6421 | 405593 | 56536 | 0.25 | 444 | n/a | n/a | n/a |  |  | full |
| fix the weak-assertion case skills/tdd/scripts/tests/py/unit/test_verify_branch.py::test_6569_when_other_open_legacy_issues_name_every_gap_no_issue_is_filed_and_the_stage_exits_0: It checks only the exit code and that nothing is filed, so writing `issue-12-moved-gaps.md` only when an issue is filed would pass, and the pull request body would lose every gap other issues name; edit only that case, no production code ⟦test-quality⟧ ⟦diff-checked⟧ ⟦added⟧ ⟦criterion 4⟧ | 2 | 1 | 0 | 0 | 0 | 0 | 41 | 18 | 32 | 5616 | 331920 | 43711 | 0.20 | 388 | n/a | n/a | n/a |  |  | full |
| fix what verify-branch rejected: UNPINNED: a REJECT whose reason holds only `MOVED_GAP:` lines separated by a blank line is relaunched as no verdict and appends no repair step (it currently is not) ⟦passes-at-base⟧ ⟦branch-repair⟧ ⟦criterion 4⟧ | 5 | 2 | 0 | 0 | 0 | 0 | 78 | 33 | 56 | 11425 | 661120 | 128942 | 0.50 | 579 | unknown | 0/5 | nothing-left |  |  | full |
| fix what verify-branch rejected: UNPINNED: a reason written before the verdict line is kept when the `MOVED_GAP:` lines after it are separated by a blank line (it is currently dropped) ⟦passes-at-base⟧ ⟦branch-repair⟧ ⟦criterion 4⟧ | 2 | 1 | 0 | 0 | 0 | 0 | 39 | 13 | 24 | 5811 | 307121 | 55532 | 0.23 | 257 | unknown | unknown | unknown |  |  | pin |
| fix what verify-branch rejected: UNPINNED: after a PASS whose issue filing got no answer, a call on a new tip launches the reviewer again (replacing the `branch-passed` tip comparison in `verify_branch.py` with `True` stays green, so unreviewed commits could be marked verified) ⟦passes-at-base⟧ ⟦branch-repair⟧ ⟦criterion 4⟧ | 2 | 1 | 0 | 0 | 0 | 0 | 50 | 14 | 26 | 7423 | 323505 | 63492 | 0.27 | 277 | unknown | unknown | unknown |  |  | pin |
| fix what verify-branch rejected: UNPINNED: every open `legacy` issue is searched for a gap, not only the default page (removing `--limit 1000` in `holders` stays green) ⟦passes-at-base⟧ ⟦branch-repair⟧ ⟦criterion 4⟧ | 2 | 1 | 0 | 0 | 0 | 0 | 30 | 9 | 18 | 4847 | 207272 | 52837 | 0.20 | 193 | unknown | unknown | unknown |  |  | pin |
| fix what verify-branch rejected: UNPINNED: the filed issue's number is taken from the last digits of the created URL (using the first digits stays green, because every fake URL is `/issues/99`) ⟦passes-at-base⟧ ⟦branch-repair⟧ ⟦criterion 4⟧ | 2 | 1 | 0 | 0 | 0 | 0 | 33 | 12 | 24 | 4764 | 293021 | 54103 | 0.21 | 191 | unknown | unknown | unknown |  |  | pin |
| fix what verify-branch rejected: UNPINNED: a verify-branch reason holding bytes that are not UTF-8 is still read, with replacement characters (removing `errors="replace"` from `read_reason` stays green) ⟦passes-at-base⟧ ⟦branch-repair⟧ ⟦criterion 4⟧ | 2 | 1 | 0 | 0 | 0 | 0 | 30 | 10 | 20 | 4629 | 233585 | 50497 | 0.20 | 192 | unknown | unknown | unknown |  |  | pin |
| fix what verify-branch rejected: UNPINNED: a secondary rate limit that refuses the `gh_label_ensure` post queues the moved-gaps issue and the stage goes on (today it exits 2 and queues nothing, because the label loop in `verify_branch.record_moved_gaps` is outside `queued_on_rate_limit`) ⟦branch-repair⟧ ⟦criterion 4⟧ | 7 | 2 | 1 | 0 | 0 | 0 | 192 | 59 | 102 | 27268 | 1376172 | 242420 | 1.22 | 935 | 1/2 | 0/5 | nothing-left |  |  | full |
| fix what verify-branch rejected: UNPINNED: a `MOVED_GAP:` or `UNPINNED:` line written with a `*` list bullet is read in the `branch` phase (`parse_verdict.lenient`; dropping `*` turns no case red) ⟦branch-repair⟧ ⟦criterion 4⟧ | 2 | 1 | 0 | 0 | 0 | 0 | 29 | 11 | 22 | 4437 | 240947 | 43900 | 0.18 | 204 | unknown | unknown | unknown |  |  | pin |
| fix what verify-branch rejected: UNPINNED: each gap in the pull request body's `## Untested code this run only moved` section is its own `- ` bullet (`pr_body.moved_section`; dropping the `- ` turns no case red) ⟦branch-repair⟧ ⟦criterion 4⟧ | 2 | 1 | 0 | 0 | 0 | 0 | 25 | 9 | 18 | 3596 | 193176 | 49287 | 0.18 | 181 | unknown | unknown | unknown |  |  | pin |
| fix what verify-branch rejected: UNPINNED: the moved-gaps issue is queued in the main working tree found from the run's worktree, not from the current directory (`queued_on_rate_limit(..., wt)` to `github_queue.root(start)`; ignoring `start` turns no case red) ⟦branch-repair⟧ ⟦criterion 4⟧ | 6 | 2 | 0 | 0 | 0 | 0 | 85 | 36 | 70 | 12352 | 775633 | 125994 | 0.52 | 256 | unknown | unknown | unknown |  |  | pin |
| fix what verify-branch rejected: on a second PASS that updates the run's open moved-gaps issue, `.tdd/issue-<n>-moved-gaps.md` names that issue's number beside each gap it lists, not "a queued issue" ⟦branch-repair⟧ ⟦criterion 4⟧ | 2 | 1 | 0 | 0 | 0 | 0 | 52 | 17 | 34 | 7566 | 472294 | 70478 | 0.30 | 244 | unknown | unknown | unknown |  |  | pin |
| fix what verify-branch rejected: a gap's file and symbol are matched literally in another open `legacy` issue's body, so regex characters in them (such as the `.` in `gears.py`) match only themselves ⟦branch-repair⟧ ⟦criterion 4⟧ | 2 | 1 | 0 | 0 | 0 | 0 | 38 | 14 | 26 | 5154 | 300917 | 50255 | 0.21 | 203 | unknown | unknown | unknown |  |  | pin |
| fix what verify-branch rejected: a secondary rate limit while replacing the body of the run's existing moved-gaps issue queues the issue and the stage goes on ⟦branch-repair⟧ ⟦criterion 4⟧ | 2 | 1 | 0 | 0 | 0 | 0 | 59 | 23 | 38 | 9340 | 664554 | 70108 | 0.34 | 219 | unknown | unknown | unknown |  |  | pin |
| fix what verify-branch rejected: UNPINNED: after a PASS, `.tdd/issue-<n>-branch-passed` (and the branch-verified marker) record `HEAD` as read after the reviewer ran, not the tip read before launching it (`verify_branch.reviewed_tip`) ⟦passes-at-base⟧ ⟦branch-repair⟧ ⟦criterion 4⟧ | 2 | 1 | 0 | 0 | 0 | 0 | 42 | 15 | 28 | 5838 | 339170 | 57286 | 0.24 | 221 | unknown | unknown | unknown |  |  | pin |
| fix what verify-branch rejected: UNPINNED: the moved-gaps issue's `Test command:` line is resolved from the run's worktree, not the current directory (`verify_branch.moved_gaps_body`, `detect_test_command.issue_line(wt)`) ⟦passes-at-base⟧ ⟦branch-repair⟧ ⟦criterion 4⟧ | 2 | 1 | 0 | 0 | 0 | 0 | 44 | 13 | 24 | 5758 | 287523 | 62649 | 0.24 | 234 | unknown | unknown | unknown |  |  | pin |
| fix what verify-branch rejected: UNPINNED: a gap's file or symbol that another open `legacy` issue's body holds only after a `-` (part of a longer hyphenated name) does not count as named, so the gap stays in the filed issue ⟦passes-at-base⟧ ⟦branch-repair⟧ ⟦criterion 4⟧ | 2 | 1 | 0 | 0 | 0 | 0 | 36 | 10 | 20 | 5463 | 240283 | 59284 | 0.23 | 195 | unknown | unknown | unknown |  |  | pin |
| fix what verify-branch rejected: UNPINNED: a gap's file or symbol that another open `legacy` issue's body holds only after a `.` (such as a symbol written as an attribute, `obj.run`) does not count as named, so the gap stays in the filed issue ⟦passes-at-base⟧ ⟦branch-repair⟧ ⟦criterion 4⟧ | 2 | 1 | 0 | 0 | 0 | 0 | 30 | 14 | 26 | 4053 | 322376 | 58438 | 0.22 | 190 | unknown | unknown | unknown |  |  | pin |
| fix what verify-branch rejected: UNPINNED: a gap's file or symbol that another open `legacy` issue's body holds only as the tail of a longer word (such as `run` in `overrun`) does not count as named, so the gap stays in the filed issue ⟦passes-at-base⟧ ⟦branch-repair⟧ ⟦criterion 4⟧ | 2 | 1 | 0 | 0 | 0 | 0 | 30 | 11 | 22 | 4030 | 239699 | 55600 | 0.20 | 190 | unknown | unknown | unknown |  |  | pin |
| fix what verify-branch rejected: UNPINNED: a gap's file or symbol that another open `legacy` issue's body holds only followed by `/` and more name does not count as named, so the gap stays in the filed issue ⟦passes-at-base⟧ ⟦branch-repair⟧ ⟦criterion 4⟧ | 2 | 1 | 0 | 0 | 0 | 0 | 34 | 10 | 20 | 4490 | 237304 | 61356 | 0.22 | 205 | unknown | unknown | unknown |  |  | pin |
| fix what verify-branch rejected: UNPINNED: a gap's file or symbol that another open `legacy` issue's body holds only followed by `.` and more name (such as `lib/gears.py.orig`) does not count as named, so the gap stays in the filed issue ⟦passes-at-base⟧ ⟦branch-repair⟧ ⟦criterion 4⟧ | 2 | 1 | 0 | 0 | 0 | 0 | 30 | 12 | 20 | 4163 | 213290 | 52608 | 0.19 | 188 | unknown | unknown | unknown |  |  | pin |
| fix what verify-branch rejected: UNPINNED: a gap's file or symbol that ends a sentence in another open `legacy` issue's body (followed by `.` or `-` and no further name) still counts as named, so the gap is left out of the filed issue ⟦passes-at-base⟧ ⟦branch-repair⟧ ⟦criterion 4⟧ | 2 | 1 | 0 | 0 | 0 | 0 | 41 | 11 | 22 | 5784 | 264933 | 70492 | 0.26 | 207 | unknown | unknown | unknown |  |  | pin |
| fix what verify-branch rejected: UNPINNED: an all-tests command holding bytes that are not UTF-8 is carried into an issue body's `Test command:` line (`detect_test_command.issue_line` now uses `os.fsdecode` where `coverage_blocker` used a strict `decode`) ⟦passes-at-base⟧ ⟦branch-repair⟧ ⟦criterion 4⟧ | 2 | 1 | 0 | 0 | 0 | 0 | 46 | 16 | 28 | 7147 | 410663 | 66844 | 0.28 | 208 | unknown | unknown | unknown |  |  | pin |

The figure comparable across runs is turns, the same measurement on any model; dollars are not comparable, the same measurement only at the same VERI_MODEL, VERI_MODEL_DEVELOPER, VERI_MODEL_VERIFIER, VERI_MODEL_REVISE and VERI_MODEL_REVISE_GREEN.

#### By refactor pass

| step | pass | refactor | stopped | verdict | revise | wall s | $ |
| --- | ---: | ---: | --- | --- | ---: | ---: | ---: |
| in the `branch` phase a `MOVED_GAP:` line written before the verdict line is kept in the reason together with the reason that follows the verdict; the case is small, in `skills/tdd/scripts/tests/py/unit/test_verify.py`, driven through `verify.main` with the phase `branch`, as is every later case of criterion 1 ⟦criterion 1⟧ | 1 | 0/5 | nothing-left | skipped | 0 | 11 | 0.07 |
| in the `green` phase a `MOVED_GAP:` line before the verdict line is left out of the reason that follows the verdict ⟦passes-at-base⟧ ⟦criterion 1⟧ | 1 | 0/5 | nothing-left | skipped | 0 | 23 | 0.12 |
| in the `green` phase a `MOVED_GAP:` line before a verdict line that has no reason after it is left out of the reason, as it was before this run ⟦added⟧ ⟦criterion 1⟧ | 1 | 0/5 | nothing-left | skipped | 0 | 15 | 0.07 |
| in the `branch` phase a `MOVED_GAP:` line before the verdict line is kept in the reason when it is written in another case, with leading space, as a list bullet or behind an opening backtick, the leniency `verify-branch.sh` gives `UNPINNED:`; one parametrized case ⟦criterion 1⟧ | 1 | 0/5 | nothing-left | skipped | 0 | 16 | 0.08 |
| in the `branch` phase an `UNPINNED:` line before the verdict line is kept in the reason when it is written as a list bullet or behind an opening backtick; one parametrized case ⟦criterion 1⟧ | 1 | 0/5 | nothing-left | skipped | 0 | 12 | 0.09 |
| in the `branch` phase a `REASON:` block before a REJECT verdict line is kept in the reason when only `MOVED_GAP:` lines follow that verdict line ⟦criterion 1⟧ | 1 | 0/5 | nothing-left | skipped | 0 | 26 | 0.11 |
| in the `branch` phase a reason written on the verdict line itself (`VERDICT: REJECT — <reason>`) is kept in the reason when only `MOVED_GAP:` lines follow it ⟦criterion 1⟧ | 1 | 0/5 | nothing-left | skipped | 0 | 22 | 0.09 |
| in the `branch` phase a PASS whose reply holds an `UNPINNED:` line is relaunched under `VERI_NO_VERDICT_RETRIES`, the relaunch journalled with `cause=no-verdict`, and the next reply's verdict stands ⟦criterion 1⟧ | 1 | 0/5 | nothing-left | skipped | 0 | 16 | 0.10 |
| in the `branch` phase a REJECT whose reason holds nothing but `MOVED_GAP:` lines is relaunched under `VERI_NO_VERDICT_RETRIES`, the relaunch journalled with `cause=no-verdict` ⟦criterion 1⟧ | 1 | 0/5 | nothing-left | skipped | 0 | 21 | 0.12 |
| in the `branch` phase a contradictory verdict that comes back once the `VERI_NO_VERDICT_RETRIES` budget is spent exits 2, its verdict event `malformed` with `cause=no-verdict`; one parametrized case over a PASS with an `UNPINNED:` line and a REJECT with only `MOVED_GAP:` lines. That `verify-branch.sh` adds no repair step on that exit 2 is pinned by `test_4472_a_verdict_branch_leaf_ending_with_no_verdict_exits_2_appends_no_step_and_records_no_branch_rejected_bail` ⟦criterion 1⟧ | 1 | 0/5 | nothing-left | skipped | 0 | 19 | 0.12 |
| a REJECT whose reason holds a plain reason and `MOVED_GAP:` lines appends one `⟦diff-checked⟧` repair step that carries the plain reason and none of the `MOVED_GAP:` lines ⟦criterion 2⟧ | 1 | 0/5 | nothing-left | skipped | 0 | 13 | 0.08 |
| a PASS whose reason holds `MOVED_GAP:` lines writes every one of them, its file, symbol and behaviour, to `.tdd/issue-<n>-moved-gaps.md` in the worktree and exits 0; a new module this step adds under `skills/tdd/scripts/veri/` gets its entry in `skills/tdd/scripts/veri/README.md` in the same step, and the case fakes the GitHub calls the later steps add (list, label, create) ⟦criterion 2⟧ | 1 | 0/5 | nothing-left | skipped | 0 | 16 | 0.10 |
| a PASS with `MOVED_GAP:` lines, run with a `VERI_LABEL` that names a lane, files one issue titled `Replace the untested code #<n> moved`, labelled exactly `legacy`, `candidate` and `filed-by:<lane>`, the lane as `tunables.lane_of` reads it from `VERI_LABEL`, so neither the opt-in label nor `refactor` ⟦criterion 2⟧ | 1 | 0/5 | nothing-left | skipped | 0 | 22 | 0.16 |
| a label of that issue the repository lacks (`legacy`) is created before the issue is filed ⟦criterion 2⟧ | 1 | 0/5 | nothing-left | skipped | 0 | 16 | 0.11 |
| the filed issue's body lists each gap, has one acceptance criterion (the listed code is replaced by a component built with TDD and deleted, and its pins are gone), a `## Blocked by` section with `- #<n>`, and the `Test command:` line of the repository's all-tests command ⟦criterion 2⟧ | 1 | 1/5 | nothing-structural | PASS | 0 | 184 | 0.33 |
| the filed issue's body carries no local path of the run or the home directory, a `MOVED_GAP:` line naming one being redacted as `refactor_candidates.py` redacts its rows ⟦criterion 2⟧ | 1 | 0/5 | nothing-left | skipped | 0 | 25 | 0.14 |
| a gap whose file and symbol the body of another open `legacy` issue names is left out of the filed issue's body, the other gaps staying in it ⟦criterion 2⟧ | 1 | 0/5 | nothing-left | skipped | 0 | 22 | 0.12 |
| a gap whose symbol or file is only part of a longer name in another open `legacy` issue's body (`run` in `run_pr`) stays in the filed issue's body ⟦criterion 2⟧ | 2 | 0/5 | nothing-left | skipped | 0 | 40 | 0.20 |
| a `MOVED_GAP:` line without its three `|` parts is listed whole in the filed issue, and is never left out as held by another issue ⟦criterion 2⟧ | 1 | 0/5 | nothing-left | skipped | 0 | 15 | 0.11 |
| when other open `legacy` issues name every gap, no issue is filed and the stage exits 0 ⟦criterion 2⟧ | 1 | 0/5 | nothing-left | skipped | 0 | 23 | 0.14 |
| an open `legacy` issue with an empty (null) body counts as naming no gap: a PASS with `MOVED_GAP:` lines still files the issue with its gaps and exits 0 ⟦added⟧ ⟦criterion 2⟧ | 1 | 0/5 | nothing-left | skipped | 0 | 17 | 0.11 |
| `.tdd/issue-<n>-moved-gaps.md` records beside each gap the number of the issue that names it: the filed one, or the other open `legacy` issue that holds it ⟦criterion 2⟧ | 1 | 0/5 | nothing-left | skipped | 0 | 16 | 0.09 |
| a second PASS of the same run, on a new tip, replaces the body of its open issue of that title with that PASS's gaps and files no other, that open issue never counting as another issue that holds them ⟦criterion 2⟧ | 1 | 0/5 | nothing-left | skipped | 0 | 20 | 0.11 |
| a second PASS that leaves no gap to list, none found or every one held by another issue, replaces the body of the run's open issue by one line saying so; one parametrized case over the two ⟦criterion 2⟧ | 1 | 0/5 | nothing-left | skipped | 0 | 15 | 0.12 |
| a second PASS with no `MOVED_GAP:` line removes the `.tdd/issue-<n>-moved-gaps.md` an earlier PASS of the run wrote ⟦criterion 2⟧ | 1 | 0/5 | nothing-left | skipped | 0 | 15 | 0.08 |
| called again on the same tip after that exit 2, the stage files the issue without launching the reviewer again and exits 0 ⟦criterion 2⟧ | 1 | 0/5 | nothing-left | skipped | 0 | 19 | 0.11 |
| when a secondary rate limit refuses the filing, the issue is queued with its title, body and three labels through `github_queue.queue_issue`, as `refactor-candidates.sh` does, and the stage exits 0 ⟦criterion 2⟧ | 1 | 1/5 | nothing-structural | PASS | 0 | 215 | 0.36 |
| when the moved-gaps issue is queued on a secondary rate limit, `.tdd/issue-<n>-moved-gaps.md` records each gap no other issue holds as named by a queued issue, never as `#None` ⟦added⟧ ⟦criterion 3⟧ | 1 | 0/5 | nothing-left | skipped | 0 | 14 | 0.11 |
| `pr-body.sh` ends the run's own section of the body, inside its markers, with `## Untested code this run only moved` when `.tdd/issue-<n>-moved-gaps.md` lies beside the body file it is given, listing every gap, those another issue names included, each with the number of the issue that names it; the case is small, in `skills/tdd/scripts/tests/py/unit/test_pr_body.py`, as is every later case of criterion 3. That the body without that file is as today is pinned by `test_main_on_a_body_with_no_run_part_writes_the_file_as_the_run_part_so_the_next_write_keeps_appended_notes_3453` ⟦criterion 3⟧ | 1 | 0/5 | nothing-left | skipped | 0 | 23 | 0.13 |
| that section is written too when the body file beside `.tdd/issue-<n>-moved-gaps.md` is `.tdd/green-half-pr-body.md`, whose name holds no issue number ⟦criterion 3⟧ | 1 | 0/5 | nothing-left | skipped | 0 | 20 | 0.10 |
| fix what verify-branch rejected: UNPINNED: a REJECT whose reason holds only `MOVED_GAP:` lines separated by a blank line is relaunched as no verdict and appends no repair step (it currently is not) ⟦passes-at-base⟧ ⟦branch-repair⟧ ⟦criterion 4⟧ | 1 | 0/5 | nothing-left | skipped | 0 | 13 | 0.09 |
| fix what verify-branch rejected: UNPINNED: a secondary rate limit that refuses the `gh_label_ensure` post queues the moved-gaps issue and the stage goes on (today it exits 2 and queues nothing, because the label loop in `verify_branch.record_moved_gaps` is outside `queued_on_rate_limit`) ⟦branch-repair⟧ ⟦criterion 4⟧ | 1 | 0/5 | nothing-left | skipped | 0 | 18 | 0.11 |

#### Structural pass

Stopped: nothing-structural

#### Refactor totals

| step | passes | transforms | landed nothing | stopped |
| --- | ---: | ---: | ---: | --- |
| in the `branch` phase a `MOVED_GAP:` line written before the verdict line is kept in the reason together with the reason that follows the verdict; the case is small, in `skills/tdd/scripts/tests/py/unit/test_verify.py`, driven through `verify.main` with the phase `branch`, as is every later case of criterion 1 ⟦criterion 1⟧ | 1 | 0 | 1 | nothing-left 1 |
| in the `green` phase a `MOVED_GAP:` line before the verdict line is left out of the reason that follows the verdict ⟦passes-at-base⟧ ⟦criterion 1⟧ | 1 | 0 | 1 | nothing-left 1 |
| in the `green` phase a `MOVED_GAP:` line before a verdict line that has no reason after it is left out of the reason, as it was before this run ⟦added⟧ ⟦criterion 1⟧ | 1 | 0 | 1 | nothing-left 1 |
| in the `branch` phase a `MOVED_GAP:` line before the verdict line is kept in the reason when it is written in another case, with leading space, as a list bullet or behind an opening backtick, the leniency `verify-branch.sh` gives `UNPINNED:`; one parametrized case ⟦criterion 1⟧ | 1 | 0 | 1 | nothing-left 1 |
| in the `branch` phase an `UNPINNED:` line before the verdict line is kept in the reason when it is written as a list bullet or behind an opening backtick; one parametrized case ⟦criterion 1⟧ | 1 | 0 | 1 | nothing-left 1 |
| in the `branch` phase a `REASON:` block before a REJECT verdict line is kept in the reason when only `MOVED_GAP:` lines follow that verdict line ⟦criterion 1⟧ | 1 | 0 | 1 | nothing-left 1 |
| in the `branch` phase a reason written on the verdict line itself (`VERDICT: REJECT — <reason>`) is kept in the reason when only `MOVED_GAP:` lines follow it ⟦criterion 1⟧ | 1 | 0 | 1 | nothing-left 1 |
| in the `branch` phase a PASS whose reply holds an `UNPINNED:` line is relaunched under `VERI_NO_VERDICT_RETRIES`, the relaunch journalled with `cause=no-verdict`, and the next reply's verdict stands ⟦criterion 1⟧ | 1 | 0 | 1 | nothing-left 1 |
| in the `branch` phase a REJECT whose reason holds nothing but `MOVED_GAP:` lines is relaunched under `VERI_NO_VERDICT_RETRIES`, the relaunch journalled with `cause=no-verdict` ⟦criterion 1⟧ | 1 | 0 | 1 | nothing-left 1 |
| in the `branch` phase a contradictory verdict that comes back once the `VERI_NO_VERDICT_RETRIES` budget is spent exits 2, its verdict event `malformed` with `cause=no-verdict`; one parametrized case over a PASS with an `UNPINNED:` line and a REJECT with only `MOVED_GAP:` lines. That `verify-branch.sh` adds no repair step on that exit 2 is pinned by `test_4472_a_verdict_branch_leaf_ending_with_no_verdict_exits_2_appends_no_step_and_records_no_branch_rejected_bail` ⟦criterion 1⟧ | 1 | 0 | 1 | nothing-left 1 |
| a REJECT whose reason holds a plain reason and `MOVED_GAP:` lines appends one `⟦diff-checked⟧` repair step that carries the plain reason and none of the `MOVED_GAP:` lines ⟦criterion 2⟧ | 1 | 0 | 1 | nothing-left 1 |
| a PASS whose reason holds `MOVED_GAP:` lines writes every one of them, its file, symbol and behaviour, to `.tdd/issue-<n>-moved-gaps.md` in the worktree and exits 0; a new module this step adds under `skills/tdd/scripts/veri/` gets its entry in `skills/tdd/scripts/veri/README.md` in the same step, and the case fakes the GitHub calls the later steps add (list, label, create) ⟦criterion 2⟧ | 1 | 0 | 1 | nothing-left 1 |
| a PASS with `MOVED_GAP:` lines, run with a `VERI_LABEL` that names a lane, files one issue titled `Replace the untested code #<n> moved`, labelled exactly `legacy`, `candidate` and `filed-by:<lane>`, the lane as `tunables.lane_of` reads it from `VERI_LABEL`, so neither the opt-in label nor `refactor` ⟦criterion 2⟧ | 1 | 0 | 1 | nothing-left 1 |
| a label of that issue the repository lacks (`legacy`) is created before the issue is filed ⟦criterion 2⟧ | 1 | 0 | 1 | nothing-left 1 |
| the filed issue's body lists each gap, has one acceptance criterion (the listed code is replaced by a component built with TDD and deleted, and its pins are gone), a `## Blocked by` section with `- #<n>`, and the `Test command:` line of the repository's all-tests command ⟦criterion 2⟧ | 1 | 1 | 0 | nothing-structural 1 |
| the filed issue's body carries no local path of the run or the home directory, a `MOVED_GAP:` line naming one being redacted as `refactor_candidates.py` redacts its rows ⟦criterion 2⟧ | 1 | 0 | 1 | nothing-left 1 |
| a gap whose file and symbol the body of another open `legacy` issue names is left out of the filed issue's body, the other gaps staying in it ⟦criterion 2⟧ | 1 | 0 | 1 | nothing-left 1 |
| a gap whose symbol or file is only part of a longer name in another open `legacy` issue's body (`run` in `run_pr`) stays in the filed issue's body ⟦criterion 2⟧ | 1 | 0 | 1 | nothing-left 1 |
| a `MOVED_GAP:` line without its three `|` parts is listed whole in the filed issue, and is never left out as held by another issue ⟦criterion 2⟧ | 1 | 0 | 1 | nothing-left 1 |
| when other open `legacy` issues name every gap, no issue is filed and the stage exits 0 ⟦criterion 2⟧ | 1 | 0 | 1 | nothing-left 1 |
| an open `legacy` issue with an empty (null) body counts as naming no gap: a PASS with `MOVED_GAP:` lines still files the issue with its gaps and exits 0 ⟦added⟧ ⟦criterion 2⟧ | 1 | 0 | 1 | nothing-left 1 |
| `.tdd/issue-<n>-moved-gaps.md` records beside each gap the number of the issue that names it: the filed one, or the other open `legacy` issue that holds it ⟦criterion 2⟧ | 1 | 0 | 1 | nothing-left 1 |
| a second PASS of the same run, on a new tip, replaces the body of its open issue of that title with that PASS's gaps and files no other, that open issue never counting as another issue that holds them ⟦criterion 2⟧ | 1 | 0 | 1 | nothing-left 1 |
| a second PASS that leaves no gap to list, none found or every one held by another issue, replaces the body of the run's open issue by one line saying so; one parametrized case over the two ⟦criterion 2⟧ | 1 | 0 | 1 | nothing-left 1 |
| a second PASS with no `MOVED_GAP:` line removes the `.tdd/issue-<n>-moved-gaps.md` an earlier PASS of the run wrote ⟦criterion 2⟧ | 1 | 0 | 1 | nothing-left 1 |
| called again on the same tip after that exit 2, the stage files the issue without launching the reviewer again and exits 0 ⟦criterion 2⟧ | 1 | 0 | 1 | nothing-left 1 |
| when a secondary rate limit refuses the filing, the issue is queued with its title, body and three labels through `github_queue.queue_issue`, as `refactor-candidates.sh` does, and the stage exits 0 ⟦criterion 2⟧ | 1 | 1 | 0 | nothing-structural 1 |
| when the moved-gaps issue is queued on a secondary rate limit, `.tdd/issue-<n>-moved-gaps.md` records each gap no other issue holds as named by a queued issue, never as `#None` ⟦added⟧ ⟦criterion 3⟧ | 1 | 0 | 1 | nothing-left 1 |
| `pr-body.sh` ends the run's own section of the body, inside its markers, with `## Untested code this run only moved` when `.tdd/issue-<n>-moved-gaps.md` lies beside the body file it is given, listing every gap, those another issue names included, each with the number of the issue that names it; the case is small, in `skills/tdd/scripts/tests/py/unit/test_pr_body.py`, as is every later case of criterion 3. That the body without that file is as today is pinned by `test_main_on_a_body_with_no_run_part_writes_the_file_as_the_run_part_so_the_next_write_keeps_appended_notes_3453` ⟦criterion 3⟧ | 1 | 0 | 1 | nothing-left 1 |
| that section is written too when the body file beside `.tdd/issue-<n>-moved-gaps.md` is `.tdd/green-half-pr-body.md`, whose name holds no issue number ⟦criterion 3⟧ | 1 | 0 | 1 | nothing-left 1 |
| fix what verify-branch rejected: UNPINNED: a REJECT whose reason holds only `MOVED_GAP:` lines separated by a blank line is relaunched as no verdict and appends no repair step (it currently is not) ⟦passes-at-base⟧ ⟦branch-repair⟧ ⟦criterion 4⟧ | 1 | 0 | 1 | nothing-left 1 |
| fix what verify-branch rejected: UNPINNED: a secondary rate limit that refuses the `gh_label_ensure` post queues the moved-gaps issue and the stage goes on (today it exits 2 and queues nothing, because the label loop in `verify_branch.record_moved_gaps` is outside `queued_on_rate_limit`) ⟦branch-repair⟧ ⟦criterion 4⟧ | 1 | 0 | 1 | nothing-left 1 |
| issue | 33 | ? | ? | nothing-left 30, nothing-structural 3 |

#### Test-command seconds, by tier

| tier | run 1 s | run 2 s | run 3 s | run 4 s | run 5 s | run 6 s | run 7 s | run 8 s | run 9 s | run 10 s | run 11 s | run 12 s | run 13 s | run 14 s | run 15 s | run 16 s | run 17 s | run 18 s | run 19 s | run 20 s | run 21 s | run 22 s | run 23 s | run 24 s | run 25 s | run 26 s | run 27 s | run 28 s | run 29 s | run 30 s | run 31 s | run 32 s | run 33 s | run 34 s | run 35 s | run 36 s | run 37 s | run 38 s | run 39 s | run 40 s | run 41 s | run 42 s | run 43 s | run 44 s | run 45 s | run 46 s | run 47 s | run 48 s | run 49 s | run 50 s | run 51 s | run 52 s | run 53 s | run 54 s | run 55 s | run 56 s | run 57 s | run 58 s | run 59 s | run 60 s | run 61 s | run 62 s | run 63 s | run 64 s | run 65 s | run 66 s | run 67 s | run 68 s | run 69 s | run 70 s | run 71 s | run 72 s | run 73 s | run 74 s | run 75 s | run 76 s | run 77 s | run 78 s | run 79 s | run 80 s | run 81 s | run 82 s | run 83 s | run 84 s | run 85 s | run 86 s | run 87 s | run 88 s | run 89 s | run 90 s | run 91 s | run 92 s | run 93 s | run 94 s | run 95 s | run 96 s | run 97 s | run 98 s | run 99 s | run 100 s | run 101 s | run 102 s | run 103 s | run 104 s | run 105 s | run 106 s | run 107 s | run 108 s | run 109 s | run 110 s | run 111 s | run 112 s | run 113 s | run 114 s | run 115 s | run 116 s | run 117 s | run 118 s | run 119 s | run 120 s | run 121 s | run 122 s | run 123 s | run 124 s | run 125 s | run 126 s | run 127 s | run 128 s | run 129 s | run 130 s | run 131 s | run 132 s | run 133 s | run 134 s | run 135 s | run 136 s | run 137 s | run 138 s | run 139 s | run 140 s | run 141 s | run 142 s | run 143 s | run 144 s | run 145 s | run 146 s | run 147 s | run 148 s | run 149 s | run 150 s | run 151 s | run 152 s | run 153 s | run 154 s | run 155 s | run 156 s | run 157 s | run 158 s | run 159 s | run 160 s | run 161 s | run 162 s | run 163 s | run 164 s | run 165 s | run 166 s | run 167 s | run 168 s | run 169 s | run 170 s | run 171 s | run 172 s | run 173 s | run 174 s | run 175 s | run 176 s | run 177 s | run 178 s | run 179 s | run 180 s | run 181 s | run 182 s | run 183 s | run 184 s | run 185 s | run 186 s | run 187 s | run 188 s | run 189 s | run 190 s | run 191 s | run 192 s | run 193 s | run 194 s | run 195 s | run 196 s | run 197 s | run 198 s | run 199 s | run 200 s | run 201 s | run 202 s | run 203 s | run 204 s | run 205 s | run 206 s | run 207 s | run 208 s | run 209 s | run 210 s | run 211 s | run 212 s | run 213 s | run 214 s | run 215 s | run 216 s | run 217 s | run 218 s | run 219 s | run 220 s | run 221 s | run 222 s | run 223 s | run 224 s | run 225 s | run 226 s | run 227 s | run 228 s | run 229 s | run 230 s | run 231 s | run 232 s | run 233 s | run 234 s | run 235 s | run 236 s | run 237 s | run 238 s | run 239 s | run 240 s | run 241 s | run 242 s | run 243 s |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| changed | 12 | 12 | 11 | 14 | 0 | 12 | 11 | 27 | 126 | 0 | 11 | 10 | 12 | 12 | 0 | 10 | 10 | 12 | 13 | 0 | 13 | 12 | 11 | 14 | 0 | 10 | 11 | 11 | 11 | 11 | 13 | 0 | 11 | 11 | 11 | 12 | 0 | 10 | 11 | 28 | 112 | 28 | 11 | 11 | 12 | 11 | 10 | 26 | 115 | 28 | 10 | 11 | 10 | 11 | 10 | 11 | 10 | 27 | 120 | 27 | 10 | 7 | 10 | 11 | 11 | 11 | 0 | 11 | 11 | 10 | 10 | 9 | 10 | 11 | 0 | 10 | 10 | 10 | 11 | 9 | 0 | 11 | 12 | 12 | 13 | 12 | 0 | 3 | 12 | 12 | 13 | 12 | 0 | 24 | 25 | 10 | 7 | 8 | 12 | 13 | 0 | 8 | 8 | 12 | 13 | 0 | 12 | 11 | 0 | 7 | 7 | 8 | 14 | 14 | 0 | 7 | 9 | 11 | 11 | 9 | 7 | 11 | 11 | 0 | 11 | 12 | 12 | 13 | 0 | 12 | 10 | 11 | 12 | 0 | 11 | 11 | 11 | 11 | 12 | 0 | 12 | 11 | 8 | 12 | 0 | 10 | 11 | 7 | 15 | 0 | 11 | 11 | 8 | 13 | 0 | 10 | 13 | 12 | 14 | 15 | 0 | 11 | 11 | 14 | 12 | 12 | 11 | 45 | 11 | 15 | 11 | 12 | 11 | 0 | 10 | 11 | 11 | 20 | 11 | 11 | 10 | 10 | 19 | 0 | 12 | 15 | 31 | 97 | 8 | 52 | 51 | 26 | 28 | 30 | 26 | 27 | 26 | 9 | 14 | 7 | 12 | 11 | 99 | 14 | 12 | 104 | 11 | 12 | 13 | 13 | 0 | 11 | 12 | 12 | 10 | 12 | 11 | 11 | 14 | 12 | 13 | 14 | 13 | 0 | 11 | 13 | 19 | 8 | 8 | 10 | 13 | 12 | 14 | 9 | 12 | 15 | 13 | 13 | 12 | 15 | 12 | 12 | 11 |
| fast | 49 | 98 | 0 | 47 | 86 | 0 | 49 | 80 | 0 | 48 | 79 | 0 | 47 | 94 | 0 | 49 | 81 | 0 | 49 | 79 | 0 | 48 | 77 | 0 | 48 | 91 | 0 | 48 | 81 | 0 | 50 | 51 | 83 | 0 | 52 | 83 | 0 | 51 | 82 | 0 | 58 | 98 | 0 | 56 | 90 | 0 | 55 | 56 | 90 | 0 | 54 | 92 | 0 | 59 | 90 | 0 | 61 | 95 | 0 | 52 | 51 | 53 | 102 | 0 | 55 | 85 | 0 | 56 | 89 | 0 | 53 | 53 | 94 | 0 | 53 | 89 | 0 | 53 | 92 | 0 | 55 | 90 | 0 | 61 | 96 | 0 | 55 | 93 | 0 | 56 | 54 | 103 | 0 | 55 | 90 | 0 | 49 | 82 | 0 | 51 | 52 | 55 | 65 | 56 | 59 | 67 | 52 | 52 | 59 | 59 | 58 | 90 | 0 | 60 | 119 | 0 | 76 |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |
| target | 2 | 3 | 2 | 0 | 2 | 0 | 3 | 2 | 3 | 3 | 3 | 2 | 3 | 2 | 2 | 3 | 3 | 2 | 2 | 3 | 3 | 0 | 2 | 2 | 3 | 2 | 3 | 3 | 3 | 3 | 3 | 2 | 3 | 3 | 3 | 3 | 3 | 2 | 3 | 3 | 3 | 2 | 0 | 2 | 3 | 3 | 3 | 3 | 3 | 3 | 0 | 3 | 3 | 3 | 3 | 3 | 3 | 2 | 3 | 2 | 3 | 3 | 2 | 2 | 3 | 3 | 3 | 3 | 3 | 3 | 3 | 3 | 4 | 3 | 2 | 3 | 4 | 3 | 3 | 3 | 3 | 4 | 3 | 3 | 4 | 4 | 3 | 3 |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |

#### Stages

| stage | runs | ok | failed | no answer | nothing | unended | wall s |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| preflight | 13 | 13 | 0 | 0 | 0 | 0 | 2049 |
| baseline | 13 | 13 | 0 | 0 | 0 | 0 | 1334 |
| plan | 1 | 1 | 0 | 0 | 0 | 0 | 144 |
| push | 89 | 89 | 0 | 0 | 0 | 0 | 199 |
| draft-pr | 1 | 1 | 0 | 0 | 0 | 0 | 2 |
| rebase | 31 | 6 | 1 | 9 | 15 | 0 | 185 |
| refactor-loop | 32 | 32 | 0 | 0 | 0 | 0 | 2135 |
| structural | 2 | 2 | 0 | 0 | 0 | 0 | 1432 |
| branch-checks | 8 | 8 | 0 | 0 | 0 | 0 | 1072 |

#### Total

| run | turns | input | output | cache read | cache creation | $ |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| total | 2678 | 4362 | 1237703 | 77232904 | 12939090 | 74.10 (estimate) |

Not counted: the CI wait after readying and `pr-finish.sh`, which run after this report is committed.

#### Green rejects

| step | attempt | route | check | reason |
| --- | ---: | --- | ---: | --- |
| a gap whose file and symbol the body of another open `legacy` issue names is left out of the filed issue's body, the other gaps staying in it ⟦criterion 2⟧ | 1 | revise | 3 | The target test, `make unit` and the covering files are green, but the behaviour is absent in production: `verify_branch.py:100` calls `gh_issue_list` with `--search` and no `--state`, which under the default `rest` driver raises `ValueError` at `github.py:257`, and the test's fake of `gh_issue_list` hides it; pass `--state open`. |

Green rejects by route: revise 1
Green rejects by check: 3 1, unnamed 0

#### Launch cost, by role

| role | model | leaves | first-turn cache creation | first-turn cache read | first-turn input |
| --- | --- | ---: | ---: | ---: | ---: |
| grader | claude-sonnet-5-5 | 35 | 614179 | 85403 | 70 |
| developer | claude-sonnet-5-6 | 173 | 2007848 | 1104371 | 346 |
| verifier | claude-sonnet-5-6 | 138 | 1725270 | 870063 | 276 |
| developer | claude-opus-5-6 | 2 | 35112 | 0 | 4 |
| author | claude-sonnet-5-6 | 2 | 80406 | 6610 | 4 |

Gradings: 5, PASS 3, REJECT 2, cost $0.82, efforts default
