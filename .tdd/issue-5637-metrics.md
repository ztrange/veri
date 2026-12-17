### 📊 Metrics — issue 5637

Wall time for the issue: 614 s, from the last `resume`, or the first event of the log when there is none, to the mark that ended the run.
Seconds the machine was not running inside that span: 0 s, excluded from it.
Steps done: 9 of 10 planned.
Outcome: the run landed — its draft PR is https://github.com/ztrange/veri/pull/5651.
Lane: ready-for-agent
Suite flakes: skills/tdd/scripts/tests/py/test_pytest_leg_idle_process.py, skills/tdd/scripts/tests/py/test_supervise_process.py.
Cost is every leaf of the run, and the conductor own spending.
Conductor own spending: $14.18 over 236 turns, in 11 sessions, on opus (estimate).
The Conductor own spending figure is estimated: the output tokens of a session without a result record are not yet known.
Conductor context: first turn 79401 tokens, largest 125702 tokens
Conductor context: first turn 79401 tokens, largest 116796 tokens
Conductor context: first turn 79400 tokens, largest 114016 tokens
Conductor context: first turn 79401 tokens, largest 125175 tokens
Conductor context: first turn 79402 tokens, largest 123411 tokens
Conductor context: first turn 79401 tokens, largest 112645 tokens
Conductor context: first turn 79401 tokens, largest 128776 tokens
Conductor context: first turn 79408 tokens, largest 95273 tokens
Conductor context: first turn 79409 tokens, largest 89451 tokens
Conductor context: first turn 79411 tokens, largest 115991 tokens
Conductor context: first turn 79409 tokens, largest 116173 tokens
The per-turn dollars are estimated: each turn's non-output usage priced, plus a share of the result record's remaining cost.

#### Conductor per turn

