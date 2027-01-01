### 📊 Metrics — issue 6739

Wall time for the issue: 30422 s, summed over the run's launches, without the time between them.
Seconds the machine was not running inside that span: 2 s, excluded from it.
Steps done: 38 of 38 planned.
GitHub calls: 582; largest kinds: GET repos/{owner}/{repo}/issues/{n} 89, GET repos/{owner}/{repo}/issues/{n}/comments?per_page={v}&page={v} 71, GET repos/{owner}/{repo}/pulls?state={v}&per_page={v}&head={v}&page={v} 68
Outcome: the run landed — its draft PR is https://github.com/ztrange/veri/pull/6791.
Lane: ready-for-agent
Codebase health: commit=ec4a92be3a56a0f55b55c9fcfeb40aced504f9b0 cores=4 unit_tests=15844 total_tests=19086 unit_seconds=213 functions=4211 functions_tested=4013 code_files=613 code_lines=61652 test_files=838 test_lines=300771 code_files_over=4 test_files_over=73 build_bytes=20257867 dependencies=10 dependencies_direct=5 full_seconds=636 full_source=run
Bail: 1798787433 revise-exhausted
Rework: rejected=2.59 repairs=0.91 lost=1.59 conductor=2.49 total=46.22
Cost is every leaf of the run, and the conductor own spending.
Conductor own spending: $15.17 over 281 turns, in 7 sessions, on opus (estimate).
The Conductor own spending figure is estimated: the output tokens of a session without a result record are not yet known.
Conductor context: first turn 22147 tokens, largest 223801 tokens
Conductor context: first turn 22147 tokens, largest 204853 tokens
Conductor context: first turn 22147 tokens, largest 151752 tokens
Conductor context: first turn 22144 tokens, largest 187571 tokens
Conductor context: first turn 22144 tokens, largest 165817 tokens
Conductor context: first turn 22144 tokens, largest 142429 tokens
Conductor context: first turn 22144 tokens, largest 114714 tokens
The per-turn dollars are estimated: each turn's non-output usage priced, plus a share of the result record's remaining cost.

#### Conductor per turn

| turn | dollars | context |
| --- | ---: | ---: |
| 1 | $0.17 | 22147 |
| 2 | $0.12 | 31784 |
| 3 | $0.06 | 34534 |
| 4 | $0.06 | 37129 |
| 5 | $0.19 | 55910 |
| 6 | $0.17 | 72559 |
| 7 | $0.11 | 79529 |
| 8 | $0.23 | 103282 |
| 9 | $0.23 | 125171 |
| 10 | $0.34 | 160662 |
| 11 | $0.21 | 178536 |
| 12 | $0.16 | 189431 |
| 13 | $0.14 | 199082 |
| 14 | $0.09 | 200875 |
| 15 | $0.12 | 207401 |
| 16 | $0.16 | 217355 |
| 17 | $0.11 | 221474 |
| 18 | $0.08 | 222474 |
| 19 | $0.09 | 223801 |
| 20 | $0.02 | 22147 |
| 21 | $0.08 | 30151 |
| 22 | $0.05 | 33493 |
| 23 | $0.20 | 55265 |
| 24 | $0.08 | 62219 |
| 25 | $0.04 | 64330 |
| 26 | $0.08 | 69953 |
| 27 | $0.09 | 77966 |
| 28 | $0.05 | 80457 |
| 29 | $0.04 | 81914 |
| 30 | $0.07 | 86658 |
| 31 | $0.04 | 87727 |
| 32 | $0.04 | 88253 |
| 33 | $0.04 | 88869 |
| 34 | $0.04 | 90455 |
| 35 | $0.04 | 91197 |
| 36 | $0.04 | 91918 |
| 37 | $0.06 | 94691 |
| 38 | $0.20 | 116233 |
| 39 | $0.09 | 121963 |
| 40 | $0.07 | 125728 |
| 41 | $0.12 | 135691 |
| 42 | $0.10 | 142781 |
| 43 | $0.05 | 143549 |
| 44 | $0.12 | 153850 |
| 45 | $0.13 | 164069 |
| 46 | $0.12 | 172719 |
| 47 | $0.09 | 177704 |
| 48 | $0.07 | 179895 |
| 49 | $0.12 | 189278 |
| 50 | $0.09 | 194252 |
| 51 | $0.07 | 195130 |
| 52 | $0.06 | 195842 |
| 53 | $0.07 | 198336 |
| 54 | $0.07 | 200115 |
| 55 | $0.08 | 203130 |
| 56 | $0.07 | 204853 |
| 57 | $0.15 | 22147 |
| 58 | $0.05 | 27303 |
| 59 | $0.03 | 28476 |
| 60 | $0.02 | 29237 |
| 61 | $0.16 | 47259 |
| 62 | $0.02 | 47960 |
| 63 | $0.03 | 49560 |
| 64 | $0.09 | 58979 |
| 65 | $0.05 | 61818 |
| 66 | $0.05 | 65402 |
| 67 | $0.04 | 68292 |
| 68 | $0.03 | 69279 |
| 69 | $0.04 | 70981 |
| 70 | $0.04 | 72611 |
| 71 | $0.03 | 73469 |
| 72 | $0.03 | 74294 |
| 73 | $0.02 | 74724 |
| 74 | $0.04 | 76795 |
| 75 | $0.03 | 77761 |
| 76 | $0.03 | 78145 |
| 77 | $0.03 | 78418 |
| 78 | $0.03 | 79052 |
| 79 | $0.03 | 79568 |
| 80 | $0.02 | 79814 |
| 81 | $0.03 | 80273 |
| 82 | $0.03 | 80553 |
| 83 | $0.03 | 81007 |
| 84 | $0.02 | 81259 |
| 85 | $0.03 | 81712 |
| 86 | $0.03 | 81954 |
| 87 | $0.03 | 82374 |
| 88 | $0.03 | 82847 |
| 89 | $0.03 | 83457 |
| 90 | $0.15 | 98865 |
| 91 | $0.08 | 105873 |
| 92 | $0.04 | 106965 |
| 93 | $0.03 | 107362 |
| 94 | $0.04 | 107644 |
| 95 | $0.03 | 108414 |
| 96 | $0.04 | 109265 |
| 97 | $0.07 | 114696 |
| 98 | $0.20 | 134843 |
| 99 | $0.10 | 143729 |
| 100 | $0.06 | 146095 |
| 101 | $0.05 | 148090 |
| 102 | $0.05 | 149664 |
| 103 | $0.06 | 151752 |
| 104 | $0.15 | 22144 |
| 105 | $0.06 | 27519 |
| 106 | $0.08 | 35124 |
| 107 | $0.14 | 49023 |
| 108 | $0.07 | 55528 |
| 109 | $0.18 | 74802 |
| 110 | $0.04 | 76024 |
| 111 | $0.05 | 78257 |
| 112 | $0.07 | 83482 |
| 113 | $0.04 | 85063 |
| 114 | $0.11 | 95092 |
| 115 | $0.05 | 97357 |
| 116 | $0.06 | 100994 |
| 117 | $0.05 | 102242 |
| 118 | $0.04 | 103174 |
| 119 | $0.05 | 104903 |
| 120 | $0.04 | 105916 |
| 121 | $0.04 | 106899 |
| 122 | $0.05 | 107893 |
| 123 | $0.04 | 108888 |
| 124 | $0.08 | 115082 |
| 125 | $0.07 | 118464 |
| 126 | $0.07 | 123053 |
| 127 | $0.07 | 126345 |
| 128 | $0.13 | 138658 |
| 129 | $0.11 | 146520 |
| 130 | $0.07 | 150327 |
| 131 | $0.11 | 158441 |
| 132 | $0.08 | 163104 |
| 133 | $0.14 | 174314 |
| 134 | $0.07 | 177631 |
| 135 | $0.06 | 178487 |
| 136 | $0.08 | 182456 |
| 137 | $0.08 | 185809 |
| 138 | $0.06 | 187571 |
| 139 | $0.15 | 22144 |
| 140 | $0.07 | 28668 |
| 141 | $0.20 | 51160 |
| 142 | $0.09 | 58872 |
| 143 | $0.12 | 71101 |
| 144 | $0.11 | 81865 |
| 145 | $0.10 | 89927 |
| 146 | $0.20 | 111191 |
| 147 | $0.06 | 114159 |
| 148 | $0.05 | 115329 |
| 149 | $0.05 | 116992 |
| 150 | $0.06 | 120802 |
| 151 | $0.20 | 141314 |
| 152 | $0.07 | 144155 |
| 153 | $0.08 | 148800 |
| 154 | $0.05 | 149951 |
| 155 | $0.05 | 151039 |
| 156 | $0.05 | 151725 |
| 157 | $0.07 | 154587 |
| 158 | $0.07 | 157950 |
| 159 | $0.06 | 159274 |
| 160 | $0.07 | 163040 |
| 161 | $0.06 | 164631 |
| 162 | $0.06 | 165817 |
| 163 | $0.02 | 22144 |
| 164 | $0.05 | 27558 |
| 165 | $0.20 | 49345 |
| 166 | $0.04 | 52164 |
| 167 | $0.14 | 66865 |
| 168 | $0.04 | 68526 |
| 169 | $0.07 | 74281 |
| 170 | $0.07 | 80282 |
| 171 | $0.37 | 122942 |
| 172 | $0.07 | 126711 |
| 173 | $0.05 | 129014 |
| 174 | $0.05 | 130753 |
| 175 | $0.07 | 135059 |
| 176 | $0.07 | 138342 |
| 177 | $0.06 | 141166 |
| 178 | $0.05 | 142429 |
| 179 | $0.00 | 22144 |
| 180 | $0.07 | 30737 |
| 181 | $0.09 | 41751 |
| 182 | $0.12 | 56100 |
| 183 | $0.05 | 60498 |
| 184 | $0.12 | 74072 |
| 185 | $0.10 | 84558 |
| 186 | $0.17 | 103662 |
| 187 | $0.11 | 114714 |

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
| between | 155 | 12.27 |
| plan | 8 | 1.60 |
| untimed | 94 | 0.00 |
| verify-green | 3 | 0.13 |
| develop-green | 5 | 0.23 |
| develop-red-contradicted | 1 | 0.04 |
| preflight | 1 | 0.02 |
| revise-green | 1 | 0.03 |
| refactor-loop | 2 | 0.06 |
| author-skill-edit | 4 | 0.15 |
| verify-transform | 1 | 0.08 |
| develop-rebase | 1 | 0.06 |
| verify-rebase | 1 | 0.05 |
| verify-diff | 1 | 0.05 |
| verify-branch | 3 | 0.39 |

