### 📊 Metrics — issue 6483

Wall time for the issue: 15324 s, summed over the run's launches, without the time between them.
Seconds the machine was not running inside that span: 2 s, excluded from it.
Steps done: 28 of 30 planned.
GitHub calls: 534; largest kinds: GET repos/{owner}/{repo}/issues/{n} 85, GET repos/{owner}/{repo}/issues/{n}/comments?per_page={v}&page={v} 57, GET repos/{owner}/{repo}/pulls?state={v}&per_page={v}&head={v}&page={v} 52
Outcome: the run bailed — row-untraced, a process failure.
Lane: ready-for-agent
Bail: 1798306598 grader-safeguard-stop
Bail: 1798416904 row-untraced
Bail: 1798417776 row-untraced
Cost is every leaf of the run, and the conductor own spending.
Conductor own spending: $17.27 over 302 turns, in 8 sessions, on opus (estimate).
The Conductor own spending figure is estimated: the output tokens of a session without a result record are not yet known.
Conductor context: first turn 22129 tokens, largest 68435 tokens
Conductor context: first turn 22130 tokens, largest 175298 tokens
Conductor context: first turn 22130 tokens, largest 132305 tokens
Conductor context: first turn 22130 tokens, largest 133801 tokens
Conductor context: first turn 22130 tokens, largest 150540 tokens
Conductor context: first turn 22130 tokens, largest 142991 tokens
Conductor context: first turn 22130 tokens, largest 85383 tokens
Conductor context: first turn 22130 tokens, largest 88448 tokens
The per-turn dollars are estimated: each turn's non-output usage priced, plus a share of the result record's remaining cost.

#### Conductor per turn

