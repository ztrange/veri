### 📊 Metrics — issue 6687

Wall time for the issue: 7217 s, summed over the run's launches, without the time between them.
Seconds the machine was not running inside that span: 0 s, excluded from it.
Steps done: 11 of 11 planned.
GitHub calls: 160; largest kinds: GET repos/{owner}/{repo}/issues/{n} 39, POST repos/{owner}/{repo}/issues/{n}/comments 27, GET repos/{owner}/{repo}/issues/{n}/comments?per_page={v}&page={v} 19
Outcome: the run landed — its draft PR is https://github.com/ztrange/veri/pull/6709.
Lane: ready-for-agent
Rework: rejected=1.18 repairs=2.98 lost=0.00 conductor=1.46 total=10.78
Cost is every leaf of the run, and the conductor own spending.
Conductor own spending: $2.80 over 46 turns, in 1 sessions, on opus (estimate).
The Conductor own spending figure is estimated: the output tokens of a session without a result record are not yet known.
Conductor context: first turn 22145 tokens, largest 199922 tokens

#### Conductor per turn

| turn | dollars | context |
| --- | ---: | ---: |
| 1 | $0.14 | 22145 |
| 2 | $0.05 | 28371 |
| 3 | $0.03 | 31144 |
| 4 | $0.09 | 42168 |
| 5 | $0.16 | 61641 |
| 6 | $0.15 | 79240 |
| 7 | $0.05 | 83178 |
| 8 | $0.05 | 86865 |
| 9 | $0.03 | 88198 |
| 10 | $0.05 | 92684 |
| 11 | $0.11 | 104552 |
| 12 | $0.04 | 106577 |
| 13 | $0.03 | 107909 |
| 14 | $0.03 | 109519 |
| 15 | $0.04 | 111226 |
| 16 | $0.05 | 114217 |
| 17 | $0.06 | 118728 |
| 18 | $0.03 | 119624 |
| 19 | $0.07 | 125063 |
| 20 | $0.04 | 127334 |
| 21 | $0.08 | 134414 |
| 22 | $0.04 | 136303 |
| 23 | $0.07 | 141044 |
| 24 | $0.04 | 142957 |
| 25 | $0.07 | 148084 |
| 26 | $0.04 | 149823 |
| 27 | $0.04 | 150987 |
| 28 | $0.05 | 152906 |
| 29 | $0.12 | 163684 |
| 30 | $0.07 | 167871 |
| 31 | $0.04 | 169284 |
| 32 | $0.09 | 176338 |
| 33 | $0.05 | 177617 |
| 34 | $0.05 | 179560 |
| 35 | $0.07 | 184311 |
| 36 | $0.05 | 185889 |
| 37 | $0.05 | 187102 |
| 38 | $0.04 | 188037 |
| 39 | $0.04 | 188606 |
| 40 | $0.06 | 190772 |
| 41 | $0.05 | 191689 |
| 42 | $0.06 | 194654 |
| 43 | $0.05 | 196341 |
| 44 | $0.05 | 197332 |
| 45 | $0.05 | 199115 |
| 46 | $0.05 | 199922 |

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
| between | 40 | 2.25 |
| plan | 3 | 0.37 |
| verify-diff | 2 | 0.14 |
| revise-diff | 1 | 0.05 |

#### Conductor by kind of turn (estimated)

| kind | turns | output tokens | $ |
| --- | ---: | ---: | ---: |
| other | 41 | 1017 | 2.38 |
| read | 5 | 148 | 0.41 |

Models requested: VERI_MODEL unset, VERI_MODEL_DEVELOPER unset, VERI_MODEL_VERIFIER unset, VERI_MODEL_REVISE unset, VERI_MODEL_REVISE_GREEN unset, VERI_EFFORT_VERIFIER unset; models that answered: claude-opus-5-6, claude-sonnet-5-6.

#### By phase

