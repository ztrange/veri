### 📊 Metrics — issue 6704

Wall time for the issue: 8883 s, summed over the run's launches, without the time between them.
Seconds the machine was not running inside that span: 2 s, excluded from it.
Steps done: 10 of 10 planned.
GitHub calls: 241; largest kinds: GET repos/{owner}/{repo}/issues/{n} 36, POST repos/{owner}/{repo}/issues/{n}/comments 25, GET repos/{owner}/{repo}/issues/{n}/comments?per_page={v}&page={v} 24
Outcome: the run landed — its draft PR is https://github.com/ztrange/veri/pull/6892.
Lane: ready-for-agent
Codebase health: commit=b0faf3c39d349458c30c425b07d683388125c05a cores=4 unit_tests=15924 total_tests=19197 unit_seconds=171 functions=4270 functions_tested=4066 code_files=619 code_lines=62352 test_files=1451 test_lines=311351 code_files_over=4 test_files_over=2 build_bytes=20645836 dependencies=10 dependencies_direct=5 full_seconds=835 full_source=run
Rework: rejected=0.78 repairs=3.16 lost=0.00 conductor=4.84 total=14.34
Cost is every leaf of the run, and the conductor own spending.
Conductor own spending: $7.91 over 161 turns, in 5 sessions, on opus (estimate).
The Conductor own spending figure is estimated: the output tokens of a session without a result record are not yet known.
Conductor context: first turn 20988 tokens, largest 154210 tokens
Conductor context: first turn 20988 tokens, largest 147423 tokens
Conductor context: first turn 20988 tokens, largest 158696 tokens
Conductor context: first turn 20988 tokens, largest 133440 tokens
Conductor context: first turn 20988 tokens, largest 139561 tokens
The per-turn dollars are estimated: each turn's non-output usage priced, plus a share of the result record's remaining cost.

#### Conductor per turn