#### Conductor by kind of turn (estimated)

| kind | turns | output tokens | $ |
| --- | ---: | ---: | ---: |
| other | 178 | 120195 | 14.57 |
| read | 5 | 6279 | 0.50 |
| unseen | 94 | 0 | 0.00 |
| wait | 4 | 1752 | 0.11 |

Models requested: VERI_MODEL unset, VERI_MODEL_DEVELOPER unset, VERI_MODEL_VERIFIER unset, VERI_MODEL_REVISE unset, VERI_MODEL_REVISE_GREEN unset, VERI_EFFORT_VERIFIER unset; models that answered: claude-opus-5-6, claude-sonnet-5-5, claude-sonnet-5-6.

#### By phase

| phase | attempts | PASS | REJECT | kills | wall s | API s | turns | input | output | cache read | cache creation | $ |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| legacy | 1 | 0 | 0 | 0 | 76 | 41 | 11 | 14 | 6542 | 365708 | 91165 | 0.33 |
| plan | 6 | 5 | 1 | 0 | 543 | 506 | 94 | 108 | 73293 | 5723782 | 753471 | 3.19 |
| red | 45 | 22 | 1 | 0 | 3749 | 783 | 337 | 538 | 113269 | 7079268 | 1374578 | 5.42 |
| green | 48 | 19 | 3 | 0 | 5018 | 1077 | 420 | 634 | 155234 | 9127932 | 1578530 | 7.02 |
| refactor | 20 | 1 | 0 | 0 | 502 | 328 | 93 | 168 | 45441 | 1896774 | 571776 | 2.07 |
| red-contradicted | 1 | 0 | 0 | 0 | 38 | 23 | 9 | 16 | 3194 | 210440 | 30576 | 0.13 |
| exhausted | 1 | 0 | 0 | 0 | 123 | 18 | 5 | 6 | 2253 | 55207 | 41515 | 0.26 |
| diff | 24 | 12 | 0 | 0 | 4419 | 488 | 205 | 324 | 71780 | 4011646 | 694749 | 2.86 |
| red-repair | 1 | 0 | 0 | 0 | 28 | 12 | 7 | 12 | 1693 | 157870 | 34820 | 0.12 |
| pin | 1 | 1 | 0 | 0 | 19 | 10 | 4 | 8 | 1413 | 70753 | 18036 | 0.07 |
| prose | 32 | 0 | 0 | 0 | 482 | 420 | 32 | 64 | 70916 | 108382 | 235983 | 1.31 |
| skill-edit | 11 | 0 | 0 | 0 | 1311 | 326 | 85 | 128 | 50702 | 2119032 | 483156 | 1.93 |
| trace-rows | 11 | 0 | 0 | 0 | 346 | 313 | 141 | 160 | 45297 | 2672417 | 496684 | 1.96 |
| row | 2 | 0 | 0 | 0 | 77 | 73 | 14 | 24 | 10553 | 290798 | 88879 | 0.36 |
| predicate | 4 | 0 | 0 | 0 | 44 | 35 | 16 | 30 | 4229 | 253506 | 68545 | 0.24 |
| cover | 4 | 0 | 0 | 0 | 211 | 57 | 23 | 44 | 8390 | 462014 | 88409 | 0.35 |
| structural | 4 | 0 | 0 | 0 | 231 | 108 | 44 | 76 | 15713 | 1135506 | 114691 | 0.56 |
| transform | 4 | 3 | 1 | 0 | 560 | 44 | 21 | 40 | 6158 | 341252 | 61925 | 0.25 |
| rebase | 2 | 1 | 0 | 0 | 1437 | 84 | 24 | 42 | 12720 | 600432 | 138562 | 0.53 |
| test-quality | 1 | 0 | 0 | 0 | 73 | 71 | 17 | 14 | 11172 | 184803 | 216716 | 0.67 |
| branch | 1 | 1 | 0 | 0 | 1295 | 103 | 25 | 30 | 15249 | 1212468 | 456872 | 1.42 |

#### REJECT outcomes

| phase | REJECT | caught | flipped | overturned | unresolved | pending | untracked |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| plan | 1 | 1 | 0 | 0 | 0 | 0 | 0 |
| red | 1 | 1 | 0 | 0 | 0 | 0 | 0 |
| green | 3 | 3 | 0 | 0 | 0 | 0 | 0 |
| transform | 1 | 1 | 0 | 0 | 0 | 0 | 0 |

#### By model

| role | model | attempts | PASS | REJECT | kills | wall s | API s | turns | input | output | cache read | cache creation | $ |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| developer | claude-sonnet-5-6 | 92 | 0 | 0 | 0 | 7914 | 2021 | 781 | 1272 | 292971 | 18189741 | 3212409 | 13.06 |
| verifier | claude-sonnet-5-6 | 83 | 65 | 6 | 0 | 10134 | 1995 | 675 | 938 | 289715 | 16369723 | 3440150 | 13.14 |
| developer | claude-opus-5-6 | 6 | 0 | 0 | 0 | 741 | 158 | 54 | 78 | 20907 | 1293112 | 267940 | 1.61 |

#### Revise-green, by model

| model | leaves | PASS | REJECT |
| --- | ---: | ---: | ---: |
| claude-opus-5-6 | 3 | 3 | 0 |
| claude-sonnet-5-6 | 1 | 1 | 0 |

#### Rework and waste, by phase

