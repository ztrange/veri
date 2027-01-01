### 📊 Metrics — issue 6698

Wall time for the issue: 9944 s, summed over the run's launches, without the time between them.
Seconds the machine was not running inside that span: 0 s, excluded from it.
Steps done: 16 of 16 planned.
GitHub calls: 313; largest kinds: GET repos/{owner}/{repo}/issues/{n} 49, GET repos/{owner}/{repo}/issues/{n}/comments?per_page={v}&page={v} 35, GET repos/{owner}/{repo}/pulls?state={v}&per_page={v}&head={v}&page={v} 33
Outcome: the run landed — its draft PR is https://github.com/ztrange/veri/pull/6743.
Lane: ready-for-agent
Codebase health: commit=3b360b5661e5f4d27ad4b41088313e2b801295c3 cores=4 unit_tests=15831 total_tests=19111 unit_seconds=91 functions=4201 functions_tested=4006 code_files=613 code_lines=61537 test_files=849 test_lines=301722 code_files_over=3 test_files_over=72 build_bytes=20288966 dependencies=10 dependencies_direct=5 full_seconds=490 full_source=ci
Rework: rejected=0.00 repairs=0.87 lost=0.00 conductor=0.64 total=18.91
Cost is every leaf of the run, and the conductor own spending.
Conductor own spending: $7.98 over 134 turns, in 5 sessions, on opus (estimate).
The Conductor own spending figure is estimated: the output tokens of a session without a result record are not yet known.
Conductor context: first turn 22146 tokens, largest 152091 tokens
Conductor context: first turn 22146 tokens, largest 151996 tokens
Conductor context: first turn 22146 tokens, largest 169059 tokens
Conductor context: first turn 22146 tokens, largest 137097 tokens
Conductor context: first turn 22146 tokens, largest 126722 tokens
The per-turn dollars are estimated: each turn's non-output usage priced, plus a share of the result record's remaining cost.

#### Conductor per turn

| turn | dollars | context |
| --- | ---: | ---: |
| 1 | $0.17 | 22146 |
| 2 | $0.05 | 24958 |
| 3 | $0.09 | 32154 |
| 4 | $0.13 | 44921 |
| 5 | $0.23 | 69028 |
| 6 | $0.18 | 86738 |
| 7 | $0.30 | 119567 |
| 8 | $0.19 | 136275 |
| 9 | $0.09 | 141743 |
| 10 | $0.08 | 144664 |
| 11 | $0.08 | 147607 |
| 12 | $0.08 | 151147 |
| 13 | $0.06 | 152091 |
| 14 | $0.02 | 22146 |
| 15 | $0.05 | 27043 |
| 16 | $0.03 | 28788 |
| 17 | $0.10 | 38964 |
| 18 | $0.10 | 49118 |
| 19 | $0.04 | 50357 |
| 20 | $0.12 | 63567 |
| 21 | $0.12 | 74455 |
| 22 | $0.07 | 80306 |
| 23 | $0.04 | 82074 |
| 24 | $0.06 | 85229 |
| 25 | $0.04 | 87491 |
| 26 | $0.09 | 94433 |
| 27 | $0.05 | 97116 |
| 28 | $0.05 | 98746 |
| 29 | $0.10 | 107355 |
| 30 | $0.04 | 108450 |
| 31 | $0.16 | 124082 |
| 32 | $0.18 | 141680 |
| 33 | $0.06 | 143897 |
| 34 | $0.08 | 148960 |
| 35 | $0.05 | 150351 |
| 36 | $0.06 | 151996 |
| 37 | $0.02 | 22146 |
| 38 | $0.06 | 27037 |
| 39 | $0.07 | 32603 |
| 40 | $0.14 | 47530 |
| 41 | $0.04 | 49708 |
| 42 | $0.06 | 53525 |
| 43 | $0.04 | 55240 |
| 44 | $0.06 | 59567 |
| 45 | $0.19 | 79227 |
| 46 | $0.13 | 91508 |
| 47 | $0.04 | 92669 |
| 48 | $0.16 | 108474 |
| 49 | $0.05 | 109539 |
| 50 | $0.06 | 111840 |
| 51 | $0.15 | 126557 |
| 52 | $0.09 | 132080 |
| 53 | $0.13 | 143057 |
| 54 | $0.07 | 146612 |
| 55 | $0.11 | 155036 |
| 56 | $0.09 | 159921 |
| 57 | $0.06 | 161766 |
| 58 | $0.06 | 162893 |
| 59 | $0.09 | 167545 |
| 60 | $0.06 | 169059 |
| 61 | $0.02 | 22146 |
| 62 | $0.05 | 27486 |
| 63 | $0.13 | 40921 |
| 64 | $0.07 | 47766 |
| 65 | $0.04 | 49585 |
| 66 | $0.08 | 56550 |
| 67 | $0.19 | 78320 |
| 68 | $0.13 | 91093 |
| 69 | $0.05 | 93781 |
| 70 | $0.07 | 98761 |
| 71 | $0.13 | 110507 |
| 72 | $0.05 | 112834 |
| 73 | $0.07 | 117096 |
| 74 | $0.12 | 127952 |
| 75 | $0.05 | 128961 |
| 76 | $0.06 | 131974 |
| 77 | $0.06 | 135392 |
| 78 | $0.05 | 137097 |
| 79 | $0.00 | 22146 |
| 80 | $0.04 | 27022 |
| 81 | $0.09 | 37595 |
| 82 | $0.09 | 47862 |
| 83 | $0.12 | 62210 |
| 84 | $0.26 | 92854 |
| 85 | $0.05 | 97028 |
| 86 | $0.14 | 112060 |
| 87 | $0.04 | 113742 |
| 88 | $0.05 | 116902 |
| 89 | $0.05 | 119989 |
| 90 | $0.04 | 122613 |
| 91 | $0.03 | 123529 |
| 92 | $0.03 | 124309 |
| 93 | $0.04 | 126722 |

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
| between | 82 | 7.21 |
| plan | 4 | 0.33 |
| untimed | 41 | 0.00 |
| verify-red | 1 | 0.13 |
| verify-transform | 1 | 0.09 |
| structural | 1 | 0.06 |
| verify-branch | 4 | 0.16 |

