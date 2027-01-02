### 📊 Metrics — issue 6849

Wall time for the issue: 8886 s, summed over the run's launches, without the time between them.
Seconds the machine was not running inside that span: 1 s, excluded from it.
Steps done: 14 of 14 planned.
GitHub calls: 263; largest kinds: GET repos/{owner}/{repo}/issues/{n} 46, GET repos/{owner}/{repo}/issues/{n}/comments?per_page={v}&page={v} 29, GET repos/{owner}/{repo}/pulls?state={v}&per_page={v}&head={v}&page={v} 27
Outcome: the run landed — its draft PR is https://github.com/ztrange/veri/pull/6890.
Lane: ready-for-agent
Codebase health: commit=d07f3bd16d224dfadbe3040852d6de431a101a1a cores=4 unit_tests=15922 total_tests=19195 unit_seconds=117 functions=4270 functions_tested=4066 code_files=619 code_lines=62343 test_files=1451 test_lines=311321 code_files_over=4 test_files_over=2 build_bytes=20642414 dependencies=10 dependencies_direct=5 full_seconds=390 full_source=ci
Rework: rejected=0.87 repairs=1.04 lost=0.00 conductor=1.70 total=14.36
Cost is every leaf of the run, and the conductor own spending.
Conductor own spending: $6.77 over 128 turns, in 4 sessions, on opus (estimate).
The Conductor own spending figure is estimated: the output tokens of a session without a result record are not yet known.
Conductor context: first turn 20984 tokens, largest 176415 tokens
Conductor context: first turn 20984 tokens, largest 155325 tokens
Conductor context: first turn 20984 tokens, largest 140189 tokens
Conductor context: first turn 20984 tokens, largest 105764 tokens
The per-turn dollars are estimated: each turn's non-output usage priced, plus a share of the result record's remaining cost.

#### Conductor per turn