| phase | rework wall s | rework $ | waste wall s | waste $ |
| --- | ---: | ---: | ---: | ---: |
| legacy | 0 | 0.00 | 0 | 0.00 |
| plan | 0 | 0.00 | 0 | 0.00 |
| red | 0 | 0.00 | 529 | 0.62 |
| green | 724 | 1.71 | 384 | 0.85 |
| refactor | 0 | 0.00 | 0 | 0.00 |
| red-contradicted | 0 | 0.00 | 38 | 0.13 |
| exhausted | 0 | 0.00 | 0 | 0.00 |
| diff | 0 | 0.00 | 0 | 0.00 |
| red-repair | 0 | 0.00 | 0 | 0.00 |
| pin | 0 | 0.00 | 0 | 0.00 |
| prose | 0 | 0.00 | 0 | 0.00 |
| skill-edit | 0 | 0.00 | 0 | 0.00 |
| trace-rows | 0 | 0.00 | 0 | 0.00 |
| row | 0 | 0.00 | 0 | 0.00 |
| predicate | 0 | 0.00 | 0 | 0.00 |
| cover | 0 | 0.00 | 0 | 0.00 |
| structural | 0 | 0.00 | 0 | 0.00 |
| transform | 560 | 0.25 | 0 | 0.00 |
| rebase | 0 | 0.00 | 0 | 0.00 |
| test-quality | 0 | 0.00 | 0 | 0.00 |
| branch | 0 | 0.00 | 0 | 0.00 |

#### By step