| turn | dollars | context |
| --- | ---: | ---: |
| 1 | $0.53 | 22129 |
| 2 | $0.19 | 27507 |
| 3 | $0.10 | 29321 |
| 4 | $0.21 | 34845 |
| 5 | $0.12 | 36965 |
| 6 | $0.44 | 49741 |
| 7 | $0.34 | 58500 |
| 8 | $0.20 | 62360 |
| 9 | $0.28 | 68435 |
| 10 | $0.11 | 22130 |
| 11 | $-0.22 | 27262 |
| 12 | $-0.35 | 28045 |
| 13 | $0.50 | 56988 |
| 14 | $0.65 | 89550 |
| 15 | $0.19 | 105308 |
| 16 | $1.01 | 147382 |
| 17 | $0.22 | 160952 |
| 18 | $-0.02 | 166128 |
| 19 | $-0.01 | 171261 |
| 20 | $-0.09 | 173509 |
| 21 | $-0.09 | 175298 |
| 22 | $-0.15 | 22130 |
| 23 | $0.03 | 28342 |
| 24 | $-0.08 | 30572 |
| 25 | $0.09 | 38299 |
| 26 | $0.24 | 50519 |
| 27 | $-0.07 | 51794 |
| 28 | $0.01 | 55975 |
| 29 | $-0.05 | 57672 |
| 30 | $0.18 | 67202 |
| 31 | $-0.02 | 69414 |
| 32 | $0.01 | 72311 |
| 33 | $-0.03 | 73886 |
| 34 | $-0.03 | 75454 |
| 35 | $0.52 | 95309 |
| 36 | $0.15 | 101716 |
| 37 | $0.06 | 104919 |
| 38 | $0.01 | 106379 |
| 39 | $0.04 | 108509 |
| 40 | $0.26 | 118132 |
| 41 | $0.22 | 125592 |
| 42 | $0.06 | 127540 |
| 43 | $0.11 | 130961 |
| 44 | $0.05 | 132305 |
| 45 | $-0.17 | 22130 |
| 46 | $0.03 | 28817 |
| 47 | $0.03 | 35439 |
| 48 | $0.50 | 57003 |
| 49 | $-0.09 | 58024 |
| 50 | $-0.04 | 60729 |
| 51 | $-0.08 | 61845 |
| 52 | $0.25 | 73935 |
| 53 | $0.16 | 82152 |
| 54 | $0.26 | 93684 |
| 55 | $0.12 | 99929 |
| 56 | $0.01 | 101988 |
| 57 | $0.02 | 104206 |
| 58 | $0.13 | 110464 |
| 59 | $0.01 | 111981 |
| 60 | $0.03 | 114288 |
| 61 | $0.11 | 118973 |
| 62 | $0.04 | 121239 |
| 63 | $0.00 | 121775 |
| 64 | $0.05 | 124259 |
| 65 | $0.04 | 126230 |
| 66 | $0.08 | 129519 |
| 67 | $0.09 | 132972 |
| 68 | $0.02 | 133801 |
| 69 | $-0.12 | 22130 |
| 70 | $-0.01 | 26128 |
| 71 | $0.12 | 34064 |
| 72 | $0.47 | 53394 |
| 73 | $0.27 | 64821 |
| 74 | $0.23 | 74480 |
| 75 | $0.07 | 78381 |
| 76 | $0.02 | 80377 |
| 77 | $0.01 | 82039 |
| 78 | $0.00 | 82940 |
| 79 | $-0.02 | 83588 |
| 80 | $-0.02 | 83977 |
| 81 | $-0.02 | 84390 |
| 82 | $0.01 | 85527 |
| 83 | $0.04 | 87874 |
| 84 | $-0.02 | 88289 |
| 85 | $-0.01 | 88698 |
| 86 | $0.00 | 89338 |
| 87 | $-0.01 | 89794 |
| 88 | $0.04 | 92098 |
| 89 | $0.00 | 92612 |
| 90 | $0.00 | 93243 |
| 91 | $-0.01 | 93627 |
| 92 | $0.01 | 94312 |
| 93 | $-0.01 | 94728 |
| 94 | $0.00 | 95098 |
| 95 | $0.00 | 95699 |
| 96 | $0.00 | 96069 |
| 97 | $0.01 | 96756 |
| 98 | $0.00 | 97146 |
| 99 | $0.00 | 97516 |
| 100 | $0.00 | 98104 |
| 101 | $0.00 | 98502 |
| 102 | $0.01 | 98871 |
| 103 | $0.00 | 99240 |
| 104 | $0.00 | 99787 |
| 105 | $0.01 | 100349 |
| 106 | $0.01 | 100801 |
| 107 | $0.01 | 101231 |
| 108 | $0.01 | 101899 |
| 109 | $0.01 | 102185 |
| 110 | $0.00 | 102517 |
| 111 | $0.04 | 104018 |
| 112 | $0.02 | 104569 |
| 113 | $0.01 | 104855 |
| 114 | $0.00 | 105141 |
| 115 | $0.01 | 105476 |
| 116 | $0.02 | 106088 |
| 117 | $0.04 | 107351 |
| 118 | $0.02 | 107713 |
| 119 | $0.01 | 108047 |
| 120 | $0.02 | 108601 |
| 121 | $0.02 | 108935 |
| 122 | $0.01 | 109269 |
| 123 | $0.02 | 109677 |
| 124 | $0.03 | 110231 |
| 125 | $0.02 | 110851 |
| 126 | $0.02 | 111206 |
| 127 | $0.02 | 111541 |
| 128 | $0.03 | 112096 |
| 129 | $0.02 | 112525 |
| 130 | $0.03 | 113000 |
| 131 | $0.02 | 113495 |
| 132 | $0.03 | 114043 |
| 133 | $0.03 | 114358 |
| 134 | $0.02 | 114643 |
| 135 | $0.02 | 114946 |
| 136 | $0.03 | 115452 |
| 137 | $0.03 | 115738 |
| 138 | $0.02 | 116073 |
| 139 | $0.04 | 116685 |
| 140 | $0.04 | 117538 |
| 141 | $0.06 | 118980 |
| 142 | $0.04 | 119559 |
| 143 | $0.03 | 119893 |
| 144 | $0.04 | 120227 |
| 145 | $0.03 | 120561 |
| 146 | $0.04 | 121115 |
| 147 | $0.03 | 121449 |
| 148 | $0.04 | 121783 |
| 149 | $0.04 | 122354 |
| 150 | $0.04 | 122689 |
| 151 | $0.03 | 123021 |
| 152 | $0.06 | 123889 |
| 153 | $0.04 | 124264 |
| 154 | $0.03 | 124579 |
| 155 | $0.05 | 125084 |
| 156 | $0.07 | 126292 |
| 157 | $0.04 | 126610 |
| 158 | $0.04 | 127116 |
| 159 | $0.05 | 127451 |
| 160 | $0.04 | 127808 |
| 161 | $0.08 | 129135 |
| 162 | $0.04 | 129461 |
| 163 | $0.05 | 129764 |
| 164 | $0.05 | 130287 |
| 165 | $0.05 | 130590 |
| 166 | $0.05 | 130893 |
| 167 | $0.05 | 131416 |
| 168 | $0.05 | 131719 |
| 169 | $0.06 | 132519 |
| 170 | $0.05 | 132870 |
| 171 | $0.06 | 133397 |
| 172 | $0.45 | 146757 |
| 173 | $0.14 | 149452 |
| 174 | $0.10 | 150540 |
| 175 | $-0.16 | 22130 |
| 176 | $0.00 | 27291 |
| 177 | $-0.11 | 28937 |
| 178 | $0.15 | 38824 |
| 179 | $0.24 | 51417 |
| 180 | $0.22 | 62507 |
| 181 | $0.12 | 69686 |
| 182 | $-0.03 | 71745 |
| 183 | $0.21 | 81527 |
| 184 | $-0.03 | 83008 |
| 185 | $-0.03 | 84266 |
| 186 | $-0.05 | 84717 |
| 187 | $0.25 | 95500 |
| 188 | $0.10 | 100315 |
| 189 | $0.06 | 103631 |
| 190 | $0.06 | 107123 |
| 191 | $0.07 | 110415 |
| 192 | $-0.01 | 111116 |
| 193 | $-0.01 | 111748 |
| 194 | $-0.01 | 112191 |
| 195 | $0.00 | 113066 |
| 196 | $0.13 | 118188 |
| 197 | $0.21 | 125493 |
| 198 | $0.04 | 127133 |
| 199 | $0.12 | 131084 |
| 200 | $0.11 | 134544 |
| 201 | $0.17 | 140201 |
| 202 | $0.08 | 142222 |
| 203 | $0.05 | 142991 |
| 204 | $0.32 | 22130 |
| 205 | $-0.06 | 25498 |
| 206 | $0.22 | 38404 |
| 207 | $-0.06 | 41102 |
| 208 | $0.21 | 52872 |
| 209 | $0.10 | 60197 |
| 210 | $-0.04 | 62855 |
| 211 | $0.19 | 72634 |
| 212 | $0.14 | 80379 |
| 213 | $0.00 | 83271 |
| 214 | $-0.02 | 85123 |
| 215 | $-0.07 | 85383 |
| 216 | $0.03 | 22130 |
| 217 | $0.20 | 27633 |
| 218 | $0.17 | 31881 |
| 219 | $0.16 | 35625 |
| 220 | $0.67 | 56287 |
| 221 | $0.29 | 63083 |
| 222 | $0.19 | 66259 |
| 223 | $0.25 | 71327 |
| 224 | $0.17 | 73509 |
| 225 | $0.40 | 83214 |
| 226 | $0.23 | 86680 |
| 227 | $0.18 | 88448 |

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
| between | 156 | 13.90 |
| baseline | 1 | -0.35 |
| plan | 2 | 1.22 |
| untimed | 75 | 0.00 |
| verify-red | 13 | 0.30 |
| refactor-loop | 9 | 1.24 |
| develop-red | 9 | 0.22 |
| develop-green | 17 | 0.49 |
| verify-green | 11 | 0.14 |
| revise-green | 4 | 0.03 |
| develop-refactor | 4 | 0.10 |
| author-skill-edit | 1 | -0.03 |