| turn | dollars | context |
| --- | ---: | ---: |
| 1 | $0.15 | 20988 |
| 2 | $0.06 | 25061 |
| 3 | $0.03 | 26206 |
| 4 | $0.12 | 38388 |
| 5 | $0.20 | 59306 |
| 6 | $0.17 | 76528 |
| 7 | $0.23 | 102093 |
| 8 | $0.08 | 106852 |
| 9 | $0.09 | 112095 |
| 10 | $0.10 | 120388 |
| 11 | $0.13 | 130838 |
| 12 | $0.07 | 133229 |
| 13 | $0.09 | 139505 |
| 14 | $0.06 | 140537 |
| 15 | $0.06 | 142769 |
| 16 | $0.10 | 148435 |
| 17 | $0.06 | 150013 |
| 18 | $0.06 | 152114 |
| 19 | $0.06 | 153287 |
| 20 | $0.06 | 154210 |
| 21 | $0.02 | 20988 |
| 22 | $0.03 | 22859 |
| 23 | $0.06 | 27435 |
| 24 | $0.07 | 34856 |
| 25 | $0.09 | 43191 |
| 26 | $0.06 | 47230 |
| 27 | $0.10 | 57890 |
| 28 | $0.05 | 60881 |
| 29 | $0.06 | 64080 |
| 30 | $0.15 | 80041 |
| 31 | $0.15 | 95029 |
| 32 | $0.15 | 110312 |
| 33 | $0.07 | 114467 |
| 34 | $0.07 | 118670 |
| 35 | $0.05 | 120336 |
| 36 | $0.09 | 125700 |
| 37 | $0.06 | 129050 |
| 38 | $0.16 | 144155 |
| 39 | $0.05 | 145074 |
| 40 | $0.06 | 147423 |
| 41 | $0.02 | 20988 |
| 42 | $0.05 | 23672 |
| 43 | $0.05 | 27916 |
| 44 | $0.16 | 45096 |
| 45 | $0.05 | 47522 |
| 46 | $0.20 | 69541 |
| 47 | $0.14 | 82378 |
| 48 | $0.05 | 85171 |
| 49 | $0.15 | 99595 |
| 50 | $0.11 | 108804 |
| 51 | $0.05 | 110177 |
| 52 | $0.06 | 112425 |
| 53 | $0.06 | 115136 |
| 54 | $0.11 | 122927 |
| 55 | $0.11 | 131611 |
| 56 | $0.05 | 133048 |
| 57 | $0.12 | 142301 |
| 58 | $0.11 | 149923 |
| 59 | $0.10 | 156300 |
| 60 | $0.07 | 158696 |
| 61 | $0.02 | 20988 |
| 62 | $0.03 | 23598 |
| 63 | $0.09 | 32058 |
| 64 | $0.08 | 39772 |
| 65 | $0.07 | 46257 |
| 66 | $0.05 | 49991 |
| 67 | $0.17 | 68350 |
| 68 | $0.05 | 72257 |
| 69 | $0.09 | 79438 |
| 70 | $0.04 | 81859 |
| 71 | $0.04 | 83123 |
| 72 | $0.14 | 96624 |
| 73 | $0.06 | 100961 |
| 74 | $0.13 | 112923 |
| 75 | $0.13 | 124759 |
| 76 | $0.06 | 128349 |
| 77 | $0.07 | 132166 |
| 78 | $0.05 | 133440 |
| 79 | $0.00 | 20988 |
| 80 | $0.03 | 23623 |
| 81 | $0.08 | 33363 |
| 82 | $0.07 | 41119 |
| 83 | $0.06 | 47761 |
| 84 | $0.22 | 73761 |
| 85 | $0.09 | 82774 |
| 86 | $0.12 | 95154 |
| 87 | $0.13 | 109460 |
| 88 | $0.17 | 127384 |
| 89 | $0.09 | 135471 |
| 90 | $0.05 | 138592 |
| 91 | $0.04 | 139561 |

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
| between | 72 | 5.94 |
| plan | 4 | 0.68 |
| untimed | 70 | 0.00 |
| verify-branch | 7 | 0.63 |
| revise-green | 1 | 0.07 |
| refactor-loop | 6 | 0.54 |
| develop-cover | 1 | 0.05 |

#### Conductor by kind of turn (estimated)

| kind | turns | output tokens | $ |
| --- | ---: | ---: | ---: |
| other | 89 | 59710 | 7.78 |
| unseen | 70 | 0 | 0.00 |
| next | 2 | 1569 | 0.13 |

Models requested: VERI_MODEL unset, VERI_MODEL_DEVELOPER unset, VERI_MODEL_VERIFIER unset, VERI_MODEL_REVISE unset, VERI_MODEL_REVISE_GREEN unset, VERI_EFFORT_VERIFIER unset; models that answered: claude-opus-5-6, claude-sonnet-5-5, claude-sonnet-5-6.

#### By phase