| step | attempts | PASS | REJECT | kills | retries | no-verdict | API s | turns | input | output | cache read | cache creation | $ | wall s | revise | refactor | stopped | crossed at | split | kind |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | --- | --- | --- | --- | --- | --- | --- |
| When verify-pin passes, or is skipped as switched off, on a plain step whose Red reports `PASSES`, `red-half.sh` calls the new script `discard-passing.sh <n>` in the run's worktree before it stops on its `verify-pin PASS:` line: one parametrized small case in `unit/test_red_half.py` over a first Red's PASS, a first Red's skip, a revised Red's PASS and a revised Red's skip; the script is a shim over the new module `skills/tdd/scripts/veri/discard_passing.py`, which in this step only prints its usage with exit 2 on bad arguments and is listed in `red_half.CALLS`, `skills/tdd/SCRIPTS.md` and `skills/tdd/scripts/veri/README.md`; `NAMED_ELSEWHERE` of `unit/test_red_half.py` names it, since `RED.md` leaves it to `PIN.md`; this step's code looks at neither the kind of the revised step, the next step's work, nor the script's exit code, the work of the step after it ⟦criterion 1⟧ | 5 | 2 | 0 | 0 | 0 | 0 | 150 | 55 | 66 | 22257 | 1125447 | 195641 | 0.82 | 750 | unknown | 0/5 | nothing-left |  |  | full |
| `red-half.sh` does not call `discard-passing.sh` past the verify-pin PASS of a revised Red that reports `HOLDS`, or of a `⟦replaces-case⟧` step's revised Red, and still stops on the `verify-pin PASS:` line, so the named cases of a `⟦replaces-case⟧` step are still deleted and its replacements kept (one parametrized small case in `unit/test_red_half.py`) ⟦criterion 3⟧ | 7 | 2 | 1 | 0 | 0 | 0 | 173 | 67 | 102 | 23281 | 1647990 | 302068 | 1.35 | 963 | 1/2 | 0/5 | nothing-left |  |  | full |
| When `discard-passing.sh` exits 1 or 2, `red-half.sh` stops at that call with that code and never prints the `verify-pin PASS:` line (one parametrized small case in `unit/test_red_half.py`) ⟦criterion 1⟧ | 5 | 2 | 0 | 0 | 0 | 0 | 67 | 35 | 54 | 9323 | 652242 | 160282 | 0.56 | 510 | unknown | 0/5 | nothing-left |  |  | full |
| `discard-passing.sh <n>` puts every changed test file outside `.tdd/` back as `HEAD` holds it: a file the step added is gone, and a tracked test file the step added a case to holds its other cases byte for byte (one parametrized medium case, `@pytest.mark.process("git")`, in the new file `skills/tdd/scripts/tests/py/test_discard_passing_process.py`, whose fixture, used by every case of that file, writes `.tdd/verdict-pin.exit` holding `0`, `.tdd/verify-pin.reason` and a `.tdd/fails-at-base.record` naming the open step, so the guards of later steps turn no earlier case red) ⟦criterion 1⟧ | 5 | 2 | 0 | 0 | 0 | 0 | 126 | 49 | 70 | 19019 | 1110664 | 179957 | 0.75 | 730 | unknown | 0/5 | nothing-left |  |  | full |
| `discard-passing.sh <n>` ticks the open step ` ⟂ retired already holds` with no case run, its `already-holds-step` event carrying the first non-empty line of `.tdd/verify-pin.reason`: one parametrized case in `test_discard_passing_process.py`, over a tree that still holds the added test and one where an interrupted call already removed it; the switched-off verifier is the next step's work ⟦criterion 1⟧ | 5 | 2 | 0 | 0 | 0 | 0 | 158 | 55 | 80 | 23508 | 1374662 | 189846 | 0.85 | 1019 | unknown | 0/5 | nothing-left |  |  | full |
| When `.tdd/verdict-pin.exit` holds `skipped`, `discard-passing.sh <n>` ticks the step the same way, its `already-holds-step` event's reason being `verify-pin SKIPPED (switched off)`, never a line an earlier step left in `.tdd/verify-pin.reason` (one case) ⟦criterion 1⟧ | 5 | 2 | 0 | 0 | 0 | 0 | 110 | 42 | 66 | 16136 | 893746 | 149605 | 0.62 | 674 | unknown | 0/5 | nothing-left |  |  | full |
| `discard-passing.sh <n>` commits the ticked ledger in one commit that changes no other path, whose subject does not start with `test: pin` (one case in `test_discard_passing_process.py`) ⟦criterion 1⟧ | 5 | 2 | 0 | 0 | 0 | 0 | 82 | 30 | 54 | 12197 | 708034 | 133786 | 0.53 | 618 | unknown | 0/5 | nothing-left |  |  | full |
| When the tree holds a changed path outside `.tdd/` that is no test file, `discard-passing.sh <n>` exits 1 naming it, with the tree, the ledger and `HEAD` as they were (one case in `test_discard_passing_process.py`) ⟦criterion 1⟧ | 17 | 4 | 2 | 0 | 0 | 0 | 305 | 109 | 178 | 42051 | 2017926 | 480920 | 2.33 | 2815 | red 1/2, green 2/2 | 0/5 | nothing-left |  |  | full |
| The case `skills/tdd/scripts/tests/py/test_discard_passing_process.py::test_6739_discard_passing_commits_the_ticked_ledger_alone_and_not_as_a_pin` is updated to hold both before and after the next step's change: its unrelated staged file is written and staged as `.tdd/staged.txt` (with `git add -f`) instead of `staged.txt` at the repository root, so it still fails when the whole index is committed; its assertions and its name stay, no other case changes and no production code is edited ⟦diff-checked⟧ ⟦added⟧ ⟦criterion 1⟧ | 2 | 1 | 0 | 0 | 0 | 0 | 36 | 18 | 26 | 5244 | 259427 | 51146 | 0.21 | 378 | n/a | n/a | n/a |  |  | full |
| When `.tdd/verdict-pin.exit` holds neither `0` nor `skipped`, or is missing, `discard-passing.sh <n>` exits 2 with the tree, the ledger and `HEAD` as they were, so no test is discarded before it is judged (one parametrized case in `test_discard_passing_process.py`) ⟦criterion 1⟧ | 5 | 2 | 0 | 0 | 0 | 0 | 88 | 34 | 58 | 12347 | 704944 | 145930 | 0.56 | unknown | unknown | 0/5 | nothing-left |  |  | full |
| When `.tdd/fails-at-base.record` is missing or names another step than the open one, `discard-passing.sh <n>` exits 2 with the tree, the ledger and `HEAD` as they were (one parametrized case in `test_discard_passing_process.py`) ⟦criterion 1⟧ | 5 | 2 | 0 | 0 | 0 | 0 | 78 | 36 | 52 | 11302 | 616716 | 140589 | 0.53 | unknown | unknown | 0/5 | nothing-left |  |  | full |
| Before it changes the tree, `discard-passing.sh <n>` writes `.tdd/issue-<n>-discarded`, three lines: the open step's text, the discarded case's id and the answer of `fails-at-base.sh`, each as `.tdd/fails-at-base.record` holds it; the file is there when putting a test file back fails (one case) ⟦criterion 1⟧ | 5 | 2 | 0 | 0 | 0 | 0 | 74 | 26 | 48 | 10003 | 547357 | 125796 | 0.47 | unknown | unknown | 0/5 | nothing-left |  |  | full |
| When a new conductor calls `red-half.sh` and `.tdd/issue-<n>-discarded` names the open step, a discard was cut off between the removal and the tick: it calls `discard-passing.sh <n>` and stops on the `verify-pin PASS:` line, launching no develop-red leaf (one small case in `unit/test_red_half.py`); this step's code does not compare the step the file names, the next step's work ⟦criterion 1⟧ | 5 | 2 | 0 | 0 | 0 | 0 | 102 | 33 | 52 | 14403 | 699716 | 176016 | 0.65 | unknown | unknown | 0/5 | nothing-left |  |  | full |
| When `.tdd/issue-<n>-discarded` names another step than the open one, `red-half.sh` launches develop-red as on any step and does not call `discard-passing.sh` first (one small case in `unit/test_red_half.py`) ⟦criterion 1⟧ | 8 | 3 | 0 | 0 | 0 | 0 | 128 | 57 | 94 | 17684 | 1180258 | 226401 | 0.86 | unknown | 0/? | 0/5 | nothing-left |  |  | full |
| The case `test_4779_a_holds_steps_red_revise_that_writes_a_passing_test_re_verifies_as_pin_over_that_test_and_freezes_it` of `unit/test_revise.py` no longer asserts the `tests-frozen.sh record` call, the next steps' code making none there; its other assertions and its name stay, no other case changes, no production change and no test is added ⟦diff-checked⟧ ⟦criterion 1⟧ | 2 | 1 | 0 | 0 | 0 | 0 | 25 | 9 | 18 | 3700 | 148271 | 30674 | 0.13 | 337 | n/a | n/a | n/a |  |  | full |
| The case `test_4779_a_holds_steps_red_revise_that_writes_a_passing_test_re_verifies_as_pin_over_that_test_and_freezes_it` of `unit/test_revise.py` is renamed `test_4779_a_holds_steps_red_revise_that_writes_a_passing_test_re_verifies_as_pin_over_that_test`, its body unchanged; no production change and no test is added ⟦diff-checked⟧ ⟦criterion 1⟧ | 2 | 1 | 0 | 0 | 0 | 0 | 30 | 15 | 22 | 4434 | 201946 | 41283 | 0.17 | 339 | n/a | n/a | n/a |  |  | full |
| A revised Red that reports `PASSES` on a plain step gets no `tests-frozen.sh record` past its verify-pin PASS, since its test is discarded and a record of it would turn every later step's check red (one small case in `unit/test_revise.py`); a step whose revised Red goes on to Green (`red_half.green_follows`: a rerouted or a `⟦ci-repair⟧` step) keeps its record, as the existing cases `test_6441_red_half_called_after_a_rerouted_steps_revised_red_passes_pin_settles_the_steps_own_red_for_green` and `test_6578_a_revised_red_naming_no_test_on_a_rerouted_step_whose_first_red_wrote_none_keeps_its_own_test` pin; this step's code does not look at the `⟦replaces-case⟧` mark, the next step's work ⟦criterion 1⟧ | 8 | 3 | 1 | 0 | 0 | 0 | 223 | 76 | 114 | 32547 | 1824102 | 331544 | 1.52 | unknown | 1/2 | 1/5 | nothing-structural |  |  | full |
| A revised Red that reports `PASSES` on a `⟦replaces-case⟧` step is recorded with `tests-frozen.sh record` past its verify-pin PASS, since its replacement cases are kept (one small case in `unit/test_revise.py`) ⟦criterion 3⟧ | 5 | 2 | 0 | 0 | 0 | 0 | 83 | 38 | 60 | 12210 | 889455 | 184016 | 0.67 | unknown | unknown | 0/5 | nothing-left |  |  | full |
| `comment.sh <n> retire` names the discarded test, the case id `.tdd/issue-<n>-discarded` holds, and says it passed at once and was discarded (one small case in `unit/test_comment.py`); this step's code does not compare the step the file names, the next step's work ⟦criterion 2⟧ | 5 | 2 | 0 | 0 | 0 | 0 | 71 | 31 | 58 | 9620 | 624779 | 117416 | 0.45 | unknown | unknown | 0/5 | nothing-left |  |  | full |
| When `.tdd/issue-<n>-discarded` names another step than the last retired one, as on a `HOLDS` step after a discard, `comment.sh <n> retire` names no discarded test (one small case in `unit/test_comment.py`) ⟦criterion 2⟧ | 5 | 2 | 0 | 0 | 0 | 0 | 90 | 35 | 60 | 12643 | 656517 | 119989 | 0.49 | unknown | unknown | 0/5 | nothing-left |  |  | full |
| `comment.sh <n> retire` on a discarded test says the code was there before the run when the recorded answer is 1, was written by this run when it is 0, and could not be told when it is 2 (one parametrized small case in `unit/test_comment.py` over the three answers) ⟦criterion 2⟧ | 5 | 2 | 0 | 0 | 0 | 0 | 63 | 29 | 50 | 9835 | 616095 | 126548 | 0.48 | unknown | unknown | 0/5 | nothing-left |  |  | full |
| When `.tdd/verdict-pin.exit` holds `skipped`, `comment.sh <n> retire` carries the line `verify-pin — SKIPPED (switched off)` where the verifier's reason would stand, as `comment.sh <n> pin` does (one small case in `unit/test_comment.py`) | 5 | 2 | 0 | 0 | 0 | 0 | 61 | 30 | 50 | 9322 | 564133 | 125190 | 0.46 | unknown | unknown | 0/5 | nothing-left |  |  | full |
| A verify-pin REJECT of a plain step's `PASSES` is revised as today: already covered by the existing cases `test_6441_a_verdict_pin_reject_leaves_the_pins_reason_as_verify_reds_beside_a_rejected_record` of `unit/test_red_half.py` and `test_4770_a_red_revises_verify_pin_reject_launches_the_next_red_revise_comparing_the_pin_reason_with_no_route` of `unit/test_revise.py` (no production change) ⟦criterion 3⟧ | 2 | 1 | 0 | 0 | 0 | 0 | 19 | 8 | 16 | 2809 | 143461 | 38291 | 0.14 | unknown | unknown | unknown | unknown |  |  | already-satisfied |
| No code reads the passes-at-base mark: `red_half.red_green_repair` answers on the `⟦branch-repair⟧` mark alone, the case `test_6660_an_older_runs_passes_at_base_branch_repair_steps_passes_still_launches_verdict_pin` and the mark's parameter of `test_6441_a_plain_steps_passes_checks_the_base_and_whatever_it_answers_launches_verdict_pin` in `unit/test_red_half.py` are deleted, and the ledger lines of `unit/test_verify_branch.py` and `unit/test_diff_step.py` that hold the mark only as old text may stay; no test is added ⟦diff-checked⟧ ⟦criterion 4⟧ | 2 | 1 | 0 | 0 | 0 | 0 | 40 | 14 | 24 | 5704 | 269998 | 55494 | 0.22 | 370 | n/a | n/a | n/a |  |  | full |
| The line of `discard-passing.sh` in `skills/tdd/scripts/veri/README.md` moves from the group *Frozen tests and case history* to *Conductors and operator tools*, beside `red-half.sh`, the script that calls it, so that its import of `fused_step` obeys the directions that file states and the committed case `test_no_group_imports_against_the_directions_the_index_states` of `skills/tdd/scripts/tests/py/unit/test_veri_interface_index.py`, red since that import came in, passes; no test is added and no code changes ⟦diff-checked⟧ ⟦added⟧ ⟦criterion 4⟧ | 2 | 1 | 0 | 0 | 0 | 0 | 30 | 14 | 24 | 4201 | 259433 | 58420 | 0.21 | 368 | n/a | n/a | n/a |  |  | full |
| The script only the pin commit used is deleted: `pin-fast-tier.sh`, `skills/tdd/scripts/veri/pin_fast_tier.py` and their test files, with their entries in the lists of other tests and their `skills/tdd/SCRIPTS.md` and `skills/tdd/scripts/veri/README.md` text; `rerun-alone.sh`, which other callers use, and the `pin` kind of `comment.sh` stay; no test is added ⟦diff-checked⟧ ⟦criterion 4⟧ | 2 | 1 | 0 | 0 | 0 | 0 | 46 | 18 | 30 | 6174 | 416260 | 74030 | 0.29 | 444 | n/a | n/a | n/a |  |  | full |
| The docs state the new rule: `CONTEXT.md`'s **Pin** entry, `skills/tdd/SCRIPTS.md` and `skills/tdd/scripts/veri/README.md` say that a plain step's test that passes at once is discarded once verify-pin has judged it and that the step is retired, none of them naming the passes-at-base mark, and a new ADR `docs/adr/0049-*.md` says it replaces ADR 0045 and the rule of ADR 0048 that a passing test is kept, with a pointer to it in each of the two ⟦diff-checked⟧ ⟦criterion 4⟧ | 18 | 4 | 1 | 0 | 0 | 0 | 327 | 136 | 230 | 46871 | 2951591 | 442002 | 1.87 | 475 | unknown | unknown | unknown |  |  | full |
| apply the refactoring the structural pass left: Duplicated Code: Extract Function — skills/tdd/scripts/veri/tick_ledger.py:376-378 (`retire`) repeats tick_ledger.py:355-357 (`tick`), the `mark_step` call and its early return; left unmerged because sharing the mark-and-write tail would give `retire` the go-red refusal and the "left behind" stderr line it does not have now, which is not behaviour-preserving; behaviour stays unchanged; a test file changes only to follow a name this refactoring moved or changed; no assertion line changes, not even to follow such a name, and a refactoring that needs one changed is not started and nothing is committed ⟦owed-refactor⟧ ⟦diff-checked⟧ ⟦added⟧ ⟦criterion 4⟧ | 5 | 2 | 0 | 0 | 0 | 0 | 197 | 63 | 84 | 30737 | 1100807 | 412944 | 1.45 | 415 | unknown | unknown | unknown |  |  | full |
| fix the weak-assertion case skills/tdd/scripts/tests/py/unit/test_revise.py::test_6441_red_half_called_after_a_revised_passes_with_pin_switched_off_stops_on_the_pin_path_and_settles_no_red: never checks that no `tests-frozen.sh record` ran, so dropping the skipped-pin branch of `revise_verdict.recorded` would freeze the test about to be discarded, and no other case catches it; edit only that case, no production code ⟦test-quality⟧ ⟦diff-checked⟧ ⟦added⟧ ⟦criterion 4⟧ | 2 | 1 | 0 | 0 | 0 | 0 | 30 | 15 | 26 | 4345 | 311243 | 52975 | 0.21 | 490 | n/a | n/a | n/a |  |  | full |
| fix the weak-assertion case skills/tdd/scripts/tests/py/test_discard_passing_process.py::test_6739_discard_passing_ticks_the_open_step_retired_with_the_verifiers_first_reason_line: the `already-removed` resume asserts the tick and event but no commit, so a `discard-passing.sh` that skips the commit when there is nothing to put back would leave the tick uncommitted; edit only that case, no production code ⟦test-quality⟧ ⟦diff-checked⟧ ⟦added⟧ ⟦criterion 4⟧ | 2 | 1 | 0 | 0 | 0 | 0 | 31 | 12 | 24 | 4464 | 249736 | 42286 | 0.18 | unknown | n/a | n/a | n/a |  |  | full |
| fix the weak-assertion case skills/tdd/scripts/tests/py/unit/test_revise.py::test_6739_a_plain_steps_revised_red_reporting_passes_records_no_frozen_test_past_its_verify_pin_pass: asserts only that nothing was frozen, so a discarded-test path that returns without running `red-setup.sh record` would pass; edit only that case, no production code ⟦test-quality⟧ ⟦diff-checked⟧ ⟦added⟧ ⟦criterion 4⟧ | 2 | 1 | 0 | 0 | 0 | 0 | 38 | 19 | 30 | 5905 | 396123 | 54334 | 0.23 | unknown | n/a | n/a | n/a |  |  | full |
| delete the redundant cases skills/tdd/scripts/tests/py/unit/test_comment.py::test_pin_says_the_test_passed_before_the_run_too_when_the_record_holds_answer_1_for_the_pinned_step, covered by kept skills/tdd/scripts/tests/py/unit/test_comment.py::test_pin_puts_the_check_answer_sentence_ahead_of_the_verify_pin_reason: already asserts exit 0, the answer-1 sentence and the reason, and also their order; skills/tdd/scripts/tests/py/unit/test_comment.py::test_pin_says_the_check_gave_no_result_when_the_record_holds_answer_2_for_the_pinned_step, covered by kept skills/tdd/scripts/tests/py/unit/test_comment.py::test_pin_puts_the_check_answer_sentence_ahead_of_the_verify_pin_reason: already asserts exit 0, the answer-2 sentence and the reason, and also their order; skills/tdd/scripts/tests/py/unit/test_comment.py::test_done_5404_still_exits_2_posting_nothing_when_the_run_before_the_pr_ready_vish_handback_was_stopped_or_refused, covered by kept skills/tdd/scripts/tests/py/unit/test_comment.py::test_done_5236_exits_2_posting_nothing_when_the_pr_ready_vish_handback_follows_an_end_that_is_not_a_bail: already covers a stop and a preflight refusal before the handback with the same assertions and more; delete only those cases, no production code ⟦redundant-case⟧ ⟦diff-checked⟧ ⟦added⟧ ⟦criterion 4⟧ | 2 | 1 | 0 | 0 | 0 | 0 | 57 | 17 | 32 | 8383 | 424324 | 68009 | 0.30 | unknown | n/a | n/a | n/a |  |  | full |