| turn | dollars | context |
| --- | ---: | ---: |
| 1 | $0.15 | 20984 |
| 2 | $0.06 | 24166 |
| 3 | $0.07 | 30219 |
| 4 | $0.12 | 41403 |
| 5 | $0.23 | 66415 |
| 6 | $0.18 | 84071 |
| 7 | $0.32 | 118650 |
| 8 | $0.23 | 141639 |
| 9 | $0.10 | 147126 |
| 10 | $0.13 | 157018 |
| 11 | $0.07 | 158748 |
| 12 | $0.08 | 161893 |
| 13 | $0.07 | 164069 |
| 14 | $0.07 | 165461 |
| 15 | $0.08 | 168819 |
| 16 | $0.11 | 175056 |
| 17 | $0.07 | 176415 |
| 18 | $0.02 | 20984 |
| 19 | $0.04 | 24770 |
| 20 | $0.06 | 29597 |
| 21 | $0.13 | 44471 |
| 22 | $0.05 | 48439 |
| 23 | $0.04 | 50309 |
| 24 | $0.05 | 53901 |
| 25 | $0.03 | 54713 |
| 26 | $0.04 | 56754 |
| 27 | $0.03 | 58085 |
| 28 | $0.03 | 59318 |
| 29 | $0.03 | 60275 |
| 30 | $0.03 | 60878 |
| 31 | $0.03 | 62005 |
| 32 | $0.03 | 62766 |
| 33 | $0.05 | 66273 |
| 34 | $0.09 | 73699 |
| 35 | $0.03 | 74176 |
| 36 | $0.03 | 74699 |
| 37 | $0.04 | 76086 |
| 38 | $0.13 | 89310 |
| 39 | $0.06 | 93702 |
| 40 | $0.05 | 95601 |
| 41 | $0.04 | 97711 |
| 42 | $0.07 | 101734 |
| 43 | $0.06 | 105178 |
| 44 | $0.04 | 106335 |
| 45 | $0.14 | 119869 |
| 46 | $0.05 | 121553 |
| 47 | $0.09 | 128632 |
| 48 | $0.05 | 130363 |
| 49 | $0.05 | 132008 |
| 50 | $0.05 | 133194 |
| 51 | $0.04 | 133951 |
| 52 | $0.14 | 146065 |
| 53 | $0.05 | 147222 |
| 54 | $0.07 | 151738 |
| 55 | $0.06 | 153909 |
| 56 | $0.05 | 155325 |
| 57 | $0.14 | 20984 |
| 58 | $0.05 | 24673 |
| 59 | $0.13 | 39119 |
| 60 | $0.09 | 48346 |
| 61 | $0.04 | 50256 |
| 62 | $0.06 | 55854 |
| 63 | $0.12 | 68012 |
| 64 | $0.06 | 72174 |
| 65 | $0.11 | 81882 |
| 66 | $0.18 | 101454 |
| 67 | $0.04 | 102346 |
| 68 | $0.07 | 107144 |
| 69 | $0.10 | 115564 |
| 70 | $0.14 | 128909 |
| 71 | $0.05 | 130106 |
| 72 | $0.05 | 131828 |
| 73 | $0.08 | 137308 |
| 74 | $0.05 | 139403 |
| 75 | $0.05 | 140189 |
| 76 | $0.00 | 20984 |
| 77 | $0.04 | 25724 |
| 78 | $0.08 | 35149 |
| 79 | $0.11 | 47747 |
| 80 | $0.02 | 49049 |
| 81 | $0.05 | 53791 |
| 82 | $0.02 | 55284 |
| 83 | $0.03 | 57293 |
| 84 | $0.06 | 63773 |
| 85 | $0.08 | 72133 |
| 86 | $0.05 | 76678 |
| 87 | $0.06 | 82684 |
| 88 | $0.07 | 89065 |
| 89 | $0.10 | 99856 |
| 90 | $0.07 | 105764 |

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
| between | 72 | 5.02 |
| plan | 5 | 1.05 |
| push | 1 | 0.07 |
| untimed | 38 | 0.00 |
| refactor-loop | 5 | 0.25 |
| structural | 4 | 0.19 |
| verify-branch | 2 | 0.11 |
| rebase | 1 | 0.07 |

#### Conductor by kind of turn (estimated)

| kind | turns | output tokens | $ |
| --- | ---: | ---: | ---: |
| other | 88 | 50717 | 6.55 |
| read | 1 | 1166 | 0.18 |
| unseen | 38 | 0 | 0.00 |
| next | 1 | 557 | 0.05 |

Models requested: VERI_MODEL unset, VERI_MODEL_DEVELOPER unset, VERI_MODEL_VERIFIER unset, VERI_MODEL_REVISE unset, VERI_MODEL_REVISE_GREEN unset, VERI_EFFORT_VERIFIER unset; models that answered: claude-opus-5-6, claude-sonnet-5-5, claude-sonnet-5-6.

#### By phase

