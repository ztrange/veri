### 📊 Metrics — issue 5027

Wall time for the issue: 7756 s, from the last `resume`, or the first event of the log when there is none, to the mark that ended the run.
Seconds the machine was not running inside that span: 0 s, excluded from it.
Steps done: unknown of 2 planned.
Outcome: the run bailed — no-verdict, a system failure.
Lane: ready-for-agent
Cost is every leaf of the run, and the conductor own spending.
Conductor own spending: $1.81 over 43 turns, in 1 sessions, on opus (estimate).
The Conductor own spending figure is estimated: the output tokens of a session without a result record are not yet known.
Conductor context: first turn 85519 tokens, largest 116456 tokens

#### Conductor per turn

| turn | dollars | context |
| --- | ---: | ---: |
| 1 | $0.54 | 85519 |
| 2 | $0.03 | 87169 |
| 3 | $0.02 | 87773 |
| 4 | $0.03 | 89560 |
| 5 | $0.03 | 91238 |
| 6 | $0.02 | 92075 |
| 7 | $0.03 | 93714 |
| 8 | $0.05 | 97060 |
| 9 | $0.03 | 98810 |
| 10 | $0.02 | 99437 |
| 11 | $0.05 | 102584 |
| 12 | $0.02 | 102906 |
| 13 | $0.02 | 103084 |
| 14 | $0.04 | 105012 |
| 15 | $0.02 | 105344 |
| 16 | $0.02 | 105763 |
| 17 | $0.02 | 105997 |
| 18 | $0.03 | 106665 |
| 19 | $0.03 | 107417 |
| 20 | $0.03 | 108135 |
| 21 | $0.03 | 108763 |
| 22 | $0.02 | 109085 |
| 23 | $0.02 | 109294 |
| 24 | $0.03 | 109732 |
| 25 | $0.03 | 110213 |
| 26 | $0.03 | 111045 |
| 27 | $0.03 | 112037 |
| 28 | $0.03 | 112456 |
| 29 | $0.03 | 113240 |
| 30 | $0.03 | 113713 |
| 31 | $0.03 | 114250 |
| 32 | $0.03 | 114675 |
| 33 | $0.03 | 115356 |
| 34 | $0.03 | 115809 |
| 35 | $0.03 | 116234 |
| 36 | $0.03 | 116456 |
| 37 | $0.12 | 33302 |
| 38 | $0.01 | 34299 |
| 39 | $0.02 | 35567 |
| 40 | $0.03 | 38035 |
| 41 | $0.02 | 39265 |
| 42 | $0.07 | 46422 |
| 43 | $0.01 | 46873 |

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
| between | 26 | 1.32 |
| preflight | 1 | 0.03 |
| plan | 4 | 0.13 |
| develop-green | 9 | 0.25 |
| verify-green | 1 | 0.02 |
| develop-red-missing | 1 | 0.03 |
| revise-green | 1 | 0.03 |

Models requested: VERI_MODEL unset, VERI_MODEL_DEVELOPER unset, VERI_MODEL_VERIFIER unset, VERI_MODEL_REVISE unset, VERI_MODEL_REVISE_GREEN unset, VERI_EFFORT_VERIFIER unset; models that answered: claude-opus-5-5, claude-sonnet-5-5.

#### By phase

| phase | attempts | PASS | REJECT | kills | wall s | API s | turns | input | output | cache read | cache creation | $ |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| plan | 1 | 1 | 0 | 0 | 14 | 10 | 2 | 4 | 1379 | 30649 | 19653 | 0.07 |
| red | 3 | 2 | 0 | 0 | 468 | 81 | 28 | 54 | 10231 | 733863 | 82681 | 0.38 |
| green | 7 | 0 | 2 | 0 | 1938 | 187 | 54 | 104 | 23850 | 1405416 | 161255 | 0.94 |
| red-missing | 1 | 0 | 0 | 0 | 58 | 40 | 11 | 22 | 5543 | 329840 | 36388 | 0.18 |

#### REJECT outcomes

| phase | REJECT | caught | flipped | overturned | unresolved | pending | untracked |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| green | 2 | 0 | 0 | 0 | 2 | 0 | 0 |

#### By model

| role | model | attempts | PASS | REJECT | kills | wall s | API s | turns | input | output | cache read | cache creation | $ |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| verifier | claude-sonnet-5-5 | 7 | 3 | 2 | 0 | 799 | 112 | 37 | 72 | 14293 | 837284 | 125651 | 0.54 |
| developer | claude-sonnet-5-5 | 2 | 0 | 0 | 0 | 178 | 74 | 23 | 44 | 10238 | 705232 | 74860 | 0.36 |
| developer | claude-opus-5-5 | 3 | 0 | 0 | 0 | 1501 | 132 | 35 | 68 | 16472 | 957252 | 99466 | 0.67 |

#### Revise-green, by model