The figure comparable across runs is turns, the same measurement on any model; dollars are not comparable, the same measurement only at the same VERI_MODEL, VERI_MODEL_DEVELOPER, VERI_MODEL_VERIFIER, VERI_MODEL_REVISE and VERI_MODEL_REVISE_GREEN.

#### By refactor pass

| step | pass | refactor | stopped | verdict | revise | wall s | $ |
| --- | ---: | ---: | --- | --- | ---: | ---: | ---: |
| When verify-pin passes, or is skipped as switched off, on a plain step whose Red reports `PASSES`, `red-half.sh` calls the new script `discard-passing.sh <n>` in the run's worktree before it stops on its `verify-pin PASS:` line: one parametrized small case in `unit/test_red_half.py` over a first Red's PASS, a first Red's skip, a revised Red's PASS and a revised Red's skip; the script is a shim over the new module `skills/tdd/scripts/veri/discard_passing.py`, which in this step only prints its usage with exit 2 on bad arguments and is listed in `red_half.CALLS`, `skills/tdd/SCRIPTS.md` and `skills/tdd/scripts/veri/README.md`; `NAMED_ELSEWHERE` of `unit/test_red_half.py` names it, since `RED.md` leaves it to `PIN.md`; this step's code looks at neither the kind of the revised step, the next step's work, nor the script's exit code, the work of the step after it ⟦criterion 1⟧ | 1 | 0/5 | nothing-left | skipped | 0 | 22 | 0.11 |
| `red-half.sh` does not call `discard-passing.sh` past the verify-pin PASS of a revised Red that reports `HOLDS`, or of a `⟦replaces-case⟧` step's revised Red, and still stops on the `verify-pin PASS:` line, so the named cases of a `⟦replaces-case⟧` step are still deleted and its replacements kept (one parametrized small case in `unit/test_red_half.py`) ⟦criterion 3⟧ | 1 | 0/5 | nothing-left | skipped | 0 | 25 | 0.16 |
| When `discard-passing.sh` exits 1 or 2, `red-half.sh` stops at that call with that code and never prints the `verify-pin PASS:` line (one parametrized small case in `unit/test_red_half.py`) ⟦criterion 1⟧ | 1 | 0/5 | nothing-left | skipped | 0 | 14 | 0.10 |
| `discard-passing.sh <n>` puts every changed test file outside `.tdd/` back as `HEAD` holds it: a file the step added is gone, and a tracked test file the step added a case to holds its other cases byte for byte (one parametrized medium case, `@pytest.mark.process("git")`, in the new file `skills/tdd/scripts/tests/py/test_discard_passing_process.py`, whose fixture, used by every case of that file, writes `.tdd/verdict-pin.exit` holding `0`, `.tdd/verify-pin.reason` and a `.tdd/fails-at-base.record` naming the open step, so the guards of later steps turn no earlier case red) ⟦criterion 1⟧ | 1 | 0/5 | nothing-left | skipped | 0 | 10 | 0.08 |
| `discard-passing.sh <n>` ticks the open step ` ⟂ retired already holds` with no case run, its `already-holds-step` event carrying the first non-empty line of `.tdd/verify-pin.reason`: one parametrized case in `test_discard_passing_process.py`, over a tree that still holds the added test and one where an interrupted call already removed it; the switched-off verifier is the next step's work ⟦criterion 1⟧ | 1 | 0/5 | nothing-left | skipped | 0 | 27 | 0.12 |
| When `.tdd/verdict-pin.exit` holds `skipped`, `discard-passing.sh <n>` ticks the step the same way, its `already-holds-step` event's reason being `verify-pin SKIPPED (switched off)`, never a line an earlier step left in `.tdd/verify-pin.reason` (one case) ⟦criterion 1⟧ | 1 | 0/5 | nothing-left | skipped | 0 | 33 | 0.14 |
| `discard-passing.sh <n>` commits the ticked ledger in one commit that changes no other path, whose subject does not start with `test: pin` (one case in `test_discard_passing_process.py`) ⟦criterion 1⟧ | 1 | 0/5 | nothing-left | skipped | 0 | 14 | 0.07 |
| When the tree holds a changed path outside `.tdd/` that is no test file, `discard-passing.sh <n>` exits 1 naming it, with the tree, the ledger and `HEAD` as they were (one case in `test_discard_passing_process.py`) ⟦criterion 1⟧ | 1 | 0/5 | nothing-left | skipped | 0 | 16 | 0.08 |
| When `.tdd/verdict-pin.exit` holds neither `0` nor `skipped`, or is missing, `discard-passing.sh <n>` exits 2 with the tree, the ledger and `HEAD` as they were, so no test is discarded before it is judged (one parametrized case in `test_discard_passing_process.py`) ⟦criterion 1⟧ | 1 | 0/5 | nothing-left | skipped | 0 | 13 | 0.10 |
| When `.tdd/fails-at-base.record` is missing or names another step than the open one, `discard-passing.sh <n>` exits 2 with the tree, the ledger and `HEAD` as they were (one parametrized case in `test_discard_passing_process.py`) ⟦criterion 1⟧ | 1 | 0/5 | nothing-left | skipped | 0 | 13 | 0.08 |
| Before it changes the tree, `discard-passing.sh <n>` writes `.tdd/issue-<n>-discarded`, three lines: the open step's text, the discarded case's id and the answer of `fails-at-base.sh`, each as `.tdd/fails-at-base.record` holds it; the file is there when putting a test file back fails (one case) ⟦criterion 1⟧ | 1 | 0/5 | nothing-left | skipped | 0 | 18 | 0.08 |
| When a new conductor calls `red-half.sh` and `.tdd/issue-<n>-discarded` names the open step, a discard was cut off between the removal and the tick: it calls `discard-passing.sh <n>` and stops on the `verify-pin PASS:` line, launching no develop-red leaf (one small case in `unit/test_red_half.py`); this step's code does not compare the step the file names, the next step's work ⟦criterion 1⟧ | 1 | 0/5 | nothing-left | skipped | 0 | 18 | 0.10 |
| When `.tdd/issue-<n>-discarded` names another step than the open one, `red-half.sh` launches develop-red as on any step and does not call `discard-passing.sh` first (one small case in `unit/test_red_half.py`) ⟦criterion 1⟧ | 1 | 0/5 | nothing-left | skipped | 0 | 21 | 0.13 |
| A revised Red that reports `PASSES` on a plain step gets no `tests-frozen.sh record` past its verify-pin PASS, since its test is discarded and a record of it would turn every later step's check red (one small case in `unit/test_revise.py`); a step whose revised Red goes on to Green (`red_half.green_follows`: a rerouted or a `⟦ci-repair⟧` step) keeps its record, as the existing cases `test_6441_red_half_called_after_a_rerouted_steps_revised_red_passes_pin_settles_the_steps_own_red_for_green` and `test_6578_a_revised_red_naming_no_test_on_a_rerouted_step_whose_first_red_wrote_none_keeps_its_own_test` pin; this step's code does not look at the `⟦replaces-case⟧` mark, the next step's work ⟦criterion 1⟧ | 1 | 1/5 | nothing-structural | PASS | 0 | 186 | 0.27 |
| A revised Red that reports `PASSES` on a `⟦replaces-case⟧` step is recorded with `tests-frozen.sh record` past its verify-pin PASS, since its replacement cases are kept (one small case in `unit/test_revise.py`) ⟦criterion 3⟧ | 1 | 0/5 | nothing-left | skipped | 0 | 17 | 0.10 |
| `comment.sh <n> retire` names the discarded test, the case id `.tdd/issue-<n>-discarded` holds, and says it passed at once and was discarded (one small case in `unit/test_comment.py`); this step's code does not compare the step the file names, the next step's work ⟦criterion 2⟧ | 1 | 0/5 | nothing-left | skipped | 0 | 13 | 0.10 |
| When `.tdd/issue-<n>-discarded` names another step than the last retired one, as on a `HOLDS` step after a discard, `comment.sh <n> retire` names no discarded test (one small case in `unit/test_comment.py`) ⟦criterion 2⟧ | 1 | 0/5 | nothing-left | skipped | 0 | 21 | 0.10 |
| `comment.sh <n> retire` on a discarded test says the code was there before the run when the recorded answer is 1, was written by this run when it is 0, and could not be told when it is 2 (one parametrized small case in `unit/test_comment.py` over the three answers) ⟦criterion 2⟧ | 1 | 0/5 | nothing-left | skipped | 0 | 9 | 0.06 |
| When `.tdd/verdict-pin.exit` holds `skipped`, `comment.sh <n> retire` carries the line `verify-pin — SKIPPED (switched off)` where the verifier's reason would stand, as `comment.sh <n> pin` does (one small case in `unit/test_comment.py`) | 1 | 0/5 | nothing-left | skipped | 0 | 12 | 0.09 |