#### Conductor by kind of turn (estimated)

| kind | turns | output tokens | $ |
| --- | ---: | ---: | ---: |
| other | 89 | 56720 | 7.63 |
| next | 1 | 1272 | 0.05 |
| read | 3 | 2658 | 0.30 |
| unseen | 41 | 0 | 0.00 |

Models requested: VERI_MODEL unset, VERI_MODEL_DEVELOPER unset, VERI_MODEL_VERIFIER unset, VERI_MODEL_REVISE unset, VERI_MODEL_REVISE_GREEN unset, VERI_EFFORT_VERIFIER unset; models that answered: claude-opus-5-6, claude-sonnet-5-6.

#### By phase

| phase | attempts | PASS | REJECT | kills | wall s | API s | turns | input | output | cache read | cache creation | $ |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| legacy | 1 | 0 | 0 | 0 | 42 | 18 | 6 | 8 | 2774 | 67229 | 42429 | 0.14 |
| plan | 3 | 3 | 0 | 0 | 126 | 108 | 25 | 30 | 15954 | 746095 | 205627 | 0.75 |
| red | 16 | 7 | 0 | 0 | 1117 | 421 | 157 | 242 | 64818 | 3846586 | 563624 | 2.44 |
| green | 15 | 7 | 0 | 0 | 980 | 264 | 104 | 168 | 38585 | 1936670 | 374330 | 1.52 |
| refactor | 7 | 0 | 0 | 0 | 250 | 192 | 51 | 84 | 28963 | 1133797 | 253601 | 1.04 |
| pin | 2 | 2 | 0 | 0 | 64 | 40 | 17 | 18 | 6013 | 167318 | 65916 | 0.24 |
| diff | 15 | 8 | 0 | 0 | 1532 | 303 | 125 | 210 | 45919 | 2446603 | 431649 | 1.78 |
| red-supersede | 1 | 0 | 0 | 0 | 56 | 29 | 12 | 16 | 4758 | 324182 | 58265 | 0.23 |
| predicate | 7 | 0 | 0 | 0 | 67 | 51 | 23 | 46 | 7082 | 291980 | 78823 | 0.30 |
| cover | 6 | 0 | 0 | 0 | 261 | 80 | 33 | 64 | 11701 | 492419 | 87988 | 0.39 |
| structural | 6 | 0 | 0 | 0 | 285 | 107 | 54 | 88 | 15774 | 1015641 | 133881 | 0.59 |
| transform | 5 | 5 | 0 | 0 | 351 | 57 | 28 | 50 | 8079 | 370591 | 66284 | 0.28 |
| test-quality | 1 | 0 | 0 | 0 | 99 | 97 | 20 | 12 | 15762 | 343221 | 185478 | 0.66 |
| branch | 1 | 1 | 0 | 0 | 1590 | 59 | 14 | 22 | 9176 | 354315 | 178219 | 0.57 |