| turn | dollars | context |
| --- | ---: | ---: |
| 1 | $0.47 | 79401 |
| 2 | $0.04 | 80670 |
| 3 | $0.05 | 83721 |
| 4 | $0.03 | 84391 |
| 5 | $0.08 | 90959 |
| 6 | $0.07 | 96658 |
| 7 | $0.05 | 99198 |
| 8 | $0.05 | 101282 |
| 9 | $0.05 | 103870 |
| 10 | $0.04 | 105257 |
| 11 | $0.04 | 106201 |
| 12 | $0.05 | 108024 |
| 13 | $0.06 | 111845 |
| 14 | $0.04 | 112590 |
| 15 | $0.09 | 119889 |
| 16 | $0.05 | 122020 |
| 17 | $0.06 | 124995 |
| 18 | $0.04 | 125702 |
| 19 | $0.47 | 79401 |
| 20 | $0.02 | 79666 |
| 21 | $0.05 | 83426 |
| 22 | $0.09 | 91153 |
| 23 | $0.03 | 91431 |
| 24 | $0.02 | 91786 |
| 25 | $0.04 | 92737 |
| 26 | $0.05 | 95611 |
| 27 | $0.05 | 99251 |
| 28 | $0.06 | 103672 |
| 29 | $0.04 | 104297 |
| 30 | $0.03 | 104765 |
| 31 | $0.03 | 105211 |
| 32 | $0.03 | 105629 |
| 33 | $0.03 | 106237 |
| 34 | $0.04 | 106685 |
| 35 | $0.03 | 107386 |
| 36 | $0.03 | 107991 |
| 37 | $0.04 | 109357 |
| 38 | $0.04 | 110008 |
| 39 | $0.04 | 112039 |
| 40 | $0.03 | 112377 |
| 41 | $0.04 | 112904 |
| 42 | $0.04 | 114279 |
| 43 | $0.03 | 114576 |
| 44 | $0.03 | 114978 |
| 45 | $0.04 | 115402 |
| 46 | $0.03 | 115996 |
| 47 | $0.04 | 116796 |
| 48 | $0.47 | 79400 |
| 49 | $0.03 | 80607 |
| 50 | $0.02 | 81145 |
| 51 | $0.09 | 89515 |
| 52 | $0.03 | 89938 |
| 53 | $0.08 | 96929 |
| 54 | $0.03 | 97420 |
| 55 | $0.06 | 101408 |
| 56 | $0.03 | 102155 |
| 57 | $0.04 | 103073 |
| 58 | $0.06 | 107768 |
| 59 | $0.04 | 108383 |
| 60 | $0.03 | 108933 |
| 61 | $0.03 | 109742 |
| 62 | $0.04 | 110082 |
| 63 | $0.03 | 110670 |
| 64 | $0.05 | 113291 |
| 65 | $0.03 | 114016 |
| 66 | $0.47 | 79401 |
| 67 | $0.03 | 80618 |
| 68 | $0.05 | 84015 |
| 69 | $0.07 | 90737 |
| 70 | $0.04 | 92372 |
| 71 | $0.03 | 93253 |
| 72 | $0.03 | 94123 |
| 73 | $0.07 | 98674 |
| 74 | $0.03 | 99313 |
| 75 | $0.03 | 99704 |
| 76 | $0.03 | 100174 |
| 77 | $0.03 | 101203 |
| 78 | $0.04 | 102394 |
| 79 | $0.03 | 102628 |
| 80 | $0.03 | 103327 |
| 81 | $0.04 | 104974 |
| 82 | $0.03 | 105525 |
| 83 | $0.06 | 109732 |
| 84 | $0.04 | 111268 |
| 85 | $0.04 | 112342 |
| 86 | $0.04 | 113595 |
| 87 | $0.04 | 115014 |
| 88 | $0.03 | 115788 |
| 89 | $0.04 | 116063 |
| 90 | $0.03 | 116252 |
| 91 | $0.07 | 121292 |
| 92 | $0.03 | 121958 |
| 93 | $0.05 | 124524 |
| 94 | $0.04 | 125175 |
| 95 | $0.47 | 79402 |
| 96 | $0.03 | 80620 |
| 97 | $0.03 | 81191 |
| 98 | $0.05 | 84872 |
| 99 | $0.04 | 86644 |
| 100 | $0.07 | 92333 |
| 101 | $0.04 | 94771 |
| 102 | $0.06 | 98723 |
| 103 | $0.03 | 99106 |
| 104 | $0.04 | 100106 |
| 105 | $0.04 | 102049 |
| 106 | $0.03 | 102625 |
| 107 | $0.06 | 106178 |
| 108 | $0.04 | 107493 |
| 109 | $0.03 | 107944 |
| 110 | $0.07 | 112999 |
| 111 | $0.03 | 113666 |
| 112 | $0.04 | 114537 |
| 113 | $0.03 | 115002 |
| 114 | $0.05 | 116485 |
| 115 | $0.03 | 117027 |
| 116 | $0.05 | 118849 |
| 117 | $0.03 | 119414 |
| 118 | $0.06 | 122385 |
| 119 | $0.03 | 122646 |
| 120 | $0.04 | 123411 |
| 121 | $0.47 | 79401 |
| 122 | $0.03 | 80650 |
| 123 | $0.06 | 84428 |
| 124 | $0.03 | 86045 |
| 125 | $0.05 | 88034 |
| 126 | $0.04 | 90737 |
| 127 | $0.04 | 91627 |
| 128 | $0.05 | 95048 |
| 129 | $0.05 | 97905 |
| 130 | $0.03 | 98453 |
| 131 | $0.05 | 100765 |
| 132 | $0.06 | 104261 |
| 133 | $0.03 | 104872 |
| 134 | $0.03 | 105457 |
| 135 | $0.04 | 106545 |
| 136 | $0.05 | 108371 |
| 137 | $0.05 | 111942 |
| 138 | $0.04 | 112645 |
| 139 | $0.47 | 79401 |
| 140 | $0.02 | 79693 |
| 141 | $0.03 | 80256 |
| 142 | $0.06 | 84232 |
| 143 | $0.05 | 87688 |
| 144 | $0.05 | 90959 |
| 145 | $0.05 | 93296 |
| 146 | $0.03 | 93914 |
| 147 | $0.03 | 94251 |
| 148 | $0.05 | 96571 |
| 149 | $0.07 | 101737 |
| 150 | $0.03 | 102478 |
| 151 | $0.03 | 103179 |
| 152 | $0.04 | 103674 |
| 153 | $0.03 | 104053 |
| 154 | $0.03 | 104680 |
| 155 | $0.04 | 105659 |
| 156 | $0.04 | 107204 |
| 157 | $0.04 | 107939 |
| 158 | $0.04 | 109428 |
| 159 | $0.03 | 109979 |
| 160 | $0.04 | 110146 |
| 161 | $0.03 | 110381 |
| 162 | $0.06 | 114431 |
| 163 | $0.04 | 115056 |
| 164 | $0.04 | 116970 |
| 165 | $0.07 | 120605 |
| 166 | $0.04 | 121681 |
| 167 | $0.06 | 125009 |
| 168 | $0.04 | 126102 |
| 169 | $0.04 | 126778 |
| 170 | $0.04 | 127872 |
| 171 | $0.04 | 128363 |
| 172 | $0.03 | 128776 |
| 173 | $0.47 | 79408 |
| 174 | $0.03 | 80439 |
| 175 | $0.04 | 82619 |
| 176 | $0.03 | 84374 |
| 177 | $0.05 | 87748 |
| 178 | $0.06 | 91264 |
| 179 | $0.05 | 94745 |
| 180 | $0.03 | 95273 |
| 181 | $0.47 | 79409 |
| 182 | $0.02 | 79707 |
| 183 | $0.05 | 83232 |
| 184 | $0.04 | 85426 |
| 185 | $0.05 | 88678 |
| 186 | $0.03 | 89451 |
| 187 | $0.46 | 79411 |
| 188 | $0.03 | 80459 |
| 189 | $0.05 | 83765 |
| 190 | $0.04 | 85374 |
| 191 | $0.10 | 95208 |
| 192 | $0.05 | 98432 |
| 193 | $0.03 | 98928 |
| 194 | $0.04 | 100372 |
| 195 | $0.03 | 101208 |
| 196 | $0.03 | 101521 |
| 197 | $0.02 | 101753 |
| 198 | $0.04 | 102500 |
| 199 | $0.02 | 102807 |
| 200 | $0.03 | 103322 |
| 201 | $0.04 | 104221 |
| 202 | $0.03 | 104982 |
| 203 | $0.03 | 105196 |
| 204 | $0.06 | 109977 |
| 205 | $0.05 | 112571 |
| 206 | $0.05 | 115193 |
| 207 | $0.04 | 115991 |
| 208 | $0.46 | 79409 |
| 209 | $0.02 | 79684 |
| 210 | $0.04 | 83039 |
| 211 | $0.04 | 85636 |
| 212 | $0.07 | 91764 |
| 213 | $0.03 | 92685 |
| 214 | $0.03 | 94536 |
| 215 | $0.03 | 95373 |
| 216 | $0.03 | 97047 |
| 217 | $0.02 | 97548 |
| 218 | $0.03 | 98252 |
| 219 | $0.02 | 98527 |
| 220 | $0.02 | 98827 |
| 221 | $0.02 | 99113 |
| 222 | $0.02 | 99428 |
| 223 | $0.02 | 100061 |
| 224 | $0.03 | 100946 |
| 225 | $0.03 | 102167 |
| 226 | $0.03 | 103244 |
| 227 | $0.04 | 105682 |
| 228 | $0.05 | 109065 |
| 229 | $0.03 | 109640 |
| 230 | $0.05 | 112642 |
| 231 | $0.03 | 113010 |
| 232 | $0.03 | 114318 |
| 233 | $0.04 | 116173 |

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
| between | 216 | 13.46 |
| preflight | 3 | 0.09 |
| plan | 8 | 0.43 |
| untimed | 3 | 0.00 |
| adjudicate-tests-frozen-refused | 1 | 0.03 |
| push | 3 | 0.11 |
| grade-prose | 1 | 0.03 |
| rebase | 1 | 0.03 |