| phase | attempts | PASS | REJECT | kills | wall s | API s | turns | input | output | cache read | cache creation | $ |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| legacy | 1 | 0 | 0 | 0 | 17 | 10 | 4 | 8 | 1359 | 59128 | 24850 | 0.08 |
| plan | 4 | 2 | 2 | 0 | 198 | 171 | 44 | 50 | 25062 | 1185561 | 295543 | 1.11 |
| red | 12 | 4 | 0 | 0 | 740 | 271 | 106 | 162 | 38986 | 2202402 | 407009 | 1.80 |
| green | 8 | 4 | 0 | 0 | 657 | 141 | 50 | 82 | 19717 | 878240 | 192635 | 0.77 |
| refactor | 4 | 0 | 0 | 0 | 79 | 71 | 22 | 38 | 9654 | 398888 | 114198 | 0.42 |
| pin | 2 | 2 | 0 | 0 | 44 | 27 | 10 | 16 | 3973 | 154254 | 51817 | 0.18 |
| diff | 15 | 5 | 2 | 0 | 2315 | 414 | 141 | 206 | 56004 | 2477902 | 466122 | 2.45 |
| test-quality | 1 | 0 | 0 | 0 | 47 | 45 | 11 | 12 | 6800 | 229240 | 77986 | 0.29 |
| branch | 3 | 1 | 2 | 0 | 1192 | 134 | 41 | 56 | 19579 | 1014395 | 237592 | 0.89 |

#### REJECT outcomes

| phase | REJECT | caught | flipped | overturned | unresolved | pending | untracked |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| plan | 2 | 2 | 0 | 0 | 0 | 0 | 0 |
| diff | 2 | 2 | 0 | 0 | 0 | 0 | 0 |
| branch | 2 | 2 | 0 | 0 | 0 | 0 | 0 |

#### By model

| role | model | attempts | PASS | REJECT | kills | wall s | API s | turns | input | output | cache read | cache creation | $ |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| developer | claude-sonnet-5-6 | 21 | 0 | 0 | 0 | 1358 | 466 | 176 | 284 | 66988 | 3783987 | 725703 | 3.04 |
| verifier | claude-sonnet-5-6 | 24 | 18 | 6 | 0 | 3180 | 652 | 204 | 272 | 95009 | 3884594 | 966686 | 3.76 |
| developer | claude-opus-5-6 | 5 | 0 | 0 | 0 | 751 | 166 | 49 | 74 | 19137 | 931429 | 175363 | 1.20 |

#### Rework and waste, by phase

| phase | rework wall s | rework $ | waste wall s | waste $ |
| --- | ---: | ---: | ---: | ---: |
| legacy | 0 | 0.00 | 0 | 0.00 |
| plan | 0 | 0.00 | 0 | 0.00 |
| red | 0 | 0.00 | 0 | 0.00 |
| green | 0 | 0.00 | 0 | 0.00 |
| refactor | 0 | 0.00 | 0 | 0.00 |
| pin | 0 | 0.00 | 0 | 0.00 |
| diff | 1227 | 1.41 | 0 | 0.00 |
| test-quality | 0 | 0.00 | 0 | 0.00 |
| branch | 0 | 0.00 | 0 | 0.00 |

#### By step