Models requested: VERI_MODEL unset, VERI_MODEL_DEVELOPER unset, VERI_MODEL_VERIFIER unset, VERI_MODEL_REVISE unset, VERI_MODEL_REVISE_GREEN unset, VERI_EFFORT_VERIFIER unset; models that answered: claude-opus-5-6, claude-sonnet-5-5, claude-sonnet-5-6.

#### By phase

| phase | attempts | PASS | REJECT | kills | wall s | API s | turns | input | output | cache read | cache creation | $ |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| plan | 1 | 1 | 0 | 0 | 118 | 115 | 21 | 16 | 17508 | 723763 | 171424 | 0.68 |
| red | 47 | 20 | 0 | 0 | 3087 | 1395 | 547 | 796 | 205281 | 16468642 | 2213785 | 9.40 |
| green | 42 | 18 | 2 | 0 | 2884 | 1063 | 374 | 564 | 153374 | 8583945 | 1481260 | 6.44 |
| refactor | 19 | 1 | 0 | 0 | 458 | 354 | 106 | 164 | 50836 | 1846355 | 631843 | 2.27 |
| cover | 1 | 0 | 0 | 0 | 41 | 19 | 8 | 14 | 2625 | 146933 | 21154 | 0.09 |
| structural | 1 | 0 | 0 | 0 | 159 | 119 | 17 | 26 | 19626 | 505558 | 49613 | 0.37 |
| pin | 8 | 8 | 0 | 0 | 229 | 146 | 43 | 84 | 21251 | 866528 | 224471 | 0.86 |
| red-contradicted | 2 | 0 | 0 | 0 | 75 | 48 | 16 | 30 | 6603 | 380362 | 58586 | 0.25 |
| diff | 2 | 1 | 0 | 0 | 200 | 41 | 16 | 26 | 5902 | 317222 | 61850 | 0.25 |
| skill-edit | 4 | 0 | 0 | 0 | 433 | 114 | 38 | 62 | 17485 | 968327 | 172576 | 0.70 |
| trace-rows | 4 | 0 | 0 | 0 | 112 | 101 | 41 | 54 | 14790 | 745118 | 170791 | 0.65 |
| prose | 5 | 0 | 0 | 0 | 57 | 49 | 6 | 14 | 8175 | 22041 | 40125 | 0.18 |

#### REJECT outcomes

| phase | REJECT | caught | flipped | overturned | unresolved | pending | untracked |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| green | 2 | 2 | 0 | 0 | 0 | 0 | 0 |

#### By model

| role | model | attempts | PASS | REJECT | kills | wall s | API s | turns | input | output | cache read | cache creation | $ |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| verifier | claude-sonnet-5-6 | 55 | 49 | 2 | 0 | 2926 | 1193 | 413 | 598 | 175250 | 7425554 | 1822929 | 7.05 |
| developer | claude-sonnet-5-6 | 68 | 0 | 0 | 0 | 4099 | 2037 | 731 | 1108 | 299301 | 21705809 | 3046272 | 13.00 |
| developer | claude-opus-5-6 | 4 | 0 | 0 | 0 | 338 | 171 | 45 | 68 | 23245 | 1453063 | 215576 | 1.21 |

#### Revise-green, by model

| model | leaves | PASS | REJECT |
| --- | ---: | ---: | ---: |
| claude-opus-5-6 | 1 | 1 | 0 |
| claude-sonnet-5-6 | 1 | 1 | 0 |

#### Rework and waste, by phase

| phase | rework wall s | rework $ | waste wall s | waste $ |
| --- | ---: | ---: | ---: | ---: |
| plan | 0 | 0.00 | 0 | 0.00 |
| red | 0 | 0.00 | 58 | 0.37 |
| green | 675 | 2.11 | 0 | 0.00 |
| refactor | 0 | 0.00 | 0 | 0.00 |
| cover | 0 | 0.00 | 0 | 0.00 |
| structural | 0 | 0.00 | 0 | 0.00 |
| pin | 0 | 0.00 | 59 | 0.21 |
| red-contradicted | 0 | 0.00 | 0 | 0.00 |
| diff | 0 | 0.00 | 0 | 0.00 |
| skill-edit | 0 | 0.00 | 0 | 0.00 |
| trace-rows | 0 | 0.00 | 0 | 0.00 |
| prose | 0 | 0.00 | 0 | 0.00 |

#### By step