| model | leaves | PASS | REJECT |
| --- | ---: | ---: | ---: |
| claude-opus-5-5 | 1 | 0 | 0 |

#### Rework and waste, by phase

| phase | rework wall s | rework $ | waste wall s | waste $ |
| --- | ---: | ---: | ---: | ---: |
| plan | 0 | 0.00 | 0 | 0.00 |
| red | 0 | 0.00 | 468 | 0.38 |
| green | 0 | 0.00 | 1938 | 0.94 |
| red-missing | 0 | 0.00 | 58 | 0.18 |

#### By step

| step | attempts | PASS | REJECT | kills | retries | no-verdict | API s | turns | input | output | cache read | cache creation | $ | wall s | revise | refactor | stopped | crossed at | split | kind |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | --- | --- | --- | --- | --- | --- | --- |
| Given a free slot and a solvable queue whose first issue `<n>` has no live conductor but a process (a pid other than dispatch's own) with its working directory inside `.tdd/wt/<n>`, dispatch does not launch `<n>`, prints a skip line naming `<n>` and that pid, and launches the next solvable issue ⟦criterion 1⟧ | 11 | 2 | 2 | 0 | 0 | 0 | 308 | 93 | 180 | 39624 | 2469119 | 280324 | 1.51 | unknown | 1/2 | unknown | unknown |  |  | full |

The figure comparable across runs is turns, the same measurement on any model; dollars are not comparable, the same measurement only at the same VERI_MODEL, VERI_MODEL_DEVELOPER, VERI_MODEL_VERIFIER, VERI_MODEL_REVISE and VERI_MODEL_REVISE_GREEN.

#### Test-command seconds, by tier

| tier | run 1 s | run 2 s | run 3 s | run 4 s | run 5 s | run 6 s | run 7 s | run 8 s | run 9 s | run 10 s | run 11 s | run 12 s | run 13 s | run 14 s | run 15 s | run 16 s |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| changed | 76 | 9 | 10 | 7 | 6 | 0 | 10 | 36 | 10 | 94 | 115 | 0 | 7 | 9 | 0 | 10 |
| fast | 210 | 123 | 108 | 128 | 69 | 0 | 97 | 108 | 154 | 0 | 114 | 189 | 0 | 0 |  |  |
| target | 5 | 21 | 102 | 0 |  |  |  |  |  |  |  |  |  |  |  |  |

#### Stages

| stage | runs | ok | failed | no answer | nothing | unended | wall s |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| preflight | 1 | 1 | 0 | 0 | 0 | 0 | 32 |
| baseline | 1 | 1 | 0 | 0 | 0 | 0 | 2 |
| plan | 1 | 1 | 0 | 0 | 0 | 0 | 27 |
| push | 1 | 1 | 0 | 0 | 0 | 0 | 3 |
| draft-pr | 1 | 1 | 0 | 0 | 0 | 0 | 2 |

#### Total

| run | turns | input | output | cache read | cache creation | $ |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| total | 95 | 184 | 41003 | 2499768 | 299977 | 3.38 (estimate) |

Not counted: the CI wait after readying and `pr-finish.sh`, which run after this report is committed.

#### Green rejects

| step | attempt | route | check | reason |
| --- | ---: | --- | ---: | --- |
| Given a free slot and a solvable queue whose first issue `<n>` has no live conductor but a process (a pid other than dispatch's own) with its working directory inside `.tdd/wt/<n>`, dispatch does not launch `<n>`, prints a skip line naming `<n>` and that pid, and launches the next solvable issue ⟦criterion 1⟧ | 1 | missing | 4 | MISSING_TEST: dispatch_live.World.occupants returns the pids that lsof +D reports for the run worktree .tdd/wt/<n>, so the live dispatch path skips an occupied issue |
| Given a free slot and a solvable queue whose first issue `<n>` has no live conductor but a process (a pid other than dispatch's own) with its working directory inside `.tdd/wt/<n>`, dispatch does not launch `<n>`, prints a skip line naming `<n>` and that pid, and launches the next solvable issue ⟦criterion 1⟧ | 1 | revise |  | Target test, make unit (10680 passed) and the changed tier (352 passed) are green, but discarded-exit.sh flags skills/tdd/scripts/veri/dispatch_live.py:126: World.occupants discards lsof's exit code (only found.stdout is read), so a failed or missing lsof reads as "no occupant" and dispatch launches into an occupied worktree. The spec does not say that failure is ignored. |

Green rejects by route: missing 1, revise 1
Green rejects by check: 4 1, unnamed 1

#### Launch cost, by role

| role | model | leaves | first-turn cache creation | first-turn cache read | first-turn input |
| --- | --- | ---: | ---: | ---: | ---: |
| verifier | claude-sonnet-5-5 | 5 | 83120 | 29720 | 10 |
| developer | claude-sonnet-5-5 | 4 | 64890 | 23776 | 8 |
| developer | claude-opus-5-5 | 1 | 21963 | 0 | 2 |