Models requested: VERI_MODEL unset, VERI_MODEL_DEVELOPER unset, VERI_MODEL_VERIFIER unset, VERI_MODEL_REVISE unset, VERI_MODEL_REVISE_GREEN unset, VERI_EFFORT_VERIFIER unset; models that answered: claude-opus-5-5, claude-sonnet-5-5.

#### By phase

| phase | attempts | PASS | REJECT | kills | wall s | API s | turns | input | output | cache read | cache creation | $ |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| plan | 5 | 5 | 0 | 0 | 54 | 44 | 7 | 14 | 5429 | 86886 | 155380 | 0.45 |
| diff | 5 | 3 | 0 | 0 | 444 | 48 | 21 | 40 | 6229 | 307323 | 76636 | 0.28 |
| red | 8 | 1 | 1 | 0 | 428 | 103 | 44 | 84 | 14755 | 712411 | 134351 | 0.64 |
| green | 2 | 1 | 0 | 0 | 360 | 36 | 17 | 28 | 5146 | 254594 | 33077 | 0.16 |
| tests-frozen-refused | 1 | 0 | 0 | 0 | 15 | 12 | 3 | 6 | 1225 | 31463 | 19369 | 0.13 |
| refactor | 1 | 0 | 0 | 0 | 6 | 3 | 3 | 6 | 339 | 40839 | 13154 | 0.04 |
| pin | 3 | 3 | 0 | 0 | 54 | 15 | 7 | 14 | 1818 | 77930 | 31177 | 0.10 |
| prose | 4 | 0 | 0 | 0 | 28 | 20 | 4 | 8 | 2286 | 324218 | 318115 | 0.85 |
| skill-edit | 1 | 0 | 0 | 0 | 10 | 8 | 3 | 6 | 675 | 342246 | 163692 | 0.45 |
| trace-rows | 1 | 0 | 0 | 0 | 5 | 3 | 3 | 6 | 405 | 27825 | 7116 | 0.02 |
| contradiction | 3 | 0 | 0 | 0 | 9 | 3 | 3 | 6 | 342 | 3757 | 4994 | 0.02 |
| test-quality | 1 | 0 | 0 | 0 | 11 | 8 | 3 | 6 | 812 | 28935 | 23434 | 0.07 |
| branch | 1 | 1 | 0 | 0 | 94 | 9 | 4 | 8 | 1065 | 48779 | 10231 | 0.04 |