| phase | attempts | PASS | REJECT | kills | wall s | API s | turns | input | output | cache read | cache creation | $ |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| contradiction | 4 | 0 | 0 | 0 | 14 | 6 | 4 | 8 | 773 | 3501 | 9427 | 0.03 |
| legacy | 1 | 0 | 0 | 0 | 36 | 25 | 7 | 12 | 3730 | 160381 | 49455 | 0.18 |
| plan | 4 | 3 | 1 | 0 | 252 | 219 | 52 | 64 | 33213 | 2179062 | 344563 | 1.41 |
| red | 13 | 6 | 0 | 0 | 728 | 204 | 87 | 140 | 32084 | 1532534 | 321721 | 1.28 |
| green | 12 | 6 | 0 | 0 | 1078 | 196 | 80 | 134 | 30383 | 1686707 | 331964 | 1.30 |
| refactor | 6 | 0 | 0 | 0 | 84 | 70 | 21 | 38 | 10122 | 339257 | 134639 | 0.47 |
| prose | 8 | 0 | 0 | 0 | 62 | 46 | 8 | 16 | 7762 | 18809 | 28132 | 0.15 |
| skill-edit | 2 | 0 | 0 | 0 | 170 | 20 | 10 | 16 | 2894 | 112998 | 30001 | 0.12 |
| trace-rows | 2 | 0 | 0 | 0 | 28 | 20 | 9 | 18 | 2945 | 122610 | 34120 | 0.13 |
| diff | 11 | 5 | 0 | 0 | 1493 | 208 | 83 | 136 | 29840 | 1482716 | 318858 | 1.42 |
| pin | 1 | 1 | 0 | 0 | 45 | 16 | 5 | 8 | 2371 | 77856 | 25264 | 0.09 |
| predicate | 1 | 0 | 0 | 0 | 10 | 8 | 3 | 6 | 1261 | 36853 | 10176 | 0.04 |
| cover | 1 | 0 | 0 | 0 | 39 | 17 | 7 | 14 | 2574 | 153392 | 27187 | 0.11 |
| structural | 1 | 0 | 0 | 0 | 8 | 5 | 2 | 4 | 735 | 22394 | 18640 | 0.06 |
| test-quality | 1 | 0 | 0 | 0 | 20 | 18 | 5 | 6 | 2641 | 46939 | 40140 | 0.13 |
| branch | 2 | 1 | 1 | 0 | 1447 | 110 | 24 | 30 | 17169 | 451615 | 179628 | 0.67 |

#### REJECT outcomes

| phase | REJECT | caught | flipped | overturned | unresolved | pending | untracked |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| plan | 1 | 1 | 0 | 0 | 0 | 0 | 0 |
| branch | 1 | 1 | 0 | 0 | 0 | 0 | 0 |

#### By model

| role | model | attempts | PASS | REJECT | kills | wall s | API s | turns | input | output | cache read | cache creation | $ |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| developer | claude-sonnet-5-6 | 28 | 0 | 0 | 0 | 1840 | 446 | 174 | 316 | 68440 | 3740463 | 767634 | 2.98 |
| verifier | claude-sonnet-5-6 | 26 | 22 | 2 | 0 | 3200 | 617 | 195 | 268 | 94410 | 4197025 | 982862 | 3.82 |
| developer | claude-opus-5-6 | 2 | 0 | 0 | 0 | 228 | 53 | 16 | 26 | 6218 | 354828 | 85859 | 0.49 |

#### Rework and waste, by phase

| phase | rework wall s | rework $ | waste wall s | waste $ |
| --- | ---: | ---: | ---: | ---: |
| contradiction | 0 | 0.00 | 0 | 0.00 |
| legacy | 0 | 0.00 | 0 | 0.00 |
| plan | 0 | 0.00 | 0 | 0.00 |
| red | 0 | 0.00 | 0 | 0.00 |
| green | 0 | 0.00 | 0 | 0.00 |
| refactor | 0 | 0.00 | 0 | 0.00 |
| prose | 0 | 0.00 | 0 | 0.00 |
| skill-edit | 0 | 0.00 | 0 | 0.00 |
| trace-rows | 0 | 0.00 | 0 | 0.00 |
| diff | 0 | 0.00 | 0 | 0.00 |
| pin | 0 | 0.00 | 0 | 0.00 |
| predicate | 0 | 0.00 | 0 | 0.00 |
| cover | 0 | 0.00 | 0 | 0.00 |
| structural | 0 | 0.00 | 0 | 0.00 |
| test-quality | 0 | 0.00 | 0 | 0.00 |
| branch | 0 | 0.00 | 0 | 0.00 |

#### By step

