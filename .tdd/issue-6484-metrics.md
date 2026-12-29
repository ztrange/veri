### 📊 Metrics — issue 6484

Wall time for the issue: 63850 s, summed over the run's launches, without the time between them.
Seconds the machine was not running inside that span: 1 s, excluded from it.
Steps done: 102 of 102 planned.
GitHub calls: 1093; largest kinds: GET repos/{owner}/{repo}/issues/{n} 237, GET repos/{owner}/{repo}/issues/{n}/comments?per_page={v}&page={v} 147, POST repos/{owner}/{repo}/issues/{n}/comments 144
Outcome: the run landed — its draft PR is https://github.com/ztrange/veri/pull/6555.
Lane: ready-for-agent
Bail: 1798446884 revise-exhausted
Bail: 1798496924 skill-edit-refused
Bail: 1798507137 branch-rejected
Cost is every leaf of the run, and the conductor own spending.
Conductor own spending: $24.28 over 418 turns, in 6 sessions, on opus.
Conductor context: first turn 22127 tokens, largest 216410 tokens
Conductor context: first turn 22127 tokens, largest 154030 tokens
Conductor context: first turn 22127 tokens, largest 107532 tokens
The per-turn dollars are estimated: each turn's non-output usage priced, plus a share of the result record's remaining cost.

#### Conductor per turn

| turn | dollars | context |
| --- | ---: | ---: |
| 1 | $0.10 | 22127 |
| 2 | $-0.24 | 27287 |
| 3 | $-0.24 | 32417 |
| 4 | $-0.04 | 43655 |
| 5 | $0.54 | 73657 |
| 6 | $0.04 | 85465 |
| 7 | $0.74 | 120417 |
| 8 | $0.41 | 142095 |
| 9 | $0.91 | 179798 |
| 10 | $0.36 | 197036 |
| 11 | $0.04 | 202806 |
| 12 | $-0.04 | 205722 |
| 13 | $0.06 | 211401 |
| 14 | $0.00 | 215346 |
| 15 | $-0.07 | 216410 |
| 16 | $-0.25 | 22127 |
| 17 | $-0.07 | 28170 |
| 18 | $-0.12 | 32179 |
| 19 | $0.26 | 48519 |
| 20 | $0.05 | 57395 |
| 21 | $-0.15 | 58858 |
| 22 | $0.30 | 75113 |
| 23 | $0.39 | 94046 |
| 24 | $0.66 | 120677 |
| 25 | $0.42 | 138080 |
| 26 | $0.08 | 143251 |
| 27 | $0.06 | 147352 |
| 28 | $-0.04 | 148361 |
| 29 | $0.08 | 152883 |
| 30 | $-0.02 | 154030 |
| 31 | $-0.18 | 22127 |
| 32 | $-0.05 | 26545 |
| 33 | $-0.05 | 30863 |
| 34 | $0.36 | 48190 |
| 35 | $0.02 | 53622 |
| 36 | $-0.10 | 54929 |
| 37 | $-0.10 | 56063 |
| 38 | $0.59 | 79866 |
| 39 | $0.17 | 88907 |
| 40 | $0.38 | 104214 |
| 41 | $-0.01 | 105758 |
| 42 | $-0.02 | 106865 |
| 43 | $-0.04 | 107532 |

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
| between | 36 | 2.15 |
| plan | 7 | 3.04 |
| untimed | 47 | 0.00 |

Models requested: VERI_MODEL unset, VERI_MODEL_DEVELOPER unset, VERI_MODEL_VERIFIER unset, VERI_MODEL_REVISE unset, VERI_MODEL_REVISE_GREEN unset, VERI_EFFORT_VERIFIER unset; models that answered: claude-opus-5-6, claude-sonnet-5-5, claude-sonnet-5-6.

#### By phase

| phase | attempts | PASS | REJECT | kills | wall s | API s | turns | input | output | cache read | cache creation | $ |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| legacy | 1 | 0 | 0 | 0 | 103 | 65 | 15 | 22 | 7929 | 594365 | 95108 | 0.38 |
| plan | 6 | 3 | 3 | 0 | 619 | 598 | 106 | 100 | 88468 | 4605637 | 798242 | 3.34 |
| red | 157 | 52 | 4 | 0 | 10375 | 4377 | 1713 | 2568 | 635415 | 42333447 | 6919959 | 29.19 |
| green | 107 | 51 | 2 | 0 | 7370 | 2619 | 981 | 1440 | 371899 | 20833898 | 3698795 | 15.38 |
| refactor | 70 | 13 | 3 | 0 | 3767 | 1909 | 522 | 852 | 269328 | 12535772 | 2641032 | 10.97 |
| pin | 43 | 42 | 1 | 0 | 965 | 603 | 243 | 420 | 85645 | 4140308 | 1089780 | 4.00 |
| red-repair | 1 | 0 | 0 | 0 | 35 | 22 | 8 | 16 | 2997 | 204292 | 29956 | 0.13 |
| cover | 17 | 0 | 0 | 0 | 674 | 297 | 121 | 232 | 41132 | 2279913 | 357849 | 1.53 |
| transform | 15 | 10 | 2 | 0 | 1257 | 240 | 100 | 178 | 33111 | 1606886 | 262002 | 1.15 |
| prose | 12 | 0 | 0 | 0 | 137 | 112 | 12 | 24 | 19560 | 33886 | 75627 | 0.39 |
| skill-edit | 3 | 0 | 0 | 0 | 46 | 37 | 16 | 28 | 5260 | 286121 | 86425 | 0.30 |
| trace-rows | 3 | 0 | 0 | 0 | 82 | 76 | 33 | 48 | 10485 | 702278 | 110001 | 0.45 |
| diff | 16 | 7 | 1 | 0 | 1913 | 433 | 173 | 246 | 64017 | 3697876 | 607756 | 2.67 |
| predicate | 47 | 0 | 0 | 0 | 580 | 470 | 184 | 360 | 61012 | 2563911 | 651148 | 2.50 |
| structural | 14 | 0 | 0 | 0 | 780 | 351 | 124 | 228 | 51035 | 3237696 | 410295 | 1.86 |
| test-quality | 1 | 0 | 0 | 0 | 70 | 67 | 21 | 16 | 10372 | 658445 | 210655 | 0.70 |
| branch | 9 | 1 | 5 | 0 | 4326 | 651 | 145 | 170 | 96970 | 7083829 | 1349628 | 5.05 |

#### REJECT outcomes

| phase | REJECT | caught | flipped | overturned | unresolved | pending | untracked |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| plan | 3 | 3 | 0 | 0 | 0 | 0 | 0 |
| red | 4 | 4 | 0 | 0 | 0 | 0 | 0 |
| green | 2 | 2 | 0 | 0 | 0 | 0 | 0 |
| refactor | 3 | 3 | 0 | 0 | 0 | 0 | 0 |
| pin | 1 | 1 | 0 | 0 | 0 | 0 | 0 |
| transform | 2 | 1 | 0 | 0 | 1 | 0 | 0 |
| diff | 1 | 1 | 0 | 0 | 0 | 0 | 0 |
| branch | 5 | 5 | 0 | 0 | 0 | 0 | 0 |

#### By model

| role | model | attempts | PASS | REJECT | kills | wall s | API s | turns | input | output | cache read | cache creation | $ |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| developer | claude-sonnet-5-6 | 276 | 0 | 0 | 0 | 14791 | 7055 | 2595 | 4172 | 1007060 | 66345300 | 10474465 | 42.90 |
| verifier | claude-sonnet-5-6 | 206 | 179 | 21 | 0 | 16210 | 4833 | 1602 | 2320 | 701538 | 34361208 | 7618710 | 29.50 |
| developer | claude-opus-5-6 | 25 | 0 | 0 | 0 | 1915 | 890 | 292 | 404 | 121217 | 6372045 | 1139031 | 6.87 |

#### Revise-green, by model

| model | leaves | PASS | REJECT |
| --- | ---: | ---: | ---: |
| claude-opus-5-6 | 2 | 2 | 0 |

#### Rework and waste, by phase

| phase | rework wall s | rework $ | waste wall s | waste $ |
| --- | ---: | ---: | ---: | ---: |
| legacy | 0 | 0.00 | 0 | 0.00 |
| plan | 0 | 0.00 | 0 | 0.00 |
| red | 1224 | 3.43 | 207 | 0.22 |
| green | 666 | 1.46 | 0 | 0.00 |
| refactor | 1246 | 2.25 | 0 | 0.00 |
| pin | 58 | 0.18 | 0 | 0.00 |
| red-repair | 0 | 0.00 | 0 | 0.00 |
| cover | 0 | 0.00 | 0 | 0.00 |
| transform | 2050 | 1.64 | 0 | 0.00 |
| prose | 0 | 0.00 | 0 | 0.00 |
| skill-edit | 0 | 0.00 | 0 | 0.00 |
| trace-rows | 0 | 0.00 | 0 | 0.00 |
| diff | 569 | 1.19 | 0 | 0.00 |
| predicate | 0 | 0.00 | 0 | 0.00 |
| structural | 0 | 0.00 | 0 | 0.00 |
| test-quality | 0 | 0.00 | 70 | 0.70 |
| branch | 0 | 0.00 | 0 | 0.00 |

#### By step