#### Structural pass

Stopped: nothing-structural

#### Refactor totals

| step | passes | transforms | landed nothing | stopped |
| --- | ---: | ---: | ---: | --- |
| When verify-pin passes, or is skipped as switched off, on a plain step whose Red reports `PASSES`, `red-half.sh` calls the new script `discard-passing.sh <n>` in the run's worktree before it stops on its `verify-pin PASS:` line: one parametrized small case in `unit/test_red_half.py` over a first Red's PASS, a first Red's skip, a revised Red's PASS and a revised Red's skip; the script is a shim over the new module `skills/tdd/scripts/veri/discard_passing.py`, which in this step only prints its usage with exit 2 on bad arguments and is listed in `red_half.CALLS`, `skills/tdd/SCRIPTS.md` and `skills/tdd/scripts/veri/README.md`; `NAMED_ELSEWHERE` of `unit/test_red_half.py` names it, since `RED.md` leaves it to `PIN.md`; this step's code looks at neither the kind of the revised step, the next step's work, nor the script's exit code, the work of the step after it ⟦criterion 1⟧ | 1 | 0 | 1 | nothing-left 1 |
| `red-half.sh` does not call `discard-passing.sh` past the verify-pin PASS of a revised Red that reports `HOLDS`, or of a `⟦replaces-case⟧` step's revised Red, and still stops on the `verify-pin PASS:` line, so the named cases of a `⟦replaces-case⟧` step are still deleted and its replacements kept (one parametrized small case in `unit/test_red_half.py`) ⟦criterion 3⟧ | 1 | 0 | 1 | nothing-left 1 |
| When `discard-passing.sh` exits 1 or 2, `red-half.sh` stops at that call with that code and never prints the `verify-pin PASS:` line (one parametrized small case in `unit/test_red_half.py`) ⟦criterion 1⟧ | 1 | 0 | 1 | nothing-left 1 |
| `discard-passing.sh <n>` puts every changed test file outside `.tdd/` back as `HEAD` holds it: a file the step added is gone, and a tracked test file the step added a case to holds its other cases byte for byte (one parametrized medium case, `@pytest.mark.process("git")`, in the new file `skills/tdd/scripts/tests/py/test_discard_passing_process.py`, whose fixture, used by every case of that file, writes `.tdd/verdict-pin.exit` holding `0`, `.tdd/verify-pin.reason` and a `.tdd/fails-at-base.record` naming the open step, so the guards of later steps turn no earlier case red) ⟦criterion 1⟧ | 1 | 0 | 1 | nothing-left 1 |
| `discard-passing.sh <n>` ticks the open step ` ⟂ retired already holds` with no case run, its `already-holds-step` event carrying the first non-empty line of `.tdd/verify-pin.reason`: one parametrized case in `test_discard_passing_process.py`, over a tree that still holds the added test and one where an interrupted call already removed it; the switched-off verifier is the next step's work ⟦criterion 1⟧ | 1 | 0 | 1 | nothing-left 1 |
| When `.tdd/verdict-pin.exit` holds `skipped`, `discard-passing.sh <n>` ticks the step the same way, its `already-holds-step` event's reason being `verify-pin SKIPPED (switched off)`, never a line an earlier step left in `.tdd/verify-pin.reason` (one case) ⟦criterion 1⟧ | 1 | 0 | 1 | nothing-left 1 |
| `discard-passing.sh <n>` commits the ticked ledger in one commit that changes no other path, whose subject does not start with `test: pin` (one case in `test_discard_passing_process.py`) ⟦criterion 1⟧ | 1 | 0 | 1 | nothing-left 1 |
| When the tree holds a changed path outside `.tdd/` that is no test file, `discard-passing.sh <n>` exits 1 naming it, with the tree, the ledger and `HEAD` as they were (one case in `test_discard_passing_process.py`) ⟦criterion 1⟧ | 1 | 0 | 1 | nothing-left 1 |
| When `.tdd/verdict-pin.exit` holds neither `0` nor `skipped`, or is missing, `discard-passing.sh <n>` exits 2 with the tree, the ledger and `HEAD` as they were, so no test is discarded before it is judged (one parametrized case in `test_discard_passing_process.py`) ⟦criterion 1⟧ | 1 | 0 | 1 | nothing-left 1 |
| When `.tdd/fails-at-base.record` is missing or names another step than the open one, `discard-passing.sh <n>` exits 2 with the tree, the ledger and `HEAD` as they were (one parametrized case in `test_discard_passing_process.py`) ⟦criterion 1⟧ | 1 | 0 | 1 | nothing-left 1 |
| Before it changes the tree, `discard-passing.sh <n>` writes `.tdd/issue-<n>-discarded`, three lines: the open step's text, the discarded case's id and the answer of `fails-at-base.sh`, each as `.tdd/fails-at-base.record` holds it; the file is there when putting a test file back fails (one case) ⟦criterion 1⟧ | 1 | 0 | 1 | nothing-left 1 |
| When a new conductor calls `red-half.sh` and `.tdd/issue-<n>-discarded` names the open step, a discard was cut off between the removal and the tick: it calls `discard-passing.sh <n>` and stops on the `verify-pin PASS:` line, launching no develop-red leaf (one small case in `unit/test_red_half.py`); this step's code does not compare the step the file names, the next step's work ⟦criterion 1⟧ | 1 | 0 | 1 | nothing-left 1 |
| When `.tdd/issue-<n>-discarded` names another step than the open one, `red-half.sh` launches develop-red as on any step and does not call `discard-passing.sh` first (one small case in `unit/test_red_half.py`) ⟦criterion 1⟧ | 1 | 0 | 1 | nothing-left 1 |
| A revised Red that reports `PASSES` on a plain step gets no `tests-frozen.sh record` past its verify-pin PASS, since its test is discarded and a record of it would turn every later step's check red (one small case in `unit/test_revise.py`); a step whose revised Red goes on to Green (`red_half.green_follows`: a rerouted or a `⟦ci-repair⟧` step) keeps its record, as the existing cases `test_6441_red_half_called_after_a_rerouted_steps_revised_red_passes_pin_settles_the_steps_own_red_for_green` and `test_6578_a_revised_red_naming_no_test_on_a_rerouted_step_whose_first_red_wrote_none_keeps_its_own_test` pin; this step's code does not look at the `⟦replaces-case⟧` mark, the next step's work ⟦criterion 1⟧ | 1 | 1 | 0 | nothing-structural 1 |
| A revised Red that reports `PASSES` on a `⟦replaces-case⟧` step is recorded with `tests-frozen.sh record` past its verify-pin PASS, since its replacement cases are kept (one small case in `unit/test_revise.py`) ⟦criterion 3⟧ | 1 | 0 | 1 | nothing-left 1 |
| `comment.sh <n> retire` names the discarded test, the case id `.tdd/issue-<n>-discarded` holds, and says it passed at once and was discarded (one small case in `unit/test_comment.py`); this step's code does not compare the step the file names, the next step's work ⟦criterion 2⟧ | 1 | 0 | 1 | nothing-left 1 |
| When `.tdd/issue-<n>-discarded` names another step than the last retired one, as on a `HOLDS` step after a discard, `comment.sh <n> retire` names no discarded test (one small case in `unit/test_comment.py`) ⟦criterion 2⟧ | 1 | 0 | 1 | nothing-left 1 |
| `comment.sh <n> retire` on a discarded test says the code was there before the run when the recorded answer is 1, was written by this run when it is 0, and could not be told when it is 2 (one parametrized small case in `unit/test_comment.py` over the three answers) ⟦criterion 2⟧ | 1 | 0 | 1 | nothing-left 1 |
| When `.tdd/verdict-pin.exit` holds `skipped`, `comment.sh <n> retire` carries the line `verify-pin — SKIPPED (switched off)` where the verifier's reason would stand, as `comment.sh <n> pin` does (one small case in `unit/test_comment.py`) | 1 | 0 | 1 | nothing-left 1 |
| issue | 20 | ? | ? | nothing-left 18, nothing-structural 2 |