#### REJECT outcomes

| phase | REJECT | caught | flipped | overturned | unresolved | pending | untracked |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| red | 1 | 0 | 0 | 0 | 1 | 0 | 0 |

#### By model

| role | model | attempts | PASS | REJECT | kills | wall s | API s | turns | input | output | cache read | cache creation | $ |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| verifier | claude-sonnet-5-5 | 16 | 14 | 1 | 0 | 728 | 120 | 44 | 84 | 15290 | 515396 | 274316 | 0.89 |
| developer | claude-sonnet-5-5 | 9 | 0 | 0 | 0 | 630 | 116 | 55 | 102 | 16643 | 921693 | 174547 | 0.70 |
| adjudicator | claude-opus-5-5 | 1 | 0 | 0 | 0 | 15 | 12 | 3 | 6 | 1225 | 31463 | 19369 | 0.13 |
| developer | claude-opus-5-5 | 2 | 0 | 0 | 0 | 98 | 33 | 10 | 20 | 4065 | 148433 | 35693 | 0.23 |

#### Rework and waste, by phase

| phase | rework wall s | rework $ | waste wall s | waste $ |
| --- | ---: | ---: | ---: | ---: |
| plan | 0 | 0.00 | 0 | 0.00 |
| diff | 0 | 0.00 | 438 | 0.25 |
| red | 0 | 0.00 | 147 | 0.35 |
| green | 0 | 0.00 | 0 | 0.00 |
| tests-frozen-refused | 0 | 0.00 | 0 | 0.00 |
| refactor | 0 | 0.00 | 0 | 0.00 |
| pin | 0 | 0.00 | 31 | 0.03 |
| prose | 0 | 0.00 | 0 | 0.00 |
| skill-edit | 0 | 0.00 | 0 | 0.00 |
| trace-rows | 0 | 0.00 | 0 | 0.00 |
| contradiction | 0 | 0.00 | 0 | 0.00 |
| test-quality | 0 | 0.00 | 11 | 0.07 |
| branch | 0 | 0.00 | 0 | 0.00 |

#### By step