| step | attempts | PASS | REJECT | kills | retries | no-verdict | API s | turns | input | output | cache read | cache creation | $ | wall s | revise | refactor | stopped | crossed at | split | kind |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | --- | --- | --- | --- | --- | --- | --- |
| `build-verify-prompt.sh --branch-base <sha> test-change <spec> <file>::<case>` fills the template's TEST_CHANGES slot, for that phase alone, with a section holding the locked body (the body in the file's history whose digest an earlier step's frozen record holds) and the body at `HEAD`, and no commit subject; the case points `PROMPTS` at a template of its own, since the real template comes with its skill-edit step, so `test-change` stays out of the `PHASES`, `INTERFACE_PHASES` and `VERIFY_ONLY_PHASES` tuples that `test_rendered_prompt_script_paths.py` renders ⟦criterion 1⟧ | 5 | 2 | 0 | 0 | 0 | 0 | 122 | 43 | 64 | 18900 | 995841 | 200563 | 0.79 | 480 | unknown | 0/5 | nothing-left |  |  | full |
| Given several ids, more than the four words other phases take, the `test-change` prompt holds one section per id, in the order given ⟦criterion 1⟧ | 5 | 2 | 0 | 0 | 0 | 0 | 113 | 48 | 66 | 16830 | 927793 | 169580 | 0.69 | 580 | unknown | 0/5 | nothing-left |  |  | full |
| Each section of the `test-change` prompt also carries, beside each body, the helpers that body calls as `case_identity.called_helpers` finds them: the locked body's as they stood at its own revision, the `HEAD` body's as they stand at `HEAD` ⟦criterion 1⟧ | 5 | 2 | 0 | 0 | 0 | 0 | 90 | 33 | 58 | 12899 | 705189 | 145370 | 0.56 | 381 | unknown | 0/5 | nothing-left |  |  | full |
| `build-verify-prompt.sh test-change` exits 2 naming the id when no earlier step's frozen record holds it ⟦criterion 1⟧ | 5 | 2 | 0 | 0 | 0 | 0 | 108 | 55 | 68 | 16395 | 940387 | 170181 | 0.68 | 463 | unknown | 0/5 | nothing-left |  |  | full |
| `build-verify-prompt.sh test-change` exits 2 naming the id when `HEAD` does not hold the case ⟦criterion 1⟧ | 8 | 3 | 0 | 0 | 0 | 0 | 286 | 79 | 122 | 44576 | 1796091 | 252598 | 1.26 | 974 | unknown | 1/5 | nothing-left |  |  | full |
| `build-verify-prompt.sh test-change` exits 2 naming the id when no revision holds the body its record locked ⟦criterion 1⟧ | 6 | 2 | 0 | 0 | 0 | 0 | 116 | 42 | 68 | 15745 | 845303 | 175143 | 0.84 | 513 | 1/2 | 0/5 | nothing-left |  |  | full |
| `build-verify-prompt.sh test-change` exits 2 when it is given `--step`, whose text is not among the phase's inputs ⟦criterion 1⟧ | 5 | 2 | 0 | 0 | 0 | 0 | 82 | 37 | 56 | 11556 | 616254 | 131797 | 0.51 | 460 | unknown | 0/5 | nothing-left |  |  | full |
| `verify.sh --branch-base <sha> test-change <spec> <id> <id> <id>`, more ids than the four words other phases take, launches one leaf `verify-test-change` over all of them and journals its verdict as a `verdict` event of phase `test-change` ⟦criterion 1⟧ | 2 | 1 | 0 | 0 | 0 | 0 | 62 | 24 | 40 | 9040 | 968238 | 101460 | 0.44 | 196 | unknown | unknown | unknown |  |  | pin |
| Launched as `supervise.sh verdict-test-change run-verdict.sh … test-change <spec> <id>`, the verdict's exit code lands in `.tdd/verdict-test-change.exit` (a medium case, real processes, a stub leaf and a prompt template of the case's own; the steps before it make this hold) ⟦criterion 1⟧ | 2 | 1 | 0 | 0 | 0 | 0 | 102 | 41 | 52 | 15768 | 1989114 | 123861 | 0.67 | 259 | unknown | unknown | unknown |  |  | pin |
| `comment.sh <n> test-change <id>…` posts one comment naming each case and carrying the reason in `.tdd/verify-test-change.reason`, its journaled kind `test-change`; the step adds the kind to `veri/event_table.py` and to the two rows of `skills/tdd/JOURNAL.md` a test pins equal to it ⟦criterion 2⟧ | 8 | 3 | 0 | 0 | 0 | 0 | 164 | 59 | 96 | 24206 | 1166644 | 225422 | 0.92 | 941 | unknown | 0/5 | nothing-left |  |  | full |
| `step-close.sh`, when `tests-frozen.sh rerecord-refactored` exits 1 with a `skipped:` line naming a frozen case its stdout refuses, launches `verdict-test-change` over that case as `<file>::<case>`, resolved from the frozen records, and exits 3 `waiting on verdict-test-change` while it runs; an exit 1 naming no case still stops as the committed `test_4029_a_check_clear_commit_or_push_that_is_not_clean_stops_it_with_its_code_and_runs_nothing_later` pins ⟦criterion 2⟧ | 7 | 2 | 1 | 0 | 0 | 0 | 306 | 89 | 136 | 44375 | 3178229 | 430806 | 1.97 | 918 | 1/2 | 0/5 | nothing-left |  |  | full |
| A case a `skipped:` line names but `rerecord-refactored`'s stdout does not refuse is not among the ids `step-close.sh` sends to `verdict-test-change` ⟦criterion 2⟧ | 5 | 2 | 0 | 0 | 0 | 0 | 95 | 36 | 62 | 13344 | 820981 | 176649 | 0.66 | 439 | unknown | 0/5 | nothing-left |  |  | full |
| `step-close.sh` called again by the same conductor while `verdict-test-change` runs waits for that leaf and launches no second one ⟦criterion 2⟧ | 5 | 2 | 0 | 0 | 0 | 0 | 102 | 46 | 66 | 14647 | 944090 | 200468 | 0.74 | 441 | unknown | 0/5 | nothing-left |  |  | full |
| On verdict 0 `step-close.sh` runs `tests-frozen.sh rerecord-approved` with the verifier's reason as `--approval` and the judged ids, and goes on to the clear and the commit ⟦criterion 2⟧ | 5 | 2 | 0 | 0 | 0 | 0 | 129 | 49 | 68 | 19723 | 1006370 | 193188 | 0.78 | 688 | unknown | 0/5 | nothing-left |  |  | full |
| A `verdict-test-change` that exits 2 stops `step-close.sh` with exit 2, re-recording and clearing nothing ⟦criterion 2⟧ | 5 | 2 | 0 | 0 | 0 | 0 | 89 | 32 | 56 | 12639 | 620977 | 138697 | 0.54 | 466 | unknown | 0/5 | nothing-left |  |  | full |
| After that `rerecord-approved`, and before the clear, `step-close.sh` runs `rerecord-refactored` again, so the other cases its exit 1 restored are re-recorded too ⟦criterion 2⟧ | 10 | 3 | 1 | 0 | 0 | 0 | 216 | 73 | 116 | 30186 | 1457575 | 334211 | 1.50 | 954 | 1/2 | 0/5 | nothing-left |  |  | full |
| On verdict 0 `step-close.sh` posts `comment.sh <n> test-change` with the judged ids once `rerecord-approved` has exited 0 ⟦criterion 2⟧ | 5 | 2 | 0 | 0 | 0 | 0 | 84 | 33 | 52 | 12189 | 631620 | 165311 | 0.60 | 426 | unknown | 0/5 | nothing-left |  |  | full |
| A `rerecord-approved` that exits 2 stops `step-close.sh` with exit 2, posting no `test-change` comment and clearing nothing ⟦criterion 2⟧ | 2 | 1 | 0 | 0 | 0 | 0 | 41 | 18 | 32 | 6204 | 444432 | 68085 | 0.28 | 197 | unknown | unknown | unknown |  |  | pin |
| On a real git repository with real frozen records, `run-step.sh <n> --from step-close` after a refactor changed a locked Python case that asserts only through a `check(...)` helper takes a stub verifier's PASS, re-records the case and ends on its `next=` line, and `tests-frozen.sh check-earlier` then exits 0 (a medium case, real processes, a prompt template of the case's own; the steps before it make this hold) ⟦criterion 2⟧ | 2 | 1 | 0 | 0 | 0 | 0 | 105 | 34 | 50 | 15041 | 1733508 | 145501 | 0.69 | 251 | unknown | unknown | unknown |  |  | pin |
| `run-step.sh`, when `step-close.sh` exits 1 leaving a refactor-half rejected record that names the step, calls `revise.sh <n> refactor`, then `refactor-half.sh` and `step-close.sh` again ⟦criterion 3⟧ | 5 | 2 | 0 | 0 | 0 | 0 | 128 | 41 | 62 | 18456 | 909492 | 188581 | 0.75 | 500 | unknown | 0/5 | nothing-left |  |  | full |
| When `step-close.sh` exits 1 leaving no rejected record, `run-step.sh` calls no `revise.sh` and ends on the `seam=step-close code=1` line, as today ⟦passes-at-base⟧ ⟦criterion 3⟧ | 2 | 1 | 0 | 0 | 0 | 0 | 40 | 16 | 30 | 5913 | 478735 | 65967 | 0.27 | 216 | unknown | unknown | unknown |  |  | pin |
| `run-step.sh` called again while the `revise.sh <n> refactor` a step-close REJECT started is still waiting goes back to that revise, never to `step-close.sh` ⟦criterion 3⟧ | 2 | 1 | 0 | 0 | 0 | 0 | 59 | 22 | 36 | 8608 | 702683 | 91503 | 0.39 | 179 | unknown | unknown | unknown |  |  | pin |
| `build_develop_prompt.py` adds, on a revise-refactor prompt whose reason file holds `TEST_CHANGE: <file>::<case>` lines and on no other prompt, one sentence of its own right after the TEST_REWRITE fragment, saying the leaf may edit those named cases and the helpers they call, only to put the lost check back; `_develop-test-rewrite-none.md` is still the fragment picked, and no file under `skills/tdd/scripts/prompts/` changes ⟦diff-checked⟧ ⟦criterion 3⟧ | 2 | 1 | 0 | 0 | 0 | 0 | 41 | 16 | 26 | 5902 | 317222 | 61850 | 0.25 | 241 | n/a | n/a | n/a |  |  | full |
| On verdict 1 `step-close.sh` leaves the refactor-half rejected record `revise.sh <n> refactor` starts from (its values rebuilt from the settled refactor-half record, the green record and git) and exits 1 with nothing re-recorded, cleared or committed ⟦criterion 3⟧ | 5 | 2 | 0 | 0 | 0 | 0 | 217 | 72 | 90 | 30525 | 2118013 | 331891 | 1.35 | 592 | unknown | 0/5 | nothing-left |  |  | full |
| On verdict 1 `step-close.sh` writes the verifier's reason to `.tdd/verify-refactor.reason` with one `TEST_CHANGE: <file>::<case>` line per judged case, so the revise loop starts with it ⟦criterion 3⟧ | 5 | 2 | 0 | 0 | 0 | 0 | 101 | 37 | 54 | 15044 | 829304 | 185795 | 0.70 | 499 | unknown | 0/5 | nothing-left |  |  | full |
| A test-change REJECT spends `REVISE_BUDGET` as a verify-refactor REJECT does: with the budget's attempts already marked for the step, `run-step.sh <n> --from step-close` ends on `revise.sh`'s `budget` stop, which REVISE.md bails `revise-exhausted`, and launches no revise leaf ⟦criterion 3⟧ | 2 | 1 | 0 | 0 | 0 | 0 | 90 | 25 | 40 | 12537 | 1151998 | 125027 | 0.55 | 224 | unknown | unknown | unknown |  |  | pin |
| The `uncovered_spec=` values the settled refactor-half record held before a test-change REJECT are still in it after the revise's PASS ⟦criterion 3⟧ | 2 | 1 | 0 | 0 | 0 | 0 | 97 | 27 | 38 | 14250 | 819462 | 143057 | 0.58 | unknown | unknown | unknown | unknown |  |  | already-satisfied |