#### By model

| role | model | attempts | PASS | REJECT | kills | wall s | API s | turns | input | output | cache read | cache creation | $ |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| developer | claude-sonnet-5-6 | 53 | 0 | 0 | 0 | 3069 | 1193 | 439 | 712 | 180691 | 9666506 | 1678181 | 6.97 |
| verifier | claude-sonnet-5-6 | 33 | 33 | 0 | 0 | 3751 | 633 | 230 | 346 | 94667 | 3870141 | 1047933 | 3.95 |

#### Rework and waste, by phase

| phase | rework wall s | rework $ | waste wall s | waste $ |
| --- | ---: | ---: | ---: | ---: |
| legacy | 0 | 0.00 | 0 | 0.00 |
| plan | 0 | 0.00 | 0 | 0.00 |
| red | 0 | 0.00 | 0 | 0.00 |
| green | 0 | 0.00 | 0 | 0.00 |
| refactor | 0 | 0.00 | 0 | 0.00 |
| pin | 0 | 0.00 | 0 | 0.00 |
| diff | 0 | 0.00 | 0 | 0.00 |
| red-supersede | 0 | 0.00 | 0 | 0.00 |
| predicate | 0 | 0.00 | 0 | 0.00 |
| cover | 0 | 0.00 | 0 | 0.00 |
| structural | 0 | 0.00 | 0 | 0.00 |
| transform | 0 | 0.00 | 0 | 0.00 |
| test-quality | 0 | 0.00 | 0 | 0.00 |
| branch | 0 | 0.00 | 0 | 0.00 |

#### By step