| step | attempts | PASS | REJECT | kills | retries | no-verdict | API s | turns | input | output | cache read | cache creation | $ | wall s | revise | refactor | stopped | crossed at | split | kind |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | --- | --- | --- | --- | --- | --- | --- |
| Every existing case that reaches the real `owed_ops.record` without faking `github.issue_comments` (in `skills/tdd/scripts/tests/py/unit/test_owed_ops.py`, `test_stack_recover.py`, `test_stack_tag.py`, `test_release_issue.py`, `test_queued_merge_common.py`) fakes it to answer an issue holding no comments, so `record` reading the issue's comments never reaches the real `gh`; test-only, no production change, every assertion kept ⟦diff-checked⟧ | 2 | 1 | 0 | 0 | 0 | 0 | 30 | 12 | 22 | 3993 | 209327 | 38339 | 0.16 | unknown | n/a | n/a | n/a |  |  | full |
| `owed_ops.record` called for an operation the issue already holds as a `veri-owed: <operation>` line from a trusted author with no later `veri-owed-done:` answer posts no second comment, still ensures the `veri-owed` label and adds it to the issue, and returns 0 (a small in-process case with a fake GitHub that keeps the comments) ⟦criterion 1⟧ | 6 | 3 | 0 | 0 | 0 | 0 | 63 | 33 | 60 | 9023 | 512810 | 91123 | 0.37 | unknown | unknown | 0/5 | nothing-left |  |  | full |
| `owed_ops.record` called for a different operation than the one the issue already holds as an undrained trusted `veri-owed:` line posts its own `veri-owed: <operation>` comment and returns 0 ⟦criterion 2⟧ | 2 | 1 | 0 | 0 | 0 | 0 | 16 | 7 | 14 | 2498 | 114238 | 28964 | 0.11 | unknown | unknown | unknown | unknown |  |  | already-satisfied |
| `owed_ops.record` called for an operation the issue holds only as a `veri-owed:` line from an untrusted author posts its `veri-owed: <operation>` comment and returns 0 ⟦criterion 1⟧ | 2 | 1 | 0 | 0 | 0 | 0 | 19 | 10 | 18 | 2913 | 148179 | 29597 | 0.12 | unknown | unknown | unknown | unknown |  |  | pin |
| `owed_ops.record` called for an operation whose earlier trusted `veri-owed:` line was answered by a later `veri-owed-done: <operation>` comment posts a new `veri-owed: <operation>` comment and returns 0 ⟦criterion 2⟧ | 2 | 1 | 0 | 0 | 0 | 0 | 20 | 10 | 18 | 2807 | 145762 | 27294 | 0.11 | unknown | unknown | unknown | unknown |  |  | pin |
| fix the full-suite failure: skills/tdd/scripts/tests/py/unit/test_graded_set.py ⟦suite-repair⟧ ⟦criterion 1⟧ | 3 | 0 | 1 | 0 | 0 | 0 | 42 | 13 | 26 | 5214 | 185419 | 46134 | 0.27 | unknown | 1/2 | unknown | unknown |  |  | full |
| The branch adds no `## skills/tdd/SCRIPTS.md` list to `skills/tdd/REQUIREMENTS.md` and no `skills/tdd/SCRIPTS.md` line to `skills/tdd/GRADED` (the issue no longer states a SCRIPTS.md requirement, and SCRIPTS.md is outside the graded set), while the `owed-ops.sh` entry of `skills/tdd/SCRIPTS.md` keeps its new wording; `test_graded_set.py` passes: `! grep -n "skills/tdd/SCRIPTS.md" skills/tdd/GRADED && ! grep -n "^## skills/tdd/SCRIPTS.md" skills/tdd/REQUIREMENTS.md` holds ⟦diff-checked⟧ ⟦criterion 1⟧ | 2 | 1 | 0 | 0 | 0 | 0 | 15 | 7 | 14 | 1839 | 77362 | 26944 | 0.09 | unknown | n/a | n/a | n/a |  |  | full |
| The `owed-ops.sh` entry of `skills/tdd/SCRIPTS.md` says `record` posts nothing when the issue already holds the same undrained `veri-owed:` line, so retrying a cleanup never repeats an owed operation (an ungraded doc edit: the issue states no SCRIPTS.md requirement) | 1 | 0 | 0 | 0 | 0 | 0 | 8 | 3 | 6 | 812 | 28935 | 23434 | 0.07 | unknown | unknown | unknown | unknown |  |  | full |