| step | attempts | PASS | REJECT | kills | retries | no-verdict | API s | turns | input | output | cache read | cache creation | $ | wall s | revise | refactor | stopped | crossed at | split | kind |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | --- | --- | --- | --- | --- | --- | --- |
| Both prompt builders, `build-develop-prompt.sh` and `build-verify-prompt.sh`, fill a BREAK_TIMEOUT slot (written in a template or an included fragment in double braces, as the other slots are) with a number of seconds, 600 when no preflight record lies beside the spec file, so that no rendered prompt holds an unfilled one; neither a preflight record nor VERI_MUTATION_PROBE_TIMEOUT is read for it yet, each being a later step's; one small case, parametrized over the develop `legacy` and the verify `diff` prompt, rendered in-process from planted prompt files that hold the slot, never asserting the wording of a real prompt file, in the new `skills/tdd/scripts/tests/py/unit/test_build_prompt_break_timeout.py` ⟦criterion 1⟧ | 5 | 2 | 0 | 0 | 0 | 0 | 98 | 42 | 56 | 15464 | 773980 | 198004 | 0.73 | 482 | unknown | 0/5 | nothing-left |  |  | full |
| The BREAK_TIMEOUT slot of a develop and of a verify prompt is three times the larger of `baseline=` and `full=` in the preflight record `issue-<n>-preflight` that lies beside the spec file `issue-<n>-spec.md` the builder is given (the builders are not always given VERI_ISSUE): 201 for `baseline=67` with `full=6`, and 201 for `baseline=6` with `full=67`; VERI_MUTATION_PROBE_TIMEOUT is not read for it yet; one small parametrized case in `skills/tdd/scripts/tests/py/unit/test_build_prompt_break_timeout.py` ⟦criterion 2⟧ | 5 | 2 | 0 | 0 | 0 | 0 | 113 | 37 | 62 | 17376 | 858408 | 135535 | 0.60 | 675 | unknown | 0/5 | nothing-left |  |  | full |
| The BREAK_TIMEOUT slot taken from a preflight record is never under 120: a record with `baseline=20` and `full=30` gives 120; one small case in `skills/tdd/scripts/tests/py/unit/test_build_prompt_break_timeout.py` ⟦criterion 2⟧ | 5 | 2 | 0 | 0 | 0 | 0 | 51 | 22 | 42 | 7750 | 367575 | 87310 | 0.33 | 468 | unknown | 0/5 | nothing-left |  |  | full |
| The BREAK_TIMEOUT slot taken from a preflight record is never over 600: a record with `baseline=92` and `full=492` gives 600; one small case in `skills/tdd/scripts/tests/py/unit/test_build_prompt_break_timeout.py` ⟦criterion 2⟧ | 5 | 2 | 0 | 0 | 0 | 0 | 53 | 25 | 42 | 8182 | 375164 | 92406 | 0.35 | 543 | unknown | 0/5 | nothing-left |  |  | full |
| The BREAK_TIMEOUT slot of a develop and of a verify prompt is the value of VERI_MUTATION_PROBE_TIMEOUT when that is set, in place of what the preflight record beside the spec file gives: 45 when it is set to 45 and the record has `baseline=67` and `full=6`; one small case, parametrized over the develop `legacy` and the verify `diff` prompt, in `skills/tdd/scripts/tests/py/unit/test_build_prompt_break_timeout.py` ⟦criterion 2⟧ | 5 | 2 | 0 | 0 | 0 | 0 | 80 | 31 | 54 | 12171 | 633371 | 144027 | 0.55 | 582 | unknown | 0/5 | nothing-left |  |  | full |
| The GUARD_PROBE_TIMEOUT slot, which no prompt file uses any more, is gone: its value is removed from `skills/tdd/scripts/veri/build_develop_prompt.py`, and its case `test_green_fills_the_guard_probe_timeout_slot_with_the_mutation_probe_timeout_6414` is deleted from `skills/tdd/scripts/tests/py/unit/test_build_develop_prompt_fragments.py`, the set and the unset value being pinned for the BREAK_TIMEOUT slot by `skills/tdd/scripts/tests/py/unit/test_build_prompt_break_timeout.py`; no other case and no other slot changes ⟦diff-checked⟧ ⟦criterion 3⟧ | 2 | 1 | 0 | 0 | 0 | 0 | 28 | 13 | 22 | 4275 | 235646 | 60876 | 0.22 | 249 | n/a | n/a | n/a |  |  | full |
| The `build-develop-prompt.sh` and `build-verify-prompt.sh` entries of `skills/tdd/SCRIPTS.md` say how the BREAK_TIMEOUT slot is filled: VERI_MUTATION_PROBE_TIMEOUT when set, else three times the larger of `baseline=` and `full=` in the preflight record beside the spec file, never under 120 and never over 600, and 600 with no such record; no other entry changes ⟦diff-checked⟧ | 2 | 1 | 0 | 0 | 0 | 0 | 39 | 17 | 28 | 6092 | 319428 | 57166 | 0.24 | 298 | n/a | n/a | n/a |  |  | full |
| `legacy-functions.sh`, `mutation-probe.sh` and `break-check.sh`, which run breaks themselves, keep their own limits as today; already holds, no production change, covered by the existing cases `test_a_set_probe_timeout_reaches_every_probe_unchanged_whatever_all_tier_time_is_recorded_6598`, `test_an_unset_probe_timeout_and_no_recorded_all_tier_time_give_every_probe_1800_seconds_6598` and `test_an_unset_probe_timeout_gives_every_probe_twice_the_baselines_all_tier_seconds_6598` in `skills/tdd/scripts/tests/py/unit/test_legacy_functions.py`, `test_5352_an_explicit_probe_timeout_bounds_each_run_even_below_twice_the_latest_green_changed_run` and `test_5352_with_the_probe_timeout_unset_the_bound_is_twice_the_latest_unreused_green_changed_run_above_600_seconds` in `skills/tdd/scripts/tests/py/unit/test_mutation_probe.py`, and `test_6558_with_the_probe_timeout_unset_every_run_is_bounded_by_twice_the_latest_green_changed_run_and_never_below_600` in `skills/tdd/scripts/tests/py/unit/test_break_check_probe_timeout.py` ⟦criterion 4⟧ | 2 | 1 | 0 | 0 | 0 | 0 | 25 | 8 | 14 | 3969 | 127095 | 43972 | 0.16 | unknown | unknown | unknown | unknown |  |  | already-satisfied |
| The two checksums `#671 byte-identity` pins in the case `test_main_refuses_diff_without_fast_cmd_reads_the_refactor_plan_replaces_case_and_suite_repair_paragraphs_for_their_phase_alone_renders_the_comment_rules_byte_identical_unmarked_green_and_reso…` of `skills/tdd/scripts/tests/py/unit/test_build_verify_prompt_slots.py` are those of the green verify prompt as it renders with the BREAK_TIMEOUT sentences `_probe-restore.md` now holds: only the two `"<checksum> <length>"` strings change, no other line of that file and no production or prompt file changes, and the case, which `make unit` leaves out as a `tree_audit` case, passes when run with `make test TESTS="skills/tdd/scripts/tests/py/unit/test_build_verify_prompt_slots.py"` ⟦diff-checked⟧ ⟦added⟧ ⟦criterion 1⟧ | 5 | 1 | 0 | 0 | 0 | 0 | 61 | 24 | 46 | 9017 | 388048 | 88968 | 0.35 | 281 | unknown | unknown | unknown |  |  | full |
| Magic Literal: Replace Magic Literal — the `"-preflight"` record suffix is written in `veri/prompt_template.py` (`break_timeout`), `veri/run_start.py` and `veri/preflight_baseline.py`; it could be one named suffix beside `run_dir.SPEC_SUFFIX`. Not applied, because it is a change across files rather than removal of a duplicated block. Behaviour stays unchanged; a test file changes only to follow a name this refactoring moved or changed; no assertion line changes, not even to follow such a name; a refactoring that needs one changed is not started and nothing is committed ⟦owed-refactor⟧ ⟦diff-checked⟧ ⟦added⟧ ⟦criterion 1⟧ | 3 | 1 | 0 | 0 | 0 | 0 | 54 | 20 | 32 | 8190 | 329327 | 90112 | 0.34 | 424 | unknown | unknown | unknown |  |  | full |
| delete the extra code of what verify-branch rejected: UNPINNED: a `VERI_MUTATION_PROBE_TIMEOUT` set to the empty string counts as unset, so the BREAK_TIMEOUT slot takes the preflight record's value (or 600) instead of being filled with nothing ⟦diff-checked⟧ ⟦branch-repair⟧ ⟦criterion 1⟧ | 3 | 1 | 0 | 0 | 0 | 0 | 74 | 26 | 38 | 9477 | 469845 | 117879 | 0.61 | 430 | 1/2 | unknown | unknown |  |  | full |
| fix what verify-branch rejected: UNPINNED: a `VERI_MUTATION_PROBE_TIMEOUT` set to the empty string counts as unset, so the BREAK_TIMEOUT slot takes the preflight record's value (or 600) instead of being filled with nothing ⟦branch-repair⟧ ⟦criterion 1⟧ | 5 | 2 | 0 | 0 | 0 | 0 | 66 | 28 | 50 | 10048 | 500761 | 112334 | 0.43 | 617 | unknown | 0/5 | nothing-left |  |  | full |