| step | attempts | PASS | REJECT | kills | retries | no-verdict | API s | turns | input | output | cache read | cache creation | $ | wall s | revise | refactor | stopped | crossed at | split | kind |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | --- | --- | --- | --- | --- | --- | --- |
| `install-links.sh <root>`, `<root>` being a submodule checkout or a `--separate-git-dir` one, takes the main working tree from `run_dir.main_tree`, writes the links in `<root>/.claude/skills`, and leaves no `.claude` in or beside git's own folder; the links' exclude lines still go to the `info/exclude` git reads, in the common directory (one parametrized medium case, `@pytest.mark.process`, in `skills/tdd/scripts/tests/py/test_install_links_process.py`, the layouts built by the `submodule` and `separate_git_dir` helpers of `test_run_dir_process.py`) ⟦criterion 1⟧ | 5 | 2 | 0 | 0 | 0 | 0 | 96 | 37 | 62 | 14420 | 712652 | 136215 | 0.56 | 398 | unknown | 0/5 | nothing-left |  |  | full |
| `install-links.sh <root>`, `<root>` being a linked worktree whose git files name no main working tree (one of a bare repository), exits 2 naming `<root>` on stderr and writes nothing: no `.claude` in it or beside the bare repository, and the bare repository's `info/exclude` unchanged (one medium case in `test_install_links_process.py`; the step before may already make it hold) ⟦criterion 3⟧ | 2 | 1 | 0 | 0 | 0 | 0 | 48 | 24 | 32 | 7821 | 523492 | 62422 | 0.29 | 169 | unknown | unknown | unknown |  |  | pin |
| `install-links.sh <root>` run from a veri checkout that is itself a submodule or a `--separate-git-dir` checkout points each link at `<that checkout>/skills/<name>`, the checkout taken from `run_dir.main_tree`, never at a path in or beside git's own folder (one parametrized medium case in `test_install_links_process.py`) ⟦criterion 3⟧ | 5 | 2 | 0 | 0 | 0 | 0 | 94 | 44 | 62 | 15108 | 735096 | 117282 | 0.52 | 399 | unknown | 0/5 | nothing-left |  |  | full |
| `install-links.sh <root>`, `<root>` a plain clone, run from a veri checkout that has no main working tree (a linked worktree of a bare repository), exits 2 and writes nothing in `<root>`: no `.claude` and an unchanged `info/exclude` (one medium case in `test_install_links_process.py`) ⟦criterion 3⟧ | 5 | 2 | 0 | 0 | 0 | 0 | 86 | 33 | 54 | 13083 | 583687 | 140313 | 0.54 | 392 | unknown | 0/5 | nothing-left |  |  | full |
| The fakes of the queued merge's cases answer `git worktree list --porcelain` with the same main clone their `--git-common-dir` answer names: `scenario` in `skills/tdd/scripts/tests/py/unit/test_queued_merge.py` (`/main`), the worlds wrapped around it there that answer `--git-common-dir` themselves, and `World.answer` in `skills/tdd/scripts/tests/py/unit/test_queued_merge_join.py` (`CLONE`), so the cases stay green when the two cleanups ask `run_dir.main_tree`; no assertion and no production code changes ⟦diff-checked⟧ ⟦criterion 4⟧ | 2 | 1 | 0 | 0 | 0 | 0 | 53 | 21 | 30 | 8578 | 375871 | 79929 | 0.32 | 222 | n/a | n/a | n/a |  |  | full |
| After a queued merge of a run whose worktree sits at `.tdd/wt/<n>` below a submodule checkout or a `--separate-git-dir` one, `queued_merge_cleanup.cleanup`, taking the clone from `run_dir.main_tree`, runs in that checkout: exit 0, the run's worktree and its local branch gone, and the checkout's `main` fast-forwarded to origin/main (one parametrized medium case, `@pytest.mark.process`, against real git with `gh` planted on PATH, in `skills/tdd/scripts/tests/py/test_queued_merge_process.py`) ⟦criterion 2⟧ | 8 | 3 | 0 | 0 | 0 | 0 | 237 | 79 | 124 | 36174 | 2000958 | 306971 | 1.33 | 1050 | unknown | 0/5 | nothing-left |  |  | full |
| After a queued merge whose worktree has no main working tree, `queued_merge_cleanup.cleanup` raises nothing, still runs the tag, the remote branch delete, the worktree removal and the lock release, and exits 2 with `merged, but cleanup failed: local branch delete, fast-forward`, no `git branch -D` or `--ff-only` pull being run (one small case in `unit/test_queued_merge.py`) ⟦criterion 3⟧ | 5 | 2 | 0 | 0 | 0 | 0 | 114 | 36 | 60 | 17022 | 797324 | 164598 | 0.66 | 472 | unknown | 0/5 | nothing-left |  |  | full |
| After an online join of a run whose worktree sits at `.tdd/wt/<n>` below a submodule checkout or a `--separate-git-dir` one, `queued_merge_join._join_cleanup`, taking the clone from `run_dir.main_tree`, runs in that checkout: exit 0, the run's worktree and its local branch gone (one parametrized medium case, `@pytest.mark.process`, against real git with `gh` planted on PATH, in `test_queued_merge_process.py`) ⟦criterion 2⟧ | 5 | 2 | 0 | 0 | 0 | 0 | 136 | 43 | 72 | 19291 | 1233441 | 182823 | 0.77 | 492 | unknown | 0/5 | nothing-left |  |  | full |
| After an online join whose worktree has no main working tree, `queued_merge_join._join_cleanup` raises nothing, still runs the remote branch delete and the worktree removal, and exits 2 with `joined, but cleanup failed: local branch delete`, no `git branch -D` being run (one small case in `unit/test_queued_merge_join.py`) ⟦criterion 3⟧ | 5 | 2 | 0 | 0 | 0 | 0 | 117 | 38 | 58 | 17435 | 779629 | 162664 | 0.66 | 432 | unknown | 0/5 | nothing-left |  |  | full |
| In a plain clone and in a linked worktree of one, all three work as before: already covered by the existing cases `test_install_links_sh_links_exactly_the_five_skills_into_the_main_tree_and_is_a_documented_shim_over_its_module`, `test_install_links_sh_run_against_a_linked_worktree_of_a_project_installs_into_its_main_tree_and_nothing_in_the_worktree` and `test_install_links_sh_run_from_a_linked_worktree_of_veri_links_each_skill_under_the_main_clone` of `test_install_links_process.py`, `test_queued_merge_run_from_the_scripts_of_the_worktree_it_removes_fast_forwards_main_and_exits_0_2871` and `test_queued_merge_joins_a_hand_pull_request_with_no_ledger_and_no_run_state_to_the_stack_and_exits_0` of `test_queued_merge_process.py`, `test_2455_queued_merge_that_succeeds_exits_0_and_deletes_the_local_branch_with_branch_dash_d_exactly_once_after_the_worktree_remove` of `unit/test_queued_merge.py`, and `test_after_a_joins_exit_0_the_runs_remote_branch_is_deleted_and_its_worktree_removed_the_main_clone_not_moved` of `unit/test_queued_merge_join.py` (no production change) ⟦criterion 4⟧ | 2 | 1 | 0 | 0 | 0 | 0 | 38 | 13 | 16 | 5665 | 149531 | 61880 | 0.23 | unknown | unknown | unknown | unknown |  |  | already-satisfied |
| The `queued-merge.sh` entry of `skills/tdd/SCRIPTS.md` says what the code now does, no behaviour changing: where the worktree has no main working tree, the merge's cleanup names `local branch delete` and `fast-forward`, and the join's names `local branch delete`, exit 2 ⟦diff-checked⟧ | 27 | 6 | 0 | 0 | 0 | 0 | 434 | 180 | 290 | 65088 | 2937022 | 631531 | 2.52 | 3441 | unknown | unknown | unknown |  |  | full |
| apply this owed refactoring: Duplicated Code: Extract Function — `queued_merge_join._join_cleanup` in `skills/tdd/scripts/veri/queued_merge_join.py` and `cleanup` in `skills/tdd/scripts/veri/queued_merge_cleanup.py` repeat the `delete_branch`, `delete_run_records` and `worktree remove` step lines; move them into one helper that takes the network runner (left because this cycle did not write those lines); behaviour stays unchanged; a test file changes only to follow a name this refactoring moved or changed; no assertion line changes, not even to follow such a name, and when the refactoring needs one changed it is not started and nothing is committed ⟦owed-refactor⟧ ⟦diff-checked⟧ ⟦added⟧ ⟦criterion 4⟧ | 2 | 1 | 0 | 0 | 0 | 0 | 30 | 12 | 20 | 4669 | 192360 | 51637 | 0.20 | unknown | n/a | n/a | n/a |  |  | full |
| fix the weak-assertion case skills/tdd/scripts/tests/py/test_queued_merge_process.py::test_queued_merge_run_from_the_scripts_of_the_worktree_it_removes_leaves_the_merge_lock_free_2871: It asserts only that a second take succeeds, so a queued merge that fails early, releases the lock and never removes the worktree passes; edit only that case, no production code ⟦test-quality⟧ ⟦diff-checked⟧ ⟦added⟧ ⟦criterion 4⟧ | 2 | 1 | 0 | 0 | 0 | 0 | 27 | 13 | 24 | 3958 | 239787 | 41889 | 0.17 | unknown | n/a | n/a | n/a |  |  | full |
| fix the weak-assertion case skills/tdd/scripts/tests/py/unit/test_queued_merge_join.py::test_with_no_stack_named_or_a_pull_request_based_elsewhere_queued_merge_waits_on_ci_and_makes_the_merge_call_as_before: `bool(asked)` is satisfied by the wait-ci call alone and the exit code is dropped, so a path that waits on CI and never makes the merge call passes; edit only that case, no production code ⟦test-quality⟧ ⟦diff-checked⟧ ⟦added⟧ ⟦criterion 4⟧ | 2 | 1 | 0 | 0 | 0 | 0 | 57 | 20 | 40 | 8111 | 521521 | 60221 | 0.28 | unknown | n/a | n/a | n/a |  |  | full |
| fix the weak-assertion case skills/tdd/scripts/tests/py/unit/test_queued_merge_join.py::test_5494_a_cloud_joins_cleanup_records_a_refused_delete_of_branch_veri_runs_7_owed_on_issue_7_with_the_label: The exit code is not asserted, so a cloud join that records the owed delete but still exits 2 as a failed cleanup passes; edit only that case, no production code ⟦test-quality⟧ ⟦diff-checked⟧ ⟦added⟧ ⟦criterion 4⟧ | 2 | 1 | 0 | 0 | 0 | 0 | 27 | 14 | 24 | 3986 | 237809 | 45122 | 0.18 | unknown | n/a | n/a | n/a |  |  | full |
| delete the redundant cases skills/tdd/scripts/tests/py/unit/test_queued_merge.py::test_3500_queued_merge_of_a_strictly_behind_pr_head_not_on_origin_main_is_not_refused_as_already_merged, covered by kept skills/tdd/scripts/tests/py/unit/test_queued_merge.py::test_3030_queued_merge_on_a_clean_worktree_strictly_behind_origin_branch_fast_forwards_then_rebases_and_pushes_under_the_lease_pinned_to_that_tip: runs the same world and asserts exit 0, rebase and push, which already rules out the refusal; skills/tdd/scripts/tests/py/test_install_links_process.py::test_install_links_sh_links_vpm_into_a_project_beside_the_other_linked_skills, covered by kept skills/tdd/scripts/tests/py/test_install_links_process.py::test_install_links_sh_points_each_link_at_the_normalised_absolute_path_of_its_skill_in_the_clone: already asserts exit 0 and the exact target of every link, `vpm` included; delete only those cases, no production code ⟦redundant-case⟧ ⟦diff-checked⟧ ⟦added⟧ ⟦criterion 4⟧ | 2 | 1 | 0 | 0 | 0 | 0 | 47 | 17 | 30 | 7045 | 348828 | 54342 | 0.24 | unknown | n/a | n/a | n/a |  |  | full |

