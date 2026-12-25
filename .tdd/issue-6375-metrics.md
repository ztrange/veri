### 📊 Metrics — issue 6375

Wall time for the issue: 473 s, summed over the run's launches, without the time between them.
Seconds the machine was not running inside that span: 0 s, excluded from it.
Steps done: 1 of 2 planned.
Outcome: the run bailed — no-verdict, a system failure.
Lane: ready-for-agent
Bail: 1798194716 no-verdict
Cost is every leaf of the run, and the conductor own spending.
Conductor own spending: $3.66 over 15 turns, in 1 sessions, on opus (estimate).
The Conductor own spending figure is estimated: the output tokens of a session without a result record are not yet known.
Conductor context: first turn 22018 tokens, largest 88087 tokens

#### Conductor per turn

| turn | dollars | context |
| --- | ---: | ---: |
| 1 | $0.53 | 22018 |
| 2 | $0.19 | 27130 |
| 3 | $0.08 | 28488 |
| 4 | $0.09 | 29916 |
| 5 | $0.32 | 38975 |
| 6 | $0.33 | 48082 |
| 7 | $0.33 | 56824 |
| 8 | $0.21 | 60926 |
| 9 | $0.16 | 63149 |
| 10 | $0.18 | 66137 |
| 11 | $0.25 | 71278 |
| 12 | $0.23 | 75236 |
| 13 | $0.42 | 85335 |
| 14 | $0.16 | 86567 |
| 15 | $0.18 | 88087 |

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
| between | 11 | 2.60 |
| preflight | 1 | 0.19 |
| plan | 3 | 0.88 |

Models requested: VERI_MODEL unset, VERI_MODEL_DEVELOPER unset, VERI_MODEL_VERIFIER unset, VERI_MODEL_REVISE unset, VERI_MODEL_REVISE_GREEN unset, VERI_EFFORT_VERIFIER unset; models that answered: claude-sonnet-5-5, claude-sonnet-5-6.

#### By phase

| phase | attempts | PASS | REJECT | kills | wall s | API s | turns | input | output | cache read | cache creation | $ |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| contradiction | 1 | 0 | 0 | 0 | 8 | 6 | 1 | 2 | 935 | 649 | 10987 | 0.04 |
| plan | 1 | 1 | 0 | 0 | 23 | 17 | 7 | 8 | 2811 | 103490 | 46879 | 0.16 |
| prose | 7 | 0 | 0 | 0 | 126 | 113 | 7 | 14 | 18885 | 30685 | 73253 | 0.38 |
| skill-edit | 2 | 0 | 0 | 0 | 71 | 18 | 8 | 16 | 2857 | 179666 | 46832 | 0.16 |
| trace-rows | 3 | 0 | 0 | 0 | 32 | 24 | 13 | 24 | 3532 | 201890 | 64945 | 0.22 |

#### By model

| role | model | attempts | PASS | REJECT | kills | wall s | API s | turns | input | output | cache read | cache creation | $ |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| verifier | claude-sonnet-5-6 | 4 | 1 | 0 | 0 | 55 | 41 | 20 | 32 | 6343 | 305380 | 111824 | 0.37 |

#### Rework and waste, by phase

| phase | rework wall s | rework $ | waste wall s | waste $ |
| --- | ---: | ---: | ---: | ---: |
| contradiction | 0 | 0.00 | 0 | 0.00 |
| plan | 0 | 0.00 | 0 | 0.00 |
| prose | 0 | 0.00 | 0 | 0.00 |
| skill-edit | 0 | 0.00 | 0 | 0.00 |
| trace-rows | 0 | 0.00 | 0 | 0.00 |

#### By step

| step | attempts | PASS | REJECT | kills | retries | no-verdict | API s | turns | input | output | cache read | cache creation | $ | wall s | revise | refactor | stopped | crossed at | split | kind |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | --- | --- | --- | --- | --- | --- | --- |

The figure comparable across runs is turns, the same measurement on any model; dollars are not comparable, the same measurement only at the same VERI_MODEL, VERI_MODEL_DEVELOPER, VERI_MODEL_VERIFIER, VERI_MODEL_REVISE and VERI_MODEL_REVISE_GREEN.

#### Test-command seconds, by tier

| tier |
| --- |

#### Stages

| stage | runs | ok | failed | no answer | nothing | unended | wall s |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| preflight | 1 | 1 | 0 | 0 | 0 | 0 | 94 |
| baseline | 1 | 1 | 0 | 0 | 0 | 0 | 62 |
| plan | 1 | 1 | 0 | 0 | 0 | 0 | 26 |
| push | 2 | 2 | 0 | 0 | 0 | 0 | 3 |
| draft-pr | 1 | 1 | 0 | 0 | 0 | 0 | 2 |

#### Total

| run | turns | input | output | cache read | cache creation | $ |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| total | 36 | 64 | 29020 | 516380 | 242896 | 4.61 (estimate) |

Not counted: the CI wait after readying and `pr-finish.sh`, which run after this report is committed.

Green rejects by route: none

#### Launch cost, by role

| role | model | leaves | first-turn cache creation | first-turn cache read | first-turn input |
| --- | --- | ---: | ---: | ---: | ---: |
| grader | claude-sonnet-5-5 | 8 | 84240 | 31334 | 16 |
| verifier | claude-sonnet-5-6 | 4 | 43427 | 19830 | 8 |
| author | claude-sonnet-5-6 | 2 | 40895 | 13220 | 4 |

Gradings: 3, PASS 1, REJECT 2, cost $0.27, efforts default