The figure comparable across runs is turns, the same measurement on any model; dollars are not comparable, the same measurement only at the same VERI_MODEL, VERI_MODEL_DEVELOPER, VERI_MODEL_VERIFIER, VERI_MODEL_REVISE and VERI_MODEL_REVISE_GREEN.

#### By refactor pass

| step | pass | refactor | stopped | verdict | revise | wall s | $ |
| --- | ---: | ---: | --- | --- | ---: | ---: | ---: |
| Both prompt builders, `build-develop-prompt.sh` and `build-verify-prompt.sh`, fill a BREAK_TIMEOUT slot (written in a template or an included fragment in double braces, as the other slots are) with a number of seconds, 600 when no preflight record lies beside the spec file, so that no rendered prompt holds an unfilled one; neither a preflight record nor VERI_MUTATION_PROBE_TIMEOUT is read for it yet, each being a later step's; one small case, parametrized over the develop `legacy` and the verify `diff` prompt, rendered in-process from planted prompt files that hold the slot, never asserting the wording of a real prompt file, in the new `skills/tdd/scripts/tests/py/unit/test_build_prompt_break_timeout.py` ⟦criterion 1⟧ | 1 | 0/5 | nothing-left | skipped | 0 | 13 | 0.08 |
| The BREAK_TIMEOUT slot of a develop and of a verify prompt is three times the larger of `baseline=` and `full=` in the preflight record `issue-<n>-preflight` that lies beside the spec file `issue-<n>-spec.md` the builder is given (the builders are not always given VERI_ISSUE): 201 for `baseline=67` with `full=6`, and 201 for `baseline=6` with `full=67`; VERI_MUTATION_PROBE_TIMEOUT is not read for it yet; one small parametrized case in `skills/tdd/scripts/tests/py/unit/test_build_prompt_break_timeout.py` ⟦criterion 2⟧ | 1 | 0/5 | nothing-left | skipped | 0 | 22 | 0.10 |
| The BREAK_TIMEOUT slot taken from a preflight record is never under 120: a record with `baseline=20` and `full=30` gives 120; one small case in `skills/tdd/scripts/tests/py/unit/test_build_prompt_break_timeout.py` ⟦criterion 2⟧ | 1 | 0/5 | nothing-left | skipped | 0 | 8 | 0.06 |
| The BREAK_TIMEOUT slot taken from a preflight record is never over 600: a record with `baseline=92` and `full=492` gives 600; one small case in `skills/tdd/scripts/tests/py/unit/test_build_prompt_break_timeout.py` ⟦criterion 2⟧ | 1 | 0/5 | nothing-left | skipped | 0 | 12 | 0.07 |
| The BREAK_TIMEOUT slot of a develop and of a verify prompt is the value of VERI_MUTATION_PROBE_TIMEOUT when that is set, in place of what the preflight record beside the spec file gives: 45 when it is set to 45 and the record has `baseline=67` and `full=6`; one small case, parametrized over the develop `legacy` and the verify `diff` prompt, in `skills/tdd/scripts/tests/py/unit/test_build_prompt_break_timeout.py` ⟦criterion 2⟧ | 1 | 0/5 | nothing-left | skipped | 0 | 19 | 0.11 |
| fix what verify-branch rejected: UNPINNED: a `VERI_MUTATION_PROBE_TIMEOUT` set to the empty string counts as unset, so the BREAK_TIMEOUT slot takes the preflight record's value (or 600) instead of being filled with nothing ⟦branch-repair⟧ ⟦criterion 1⟧ | 1 | 0/5 | nothing-left | skipped | 0 | 10 | 0.06 |