The figure comparable across runs is turns, the same measurement on any model; dollars are not comparable, the same measurement only at the same VERI_MODEL, VERI_MODEL_DEVELOPER, VERI_MODEL_VERIFIER, VERI_MODEL_REVISE and VERI_MODEL_REVISE_GREEN.

#### By refactor pass

| step | pass | refactor | stopped | verdict | revise | wall s | $ |
| --- | ---: | ---: | --- | --- | ---: | ---: | ---: |
| `build-verify-prompt.sh --branch-base <sha> test-change <spec> <file>::<case>` fills the template's TEST_CHANGES slot, for that phase alone, with a section holding the locked body (the body in the file's history whose digest an earlier step's frozen record holds) and the body at `HEAD`, and no commit subject; the case points `PROMPTS` at a template of its own, since the real template comes with its skill-edit step, so `test-change` stays out of the `PHASES`, `INTERFACE_PHASES` and `VERIFY_ONLY_PHASES` tuples that `test_rendered_prompt_script_paths.py` renders ⟦criterion 1⟧ | 1 | 0/5 | nothing-left | skipped | 0 | 27 | 0.15 |
| Given several ids, more than the four words other phases take, the `test-change` prompt holds one section per id, in the order given ⟦criterion 1⟧ | 1 | 0/5 | nothing-left | skipped | 0 | 19 | 0.12 |
| Each section of the `test-change` prompt also carries, beside each body, the helpers that body calls as `case_identity.called_helpers` finds them: the locked body's as they stood at its own revision, the `HEAD` body's as they stand at `HEAD` ⟦criterion 1⟧ | 1 | 0/5 | nothing-left | skipped | 0 | 19 | 0.11 |
| `build-verify-prompt.sh test-change` exits 2 naming the id when no earlier step's frozen record holds it ⟦criterion 1⟧ | 1 | 0/5 | nothing-left | skipped | 0 | 26 | 0.15 |
| `build-verify-prompt.sh test-change` exits 2 naming the id when `HEAD` does not hold the case ⟦criterion 1⟧ | 1 | 1/5 | nothing-left | PASS | 0 | 124 | 0.27 |
| `build-verify-prompt.sh test-change` exits 2 naming the id when no revision holds the body its record locked ⟦criterion 1⟧ | 1 | 0/5 | nothing-left | skipped | 0 | 15 | 0.09 |
| `build-verify-prompt.sh test-change` exits 2 when it is given `--step`, whose text is not among the phase's inputs ⟦criterion 1⟧ | 1 | 0/5 | nothing-left | skipped | 0 | 19 | 0.09 |
| `comment.sh <n> test-change <id>…` posts one comment naming each case and carrying the reason in `.tdd/verify-test-change.reason`, its journaled kind `test-change`; the step adds the kind to `veri/event_table.py` and to the two rows of `skills/tdd/JOURNAL.md` a test pins equal to it ⟦criterion 2⟧ | 1 | 0/5 | nothing-left | skipped | 0 | 16 | 0.10 |
| `step-close.sh`, when `tests-frozen.sh rerecord-refactored` exits 1 with a `skipped:` line naming a frozen case its stdout refuses, launches `verdict-test-change` over that case as `<file>::<case>`, resolved from the frozen records, and exits 3 `waiting on verdict-test-change` while it runs; an exit 1 naming no case still stops as the committed `test_4029_a_check_clear_commit_or_push_that_is_not_clean_stops_it_with_its_code_and_runs_nothing_later` pins ⟦criterion 2⟧ | 1 | 0/5 | nothing-left | skipped | 0 | 25 | 0.13 |
| A case a `skipped:` line names but `rerecord-refactored`'s stdout does not refuse is not among the ids `step-close.sh` sends to `verdict-test-change` ⟦criterion 2⟧ | 1 | 0/5 | nothing-left | skipped | 0 | 17 | 0.10 |
| `step-close.sh` called again by the same conductor while `verdict-test-change` runs waits for that leaf and launches no second one ⟦criterion 2⟧ | 1 | 0/5 | nothing-left | skipped | 0 | 19 | 0.12 |
| On verdict 0 `step-close.sh` runs `tests-frozen.sh rerecord-approved` with the verifier's reason as `--approval` and the judged ids, and goes on to the clear and the commit ⟦criterion 2⟧ | 1 | 0/5 | nothing-left | skipped | 0 | 16 | 0.10 |
| A `verdict-test-change` that exits 2 stops `step-close.sh` with exit 2, re-recording and clearing nothing ⟦criterion 2⟧ | 1 | 0/5 | nothing-left | skipped | 0 | 15 | 0.09 |
| After that `rerecord-approved`, and before the clear, `step-close.sh` runs `rerecord-refactored` again, so the other cases its exit 1 restored are re-recorded too ⟦criterion 2⟧ | 1 | 0/5 | nothing-left | skipped | 0 | 16 | 0.11 |
| On verdict 0 `step-close.sh` posts `comment.sh <n> test-change` with the judged ids once `rerecord-approved` has exited 0 ⟦criterion 2⟧ | 1 | 0/5 | nothing-left | skipped | 0 | 20 | 0.16 |
| `run-step.sh`, when `step-close.sh` exits 1 leaving a refactor-half rejected record that names the step, calls `revise.sh <n> refactor`, then `refactor-half.sh` and `step-close.sh` again ⟦criterion 3⟧ | 1 | 0/5 | nothing-left | skipped | 0 | 26 | 0.12 |
| On verdict 1 `step-close.sh` leaves the refactor-half rejected record `revise.sh <n> refactor` starts from (its values rebuilt from the settled refactor-half record, the green record and git) and exits 1 with nothing re-recorded, cleared or committed ⟦criterion 3⟧ | 1 | 0/5 | nothing-left | skipped | 0 | 21 | 0.16 |
| On verdict 1 `step-close.sh` writes the verifier's reason to `.tdd/verify-refactor.reason` with one `TEST_CHANGE: <file>::<case>` line per judged case, so the revise loop starts with it ⟦criterion 3⟧ | 1 | 0/5 | nothing-left | skipped | 0 | 18 | 0.11 |