| step | attempts | PASS | REJECT | kills | retries | no-verdict | API s | turns | input | output | cache read | cache creation | $ | wall s | revise | refactor | stopped | crossed at | split | kind |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | --- | --- | --- | --- | --- | --- | --- |
| While the process a `.tdd/verdict-<phase>.pid` of the ledger's worktree records is alive (it restores the tree after a review), `add-ledger-step.sh` exits 2, its stderr naming `verdict-<phase>`, and leaves the ledger, the added-steps file and `HEAD` as they were (no `git add` or `git commit`), also when the reviewer's own `.tdd/verify-<phase>.pid` records a process that has already exited, and whether the live conductor is outside the call's ancestors, is one of them, or there is none; what a live `verify-<phase>.pid` alone does stays as the `test_6357_…` cases pin it; one in-process case over the three conductor states in `skills/tdd/scripts/tests/py/unit/test_add_ledger_step.py` ⟦criterion 1⟧ | 5 | 2 | 0 | 0 | 0 | 0 | 100 | 34 | 52 | 14878 | 619524 | 154608 | 0.60 | 554 | unknown | 0/5 | nothing-left |  |  | full |
| With no such process alive, a stale `.tdd/verdict-<phase>.pid` (its pid answers no signal, or answers with another start time) included, a step added under a live conductor that is not an ancestor of the call is inserted and committed as today, exit 0; an in-process case in `skills/tdd/scripts/tests/py/unit/test_add_ledger_step.py` ⟦passes-at-base⟧ ⟦criterion 2⟧ | 2 | 1 | 0 | 0 | 0 | 0 | 38 | 16 | 26 | 5649 | 381936 | 71006 | 0.27 | 144 | unknown | unknown | unknown |  |  | pin |
| When `.tdd/verdict-<phase>.exit` already records that review's exit code, the restore is over, so a `.tdd/verdict-<phase>.pid` whose process is still alive (the supervisor writes `.exit` just before it ends, and a run's own insertion may follow at once) does not refuse the call: the step is inserted, exit 0; an in-process case in `skills/tdd/scripts/tests/py/unit/test_add_ledger_step.py` ⟦criterion 2⟧ | 5 | 2 | 0 | 0 | 0 | 0 | 112 | 37 | 62 | 16153 | 735206 | 144673 | 0.60 | 504 | unknown | 0/5 | nothing-left |  |  | full |
| The `add-ledger-step.sh` entry in `skills/tdd/SCRIPTS.md` and the exit 2 list in the header comment of `skills/tdd/scripts/add-ledger-step.sh` say that the call is refused, nothing inserted, to be run again when the review has ended, while a `.tdd/verdict-<phase>.pid` of the worktree records a running process with no `.tdd/verdict-<phase>.exit` recorded, whatever conductor is live, and, as before, while a `.tdd/verify-<phase>.pid` records one and a conductor that is not an ancestor of the call is live; prose only, no behaviour change ⟦diff-checked⟧ ⟦criterion 1⟧ | 3 | 1 | 0 | 0 | 0 | 0 | 91 | 32 | 40 | 13807 | 541405 | 141810 | 0.55 | 366 | unknown | unknown | unknown |  |  | full |
| delete the redundant cases skills/tdd/scripts/tests/py/unit/test_add_ledger_step.py::test_main_refusing_too_few_arguments_prints_a_usage_line_naming_planned_alongside_criterion_1579, covered by kept skills/tdd/scripts/tests/py/unit/test_add_ledger_step.py::test_main_refuses_bad_arguments_with_exit_2_and_inserts_after_the_anchor: asserts the exact usage line, which holds both `--planned` and `--criterion`, with exit 2 and empty stdout for the same `[]` call; skills/tdd/scripts/tests/py/unit/test_add_ledger_step.py::test_main_3618_stderr_states_the_uncommitted_step_is_not_durable_when_no_conductor_is_live, covered by kept skills/tdd/scripts/tests/py/unit/test_add_ledger_step.py::test_main_writes_a_non_utf_8_byte_of_a_text_back_unchanged_when_it_inserts: asserts exit 0, empty stdout, the one "not durable" stderr line and the whole inserted ledger with no live conductor; skills/tdd/scripts/tests/py/unit/test_add_ledger_step.py::test_main_refuses_a_criterion_tagged_text_at_the_growth_budget_owing_nothing_2713, covered by kept skills/tdd/scripts/tests/py/unit/test_add_ledger_step.py::test_main_refuses_a_text_already_holding_a_criterion_tag_naming_it_and_inserting_none_of_the_batch_2713: asserts the same exit 2, empty stdout, tag named and ledger unchanged, and the growth budget this case sets up no longer exists; skills/tdd/scripts/tests/py/unit/test_add_ledger_step.py::test_3314_a_text_holding_the_refactor_pending_delimiter_exits_2_naming_it_leaving_the_ledger_byte_identical, covered by kept skills/tdd/scripts/tests/py/unit/test_add_ledger_step.py::test_3314_a_batch_with_one_text_holding_the_refactor_pending_delimiter_exits_2_inserting_none_of_it: asserts the same exit 2, empty stdout, delimiter named and ledger unchanged for the same delimiter-holding text in three batch positions; skills/tdd/scripts/tests/py/unit/test_add_ledger_step.py::test_main_refuses_a_second_suite_repair_in_the_same_run_naming_the_first_and_files_nothing_1607, covered by kept skills/tdd/scripts/tests/py/unit/test_add_ledger_step.py::test_6039_a_second_diff_checked_suite_repair_in_one_run_exits_1_naming_the_first_and_leaves_the_ledger: asserts the same exit 1, empty stdout, unchanged ledger and first step named, for a ticked earlier repair with no events log; delete only those cases, no production code ⟦redundant-case⟧ ⟦diff-checked⟧ ⟦added⟧ ⟦criterion 1⟧ | 2 | 1 | 0 | 0 | 0 | 0 | 69 | 19 | 36 | 10271 | 524632 | 71352 | 0.33 | 329 | n/a | n/a | n/a |  |  | full |
| delete the extra code of what verify-branch rejected: UNPINNED: a live `verify-<phase>.pid` whose `.tdd/verify-<phase>.exit` is recorded no longer refuses the call, even under a live conductor that is not an ancestor; UNPINNED: a `.tdd/verdict-<phase>.exit` that holds no exit code (empty or non-numeric) does not lift the refusal while the pid is live ⟦diff-checked⟧ ⟦branch-repair⟧ ⟦criterion 1⟧ | 4 | 1 | 1 | 0 | 0 | 0 | 89 | 31 | 44 | 12093 | 450570 | 110486 | 0.56 | 656 | 1/2 | unknown | unknown |  |  | full |
| A `.tdd/verdict-<phase>.exit` that holds no exit code (empty, or not a number) does not lift the refusal: while the process `.tdd/verdict-<phase>.pid` records is alive, `add-ledger-step.sh` exits 2 naming `verdict-<phase>` and leaves the ledger, the added-steps file and `HEAD` as they were; an already-holding step, made to hold by the earlier steps of this plan, that adds one in-process case in `skills/tdd/scripts/tests/py/unit/test_add_ledger_step.py` and no production change ⟦criterion 1⟧ | 4 | 1 | 0 | 0 | 0 | 0 | 88 | 32 | 50 | 12426 | 685132 | 142523 | 0.72 | 130 | 1/2 | unknown | unknown |  |  | pin |
| delete the extra code of what verify-branch rejected: UNPINNED: when both a live `verdict-<phase>` and a live `verify-<phase>` process exist under a conductor outside the call, the refusal names `verdict-<phase>`, the process that will restore the tree; UNPINNED: a recorded `.tdd/verify-<phase>.exit` does not lift the refusal for a live `verify-<phase>.pid` (the `.exit` exemption is for `verdict` only) ⟦diff-checked⟧ ⟦branch-repair⟧ ⟦criterion 1⟧ | 5 | 1 | 1 | 0 | 0 | 0 | 175 | 50 | 70 | 21521 | 928138 | 176011 | 1.11 | 832 | 2/2 | unknown | unknown |  |  | full |
| fix what verify-branch rejected: UNPINNED: when both a live `verdict-<phase>` and a live `verify-<phase>` process exist under a conductor outside the call, the refusal names `verdict-<phase>`, the process that will restore the tree ⟦branch-repair⟧ ⟦criterion 1⟧ | 5 | 2 | 0 | 0 | 0 | 0 | 66 | 26 | 44 | 8595 | 439292 | 120269 | 0.43 | 422 | unknown | 0/5 | nothing-left |  |  | full |
| fix what verify-branch rejected: UNPINNED: a recorded `.tdd/verify-<phase>.exit` does not lift the refusal for a live `verify-<phase>.pid` (the `.exit` exemption is for `verdict` only) ⟦branch-repair⟧ ⟦criterion 1⟧ | 5 | 2 | 0 | 0 | 0 | 0 | 106 | 43 | 64 | 14629 | 772694 | 132580 | 0.56 | 520 | unknown | 0/5 | nothing-left |  |  | full |
| The exit 2 list in the header comment of `skills/tdd/scripts/add-ledger-step.sh` states the refusal as the code and the `add-ledger-step.sh` entry in `skills/tdd/SCRIPTS.md` have it: a recorded `.exit` lifts it for a `.tdd/verdict-<phase>.pid` only, never for a `.tdd/verify-<phase>.pid`; only that comment changes, no code and no other file ⟦diff-checked⟧ ⟦added⟧ ⟦criterion 1⟧ | 2 | 1 | 0 | 0 | 0 | 0 | 35 | 20 | 28 | 5112 | 262397 | 44449 | 0.19 | 310 | n/a | n/a | n/a |  |  | full |