#### Structural pass

Stopped: nothing-structural

#### Refactor totals

| step | passes | transforms | landed nothing | stopped |
| --- | ---: | ---: | ---: | --- |
| Both prompt builders, `build-develop-prompt.sh` and `build-verify-prompt.sh`, fill a BREAK_TIMEOUT slot (written in a template or an included fragment in double braces, as the other slots are) with a number of seconds, 600 when no preflight record lies beside the spec file, so that no rendered prompt holds an unfilled one; neither a preflight record nor VERI_MUTATION_PROBE_TIMEOUT is read for it yet, each being a later step's; one small case, parametrized over the develop `legacy` and the verify `diff` prompt, rendered in-process from planted prompt files that hold the slot, never asserting the wording of a real prompt file, in the new `skills/tdd/scripts/tests/py/unit/test_build_prompt_break_timeout.py` ⟦criterion 1⟧ | 1 | 0 | 1 | nothing-left 1 |
| The BREAK_TIMEOUT slot of a develop and of a verify prompt is three times the larger of `baseline=` and `full=` in the preflight record `issue-<n>-preflight` that lies beside the spec file `issue-<n>-spec.md` the builder is given (the builders are not always given VERI_ISSUE): 201 for `baseline=67` with `full=6`, and 201 for `baseline=6` with `full=67`; VERI_MUTATION_PROBE_TIMEOUT is not read for it yet; one small parametrized case in `skills/tdd/scripts/tests/py/unit/test_build_prompt_break_timeout.py` ⟦criterion 2⟧ | 1 | 0 | 1 | nothing-left 1 |
| The BREAK_TIMEOUT slot taken from a preflight record is never under 120: a record with `baseline=20` and `full=30` gives 120; one small case in `skills/tdd/scripts/tests/py/unit/test_build_prompt_break_timeout.py` ⟦criterion 2⟧ | 1 | 0 | 1 | nothing-left 1 |
| The BREAK_TIMEOUT slot taken from a preflight record is never over 600: a record with `baseline=92` and `full=492` gives 600; one small case in `skills/tdd/scripts/tests/py/unit/test_build_prompt_break_timeout.py` ⟦criterion 2⟧ | 1 | 0 | 1 | nothing-left 1 |
| The BREAK_TIMEOUT slot of a develop and of a verify prompt is the value of VERI_MUTATION_PROBE_TIMEOUT when that is set, in place of what the preflight record beside the spec file gives: 45 when it is set to 45 and the record has `baseline=67` and `full=6`; one small case, parametrized over the develop `legacy` and the verify `diff` prompt, in `skills/tdd/scripts/tests/py/unit/test_build_prompt_break_timeout.py` ⟦criterion 2⟧ | 1 | 0 | 1 | nothing-left 1 |
| fix what verify-branch rejected: UNPINNED: a `VERI_MUTATION_PROBE_TIMEOUT` set to the empty string counts as unset, so the BREAK_TIMEOUT slot takes the preflight record's value (or 600) instead of being filled with nothing ⟦branch-repair⟧ ⟦criterion 1⟧ | 1 | 0 | 1 | nothing-left 1 |
| issue | 7 | ? | ? | nothing-left 6, nothing-structural 1 |

