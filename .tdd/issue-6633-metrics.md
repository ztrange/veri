### 📊 Metrics — issue 6633

Wall time for the issue: 69369 s, summed over the run's launches, without the time between them.
Seconds the machine was not running inside that span: 0 s, excluded from it.
Steps done: 76 of 76 planned.
GitHub calls: 852; largest kinds: GET repos/{owner}/{repo}/issues/{n}/comments?per_page={v}&page={v} 143, GET repos/{owner}/{repo}/pulls?state={v}&per_page={v}&head={v}&page={v} 142, PATCH repos/{owner}/{repo}/issues/comments/{n} 141
Outcome: the run landed — its draft PR is https://github.com/ztrange/veri/pull/6639.
Lane: ready-for-agent
Cost is every leaf of the run, and the conductor own spending.
Conductor own spending: $17.93 over 270 turns, in 2 sessions, on opus (estimate).
The Conductor own spending figure is estimated: the output tokens of a session without a result record are not yet known.
Conductor context: first turn 22130 tokens, largest 383728 tokens
Conductor context: first turn 22129 tokens, largest 382114 tokens
The per-turn dollars are estimated: each turn's non-output usage priced, plus a share of the result record's remaining cost.

#### Conductor per turn

| turn | dollars | context |
| --- | ---: | ---: |
| 1 | $0.17 | 22130 |
| 2 | $0.06 | 26954 |
| 3 | $0.06 | 30516 |
| 4 | $0.18 | 48436 |
| 5 | $0.20 | 68843 |
| 6 | $0.20 | 89149 |
| 7 | $0.26 | 115590 |
| 8 | $0.14 | 127088 |
| 9 | $0.21 | 147952 |
| 10 | $0.16 | 160827 |
| 11 | $0.19 | 177147 |
| 12 | $0.17 | 190054 |
| 13 | $0.16 | 202530 |
| 14 | $0.08 | 204404 |
| 15 | $0.09 | 207367 |
| 16 | $0.12 | 213302 |
| 17 | $0.08 | 214688 |
| 18 | $0.14 | 223912 |
| 19 | $0.09 | 226800 |
| 20 | $0.09 | 229063 |
| 21 | $0.09 | 230774 |
| 22 | $0.13 | 238746 |
| 23 | $0.08 | 239707 |
| 24 | $0.09 | 241472 |
| 25 | $0.09 | 243427 |
| 26 | $0.08 | 244386 |
| 27 | $0.09 | 245564 |
| 28 | $0.09 | 247859 |
| 29 | $0.09 | 249565 |
| 30 | $0.08 | 250794 |
| 31 | $0.17 | 261826 |
| 32 | $0.09 | 263501 |
| 33 | $0.18 | 276531 |
| 34 | $0.10 | 278617 |
| 35 | $0.21 | 294530 |
| 36 | $0.12 | 299470 |
| 37 | $0.25 | 319741 |
| 38 | $0.17 | 329926 |
| 39 | $0.13 | 334540 |
| 40 | $0.14 | 339725 |
| 41 | $0.12 | 342960 |
| 42 | $0.10 | 344490 |
| 43 | $0.15 | 351436 |
| 44 | $0.12 | 353975 |
| 45 | $0.11 | 355359 |
| 46 | $0.11 | 356817 |
| 47 | $0.11 | 358789 |
| 48 | $0.12 | 361473 |
| 49 | $0.11 | 362790 |
| 50 | $0.11 | 365136 |
| 51 | $0.12 | 367734 |
| 52 | $0.12 | 369435 |
| 53 | $0.13 | 373788 |
| 54 | $0.11 | 375477 |
| 55 | $0.12 | 376968 |
| 56 | $0.12 | 380070 |
| 57 | $0.12 | 381385 |
| 58 | $0.11 | 383002 |
| 59 | $0.11 | 383728 |
| 60 | $0.14 | 22129 |
| 61 | $0.04 | 26801 |
| 62 | $0.03 | 29712 |
| 63 | $0.23 | 57692 |
| 64 | $0.13 | 72262 |
| 65 | $0.03 | 74134 |
| 66 | $0.06 | 80153 |
| 67 | $0.12 | 92951 |
| 68 | $0.03 | 94417 |
| 69 | $0.09 | 103278 |
| 70 | $0.09 | 111739 |
| 71 | $0.05 | 114899 |
| 72 | $0.05 | 118204 |
| 73 | $0.05 | 121335 |
| 74 | $0.05 | 124373 |
| 75 | $0.04 | 126537 |
| 76 | $0.05 | 130059 |
| 77 | $0.04 | 132377 |
| 78 | $0.03 | 133315 |
| 79 | $0.03 | 134158 |
| 80 | $0.11 | 144709 |
| 81 | $0.06 | 148173 |
| 82 | $0.08 | 153959 |
| 83 | $0.04 | 154829 |
| 84 | $0.04 | 155756 |
| 85 | $0.13 | 167535 |
| 86 | $0.05 | 169219 |
| 87 | $0.06 | 172192 |
| 88 | $0.07 | 176354 |
| 89 | $0.05 | 178777 |
| 90 | $0.07 | 183518 |
| 91 | $0.06 | 186006 |
| 92 | $0.06 | 188274 |
| 93 | $0.07 | 191871 |
| 94 | $0.06 | 195172 |
| 95 | $0.06 | 197787 |
| 96 | $0.06 | 199854 |
| 97 | $0.05 | 201512 |
| 98 | $0.05 | 203105 |
| 99 | $0.07 | 206281 |
| 100 | $0.07 | 209438 |
| 101 | $0.06 | 211210 |
| 102 | $0.05 | 212516 |
| 103 | $0.08 | 217703 |
| 104 | $0.09 | 223799 |
| 105 | $0.06 | 226268 |
| 106 | $0.05 | 227473 |
| 107 | $0.13 | 238463 |
| 108 | $0.12 | 247953 |
| 109 | $0.06 | 248687 |
| 110 | $0.06 | 250070 |
| 111 | $0.06 | 251570 |
| 112 | $0.10 | 257757 |
| 113 | $0.08 | 261385 |
| 114 | $0.09 | 265740 |
| 115 | $0.08 | 268777 |
| 116 | $0.08 | 271588 |
| 117 | $0.08 | 274735 |
| 118 | $0.08 | 277264 |
| 119 | $0.07 | 278581 |
| 120 | $0.11 | 285598 |
| 121 | $0.07 | 287635 |
| 122 | $0.09 | 291177 |
| 123 | $0.07 | 292916 |
| 124 | $0.06 | 293393 |
| 125 | $0.12 | 301149 |
| 126 | $0.12 | 308370 |
| 127 | $0.08 | 311174 |
| 128 | $0.07 | 311791 |
| 129 | $0.09 | 314763 |
| 130 | $0.07 | 316009 |
| 131 | $0.07 | 316725 |
| 132 | $0.07 | 317330 |
| 133 | $0.09 | 320171 |
| 134 | $0.07 | 321302 |
| 135 | $0.07 | 321788 |
| 136 | $0.07 | 322669 |
| 137 | $0.08 | 324087 |
| 138 | $0.13 | 331945 |
| 139 | $0.09 | 335279 |
| 140 | $0.11 | 340590 |
| 141 | $0.11 | 345280 |
| 142 | $0.09 | 347502 |
| 143 | $0.08 | 348987 |
| 144 | $0.09 | 350944 |
| 145 | $0.10 | 354143 |
| 146 | $0.09 | 355977 |
| 147 | $0.08 | 356708 |
| 148 | $0.11 | 361884 |
| 149 | $0.09 | 364380 |
| 150 | $0.08 | 365099 |
| 151 | $0.09 | 367478 |
| 152 | $0.09 | 368987 |
| 153 | $0.08 | 369811 |
| 154 | $0.08 | 370174 |
| 155 | $0.08 | 371273 |
| 156 | $0.10 | 374042 |
| 157 | $0.10 | 377512 |
| 158 | $0.11 | 382114 |
| 159 | $0.10 | 16582 |
| 160 | $0.08 | 26265 |
| 161 | $0.03 | 29010 |
| 162 | $0.02 | 30304 |
| 163 | $0.02 | 31946 |
| 164 | $0.02 | 33165 |
| 165 | $0.01 | 34200 |
| 166 | $0.02 | 36266 |
| 167 | $0.06 | 42967 |
| 168 | $0.07 | 50983 |
| 169 | $0.02 | 51800 |
| 170 | $0.01 | 52261 |
| 171 | $0.04 | 55552 |
| 172 | $0.02 | 56739 |
| 173 | $0.03 | 59067 |
| 174 | $0.03 | 61192 |
| 175 | $0.03 | 62955 |
| 176 | $0.03 | 64787 |
| 177 | $0.05 | 69041 |
| 178 | $0.03 | 71248 |
| 179 | $0.13 | 85301 |
| 180 | $0.04 | 88156 |
| 181 | $0.04 | 90513 |
| 182 | $0.04 | 93420 |
| 183 | $0.04 | 96634 |
| 184 | $0.08 | 104839 |
| 185 | $0.04 | 106816 |
| 186 | $0.03 | 107457 |
| 187 | $0.03 | 108855 |
| 188 | $0.07 | 114341 |
| 189 | $0.05 | 118009 |
| 190 | $0.05 | 121397 |
| 191 | $0.03 | 122130 |
| 192 | $0.03 | 122613 |
| 193 | $0.03 | 123602 |
| 194 | $0.05 | 126770 |
| 195 | $0.04 | 128949 |
| 196 | $0.12 | 140925 |
| 197 | $0.04 | 142620 |
| 198 | $0.05 | 145131 |
| 199 | $0.07 | 150774 |
| 200 | $0.07 | 155311 |
| 201 | $0.04 | 156989 |
| 202 | $0.04 | 158306 |
| 203 | $0.04 | 159216 |
| 204 | $0.07 | 163566 |
| 205 | $0.05 | 166257 |
| 206 | $0.06 | 169531 |
| 207 | $0.07 | 174197 |
| 208 | $0.06 | 176806 |
| 209 | $0.04 | 177823 |
| 210 | $0.05 | 179172 |
| 211 | $0.05 | 181539 |
| 212 | $0.05 | 183444 |
| 213 | $0.05 | 184793 |
| 214 | $0.05 | 185888 |
| 215 | $0.06 | 188644 |
| 216 | $0.04 | 189452 |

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
| between | 118 | 9.47 |
| plan | 7 | 1.36 |
| develop-legacy | 1 | 0.16 |
| develop-surround | 1 | 0.08 |
| verify-red | 4 | 0.33 |
| refactor-loop | 26 | 2.68 |
| develop-red | 2 | 0.17 |
| verify-diff | 18 | 1.04 |
| develop-green | 5 | 0.37 |
| untimed | 54 | 0.00 |
| develop-breaks | 1 | 0.05 |
| verify-migrate | 1 | 0.06 |
| develop-diff | 15 | 1.07 |
| revise-diff | 2 | 0.15 |
| verify-rebase | 2 | 0.18 |
| verify-transform | 1 | 0.11 |
| verify-branch | 9 | 0.54 |
| verify-green | 2 | 0.08 |
| structural | 1 | 0.03 |

Models requested: VERI_MODEL unset, VERI_MODEL_DEVELOPER unset, VERI_MODEL_VERIFIER unset, VERI_MODEL_REVISE unset, VERI_MODEL_REVISE_GREEN unset, VERI_EFFORT_VERIFIER unset; models that answered: claude-opus-5-6, claude-sonnet-5-6.

#### By phase

| phase | attempts | PASS | REJECT | kills | wall s | API s | turns | input | output | cache read | cache creation | $ |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| legacy | 1 | 0 | 0 | 0 | 602 | 20 | 5 | 10 | 2958 | 77682 | 64942 | 0.20 |
| plan | 2 | 2 | 0 | 0 | 150 | 141 | 19 | 20 | 20589 | 489755 | 173930 | 0.69 |
| seam | 1 | 0 | 0 | 0 | 31 | 24 | 9 | 14 | 3142 | 159294 | 27193 | 0.12 |
| surround | 4 | 2 | 0 | 0 | 406 | 199 | 40 | 52 | 30289 | 1003457 | 171117 | 0.96 |
| diff | 54 | 24 | 2 | 0 | 21533 | 1331 | 444 | 734 | 190465 | 8699481 | 1901507 | 8.22 |
| red | 104 | 51 | 0 | 0 | 6361 | 1363 | 594 | 1006 | 200638 | 9340409 | 2012589 | 8.14 |
| green | 102 | 51 | 0 | 0 | 6802 | 1295 | 518 | 962 | 182761 | 8352600 | 1723636 | 6.97 |
| refactor | 51 | 0 | 0 | 0 | 812 | 690 | 178 | 314 | 96476 | 2736454 | 1262048 | 4.39 |
| breaks | 1 | 0 | 0 | 0 | 13 | 10 | 2 | 4 | 1639 | 19740 | 18149 | 0.06 |
| migrate | 2 | 1 | 0 | 0 | 812 | 94 | 28 | 42 | 14227 | 870978 | 102419 | 0.49 |
| contract-b | 2 | 1 | 0 | 0 | 397 | 34 | 13 | 22 | 4874 | 219686 | 43457 | 0.18 |
| rebase | 4 | 2 | 0 | 0 | 1397 | 66 | 25 | 44 | 9553 | 378001 | 121848 | 0.44 |
| predicate | 7 | 0 | 0 | 0 | 90 | 74 | 26 | 52 | 9937 | 354342 | 91555 | 0.36 |
| cover | 3 | 0 | 0 | 0 | 72 | 42 | 18 | 34 | 5945 | 272030 | 45637 | 0.20 |
| structural | 3 | 0 | 0 | 0 | 317 | 52 | 22 | 36 | 7853 | 361886 | 50850 | 0.24 |
| transform | 1 | 1 | 0 | 0 | 208 | 12 | 6 | 10 | 1791 | 78509 | 14775 | 0.06 |
| test-quality | 1 | 0 | 0 | 0 | 70 | 67 | 15 | 10 | 10869 | 264191 | 135931 | 0.47 |
| branch | 4 | 1 | 3 | 0 | 9785 | 343 | 65 | 86 | 51926 | 1843965 | 852414 | 2.83 |

#### REJECT outcomes