The figure comparable across runs is turns, the same measurement on any model; dollars are not comparable, the same measurement only at the same VERI_MODEL, VERI_MODEL_DEVELOPER, VERI_MODEL_VERIFIER, VERI_MODEL_REVISE and VERI_MODEL_REVISE_GREEN.

#### By refactor pass

| step | pass | refactor | stopped | verdict | revise | wall s | $ |
| --- | ---: | ---: | --- | --- | ---: | ---: | ---: |
| While the process a `.tdd/verdict-<phase>.pid` of the ledger's worktree records is alive (it restores the tree after a review), `add-ledger-step.sh` exits 2, its stderr naming `verdict-<phase>`, and leaves the ledger, the added-steps file and `HEAD` as they were (no `git add` or `git commit`), also when the reviewer's own `.tdd/verify-<phase>.pid` records a process that has already exited, and whether the live conductor is outside the call's ancestors, is one of them, or there is none; what a live `verify-<phase>.pid` alone does stays as the `test_6357_…` cases pin it; one in-process case over the three conductor states in `skills/tdd/scripts/tests/py/unit/test_add_ledger_step.py` ⟦criterion 1⟧ | 1 | 0/5 | nothing-left | skipped | 0 | 20 | 0.11 |
| When `.tdd/verdict-<phase>.exit` already records that review's exit code, the restore is over, so a `.tdd/verdict-<phase>.pid` whose process is still alive (the supervisor writes `.exit` just before it ends, and a run's own insertion may follow at once) does not refuse the call: the step is inserted, exit 0; an in-process case in `skills/tdd/scripts/tests/py/unit/test_add_ledger_step.py` ⟦criterion 2⟧ | 1 | 0/5 | nothing-left | skipped | 0 | 28 | 0.14 |
| fix what verify-branch rejected: UNPINNED: when both a live `verdict-<phase>` and a live `verify-<phase>` process exist under a conductor outside the call, the refusal names `verdict-<phase>`, the process that will restore the tree ⟦branch-repair⟧ ⟦criterion 1⟧ | 1 | 0/5 | nothing-left | skipped | 0 | 15 | 0.09 |
| fix what verify-branch rejected: UNPINNED: a recorded `.tdd/verify-<phase>.exit` does not lift the refusal for a live `verify-<phase>.pid` (the `.exit` exemption is for `verdict` only) ⟦branch-repair⟧ ⟦criterion 1⟧ | 1 | 0/5 | nothing-left | skipped | 0 | 16 | 0.09 |