| phase | attempts | PASS | REJECT | kills | wall s | API s | turns | input | output | cache read | cache creation | $ |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| legacy | 1 | 0 | 0 | 0 | 30 | 13 | 3 | 6 | 2217 | 40108 | 29404 | 0.10 |
| plan | 4 | 3 | 1 | 0 | 151 | 128 | 30 | 46 | 19973 | 884418 | 227115 | 0.86 |
| cover | 2 | 0 | 0 | 0 | 916 | 41 | 17 | 32 | 5943 | 312807 | 80774 | 0.29 |
| transform | 3 | 2 | 0 | 0 | 373 | 104 | 28 | 48 | 16821 | 550536 | 87410 | 0.44 |
| prose | 8 | 0 | 0 | 0 | 63 | 47 | 8 | 16 | 8320 | 16722 | 19317 | 0.13 |
| skill-edit | 2 | 0 | 0 | 0 | 116 | 13 | 7 | 12 | 1900 | 66897 | 22562 | 0.08 |
| trace-rows | 2 | 0 | 0 | 0 | 13 | 8 | 5 | 10 | 1014 | 47375 | 26271 | 0.08 |
| diff | 10 | 4 | 0 | 0 | 1501 | 258 | 74 | 120 | 36509 | 1498315 | 348609 | 1.78 |
| branch | 3 | 1 | 2 | 0 | 1938 | 105 | 24 | 38 | 17072 | 402262 | 230371 | 0.79 |
| red | 5 | 2 | 0 | 0 | 352 | 100 | 37 | 64 | 15738 | 897308 | 164914 | 0.66 |
| green | 6 | 2 | 1 | 0 | 484 | 90 | 34 | 54 | 13523 | 534013 | 151861 | 0.67 |
| refactor | 3 | 1 | 0 | 0 | 180 | 54 | 17 | 26 | 7698 | 264256 | 100209 | 0.35 |
| structural | 1 | 0 | 0 | 0 | 44 | 18 | 7 | 14 | 2732 | 168193 | 25207 | 0.11 |
| pin | 1 | 1 | 0 | 0 | 21 | 11 | 4 | 8 | 1737 | 74084 | 25861 | 0.09 |

#### REJECT outcomes

| phase | REJECT | caught | flipped | overturned | unresolved | pending | untracked |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| plan | 1 | 1 | 0 | 0 | 0 | 0 | 0 |
| branch | 2 | 2 | 0 | 0 | 0 | 0 | 0 |
| green | 1 | 1 | 0 | 0 | 0 | 0 | 0 |

#### By model

| role | model | attempts | PASS | REJECT | kills | wall s | API s | turns | input | output | cache read | cache creation | $ |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| developer | claude-sonnet-5-6 | 13 | 0 | 0 | 0 | 1597 | 256 | 95 | 170 | 39587 | 2028792 | 437998 | 1.69 |
| verifier | claude-sonnet-5-6 | 22 | 16 | 4 | 0 | 3525 | 527 | 142 | 228 | 83174 | 2809214 | 854427 | 3.25 |
| developer | claude-opus-5-6 | 6 | 0 | 0 | 0 | 881 | 147 | 43 | 68 | 18216 | 835669 | 205581 | 1.27 |

#### Revise-green, by model

| model | leaves | PASS | REJECT |
| --- | ---: | ---: | ---: |
| claude-opus-5-6 | 1 | 1 | 0 |

#### Rework and waste, by phase

| phase | rework wall s | rework $ | waste wall s | waste $ |
| --- | ---: | ---: | ---: | ---: |
| legacy | 0 | 0.00 | 0 | 0.00 |
| plan | 0 | 0.00 | 0 | 0.00 |
| cover | 0 | 0.00 | 0 | 0.00 |
| transform | 0 | 0.00 | 0 | 0.00 |
| prose | 0 | 0.00 | 0 | 0.00 |
| skill-edit | 0 | 0.00 | 0 | 0.00 |
| trace-rows | 0 | 0.00 | 0 | 0.00 |
| diff | 0 | 0.00 | 0 | 0.00 |
| branch | 0 | 0.00 | 0 | 0.00 |
| red | 0 | 0.00 | 0 | 0.00 |
| green | 325 | 0.49 | 0 | 0.00 |
| refactor | 0 | 0.00 | 0 | 0.00 |
| structural | 0 | 0.00 | 0 | 0.00 |
| pin | 0 | 0.00 | 0 | 0.00 |

#### By step