The figure comparable across runs is turns, the same measurement on any model; dollars are not comparable, the same measurement only at the same VERI_MODEL, VERI_MODEL_DEVELOPER, VERI_MODEL_VERIFIER, VERI_MODEL_REVISE and VERI_MODEL_REVISE_GREEN.

#### By refactor pass

| step | pass | refactor | stopped | verdict | revise | wall s | $ |
| --- | ---: | ---: | --- | --- | ---: | ---: | ---: |
| `install-links.sh <root>`, `<root>` being a submodule checkout or a `--separate-git-dir` one, takes the main working tree from `run_dir.main_tree`, writes the links in `<root>/.claude/skills`, and leaves no `.claude` in or beside git's own folder; the links' exclude lines still go to the `info/exclude` git reads, in the common directory (one parametrized medium case, `@pytest.mark.process`, in `skills/tdd/scripts/tests/py/test_install_links_process.py`, the layouts built by the `submodule` and `separate_git_dir` helpers of `test_run_dir_process.py`) ⟦criterion 1⟧ | 1 | 0/5 | nothing-left | skipped | 0 | 28 | 0.14 |
| `install-links.sh <root>` run from a veri checkout that is itself a submodule or a `--separate-git-dir` checkout points each link at `<that checkout>/skills/<name>`, the checkout taken from `run_dir.main_tree`, never at a path in or beside git's own folder (one parametrized medium case in `test_install_links_process.py`) ⟦criterion 3⟧ | 1 | 0/5 | nothing-left | skipped | 0 | 19 | 0.10 |
| `install-links.sh <root>`, `<root>` a plain clone, run from a veri checkout that has no main working tree (a linked worktree of a bare repository), exits 2 and writes nothing in `<root>`: no `.claude` and an unchanged `info/exclude` (one medium case in `test_install_links_process.py`) ⟦criterion 3⟧ | 1 | 0/5 | nothing-left | skipped | 0 | 23 | 0.12 |
| After a queued merge of a run whose worktree sits at `.tdd/wt/<n>` below a submodule checkout or a `--separate-git-dir` one, `queued_merge_cleanup.cleanup`, taking the clone from `run_dir.main_tree`, runs in that checkout: exit 0, the run's worktree and its local branch gone, and the checkout's `main` fast-forwarded to origin/main (one parametrized medium case, `@pytest.mark.process`, against real git with `gh` planted on PATH, in `skills/tdd/scripts/tests/py/test_queued_merge_process.py`) ⟦criterion 2⟧ | 1 | 0/5 | nothing-left | skipped | 0 | 61 | 0.24 |
| After a queued merge whose worktree has no main working tree, `queued_merge_cleanup.cleanup` raises nothing, still runs the tag, the remote branch delete, the worktree removal and the lock release, and exits 2 with `merged, but cleanup failed: local branch delete, fast-forward`, no `git branch -D` or `--ff-only` pull being run (one small case in `unit/test_queued_merge.py`) ⟦criterion 3⟧ | 1 | 0/5 | nothing-left | skipped | 0 | 25 | 0.12 |
| After an online join of a run whose worktree sits at `.tdd/wt/<n>` below a submodule checkout or a `--separate-git-dir` one, `queued_merge_join._join_cleanup`, taking the clone from `run_dir.main_tree`, runs in that checkout: exit 0, the run's worktree and its local branch gone (one parametrized medium case, `@pytest.mark.process`, against real git with `gh` planted on PATH, in `test_queued_merge_process.py`) ⟦criterion 2⟧ | 1 | 0/5 | nothing-left | skipped | 0 | 21 | 0.14 |
| After an online join whose worktree has no main working tree, `queued_merge_join._join_cleanup` raises nothing, still runs the remote branch delete and the worktree removal, and exits 2 with `joined, but cleanup failed: local branch delete`, no `git branch -D` being run (one small case in `unit/test_queued_merge_join.py`) ⟦criterion 3⟧ | 1 | 0/5 | nothing-left | skipped | 0 | 73 | 0.20 |