Adjudications: retry 0, bail 0, route 0, unparsed 0

The figure comparable across runs is turns, the same measurement on any model; dollars are not comparable, the same measurement only at the same VERI_MODEL, VERI_MODEL_DEVELOPER, VERI_MODEL_VERIFIER, VERI_MODEL_REVISE and VERI_MODEL_REVISE_GREEN.

#### By refactor pass

| step | pass | refactor | stopped | verdict | revise | wall s | $ |
| --- | ---: | ---: | --- | --- | ---: | ---: | ---: |
| `owed_ops.record` called for an operation the issue already holds as a `veri-owed: <operation>` line from a trusted author with no later `veri-owed-done:` answer posts no second comment, still ensures the `veri-owed` label and adds it to the issue, and returns 0 (a small in-process case with a fake GitHub that keeps the comments) ⟦criterion 1⟧ | 1 | 0/5 | nothing-left | skipped | 0 | 6 | 0.04 |

#### Structural pass

Stopped: nothing-structural

#### Refactor totals

| step | passes | transforms | landed nothing | stopped |
| --- | ---: | ---: | ---: | --- |
| `owed_ops.record` called for an operation the issue already holds as a `veri-owed: <operation>` line from a trusted author with no later `veri-owed-done:` answer posts no second comment, still ensures the `veri-owed` label and adds it to the issue, and returns 0 (a small in-process case with a fake GitHub that keeps the comments) ⟦criterion 1⟧ | 1 | 0 | 1 | nothing-left 1 |
| issue | 2 | ? | ? | nothing-left 1, nothing-structural 1 |

#### Test-command seconds, by tier

| tier | run 1 s | run 2 s | run 3 s | run 4 s | run 5 s | run 6 s | run 7 s | run 8 s | run 9 s | run 10 s | run 11 s |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| fast | 76 | 112 | 54 | 64 | 50 |  |  |  |  |  |  |
| changed | 52 | 56 | 56 | 13 | 16 | 11 | 11 | 28 | 6 | 10 | 3 |
| target | 42 | 24 | 4 | 3 |  |  |  |  |  |  |  |

#### Stages

| stage | runs | ok | failed | no answer | nothing | unended | wall s |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| preflight | 11 | 6 | 4 | 1 | 0 | 0 | 1812 |
| baseline | 10 | 6 | 4 | 0 | 0 | 0 | 693 |
| plan | 1 | 1 | 0 | 0 | 0 | 0 | 54 |
| push | 19 | 18 | 1 | 0 | 0 | 0 | 25 |
| draft-pr | 1 | 1 | 0 | 0 | 0 | 0 | 2 |
| rebase | 16 | 2 | 0 | 5 | 9 | 0 | 13 |
| refactor-loop | 1 | 1 | 0 | 0 | 0 | 0 | 37 |

#### Total

| run | turns | input | output | cache read | cache creation | $ |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| total | 332 | 650 | 116643 | 22452414 | 1911802 | 17.44 (estimate) |

Not counted: the CI wait after readying and `pr-finish.sh`, which run after this report is committed.

Green rejects by route: none

#### Launch cost, by role

| role | model | leaves | first-turn cache creation | first-turn cache read | first-turn input |
| --- | --- | ---: | ---: | ---: | ---: |
| verifier | claude-sonnet-5-5 | 16 | 240742 | 83818 | 32 |
| developer | claude-sonnet-5-5 | 10 | 106299 | 47896 | 20 |
| adjudicator | claude-opus-5-5 | 1 | 12781 | 0 | 2 |
| grader | claude-sonnet-5-5 | 7 | 323109 | 327975 | 14 |
| author | claude-sonnet-5-5 | 1 | 161493 | 5987 | 2 |
| developer | claude-opus-5-5 | 1 | 15338 | 0 | 2 |

Gradings: 2, PASS 1, REJECT 1, cost $0.81, efforts default