| step | attempts | PASS | REJECT | kills | retries | no-verdict | API s | turns | input | output | cache read | cache creation | $ | wall s | revise | refactor | stopped | crossed at | split | kind |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | --- | --- | --- | --- | --- | --- | --- |
| Rename Variable: in `skills/tdd/scripts/veri/build_develop_prompt.py` the slot constant becomes `DIFF_KIND_SLOT = "DIFF_KIND"`, the function that chooses its text becomes `_diff_kind_fragment` and the variable holding its answer `diff_kind`; until the two prompts are moved to the new name by the next two steps, the old placeholder name `TEST_QUALITY` stays beside `DIFF_KIND_SLOT` in `PLACEHOLDERS`, at the same place in the fill order, and takes the same final value, the extra-code listing included, so every prompt built is byte for byte the same as before; no test file and no prompt file edited — predicate, false before and true after: `! grep -qE 'TEST_QUALITY_SLOT|_diff_step_fragment|\btest_quality\b' skills/tdd/scripts/veri/build_develop_prompt.py && grep -qx 'DIFF_KIND_SLOT = "DIFF_KIND"' skills/tdd/scripts/veri/build_develop_prompt.py && grep -q '^def _diff_kind_fragment(' skills/tdd/scripts/veri/build_develop_prompt.py` ⟦criterion 1⟧ | 4 | 2 | 0 | 0 | 0 | 0 | 121 | 36 | 62 | 19305 | 678993 | 106754 | 0.53 | 502 | n/a | n/a | n/a |  |  | full |
| The old placeholder name, which no prompt carries any more, is removed from `skills/tdd/scripts/veri/build_develop_prompt.py` with the code that fills it, so that `grep -rnE 'TEST_QUALITY_SLOT|"TEST_QUALITY"|[{]TEST_QUALITY[}]|_test_quality_fragment' skills/tdd --include='*.py' --include='*.md'` prints nothing; the tunable `VERI_TEST_QUALITY_FIXES`, the model setting `VERI_MODEL_TEST_QUALITY` and the file `_develop-diff-test-quality.md` keep their names, and nothing else changes ⟦diff-checked⟧ ⟦criterion 1⟧ | 2 | 1 | 0 | 0 | 0 | 0 | 27 | 13 | 22 | 4210 | 225566 | 58190 | 0.21 | 288 | n/a | n/a | n/a |  |  | full |
| The prompt built for every kind of step stays unchanged across the branch's diff: for the same spec, step and test commands, `build-develop-prompt.sh diff` and `build-develop-prompt.sh revise diff` print the same text at the branch base and at `HEAD` for an extra-code, an early-code, a `⟦retire-pins⟧`, a `⟦redundant-case⟧`, a `⟦test-quality⟧` and a plain `⟦diff-checked⟧` step, with no placeholder left unfilled; this step makes no change of its own ⟦diff-checked⟧ ⟦criterion 3⟧ | 2 | 1 | 0 | 0 | 0 | 0 | 46 | 14 | 24 | 7421 | 306608 | 63148 | 0.26 | 331 | n/a | n/a | n/a |  |  | full |
| delete the extra code of what verify-branch rejected: UNPINNED: a plain `[diff-checked]` step's `diff` and `revise diff` prompts fill `{{DIFF_KIND}}` with nothing (the `DIFF_KIND_SLOT` entry in `PLACEHOLDERS`), so the prompt text is the same as before ⟦diff-checked⟧ ⟦branch-repair⟧ ⟦criterion 3⟧ | 3 | 1 | 0 | 0 | 0 | 0 | 90 | 21 | 38 | 11736 | 494998 | 103777 | 0.61 | 496 | 1/2 | unknown | unknown |  |  | full |
| fix what verify-branch rejected: UNPINNED: a plain `[diff-checked]` step's `diff` and `revise diff` prompts fill `{{DIFF_KIND}}` with nothing (the `DIFF_KIND_SLOT` entry in `PLACEHOLDERS`), so the prompt text is the same as before ⟦branch-repair⟧ ⟦criterion 3⟧ | 10 | 3 | 1 | 0 | 0 | 0 | 180 | 63 | 112 | 26809 | 1254004 | 310235 | 1.27 | 2189 | 1/2 | 1/5 | nothing-left |  |  | full |
| Pin step, no production change: `build-develop-prompt.sh diff` for a step whose own text quotes `{{DIFF_KIND}}` prints the step text unchanged, the quoted `{{DIFF_KIND}}` included, as it did for a step quoting `{{TEST_QUALITY}}` at the branch base; this already holds, since `DIFF_KIND_SLOT` stands before `"STEP"` in `PLACEHOLDERS` and so is filled before the step text is put in, and no existing test covers it ⟦added⟧ ⟦criterion 3⟧ | 2 | 1 | 0 | 0 | 0 | 0 | 30 | 11 | 20 | 4820 | 254086 | 65138 | 0.24 | unknown | unknown | unknown | unknown |  |  | already-satisfied |
| delete the extra code of what verify-branch rejected: UNPINNED: a `diff` or `revise diff` step whose own text quotes `{{DIFF_KIND}}` prints that text unchanged, because `DIFF_KIND_SLOT` is filled before `STEP` in `PLACEHOLDERS` ⟦diff-checked⟧ ⟦branch-repair⟧ ⟦criterion 3⟧ | 3 | 1 | 0 | 0 | 0 | 0 | 95 | 26 | 36 | 13142 | 471143 | 123494 | 0.69 | 520 | 1/2 | unknown | unknown |  |  | full |
| fix what verify-branch rejected: UNPINNED: a `diff` or `revise diff` step whose own text quotes `{{DIFF_KIND}}` prints that text unchanged, because `DIFF_KIND_SLOT` is filled before `STEP` in `PLACEHOLDERS` ⟦branch-repair⟧ ⟦criterion 3⟧ | 5 | 2 | 0 | 0 | 0 | 0 | 87 | 34 | 52 | 13258 | 614114 | 154109 | 0.58 | 799 | unknown | 0/5 | nothing-left |  |  | full |