#### Structural pass

Stopped: nothing-structural

#### Refactor totals

| step | passes | transforms | landed nothing | stopped |
| --- | ---: | ---: | ---: | --- |
| `install-links.sh <root>`, `<root>` being a submodule checkout or a `--separate-git-dir` one, takes the main working tree from `run_dir.main_tree`, writes the links in `<root>/.claude/skills`, and leaves no `.claude` in or beside git's own folder; the links' exclude lines still go to the `info/exclude` git reads, in the common directory (one parametrized medium case, `@pytest.mark.process`, in `skills/tdd/scripts/tests/py/test_install_links_process.py`, the layouts built by the `submodule` and `separate_git_dir` helpers of `test_run_dir_process.py`) ⟦criterion 1⟧ | 1 | 0 | 1 | nothing-left 1 |
| `install-links.sh <root>` run from a veri checkout that is itself a submodule or a `--separate-git-dir` checkout points each link at `<that checkout>/skills/<name>`, the checkout taken from `run_dir.main_tree`, never at a path in or beside git's own folder (one parametrized medium case in `test_install_links_process.py`) ⟦criterion 3⟧ | 1 | 0 | 1 | nothing-left 1 |
| `install-links.sh <root>`, `<root>` a plain clone, run from a veri checkout that has no main working tree (a linked worktree of a bare repository), exits 2 and writes nothing in `<root>`: no `.claude` and an unchanged `info/exclude` (one medium case in `test_install_links_process.py`) ⟦criterion 3⟧ | 1 | 0 | 1 | nothing-left 1 |
| After a queued merge of a run whose worktree sits at `.tdd/wt/<n>` below a submodule checkout or a `--separate-git-dir` one, `queued_merge_cleanup.cleanup`, taking the clone from `run_dir.main_tree`, runs in that checkout: exit 0, the run's worktree and its local branch gone, and the checkout's `main` fast-forwarded to origin/main (one parametrized medium case, `@pytest.mark.process`, against real git with `gh` planted on PATH, in `skills/tdd/scripts/tests/py/test_queued_merge_process.py`) ⟦criterion 2⟧ | 1 | 0 | 1 | nothing-left 1 |
| After a queued merge whose worktree has no main working tree, `queued_merge_cleanup.cleanup` raises nothing, still runs the tag, the remote branch delete, the worktree removal and the lock release, and exits 2 with `merged, but cleanup failed: local branch delete, fast-forward`, no `git branch -D` or `--ff-only` pull being run (one small case in `unit/test_queued_merge.py`) ⟦criterion 3⟧ | 1 | 0 | 1 | nothing-left 1 |
| After an online join of a run whose worktree sits at `.tdd/wt/<n>` below a submodule checkout or a `--separate-git-dir` one, `queued_merge_join._join_cleanup`, taking the clone from `run_dir.main_tree`, runs in that checkout: exit 0, the run's worktree and its local branch gone (one parametrized medium case, `@pytest.mark.process`, against real git with `gh` planted on PATH, in `test_queued_merge_process.py`) ⟦criterion 2⟧ | 1 | 0 | 1 | nothing-left 1 |
| After an online join whose worktree has no main working tree, `queued_merge_join._join_cleanup` raises nothing, still runs the remote branch delete and the worktree removal, and exits 2 with `joined, but cleanup failed: local branch delete`, no `git branch -D` being run (one small case in `unit/test_queued_merge_join.py`) ⟦criterion 3⟧ | 1 | 0 | 1 | nothing-left 1 |
| issue | 8 | ? | ? | nothing-left 7, nothing-structural 1 |