| phase | REJECT | caught | flipped | overturned | unresolved | pending | untracked |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| diff | 2 | 1 | 1 | 0 | 0 | 0 | 0 |
| branch | 3 | 3 | 0 | 0 | 0 | 0 | 0 |

#### By model

| role | model | attempts | PASS | REJECT | kills | wall s | API s | turns | input | output | cache read | cache creation | $ |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| developer | claude-sonnet-5-6 | 196 | 0 | 0 | 0 | 12378 | 3021 | 1106 | 2028 | 435966 | 20733386 | 4442508 | 17.54 |
| verifier | claude-sonnet-5-6 | 142 | 136 | 5 | 0 | 30909 | 2390 | 814 | 1276 | 349298 | 12367326 | 3734356 | 14.07 |
| developer | claude-opus-5-6 | 9 | 0 | 0 | 0 | 6571 | 446 | 107 | 148 | 60668 | 2421748 | 637133 | 3.43 |

#### Rework and waste, by phase

| phase | rework wall s | rework $ | waste wall s | waste $ |
| --- | ---: | ---: | ---: | ---: |
| legacy | 0 | 0.00 | 0 | 0.00 |
| plan | 0 | 0.00 | 0 | 0.00 |
| seam | 0 | 0.00 | 31 | 0.12 |
| surround | 0 | 0.00 | 406 | 0.96 |
| diff | 10254 | 2.91 | 0 | 0.00 |
| red | 0 | 0.00 | 0 | 0.00 |
| green | 0 | 0.00 | 0 | 0.00 |
| refactor | 0 | 0.00 | 0 | 0.00 |
| breaks | 0 | 0.00 | 13 | 0.06 |
| migrate | 0 | 0.00 | 812 | 0.49 |
| contract-b | 0 | 0.00 | 397 | 0.18 |
| rebase | 0 | 0.00 | 0 | 0.00 |
| predicate | 0 | 0.00 | 0 | 0.00 |
| cover | 0 | 0.00 | 0 | 0.00 |
| structural | 0 | 0.00 | 0 | 0.00 |
| transform | 0 | 0.00 | 0 | 0.00 |
| test-quality | 0 | 0.00 | 0 | 0.00 |
| branch | 0 | 0.00 | 0 | 0.00 |

#### By step