#### Refactor totals

| step | passes | transforms | landed nothing | stopped |
| --- | ---: | ---: | ---: | --- |
| `build-verify-prompt.sh --branch-base <sha> test-change <spec> <file>::<case>` fills the template's TEST_CHANGES slot, for that phase alone, with a section holding the locked body (the body in the file's history whose digest an earlier step's frozen record holds) and the body at `HEAD`, and no commit subject; the case points `PROMPTS` at a template of its own, since the real template comes with its skill-edit step, so `test-change` stays out of the `PHASES`, `INTERFACE_PHASES` and `VERIFY_ONLY_PHASES` tuples that `test_rendered_prompt_script_paths.py` renders ⟦criterion 1⟧ | 1 | 0 | 1 | nothing-left 1 |
| Given several ids, more than the four words other phases take, the `test-change` prompt holds one section per id, in the order given ⟦criterion 1⟧ | 1 | 0 | 1 | nothing-left 1 |
| Each section of the `test-change` prompt also carries, beside each body, the helpers that body calls as `case_identity.called_helpers` finds them: the locked body's as they stood at its own revision, the `HEAD` body's as they stand at `HEAD` ⟦criterion 1⟧ | 1 | 0 | 1 | nothing-left 1 |
| `build-verify-prompt.sh test-change` exits 2 naming the id when no earlier step's frozen record holds it ⟦criterion 1⟧ | 1 | 0 | 1 | nothing-left 1 |
| `build-verify-prompt.sh test-change` exits 2 naming the id when `HEAD` does not hold the case ⟦criterion 1⟧ | 1 | 1 | 0 | nothing-left 1 |
| `build-verify-prompt.sh test-change` exits 2 naming the id when no revision holds the body its record locked ⟦criterion 1⟧ | 1 | 0 | 1 | nothing-left 1 |
| `build-verify-prompt.sh test-change` exits 2 when it is given `--step`, whose text is not among the phase's inputs ⟦criterion 1⟧ | 1 | 0 | 1 | nothing-left 1 |
| `comment.sh <n> test-change <id>…` posts one comment naming each case and carrying the reason in `.tdd/verify-test-change.reason`, its journaled kind `test-change`; the step adds the kind to `veri/event_table.py` and to the two rows of `skills/tdd/JOURNAL.md` a test pins equal to it ⟦criterion 2⟧ | 1 | 0 | 1 | nothing-left 1 |
| `step-close.sh`, when `tests-frozen.sh rerecord-refactored` exits 1 with a `skipped:` line naming a frozen case its stdout refuses, launches `verdict-test-change` over that case as `<file>::<case>`, resolved from the frozen records, and exits 3 `waiting on verdict-test-change` while it runs; an exit 1 naming no case still stops as the committed `test_4029_a_check_clear_commit_or_push_that_is_not_clean_stops_it_with_its_code_and_runs_nothing_later` pins ⟦criterion 2⟧ | 1 | 0 | 1 | nothing-left 1 |
| A case a `skipped:` line names but `rerecord-refactored`'s stdout does not refuse is not among the ids `step-close.sh` sends to `verdict-test-change` ⟦criterion 2⟧ | 1 | 0 | 1 | nothing-left 1 |
| `step-close.sh` called again by the same conductor while `verdict-test-change` runs waits for that leaf and launches no second one ⟦criterion 2⟧ | 1 | 0 | 1 | nothing-left 1 |
| On verdict 0 `step-close.sh` runs `tests-frozen.sh rerecord-approved` with the verifier's reason as `--approval` and the judged ids, and goes on to the clear and the commit ⟦criterion 2⟧ | 1 | 0 | 1 | nothing-left 1 |
| A `verdict-test-change` that exits 2 stops `step-close.sh` with exit 2, re-recording and clearing nothing ⟦criterion 2⟧ | 1 | 0 | 1 | nothing-left 1 |
| After that `rerecord-approved`, and before the clear, `step-close.sh` runs `rerecord-refactored` again, so the other cases its exit 1 restored are re-recorded too ⟦criterion 2⟧ | 1 | 0 | 1 | nothing-left 1 |
| On verdict 0 `step-close.sh` posts `comment.sh <n> test-change` with the judged ids once `rerecord-approved` has exited 0 ⟦criterion 2⟧ | 1 | 0 | 1 | nothing-left 1 |
| `run-step.sh`, when `step-close.sh` exits 1 leaving a refactor-half rejected record that names the step, calls `revise.sh <n> refactor`, then `refactor-half.sh` and `step-close.sh` again ⟦criterion 3⟧ | 1 | 0 | 1 | nothing-left 1 |
| On verdict 1 `step-close.sh` leaves the refactor-half rejected record `revise.sh <n> refactor` starts from (its values rebuilt from the settled refactor-half record, the green record and git) and exits 1 with nothing re-recorded, cleared or committed ⟦criterion 3⟧ | 1 | 0 | 1 | nothing-left 1 |
| On verdict 1 `step-close.sh` writes the verifier's reason to `.tdd/verify-refactor.reason` with one `TEST_CHANGE: <file>::<case>` line per judged case, so the revise loop starts with it ⟦criterion 3⟧ | 1 | 0 | 1 | nothing-left 1 |
| issue | 18 | 1 | 17 | nothing-left 18 |