#### Test-command seconds, by tier

| tier | run 1 s | run 2 s | run 3 s | run 4 s | run 5 s | run 6 s | run 7 s | run 8 s | run 9 s | run 10 s | run 11 s | run 12 s | run 13 s | run 14 s | run 15 s | run 16 s | run 17 s | run 18 s | run 19 s | run 20 s | run 21 s | run 22 s | run 23 s | run 24 s | run 25 s | run 26 s | run 27 s | run 28 s | run 29 s | run 30 s | run 31 s | run 32 s | run 33 s | run 34 s | run 35 s | run 36 s | run 37 s | run 38 s | run 39 s | run 40 s | run 41 s | run 42 s | run 43 s | run 44 s | run 45 s | run 46 s | run 47 s | run 48 s | run 49 s | run 50 s | run 51 s | run 52 s | run 53 s | run 54 s | run 55 s | run 56 s | run 57 s | run 58 s | run 59 s | run 60 s | run 61 s | run 62 s | run 63 s | run 64 s | run 65 s | run 66 s | run 67 s | run 68 s | run 69 s | run 70 s | run 71 s | run 72 s | run 73 s | run 74 s | run 75 s | run 76 s | run 77 s | run 78 s | run 79 s | run 80 s | run 81 s |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| changed | 10 | 9 | 10 | 10 | 10 | 10 | 9 | 11 | 10 | 11 | 12 | 0 | 11 | 11 | 13 | 12 | 0 | 10 | 13 | 13 | 13 | 13 | 17 | 14 | 15 | 18 | 17 | 0 | 14 | 11 | 11 | 17 | 17 | 17 | 34 | 10 | 11 | 11 | 15 | 17 | 0 | 8 | 9 | 12 | 16 | 0 | 14 | 14 | 4 | 25 | 36 | 8 | 8 | 7 | 6 | 7 | 6 | 6 | 7 | 7 | 36 | 7 | 6 | 6 | 7 | 11 | 33 | 11 | 34 | 35 | 12 | 11 | 36 | 10 | 34 | 8 | 34 | 11 | 35 | 10 | 37 |
| fast | 45 | 63 | 0 | 51 | 71 | 0 | 55 | 65 | 0 | 58 | 51 | 58 | 55 | 58 | 65 | 0 | 54 | 67 | 0 | 48 | 60 | 0 | 42 | 52 | 0 | 50 | 46 | 50 | 45 | 45 | 49 | 54 | 46 | 47 | 56 | 45 | 44 | 45 | 44 | 44 | 44 | 56 | 46 |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |
| target | 2 | 2 | 4 | 2 | 0 | 3 | 3 | 3 | 2 | 3 | 2 | 3 | 2 | 2 | 2 | 3 |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |

#### Stages

| stage | runs | ok | failed | no answer | nothing | unended | wall s |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| preflight | 5 | 5 | 0 | 0 | 0 | 0 | 466 |
| baseline | 5 | 5 | 0 | 0 | 0 | 0 | 370 |
| plan | 1 | 2 | 0 | 0 | 0 | 0 | 212 |
| push | 32 | 32 | 0 | 0 | 0 | 0 | 40 |
| rebase | 12 | 4 | 0 | 4 | 4 | 0 | 25 |
| draft-pr | 1 | 1 | 0 | 0 | 0 | 0 | 2 |
| refactor-loop | 7 | 7 | 0 | 0 | 0 | 0 | 353 |
| structural | 1 | 1 | 0 | 0 | 0 | 0 | 1059 |
| branch-checks | 4 | 4 | 0 | 0 | 0 | 0 | 283 |

#### Total

| run | turns | input | output | cache read | cache creation | $ |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| total | 788 | 1214 | 335860 | 20400498 | 3265111 | 18.91 (estimate) |

Not counted: the CI wait after readying and `pr-finish.sh`, which run after this report is committed.

Green rejects by route: none

#### Launch cost, by role

| role | model | leaves | first-turn cache creation | first-turn cache read | first-turn input |
| --- | --- | ---: | ---: | ---: | ---: |
| developer | claude-sonnet-5-6 | 53 | 466761 | 353512 | 106 |
| verifier | claude-sonnet-5-6 | 33 | 347131 | 218229 | 66 |