#### Test-command seconds, by tier

| tier | run 1 s | run 2 s | run 3 s | run 4 s | run 5 s | run 6 s | run 7 s | run 8 s | run 9 s | run 10 s | run 11 s | run 12 s | run 13 s | run 14 s | run 15 s | run 16 s | run 17 s | run 18 s | run 19 s | run 20 s | run 21 s | run 22 s | run 23 s | run 24 s | run 25 s | run 26 s | run 27 s | run 28 s | run 29 s | run 30 s | run 31 s | run 32 s | run 33 s | run 34 s | run 35 s | run 36 s | run 37 s | run 38 s | run 39 s | run 40 s | run 41 s | run 42 s | run 43 s | run 44 s |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| changed | 4 | 4 | 18 | 18 | 18 | 4 | 3 | 17 | 17 | 17 | 0 | 3 | 4 | 17 | 14 | 0 | 4 | 4 | 16 | 19 | 16 | 3 | 4 | 18 | 16 | 0 | 13 | 18 | 23 | 27 | 4 | 4 | 29 | 17 | 31 | 33 | 47 | 18 | 43 | 4 | 4 | 16 | 15 | 17 |
| fast | 73 | 74 | 0 | 74 | 74 | 69 | 68 | 0 | 73 | 71 | 0 | 73 | 85 | 0 | 73 | 74 | 0 | 72 | 73 | 74 | 98 | 82 | 75 | 72 | 73 | 79 | 74 | 73 | 79 | 69 | 70 | 0 |  |  |  |  |  |  |  |  |  |  |  |  |
| target | 3 | 3 | 3 | 3 | 3 | 3 | 4 | 3 | 4 | 3 | 3 | 4 | 3 |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |

#### Stages

| stage | runs | ok | failed | no answer | nothing | unended | wall s |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| preflight | 4 | 4 | 0 | 0 | 0 | 0 | 464 |
| baseline | 4 | 4 | 0 | 0 | 0 | 0 | 369 |
| plan | 1 | 1 | 0 | 0 | 0 | 0 | 101 |
| push | 27 | 27 | 0 | 0 | 0 | 0 | 31 |
| draft-pr | 1 | 1 | 0 | 0 | 0 | 0 | 2 |
| rebase | 11 | 2 | 0 | 3 | 6 | 0 | 16 |
| refactor-loop | 6 | 6 | 0 | 0 | 0 | 0 | 442 |
| structural | 1 | 1 | 0 | 0 | 0 | 0 | 87 |
| branch-checks | 3 | 3 | 0 | 0 | 0 | 0 | 198 |

#### Total

| run | turns | input | output | cache read | cache creation | $ |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| total | 520 | 800 | 232786 | 15139284 | 2345406 | 14.36 (estimate) |

Not counted: the CI wait after readying and `pr-finish.sh`, which run after this report is committed.

Green rejects by route: none

#### Launch cost, by role

| role | model | leaves | first-turn cache creation | first-turn cache read | first-turn input |
| --- | --- | ---: | ---: | ---: | ---: |
| grader | claude-sonnet-5-5 | 12 | 37559 | 22310 | 24 |
| developer | claude-sonnet-5-6 | 29 | 310052 | 178551 | 58 |
| verifier | claude-sonnet-5-6 | 26 | 350714 | 171932 | 52 |
| author | claude-sonnet-5-6 | 2 | 14558 | 11688 | 4 |
| developer | claude-opus-5-6 | 1 | 14804 | 0 | 2 |

Gradings: 4, PASS 2, REJECT 2, cost $0.11, efforts default