#### Structural pass

Stopped: nothing-structural

#### Refactor totals

| step | passes | transforms | landed nothing | stopped |
| --- | ---: | ---: | ---: | --- |
| While the process a `.tdd/verdict-<phase>.pid` of the ledger's worktree records is alive (it restores the tree after a review), `add-ledger-step.sh` exits 2, its stderr naming `verdict-<phase>`, and leaves the ledger, the added-steps file and `HEAD` as they were (no `git add` or `git commit`), also when the reviewer's own `.tdd/verify-<phase>.pid` records a process that has already exited, and whether the live conductor is outside the call's ancestors, is one of them, or there is none; what a live `verify-<phase>.pid` alone does stays as the `test_6357_…` cases pin it; one in-process case over the three conductor states in `skills/tdd/scripts/tests/py/unit/test_add_ledger_step.py` ⟦criterion 1⟧ | 1 | 0 | 1 | nothing-left 1 |
| When `.tdd/verdict-<phase>.exit` already records that review's exit code, the restore is over, so a `.tdd/verdict-<phase>.pid` whose process is still alive (the supervisor writes `.exit` just before it ends, and a run's own insertion may follow at once) does not refuse the call: the step is inserted, exit 0; an in-process case in `skills/tdd/scripts/tests/py/unit/test_add_ledger_step.py` ⟦criterion 2⟧ | 1 | 0 | 1 | nothing-left 1 |
| fix what verify-branch rejected: UNPINNED: when both a live `verdict-<phase>` and a live `verify-<phase>` process exist under a conductor outside the call, the refusal names `verdict-<phase>`, the process that will restore the tree ⟦branch-repair⟧ ⟦criterion 1⟧ | 1 | 0 | 1 | nothing-left 1 |
| fix what verify-branch rejected: UNPINNED: a recorded `.tdd/verify-<phase>.exit` does not lift the refusal for a live `verify-<phase>.pid` (the `.exit` exemption is for `verdict` only) ⟦branch-repair⟧ ⟦criterion 1⟧ | 1 | 0 | 1 | nothing-left 1 |
| issue | 5 | ? | ? | nothing-left 4, nothing-structural 1 |