The figure comparable across runs is turns, the same measurement on any model; dollars are not comparable, the same measurement only at the same VERI_MODEL, VERI_MODEL_DEVELOPER, VERI_MODEL_VERIFIER, VERI_MODEL_REVISE and VERI_MODEL_REVISE_GREEN.

#### By refactor pass

| step | pass | refactor | stopped | verdict | revise | wall s | $ |
| --- | ---: | ---: | --- | --- | ---: | ---: | ---: |
| fix what verify-branch rejected: UNPINNED: a plain `[diff-checked]` step's `diff` and `revise diff` prompts fill `{{DIFF_KIND}}` with nothing (the `DIFF_KIND_SLOT` entry in `PLACEHOLDERS`), so the prompt text is the same as before ⟦branch-repair⟧ ⟦criterion 3⟧ | 1 | 1/5 | nothing-left | PASS | 0 | 163 | 0.23 |
| fix what verify-branch rejected: UNPINNED: a `diff` or `revise diff` step whose own text quotes `{{DIFF_KIND}}` prints that text unchanged, because `DIFF_KIND_SLOT` is filled before `STEP` in `PLACEHOLDERS` ⟦branch-repair⟧ ⟦criterion 3⟧ | 1 | 0/5 | nothing-left | skipped | 0 | 17 | 0.13 |

#### Structural pass

Stopped: nothing-structural

#### Refactor totals

| step | passes | transforms | landed nothing | stopped |
| --- | ---: | ---: | ---: | --- |
| fix what verify-branch rejected: UNPINNED: a plain `[diff-checked]` step's `diff` and `revise diff` prompts fill `{{DIFF_KIND}}` with nothing (the `DIFF_KIND_SLOT` entry in `PLACEHOLDERS`), so the prompt text is the same as before ⟦branch-repair⟧ ⟦criterion 3⟧ | 1 | 1 | 0 | nothing-left 1 |
| fix what verify-branch rejected: UNPINNED: a `diff` or `revise diff` step whose own text quotes `{{DIFF_KIND}}` prints that text unchanged, because `DIFF_KIND_SLOT` is filled before `STEP` in `PLACEHOLDERS` ⟦branch-repair⟧ ⟦criterion 3⟧ | 1 | 0 | 1 | nothing-left 1 |
| issue | 3 | ? | ? | nothing-left 2, nothing-structural 1 |