| step | attempts | PASS | REJECT | kills | retries | no-verdict | API s | turns | input | output | cache read | cache creation | $ | wall s | revise | refactor | stopped | crossed at | split | kind |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | --- | --- | --- | --- | --- | --- | --- |
| `poll_setting` in `skills/tdd/scripts/veri/leaf_watch.py`, `in_flight_tool` in `skills/tdd/scripts/veri/leaf_watch.py`, `lock_waiting` in `skills/tdd/scripts/veri/leaf_watch.py`, `Clocks.idle_tool` in `skills/tdd/scripts/veri/leaf_watch.py` and `how_it_ended` in `skills/tdd/scripts/veri/leaf_watch.py`, one region, through `supervise.main` of `skills/tdd/scripts/veri/supervise.py`, the entry point that launches and watches a leaf, driven in-process with `run_cli` and faked processes and clocks: small cases in the new file `skills/tdd/scripts/tests/py/unit/test_supervise_stuck_pins.py` pin what its exit code, stderr, journal events and files show today for each function, the eight `MOVED_GAP:` lines of the issue among them, and for what looks odd (a raw U+2028 inside a JSON string of the log, a marker whose pid has more digits than `int()` takes, an exit-code file holding spaces around `0`); no production change ⟦phases: seam,surround⟧ ⟦criterion 2⟧ | 1 | 0 | 0 | 0 | 0 | 0 | 24 | 9 | 14 | 3142 | 159294 | 27193 | 0.12 | unknown | unknown | unknown | unknown |  |  | full |
| `poll_setting` in `skills/tdd/scripts/veri/leaf_watch.py`, `in_flight_tool` in `skills/tdd/scripts/veri/leaf_watch.py`, `lock_waiting` in `skills/tdd/scripts/veri/leaf_watch.py`, `Clocks.idle_tool` in `skills/tdd/scripts/veri/leaf_watch.py` and `how_it_ended` in `skills/tdd/scripts/veri/leaf_watch.py`, one region, through `supervise.main` of `skills/tdd/scripts/veri/supervise.py`, the entry point that launches and watches a leaf, driven in-process with `run_cli` and faked processes and clocks: small cases in the new file `skills/tdd/scripts/tests/py/unit/test_supervise_stuck_pins.py` pin what its exit code, stderr, journal events and files show today for each function, the eight `MOVED_GAP:` lines of the issue among them, and for what looks odd (a raw U+2028 inside a JSON string of the log, a marker whose pid has more digits than `int()` takes, an exit-code file holding spaces around `0`); no production change ⟦phases: seam,surround⟧ ⟦criterion 2⟧ ⟂ seam done | 4 | 2 | 0 | 0 | 0 | 0 | 199 | 40 | 52 | 30289 | 1003457 | 171117 | 0.96 | unknown | 1/2 | unknown | unknown |  |  | full |
| The existing cases that name the five old functions are ready for their removal, each keeping its name, its inputs and its expected answers, and green on the code as it stands: in `skills/tdd/scripts/tests/py/unit/test_leaf_watch.py` the cases that call `in_flight_tool`, `lock_waiting` or `how_it_ended` reach them through `log_in_flight_tool`, `Clocks.lock_wait` and `watch_leaf`, and those that replace `lock_waiting` use a real marker file, or none, in its place; in `skills/tdd/scripts/tests/py/unit/test_pytest_leg.py` the three uses of `leaf_watch.lock_waiting` read the marker through `Clocks.lock_wait`; no fake patches a name in a way that only the old functions see; in `skills/tdd/scripts/tests/py/unit/test_tunable_defaults_audit.py` `EXEMPT` also names (`leaf_signs.py`, `VERI_POLL`) and its check for stale exemptions leaves out that pair and (`leaf_watch.py`, `VERI_POLL`) through one named set, commented as holding only while #6633 moves the read; no production change, no case added or deleted ⟦diff-checked⟧ ⟦criterion 2⟧ | 2 | 1 | 0 | 0 | 0 | 0 | 92 | 27 | 38 | 14005 | 645061 | 91288 | 0.43 | 393 | n/a | n/a | n/a |  |  | full |
| In `skills/tdd/scripts/tests/py/unit/test_supervise.py` the helper `marker_outcome` fakes the opening of the lock-wait marker in a way that any module reading the marker sees (`builtins.open`), not `leaf_watch` alone, so that `test_a_lock_wait_marker_rewritten_after_the_read_is_judged_by_the_pid_that_was_read_4415` still rewrites the marker between two reads once the reading moves to another module; every case keeps its name, its inputs and its expected answers and is green on the code as it stands; no production change, no case added or deleted ⟦diff-checked⟧ ⟦added⟧ ⟦criterion 2⟧ | 2 | 1 | 0 | 0 | 0 | 0 | 40 | 13 | 26 | 5094 | 265318 | 43263 | 0.19 | 256 | n/a | n/a | n/a |  |  | full |
| A new module `skills/tdd/scripts/veri/leaf_signs.py`, written from scratch beside the old code, has a function `poll_interval()` that returns the text `VERI_POLL` is set to exactly as it is, a value that is no number included; one small case in the new file `skills/tdd/scripts/tests/py/unit/test_leaf_signs.py`; the module is listed in `skills/tdd/scripts/veri/README.md` in the same step, in the bullets of its group and with no `## leaf_signs` section yet, since no two modules import it ⟦replacement⟧ ⟦criterion 1⟧ | 5 | 2 | 0 | 0 | 0 | 0 | 60 | 30 | 50 | 8387 | 495872 | 104828 | 0.40 | 432 | unknown | 0/5 | nothing-left |  |  | full |
| `leaf_signs.poll_interval()` returns `1` when `VERI_POLL` is unset or empty; one small parametrized case in `skills/tdd/scripts/tests/py/unit/test_leaf_signs.py` ⟦replacement⟧ ⟦criterion 1⟧ | 5 | 2 | 0 | 0 | 0 | 0 | 63 | 26 | 50 | 8823 | 447800 | 85153 | 0.35 | 438 | unknown | 0/5 | nothing-left |  |  | full |
| `leaf_signs.open_tool_call(text, head_of)` returns the last `tool_use` block of a stream log as `<name> (0s)` when the block has no command and the log no progress record: one small case in `skills/tdd/scripts/tests/py/unit/test_leaf_signs.py` over a log of two calls; `head_of` is the function that shortens a command, handed in by the caller because `leaf_watch.command_head` stays where it is ⟦replacement⟧ ⟦criterion 1⟧ | 10 | 4 | 0 | 0 | 0 | 0 | 102 | 43 | 78 | 15610 | 623216 | 170851 | 0.65 | 905 | unknown | 0/5 | nothing-left |  |  | full |
| `leaf_signs.open_tool_call(text, head_of)` returns None for a log with no `tool_use` block, raising for none of its lines: one small parametrized case over an empty log, a line that is not JSON, a JSON array, a record whose `message` is not an object, one whose `content` is not a list and one whose block is not an object ⟦replacement⟧ ⟦criterion 1⟧ | 10 | 4 | 0 | 0 | 0 | 0 | 137 | 45 | 84 | 20742 | 673105 | 161398 | 0.68 | 908 | unknown | 0/5 | nothing-left |  |  | full |
| `leaf_signs.open_tool_call(text, head_of)` still finds the last `tool_use` block when a block that is not an object, or one with no `type`, stands before it in the same `content` list, as in `[5, {"type": "tool_use", …}]`; one small parametrized case in `skills/tdd/scripts/tests/py/unit/test_leaf_signs.py` ⟦replacement⟧ ⟦added⟧ ⟦criterion 2⟧ | 5 | 2 | 0 | 0 | 0 | 0 | 56 | 22 | 40 | 8160 | 322941 | 86637 | 0.33 | 437 | unknown | 0/5 | nothing-left |  |  | full |
| `leaf_signs.open_tool_call(text, head_of)` returns `None (0s)` for a last `tool_use` block that has no `name`, as the old code prints it; one small case in `skills/tdd/scripts/tests/py/unit/test_leaf_signs.py` ⟦replacement⟧ ⟦added⟧ ⟦criterion 2⟧ | 5 | 2 | 0 | 0 | 0 | 0 | 50 | 21 | 40 | 6932 | 328921 | 81588 | 0.31 | 487 | unknown | 0/5 | nothing-left |  |  | full |
| `leaf_signs.open_tool_call(text, head_of)` returns None when a `tool_result` block of the log answers the last call's id, even with an earlier call left unanswered; one small case ⟦replacement⟧ ⟦criterion 1⟧ | 5 | 2 | 0 | 0 | 0 | 0 | 69 | 24 | 44 | 9897 | 379644 | 86234 | 0.35 | 436 | unknown | 0/5 | nothing-left |  |  | full |
| `leaf_signs.open_tool_call(text, head_of)` still returns a last `tool_use` block with no `id` when only a block of another type, such as a `text` block, follows it, since only a `tool_result` block answers a call; one small case in `skills/tdd/scripts/tests/py/unit/test_leaf_signs.py` ⟦replacement⟧ ⟦added⟧ ⟦criterion 2⟧ | 5 | 2 | 0 | 0 | 0 | 0 | 62 | 26 | 46 | 8593 | 370693 | 75192 | 0.31 | 411 | unknown | 0/5 | nothing-left |  |  | full |
| `leaf_signs.open_tool_call(text, head_of)` returns None for a log whose only `tool_use` block stands in the `message` of a `tool_progress` record, which it does not read for calls, as the old code does not; one small case in `skills/tdd/scripts/tests/py/unit/test_leaf_signs.py` ⟦replacement⟧ ⟦added⟧ ⟦criterion 2⟧ | 5 | 2 | 0 | 0 | 0 | 0 | 66 | 24 | 44 | 9242 | 372379 | 88172 | 0.35 | 408 | unknown | 0/5 | nothing-left |  |  | full |
| `leaf_signs.open_tool_call(text, head_of)` raises `TypeError` for a log with a `tool_result` block whose `tool_use_id` is a list, the odd behaviour of the old code kept; one small case in `skills/tdd/scripts/tests/py/unit/test_leaf_signs.py` ⟦replacement⟧ ⟦added⟧ ⟦criterion 2⟧ | 5 | 2 | 0 | 0 | 0 | 0 | 54 | 22 | 38 | 7691 | 301323 | 79305 | 0.31 | 434 | unknown | 0/5 | nothing-left |  |  | full |
| `leaf_signs.open_tool_call(text, head_of)` puts `: ` and `head_of(command)` after the name of a call whose input holds a text `command`, as in `Bash: make test (0s)`; one small case ⟦replacement⟧ ⟦criterion 1⟧ | 5 | 2 | 0 | 0 | 0 | 0 | 67 | 27 | 44 | 9502 | 382062 | 95907 | 0.37 | 446 | unknown | 0/5 | nothing-left |  |  | full |
| `leaf_signs.open_tool_call(text, head_of)` gives the name alone, never calling `head_of`, for a call whose `command` is not text or whose `input` is not an object; one small parametrized case ⟦replacement⟧ ⟦criterion 1⟧ | 5 | 2 | 0 | 0 | 0 | 0 | 64 | 23 | 42 | 9539 | 352881 | 88286 | 0.35 | 426 | unknown | 0/5 | nothing-left |  |  | full |
| `leaf_signs.open_tool_call(text, head_of)` gives as its seconds the `elapsed_time_seconds` of the last `tool_progress` record whose `parent_tool_use_id` is the call's id, `0` when that record holds none; one small parametrized case, a progress record of another call among its logs ⟦replacement⟧ ⟦criterion 1⟧ | 5 | 2 | 0 | 0 | 0 | 0 | 80 | 31 | 50 | 11583 | 527214 | 108305 | 0.44 | 437 | unknown | 0/5 | nothing-left |  |  | full |
| `leaf_signs.open_tool_call(text, head_of)` returns `<name> (0s)`, raising nothing, for a last `tool_use` block that has no `input` key at all, as the old code does; one small case in `skills/tdd/scripts/tests/py/unit/test_leaf_signs.py` ⟦replacement⟧ ⟦added⟧ ⟦criterion 2⟧ | 5 | 2 | 0 | 0 | 0 | 0 | 51 | 21 | 40 | 7336 | 318332 | 77491 | 0.30 | 411 | unknown | 0/5 | nothing-left |  |  | full |
| `leaf_signs.open_tool_call(text, head_of)` raises `TypeError` for a log with a `tool_progress` record whose `parent_tool_use_id` is a list or an object, the odd behaviour of the old code kept; one small parametrized case in `skills/tdd/scripts/tests/py/unit/test_leaf_signs.py` ⟦replacement⟧ ⟦added⟧ ⟦criterion 2⟧ | 5 | 2 | 0 | 0 | 0 | 0 | 56 | 19 | 38 | 8371 | 297766 | 80445 | 0.31 | 370 | unknown | 0/5 | nothing-left |  |  | full |
| `open_tool_call` in `skills/tdd/scripts/veri/leaf_signs.py` is no copy of the old `in_flight_tool` of `skills/tdd/scripts/veri/leaf_watch.py`: it is restructured into small functions of its own shape, reading the content blocks of a log apart from finding the open call and from writing its label, so that no five consecutive non-blank lines of `leaf_signs.py`, indentation aside, stand in the same order in `in_flight_tool`; it returns and raises exactly what it did for every log, every case of `skills/tdd/scripts/tests/py/unit/test_leaf_signs.py` unchanged and green; no test file, and no other production file, changes ⟦diff-checked⟧ ⟦added⟧ ⟦criterion 1⟧ | 2 | 1 | 0 | 0 | 0 | 0 | 55 | 11 | 20 | 8813 | 192853 | 40346 | 0.21 | 262 | n/a | n/a | n/a |  |  | full |
| `leaf_signs.lock_waited(marker)` is True for a lock-wait marker file whose first line is the pid of a living process, spaces and tabs around it ignored, and whose second line is that process's start time as `pid_file.same_start` compares it; one small parametrized case, no real process ⟦replacement⟧ ⟦criterion 1⟧ | 5 | 2 | 0 | 0 | 0 | 0 | 86 | 34 | 56 | 11766 | 627041 | 105509 | 0.44 | 429 | unknown | 0/5 | nothing-left |  |  | full |
| `leaf_signs.lock_waited(marker)` is False, raising nothing, for a marker naming a living pid whose second line is another start time, is missing, is blank or is not UTF-8; one small parametrized case ⟦replacement⟧ ⟦criterion 1⟧ | 5 | 2 | 0 | 0 | 0 | 0 | 71 | 25 | 44 | 10346 | 368647 | 83984 | 0.35 | 472 | unknown | 0/5 | nothing-left |  |  | full |
| `leaf_signs.lock_waited(marker)` is False, raising nothing, when `kill 0` finds no process of that pid or the pid is too large for it (`OverflowError`), though the start time would match; one small parametrized case ⟦replacement⟧ ⟦criterion 1⟧ | 5 | 2 | 0 | 0 | 0 | 0 | 68 | 25 | 44 | 9730 | 393882 | 104970 | 0.40 | 521 | unknown | 0/5 | nothing-left |  |  | full |
| `leaf_signs.lock_waited(marker)` is True for a marker whose pid answers `kill 0` with `PermissionError` and whose start time matches; one small case ⟦replacement⟧ ⟦criterion 1⟧ | 5 | 2 | 0 | 0 | 0 | 0 | 56 | 24 | 40 | 7929 | 332163 | 88645 | 0.33 | 491 | unknown | 0/5 | nothing-left |  |  | full |
| `leaf_signs.lock_waited(marker)` is False for a marker with text whose first line is no whole number in ASCII digits of at least 1, though the start time would match: one small parametrized case over a word, `0`, `-1`, a number followed by a carriage return and an empty first line ⟦replacement⟧ ⟦criterion 1⟧ | 5 | 2 | 0 | 0 | 0 | 0 | 86 | 24 | 46 | 12024 | 426034 | 108298 | 0.43 | 455 | unknown | 0/5 | nothing-left |  |  | full |
| `leaf_signs.lock_waited(marker)` is True for a marker file that is empty or holds only whitespace, as an older leg writes it; one small parametrized case ⟦replacement⟧ ⟦criterion 1⟧ | 5 | 2 | 0 | 0 | 0 | 0 | 52 | 20 | 38 | 7402 | 303236 | 82753 | 0.31 | 425 | unknown | 0/5 | nothing-left |  |  | full |
| `leaf_signs.lock_waited(marker)` is False for a marker that cannot be read, a missing file or a directory; one small parametrized case ⟦replacement⟧ ⟦criterion 1⟧ | 5 | 2 | 0 | 0 | 0 | 0 | 54 | 22 | 42 | 7143 | 365568 | 99598 | 0.36 | 731 | unknown | 0/5 | nothing-left |  |  | full |
| `leaf_signs.lock_waited(marker)` is True, as the old code is, for a marker naming a living pid and its start time when spaces or tabs stand around that start time, or when more lines or blank lines follow it; one small parametrized case in `skills/tdd/scripts/tests/py/unit/test_leaf_signs.py` ⟦replacement⟧ ⟦added⟧ ⟦criterion 2⟧ | 5 | 2 | 0 | 0 | 0 | 0 | 71 | 26 | 46 | 10207 | 389452 | 88175 | 0.36 | unknown | unknown | 0/5 | nothing-left |  |  | full |
| `leaf_signs.lock_waited(marker)` is True, as the old code is, for a marker naming a living pid and its start time when a line after that start time is not UTF-8; one small case in `skills/tdd/scripts/tests/py/unit/test_leaf_signs.py` ⟦replacement⟧ ⟦added⟧ ⟦criterion 2⟧ | 5 | 2 | 0 | 0 | 0 | 0 | 70 | 22 | 40 | 10145 | 359394 | 113193 | 0.42 | unknown | unknown | 0/5 | nothing-left |  |  | full |
| `leaf_signs.lock_waited(marker)` takes as the start time all of the marker between its first and its second `\n`, as the old code does, a carriage return or a form feed ending no line: for a living pid, a second line of the start time, a carriage return and more text is False, and one of a carriage return and then the start time is True; one small parametrized case, each of the two also with a form feed, in `skills/tdd/scripts/tests/py/unit/test_leaf_signs.py` ⟦replacement⟧ ⟦added⟧ ⟦criterion 2⟧ | 5 | 2 | 0 | 0 | 0 | 0 | 84 | 25 | 46 | 12054 | 402261 | 97367 | 0.40 | unknown | unknown | 0/5 | nothing-left |  |  | full |
| `leaf_signs.lock_waited(marker)` raises `ValueError` for a marker whose first line is a pid of more digits than `int()` takes, such as 5000 nines, the odd behaviour of the old code kept; one small case in `skills/tdd/scripts/tests/py/unit/test_leaf_signs.py` ⟦replacement⟧ ⟦added⟧ ⟦criterion 2⟧ | 5 | 2 | 0 | 0 | 0 | 0 | 81 | 26 | 44 | 12292 | 413228 | 107758 | 0.43 | unknown | unknown | 0/5 | nothing-left |  |  | full |
| `leaf_signs.tool_idleness(seen, now, cpu, lines, window)`, `seen` being the pair (awake second the idle time counts from, CPU seconds last read), returns `seen` unchanged and `no descendant CPU for <n>s (VERI_TOOL_IDLE window <window>s)` once the CPU has not changed and no line came for `window` seconds or more; one small parametrized case, at the window exactly and past it ⟦replacement⟧ ⟦criterion 1⟧ | 5 | 2 | 0 | 0 | 0 | 0 | 59 | 21 | 42 | 8653 | 387103 | 95899 | 0.37 | unknown | unknown | 0/5 | nothing-left |  |  | full |
| `leaf_signs.tool_idleness(seen, now, cpu, lines, window)` returns `seen` unchanged and an empty reason one second short of the window; one small case ⟦replacement⟧ ⟦criterion 1⟧ | 5 | 2 | 0 | 0 | 0 | 0 | 60 | 25 | 42 | 8220 | 383676 | 96462 | 0.36 | unknown | unknown | 0/5 | nothing-left |  |  | full |
| `leaf_signs.tool_idleness(seen, now, cpu, lines, window)` past the window returns `(now, cpu)` and an empty reason when the CPU reading changed or could not be made (`cpu` None, the last one None too); one small parametrized case ⟦replacement⟧ ⟦criterion 1⟧ | 5 | 2 | 0 | 0 | 0 | 0 | 66 | 23 | 44 | 8322 | 376831 | 87760 | 0.34 | unknown | unknown | 0/5 | nothing-left |  |  | full |
| `leaf_signs.tool_idleness(seen, now, cpu, lines, window)` past the window returns `(now, cpu)` and an empty reason when `lines`, the new log lines (bytes) its caller has already taken the heartbeats out of, holds one with text; one small case ⟦replacement⟧ ⟦criterion 1⟧ | 5 | 2 | 0 | 0 | 0 | 0 | 59 | 21 | 40 | 7347 | 334355 | 84233 | 0.32 | unknown | unknown | 0/5 | nothing-left |  |  | full |
| `leaf_signs.tool_idleness(seen, now, cpu, lines, window)` past the window still returns `seen` unchanged and the reason when every line of `lines` is blank, one of only spaces included; one small case ⟦replacement⟧ ⟦criterion 1⟧ | 5 | 2 | 0 | 0 | 0 | 0 | 65 | 21 | 40 | 8278 | 316285 | 84885 | 0.33 | unknown | unknown | 0/5 | nothing-left |  |  | full |
| `leaf_signs.leaf_end(leaf, rcfile)` returns `("success", "", "0")` when the exit-code file holds `0` and a newline, whatever the leaf's own state; one small case ⟦replacement⟧ ⟦criterion 1⟧ | 5 | 2 | 0 | 0 | 0 | 0 | 63 | 23 | 38 | 8994 | 318702 | 108724 | 0.39 | unknown | unknown | 0/5 | nothing-left |  |  | full |
| `leaf_signs.leaf_end(leaf, rcfile)` returns `("failure", "", <text>)` for an exit-code file holding any other text, only its trailing newlines taken off: one small parametrized case over `3` and a newline, ` 0 ` with its spaces kept, `0` with a trailing space, and an empty file ⟦replacement⟧ ⟦criterion 1⟧ | 5 | 2 | 0 | 0 | 0 | 0 | 51 | 23 | 42 | 8079 | 338231 | 88130 | 0.34 | unknown | unknown | 0/5 | nothing-left |  |  | full |
| `leaf_signs.leaf_end(leaf, rcfile)` returns `("killed-external", "killed-external", "0")` when the leaf has ended and there is no exit-code file; one small case ⟦replacement⟧ ⟦criterion 1⟧ | 5 | 2 | 0 | 0 | 0 | 0 | 61 | 25 | 44 | 9099 | 394546 | 101893 | 0.39 | unknown | unknown | 0/5 | nothing-left |  |  | full |
| `leaf_signs.leaf_end(leaf, rcfile)` returns None while the leaf runs with no exit-code file, and when that file appears only while the leaf is being polled, so that the next turn reads it; one small parametrized case ⟦replacement⟧ ⟦criterion 1⟧ | 5 | 2 | 0 | 0 | 0 | 0 | 66 | 30 | 50 | 9775 | 486227 | 110668 | 0.42 | unknown | unknown | 0/5 | nothing-left |  |  | full |
| Every product caller of the five old functions uses `leaf_signs` and the five are deleted: `launch_gates.launch_plan` calls `leaf_signs.poll_interval`, its only change; in `skills/tdd/scripts/veri/leaf_watch.py` `log_in_flight_tool` calls `open_tool_call` with `command_head`, `Clocks.lock_wait` calls `lock_waited`, `Clocks.stuck_reason` reads the CPU, then the log's growth, and calls `tool_idleness` with the lines that are no heartbeat, taken lazily, and `watch_leaf` calls `leaf_end`; `poll_setting`, `in_flight_tool`, `lock_waiting`, `Clocks.idle_tool` and `how_it_ended` are gone from it with the imports only they used, the rest of the module unchanged; `skills/tdd/scripts/veri/README.md` names the new functions in place of the old, `leaf_signs` now with its own section; every answer, refusal, journal event and file of `supervise.main` is unchanged, the pins staying unchanged and green ⟦phases: migrate, contract-b⟧ ⟦criterion 2⟧ | 1 | 0 | 0 | 0 | 0 | 0 | 10 | 2 | 4 | 1639 | 19740 | 18149 | 0.06 | unknown | unknown | unknown | unknown |  |  | full |
| Every product caller of the five old functions uses `leaf_signs` and the five are deleted: `launch_gates.launch_plan` calls `leaf_signs.poll_interval`, its only change; in `skills/tdd/scripts/veri/leaf_watch.py` `log_in_flight_tool` calls `open_tool_call` with `command_head`, `Clocks.lock_wait` calls `lock_waited`, `Clocks.stuck_reason` reads the CPU, then the log's growth, and calls `tool_idleness` with the lines that are no heartbeat, taken lazily, and `watch_leaf` calls `leaf_end`; `poll_setting`, `in_flight_tool`, `lock_waiting`, `Clocks.idle_tool` and `how_it_ended` are gone from it with the imports only they used, the rest of the module unchanged; `skills/tdd/scripts/veri/README.md` names the new functions in place of the old, `leaf_signs` now with its own section; every answer, refusal, journal event and file of `supervise.main` is unchanged, the pins staying unchanged and green ⟦phases: migrate, contract-b⟧ ⟦criterion 2⟧ ⟂ proof done | 2 | 1 | 0 | 0 | 0 | 0 | 94 | 28 | 42 | 14227 | 870978 | 102419 | 0.49 | unknown | unknown | unknown | unknown |  |  | full |
| Every product caller of the five old functions uses `leaf_signs` and the five are deleted: `launch_gates.launch_plan` calls `leaf_signs.poll_interval`, its only change; in `skills/tdd/scripts/veri/leaf_watch.py` `log_in_flight_tool` calls `open_tool_call` with `command_head`, `Clocks.lock_wait` calls `lock_waited`, `Clocks.stuck_reason` reads the CPU, then the log's growth, and calls `tool_idleness` with the lines that are no heartbeat, taken lazily, and `watch_leaf` calls `leaf_end`; `poll_setting`, `in_flight_tool`, `lock_waiting`, `Clocks.idle_tool` and `how_it_ended` are gone from it with the imports only they used, the rest of the module unchanged; `skills/tdd/scripts/veri/README.md` names the new functions in place of the old, `leaf_signs` now with its own section; every answer, refusal, journal event and file of `supervise.main` is unchanged, the pins staying unchanged and green ⟦phases: migrate, contract-b⟧ ⟦criterion 2⟧ ⟂ proof done ⟂ migrate done | 2 | 1 | 0 | 0 | 0 | 0 | 34 | 13 | 22 | 4874 | 219686 | 43457 | 0.18 | unknown | unknown | unknown | unknown |  |  | full |
| The pins of the replaced functions, the cases of `skills/tdd/scripts/tests/py/unit/test_supervise_stuck_pins.py`, are deleted, but for one kept for a caller's use of `leaf_signs` that no other case notices; no production file changes ⟦retire-pins⟧ ⟦diff-checked⟧ ⟦criterion 1⟧ | 4 | 1 | 1 | 0 | 0 | 0 | 188 | 52 | 76 | 25404 | 971629 | 499736 | 1.91 | unknown | 1/2 | unknown | unknown |  |  | full |
| `skills/tdd/scripts/tests/py/unit/test_tunable_defaults_audit.py` holds no trace of the move: the named set its stale-exemption check left out is gone, `EXEMPT` names (`leaf_signs.py`, `VERI_POLL`) and no longer (`leaf_watch.py`, `VERI_POLL`), the other reasons that name `leaf_watch.py` name `leaf_signs.py`, and its cases, run by `make unit PY_SELECT='-m tree_audit'`, are green; no production file changes ⟦diff-checked⟧ ⟦criterion 1⟧ | 18 | 3 | 0 | 0 | 0 | 0 | 247 | 101 | 180 | 35388 | 1508582 | 301194 | 1.26 | unknown | unknown | unknown | unknown |  |  | full |
| apply the owed refactoring: in-step | skills/tdd/scripts/veri/leaf_signs.py,skills/tdd/scripts/tests/py/unit/test_leaf_signs.py | Long Parameter List: Introduce Parameter Object — `tool_idleness` takes 5 parameters (`seen, now, cpu, lines, window`); not applied because the step fixes that signature. Behaviour stays unchanged, and a test file changes only to follow a name this refactoring moved or changed. No assertion line changes, not even to follow such a name; if this refactoring needs one changed, it is not started and nothing is committed ⟦owed-refactor⟧ ⟦diff-checked⟧ ⟦added⟧ ⟦criterion 1⟧ | 2 | 0 | 0 | 0 | 0 | 0 | 78 | 19 | 18 | 12359 | 336336 | 158097 | 0.55 | unknown | unknown | unknown | unknown |  |  | full |
| fix the weak-assertion case skills/tdd/scripts/tests/py/unit/test_supervise.py::test_cli_refuses_a_develop_green_launch_on_a_step_whose_red_launch_has_no_pass_verdict_after_it_reading_past_an_invalid_utf_8_byte_in_the_events_log: after the PASS verdict it only checks that one refusal sentence is absent, so a gate that still refuses the green launch with exit 2 for another reason would pass; edit only that case, no production code ⟦test-quality⟧ ⟦diff-checked⟧ ⟦added⟧ ⟦criterion 1⟧ | 2 | 1 | 0 | 0 | 0 | 0 | 37 | 13 | 26 | 5462 | 249025 | 37934 | 0.17 | unknown | n/a | n/a | n/a |  |  | full |
| delete the redundant cases skills/tdd/scripts/tests/py/unit/test_pytest_leg.py::test_2100_a_registry_entry_whose_pid_no_longer_answers_kill_0_holds_no_share_so_a_leg_beside_only_a_stale_16_worker_entry_takes_all_16_cores, covered by kept skills/tdd/scripts/tests/py/unit/test_pytest_leg.py::test_4310_an_entry_whose_pid_is_gone_holds_no_share_and_is_removed: also asserts that all 16 workers are taken beside a dead pid, plus no wait and the entry's removal; the redundant case's entry has no start time, so it would hold no share even if the pid were alive; skills/tdd/scripts/tests/py/unit/test_pytest_leg.py::test_2100_a_set_worker_count_is_used_as_given_even_beside_a_live_16_worker_entry_on_16_cores, covered by kept skills/tdd/scripts/tests/py/unit/test_pytest_leg.py::test_4419_an_exported_worker_count_is_used_as_given_beside_a_registry_holding_all_of_t_never_waiting_registering_or_reading_the_record: asserts that a set count of 3 is used beside a full registry, plus no wait, registration or record read; skills/tdd/scripts/tests/py/unit/test_pytest_leg.py::test_4419_on_a_single_core_with_no_record_the_budget_is_never_below_2_so_a_full_leg_alone_takes_2, covered by kept skills/tdd/scripts/tests/py/unit/test_pytest_leg.py::test_with_no_worker_count_the_launcher_hands_pytest_one_worker_per_available_core_and_2_on_a_single_core_4419: asserts `-n 2` on one core with no ceiling record; skills/tdd/scripts/tests/py/unit/test_leaf_watch.py::test_now_is_the_wall_clock_in_whole_seconds, covered by kept skills/tdd/scripts/tests/py/unit/test_supervise.py::test_now_with_veri_wall_clock_unset_or_empty_returns_int_time_time_as_text_4129: asserts the same truncated `time.time()` text with the variable unset, and also with it empty; skills/tdd/scripts/tests/py/unit/test_tunable_defaults_audit.py::test_ci_on_pr_writes_no_literal_default_for_veri_ci_on_pr_5785, covered by kept skills/tdd/scripts/tests/py/unit/test_tunable_defaults_audit.py::test_no_module_writes_a_literal_default_for_any_veri_name: scans every module, `ci_on_pr` included, for every `VERI_*` name, and `ci_on_pr` has no exemption; delete only those cases, no production code ⟦redundant-case⟧ ⟦diff-checked⟧ ⟦added⟧ ⟦criterion 1⟧ | 2 | 1 | 0 | 0 | 0 | 0 | 78 | 26 | 48 | 11643 | 836446 | 83765 | 0.41 | unknown | n/a | n/a | n/a |  |  | full |
| remove the code of what verify-branch rejected: UNPINNED: `open_tool_call` splits the log with `splitlines()`, so a raw U+2028 inside a JSON string splits the record (splitting on `\n` only survives) ⟦diff-checked⟧ ⟦branch-repair⟧ ⟦criterion 1⟧ | 2 | 1 | 0 | 0 | 0 | 0 | 41 | 17 | 26 | 5841 | 259566 | 45244 | 0.20 | unknown | n/a | n/a | n/a |  |  | full |
| build again what verify-branch rejected: UNPINNED: `open_tool_call` splits the log with `splitlines()`, so a raw U+2028 inside a JSON string splits the record (splitting on `\n` only survives) ⟦replacement⟧ ⟦branch-repair⟧ ⟦criterion 1⟧ | 6 | 2 | 0 | 0 | 0 | 0 | 111 | 39 | 64 | 15469 | 662666 | 157246 | 0.78 | unknown | 1/2 | 0/5 | nothing-left |  |  | full |
| remove the code of what verify-branch rejected: UNPINNED: `open_tool_call` prints a non-numeric or fractional `elapsed_time_seconds` as is (wrapping it in `int()` survives) ⟦diff-checked⟧ ⟦branch-repair⟧ ⟦criterion 1⟧ | 2 | 1 | 0 | 0 | 0 | 0 | 32 | 11 | 22 | 4225 | 243612 | 55293 | 0.20 | unknown | n/a | n/a | n/a |  |  | full |
| build again what verify-branch rejected: UNPINNED: `open_tool_call` prints a non-numeric or fractional `elapsed_time_seconds` as is (wrapping it in `int()` survives) ⟦replacement⟧ ⟦branch-repair⟧ ⟦criterion 1⟧ | 5 | 2 | 0 | 0 | 0 | 0 | 61 | 26 | 46 | 8668 | 442934 | 106417 | 0.40 | unknown | unknown | 0/5 | nothing-left |  |  | full |
| remove the code of what verify-branch rejected: UNPINNED: `open_tool_call` treats a `tool_result` with no `tool_use_id` as answering a last call with no `id` (changing this survives) ⟦diff-checked⟧ ⟦branch-repair⟧ ⟦criterion 1⟧ | 2 | 1 | 0 | 0 | 0 | 0 | 32 | 12 | 22 | 4410 | 241651 | 52405 | 0.20 | unknown | n/a | n/a | n/a |  |  | full |
| build again what verify-branch rejected: UNPINNED: `open_tool_call` treats a `tool_result` with no `tool_use_id` as answering a last call with no `id` (changing this survives) ⟦replacement⟧ ⟦branch-repair⟧ ⟦criterion 1⟧ | 5 | 2 | 0 | 0 | 0 | 0 | 56 | 26 | 48 | 8060 | 424211 | 90542 | 0.35 | unknown | unknown | 0/5 | nothing-left |  |  | full |
| remove the code of what verify-branch rejected: UNPINNED: `open_tool_call` lets a `RecursionError` from a very deeply nested log line propagate, as the old code did (a minor edge; catching it survives) ⟦diff-checked⟧ ⟦branch-repair⟧ ⟦criterion 1⟧ | 2 | 1 | 0 | 0 | 0 | 0 | 44 | 14 | 24 | 6332 | 244980 | 44590 | 0.20 | unknown | n/a | n/a | n/a |  |  | full |
| build again what verify-branch rejected: UNPINNED: `open_tool_call` lets a `RecursionError` from a very deeply nested log line propagate, as the old code did (a minor edge; catching it survives) ⟦replacement⟧ ⟦branch-repair⟧ ⟦criterion 1⟧ | 5 | 2 | 0 | 0 | 0 | 0 | 60 | 28 | 44 | 8667 | 382133 | 102089 | 0.38 | unknown | unknown | 0/5 | nothing-left |  |  | full |
| remove the code of what verify-branch rejected: UNPINNED: `leaf_end` reads the exit-code file with universal newlines, so `0` followed by CRLF or a bare CR is success (`newline=""` survives) ⟦diff-checked⟧ ⟦branch-repair⟧ ⟦criterion 1⟧ | 2 | 1 | 0 | 0 | 0 | 0 | 31 | 12 | 24 | 4277 | 290170 | 58791 | 0.22 | unknown | n/a | n/a | n/a |  |  | full |
| build again what verify-branch rejected: UNPINNED: `leaf_end` reads the exit-code file with universal newlines, so `0` followed by CRLF or a bare CR is success (`newline=""` survives) ⟦replacement⟧ ⟦branch-repair⟧ ⟦criterion 1⟧ | 5 | 2 | 0 | 0 | 0 | 0 | 66 | 27 | 48 | 9791 | 430395 | 95005 | 0.38 | unknown | unknown | 0/5 | nothing-left |  |  | full |
| remove the code of what verify-branch rejected: UNPINNED: `leaf_end` raises `UnicodeDecodeError` for an exit-code file that is not UTF-8 (`errors="replace"` survives) ⟦diff-checked⟧ ⟦branch-repair⟧ ⟦criterion 1⟧ | 2 | 1 | 0 | 0 | 0 | 0 | 30 | 11 | 20 | 4383 | 191333 | 42866 | 0.17 | unknown | n/a | n/a | n/a |  |  | full |
| build again what verify-branch rejected: UNPINNED: `leaf_end` raises `UnicodeDecodeError` for an exit-code file that is not UTF-8 (`errors="replace"` survives) ⟦replacement⟧ ⟦branch-repair⟧ ⟦criterion 1⟧ | 5 | 2 | 0 | 0 | 0 | 0 | 62 | 25 | 46 | 8849 | 404543 | 96213 | 0.37 | unknown | unknown | 0/5 | nothing-left |  |  | full |
| remove the code of what verify-branch rejected: UNPINNED: `lock_waited` counts a marker as blank only on ASCII whitespace, so one holding only a non-ASCII space is not waiting (`text.strip()` survives) ⟦diff-checked⟧ ⟦branch-repair⟧ ⟦criterion 1⟧ | 2 | 1 | 0 | 0 | 0 | 0 | 29 | 16 | 24 | 4113 | 246003 | 46725 | 0.18 | unknown | n/a | n/a | n/a |  |  | full |
| build again what verify-branch rejected: UNPINNED: `lock_waited` counts a marker as blank only on ASCII whitespace, so one holding only a non-ASCII space is not waiting (`text.strip()` survives) ⟦replacement⟧ ⟦branch-repair⟧ ⟦criterion 1⟧ | 5 | 2 | 0 | 0 | 0 | 0 | 63 | 27 | 48 | 9150 | 439202 | 96951 | 0.38 | unknown | unknown | 0/5 | nothing-left |  |  | full |
| remove the code of what verify-branch rejected: UNPINNED: `lock_waited` accepts only ASCII digits as a pid (`\d+` survives) ⟦diff-checked⟧ ⟦branch-repair⟧ ⟦criterion 1⟧ | 2 | 1 | 0 | 0 | 0 | 0 | 30 | 14 | 26 | 4017 | 313921 | 59723 | 0.22 | unknown | n/a | n/a | n/a |  |  | full |
| build again what verify-branch rejected: UNPINNED: `lock_waited` accepts only ASCII digits as a pid (`\d+` survives) ⟦replacement⟧ ⟦branch-repair⟧ ⟦criterion 1⟧ | 5 | 2 | 0 | 0 | 0 | 0 | 65 | 29 | 50 | 9698 | 441691 | 108196 | 0.41 | unknown | unknown | 0/5 | nothing-left |  |  | full |
| remove the code of what verify-branch rejected: UNPINNED: `lock_waited` strips non-ASCII whitespace around the start time, as the old decode-then-strip did (stripping ASCII only survives) ⟦diff-checked⟧ ⟦branch-repair⟧ ⟦criterion 1⟧ | 2 | 1 | 0 | 0 | 0 | 0 | 36 | 14 | 24 | 5109 | 287728 | 58284 | 0.23 | unknown | n/a | n/a | n/a |  |  | full |
| build again what verify-branch rejected: UNPINNED: `lock_waited` strips non-ASCII whitespace around the start time, as the old decode-then-strip did (stripping ASCII only survives) ⟦replacement⟧ ⟦branch-repair⟧ ⟦criterion 1⟧ | 5 | 2 | 0 | 0 | 0 | 0 | 64 | 24 | 44 | 8807 | 373068 | 95049 | 0.36 | unknown | unknown | 0/5 | nothing-left |  |  | full |
| remove the code of what verify-branch rejected: UNPINNED: `open_tool_call` labels a call whose `command` is the empty string as `<name>: ` (requiring a non-empty command survives) ⟦diff-checked⟧ ⟦branch-repair⟧ ⟦criterion 1⟧ | 2 | 1 | 0 | 0 | 0 | 0 | 42 | 19 | 32 | 5794 | 377261 | 59654 | 0.24 | unknown | n/a | n/a | n/a |  |  | full |
| build again what verify-branch rejected: UNPINNED: `open_tool_call` labels a call whose `command` is the empty string as `<name>: ` (requiring a non-empty command survives) ⟦replacement⟧ ⟦branch-repair⟧ ⟦criterion 1⟧ | 6 | 2 | 0 | 0 | 0 | 0 | 60 | 29 | 50 | 8860 | 463754 | 133334 | 0.47 | unknown | unknown | 0/5 | nothing-left |  |  | full |
| remove the code of what verify-branch rejected: UNPINNED: `open_tool_call` gives a last call with no `id` the elapsed seconds of a `tool_progress` record with no `parent_tool_use_id` (skipping such records survives) ⟦diff-checked⟧ ⟦branch-repair⟧ ⟦criterion 1⟧ | 2 | 1 | 0 | 0 | 0 | 0 | 34 | 14 | 24 | 4994 | 237313 | 45387 | 0.19 | unknown | n/a | n/a | n/a |  |  | full |
| build again what verify-branch rejected: UNPINNED: `open_tool_call` gives a last call with no `id` the elapsed seconds of a `tool_progress` record with no `parent_tool_use_id` (skipping such records survives) ⟦replacement⟧ ⟦branch-repair⟧ ⟦criterion 1⟧ | 5 | 2 | 0 | 0 | 0 | 0 | 48 | 22 | 38 | 7337 | 322560 | 98011 | 0.35 | unknown | unknown | 0/5 | nothing-left |  |  | full |
| remove the code of what verify-branch rejected: UNPINNED: `open_tool_call` counts a `tool_result` that stands before its `tool_use` in the log as answering it (discarding earlier results when the call appears survives) ⟦diff-checked⟧ ⟦branch-repair⟧ ⟦criterion 1⟧ | 2 | 1 | 0 | 0 | 0 | 0 | 35 | 18 | 26 | 5095 | 260233 | 45991 | 0.19 | unknown | n/a | n/a | n/a |  |  | full |
| build again what verify-branch rejected: UNPINNED: `open_tool_call` counts a `tool_result` that stands before its `tool_use` in the log as answering it (discarding earlier results when the call appears survives) ⟦replacement⟧ ⟦branch-repair⟧ ⟦criterion 1⟧ | 5 | 2 | 0 | 0 | 0 | 0 | 62 | 26 | 46 | 8688 | 426869 | 112726 | 0.41 | unknown | unknown | 0/5 | nothing-left |  |  | full |
| remove the code of what verify-branch rejected: UNPINNED: `Clocks.stuck_reason` passes the non-heartbeat lines lazily, so `heartbeat_line` is not run on lines after the first one with text (building a list instead survives; it shows only as a `RecursionError` on a very deeply nested later line) ⟦diff-checked⟧ ⟦branch-repair⟧ ⟦criterion 1⟧ | 2 | 1 | 0 | 0 | 0 | 0 | 30 | 12 | 24 | 4031 | 223437 | 37707 | 0.16 | unknown | n/a | n/a | n/a |  |  | full |
| build again what verify-branch rejected: UNPINNED: `Clocks.stuck_reason` passes the non-heartbeat lines lazily, so `heartbeat_line` is not run on lines after the first one with text (building a list instead survives; it shows only as a `RecursionError` on a very deeply nested later line) ⟦replacement⟧ ⟦branch-repair⟧ ⟦criterion 1⟧ | 7 | 3 | 0 | 0 | 0 | 0 | 119 | 45 | 76 | 17230 | 695006 | 173329 | 0.68 | unknown | unknown | 0/5 | nothing-left |  |  | full |
| `skills/tdd/scripts/tests/py/unit/test_leaf_signs.py` gains small parametrized cases for behaviour of the code as it stands that no case notices when broken, each seen to fail under the break named here and green once it is restored: `open_tool_call` prints `None` for a null `elapsed_time_seconds` (break: `or 0`), keeps the seconds of a progress record that stands before its call (break: forget them at the call), and reads a last log line that has no final newline (break: skip it); `lock_waited` probes the pid with signal 0 and no other (break: signal 1), is True for the pids `1` and `007` and for a marker with no final newline after its start time, and is False, raising nothing, for a marker that is a pid alone with no newline, for any other `OSError` of the probe than `PermissionError`, for a pid with a non-UTF-8 byte beside it (break: `errors="ignore"`) and for a blank start time even when `same_start` would accept it; `tool_idleness` takes a CPU reading that fell as activity (break: `cpu > seen[1]`); `leaf_end` takes off every trailing newline (`0` and three newlines is success), answers failure for `00`, and takes a directory at the exit-code path for no exit-code file, before and after the poll (break: `os.path.exists`); no production file and no other test changes ⟦diff-checked⟧ ⟦added⟧ ⟦criterion 2⟧ | 2 | 1 | 0 | 0 | 0 | 0 | 82 | 18 | 30 | 13741 | 328870 | 98334 | 0.42 | unknown | n/a | n/a | n/a |  |  | full |
| `skills/tdd/scripts/tests/py/unit/test_leaf_signs.py` gains a small case for each of these behaviours of the code as it stands that no case notices when broken, each seen to fail under the break named here and green once it is restored: `open_tool_call` ignores the `tool_use_id` of a `tool_progress` record that has no `parent_tool_use_id`, so the open call with that id shows 0 seconds (break: fall back to `tool_use_id`); `tool_idleness` reads no line after the first one with text, and none at all when the CPU reading is absent or changed, shown by a generator that raises when read further (breaks: `list(lines)`, and the lines tested before the CPU reading); no production file and no other test changes ⟦diff-checked⟧ ⟦added⟧ ⟦criterion 2⟧ | 2 | 1 | 0 | 0 | 0 | 0 | 37 | 16 | 24 | 5605 | 215619 | 35423 | 0.17 | unknown | n/a | n/a | n/a |  |  | full |
| remove the code of what verify-branch rejected: UNPINNED: the new log lines are run through `heartbeat_line` before the CPU reading is judged, so a very deeply nested line raises `RecursionError` even when the CPU reading is `None` or changed, as the old `Clocks.idle_tool` did (the branch's case requires the opposite). ⟦diff-checked⟧ ⟦branch-repair⟧ ⟦criterion 2⟧ | 5 | 1 | 1 | 0 | 0 | 0 | 187 | 49 | 68 | 25029 | 985720 | 214941 | 1.27 | unknown | 2/2 | unknown | unknown |  |  | full |
| build again what verify-branch rejected: UNPINNED: the new log lines are run through `heartbeat_line` before the CPU reading is judged, so a very deeply nested line raises `RecursionError` even when the CPU reading is `None` or changed, as the old `Clocks.idle_tool` did (the branch's case requires the opposite). ⟦replacement⟧ ⟦branch-repair⟧ ⟦criterion 2⟧ | 5 | 2 | 0 | 0 | 0 | 0 | 117 | 41 | 62 | 16956 | 816843 | 186548 | 0.72 | unknown | unknown | 0/5 | nothing-left |  |  | full |
| `skills/tdd/scripts/tests/py/unit/test_leaf_watch.py` gains one small parametrized case for `Clocks.stuck_reason` as it stands, with the CPU reading unchanged and the idle window over: new log lines count as activity when a line with text follows a blank line (break: drop `line.strip() and`) or follows a heartbeat line (break: `lines[:1]`), and a second turn with no new line since is told idle, because the lines already read are not read again (break: keep the old `log_offset`); each row is seen to fail under its break and is green once it is restored; no production file and no other test changes ⟦diff-checked⟧ ⟦added⟧ ⟦criterion 2⟧ | 2 | 1 | 0 | 0 | 0 | 0 | 45 | 14 | 24 | 6681 | 248350 | 43043 | 0.20 | unknown | n/a | n/a | n/a |  |  | full |

The figure comparable across runs is turns, the same measurement on any model; dollars are not comparable, the same measurement only at the same VERI_MODEL, VERI_MODEL_DEVELOPER, VERI_MODEL_VERIFIER, VERI_MODEL_REVISE and VERI_MODEL_REVISE_GREEN.

#### By refactor pass

| step | pass | refactor | stopped | verdict | revise | wall s | $ |
| --- | ---: | ---: | --- | --- | ---: | ---: | ---: |
| A new module `skills/tdd/scripts/veri/leaf_signs.py`, written from scratch beside the old code, has a function `poll_interval()` that returns the text `VERI_POLL` is set to exactly as it is, a value that is no number included; one small case in the new file `skills/tdd/scripts/tests/py/unit/test_leaf_signs.py`; the module is listed in `skills/tdd/scripts/veri/README.md` in the same step, in the bullets of its group and with no `## leaf_signs` section yet, since no two modules import it ⟦replacement⟧ ⟦criterion 1⟧ | 1 | 0/5 | nothing-left | skipped | 0 | 7 | 0.05 |
| `leaf_signs.poll_interval()` returns `1` when `VERI_POLL` is unset or empty; one small parametrized case in `skills/tdd/scripts/tests/py/unit/test_leaf_signs.py` ⟦replacement⟧ ⟦criterion 1⟧ | 1 | 0/5 | nothing-left | skipped | 0 | 13 | 0.05 |
| `leaf_signs.open_tool_call(text, head_of)` returns the last `tool_use` block of a stream log as `<name> (0s)` when the block has no command and the log no progress record: one small case in `skills/tdd/scripts/tests/py/unit/test_leaf_signs.py` over a log of two calls; `head_of` is the function that shortens a command, handed in by the caller because `leaf_watch.command_head` stays where it is ⟦replacement⟧ ⟦criterion 1⟧ | 2 | 0/5 | nothing-left | skipped | 0 | 29 | 0.18 |
| `leaf_signs.open_tool_call(text, head_of)` returns None for a log with no `tool_use` block, raising for none of its lines: one small parametrized case over an empty log, a line that is not JSON, a JSON array, a record whose `message` is not an object, one whose `content` is not a list and one whose block is not an object ⟦replacement⟧ ⟦criterion 1⟧ | 2 | 0/5 | nothing-left | skipped | 0 | 41 | 0.16 |
| `leaf_signs.open_tool_call(text, head_of)` still finds the last `tool_use` block when a block that is not an object, or one with no `type`, stands before it in the same `content` list, as in `[5, {"type": "tool_use", …}]`; one small parametrized case in `skills/tdd/scripts/tests/py/unit/test_leaf_signs.py` ⟦replacement⟧ ⟦added⟧ ⟦criterion 2⟧ | 1 | 0/5 | nothing-left | skipped | 0 | 17 | 0.09 |
| `leaf_signs.open_tool_call(text, head_of)` returns `None (0s)` for a last `tool_use` block that has no `name`, as the old code prints it; one small case in `skills/tdd/scripts/tests/py/unit/test_leaf_signs.py` ⟦replacement⟧ ⟦added⟧ ⟦criterion 2⟧ | 1 | 0/5 | nothing-left | skipped | 0 | 13 | 0.06 |
| `leaf_signs.open_tool_call(text, head_of)` returns None when a `tool_result` block of the log answers the last call's id, even with an earlier call left unanswered; one small case ⟦replacement⟧ ⟦criterion 1⟧ | 1 | 0/5 | nothing-left | skipped | 0 | 19 | 0.07 |
| `leaf_signs.open_tool_call(text, head_of)` still returns a last `tool_use` block with no `id` when only a block of another type, such as a `text` block, follows it, since only a `tool_result` block answers a call; one small case in `skills/tdd/scripts/tests/py/unit/test_leaf_signs.py` ⟦replacement⟧ ⟦added⟧ ⟦criterion 2⟧ | 1 | 0/5 | nothing-left | skipped | 0 | 12 | 0.05 |
| `leaf_signs.open_tool_call(text, head_of)` returns None for a log whose only `tool_use` block stands in the `message` of a `tool_progress` record, which it does not read for calls, as the old code does not; one small case in `skills/tdd/scripts/tests/py/unit/test_leaf_signs.py` ⟦replacement⟧ ⟦added⟧ ⟦criterion 2⟧ | 1 | 0/5 | nothing-left | skipped | 0 | 21 | 0.08 |
| `leaf_signs.open_tool_call(text, head_of)` raises `TypeError` for a log with a `tool_result` block whose `tool_use_id` is a list, the odd behaviour of the old code kept; one small case in `skills/tdd/scripts/tests/py/unit/test_leaf_signs.py` ⟦replacement⟧ ⟦added⟧ ⟦criterion 2⟧ | 1 | 0/5 | nothing-left | skipped | 0 | 9 | 0.05 |
| `leaf_signs.open_tool_call(text, head_of)` puts `: ` and `head_of(command)` after the name of a call whose input holds a text `command`, as in `Bash: make test (0s)`; one small case ⟦replacement⟧ ⟦criterion 1⟧ | 1 | 0/5 | nothing-left | skipped | 0 | 10 | 0.05 |
| `leaf_signs.open_tool_call(text, head_of)` gives the name alone, never calling `head_of`, for a call whose `command` is not text or whose `input` is not an object; one small parametrized case ⟦replacement⟧ ⟦criterion 1⟧ | 1 | 0/5 | nothing-left | skipped | 0 | 12 | 0.05 |
| `leaf_signs.open_tool_call(text, head_of)` gives as its seconds the `elapsed_time_seconds` of the last `tool_progress` record whose `parent_tool_use_id` is the call's id, `0` when that record holds none; one small parametrized case, a progress record of another call among its logs ⟦replacement⟧ ⟦criterion 1⟧ | 1 | 0/5 | nothing-left | skipped | 0 | 18 | 0.08 |
| `leaf_signs.open_tool_call(text, head_of)` returns `<name> (0s)`, raising nothing, for a last `tool_use` block that has no `input` key at all, as the old code does; one small case in `skills/tdd/scripts/tests/py/unit/test_leaf_signs.py` ⟦replacement⟧ ⟦added⟧ ⟦criterion 2⟧ | 1 | 0/5 | nothing-left | skipped | 0 | 19 | 0.09 |
| `leaf_signs.open_tool_call(text, head_of)` raises `TypeError` for a log with a `tool_progress` record whose `parent_tool_use_id` is a list or an object, the odd behaviour of the old code kept; one small parametrized case in `skills/tdd/scripts/tests/py/unit/test_leaf_signs.py` ⟦replacement⟧ ⟦added⟧ ⟦criterion 2⟧ | 1 | 0/5 | nothing-left | skipped | 0 | 14 | 0.07 |
| `leaf_signs.lock_waited(marker)` is True for a lock-wait marker file whose first line is the pid of a living process, spaces and tabs around it ignored, and whose second line is that process's start time as `pid_file.same_start` compares it; one small parametrized case, no real process ⟦replacement⟧ ⟦criterion 1⟧ | 1 | 0/5 | nothing-left | skipped | 0 | 11 | 0.06 |
| `leaf_signs.lock_waited(marker)` is False, raising nothing, for a marker naming a living pid whose second line is another start time, is missing, is blank or is not UTF-8; one small parametrized case ⟦replacement⟧ ⟦criterion 1⟧ | 1 | 0/5 | nothing-left | skipped | 0 | 14 | 0.07 |
| `leaf_signs.lock_waited(marker)` is False, raising nothing, when `kill 0` finds no process of that pid or the pid is too large for it (`OverflowError`), though the start time would match; one small parametrized case ⟦replacement⟧ ⟦criterion 1⟧ | 1 | 0/5 | nothing-left | skipped | 0 | 15 | 0.08 |
| `leaf_signs.lock_waited(marker)` is True for a marker whose pid answers `kill 0` with `PermissionError` and whose start time matches; one small case ⟦replacement⟧ ⟦criterion 1⟧ | 1 | 0/5 | nothing-left | skipped | 0 | 22 | 0.08 |
| `leaf_signs.lock_waited(marker)` is False for a marker with text whose first line is no whole number in ASCII digits of at least 1, though the start time would match: one small parametrized case over a word, `0`, `-1`, a number followed by a carriage return and an empty first line ⟦replacement⟧ ⟦criterion 1⟧ | 1 | 0/5 | nothing-left | skipped | 0 | 21 | 0.12 |
| `leaf_signs.lock_waited(marker)` is True for a marker file that is empty or holds only whitespace, as an older leg writes it; one small parametrized case ⟦replacement⟧ ⟦criterion 1⟧ | 1 | 0/5 | nothing-left | skipped | 0 | 11 | 0.06 |
| `leaf_signs.lock_waited(marker)` is False for a marker that cannot be read, a missing file or a directory; one small parametrized case ⟦replacement⟧ ⟦criterion 1⟧ | 1 | 0/5 | nothing-left | skipped | 0 | 10 | 0.08 |
| `leaf_signs.lock_waited(marker)` is True, as the old code is, for a marker naming a living pid and its start time when spaces or tabs stand around that start time, or when more lines or blank lines follow it; one small parametrized case in `skills/tdd/scripts/tests/py/unit/test_leaf_signs.py` ⟦replacement⟧ ⟦added⟧ ⟦criterion 2⟧ | 1 | 0/5 | nothing-left | skipped | 0 | 15 | 0.07 |
| `leaf_signs.lock_waited(marker)` is True, as the old code is, for a marker naming a living pid and its start time when a line after that start time is not UTF-8; one small case in `skills/tdd/scripts/tests/py/unit/test_leaf_signs.py` ⟦replacement⟧ ⟦added⟧ ⟦criterion 2⟧ | 1 | 0/5 | nothing-left | skipped | 0 | 25 | 0.12 |
| `leaf_signs.lock_waited(marker)` takes as the start time all of the marker between its first and its second `\n`, as the old code does, a carriage return or a form feed ending no line: for a living pid, a second line of the start time, a carriage return and more text is False, and one of a carriage return and then the start time is True; one small parametrized case, each of the two also with a form feed, in `skills/tdd/scripts/tests/py/unit/test_leaf_signs.py` ⟦replacement⟧ ⟦added⟧ ⟦criterion 2⟧ | 1 | 0/5 | nothing-left | skipped | 0 | 15 | 0.09 |
| `leaf_signs.lock_waited(marker)` raises `ValueError` for a marker whose first line is a pid of more digits than `int()` takes, such as 5000 nines, the odd behaviour of the old code kept; one small case in `skills/tdd/scripts/tests/py/unit/test_leaf_signs.py` ⟦replacement⟧ ⟦added⟧ ⟦criterion 2⟧ | 1 | 0/5 | nothing-left | skipped | 0 | 13 | 0.10 |
| `leaf_signs.tool_idleness(seen, now, cpu, lines, window)`, `seen` being the pair (awake second the idle time counts from, CPU seconds last read), returns `seen` unchanged and `no descendant CPU for <n>s (VERI_TOOL_IDLE window <window>s)` once the CPU has not changed and no line came for `window` seconds or more; one small parametrized case, at the window exactly and past it ⟦replacement⟧ ⟦criterion 1⟧ | 1 | 0/5 | nothing-left | skipped | 0 | 20 | 0.11 |
| `leaf_signs.tool_idleness(seen, now, cpu, lines, window)` returns `seen` unchanged and an empty reason one second short of the window; one small case ⟦replacement⟧ ⟦criterion 1⟧ | 1 | 0/5 | nothing-left | skipped | 0 | 26 | 0.14 |
| `leaf_signs.tool_idleness(seen, now, cpu, lines, window)` past the window returns `(now, cpu)` and an empty reason when the CPU reading changed or could not be made (`cpu` None, the last one None too); one small parametrized case ⟦replacement⟧ ⟦criterion 1⟧ | 1 | 0/5 | nothing-left | skipped | 0 | 19 | 0.10 |
| `leaf_signs.tool_idleness(seen, now, cpu, lines, window)` past the window returns `(now, cpu)` and an empty reason when `lines`, the new log lines (bytes) its caller has already taken the heartbeats out of, holds one with text; one small case ⟦replacement⟧ ⟦criterion 1⟧ | 1 | 0/5 | nothing-left | skipped | 0 | 18 | 0.09 |
| `leaf_signs.tool_idleness(seen, now, cpu, lines, window)` past the window still returns `seen` unchanged and the reason when every line of `lines` is blank, one of only spaces included; one small case ⟦replacement⟧ ⟦criterion 1⟧ | 1 | 0/5 | nothing-left | skipped | 0 | 19 | 0.09 |
| `leaf_signs.leaf_end(leaf, rcfile)` returns `("success", "", "0")` when the exit-code file holds `0` and a newline, whatever the leaf's own state; one small case ⟦replacement⟧ ⟦criterion 1⟧ | 1 | 0/5 | nothing-left | skipped | 0 | 19 | 0.11 |
| `leaf_signs.leaf_end(leaf, rcfile)` returns `("failure", "", <text>)` for an exit-code file holding any other text, only its trailing newlines taken off: one small parametrized case over `3` and a newline, ` 0 ` with its spaces kept, `0` with a trailing space, and an empty file ⟦replacement⟧ ⟦criterion 1⟧ | 1 | 0/5 | nothing-left | skipped | 0 | 18 | 0.11 |
| `leaf_signs.leaf_end(leaf, rcfile)` returns `("killed-external", "killed-external", "0")` when the leaf has ended and there is no exit-code file; one small case ⟦replacement⟧ ⟦criterion 1⟧ | 1 | 0/5 | nothing-left | skipped | 0 | 19 | 0.11 |
| `leaf_signs.leaf_end(leaf, rcfile)` returns None while the leaf runs with no exit-code file, and when that file appears only while the leaf is being polled, so that the next turn reads it; one small parametrized case ⟦replacement⟧ ⟦criterion 1⟧ | 1 | 0/5 | nothing-left | skipped | 0 | 17 | 0.11 |
| build again what verify-branch rejected: UNPINNED: `open_tool_call` splits the log with `splitlines()`, so a raw U+2028 inside a JSON string splits the record (splitting on `\n` only survives) ⟦replacement⟧ ⟦branch-repair⟧ ⟦criterion 1⟧ | 1 | 0/5 | nothing-left | skipped | 0 | 14 | 0.08 |
| build again what verify-branch rejected: UNPINNED: `open_tool_call` prints a non-numeric or fractional `elapsed_time_seconds` as is (wrapping it in `int()` survives) ⟦replacement⟧ ⟦branch-repair⟧ ⟦criterion 1⟧ | 1 | 0/5 | nothing-left | skipped | 0 | 13 | 0.08 |
| build again what verify-branch rejected: UNPINNED: `open_tool_call` treats a `tool_result` with no `tool_use_id` as answering a last call with no `id` (changing this survives) ⟦replacement⟧ ⟦branch-repair⟧ ⟦criterion 1⟧ | 1 | 0/5 | nothing-left | skipped | 0 | 10 | 0.07 |
| build again what verify-branch rejected: UNPINNED: `open_tool_call` lets a `RecursionError` from a very deeply nested log line propagate, as the old code did (a minor edge; catching it survives) ⟦replacement⟧ ⟦branch-repair⟧ ⟦criterion 1⟧ | 1 | 0/5 | nothing-left | skipped | 0 | 15 | 0.08 |
| build again what verify-branch rejected: UNPINNED: `leaf_end` reads the exit-code file with universal newlines, so `0` followed by CRLF or a bare CR is success (`newline=""` survives) ⟦replacement⟧ ⟦branch-repair⟧ ⟦criterion 1⟧ | 1 | 0/5 | nothing-left | skipped | 0 | 16 | 0.09 |
| build again what verify-branch rejected: UNPINNED: `leaf_end` raises `UnicodeDecodeError` for an exit-code file that is not UTF-8 (`errors="replace"` survives) ⟦replacement⟧ ⟦branch-repair⟧ ⟦criterion 1⟧ | 1 | 0/5 | nothing-left | skipped | 0 | 16 | 0.08 |
| build again what verify-branch rejected: UNPINNED: `lock_waited` counts a marker as blank only on ASCII whitespace, so one holding only a non-ASCII space is not waiting (`text.strip()` survives) ⟦replacement⟧ ⟦branch-repair⟧ ⟦criterion 1⟧ | 1 | 0/5 | nothing-left | skipped | 0 | 16 | 0.09 |
| build again what verify-branch rejected: UNPINNED: `lock_waited` accepts only ASCII digits as a pid (`\d+` survives) ⟦replacement⟧ ⟦branch-repair⟧ ⟦criterion 1⟧ | 1 | 0/5 | nothing-left | skipped | 0 | 17 | 0.11 |
| build again what verify-branch rejected: UNPINNED: `lock_waited` strips non-ASCII whitespace around the start time, as the old decode-then-strip did (stripping ASCII only survives) ⟦replacement⟧ ⟦branch-repair⟧ ⟦criterion 1⟧ | 1 | 0/5 | nothing-left | skipped | 0 | 12 | 0.07 |
| build again what verify-branch rejected: UNPINNED: `open_tool_call` labels a call whose `command` is the empty string as `<name>: ` (requiring a non-empty command survives) ⟦replacement⟧ ⟦branch-repair⟧ ⟦criterion 1⟧ | 1 | 0/5 | nothing-left | skipped | 0 | 10 | 0.07 |
| build again what verify-branch rejected: UNPINNED: `open_tool_call` gives a last call with no `id` the elapsed seconds of a `tool_progress` record with no `parent_tool_use_id` (skipping such records survives) ⟦replacement⟧ ⟦branch-repair⟧ ⟦criterion 1⟧ | 1 | 0/5 | nothing-left | skipped | 0 | 12 | 0.08 |
| build again what verify-branch rejected: UNPINNED: `open_tool_call` counts a `tool_result` that stands before its `tool_use` in the log as answering it (discarding earlier results when the call appears survives) ⟦replacement⟧ ⟦branch-repair⟧ ⟦criterion 1⟧ | 1 | 0/5 | nothing-left | skipped | 0 | 22 | 0.12 |
| build again what verify-branch rejected: UNPINNED: `Clocks.stuck_reason` passes the non-heartbeat lines lazily, so `heartbeat_line` is not run on lines after the first one with text (building a list instead survives; it shows only as a `RecursionError` on a very deeply nested later line) ⟦replacement⟧ ⟦branch-repair⟧ ⟦criterion 1⟧ | 1 | 0/5 | nothing-left | skipped | 0 | 18 | 0.12 |
| build again what verify-branch rejected: UNPINNED: the new log lines are run through `heartbeat_line` before the CPU reading is judged, so a very deeply nested line raises `RecursionError` even when the CPU reading is `None` or changed, as the old `Clocks.idle_tool` did (the branch's case requires the opposite). ⟦replacement⟧ ⟦branch-repair⟧ ⟦criterion 2⟧ | 1 | 0/5 | nothing-left | skipped | 0 | 20 | 0.13 |

#### Structural pass

Stopped: nothing-structural

#### Refactor totals

| step | passes | transforms | landed nothing | stopped |
| --- | ---: | ---: | ---: | --- |
| A new module `skills/tdd/scripts/veri/leaf_signs.py`, written from scratch beside the old code, has a function `poll_interval()` that returns the text `VERI_POLL` is set to exactly as it is, a value that is no number included; one small case in the new file `skills/tdd/scripts/tests/py/unit/test_leaf_signs.py`; the module is listed in `skills/tdd/scripts/veri/README.md` in the same step, in the bullets of its group and with no `## leaf_signs` section yet, since no two modules import it ⟦replacement⟧ ⟦criterion 1⟧ | 1 | 0 | 1 | nothing-left 1 |
| `leaf_signs.poll_interval()` returns `1` when `VERI_POLL` is unset or empty; one small parametrized case in `skills/tdd/scripts/tests/py/unit/test_leaf_signs.py` ⟦replacement⟧ ⟦criterion 1⟧ | 1 | 0 | 1 | nothing-left 1 |
| `leaf_signs.open_tool_call(text, head_of)` returns the last `tool_use` block of a stream log as `<name> (0s)` when the block has no command and the log no progress record: one small case in `skills/tdd/scripts/tests/py/unit/test_leaf_signs.py` over a log of two calls; `head_of` is the function that shortens a command, handed in by the caller because `leaf_watch.command_head` stays where it is ⟦replacement⟧ ⟦criterion 1⟧ | 1 | 0 | 1 | nothing-left 1 |
| `leaf_signs.open_tool_call(text, head_of)` returns None for a log with no `tool_use` block, raising for none of its lines: one small parametrized case over an empty log, a line that is not JSON, a JSON array, a record whose `message` is not an object, one whose `content` is not a list and one whose block is not an object ⟦replacement⟧ ⟦criterion 1⟧ | 1 | 0 | 1 | nothing-left 1 |
| `leaf_signs.open_tool_call(text, head_of)` still finds the last `tool_use` block when a block that is not an object, or one with no `type`, stands before it in the same `content` list, as in `[5, {"type": "tool_use", …}]`; one small parametrized case in `skills/tdd/scripts/tests/py/unit/test_leaf_signs.py` ⟦replacement⟧ ⟦added⟧ ⟦criterion 2⟧ | 1 | 0 | 1 | nothing-left 1 |
| `leaf_signs.open_tool_call(text, head_of)` returns `None (0s)` for a last `tool_use` block that has no `name`, as the old code prints it; one small case in `skills/tdd/scripts/tests/py/unit/test_leaf_signs.py` ⟦replacement⟧ ⟦added⟧ ⟦criterion 2⟧ | 1 | 0 | 1 | nothing-left 1 |
| `leaf_signs.open_tool_call(text, head_of)` returns None when a `tool_result` block of the log answers the last call's id, even with an earlier call left unanswered; one small case ⟦replacement⟧ ⟦criterion 1⟧ | 1 | 0 | 1 | nothing-left 1 |
| `leaf_signs.open_tool_call(text, head_of)` still returns a last `tool_use` block with no `id` when only a block of another type, such as a `text` block, follows it, since only a `tool_result` block answers a call; one small case in `skills/tdd/scripts/tests/py/unit/test_leaf_signs.py` ⟦replacement⟧ ⟦added⟧ ⟦criterion 2⟧ | 1 | 0 | 1 | nothing-left 1 |
| `leaf_signs.open_tool_call(text, head_of)` returns None for a log whose only `tool_use` block stands in the `message` of a `tool_progress` record, which it does not read for calls, as the old code does not; one small case in `skills/tdd/scripts/tests/py/unit/test_leaf_signs.py` ⟦replacement⟧ ⟦added⟧ ⟦criterion 2⟧ | 1 | 0 | 1 | nothing-left 1 |
| `leaf_signs.open_tool_call(text, head_of)` raises `TypeError` for a log with a `tool_result` block whose `tool_use_id` is a list, the odd behaviour of the old code kept; one small case in `skills/tdd/scripts/tests/py/unit/test_leaf_signs.py` ⟦replacement⟧ ⟦added⟧ ⟦criterion 2⟧ | 1 | 0 | 1 | nothing-left 1 |
| `leaf_signs.open_tool_call(text, head_of)` puts `: ` and `head_of(command)` after the name of a call whose input holds a text `command`, as in `Bash: make test (0s)`; one small case ⟦replacement⟧ ⟦criterion 1⟧ | 1 | 0 | 1 | nothing-left 1 |
| `leaf_signs.open_tool_call(text, head_of)` gives the name alone, never calling `head_of`, for a call whose `command` is not text or whose `input` is not an object; one small parametrized case ⟦replacement⟧ ⟦criterion 1⟧ | 1 | 0 | 1 | nothing-left 1 |
| `leaf_signs.open_tool_call(text, head_of)` gives as its seconds the `elapsed_time_seconds` of the last `tool_progress` record whose `parent_tool_use_id` is the call's id, `0` when that record holds none; one small parametrized case, a progress record of another call among its logs ⟦replacement⟧ ⟦criterion 1⟧ | 1 | 0 | 1 | nothing-left 1 |
| `leaf_signs.open_tool_call(text, head_of)` returns `<name> (0s)`, raising nothing, for a last `tool_use` block that has no `input` key at all, as the old code does; one small case in `skills/tdd/scripts/tests/py/unit/test_leaf_signs.py` ⟦replacement⟧ ⟦added⟧ ⟦criterion 2⟧ | 1 | 0 | 1 | nothing-left 1 |
| `leaf_signs.open_tool_call(text, head_of)` raises `TypeError` for a log with a `tool_progress` record whose `parent_tool_use_id` is a list or an object, the odd behaviour of the old code kept; one small parametrized case in `skills/tdd/scripts/tests/py/unit/test_leaf_signs.py` ⟦replacement⟧ ⟦added⟧ ⟦criterion 2⟧ | 1 | 0 | 1 | nothing-left 1 |
| `leaf_signs.lock_waited(marker)` is True for a lock-wait marker file whose first line is the pid of a living process, spaces and tabs around it ignored, and whose second line is that process's start time as `pid_file.same_start` compares it; one small parametrized case, no real process ⟦replacement⟧ ⟦criterion 1⟧ | 1 | 0 | 1 | nothing-left 1 |
| `leaf_signs.lock_waited(marker)` is False, raising nothing, for a marker naming a living pid whose second line is another start time, is missing, is blank or is not UTF-8; one small parametrized case ⟦replacement⟧ ⟦criterion 1⟧ | 1 | 0 | 1 | nothing-left 1 |
| `leaf_signs.lock_waited(marker)` is False, raising nothing, when `kill 0` finds no process of that pid or the pid is too large for it (`OverflowError`), though the start time would match; one small parametrized case ⟦replacement⟧ ⟦criterion 1⟧ | 1 | 0 | 1 | nothing-left 1 |
| `leaf_signs.lock_waited(marker)` is True for a marker whose pid answers `kill 0` with `PermissionError` and whose start time matches; one small case ⟦replacement⟧ ⟦criterion 1⟧ | 1 | 0 | 1 | nothing-left 1 |
| `leaf_signs.lock_waited(marker)` is False for a marker with text whose first line is no whole number in ASCII digits of at least 1, though the start time would match: one small parametrized case over a word, `0`, `-1`, a number followed by a carriage return and an empty first line ⟦replacement⟧ ⟦criterion 1⟧ | 1 | 0 | 1 | nothing-left 1 |
| `leaf_signs.lock_waited(marker)` is True for a marker file that is empty or holds only whitespace, as an older leg writes it; one small parametrized case ⟦replacement⟧ ⟦criterion 1⟧ | 1 | 0 | 1 | nothing-left 1 |
| `leaf_signs.lock_waited(marker)` is False for a marker that cannot be read, a missing file or a directory; one small parametrized case ⟦replacement⟧ ⟦criterion 1⟧ | 1 | 0 | 1 | nothing-left 1 |
| `leaf_signs.lock_waited(marker)` is True, as the old code is, for a marker naming a living pid and its start time when spaces or tabs stand around that start time, or when more lines or blank lines follow it; one small parametrized case in `skills/tdd/scripts/tests/py/unit/test_leaf_signs.py` ⟦replacement⟧ ⟦added⟧ ⟦criterion 2⟧ | 1 | 0 | 1 | nothing-left 1 |
| `leaf_signs.lock_waited(marker)` is True, as the old code is, for a marker naming a living pid and its start time when a line after that start time is not UTF-8; one small case in `skills/tdd/scripts/tests/py/unit/test_leaf_signs.py` ⟦replacement⟧ ⟦added⟧ ⟦criterion 2⟧ | 1 | 0 | 1 | nothing-left 1 |
| `leaf_signs.lock_waited(marker)` takes as the start time all of the marker between its first and its second `\n`, as the old code does, a carriage return or a form feed ending no line: for a living pid, a second line of the start time, a carriage return and more text is False, and one of a carriage return and then the start time is True; one small parametrized case, each of the two also with a form feed, in `skills/tdd/scripts/tests/py/unit/test_leaf_signs.py` ⟦replacement⟧ ⟦added⟧ ⟦criterion 2⟧ | 1 | 0 | 1 | nothing-left 1 |
| `leaf_signs.lock_waited(marker)` raises `ValueError` for a marker whose first line is a pid of more digits than `int()` takes, such as 5000 nines, the odd behaviour of the old code kept; one small case in `skills/tdd/scripts/tests/py/unit/test_leaf_signs.py` ⟦replacement⟧ ⟦added⟧ ⟦criterion 2⟧ | 1 | 0 | 1 | nothing-left 1 |
| `leaf_signs.tool_idleness(seen, now, cpu, lines, window)`, `seen` being the pair (awake second the idle time counts from, CPU seconds last read), returns `seen` unchanged and `no descendant CPU for <n>s (VERI_TOOL_IDLE window <window>s)` once the CPU has not changed and no line came for `window` seconds or more; one small parametrized case, at the window exactly and past it ⟦replacement⟧ ⟦criterion 1⟧ | 1 | 0 | 1 | nothing-left 1 |
| `leaf_signs.tool_idleness(seen, now, cpu, lines, window)` returns `seen` unchanged and an empty reason one second short of the window; one small case ⟦replacement⟧ ⟦criterion 1⟧ | 1 | 0 | 1 | nothing-left 1 |
| `leaf_signs.tool_idleness(seen, now, cpu, lines, window)` past the window returns `(now, cpu)` and an empty reason when the CPU reading changed or could not be made (`cpu` None, the last one None too); one small parametrized case ⟦replacement⟧ ⟦criterion 1⟧ | 1 | 0 | 1 | nothing-left 1 |
| `leaf_signs.tool_idleness(seen, now, cpu, lines, window)` past the window returns `(now, cpu)` and an empty reason when `lines`, the new log lines (bytes) its caller has already taken the heartbeats out of, holds one with text; one small case ⟦replacement⟧ ⟦criterion 1⟧ | 1 | 0 | 1 | nothing-left 1 |
| `leaf_signs.tool_idleness(seen, now, cpu, lines, window)` past the window still returns `seen` unchanged and the reason when every line of `lines` is blank, one of only spaces included; one small case ⟦replacement⟧ ⟦criterion 1⟧ | 1 | 0 | 1 | nothing-left 1 |
| `leaf_signs.leaf_end(leaf, rcfile)` returns `("success", "", "0")` when the exit-code file holds `0` and a newline, whatever the leaf's own state; one small case ⟦replacement⟧ ⟦criterion 1⟧ | 1 | 0 | 1 | nothing-left 1 |
| `leaf_signs.leaf_end(leaf, rcfile)` returns `("failure", "", <text>)` for an exit-code file holding any other text, only its trailing newlines taken off: one small parametrized case over `3` and a newline, ` 0 ` with its spaces kept, `0` with a trailing space, and an empty file ⟦replacement⟧ ⟦criterion 1⟧ | 1 | 0 | 1 | nothing-left 1 |
| `leaf_signs.leaf_end(leaf, rcfile)` returns `("killed-external", "killed-external", "0")` when the leaf has ended and there is no exit-code file; one small case ⟦replacement⟧ ⟦criterion 1⟧ | 1 | 0 | 1 | nothing-left 1 |
| `leaf_signs.leaf_end(leaf, rcfile)` returns None while the leaf runs with no exit-code file, and when that file appears only while the leaf is being polled, so that the next turn reads it; one small parametrized case ⟦replacement⟧ ⟦criterion 1⟧ | 1 | 0 | 1 | nothing-left 1 |
| build again what verify-branch rejected: UNPINNED: `open_tool_call` splits the log with `splitlines()`, so a raw U+2028 inside a JSON string splits the record (splitting on `\n` only survives) ⟦replacement⟧ ⟦branch-repair⟧ ⟦criterion 1⟧ | 1 | 0 | 1 | nothing-left 1 |
| build again what verify-branch rejected: UNPINNED: `open_tool_call` prints a non-numeric or fractional `elapsed_time_seconds` as is (wrapping it in `int()` survives) ⟦replacement⟧ ⟦branch-repair⟧ ⟦criterion 1⟧ | 1 | 0 | 1 | nothing-left 1 |
| build again what verify-branch rejected: UNPINNED: `open_tool_call` treats a `tool_result` with no `tool_use_id` as answering a last call with no `id` (changing this survives) ⟦replacement⟧ ⟦branch-repair⟧ ⟦criterion 1⟧ | 1 | 0 | 1 | nothing-left 1 |
| build again what verify-branch rejected: UNPINNED: `open_tool_call` lets a `RecursionError` from a very deeply nested log line propagate, as the old code did (a minor edge; catching it survives) ⟦replacement⟧ ⟦branch-repair⟧ ⟦criterion 1⟧ | 1 | 0 | 1 | nothing-left 1 |
| build again what verify-branch rejected: UNPINNED: `leaf_end` reads the exit-code file with universal newlines, so `0` followed by CRLF or a bare CR is success (`newline=""` survives) ⟦replacement⟧ ⟦branch-repair⟧ ⟦criterion 1⟧ | 1 | 0 | 1 | nothing-left 1 |
| build again what verify-branch rejected: UNPINNED: `leaf_end` raises `UnicodeDecodeError` for an exit-code file that is not UTF-8 (`errors="replace"` survives) ⟦replacement⟧ ⟦branch-repair⟧ ⟦criterion 1⟧ | 1 | 0 | 1 | nothing-left 1 |
| build again what verify-branch rejected: UNPINNED: `lock_waited` counts a marker as blank only on ASCII whitespace, so one holding only a non-ASCII space is not waiting (`text.strip()` survives) ⟦replacement⟧ ⟦branch-repair⟧ ⟦criterion 1⟧ | 1 | 0 | 1 | nothing-left 1 |
| build again what verify-branch rejected: UNPINNED: `lock_waited` accepts only ASCII digits as a pid (`\d+` survives) ⟦replacement⟧ ⟦branch-repair⟧ ⟦criterion 1⟧ | 1 | 0 | 1 | nothing-left 1 |
| build again what verify-branch rejected: UNPINNED: `lock_waited` strips non-ASCII whitespace around the start time, as the old decode-then-strip did (stripping ASCII only survives) ⟦replacement⟧ ⟦branch-repair⟧ ⟦criterion 1⟧ | 1 | 0 | 1 | nothing-left 1 |
| build again what verify-branch rejected: UNPINNED: `open_tool_call` labels a call whose `command` is the empty string as `<name>: ` (requiring a non-empty command survives) ⟦replacement⟧ ⟦branch-repair⟧ ⟦criterion 1⟧ | 1 | 0 | 1 | nothing-left 1 |
| build again what verify-branch rejected: UNPINNED: `open_tool_call` gives a last call with no `id` the elapsed seconds of a `tool_progress` record with no `parent_tool_use_id` (skipping such records survives) ⟦replacement⟧ ⟦branch-repair⟧ ⟦criterion 1⟧ | 1 | 0 | 1 | nothing-left 1 |
| build again what verify-branch rejected: UNPINNED: `open_tool_call` counts a `tool_result` that stands before its `tool_use` in the log as answering it (discarding earlier results when the call appears survives) ⟦replacement⟧ ⟦branch-repair⟧ ⟦criterion 1⟧ | 1 | 0 | 1 | nothing-left 1 |
| build again what verify-branch rejected: UNPINNED: `Clocks.stuck_reason` passes the non-heartbeat lines lazily, so `heartbeat_line` is not run on lines after the first one with text (building a list instead survives; it shows only as a `RecursionError` on a very deeply nested later line) ⟦replacement⟧ ⟦branch-repair⟧ ⟦criterion 1⟧ | 1 | 0 | 1 | nothing-left 1 |
| build again what verify-branch rejected: UNPINNED: the new log lines are run through `heartbeat_line` before the CPU reading is judged, so a very deeply nested line raises `RecursionError` even when the CPU reading is `None` or changed, as the old `Clocks.idle_tool` did (the branch's case requires the opposite). ⟦replacement⟧ ⟦branch-repair⟧ ⟦criterion 2⟧ | 1 | 0 | 1 | nothing-left 1 |
| issue | 50 | ? | ? | nothing-left 49, nothing-structural 1 |

#### Test-command seconds, by tier

| tier | run 1 s | run 2 s | run 3 s | run 4 s | run 5 s | run 6 s | run 7 s | run 8 s | run 9 s | run 10 s | run 11 s | run 12 s | run 13 s | run 14 s | run 15 s | run 16 s | run 17 s | run 18 s | run 19 s | run 20 s | run 21 s | run 22 s | run 23 s | run 24 s | run 25 s | run 26 s | run 27 s | run 28 s | run 29 s | run 30 s | run 31 s | run 32 s | run 33 s | run 34 s | run 35 s | run 36 s | run 37 s | run 38 s | run 39 s | run 40 s | run 41 s | run 42 s | run 43 s | run 44 s | run 45 s | run 46 s | run 47 s | run 48 s | run 49 s | run 50 s | run 51 s | run 52 s | run 53 s | run 54 s | run 55 s | run 56 s | run 57 s | run 58 s | run 59 s | run 60 s | run 61 s | run 62 s | run 63 s | run 64 s | run 65 s | run 66 s | run 67 s | run 68 s | run 69 s | run 70 s | run 71 s | run 72 s | run 73 s | run 74 s | run 75 s | run 76 s | run 77 s | run 78 s | run 79 s | run 80 s | run 81 s | run 82 s | run 83 s | run 84 s | run 85 s | run 86 s | run 87 s | run 88 s | run 89 s | run 90 s | run 91 s | run 92 s | run 93 s | run 94 s | run 95 s | run 96 s | run 97 s | run 98 s | run 99 s | run 100 s | run 101 s | run 102 s | run 103 s | run 104 s | run 105 s | run 106 s | run 107 s | run 108 s | run 109 s | run 110 s | run 111 s | run 112 s | run 113 s | run 114 s | run 115 s | run 116 s | run 117 s | run 118 s | run 119 s | run 120 s | run 121 s | run 122 s | run 123 s | run 124 s | run 125 s | run 126 s | run 127 s | run 128 s | run 129 s | run 130 s | run 131 s | run 132 s | run 133 s | run 134 s | run 135 s | run 136 s | run 137 s | run 138 s | run 139 s | run 140 s | run 141 s | run 142 s | run 143 s | run 144 s | run 145 s | run 146 s | run 147 s | run 148 s | run 149 s | run 150 s | run 151 s | run 152 s | run 153 s | run 154 s | run 155 s | run 156 s | run 157 s | run 158 s | run 159 s | run 160 s | run 161 s | run 162 s | run 163 s | run 164 s | run 165 s | run 166 s | run 167 s | run 168 s | run 169 s | run 170 s | run 171 s | run 172 s | run 173 s | run 174 s | run 175 s | run 176 s | run 177 s | run 178 s | run 179 s | run 180 s | run 181 s | run 182 s | run 183 s | run 184 s | run 185 s | run 186 s | run 187 s | run 188 s | run 189 s | run 190 s | run 191 s | run 192 s | run 193 s | run 194 s | run 195 s | run 196 s | run 197 s | run 198 s | run 199 s | run 200 s | run 201 s | run 202 s | run 203 s | run 204 s | run 205 s | run 206 s | run 207 s | run 208 s | run 209 s | run 210 s | run 211 s | run 212 s | run 213 s | run 214 s | run 215 s | run 216 s | run 217 s | run 218 s | run 219 s | run 220 s | run 221 s | run 222 s | run 223 s | run 224 s | run 225 s | run 226 s | run 227 s | run 228 s | run 229 s | run 230 s | run 231 s | run 232 s | run 233 s | run 234 s | run 235 s | run 236 s | run 237 s | run 238 s | run 239 s | run 240 s | run 241 s | run 242 s | run 243 s | run 244 s | run 245 s | run 246 s | run 247 s | run 248 s | run 249 s | run 250 s | run 251 s | run 252 s | run 253 s | run 254 s | run 255 s | run 256 s | run 257 s | run 258 s | run 259 s | run 260 s | run 261 s | run 262 s | run 263 s | run 264 s | run 265 s | run 266 s | run 267 s | run 268 s | run 269 s | run 270 s | run 271 s | run 272 s | run 273 s | run 274 s | run 275 s | run 276 s | run 277 s | run 278 s | run 279 s | run 280 s | run 281 s | run 282 s | run 283 s | run 284 s | run 285 s | run 286 s | run 287 s | run 288 s | run 289 s | run 290 s | run 291 s | run 292 s | run 293 s | run 294 s | run 295 s | run 296 s | run 297 s | run 298 s | run 299 s | run 300 s | run 301 s | run 302 s | run 303 s | run 304 s | run 305 s | run 306 s | run 307 s | run 308 s | run 309 s | run 310 s | run 311 s | run 312 s | run 313 s | run 314 s | run 315 s | run 316 s | run 317 s | run 318 s | run 319 s | run 320 s | run 321 s | run 322 s | run 323 s | run 324 s | run 325 s | run 326 s | run 327 s | run 328 s | run 329 s | run 330 s | run 331 s |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| changed | 11 | 10 | 11 | 10 | 12 | 11 | 11 | 12 | 12 | 11 | 10 | 9 | 15 | 14 | 0 | 11 | 10 | 14 | 18 | 0 | 9 | 10 | 14 | 14 | 0 | 10 | 9 | 15 | 12 | 8 | 10 | 12 | 11 | 0 | 10 | 12 | 12 | 13 | 9 | 10 | 13 | 12 | 0 | 11 | 9 | 12 | 9 | 0 | 10 | 9 | 9 | 8 | 0 | 2 | 9 | 9 | 8 | 11 | 0 | 10 | 9 | 9 | 9 | 0 | 8 | 10 | 13 | 12 | 0 | 8 | 9 | 11 | 12 | 0 | 11 | 10 | 10 | 11 | 0 | 8 | 9 | 9 | 10 | 11 | 9 | 8 | 9 | 10 | 0 | 9 | 8 | 8 | 9 | 0 | 5 | 12 | 2 | 8 | 9 | 8 | 8 | 0 | 8 | 9 | 11 | 14 | 0 | 13 | 12 | 12 | 14 | 0 | 15 | 11 | 12 | 11 | 11 | 9 | 8 | 9 | 9 | 0 | 10 | 9 | 12 | 9 | 0 | 8 | 9 | 10 | 8 | 0 | 8 | 9 | 10 | 11 | 0 | 9 | 9 | 10 | 10 | 0 | 9 | 9 | 10 | 11 | 0 | 9 | 9 | 9 | 9 | 0 | 8 | 10 | 12 | 12 | 0 | 10 | 10 | 9 | 10 | 0 | 9 | 10 | 9 | 12 | 0 | 9 | 10 | 10 | 12 | 11 | 9 | 9 | 9 | 10 | 10 | 0 | 10 | 9 | 10 | 9 | 0 | 10 | 9 | 10 | 10 | 0 | 9 | 10 | 11 | 12 | 0 | 10 | 11 | 9 | 9 | 0 | 131 | 131 | 75 | 131 | 130 | 133 | 10 | 128 | 8 | 145 | 8 | 134 | 7 | 125 | 126 | 123 | 6 | 7 | 2 | 8 | 127 | 9 | 131 | 6 | 128 | 11 | 9 | 8 | 8 | 9 | 0 | 7 | 122 | 8 | 8 | 8 | 9 | 8 | 6 | 122 | 8 | 8 | 8 | 8 | 8 | 6 | 120 | 9 | 8 | 8 | 9 | 0 | 5 | 123 | 8 | 8 | 9 | 9 | 0 | 5 | 123 | 8 | 8 | 8 | 9 | 8 | 6 | 122 | 8 | 9 | 8 | 8 | 0 | 6 | 127 | 8 | 8 | 9 | 9 | 0 | 6 | 126 | 8 | 8 | 9 | 10 | 0 | 7 | 134 | 11 | 10 | 8 | 8 | 9 | 0 | 7 | 129 | 9 | 9 | 10 | 11 | 0 | 9 | 129 | 9 | 9 | 9 | 10 | 10 | 2 | 123 | 121 | 8 | 8 | 123 | 182 | 0 | 8 | 131 | 9 | 131 | 2 | 140 | 10 | 8 | 128 | 9 | 8 | 127 | 107 | 138 | 13 | 135 |
| target | 3 | 3 | 3 | 2 | 3 | 2 | 3 | 2 | 2 | 2 | 2 | 2 | 2 | 2 | 2 | 2 | 2 | 2 | 2 | 2 | 2 | 3 | 2 | 2 | 2 | 2 | 2 | 3 | 2 | 2 | 0 | 2 | 2 | 2 | 3 | 2 | 2 | 2 | 2 | 2 | 2 | 0 | 3 | 3 | 2 | 2 | 2 | 0 | 2 | 2 | 2 | 2 | 2 | 2 | 2 | 2 | 2 | 0 | 3 |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |
| fast | 87 | 81 | 78 | 79 | 79 | 76 | 73 | 92 | 0 | 75 | 80 | 0 | 75 | 82 | 0 | 76 | 75 | 78 | 78 | 0 | 83 | 85 | 81 | 90 | 0 | 79 | 78 | 72 | 73 | 68 | 0 | 73 | 75 | 0 | 70 | 73 | 0 | 75 | 92 | 0 | 81 | 85 | 0 | 73 | 79 | 0 | 68 | 73 | 0 | 73 | 74 | 0 | 58 | 64 | 0 | 68 | 59 | 62 | 70 | 0 | 73 | 92 | 0 | 89 | 96 | 0 | 89 | 89 | 0 | 71 | 79 | 0 | 73 | 86 | 0 | 69 | 69 | 0 | 71 | 83 | 0 | 70 | 75 | 0 | 73 | 76 | 0 | 65 | 74 | 0 | 70 | 90 | 0 | 74 | 80 | 0 | 70 | 83 | 0 | 76 | 81 | 0 | 73 | 92 | 0 | 70 | 78 | 0 | 72 | 77 | 0 | 74 | 87 | 0 | 71 | 80 | 0 | 77 | 87 | 82 | 67 | 62 | 75 | 67 | 58 | 70 | 67 | 68 | 66 | 66 | 64 | 62 | 65 | 63 | 60 | 68 | 0 | 65 | 61 | 59 | 67 | 0 | 61 | 63 | 63 | 64 | 0 | 59 | 59 | 63 | 71 | 0 | 61 | 60 | 62 | 65 | 0 | 62 | 63 | 61 | 64 | 0 | 62 | 59 | 63 | 65 | 0 | 65 | 62 | 66 | 74 | 0 | 62 | 64 | 63 | 74 | 0 | 75 | 72 | 69 | 71 | 0 | 71 | 72 | 74 | 77 | 0 | 66 | 68 | 73 | 72 | 0 | 71 | 73 | 66 | 73 | 0 | 71 | 68 | 75 | 72 | 77 | 82 | 88 | 80 | 75 | 75 | 59 | 0 | 82 | 87 |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |
| all | 71 | 535 | 77 | 491 |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |

#### Stages

| stage | runs | ok | failed | no answer | nothing | unended | wall s |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| preflight | 2 | 2 | 0 | 0 | 0 | 0 | 149 |
| baseline | 2 | 2 | 0 | 0 | 0 | 0 | 96 |
| plan | 1 | 1 | 0 | 0 | 0 | 0 | 238 |
| push | 141 | 141 | 0 | 0 | 0 | 0 | 299 |
| draft-pr | 1 | 1 | 0 | 0 | 0 | 0 | 2 |
| refactor-loop | 49 | 49 | 0 | 0 | 0 | 0 | 2978 |
| rebase | 26 | 4 | 4 | 14 | 4 | 0 | 181 |
| structural | 3 | 3 | 0 | 0 | 0 | 0 | 767 |
| branch-checks | 6 | 6 | 0 | 0 | 0 | 0 | 555 |

#### Total

| run | turns | input | output | cache read | cache creation | $ |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| total | 2140 | 3572 | 922054 | 50445685 | 9192917 | 52.96 (estimate) |

Not counted: the CI wait after readying and `pr-finish.sh`, which run after this report is committed.

Green rejects by route: none

#### Launch cost, by role

| role | model | leaves | first-turn cache creation | first-turn cache read | first-turn input |
| --- | --- | ---: | ---: | ---: | ---: |
| developer | claude-sonnet-5-6 | 200 | 1972377 | 1302761 | 400 |
| verifier | claude-sonnet-5-6 | 142 | 1343630 | 905981 | 284 |
| developer | claude-opus-5-6 | 5 | 69573 | 6145 | 10 |