#### Test-command seconds, by tier

| tier | run 1 s | run 2 s | run 3 s | run 4 s | run 5 s | run 6 s | run 7 s | run 8 s | run 9 s | run 10 s | run 11 s | run 12 s | run 13 s | run 14 s | run 15 s | run 16 s | run 17 s | run 18 s | run 19 s | run 20 s | run 21 s | run 22 s | run 23 s | run 24 s | run 25 s | run 26 s | run 27 s | run 28 s | run 29 s | run 30 s | run 31 s | run 32 s | run 33 s | run 34 s | run 35 s | run 36 s | run 37 s | run 38 s | run 39 s | run 40 s |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| changed | 10 | 9 | 23 | 48 | 25 | 11 | 9 | 9 | 18 | 43 | 20 | 52 | 64 | 2 | 8 | 53 | 57 | 60 | 19 | 58 | 9 | 8 | 9 | 3 | 18 | 58 | 56 | 54 | 8 | 9 | 18 | 37 | 0 | 9 | 8 | 56 | 59 | 0 | 13 | 63 |
| fast | 85 | 81 | 0 | 74 | 60 | 0 | 79 | 87 | 74 | 73 | 79 | 82 | 84 | 73 | 91 | 83 | 76 | 78 | 77 | 73 | 56 | 0 | 72 | 53 | 0 | 76 | 84 |  |  |  |  |  |  |  |  |  |  |  |  |  |
| target | 2 | 2 | 2 | 2 | 3 | 2 |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |

#### Stages

| stage | runs | ok | failed | no answer | nothing | unended | wall s |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| preflight | 1 | 1 | 0 | 0 | 0 | 0 | 101 |
| baseline | 1 | 1 | 0 | 0 | 0 | 0 | 75 |
| plan | 1 | 1 | 0 | 0 | 0 | 0 | 31 |
| push | 18 | 18 | 0 | 0 | 0 | 0 | 37 |
| draft-pr | 1 | 1 | 0 | 0 | 0 | 0 | 2 |
| refactor-loop | 4 | 4 | 0 | 0 | 0 | 0 | 142 |
| rebase | 9 | 2 | 0 | 5 | 2 | 0 | 21 |
| branch-checks | 5 | 5 | 0 | 0 | 0 | 0 | 367 |

#### Total

| run | turns | input | output | cache read | cache creation | $ |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| total | 429 | 630 | 181134 | 8600010 | 1867752 | 10.78 (estimate) |

Not counted: the CI wait after readying and `pr-finish.sh`, which run after this report is committed.

Green rejects by route: none

#### Launch cost, by role

| role | model | leaves | first-turn cache creation | first-turn cache read | first-turn input |
| --- | --- | ---: | ---: | ---: | ---: |
| developer | claude-sonnet-5-6 | 22 | 217219 | 138873 | 44 |
| verifier | claude-sonnet-5-6 | 24 | 293413 | 158712 | 48 |
| developer | claude-opus-5-6 | 4 | 46994 | 12290 | 8 |