#### Test-command seconds, by tier

| tier | run 1 s | run 2 s | run 3 s | run 4 s | run 5 s | run 6 s | run 7 s | run 8 s | run 9 s | run 10 s | run 11 s | run 12 s | run 13 s | run 14 s | run 15 s | run 16 s | run 17 s | run 18 s | run 19 s | run 20 s | run 21 s | run 22 s | run 23 s | run 24 s | run 25 s | run 26 s | run 27 s | run 28 s | run 29 s |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| changed | 16 | 16 | 16 | 17 | 16 | 20 | 20 | 24 | 10 | 20 | 22 | 4 | 4 | 18 | 19 | 0 | 17 | 16 | 0 | 21 | 17 | 3 | 18 | 21 | 4 | 3 | 17 | 17 | 0 |
| fast | 95 | 95 | 95 | 93 | 93 | 102 | 97 | 102 | 105 | 100 | 110 | 0 | 96 | 103 | 0 | 101 | 117 | 112 | 103 | 100 | 108 | 0 |  |  |  |  |  |  |  |
| target | 3 | 3 | 2 | 2 |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |
| all | 835 |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |

#### Stages

| stage | runs | ok | failed | no answer | nothing | unended | wall s |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| preflight | 5 | 5 | 0 | 0 | 0 | 0 | 693 |
| baseline | 5 | 5 | 0 | 0 | 0 | 0 | 594 |
| plan | 1 | 1 | 0 | 0 | 0 | 0 | 87 |
| push | 19 | 19 | 0 | 0 | 0 | 0 | 21 |
| draft-pr | 1 | 1 | 0 | 0 | 0 | 0 | 2 |
| rebase | 11 | 3 | 0 | 4 | 4 | 0 | 15 |
| branch-checks | 3 | 3 | 0 | 0 | 0 | 0 | 313 |
| refactor-loop | 2 | 2 | 0 | 0 | 0 | 0 | 1252 |

#### Total

| run | turns | input | output | cache read | cache creation | $ |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| total | 443 | 650 | 212382 | 12443709 | 2065963 | 14.34 (estimate) |

Not counted: the CI wait after readying and `pr-finish.sh`, which run after this report is committed.

#### Green rejects

| step | attempt | route | check | reason |
| --- | ---: | --- | ---: | --- |
| fix what verify-branch rejected: UNPINNED: a plain `[diff-checked]` step's `diff` and `revise diff` prompts fill `{{DIFF_KIND}}` with nothing (the `DIFF_KIND_SLOT` entry in `PLACEHOLDERS`), so the prompt text is the same as before ⟦branch-repair⟧ ⟦criterion 3⟧ | 1 | revise | 3 | The target test, `make unit` (15903 passed) and the affected files (212 passed) are green, but `build_develop_prompt.py:225` fills `DIFF_KIND_SLOT` after `STEP`, so a plain diff-checked step containing `{{DIFF_KIND}}` has it erased from its prompt, whereas the branch base kept it; place the slot before `"STEP"` in `PLACEHOLDERS`. |

Green rejects by route: revise 1
Green rejects by check: 3 1, unnamed 0

#### Launch cost, by role

| role | model | leaves | first-turn cache creation | first-turn cache read | first-turn input |
| --- | --- | ---: | ---: | ---: | ---: |
| developer | claude-sonnet-5-6 | 16 | 154246 | 92582 | 32 |
| verifier | claude-sonnet-5-6 | 22 | 230626 | 145480 | 44 |
| grader | claude-sonnet-5-5 | 8 | 19317 | 16722 | 16 |
| author | claude-sonnet-5-6 | 2 | 11132 | 11688 | 4 |
| developer | claude-opus-5-6 | 3 | 45811 | 0 | 6 |

Gradings: 4, PASS 2, REJECT 2, cost $0.10, efforts default