| step | attempts | PASS | REJECT | kills | retries | no-verdict | API s | turns | input | output | cache read | cache creation | $ | wall s | revise | refactor | stopped | crossed at | split | kind |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | --- | --- | --- | --- | --- | --- | --- |
| `build-verify-prompt.sh test-change` finds a case's locked body, and the helpers it called there, in the history of a commit `.tdd/issue-<n>-rebased-from` names, one sha a line, when no revision of `HEAD`'s history holds it, as after a rebase that merged the default branch's edit into the case; the committed `test-change` case of a body no revision holds pins the exit 2 without that file ⟦criterion 1⟧ | 5 | 2 | 0 | 0 | 0 | 0 | 219 | 82 | 106 | 32068 | 2410626 | 249429 | 1.19 | 687 | unknown | 0/5 | nothing-left |  |  | full |
| `preflight.sh`, when `tests-frozen.sh rerecord-rebased` exits 1, launches `verdict-test-change` once over every case its `<case> (<owning step>)` lines name, each as `<file>::<case>` resolved from the owning step's frozen record, with the run's recorded branch base; the committed `test_4023_rerecord_rebased_exit_3_goes_on_and_any_other_failure_stops` pins that an exit 1 naming no recorded case stops at 3 ⟦criterion 1⟧ | 6 | 3 | 0 | 0 | 0 | 0 | 307 | 95 | 128 | 45251 | 2693853 | 313912 | 1.51 | 823 | unknown | 1/5 | structural-owed |  |  | full |
| `preflight.sh` has written the pre-rebase sha to `.tdd/issue-<n>-rebased-from` before it launches `verdict-test-change`, so the prompt can find the locked body ⟦criterion 1⟧ | 5 | 2 | 0 | 0 | 0 | 0 | 112 | 45 | 68 | 16219 | 817336 | 168112 | 0.66 | 444 | unknown | 0/5 | nothing-left |  |  | full |
| When `.tdd/issue-<n>-rebased-from` already holds an earlier rebase's sha, `preflight.sh` adds the new one after it and keeps the earlier, so a second rebase loses no history holding a locked body ⟦criterion 1⟧ | 7 | 2 | 1 | 0 | 0 | 0 | 140 | 52 | 88 | 18903 | 937258 | 183066 | 0.88 | 610 | 1/2 | 0/5 | nothing-left |  |  | full |
| `preflight.sh` exits 3, its last line `waiting on verdict-test-change`, when that leaf's wait slice runs out ⟦criterion 1⟧ | 10 | 3 | 2 | 0 | 0 | 0 | 263 | 79 | 124 | 37078 | 1671126 | 319141 | 1.54 | 1080 | 2/2 | 1/5 | structural-owed |  |  | full |
| When that leaf ends within the wait slice, `preflight.sh` does not exit 3 waiting on it: it reads the verdict in the same call ⟦criterion 1⟧ | 5 | 2 | 0 | 0 | 0 | 0 | 113 | 39 | 64 | 15859 | 827531 | 172926 | 0.67 | 470 | unknown | 0/5 | nothing-left |  |  | full |
| Before that launch, a worktree holding no `.tdd/issue-<n>-spec.md` (one cut again on another machine) gets it from `capture-spec.sh <n>`, since `run-start.sh` writes it only after preflight ⟦criterion 1⟧ | 5 | 2 | 0 | 0 | 0 | 0 | 106 | 41 | 68 | 14901 | 954855 | 183909 | 0.70 | 461 | unknown | 0/5 | nothing-left |  |  | full |
| A `.tdd/issue-<n>-spec.md` the worktree already holds is not captured again before that launch ⟦criterion 1⟧ | 5 | 2 | 0 | 0 | 0 | 0 | 86 | 34 | 56 | 12530 | 740159 | 171733 | 0.63 | 421 | unknown | 0/5 | nothing-left |  |  | full |
| In a cloud-root run, the worktree is handed to uid 1000 before `verdict-test-change` is launched, as the baseline's end hands it before the first leaf ⟦criterion 1⟧ | 6 | 3 | 0 | 0 | 0 | 0 | 141 | 48 | 76 | 20857 | 1237140 | 226458 | 0.90 | 599 | unknown | 2/5 | structural-owed |  |  | full |
| `preflight.sh` called again by the same conductor while `verdict-test-change` runs only waits for that leaf: it launches no second one and repeats no call already made, the rebase and `rerecord-rebased` included ⟦criterion 1⟧ | 5 | 2 | 0 | 0 | 0 | 0 | 137 | 45 | 64 | 19880 | 990668 | 234012 | 0.88 | 476 | unknown | 0/5 | nothing-left |  |  | full |
| On verdict 0 `preflight.sh` runs `tests-frozen.sh rerecord-approved` with the text of `.tdd/verify-test-change.reason` as `--approval` and the judged ids, then goes on to the second `worktree-setup.sh` call and the baseline ⟦criterion 1⟧ | 6 | 3 | 0 | 0 | 0 | 0 | 241 | 80 | 114 | 35096 | 2041567 | 263415 | 1.21 | 814 | unknown | 1/5 | structural-owed |  |  | full |
| On a verdict other than 0 `preflight.sh` runs no `rerecord-approved`, so every frozen record stays as it was ⟦criterion 1⟧ | 4 | 1 | 1 | 0 | 0 | 0 | 107 | 39 | 48 | 15582 | 578120 | 130138 | 0.73 | 383 | 1/2 | unknown | unknown |  |  | pin |
| On verdict 0 `preflight.sh` posts `comment.sh <n> test-change` with the judged ids once `rerecord-approved` has exited 0 ⟦criterion 1⟧ | 6 | 3 | 0 | 0 | 0 | 0 | 115 | 51 | 74 | 16535 | 961237 | 191577 | 0.74 | 573 | unknown | 1/5 | structural-owed |  |  | full |
| A `rerecord-approved` that exits 2 stops `preflight.sh` at 3 with exit 2, posting no `test-change` comment and starting no baseline ⟦criterion 1⟧ | 2 | 1 | 0 | 0 | 0 | 0 | 46 | 19 | 32 | 6615 | 435238 | 62127 | 0.27 | 167 | unknown | unknown | unknown |  |  | pin |
| A `verdict-test-change` that exits 2 runs `bail.sh <n> no-verdict test-change` and stops `preflight.sh` with exit 2, its last line `stopped at 3 bailed no-verdict`, re-recording nothing and adding no step ⟦criterion 1⟧ | 7 | 2 | 1 | 0 | 0 | 0 | 189 | 69 | 102 | 26156 | 1564669 | 291817 | 1.34 | 669 | 1/2 | 0/5 | nothing-left |  |  | full |
| A `preflight.sh` call that resumes a waiting `verdict-test-change` acts on the verdict it reads as the launching call does, instead of raising the saved refusal whatever the verdict is: on a PASS it re-records the judged cases through `rerecord-approved`, posts the `test-change` comment and goes on to the second `worktree-setup.sh` call and the baseline ⟦added⟧ ⟦criterion 1⟧ | 13 | 4 | 2 | 0 | 0 | 0 | 420 | 127 | 182 | 61424 | 2702961 | 468766 | 2.48 | 1259 |  0/?, red 1/2, refactor 1/2 | 1/5 | structural-owed |  |  | full |
| A `verdict-test-change` that exits 2 while `stop-requested.sh` exits 0 printing `now` stops `preflight.sh` with exit 2 and runs no `bail.sh` ⟦criterion 1⟧ | 6 | 3 | 0 | 0 | 0 | 0 | 117 | 47 | 76 | 16779 | 1023247 | 188453 | 0.74 | 583 | unknown | 1/5 | nothing-structural |  |  | full |
| Once every named case is settled, `preflight.sh` has removed `.tdd/issue-<n>-rebased-from` ⟦criterion 1⟧ | 5 | 2 | 0 | 0 | 0 | 0 | 85 | 38 | 58 | 11994 | 757425 | 169484 | 0.62 | 453 | unknown | 0/5 | nothing-left |  |  | full |
| `preflight.sh` keeps `.tdd/issue-<n>-rebased-from` when a named case is left unsettled, on a `verdict-test-change` that exits 2 and on a `rerecord-approved` that exits 2, so a resume can still judge the case ⟦criterion 1⟧ | 2 | 1 | 0 | 0 | 0 | 0 | 49 | 21 | 32 | 7076 | 444365 | 68536 | 0.29 | 171 | unknown | unknown | unknown |  |  | pin |
| `tests-frozen.sh check-earlier` does not refuse a changed case that an unticked ledger step names in a trailing `⟦puts-back: <file>::<case>⟧` mark, so a pending refactor's close and the repair step's own checks go on until that step has run ⟦criterion 2⟧ | 5 | 2 | 0 | 0 | 0 | 0 | 115 | 46 | 66 | 16376 | 818147 | 185224 | 0.71 | 616 | unknown | 0/5 | nothing-left |  |  | full |
| `tests-frozen.sh check-earlier` still refuses a changed case whose `⟦puts-back: <file>::<case>⟧` step is ticked ⟦passes-at-base⟧ ⟦criterion 2⟧ | 2 | 1 | 0 | 0 | 0 | 0 | 36 | 14 | 22 | 4848 | 235636 | 48930 | 0.19 | 158 | unknown | unknown | unknown |  |  | pin |
| On verdict 1 `preflight.sh` adds, through `add-ledger-step.sh`, one step before the next unchecked step, saying to put back in the named case the check the verifier's reason names, carrying that reason and marked `⟦puts-back: <file>::<case>⟧ ⟦diff-checked⟧` ⟦criterion 2⟧ | 5 | 2 | 0 | 0 | 0 | 0 | 140 | 47 | 66 | 20650 | 1046865 | 220233 | 0.86 | 539 | unknown | 0/5 | nothing-left |  |  | full |
| `preflight.sh` commits the step a REJECT added, the ledger and its `-added.md` record alone, as a `plan:` commit ⟦criterion 2⟧ | 6 | 3 | 0 | 0 | 0 | 0 | 166 | 64 | 98 | 24584 | 1477209 | 225656 | 0.96 | 835 | unknown | 2/5 | structural-owed |  |  | full |
| Once the step a REJECT added is committed, `preflight.sh` goes on to the second `worktree-setup.sh` call and the baseline instead of stopping ⟦criterion 2⟧ | 5 | 2 | 0 | 0 | 0 | 0 | 89 | 42 | 62 | 13103 | 764187 | 164788 | 0.62 | 498 | unknown | 0/5 | nothing-left |  |  | full |
| A `preflight.sh` call that resumes a waiting `verdict-test-change` and reads a REJECT adds and commits the step as the launching call does, then goes on to the second `worktree-setup.sh` call and the baseline, instead of raising the saved refusal ⟦added⟧ ⟦criterion 2⟧ | 2 | 1 | 0 | 0 | 0 | 0 | 43 | 19 | 28 | 6357 | 399030 | 67509 | 0.27 | 162 | unknown | unknown | unknown |  |  | pin |
| A reason of several lines, or one holding `⟦…⟧` marks or ` ⟂ `, still gives one ledger line whose only marks are the step's own ⟦criterion 2⟧ | 2 | 1 | 0 | 0 | 0 | 0 | 50 | 20 | 32 | 6600 | 476797 | 73833 | 0.30 | 174 | unknown | unknown | unknown |  |  | pin |
| A REJECT whose reason names several judged cases adds one step per named case, all before the next unchecked step ⟦criterion 2⟧ | 2 | 1 | 0 | 0 | 0 | 0 | 55 | 20 | 34 | 7905 | 468404 | 67307 | 0.29 | 174 | unknown | unknown | unknown |  |  | pin |
| After a REJECT that names only some of the judged cases, the cases it does not name are judged again by a further `verdict-test-change`, so its PASS re-records them and no locked case is left refused without a step ⟦criterion 2⟧ | 10 | 4 | 0 | 0 | 0 | 0 | 238 | 78 | 126 | 32234 | 1617664 | 320124 | 1.28 | 1003 | unknown | 0/5 | nothing-left |  |  | full |
| A REJECT whose reason names none of the judged cases by id adds a step for each of them ⟦criterion 2⟧ | 2 | 1 | 0 | 0 | 0 | 0 | 52 | 17 | 28 | 7666 | 544667 | 94987 | 0.37 | 189 | unknown | unknown | unknown |  |  | pin |
| When the ledger has no unchecked step, the step a REJECT adds goes after its last step ⟦criterion 2⟧ | 7 | 2 | 0 | 0 | 0 | 0 | 158 | 67 | 104 | 22582 | 1402547 | 224565 | 0.93 | 645 | unknown | 0/5 | nothing-left |  |  | full |
| When the next unchecked step carries no `⟦criterion k⟧` tag, the step a REJECT adds carries the criterion of the step that locked the case, so `add-ledger-step.sh` does not refuse it ⟦criterion 2⟧ | 10 | 4 | 0 | 0 | 0 | 0 | 289 | 89 | 152 | 39262 | 2076323 | 349653 | 1.47 | 1109 | unknown | 0/5 | nothing-left |  |  | full |
| When neither the next unchecked step nor the step that locked the case carries a `⟦criterion k⟧` tag, the step a REJECT adds carries the first criterion any ledger step names, and criterion 1 when none names one, so `add-ledger-step.sh` does not refuse it ⟦criterion 2⟧ | 6 | 2 | 0 | 0 | 0 | 0 | 149 | 56 | 80 | 20192 | 1128597 | 213741 | 1.02 | 615 | 1/2 | 0/5 | nothing-left |  |  | full |
| A case an unticked `⟦puts-back: <file>::<case>⟧` step already names is left out of the judgement, so a resume before that step ran adds no second step for it ⟦criterion 2⟧ | 7 | 2 | 1 | 0 | 0 | 0 | 220 | 66 | 102 | 28604 | 1445351 | 261961 | 1.28 | 1092 | 1/2 | 0/5 | nothing-left |  |  | full |
| A REJECT of a case that a ticked `⟦puts-back: <file>::<case>⟧` step names runs `bail.sh <n> revise-exhausted test-change`, its note naming the case and the reason, and stops `preflight.sh` with exit 1, its last line `stopped at 3 bailed revise-exhausted`, adding no step ⟦criterion 3⟧ | 5 | 2 | 0 | 0 | 0 | 0 | 162 | 50 | 70 | 21095 | 1082092 | 194615 | 0.81 | 596 | unknown | 0/5 | nothing-left |  |  | full |
| `resume-start.sh`, when the `rerecord-rebased` after a carried rebase's verify-rebase PASS exits 1, launches `verdict-test-change` over the named cases ⟦criterion 1⟧ | 5 | 2 | 0 | 0 | 0 | 0 | 173 | 57 | 84 | 25290 | 1630204 | 264130 | 1.08 | 674 | unknown | 0/5 | nothing-left |  |  | full |
| `resume-start.sh` still stops at 4 with exit 1, launching no `verdict-test-change`, when that `rerecord-rebased` exits 1 naming no recorded case ⟦passes-at-base⟧ ⟦criterion 1⟧ | 8 | 3 | 0 | 0 | 0 | 0 | 136 | 48 | 86 | 19072 | 963618 | 223821 | 0.85 | 845 | unknown | 1/5 | nothing-left |  |  | full |
| `resume-start.sh` stops at 4, launching no `verdict-test-change`, when that `rerecord-rebased` exits 2 or any code other than 0, 1 and 3 ⟦passes-at-base⟧ ⟦criterion 1⟧ | 5 | 2 | 0 | 0 | 0 | 0 | 91 | 38 | 64 | 12144 | 753636 | 148840 | 0.57 | 556 | unknown | 0/5 | nothing-left |  |  | full |
| `resume-start.sh` has added the pre-rebase sha to `.tdd/issue-<n>-rebased-from` before that launch, keeping any sha it already holds ⟦criterion 1⟧ | 5 | 2 | 0 | 0 | 0 | 0 | 97 | 41 | 64 | 13797 | 828172 | 170451 | 0.65 | 586 | unknown | 0/5 | nothing-left |  |  | full |
| On verdict 0 there, `resume-start.sh` re-records the judged cases through `rerecord-approved` with the text of `.tdd/verify-test-change.reason` as `--approval` ⟦criterion 1⟧ | 5 | 2 | 0 | 0 | 0 | 0 | 110 | 43 | 60 | 15756 | 764866 | 192322 | 0.71 | 549 | unknown | 0/5 | nothing-left |  |  | full |
| On a verdict other than 0 there, `resume-start.sh` runs no `rerecord-approved`, so every frozen record stays as it was ⟦criterion 1⟧ | 2 | 1 | 0 | 0 | 0 | 0 | 47 | 15 | 30 | 6760 | 421942 | 74682 | 0.30 | 188 | unknown | unknown | unknown |  |  | pin |
| On verdict 0 there, `resume-start.sh` posts `comment.sh <n> test-change` with the judged ids once `rerecord-approved` has exited 0 ⟦criterion 1⟧ | 5 | 2 | 0 | 0 | 0 | 0 | 140 | 46 | 72 | 19178 | 1254358 | 206329 | 0.83 | 591 | unknown | 0/5 | nothing-left |  |  | full |
| On a verdict other than 0 there, `resume-start.sh` posts no `test-change` comment ⟦criterion 1⟧ | 2 | 1 | 0 | 0 | 0 | 0 | 46 | 20 | 32 | 6428 | 425787 | 66323 | 0.27 | 170 | unknown | unknown | unknown |  |  | pin |
| Once that PASS is re-recorded and commented, `resume-start.sh` goes on in the same call to pick the next step and settle its `step=` and `pr_url=` lines ⟦criterion 1⟧ | 6 | 3 | 0 | 0 | 0 | 0 | 175 | 62 | 92 | 23895 | 1528125 | 243112 | 1.00 | 773 | unknown | 1/5 | structural-owed |  |  | full |
| A `rerecord-approved` that exits 2 there stops `resume-start.sh` at 4 with exit 2, posting no `test-change` comment and settling nothing ⟦criterion 1⟧ | 2 | 1 | 0 | 0 | 0 | 0 | 38 | 19 | 28 | 5734 | 501546 | 102019 | 0.36 | 162 | unknown | unknown | unknown |  |  | pin |
| A `verdict-test-change` that exits 2 there runs `bail.sh <n> no-verdict test-change` and stops `resume-start.sh` with exit 2, its last line `stopped at 4 bailed no-verdict`, re-recording nothing and adding no step ⟦criterion 1⟧ | 7 | 2 | 1 | 0 | 0 | 0 | 148 | 55 | 84 | 20638 | 1147204 | 255792 | 1.10 | 908 | 1/2 | 0/5 | nothing-left |  |  | full |
| A `verdict-test-change` that exits 2 there while `stop-requested.sh` exits 0 printing `now` stops `resume-start.sh` with exit 2 and runs no `bail.sh` ⟦criterion 1⟧ | 8 | 3 | 0 | 0 | 0 | 0 | 169 | 59 | 98 | 23247 | 1321405 | 268358 | 1.04 | 865 | unknown | 1/5 | nothing-left |  |  | full |
| Once every case named there is settled, `resume-start.sh` has removed `.tdd/issue-<n>-rebased-from` ⟦criterion 1⟧ | 5 | 2 | 0 | 0 | 0 | 0 | 101 | 47 | 70 | 14428 | 869576 | 181336 | 0.68 | 564 | unknown | 0/5 | nothing-left |  |  | full |
| `resume-start.sh` keeps `.tdd/issue-<n>-rebased-from` when a case named there is left unsettled, on a `verdict-test-change` that exits 2 and on a `rerecord-approved` that exits 2 ⟦criterion 1⟧ | 2 | 1 | 0 | 0 | 0 | 0 | 39 | 20 | 28 | 6129 | 413928 | 77432 | 0.30 | 168 | unknown | unknown | unknown |  |  | pin |
| `resume-start.sh` called again while that `verdict-test-change` runs waits for it, launching no `develop-rebase`, no `verdict-rebase` and no second push ⟦criterion 1⟧ | 6 | 2 | 0 | 0 | 0 | 0 | 228 | 66 | 98 | 33154 | 1714163 | 292153 | 1.40 | 753 | 1/2 | 0/5 | nothing-left |  |  | full |
| After a REJECT there, the step it added is the one `resume-start.sh` picks and settles as `step=`, not the step that was next before it ⟦criterion 2⟧ | 5 | 2 | 0 | 0 | 0 | 0 | 169 | 71 | 88 | 26143 | 1715652 | 269924 | 1.11 | 660 | unknown | 0/5 | nothing-left |  |  | full |
| On the `resume-start.sh` path, a REJECT that names only some of the judged cases adds a put-back step for the named cases alone, and the cases it does not name are judged again by a further `verdict-test-change`, as `preflight.sh` does ⟦added⟧ ⟦criterion 2⟧ | 5 | 2 | 0 | 0 | 0 | 0 | 178 | 62 | 88 | 27112 | 1730382 | 226911 | 1.01 | 693 | unknown | 0/5 | nothing-left |  |  | full |
| On the `resume-start.sh` path, a case an unticked `⟦puts-back: <file>::<case>⟧` step already names is left out of the judgement, so a REJECT there adds no second step for it, and when no case is left to judge the resume goes on, as `preflight.sh` does ⟦added⟧ ⟦criterion 2⟧ | 8 | 3 | 1 | 0 | 0 | 0 | 212 | 70 | 102 | 29290 | 1477098 | 337066 | 1.52 | 964 | 1/2 | 1/5 | nothing-structural |  |  | full |
| `resume-start.sh` commits the step a REJECT there added, the ledger and its `-added.md` record alone, as a `plan:` commit, so `step-tick.sh`'s `rerecord-earlier` finds a commit holding it ⟦criterion 2⟧ | 6 | 3 | 0 | 0 | 0 | 0 | 167 | 61 | 88 | 24808 | 1505178 | 274003 | 1.08 | 849 | unknown | 1/5 | structural-owed |  |  | full |
| A REJECT there of a case that a ticked `⟦puts-back: <file>::<case>⟧` step names runs `bail.sh <n> revise-exhausted test-change`, its note naming the case and the reason, and stops `resume-start.sh` with exit 1, its last line `stopped at 4 bailed revise-exhausted`, adding no step ⟦criterion 3⟧ | 5 | 2 | 0 | 0 | 0 | 0 | 115 | 42 | 64 | 15804 | 832649 | 179347 | 0.69 | 602 | unknown | 0/5 | nothing-left |  |  | full |
| When preflight carried no rebase conflict and `.tdd/issue-<n>-rebased-from` is still there (an earlier launch's no-answer bail or killed conductor left its cases with no verdict), `resume-start.sh`, before it picks the next step, runs `rerecord-rebased` against the file's last sha and judges the cases it names; the committed `test_4389_a_clean_run_makes_the_calls_of_the_ordered_list_in_its_order` pins that without the file none runs ⟦criterion 1⟧ | 5 | 2 | 0 | 0 | 0 | 0 | 134 | 47 | 64 | 20262 | 960919 | 224927 | 0.86 | 638 | unknown | 0/5 | nothing-left |  |  | full |
| When `resume-start.sh` exits 3 waiting on the `verdict-test-change` it launched for a leftover `.tdd/issue-<n>-rebased-from`, the next call only waits for that leaf and acts on its verdict: it re-runs no `rerecord-rebased` and launches no second one ⟦added⟧ ⟦criterion 1⟧ | 5 | 2 | 0 | 0 | 0 | 0 | 109 | 45 | 70 | 15470 | 1084098 | 215051 | 0.80 | 616 | unknown | 0/5 | nothing-left |  |  | full |
| When that `rerecord-rebased` against the file's last sha exits 0 or 3, no case is left to judge: `resume-start.sh` launches no `verdict-test-change`, removes `.tdd/issue-<n>-rebased-from` and goes on to pick the next step ⟦criterion 1⟧ | 5 | 2 | 0 | 0 | 0 | 0 | 94 | 35 | 60 | 13488 | 860516 | 193852 | 0.71 | 589 | unknown | 0/5 | nothing-left |  |  | full |
| When that `rerecord-rebased` against the file's last sha exits 2, any code other than 0, 1 and 3, or 1 naming no recorded case, `resume-start.sh` stops at 4, launching no `verdict-test-change` and keeping `.tdd/issue-<n>-rebased-from` ⟦criterion 1⟧ | 2 | 1 | 0 | 0 | 0 | 0 | 43 | 17 | 30 | 6200 | 387468 | 72913 | 0.28 | 172 | unknown | unknown | unknown |  |  | pin |
| On a real git repository whose rebase merged a default-branch edit into a locked case, with real frozen records, the settlement run by `resume-start.sh` or `preflight.sh` takes a stub verifier's PASS, and `tests-frozen.sh check-earlier` then exits 0 (a medium case, real processes; the steps before it make this hold) ⟦criterion 1⟧ | 2 | 1 | 0 | 0 | 0 | 0 | 70 | 23 | 32 | 11073 | 861197 | 108796 | 0.47 | 203 | unknown | unknown | unknown |  |  | pin |
| On a real git repository, after a stub verifier's REJECT, in one case settled by `preflight.sh` and in another by `resume-start.sh`, added and committed its `⟦puts-back: <file>::<case>⟧` step and a later commit put the check back in that case beside the default branch's edit, `step-tick.sh` ticks the step and `tests-frozen.sh check-earlier` for the next step then exits 0 (a medium case, real processes; the steps before it make this hold) ⟦criterion 2⟧ | 2 | 1 | 0 | 0 | 0 | 0 | 120 | 37 | 50 | 17557 | 1232588 | 111508 | 0.58 | 283 | unknown | unknown | unknown |  |  | pin |
| `skills/tdd/SCRIPTS.md` states what `preflight.sh` and `resume-start.sh` do on a `rerecord-rebased` exit 1, the `.tdd/issue-<n>-rebased-from` file, the `⟦puts-back: <file>::<case>⟧` mark and `check-earlier`'s exemption for it; `skills/tdd/JOURNAL.md` matches; `skills/tdd/scripts/veri/README.md` lists any module the run added; `skills/tdd/PREFLIGHT.md` stays unchanged, since every sentence of it still holds: the resume rebase's exit 3 goes on unchanged and runs no `rerecord-rebased` in `preflight.sh`, the cases an earlier launch left with no verdict being judged by `resume-start.sh`, which `SCRIPTS.md` states; `rerecord-rebased` runs in `preflight.sh` only after a rebase that moved the branch; and its exit 0 or 3 goes on, any other exit being `PREFLIGHT-FAILURES.md`'s; and `skills/tdd/BAIL.md` stays unchanged, since it names no `needs-user` for a re-record and already lists `revise-exhausted` as a process and `no-verdict` as a system failure ⟦diff-checked⟧ ⟦criterion 4⟧ | 87 | 10 | 3 | 0 | 0 | 0 | 1398 | 536 | 958 | 195166 | 10143267 | 1746564 | 7.47 | 688 | 1/2 | unknown | unknown |  |  | full |
| apply the owed refactoring: Data Clumps: Introduce Parameter Object — `n, slug, detect` travel together through the signatures of `set_up` and `fresh_setup`, which was already so at the branch base. Behaviour stays unchanged, no test assertion changes, and a test file changes only to follow a name this refactoring moved or changed ⟦owed-refactor⟧ ⟦diff-checked⟧ ⟦added⟧ ⟦criterion 4⟧ | 2 | 1 | 0 | 0 | 0 | 0 | 33 | 17 | 26 | 4492 | 255706 | 44776 | 0.18 | 256 | n/a | n/a | n/a |  |  | full |
| apply the owed refactoring: Duplicated Code: Extract Function — `skills/tdd/scripts/veri/diff_step.py` (the regrade steps' `paths`, `git add` and `git commit` lines) repeats what `fused_step.plan_commit_commands` now does, and could call it; left because this transform kept to one file outside the touched list. Behaviour stays unchanged, no test assertion changes, and a test file changes only to follow a name this refactoring moved or changed ⟦owed-refactor⟧ ⟦diff-checked⟧ ⟦added⟧ ⟦criterion 4⟧ | 2 | 1 | 0 | 0 | 0 | 0 | 30 | 15 | 24 | 4533 | 230440 | 43686 | 0.18 | 292 | n/a | n/a | n/a |  |  | full |
| apply the owed refactoring: Duplicated Code: Extract Function — `resume_rebase._rerecord`'s `rerecord-approved` and `comment.sh test-change` lines repeat `step_close.approve` (and `preflight.settle_test_change`). Move one helper, taking the stop sub-step, into `fused.py` beside `test_change_launch` and call it from these sites, with its `veri/README.md` entry. Not applied: calling `step_close.approve` directly turned the README index test red, and `preflight`'s `checked` raises a different `Stop`. Behaviour stays unchanged, no test assertion changes, and a test file changes only to follow a name this refactoring moved or changed ⟦owed-refactor⟧ ⟦diff-checked⟧ ⟦added⟧ ⟦criterion 4⟧ | 2 | 1 | 0 | 0 | 0 | 0 | 81 | 32 | 40 | 12809 | 803715 | 106853 | 0.48 | 430 | n/a | n/a | n/a |  |  | full |
| fix the full-suite failure of the branch checks, `make test PY_SELECT='-m tree_audit'`: skills/tdd/scripts/tests/py/test_fast_tier_guard.py — FAILED ::test_the_guard_with_the_real_exemption_table_finds_no_offence_in_the_fast_tier_as_committed_and_names_a_planted_one_by_file_and_line (and test_1641_a_real_exemption_keyed_relative_to_tests_py_is_not_reported_stale_by_any_case_that_reads_the_real_table, test_every_guard_clean_pytest_file_lives_under_tests_py_unit_and_every_file_the_guard_names_stays_outside_it), the guard naming three lines of unit/test_preflight_resume.py as running a nested suite; skills/tdd/scripts/tests/py/unit/test_direct_git_init.py — FAILED ::test_no_test_file_outside_the_list_runs_git_init_directly, naming test_build_verify_prompt_process.py ⟦suite-repair⟧ ⟦criterion 4⟧ | 2 | 0 | 0 | 0 | 0 | 0 | 105 | 32 | 34 | 16153 | 937148 | 264125 | 0.92 | unknown | unknown | unknown | unknown |  |  | full |
| fix the weak-assertion case skills/tdd/scripts/tests/py/unit/test_resume_start.py::test_6484_after_a_carried_rebase_a_reject_naming_some_cases_puts_back_those_and_judges_the_rest: It checks only the put-back step and the launch arguments, so a resume path that, after the second verdict passes, re-records the rejected `test_a` as well, or never re-records `test_c`, would still pass; edit only that case, no production code ⟦test-quality⟧ ⟦diff-checked⟧ ⟦added⟧ ⟦criterion 4⟧ | 2 | 1 | 0 | 0 | 0 | 0 | 33 | 15 | 28 | 4814 | 324539 | 57482 | 0.22 | 265 | n/a | n/a | n/a |  |  | full |
| fix the weak-assertion case skills/tdd/scripts/tests/py/unit/test_preflight_resume.py::test_6484_a_test_change_verdict_that_ends_within_its_wait_slice_is_read_in_the_same_call: It asserts only that the exit is not 3 and no `waiting on` line appears, so a preflight that crashes or stops after a passing verdict is accepted, as happens now with exit 2 because the case writes no reason file; edit only that case, no production code ⟦test-quality⟧ ⟦diff-checked⟧ ⟦added⟧ ⟦criterion 4⟧ | 2 | 1 | 0 | 0 | 0 | 0 | 30 | 13 | 24 | 4308 | 244243 | 46387 | 0.18 | 312 | n/a | n/a | n/a |  |  | full |
| delete the redundant cases skills/tdd/scripts/tests/py/unit/test_tests_frozen_check_earlier.py::test_check_earlier_exits_1_naming_a_python_def_case_whose_format_2_record_differs_from_its_current_digest_though_the_old_cut_matches_2591, covered by kept skills/tdd/scripts/tests/py/unit/test_tests_frozen_check_earlier.py::test_check_earlier_exits_1_naming_the_case_and_its_step_when_a_decorator_is_added_above_a_recorded_case_followed_by_an_undecorated_case_2177: It has the same recorded file, the same added decorator and the same expected exit and output; delete only those cases, no production code ⟦redundant-case⟧ ⟦diff-checked⟧ ⟦added⟧ ⟦criterion 4⟧ | 2 | 1 | 0 | 0 | 0 | 0 | 40 | 15 | 30 | 4873 | 378524 | 56710 | 0.23 | 230 | n/a | n/a | n/a |  |  | full |
| fix what verify-branch rejected: UNPINNED: preflight launches no `verdict-test-change` when every refused case is already named by an unticked puts-back step (`if unjudged:` forced true stays green; only resume-start has a "none left" case) ⟦passes-at-base⟧ ⟦branch-repair⟧ ⟦criterion 4⟧ | 2 | 1 | 0 | 0 | 0 | 0 | 29 | 11 | 20 | 4308 | 224133 | 55621 | 0.20 | 162 | unknown | unknown | unknown |  |  | pin |
| fix what verify-branch rejected: UNPINNED: preflight passes `VERI_ISSUE` to the `verdict-test-change` leaf it launches (`env=None` stays green) ⟦passes-at-base⟧ ⟦branch-repair⟧ ⟦criterion 4⟧ | 2 | 1 | 0 | 0 | 0 | 0 | 30 | 13 | 22 | 4298 | 254107 | 48826 | 0.19 | 168 | unknown | unknown | unknown |  |  | pin |
| fix what verify-branch rejected: UNPINNED: resume-start passes `VERI_ISSUE` to the `verdict-test-change` leaf it launches (`env=None` stays green) ⟦passes-at-base⟧ ⟦branch-repair⟧ ⟦criterion 4⟧ | 2 | 1 | 0 | 0 | 0 | 0 | 33 | 13 | 24 | 4780 | 349406 | 72470 | 0.26 | 165 | unknown | unknown | unknown |  |  | pin |
| fix what verify-branch rejected: UNPINNED: in preflight, a `test-change` verdict exit other than 0 to 3 stops instead of passing (treating exit 4 as a PASS stays green) ⟦passes-at-base⟧ ⟦branch-repair⟧ ⟦criterion 4⟧ | 2 | 1 | 0 | 0 | 0 | 0 | 35 | 14 | 24 | 5008 | 301740 | 56713 | 0.22 | 171 | unknown | unknown | unknown |  |  | pin |
| fix what verify-branch rejected: UNPINNED: in resume-start, a `test-change` verdict exit other than 0 to 3 stops instead of passing (treating exit 4 as a PASS stays green) ⟦passes-at-base⟧ ⟦branch-repair⟧ ⟦criterion 4⟧ | 2 | 1 | 0 | 0 | 0 | 0 | 40 | 18 | 32 | 5702 | 504645 | 89306 | 0.33 | 173 | unknown | unknown | unknown |  |  | pin |
| fix what verify-branch rejected: UNPINNED: preflight launching the verdict only after a `rerecord-rebased` exit 1 (it currently judges any exit but 0 or 3 that names a case, unlike `resume_rebase.py`, and adding `code != 1` stays green) ⟦passes-at-base⟧ ⟦branch-repair⟧ ⟦criterion 4⟧ | 5 | 2 | 0 | 0 | 0 | 0 | 82 | 35 | 60 | 11369 | 767511 | 146595 | 0.56 | 625 | unknown | 0/5 | nothing-left |  |  | full |
| fix what verify-branch rejected: UNPINNED: resume-start's `test-change` verdict is given the run's recorded branch base (passing `0000000` stays green) ⟦passes-at-base⟧ ⟦branch-repair⟧ ⟦criterion 4⟧ | 2 | 1 | 0 | 0 | 0 | 0 | 35 | 13 | 24 | 5001 | 294086 | 66324 | 0.25 | 167 | unknown | unknown | unknown |  |  | pin |
| fix what verify-branch rejected: UNPINNED: preflight keeps `issue-<n>-rebased-from` after a REJECT that names every judged case (removing it stays green) ⟦passes-at-base⟧ ⟦branch-repair⟧ ⟦criterion 4⟧ | 2 | 1 | 0 | 0 | 0 | 0 | 35 | 13 | 24 | 5133 | 273537 | 55466 | 0.22 | 171 | unknown | unknown | unknown |  |  | pin |
| fix what verify-branch rejected: UNPINNED: resume-start keeps `issue-<n>-rebased-from` after a REJECT that names every judged case (removing it stays green) ⟦passes-at-base⟧ ⟦branch-repair⟧ ⟦criterion 4⟧ | 2 | 1 | 0 | 0 | 0 | 0 | 44 | 18 | 26 | 6676 | 373890 | 85421 | 0.32 | 181 | unknown | unknown | unknown |  |  | pin |
| fix what verify-branch rejected: UNPINNED: a second resume-start call that settles a carried rebase's waiting `test-change` verdict writes `issue-<n>-resume-rebased` and removes the kept base (returning before both stays green) ⟦passes-at-base⟧ ⟦branch-repair⟧ ⟦criterion 4⟧ | 2 | 1 | 0 | 0 | 0 | 0 | 41 | 19 | 32 | 6134 | 430633 | 67052 | 0.27 | 177 | unknown | unknown | unknown |  |  | pin |
| fix what verify-branch rejected: UNPINNED: resume-start's `no-verdict` bail for `test-change` carries the verdict's reason file as `--note-file` (dropping the argument stays green) ⟦passes-at-base⟧ ⟦branch-repair⟧ ⟦criterion 4⟧ | 2 | 1 | 0 | 0 | 0 | 0 | 27 | 12 | 24 | 4175 | 306640 | 60890 | 0.22 | 166 | unknown | unknown | unknown |  |  | pin |
| fix what verify-branch rejected: UNPINNED: only a trailing `[puts-back: …]` mark exempts a case from `check-earlier` (reading the mark anywhere in the step line stays green) ⟦passes-at-base⟧ ⟦branch-repair⟧ ⟦criterion 4⟧ | 2 | 1 | 0 | 0 | 1 | 0 | 32 | 13 | 24 | 4942 | 236814 | 48849 | 0.20 | 776 | unknown | unknown | unknown |  |  | pin |
| fix what verify-branch rejected: UNPINNED: a `fused.Stop` while `preflight` launches the test-change verdict (stop request, spec capture or launch failure) ends in a `stopped at 3 …` line ⟦passes-at-base⟧ ⟦branch-repair⟧ ⟦criterion 4⟧ | 5 | 2 | 0 | 0 | 0 | 0 | 136 | 56 | 78 | 19510 | 1427718 | 249961 | 0.96 | 692 | unknown | 0/5 | nothing-left |  |  | full |
| fix what verify-branch rejected: UNPINNED: an `add-ledger-step.sh` failure under `resume-start` after a REJECT ends in a `stopped at 4 …` line ⟦passes-at-base⟧ ⟦branch-repair⟧ ⟦criterion 4⟧ | 5 | 2 | 0 | 0 | 0 | 0 | 105 | 38 | 60 | 14734 | 857931 | 197109 | 0.73 | 652 | unknown | 0/5 | nothing-left |  |  | full |
| fix what verify-branch rejected: UNPINNED: a failing `add-ledger-step.sh` stops the run instead of going on to commit ⟦passes-at-base⟧ ⟦branch-repair⟧ ⟦criterion 4⟧ | 2 | 1 | 0 | 0 | 0 | 0 | 40 | 17 | 30 | 5971 | 443709 | 73685 | 0.29 | 177 | unknown | unknown | unknown |  |  | pin |
| fix what verify-branch rejected: UNPINNED: a failing `git add` or `git commit` of the put-back step stops the run ⟦passes-at-base⟧ ⟦branch-repair⟧ ⟦criterion 4⟧ | 2 | 1 | 0 | 0 | 0 | 0 | 59 | 17 | 34 | 8122 | 497337 | 74675 | 0.32 | 216 | unknown | unknown | unknown |  |  | pin |
| fix what verify-branch rejected: UNPINNED: the put-back step is placed before the next handed-out step, passing over open `[full-suite]` and `[human-owed]` steps ⟦passes-at-base⟧ ⟦branch-repair⟧ ⟦criterion 4⟧ | 2 | 1 | 0 | 0 | 0 | 0 | 41 | 16 | 30 | 6336 | 446066 | 84376 | 0.32 | 178 | unknown | unknown | unknown |  |  | pin |
| A failing `git add` or `git commit` of the step a REJECT added stops `resume-start.sh` at 4, its last line `stopped at 4 …`, instead of going on to pick a step, as the `preflight.sh` path already does ⟦passes-at-base⟧ ⟦added⟧ ⟦criterion 2⟧ | 2 | 1 | 0 | 0 | 0 | 0 | 55 | 24 | 40 | 7602 | 811960 | 118651 | 0.45 | 243 | unknown | unknown | unknown |  |  | pin |
| `skills/tdd/BAIL.md`: the `revise-exhausted` entry of the cause list covers both ways the cause arises, as rows BL7 and PF56 state them; change: in that entry, keep the existing sentence and its process-failure class, and add that the cause also covers a second REJECT by verify-test-change of the same locked case, after a merge of the default branch changed it ⟦skill-edit⟧ ⟦added⟧ ⟦criterion 4⟧ | 4 | 1 | 0 | 0 | 0 | 0 | 48 | 17 | 34 | 6156 | 275144 | 73882 | 0.27 | 138 | unknown | unknown | unknown |  |  | full |
| fix what verify-branch rejected: UNPINNED: once preflight has settled a waited test-change verdict, its `-preflight-wait` record is dropped, so a later call does not settle it again ⟦passes-at-base⟧ ⟦branch-repair⟧ ⟦criterion 4⟧ | 5 | 2 | 0 | 0 | 0 | 0 | 119 | 53 | 76 | 17476 | 1323382 | 219749 | 0.86 | 715 | unknown | 0/5 | nothing-left |  |  | full |
| fix what verify-branch rejected: UNPINNED: on a resume after a carried rebase, a later call that settles a waiting `verdict-test-change` goes straight to that settlement (`skills/tdd/scripts/veri/resume_rebase.py`, `if "cases" in state:`). With the branch disabled, everything stays green, although the saved wait would then be read as a rebase leaf's result, re-pushing on a PASS or launching `revise-rebase` on a REJECT. ⟦passes-at-base⟧ ⟦branch-repair⟧ ⟦criterion 4⟧ | 2 | 1 | 0 | 0 | 0 | 0 | 34 | 13 | 24 | 5051 | 269880 | 64239 | 0.24 | 175 | unknown | unknown | unknown |  |  | pin |
| fix what verify-branch rejected: UNPINNED: in preflight, a REJECT bails `revise-exhausted` only for the cases it names, not for every judged case (`preflight_test_change.py`, `bail_if_put_back_before(replace(refused, cases=named))`). No case has a REJECT that leaves unnamed a case which already had a ticked put-back step. ⟦passes-at-base⟧ ⟦branch-repair⟧ ⟦criterion 4⟧ | 2 | 1 | 0 | 0 | 0 | 0 | 36 | 16 | 26 | 5760 | 335278 | 62720 | 0.25 | 176 | unknown | unknown | unknown |  |  | pin |
| fix what verify-branch rejected: UNPINNED: the same "only the named cases can bail" rule on the resume path (`resume_rebase.py`, `RefusedRerecord(n, wt, "", verdict, named)`). ⟦passes-at-base⟧ ⟦branch-repair⟧ ⟦criterion 4⟧ | 2 | 1 | 0 | 0 | 0 | 0 | 37 | 19 | 26 | 5609 | 345894 | 80774 | 0.29 | 179 | unknown | unknown | unknown |  |  | pin |
| fix what verify-branch rejected: UNPINNED: after a preflight call settles a waited-on verdict, `worktree-setup.sh` exit 3 (nothing to do) still goes on (`preflight.py`, the resumed `ok=(0, 3)`). ⟦passes-at-base⟧ ⟦branch-repair⟧ ⟦criterion 4⟧ | 2 | 1 | 0 | 0 | 0 | 0 | 41 | 22 | 30 | 6605 | 508228 | 79219 | 0.31 | 182 | unknown | unknown | unknown |  |  | pin |
| fix what verify-branch rejected: UNPINNED: in preflight, a failing `capture-spec.sh` stops the run before the `test-change` verdict is launched (`preflight_test_change.py`, `launch_test_change`). ⟦passes-at-base⟧ ⟦branch-repair⟧ ⟦criterion 4⟧ | 2 | 1 | 0 | 0 | 0 | 0 | 37 | 14 | 26 | 5158 | 310785 | 58892 | 0.23 | 175 | unknown | unknown | unknown |  |  | pin |
| A REJECT reason naming a case whose id holds regex metacharacters, such as a parametrized `test_x[a.b]`, is matched literally: that case is named, and a case whose id only fits it as a pattern is not (`preflight_test_change.named_cases`) ⟦passes-at-base⟧ ⟦added⟧ ⟦criterion 1⟧ | 2 | 1 | 0 | 0 | 0 | 0 | 40 | 12 | 24 | 5787 | 272196 | 50165 | 0.21 | 244 | unknown | unknown | unknown |  |  | pin |
| A `verdict-test-change` that exits 2 under a stop request of `now` ends on the stopped line naming `stop-requested.sh exit 0 now` (`fused.stop_if_now`) ⟦passes-at-base⟧ ⟦added⟧ ⟦criterion 1⟧ | 2 | 1 | 0 | 0 | 0 | 0 | 41 | 17 | 28 | 6055 | 408219 | 64584 | 0.26 | 170 | unknown | unknown | unknown |  |  | pin |
| When `resume-start.sh`'s `rerecord-rebased` refuses with no case to judge, its stopped line names the `rerecord-rebased` call and its exit code (`resume_rebase._rerecord`) ⟦passes-at-base⟧ ⟦added⟧ ⟦criterion 1⟧ | 2 | 1 | 0 | 0 | 0 | 0 | 37 | 14 | 26 | 5348 | 512371 | 75227 | 0.29 | 160 | unknown | unknown | unknown |  |  | pin |
| When the `bail.sh` call of `resume-start.sh`'s `no-verdict` bail for `test-change` itself fails, `resume-start.sh` stops at that `bail.sh` call (`resume_rebase._settle_test_change`) ⟦passes-at-base⟧ ⟦added⟧ ⟦criterion 1⟧ | 2 | 1 | 0 | 0 | 0 | 0 | 38 | 17 | 28 | 5403 | 342122 | 60968 | 0.24 | 162 | unknown | unknown | unknown |  |  | pin |
| The `test-change` prompt takes a locked body `HEAD`'s history holds ahead of one a `.tdd/issue-<n>-rebased-from` sha holds (`verify_prompt_frozen_changes.test_change`) ⟦passes-at-base⟧ ⟦added⟧ ⟦criterion 1⟧ | 2 | 1 | 0 | 0 | 0 | 0 | 55 | 19 | 26 | 8590 | 392951 | 82908 | 0.33 | 182 | unknown | unknown | unknown |  |  | pin |
| `preflight.sh` adds the pre-rebase sha to `.tdd/issue-<n>-rebased-from` also when an unticked `[puts-back: …]` step already covers every named case ⟦passes-at-base⟧ ⟦added⟧ ⟦criterion 1⟧ | 2 | 1 | 0 | 0 | 0 | 0 | 36 | 17 | 30 | 5153 | 400048 | 69520 | 0.27 | 160 | unknown | unknown | unknown |  |  | pin |
| `resume-start.sh` adds the pre-rebase sha to `.tdd/issue-<n>-rebased-from` also when an unticked `[puts-back: …]` step already covers every named case ⟦passes-at-base⟧ ⟦added⟧ ⟦criterion 1⟧ | 2 | 1 | 0 | 0 | 0 | 0 | 36 | 13 | 24 | 5145 | 317329 | 66272 | 0.25 | 165 | unknown | unknown | unknown |  |  | pin |

The figure comparable across runs is turns, the same measurement on any model; dollars are not comparable, the same measurement only at the same VERI_MODEL, VERI_MODEL_DEVELOPER, VERI_MODEL_VERIFIER, VERI_MODEL_REVISE and VERI_MODEL_REVISE_GREEN.

#### By refactor pass

| step | pass | refactor | stopped | verdict | revise | wall s | $ |
| --- | ---: | ---: | --- | --- | ---: | ---: | ---: |
| `build-verify-prompt.sh test-change` finds a case's locked body, and the helpers it called there, in the history of a commit `.tdd/issue-<n>-rebased-from` names, one sha a line, when no revision of `HEAD`'s history holds it, as after a rebase that merged the default branch's edit into the case; the committed `test-change` case of a body no revision holds pins the exit 2 without that file ⟦criterion 1⟧ | 1 | 0/5 | nothing-left | skipped | 0 | 21 | 0.11 |
| `preflight.sh`, when `tests-frozen.sh rerecord-rebased` exits 1, launches `verdict-test-change` once over every case its `<case> (<owning step>)` lines name, each as `<file>::<case>` resolved from the owning step's frozen record, with the run's recorded branch base; the committed `test_4023_rerecord_rebased_exit_3_goes_on_and_any_other_failure_stops` pins that an exit 1 naming no recorded case stops at 3 ⟦criterion 1⟧ | 1 | 1/5 | structural-owed | PASS | 0 | 251 | 0.55 |
| `preflight.sh` has written the pre-rebase sha to `.tdd/issue-<n>-rebased-from` before it launches `verdict-test-change`, so the prompt can find the locked body ⟦criterion 1⟧ | 1 | 0/5 | nothing-left | skipped | 0 | 32 | 0.17 |
| When `.tdd/issue-<n>-rebased-from` already holds an earlier rebase's sha, `preflight.sh` adds the new one after it and keeps the earlier, so a second rebase loses no history holding a locked body ⟦criterion 1⟧ | 1 | 0/5 | nothing-left | skipped | 0 | 16 | 0.09 |
| `preflight.sh` exits 3, its last line `waiting on verdict-test-change`, when that leaf's wait slice runs out ⟦criterion 1⟧ | 1 | 1/5 | structural-owed | PASS | 2 | 551 | 0.92 |
| When that leaf ends within the wait slice, `preflight.sh` does not exit 3 waiting on it: it reads the verdict in the same call ⟦criterion 1⟧ | 1 | 0/5 | nothing-left | skipped | 0 | 16 | 0.10 |
| Before that launch, a worktree holding no `.tdd/issue-<n>-spec.md` (one cut again on another machine) gets it from `capture-spec.sh <n>`, since `run-start.sh` writes it only after preflight ⟦criterion 1⟧ | 1 | 0/5 | nothing-left | skipped | 0 | 19 | 0.11 |
| A `.tdd/issue-<n>-spec.md` the worktree already holds is not captured again before that launch ⟦criterion 1⟧ | 1 | 0/5 | nothing-left | skipped | 0 | 16 | 0.14 |
| In a cloud-root run, the worktree is handed to uid 1000 before `verdict-test-change` is launched, as the baseline's end hands it before the first leaf ⟦criterion 1⟧ | 1 | 2/5 | structural-owed | PASS | 0 | 140 | 0.32 |
| `preflight.sh` called again by the same conductor while `verdict-test-change` runs only waits for that leaf: it launches no second one and repeats no call already made, the rebase and `rerecord-rebased` included ⟦criterion 1⟧ | 1 | 0/5 | nothing-left | skipped | 0 | 32 | 0.19 |
| On verdict 0 `preflight.sh` runs `tests-frozen.sh rerecord-approved` with the text of `.tdd/verify-test-change.reason` as `--approval` and the judged ids, then goes on to the second `worktree-setup.sh` call and the baseline ⟦criterion 1⟧ | 1 | 1/5 | structural-owed | PASS | 0 | 218 | 0.37 |
| On verdict 0 `preflight.sh` posts `comment.sh <n> test-change` with the judged ids once `rerecord-approved` has exited 0 ⟦criterion 1⟧ | 1 | 1/5 | structural-owed | PASS | 0 | 136 | 0.27 |
| A `verdict-test-change` that exits 2 runs `bail.sh <n> no-verdict test-change` and stops `preflight.sh` with exit 2, its last line `stopped at 3 bailed no-verdict`, re-recording nothing and adding no step ⟦criterion 1⟧ | 1 | 0/5 | nothing-left | skipped | 0 | 35 | 0.20 |
| A `preflight.sh` call that resumes a waiting `verdict-test-change` acts on the verdict it reads as the launching call does, instead of raising the saved refusal whatever the verdict is: on a PASS it re-records the judged cases through `rerecord-approved`, posts the `test-change` comment and goes on to the second `worktree-setup.sh` call and the baseline ⟦added⟧ ⟦criterion 1⟧ | 1 | 1/5 | structural-owed | PASS | 1 | 326 | 0.83 |
| A `verdict-test-change` that exits 2 while `stop-requested.sh` exits 0 printing `now` stops `preflight.sh` with exit 2 and runs no `bail.sh` ⟦criterion 1⟧ | 1 | 1/5 | nothing-structural | PASS | 0 | 116 | 0.23 |
| Once every named case is settled, `preflight.sh` has removed `.tdd/issue-<n>-rebased-from` ⟦criterion 1⟧ | 1 | 0/5 | nothing-left | skipped | 0 | 17 | 0.11 |
| `tests-frozen.sh check-earlier` does not refuse a changed case that an unticked ledger step names in a trailing `⟦puts-back: <file>::<case>⟧` mark, so a pending refactor's close and the repair step's own checks go on until that step has run ⟦criterion 2⟧ | 1 | 0/5 | nothing-left | skipped | 0 | 21 | 0.18 |
| On verdict 1 `preflight.sh` adds, through `add-ledger-step.sh`, one step before the next unchecked step, saying to put back in the named case the check the verifier's reason names, carrying that reason and marked `⟦puts-back: <file>::<case>⟧ ⟦diff-checked⟧` ⟦criterion 2⟧ | 1 | 0/5 | nothing-left | skipped | 0 | 18 | 0.11 |
| `preflight.sh` commits the step a REJECT added, the ledger and its `-added.md` record alone, as a `plan:` commit ⟦criterion 2⟧ | 1 | 2/5 | structural-owed | PASS | 0 | 298 | 0.37 |
| Once the step a REJECT added is committed, `preflight.sh` goes on to the second `worktree-setup.sh` call and the baseline instead of stopping ⟦criterion 2⟧ | 1 | 0/5 | nothing-left | skipped | 0 | 19 | 0.12 |
| After a REJECT that names only some of the judged cases, the cases it does not name are judged again by a further `verdict-test-change`, so its PASS re-records them and no locked case is left refused without a step ⟦criterion 2⟧ | 2 | 0/5 | nothing-left | skipped | 0 | 54 | 0.26 |
| When the ledger has no unchecked step, the step a REJECT adds goes after its last step ⟦criterion 2⟧ | 1 | 0/5 | nothing-left | skipped | 0 | 29 | 0.20 |
| When the next unchecked step carries no `⟦criterion k⟧` tag, the step a REJECT adds carries the criterion of the step that locked the case, so `add-ledger-step.sh` does not refuse it ⟦criterion 2⟧ | 2 | 0/5 | nothing-left | skipped | 0 | 56 | 0.27 |
| When neither the next unchecked step nor the step that locked the case carries a `⟦criterion k⟧` tag, the step a REJECT adds carries the first criterion any ledger step names, and criterion 1 when none names one, so `add-ledger-step.sh` does not refuse it ⟦criterion 2⟧ | 1 | 0/5 | nothing-left | skipped | 0 | 23 | 0.15 |
| A case an unticked `⟦puts-back: <file>::<case>⟧` step already names is left out of the judgement, so a resume before that step ran adds no second step for it ⟦criterion 2⟧ | 1 | 0/5 | nothing-left | skipped | 0 | 22 | 0.13 |
| A REJECT of a case that a ticked `⟦puts-back: <file>::<case>⟧` step names runs `bail.sh <n> revise-exhausted test-change`, its note naming the case and the reason, and stops `preflight.sh` with exit 1, its last line `stopped at 3 bailed revise-exhausted`, adding no step ⟦criterion 3⟧ | 1 | 0/5 | nothing-left | skipped | 0 | 28 | 0.12 |
| `resume-start.sh`, when the `rerecord-rebased` after a carried rebase's verify-rebase PASS exits 1, launches `verdict-test-change` over the named cases ⟦criterion 1⟧ | 1 | 0/5 | nothing-left | skipped | 0 | 25 | 0.16 |
| `resume-start.sh` still stops at 4 with exit 1, launching no `verdict-test-change`, when that `rerecord-rebased` exits 1 naming no recorded case ⟦passes-at-base⟧ ⟦criterion 1⟧ | 1 | 1/5 | nothing-left | PASS | 0 | 107 | 0.21 |
| `resume-start.sh` stops at 4, launching no `verdict-test-change`, when that `rerecord-rebased` exits 2 or any code other than 0, 1 and 3 ⟦passes-at-base⟧ ⟦criterion 1⟧ | 1 | 0/5 | nothing-left | skipped | 0 | 17 | 0.09 |
| `resume-start.sh` has added the pre-rebase sha to `.tdd/issue-<n>-rebased-from` before that launch, keeping any sha it already holds ⟦criterion 1⟧ | 1 | 0/5 | nothing-left | skipped | 0 | 24 | 0.13 |
| On verdict 0 there, `resume-start.sh` re-records the judged cases through `rerecord-approved` with the text of `.tdd/verify-test-change.reason` as `--approval` ⟦criterion 1⟧ | 1 | 0/5 | nothing-left | skipped | 0 | 20 | 0.13 |
| On verdict 0 there, `resume-start.sh` posts `comment.sh <n> test-change` with the judged ids once `rerecord-approved` has exited 0 ⟦criterion 1⟧ | 1 | 0/5 | nothing-left | skipped | 0 | 91 | 0.34 |
| Once that PASS is re-recorded and commented, `resume-start.sh` goes on in the same call to pick the next step and settle its `step=` and `pr_url=` lines ⟦criterion 1⟧ | 1 | 1/5 | structural-owed | PASS | 0 | 212 | 0.46 |
| A `verdict-test-change` that exits 2 there runs `bail.sh <n> no-verdict test-change` and stops `resume-start.sh` with exit 2, its last line `stopped at 4 bailed no-verdict`, re-recording nothing and adding no step ⟦criterion 1⟧ | 1 | 0/5 | nothing-left | skipped | 0 | 35 | 0.17 |
| A `verdict-test-change` that exits 2 there while `stop-requested.sh` exits 0 printing `now` stops `resume-start.sh` with exit 2 and runs no `bail.sh` ⟦criterion 1⟧ | 1 | 1/5 | nothing-left | PASS | 0 | 145 | 0.31 |
| Once every case named there is settled, `resume-start.sh` has removed `.tdd/issue-<n>-rebased-from` ⟦criterion 1⟧ | 1 | 0/5 | nothing-left | skipped | 0 | 24 | 0.17 |
| `resume-start.sh` called again while that `verdict-test-change` runs waits for it, launching no `develop-rebase`, no `verdict-rebase` and no second push ⟦criterion 1⟧ | 1 | 0/5 | nothing-left | skipped | 0 | 45 | 0.20 |
| After a REJECT there, the step it added is the one `resume-start.sh` picks and settles as `step=`, not the step that was next before it ⟦criterion 2⟧ | 1 | 0/5 | nothing-left | skipped | 0 | 39 | 0.22 |
| On the `resume-start.sh` path, a REJECT that names only some of the judged cases adds a put-back step for the named cases alone, and the cases it does not name are judged again by a further `verdict-test-change`, as `preflight.sh` does ⟦added⟧ ⟦criterion 2⟧ | 1 | 0/5 | nothing-left | skipped | 0 | 35 | 0.19 |
| On the `resume-start.sh` path, a case an unticked `⟦puts-back: <file>::<case>⟧` step already names is left out of the judgement, so a REJECT there adds no second step for it, and when no case is left to judge the resume goes on, as `preflight.sh` does ⟦added⟧ ⟦criterion 2⟧ | 1 | 1/5 | nothing-structural | PASS | 0 | 126 | 0.25 |
| `resume-start.sh` commits the step a REJECT there added, the ledger and its `-added.md` record alone, as a `plan:` commit, so `step-tick.sh`'s `rerecord-earlier` finds a commit holding it ⟦criterion 2⟧ | 1 | 1/5 | structural-owed | PASS | 0 | 141 | 0.35 |
| A REJECT there of a case that a ticked `⟦puts-back: <file>::<case>⟧` step names runs `bail.sh <n> revise-exhausted test-change`, its note naming the case and the reason, and stops `resume-start.sh` with exit 1, its last line `stopped at 4 bailed revise-exhausted`, adding no step ⟦criterion 3⟧ | 1 | 0/5 | nothing-left | skipped | 0 | 28 | 0.13 |
| When preflight carried no rebase conflict and `.tdd/issue-<n>-rebased-from` is still there (an earlier launch's no-answer bail or killed conductor left its cases with no verdict), `resume-start.sh`, before it picks the next step, runs `rerecord-rebased` against the file's last sha and judges the cases it names; the committed `test_4389_a_clean_run_makes_the_calls_of_the_ordered_list_in_its_order` pins that without the file none runs ⟦criterion 1⟧ | 1 | 0/5 | nothing-left | skipped | 0 | 30 | 0.16 |
| When `resume-start.sh` exits 3 waiting on the `verdict-test-change` it launched for a leftover `.tdd/issue-<n>-rebased-from`, the next call only waits for that leaf and acts on its verdict: it re-runs no `rerecord-rebased` and launches no second one ⟦added⟧ ⟦criterion 1⟧ | 1 | 0/5 | nothing-left | skipped | 0 | 15 | 0.10 |
| When that `rerecord-rebased` against the file's last sha exits 0 or 3, no case is left to judge: `resume-start.sh` launches no `verdict-test-change`, removes `.tdd/issue-<n>-rebased-from` and goes on to pick the next step ⟦criterion 1⟧ | 1 | 0/5 | nothing-left | skipped | 0 | 24 | 0.13 |
| fix what verify-branch rejected: UNPINNED: preflight launching the verdict only after a `rerecord-rebased` exit 1 (it currently judges any exit but 0 or 3 that names a case, unlike `resume_rebase.py`, and adding `code != 1` stays green) ⟦passes-at-base⟧ ⟦branch-repair⟧ ⟦criterion 4⟧ | 1 | 0/5 | nothing-left | skipped | 0 | 15 | 0.09 |
| fix what verify-branch rejected: UNPINNED: a `fused.Stop` while `preflight` launches the test-change verdict (stop request, spec capture or launch failure) ends in a `stopped at 3 …` line ⟦passes-at-base⟧ ⟦branch-repair⟧ ⟦criterion 4⟧ | 1 | 0/5 | nothing-left | skipped | 0 | 16 | 0.12 |
| fix what verify-branch rejected: UNPINNED: an `add-ledger-step.sh` failure under `resume-start` after a REJECT ends in a `stopped at 4 …` line ⟦passes-at-base⟧ ⟦branch-repair⟧ ⟦criterion 4⟧ | 1 | 0/5 | nothing-left | skipped | 0 | 22 | 0.12 |
| fix what verify-branch rejected: UNPINNED: once preflight has settled a waited test-change verdict, its `-preflight-wait` record is dropped, so a later call does not settle it again ⟦passes-at-base⟧ ⟦branch-repair⟧ ⟦criterion 4⟧ | 1 | 0/5 | nothing-left | skipped | 0 | 21 | 0.11 |

#### Structural pass

Stopped: nothing-structural

#### Refactor totals

| step | passes | transforms | landed nothing | stopped |
| --- | ---: | ---: | ---: | --- |
| `build-verify-prompt.sh test-change` finds a case's locked body, and the helpers it called there, in the history of a commit `.tdd/issue-<n>-rebased-from` names, one sha a line, when no revision of `HEAD`'s history holds it, as after a rebase that merged the default branch's edit into the case; the committed `test-change` case of a body no revision holds pins the exit 2 without that file ⟦criterion 1⟧ | 1 | 0 | 1 | nothing-left 1 |
| `preflight.sh`, when `tests-frozen.sh rerecord-rebased` exits 1, launches `verdict-test-change` once over every case its `<case> (<owning step>)` lines name, each as `<file>::<case>` resolved from the owning step's frozen record, with the run's recorded branch base; the committed `test_4023_rerecord_rebased_exit_3_goes_on_and_any_other_failure_stops` pins that an exit 1 naming no recorded case stops at 3 ⟦criterion 1⟧ | 1 | 1 | 0 | structural-owed 1 |
| `preflight.sh` has written the pre-rebase sha to `.tdd/issue-<n>-rebased-from` before it launches `verdict-test-change`, so the prompt can find the locked body ⟦criterion 1⟧ | 1 | 0 | 1 | nothing-left 1 |
| When `.tdd/issue-<n>-rebased-from` already holds an earlier rebase's sha, `preflight.sh` adds the new one after it and keeps the earlier, so a second rebase loses no history holding a locked body ⟦criterion 1⟧ | 1 | 0 | 1 | nothing-left 1 |
| `preflight.sh` exits 3, its last line `waiting on verdict-test-change`, when that leaf's wait slice runs out ⟦criterion 1⟧ | 1 | 1 | 0 | structural-owed 1 |
| When that leaf ends within the wait slice, `preflight.sh` does not exit 3 waiting on it: it reads the verdict in the same call ⟦criterion 1⟧ | 1 | 0 | 1 | nothing-left 1 |
| Before that launch, a worktree holding no `.tdd/issue-<n>-spec.md` (one cut again on another machine) gets it from `capture-spec.sh <n>`, since `run-start.sh` writes it only after preflight ⟦criterion 1⟧ | 1 | 0 | 1 | nothing-left 1 |
| A `.tdd/issue-<n>-spec.md` the worktree already holds is not captured again before that launch ⟦criterion 1⟧ | 1 | 0 | 1 | nothing-left 1 |
| In a cloud-root run, the worktree is handed to uid 1000 before `verdict-test-change` is launched, as the baseline's end hands it before the first leaf ⟦criterion 1⟧ | 1 | 2 | 0 | structural-owed 1 |
| `preflight.sh` called again by the same conductor while `verdict-test-change` runs only waits for that leaf: it launches no second one and repeats no call already made, the rebase and `rerecord-rebased` included ⟦criterion 1⟧ | 1 | 0 | 1 | nothing-left 1 |
| On verdict 0 `preflight.sh` runs `tests-frozen.sh rerecord-approved` with the text of `.tdd/verify-test-change.reason` as `--approval` and the judged ids, then goes on to the second `worktree-setup.sh` call and the baseline ⟦criterion 1⟧ | 1 | 1 | 0 | structural-owed 1 |
| On verdict 0 `preflight.sh` posts `comment.sh <n> test-change` with the judged ids once `rerecord-approved` has exited 0 ⟦criterion 1⟧ | 1 | 1 | 0 | structural-owed 1 |
| A `verdict-test-change` that exits 2 runs `bail.sh <n> no-verdict test-change` and stops `preflight.sh` with exit 2, its last line `stopped at 3 bailed no-verdict`, re-recording nothing and adding no step ⟦criterion 1⟧ | 1 | 0 | 1 | nothing-left 1 |
| A `preflight.sh` call that resumes a waiting `verdict-test-change` acts on the verdict it reads as the launching call does, instead of raising the saved refusal whatever the verdict is: on a PASS it re-records the judged cases through `rerecord-approved`, posts the `test-change` comment and goes on to the second `worktree-setup.sh` call and the baseline ⟦added⟧ ⟦criterion 1⟧ | 1 | 1 | 0 | structural-owed 1 |
| A `verdict-test-change` that exits 2 while `stop-requested.sh` exits 0 printing `now` stops `preflight.sh` with exit 2 and runs no `bail.sh` ⟦criterion 1⟧ | 1 | 1 | 0 | nothing-structural 1 |
| Once every named case is settled, `preflight.sh` has removed `.tdd/issue-<n>-rebased-from` ⟦criterion 1⟧ | 1 | 0 | 1 | nothing-left 1 |
| `tests-frozen.sh check-earlier` does not refuse a changed case that an unticked ledger step names in a trailing `⟦puts-back: <file>::<case>⟧` mark, so a pending refactor's close and the repair step's own checks go on until that step has run ⟦criterion 2⟧ | 1 | 0 | 1 | nothing-left 1 |
| On verdict 1 `preflight.sh` adds, through `add-ledger-step.sh`, one step before the next unchecked step, saying to put back in the named case the check the verifier's reason names, carrying that reason and marked `⟦puts-back: <file>::<case>⟧ ⟦diff-checked⟧` ⟦criterion 2⟧ | 1 | 0 | 1 | nothing-left 1 |
| `preflight.sh` commits the step a REJECT added, the ledger and its `-added.md` record alone, as a `plan:` commit ⟦criterion 2⟧ | 1 | 2 | 0 | structural-owed 1 |
| Once the step a REJECT added is committed, `preflight.sh` goes on to the second `worktree-setup.sh` call and the baseline instead of stopping ⟦criterion 2⟧ | 1 | 0 | 1 | nothing-left 1 |
| After a REJECT that names only some of the judged cases, the cases it does not name are judged again by a further `verdict-test-change`, so its PASS re-records them and no locked case is left refused without a step ⟦criterion 2⟧ | 1 | 0 | 1 | nothing-left 1 |
| When the ledger has no unchecked step, the step a REJECT adds goes after its last step ⟦criterion 2⟧ | 1 | 0 | 1 | nothing-left 1 |
| When the next unchecked step carries no `⟦criterion k⟧` tag, the step a REJECT adds carries the criterion of the step that locked the case, so `add-ledger-step.sh` does not refuse it ⟦criterion 2⟧ | 1 | 0 | 1 | nothing-left 1 |
| When neither the next unchecked step nor the step that locked the case carries a `⟦criterion k⟧` tag, the step a REJECT adds carries the first criterion any ledger step names, and criterion 1 when none names one, so `add-ledger-step.sh` does not refuse it ⟦criterion 2⟧ | 1 | 0 | 1 | nothing-left 1 |
| A case an unticked `⟦puts-back: <file>::<case>⟧` step already names is left out of the judgement, so a resume before that step ran adds no second step for it ⟦criterion 2⟧ | 1 | 0 | 1 | nothing-left 1 |
| A REJECT of a case that a ticked `⟦puts-back: <file>::<case>⟧` step names runs `bail.sh <n> revise-exhausted test-change`, its note naming the case and the reason, and stops `preflight.sh` with exit 1, its last line `stopped at 3 bailed revise-exhausted`, adding no step ⟦criterion 3⟧ | 1 | 0 | 1 | nothing-left 1 |
| `resume-start.sh`, when the `rerecord-rebased` after a carried rebase's verify-rebase PASS exits 1, launches `verdict-test-change` over the named cases ⟦criterion 1⟧ | 1 | 0 | 1 | nothing-left 1 |
| `resume-start.sh` still stops at 4 with exit 1, launching no `verdict-test-change`, when that `rerecord-rebased` exits 1 naming no recorded case ⟦passes-at-base⟧ ⟦criterion 1⟧ | 1 | 1 | 0 | nothing-left 1 |
| `resume-start.sh` stops at 4, launching no `verdict-test-change`, when that `rerecord-rebased` exits 2 or any code other than 0, 1 and 3 ⟦passes-at-base⟧ ⟦criterion 1⟧ | 1 | 0 | 1 | nothing-left 1 |
| `resume-start.sh` has added the pre-rebase sha to `.tdd/issue-<n>-rebased-from` before that launch, keeping any sha it already holds ⟦criterion 1⟧ | 1 | 0 | 1 | nothing-left 1 |
| On verdict 0 there, `resume-start.sh` re-records the judged cases through `rerecord-approved` with the text of `.tdd/verify-test-change.reason` as `--approval` ⟦criterion 1⟧ | 1 | 0 | 1 | nothing-left 1 |
| On verdict 0 there, `resume-start.sh` posts `comment.sh <n> test-change` with the judged ids once `rerecord-approved` has exited 0 ⟦criterion 1⟧ | 1 | 0 | 1 | nothing-left 1 |
| Once that PASS is re-recorded and commented, `resume-start.sh` goes on in the same call to pick the next step and settle its `step=` and `pr_url=` lines ⟦criterion 1⟧ | 1 | 1 | 0 | structural-owed 1 |
| A `verdict-test-change` that exits 2 there runs `bail.sh <n> no-verdict test-change` and stops `resume-start.sh` with exit 2, its last line `stopped at 4 bailed no-verdict`, re-recording nothing and adding no step ⟦criterion 1⟧ | 1 | 0 | 1 | nothing-left 1 |
| A `verdict-test-change` that exits 2 there while `stop-requested.sh` exits 0 printing `now` stops `resume-start.sh` with exit 2 and runs no `bail.sh` ⟦criterion 1⟧ | 1 | 1 | 0 | nothing-left 1 |
| Once every case named there is settled, `resume-start.sh` has removed `.tdd/issue-<n>-rebased-from` ⟦criterion 1⟧ | 1 | 0 | 1 | nothing-left 1 |
| `resume-start.sh` called again while that `verdict-test-change` runs waits for it, launching no `develop-rebase`, no `verdict-rebase` and no second push ⟦criterion 1⟧ | 1 | 0 | 1 | nothing-left 1 |
| After a REJECT there, the step it added is the one `resume-start.sh` picks and settles as `step=`, not the step that was next before it ⟦criterion 2⟧ | 1 | 0 | 1 | nothing-left 1 |
| On the `resume-start.sh` path, a REJECT that names only some of the judged cases adds a put-back step for the named cases alone, and the cases it does not name are judged again by a further `verdict-test-change`, as `preflight.sh` does ⟦added⟧ ⟦criterion 2⟧ | 1 | 0 | 1 | nothing-left 1 |
| On the `resume-start.sh` path, a case an unticked `⟦puts-back: <file>::<case>⟧` step already names is left out of the judgement, so a REJECT there adds no second step for it, and when no case is left to judge the resume goes on, as `preflight.sh` does ⟦added⟧ ⟦criterion 2⟧ | 1 | 1 | 0 | nothing-structural 1 |
| `resume-start.sh` commits the step a REJECT there added, the ledger and its `-added.md` record alone, as a `plan:` commit, so `step-tick.sh`'s `rerecord-earlier` finds a commit holding it ⟦criterion 2⟧ | 1 | 1 | 0 | structural-owed 1 |
| A REJECT there of a case that a ticked `⟦puts-back: <file>::<case>⟧` step names runs `bail.sh <n> revise-exhausted test-change`, its note naming the case and the reason, and stops `resume-start.sh` with exit 1, its last line `stopped at 4 bailed revise-exhausted`, adding no step ⟦criterion 3⟧ | 1 | 0 | 1 | nothing-left 1 |
| When preflight carried no rebase conflict and `.tdd/issue-<n>-rebased-from` is still there (an earlier launch's no-answer bail or killed conductor left its cases with no verdict), `resume-start.sh`, before it picks the next step, runs `rerecord-rebased` against the file's last sha and judges the cases it names; the committed `test_4389_a_clean_run_makes_the_calls_of_the_ordered_list_in_its_order` pins that without the file none runs ⟦criterion 1⟧ | 1 | 0 | 1 | nothing-left 1 |
| When `resume-start.sh` exits 3 waiting on the `verdict-test-change` it launched for a leftover `.tdd/issue-<n>-rebased-from`, the next call only waits for that leaf and acts on its verdict: it re-runs no `rerecord-rebased` and launches no second one ⟦added⟧ ⟦criterion 1⟧ | 1 | 0 | 1 | nothing-left 1 |
| When that `rerecord-rebased` against the file's last sha exits 0 or 3, no case is left to judge: `resume-start.sh` launches no `verdict-test-change`, removes `.tdd/issue-<n>-rebased-from` and goes on to pick the next step ⟦criterion 1⟧ | 1 | 0 | 1 | nothing-left 1 |
| fix what verify-branch rejected: UNPINNED: preflight launching the verdict only after a `rerecord-rebased` exit 1 (it currently judges any exit but 0 or 3 that names a case, unlike `resume_rebase.py`, and adding `code != 1` stays green) ⟦passes-at-base⟧ ⟦branch-repair⟧ ⟦criterion 4⟧ | 1 | 0 | 1 | nothing-left 1 |
| fix what verify-branch rejected: UNPINNED: a `fused.Stop` while `preflight` launches the test-change verdict (stop request, spec capture or launch failure) ends in a `stopped at 3 …` line ⟦passes-at-base⟧ ⟦branch-repair⟧ ⟦criterion 4⟧ | 1 | 0 | 1 | nothing-left 1 |
| fix what verify-branch rejected: UNPINNED: an `add-ledger-step.sh` failure under `resume-start` after a REJECT ends in a `stopped at 4 …` line ⟦passes-at-base⟧ ⟦branch-repair⟧ ⟦criterion 4⟧ | 1 | 0 | 1 | nothing-left 1 |
| fix what verify-branch rejected: UNPINNED: once preflight has settled a waited test-change verdict, its `-preflight-wait` record is dropped, so a later call does not settle it again ⟦passes-at-base⟧ ⟦branch-repair⟧ ⟦criterion 4⟧ | 1 | 0 | 1 | nothing-left 1 |
| issue | 50 | ? | ? | nothing-left 38, nothing-structural 3, structural-owed 9 |

#### Test-command seconds, by tier

| tier | run 1 s | run 2 s | run 3 s | run 4 s | run 5 s | run 6 s | run 7 s | run 8 s | run 9 s | run 10 s | run 11 s | run 12 s | run 13 s | run 14 s | run 15 s | run 16 s | run 17 s | run 18 s | run 19 s | run 20 s | run 21 s | run 22 s | run 23 s | run 24 s | run 25 s | run 26 s | run 27 s | run 28 s | run 29 s | run 30 s | run 31 s | run 32 s | run 33 s | run 34 s | run 35 s | run 36 s | run 37 s | run 38 s | run 39 s | run 40 s | run 41 s | run 42 s | run 43 s | run 44 s | run 45 s | run 46 s | run 47 s | run 48 s | run 49 s | run 50 s | run 51 s | run 52 s | run 53 s | run 54 s | run 55 s | run 56 s | run 57 s | run 58 s | run 59 s | run 60 s | run 61 s | run 62 s | run 63 s | run 64 s | run 65 s | run 66 s | run 67 s | run 68 s | run 69 s | run 70 s | run 71 s | run 72 s | run 73 s | run 74 s | run 75 s | run 76 s | run 77 s | run 78 s | run 79 s | run 80 s | run 81 s | run 82 s | run 83 s | run 84 s | run 85 s | run 86 s | run 87 s | run 88 s | run 89 s | run 90 s | run 91 s | run 92 s | run 93 s | run 94 s | run 95 s | run 96 s | run 97 s | run 98 s | run 99 s | run 100 s | run 101 s | run 102 s | run 103 s | run 104 s | run 105 s | run 106 s | run 107 s | run 108 s | run 109 s | run 110 s | run 111 s | run 112 s | run 113 s | run 114 s | run 115 s | run 116 s | run 117 s | run 118 s | run 119 s | run 120 s | run 121 s | run 122 s | run 123 s | run 124 s | run 125 s | run 126 s | run 127 s | run 128 s | run 129 s | run 130 s | run 131 s | run 132 s | run 133 s | run 134 s | run 135 s | run 136 s | run 137 s | run 138 s | run 139 s | run 140 s | run 141 s | run 142 s | run 143 s | run 144 s | run 145 s | run 146 s | run 147 s | run 148 s | run 149 s | run 150 s | run 151 s | run 152 s | run 153 s | run 154 s | run 155 s | run 156 s | run 157 s | run 158 s | run 159 s | run 160 s | run 161 s | run 162 s | run 163 s | run 164 s | run 165 s | run 166 s | run 167 s | run 168 s | run 169 s | run 170 s | run 171 s | run 172 s | run 173 s | run 174 s | run 175 s | run 176 s | run 177 s | run 178 s | run 179 s | run 180 s | run 181 s | run 182 s | run 183 s | run 184 s | run 185 s | run 186 s | run 187 s | run 188 s | run 189 s | run 190 s | run 191 s | run 192 s | run 193 s | run 194 s | run 195 s | run 196 s | run 197 s | run 198 s | run 199 s | run 200 s | run 201 s | run 202 s | run 203 s | run 204 s | run 205 s | run 206 s | run 207 s | run 208 s | run 209 s | run 210 s | run 211 s | run 212 s | run 213 s | run 214 s | run 215 s | run 216 s | run 217 s | run 218 s | run 219 s | run 220 s | run 221 s | run 222 s | run 223 s | run 224 s | run 225 s | run 226 s | run 227 s | run 228 s | run 229 s | run 230 s | run 231 s | run 232 s | run 233 s | run 234 s | run 235 s | run 236 s | run 237 s | run 238 s | run 239 s | run 240 s | run 241 s | run 242 s | run 243 s | run 244 s | run 245 s | run 246 s | run 247 s | run 248 s | run 249 s | run 250 s | run 251 s | run 252 s | run 253 s | run 254 s | run 255 s | run 256 s | run 257 s | run 258 s | run 259 s | run 260 s | run 261 s | run 262 s | run 263 s | run 264 s | run 265 s | run 266 s | run 267 s | run 268 s | run 269 s | run 270 s | run 271 s | run 272 s | run 273 s | run 274 s | run 275 s | run 276 s | run 277 s | run 278 s | run 279 s | run 280 s | run 281 s | run 282 s | run 283 s | run 284 s | run 285 s | run 286 s | run 287 s | run 288 s | run 289 s | run 290 s | run 291 s | run 292 s | run 293 s | run 294 s | run 295 s | run 296 s | run 297 s | run 298 s | run 299 s | run 300 s | run 301 s | run 302 s | run 303 s | run 304 s | run 305 s | run 306 s | run 307 s | run 308 s | run 309 s | run 310 s | run 311 s | run 312 s | run 313 s | run 314 s | run 315 s | run 316 s | run 317 s | run 318 s | run 319 s | run 320 s | run 321 s | run 322 s | run 323 s | run 324 s | run 325 s | run 326 s | run 327 s | run 328 s | run 329 s | run 330 s | run 331 s | run 332 s | run 333 s | run 334 s | run 335 s | run 336 s | run 337 s | run 338 s | run 339 s | run 340 s | run 341 s | run 342 s | run 343 s | run 344 s | run 345 s | run 346 s | run 347 s | run 348 s | run 349 s | run 350 s | run 351 s | run 352 s | run 353 s | run 354 s | run 355 s | run 356 s | run 357 s | run 358 s | run 359 s | run 360 s | run 361 s | run 362 s | run 363 s | run 364 s | run 365 s | run 366 s | run 367 s | run 368 s | run 369 s | run 370 s | run 371 s | run 372 s | run 373 s | run 374 s | run 375 s | run 376 s | run 377 s | run 378 s | run 379 s | run 380 s | run 381 s | run 382 s | run 383 s | run 384 s | run 385 s | run 386 s | run 387 s | run 388 s | run 389 s | run 390 s | run 391 s | run 392 s | run 393 s | run 394 s | run 395 s | run 396 s | run 397 s | run 398 s | run 399 s | run 400 s | run 401 s | run 402 s | run 403 s | run 404 s | run 405 s | run 406 s | run 407 s | run 408 s | run 409 s | run 410 s | run 411 s | run 412 s | run 413 s | run 414 s | run 415 s | run 416 s | run 417 s | run 418 s | run 419 s | run 420 s | run 421 s | run 422 s | run 423 s | run 424 s | run 425 s | run 426 s | run 427 s | run 428 s | run 429 s | run 430 s | run 431 s | run 432 s | run 433 s | run 434 s | run 435 s |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| changed | 12 | 11 | 11 | 9 | 9 | 15 | 10 | 13 | 7 | 14 | 34 | 0 | 19 | 23 | 24 | 10 | 11 | 13 | 35 | 0 | 11 | 10 | 11 | 11 | 13 | 31 | 0 | 11 | 11 | 13 | 34 | 0 | 23 | 22 | 23 | 10 | 21 | 23 | 13 | 11 | 10 | 13 | 33 | 13 | 11 | 11 | 12 | 33 | 13 | 11 | 11 | 13 | 33 | 0 | 10 | 10 | 15 | 32 | 0 | 11 | 10 | 13 | 10 | 10 | 13 | 32 | 0 | 11 | 11 | 13 | 34 | 0 | 23 | 24 | 24 | 11 | 11 | 11 | 10 | 12 | 33 | 0 | 24 | 14 | 10 | 10 | 11 | 10 | 11 | 15 | 33 | 0 | 11 | 10 | 11 | 10 | 11 | 11 | 13 | 32 | 0 | 13 | 3 | 10 | 10 | 9 | 10 | 10 | 12 | 32 | 0 | 10 | 13 | 11 | 10 | 12 | 34 | 0 | 8 | 6 | 7 | 19 | 19 | 83 | 0 | 7 | 11 | 11 | 15 | 34 | 0 | 11 | 11 | 17 | 33 | 15 | 11 | 10 | 14 | 10 | 11 | 14 | 33 | 13 | 7 | 11 | 7 | 7 | 10 | 12 | 34 | 0 | 7 | 11 | 12 | 12 | 7 | 11 | 7 | 11 | 12 | 34 | 0 | 11 | 6 | 8 | 10 | 12 | 12 | 33 | 0 | 7 | 10 | 12 | 12 | 11 | 10 | 11 | 12 | 34 | 0 | 7 | 7 | 21 | 21 | 82 | 20 | 21 | 81 | 0 | 7 | 10 | 11 | 36 | 0 | 11 | 12 | 15 | 42 | 0 | 11 | 12 | 18 | 41 | 0 | 11 | 10 | 50 | 14 | 11 | 11 | 13 | 40 | 13 | 11 | 12 | 12 | 15 | 40 | 14 | 10 | 10 | 12 | 38 | 13 | 11 | 11 | 10 | 10 | 13 | 38 | 0 | 18 | 10 | 11 | 10 | 16 | 37 | 0 | 15 | 15 | 17 | 7 | 11 | 11 | 15 | 42 | 14 | 16 | 41 | 0 | 11 | 9 | 17 | 46 | 0 | 11 | 11 | 16 | 12 | 11 | 15 | 39 | 0 | 11 | 10 | 11 | 10 | 14 | 40 | 0 | 11 | 11 | 13 | 38 | 12 | 10 | 11 | 10 | 12 | 40 | 12 | 10 | 10 | 11 | 10 | 12 | 38 | 0 | 13 | 13 | 11 | 10 | 12 | 40 | 0 | 13 | 12 | 11 | 11 | 12 | 40 | 0 | 7 | 11 | 12 | 41 | 0 | 7 | 11 | 13 | 41 | 13 | 11 | 11 | 13 | 40 | 0 | 11 | 11 | 10 | 11 | 10 | 27 | 52 | 25 | 53 | 12 | 11 | 11 | 11 | 21 | 22 | 21 | 19 | 22 | 21 | 21 | 14 | 14 | 13 | 14 | 3 | 12 | 11 | 11 | 11 | 10 | 10 | 9 | 9 | 11 | 10 | 38 | 10 | 10 | 9 | 20 | 21 | 12 | 22 | 21 | 19 | 11 | 10 | 10 | 12 | 10 | 9 | 10 | 10 | 48 | 10 | 47 | 20 | 20 | 52 | 18 | 20 | 6 | 47 | 3 | 47 | 7 | 7 | 7 | 11 | 7 | 8 | 8 | 11 | 11 | 14 | 43 | 0 | 7 | 7 | 7 | 7 | 11 | 7 | 11 | 10 | 13 | 43 | 14 | 7 | 10 | 11 | 40 | 0 | 11 | 10 | 10 | 7 | 11 | 9 | 11 | 12 | 10 | 14 | 44 | 13 | 11 | 11 | 11 | 11 | 7 | 12 | 10 | 11 | 10 | 10 | 10 | 11 |
| fast | 47 | 48 | 45 | 93 | 0 | 45 | 90 | 0 | 46 | 46 | 76 | 0 | 46 | 76 | 0 | 45 | 78 | 0 | 47 | 47 | 47 | 46 | 45 | 48 | 77 | 0 | 44 | 77 | 0 | 45 | 78 | 0 | 45 | 78 | 0 | 44 | 45 | 75 | 0 | 47 | 77 | 0 | 50 | 45 | 76 | 0 | 48 | 46 | 75 | 0 | 46 | 76 | 0 | 47 | 45 | 45 | 45 | 76 | 0 | 46 | 46 | 77 | 0 | 47 | 47 | 78 | 0 | 48 | 80 | 0 | 49 | 80 | 0 | 47 | 46 | 79 | 0 | 47 | 77 | 0 | 47 | 47 | 47 | 80 | 0 | 48 | 47 | 78 | 0 | 46 | 47 | 46 | 77 | 0 | 46 | 47 | 76 | 0 | 47 | 77 | 0 | 46 | 76 | 0 | 55 | 87 | 0 | 64 | 87 | 0 | 48 | 48 | 80 | 0 | 50 | 83 | 0 | 46 | 75 | 0 | 46 | 75 | 0 | 46 | 75 | 0 | 45 | 47 | 83 | 0 | 49 | 79 | 0 | 50 | 84 | 0 | 54 | 47 | 78 | 0 | 47 | 77 | 0 | 47 | 79 | 0 | 46 | 79 | 0 | 46 | 77 | 0 | 49 | 48 | 78 | 0 | 49 | 49 | 78 | 0 | 47 | 81 | 0 | 48 | 81 | 0 | 46 | 78 | 0 | 47 | 47 | 47 | 48 | 48 | 47 | 46 | 47 | 46 | 45 | 44 | 43 | 48 | 48 | 47 | 46 | 45 | 42 | 42 | 46 | 41 | 43 | 44 | 44 | 45 | 43 | 43 | 45 | 44 | 47 | 47 | 48 | 82 | 0 | 46 | 78 | 0 | 47 | 77 | 0 | 58 | 49 | 85 | 0 |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |
| target | 3 | 3 | 3 | 2 | 3 | 3 | 3 | 3 | 3 | 2 | 3 | 2 | 2 | 2 | 3 | 3 | 3 | 3 | 3 | 2 | 2 | 3 | 3 | 3 | 3 | 3 | 3 | 3 | 3 | 3 | 3 | 3 | 3 | 3 | 3 | 3 | 3 | 3 | 3 | 3 | 3 | 2 | 4 | 4 | 3 | 0 | 3 | 3 | 3 | 3 | 3 | 2 | 3 | 3 | 3 | 3 | 3 | 3 | 3 | 3 | 3 | 3 | 3 | 3 | 3 | 3 | 3 | 3 | 0 | 3 | 3 | 3 | 4 | 2 | 3 | 3 | 3 | 3 | 2 | 3 | 3 | 3 | 3 | 3 | 3 | 3 | 3 | 2 | 3 | 3 | 3 | 3 | 3 | 2 | 3 | 3 | 2 | 3 | 3 | 3 | 3 | 3 | 3 | 3 | 3 | 2 | 2 | 3 | 2 | 2 | 2 | 3 | 3 |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |

#### Stages

| stage | runs | ok | failed | no answer | nothing | unended | wall s |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| preflight | 6 | 6 | 0 | 0 | 0 | 0 | 801 |
| baseline | 7 | 7 | 0 | 0 | 0 | 0 | 665 |
| plan | 1 | 1 | 0 | 0 | 0 | 0 | 167 |
| push | 120 | 120 | 0 | 0 | 0 | 0 | 265 |
| draft-pr | 1 | 1 | 0 | 0 | 0 | 0 | 2 |
| rebase | 30 | 3 | 0 | 13 | 14 | 0 | 92 |
| refactor-loop | 49 | 45 | 0 | 0 | 0 | 4 | 7129 |
| structural | 2 | 2 | 0 | 0 | 0 | 0 | 3897 |
| branch-checks | 9 | 8 | 1 | 0 | 0 | 0 | 1032 |

#### Total

| run | turns | input | output | cache read | cache creation | $ |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| total | 4935 | 7582 | 2053540 | 161822205 | 20545891 | 104.24 |

Not counted: the CI wait after readying and `pr-finish.sh`, which run after this report is committed.

#### Green rejects

| step | attempt | route | check | reason |
| --- | ---: | --- | ---: | --- |
| A case an unticked `⟦puts-back: <file>::<case>⟧` step already names is left out of the judgement, so a resume before that step ran adds no second step for it ⟦criterion 2⟧ | 1 | revise | 3 | The target test, `make unit` and the affected test files are green, but when every refused case is already named by an unticked put-back step, `preflight.py:91` raises `Stop` with exit 1 (confirmed by probe), so a resume before the repair step ran stops the run instead of leaving the case out and going on. |
| A `verdict-test-change` that exits 2 there runs `bail.sh <n> no-verdict test-change` and stops `resume-start.sh` with exit 2, its last line `stopped at 4 bailed no-verdict`, re-recording nothing and adding no step ⟦criterion 1⟧ | 1 | revise |  | `skills/tdd/scripts/veri/resume_rebase.py:176` discards the exit code of the new `bail.sh` call (printed by `discarded-exit.sh`) and the spec does not say that failure is ignored, although the target test, `make unit` and the covering test files are green. |

Green rejects by route: revise 2
Green rejects by check: 3 1, unnamed 1

#### Launch cost, by role

| role | model | leaves | first-turn cache creation | first-turn cache read | first-turn input |
| --- | --- | ---: | ---: | ---: | ---: |
| developer | claude-sonnet-5-6 | 288 | 2766413 | 1858253 | 576 |
| verifier | claude-sonnet-5-6 | 203 | 2105627 | 1359101 | 406 |
| developer | claude-opus-5-6 | 13 | 198018 | 6145 | 26 |
| grader | claude-sonnet-5-5 | 12 | 75627 | 33886 | 24 |
| author | claude-sonnet-5-6 | 3 | 49307 | 6610 | 6 |

Gradings: 6, PASS 3, REJECT 3, cost $0.31, efforts default