#### Test-command seconds, by tier

| tier | run 1 s | run 2 s | run 3 s | run 4 s | run 5 s | run 6 s | run 7 s | run 8 s | run 9 s | run 10 s | run 11 s | run 12 s | run 13 s | run 14 s | run 15 s | run 16 s | run 17 s | run 18 s | run 19 s | run 20 s | run 21 s | run 22 s | run 23 s | run 24 s | run 25 s | run 26 s | run 27 s | run 28 s | run 29 s | run 30 s | run 31 s | run 32 s | run 33 s | run 34 s | run 35 s | run 36 s | run 37 s | run 38 s | run 39 s | run 40 s | run 41 s | run 42 s | run 43 s | run 44 s | run 45 s | run 46 s | run 47 s | run 48 s | run 49 s | run 50 s | run 51 s | run 52 s | run 53 s | run 54 s | run 55 s | run 56 s | run 57 s | run 58 s | run 59 s | run 60 s | run 61 s | run 62 s | run 63 s | run 64 s | run 65 s | run 66 s | run 67 s | run 68 s | run 69 s | run 70 s | run 71 s | run 72 s | run 73 s | run 74 s | run 75 s | run 76 s | run 77 s | run 78 s | run 79 s | run 80 s | run 81 s | run 82 s | run 83 s | run 84 s | run 85 s | run 86 s | run 87 s | run 88 s | run 89 s | run 90 s | run 91 s | run 92 s | run 93 s | run 94 s | run 95 s | run 96 s | run 97 s | run 98 s | run 99 s | run 100 s | run 101 s | run 102 s | run 103 s | run 104 s | run 105 s | run 106 s | run 107 s | run 108 s | run 109 s | run 110 s | run 111 s | run 112 s | run 113 s | run 114 s | run 115 s | run 116 s | run 117 s | run 118 s | run 119 s | run 120 s | run 121 s | run 122 s | run 123 s | run 124 s |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| changed | 12 | 11 | 20 | 39 | 0 | 10 | 10 | 35 | 124 | 34 | 10 | 10 | 10 | 12 | 0 | 10 | 10 | 20 | 38 | 21 | 11 | 10 | 21 | 20 | 39 | 20 | 18 | 35 | 21 | 12 | 11 | 10 | 11 | 11 | 0 | 10 | 10 | 21 | 39 | 21 | 10 | 10 | 9 | 9 | 10 | 11 | 10 | 21 | 10 | 10 | 21 | 43 | 21 | 13 | 10 | 11 | 16 | 10 | 10 | 14 | 0 | 10 | 11 | 10 | 16 | 0 | 9 | 10 | 10 | 13 | 0 | 10 | 10 | 10 | 15 | 0 | 12 | 10 | 10 | 14 | 0 | 10 | 10 | 10 | 13 | 0 | 11 | 11 | 11 | 11 | 14 | 0 | 10 | 7 | 11 | 12 | 0 | 11 | 10 | 10 | 10 | 11 | 10 | 11 | 16 | 0 | 10 | 10 | 7 | 13 | 47 | 10 | 10 | 11 | 17 | 0 | 10 | 10 | 11 | 18 | 11 | 11 | 10 | 3 |
| fast | 43 | 85 | 0 | 44 | 73 | 0 | 43 | 73 | 0 | 42 | 71 | 0 | 43 | 43 | 71 | 0 | 43 | 44 | 86 | 0 | 42 | 73 | 0 | 46 | 44 | 75 | 0 | 47 | 91 | 0 | 43 | 73 | 0 | 45 | 75 | 0 | 44 | 72 | 0 | 44 | 75 | 0 | 44 | 88 | 0 | 46 | 74 | 0 | 44 | 44 | 76 | 0 | 43 | 73 | 0 | 47 | 77 | 0 | 44 | 43 | 44 | 77 | 0 | 48 | 76 | 0 |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |
| target | 3 | 3 | 3 | 3 | 3 | 2 | 2 | 3 | 3 | 3 | 3 | 3 | 3 | 3 | 3 | 3 | 3 | 2 | 3 | 3 | 6 | 5 | 3 | 3 | 3 | 3 | 3 | 3 | 3 | 3 | 3 | 3 | 3 |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |

#### Stages

| stage | runs | ok | failed | no answer | nothing | unended | wall s |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| preflight | 8 | 7 | 0 | 0 | 1 | 0 | 1646 |
| baseline | 8 | 7 | 0 | 0 | 1 | 0 | 1450 |
| rebase | 8 | 4 | 0 | 3 | 1 | 0 | 33 |
| plan | 1 | 1 | 0 | 0 | 0 | 0 | 60 |
| push | 49 | 49 | 0 | 0 | 0 | 0 | 91 |
| draft-pr | 1 | 1 | 0 | 0 | 0 | 0 | 2 |
| refactor-loop | 18 | 18 | 0 | 0 | 0 | 0 | 1175 |

#### Total

| run | turns | input | output | cache read | cache creation | $ |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| total | 1514 | 2264 | 635449 | 50989493 | 6019660 | 39.42 (estimate) |

Not counted: the CI wait after readying and `pr-finish.sh`, which run after this report is committed.

#### Green rejects

| step | attempt | route | check | reason |
| --- | ---: | --- | ---: | --- |
| `step-close.sh`, when `tests-frozen.sh rerecord-refactored` exits 1 with a `skipped:` line naming a frozen case its stdout refuses, launches `verdict-test-change` over that case as `<file>::<case>`, resolved from the frozen records, and exits 3 `waiting on verdict-test-change` while it runs; an exit 1 naming no case still stops as the committed `test_4029_a_check_clear_commit_or_push_that_is_not_clean_stops_it_with_its_code_and_runs_nothing_later` pins ⟦criterion 2⟧ | 1 | revise | 3 | Tests are green, but `step_close.py` `checks()` launches `verdict-test-change` and exits 3 on `rerecord-refactored` exit 2 (any non-zero code) when stderr holds a `skipped:` line, instead of stopping with exit 2 (`rerecord-failed`); only exit 1 may launch the verifier. |
| After that `rerecord-approved`, and before the clear, `step-close.sh` runs `rerecord-refactored` again, so the other cases its exit 1 restored are re-recorded too ⟦criterion 2⟧ | 1 | revise |  | The target test, `make unit` and the affected test files are green, but `skills/tdd/scripts/veri/step_close.py:189` discards the second `rerecord-refactored`'s exit code (flagged by `discarded-exit.sh`), so an exit 1 or 2 there still goes on to clear and commit, and the spec does not say that failure is ignored. |

Green rejects by route: revise 2
Green rejects by check: 3 1, unnamed 1

#### Launch cost, by role

| role | model | leaves | first-turn cache creation | first-turn cache read | first-turn input |
| --- | --- | ---: | ---: | ---: | ---: |
| verifier | claude-sonnet-5-6 | 55 | 549883 | 366841 | 110 |
| developer | claude-sonnet-5-6 | 69 | 746530 | 466818 | 138 |
| developer | claude-opus-5-6 | 3 | 50564 | 0 | 6 |
| author | claude-sonnet-5-6 | 4 | 46277 | 16766 | 8 |
| grader | claude-sonnet-5-5 | 5 | 39735 | 18080 | 10 |

Gradings: 2, PASS 1, REJECT 1, cost $0.12, efforts default