#### Test-command seconds, by tier

| tier | run 1 s | run 2 s | run 3 s | run 4 s | run 5 s | run 6 s | run 7 s | run 8 s | run 9 s | run 10 s | run 11 s | run 12 s | run 13 s | run 14 s | run 15 s | run 16 s | run 17 s | run 18 s | run 19 s | run 20 s | run 21 s | run 22 s | run 23 s | run 24 s | run 25 s | run 26 s | run 27 s | run 28 s | run 29 s | run 30 s | run 31 s | run 32 s | run 33 s | run 34 s | run 35 s | run 36 s | run 37 s | run 38 s | run 39 s | run 40 s | run 41 s | run 42 s | run 43 s | run 44 s | run 45 s | run 46 s | run 47 s | run 48 s | run 49 s | run 50 s | run 51 s | run 52 s | run 53 s | run 54 s | run 55 s | run 56 s | run 57 s | run 58 s | run 59 s | run 60 s | run 61 s | run 62 s | run 63 s | run 64 s | run 65 s | run 66 s | run 67 s | run 68 s | run 69 s | run 70 s | run 71 s | run 72 s | run 73 s | run 74 s | run 75 s | run 76 s | run 77 s | run 78 s | run 79 s | run 80 s | run 81 s | run 82 s | run 83 s | run 84 s | run 85 s | run 86 s | run 87 s | run 88 s | run 89 s | run 90 s | run 91 s | run 92 s | run 93 s | run 94 s | run 95 s | run 96 s | run 97 s | run 98 s | run 99 s | run 100 s | run 101 s | run 102 s | run 103 s | run 104 s | run 105 s | run 106 s | run 107 s | run 108 s | run 109 s | run 110 s | run 111 s | run 112 s | run 113 s | run 114 s | run 115 s | run 116 s | run 117 s | run 118 s | run 119 s | run 120 s | run 121 s | run 122 s | run 123 s | run 124 s | run 125 s | run 126 s | run 127 s | run 128 s | run 129 s | run 130 s | run 131 s | run 132 s | run 133 s | run 134 s | run 135 s | run 136 s | run 137 s | run 138 s | run 139 s | run 140 s | run 141 s | run 142 s | run 143 s | run 144 s | run 145 s | run 146 s | run 147 s | run 148 s | run 149 s | run 150 s | run 151 s | run 152 s | run 153 s | run 154 s | run 155 s | run 156 s | run 157 s | run 158 s |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| changed | 12 | 12 | 58 | 69 | 57 | 12 | 12 | 16 | 23 | 0 | 16 | 23 | 0 | 13 | 11 | 16 | 23 | 16 | 11 | 12 | 55 | 59 | 54 | 11 | 11 | 58 | 74 | 145 | 76 | 11 | 11 | 30 | 31 | 95 | 0 | 11 | 11 | 13 | 13 | 17 | 0 | 12 | 11 | 12 | 12 | 13 | 12 | 57 | 62 | 55 | 12 | 77 | 12 | 11 | 14 | 18 | 0 | 12 | 11 | 63 | 65 | 58 | 13 | 12 | 14 | 22 | 0 | 12 | 12 | 17 | 21 | 0 | 12 | 11 | 17 | 23 | 0 | 12 | 12 | 13 | 12 | 17 | 24 | 16 | 11 | 76 | 12 | 76 | 12 | 12 | 14 | 34 | 0 | 15 | 34 | 0 | 14 | 14 | 14 | 11 | 11 | 15 | 35 | 0 | 14 | 18 | 25 | 34 | 25 | 13 | 13 | 24 | 24 | 32 | 25 | 13 | 13 | 23 | 37 | 22 | 13 | 13 | 24 | 29 | 0 | 4 | 16 | 81 | 8 | 82 | 60 | 93 | 49 | 96 | 29 | 25 | 27 | 26 | 39 | 25 | 29 | 11 | 10 | 10 | 30 | 22 | 23 | 22 | 25 | 93 | 11 | 92 | 5 | 85 | 4 | 84 | 6 | 6 |
| fast | 85 | 119 | 0 | 86 | 102 | 0 | 88 | 105 | 0 | 88 | 102 | 0 | 91 | 104 | 0 | 89 | 93 | 106 | 0 | 88 | 105 | 0 | 89 | 87 | 104 | 0 | 94 | 91 | 109 | 0 | 107 | 92 | 92 | 121 | 0 | 103 | 120 | 0 | 91 | 109 | 0 | 98 | 106 | 0 | 90 | 105 | 0 | 91 | 106 | 0 | 88 | 87 | 89 | 88 | 86 | 102 | 0 | 89 | 104 | 0 | 87 | 88 | 105 | 0 | 100 | 127 | 0 | 95 | 96 | 106 | 0 | 86 | 104 | 0 | 89 | 106 | 0 | 89 | 90 | 103 | 91 | 90 | 91 | 91 | 91 | 93 | 102 | 128 | 91 | 106 | 92 | 92 | 88 | 93 | 110 | 92 | 91 | 91 | 92 | 93 |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |
| target | 2 | 0 | 3 | 0 | 3 | 3 | 3 | 3 | 3 | 3 | 3 | 3 | 4 | 4 | 3 | 3 | 3 | 3 | 3 | 3 | 3 | 3 | 0 | 3 | 3 | 3 | 3 |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |
| all | 631 | 636 |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |

#### Stages

| stage | runs | ok | failed | no answer | nothing | unended | wall s |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| preflight | 8 | 7 | 1 | 0 | 0 | 0 | 1100 |
| baseline | 8 | 7 | 1 | 0 | 0 | 0 | 871 |
| plan | 1 | 1 | 0 | 0 | 0 | 0 | 174 |
| push | 67 | 67 | 0 | 0 | 0 | 0 | 140 |
| draft-pr | 1 | 1 | 0 | 0 | 0 | 0 | 2 |
| rebase | 23 | 3 | 2 | 9 | 9 | 0 | 77 |
| refactor-loop | 19 | 19 | 0 | 0 | 0 | 0 | 954 |
| structural | 1 | 1 | 0 | 0 | 0 | 0 | 1185 |
| branch-checks | 4 | 4 | 0 | 0 | 0 | 0 | 470 |

#### Total

| run | turns | input | output | cache read | cache creation | $ |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| total | 1899 | 2838 | 853323 | 56411546 | 8652338 | 46.22 (estimate) |

Not counted: the CI wait after readying and `pr-finish.sh`, which run after this report is committed.

#### Green rejects

| step | attempt | route | check | reason |
| --- | ---: | --- | ---: | --- |
| `red-half.sh` does not call `discard-passing.sh` past the verify-pin PASS of a revised Red that reports `HOLDS`, or of a `⟦replaces-case⟧` step's revised Red, and still stops on the `verify-pin PASS:` line, so the named cases of a `⟦replaces-case⟧` step are still deleted and its replacements kept (one parametrized small case in `unit/test_red_half.py`) ⟦criterion 3⟧ | 1 | revise |  | Tests are green and the step's behaviour is correct, but `skills/tdd/scripts/veri/red_half.py:80` discards the exit code of `discard-passing.sh` (flagged by `discarded-exit.sh`) and the spec does not say that failure is ignored; the call is only re-indented here, and the plan's next step is the one that handles its exit 1 or 2. |
| When the tree holds a changed path outside `.tdd/` that is no test file, `discard-passing.sh <n>` exits 1 naming it, with the tree, the ledger and `HEAD` as they were (one case in `test_discard_passing_process.py`) ⟦criterion 1⟧ | 1 | revise | 3 | The tests are green, but `test_6739_discard_passing_commits_the_ticked_ledger_alone_and_not_as_a_pin` was weakened by removing its staged unrelated file, so a commit of the whole index now passes all 9 cases; stage an unrelated file under `.tdd/` instead. |
| A revised Red that reports `PASSES` on a plain step gets no `tests-frozen.sh record` past its verify-pin PASS, since its test is discarded and a record of it would turn every later step's check red (one small case in `unit/test_revise.py`); a step whose revised Red goes on to Green (`red_half.green_follows`: a rerouted or a `⟦ci-repair⟧` step) keeps its record, as the existing cases `test_6441_red_half_called_after_a_rerouted_steps_revised_red_passes_pin_settles_the_steps_own_red_for_green` and `test_6578_a_revised_red_naming_no_test_on_a_rerouted_step_whose_first_red_wrote_none_keeps_its_own_test` pin; this step's code does not look at the `⟦replaces-case⟧` mark, the next step's work ⟦criterion 1⟧ | 1 | revise | 3 | Tests are green, but `revise_verdict.py:55` withholds the record only when `at == "verdict-pin"`, so with pin switched off a plain step's revised `PASSES` still runs `tests-frozen.sh record` on a test that `red-half.sh` then discards (confirmed by probe), although TF1 treats the recorded skip like a PASS. |

Green rejects by route: revise 3
Green rejects by check: 3 2, unnamed 1

#### Launch cost, by role

| role | model | leaves | first-turn cache creation | first-turn cache read | first-turn input |
| --- | --- | ---: | ---: | ---: | ---: |
| developer | claude-sonnet-5-6 | 92 | 1147514 | 607660 | 184 |
| verifier | claude-sonnet-5-6 | 83 | 1100215 | 545957 | 166 |
| developer | claude-opus-5-6 | 6 | 100402 | 12290 | 12 |
| grader | claude-sonnet-5-5 | 32 | 235983 | 108382 | 64 |
| author | claude-sonnet-5-6 | 11 | 157549 | 72710 | 22 |

Gradings: 16, PASS 9, REJECT 7, cost $0.96, efforts default
