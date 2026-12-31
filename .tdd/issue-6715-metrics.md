### 📊 Metrics — issue 6715

Wall time for the issue: 18050 s, summed over the run's launches, without the time between them.
Seconds the machine was not running inside that span: 1 s, excluded from it.
Steps done: 26 of 26 planned.
GitHub calls: 294; largest kinds: GET repos/{owner}/{repo}/issues/{n} 55, GET repos/{owner}/{repo}/issues/{n}/comments?per_page={v}&page={v} 44, GET repos/{owner}/{repo}/pulls?state={v}&per_page={v}&head={v}&page={v} 44
Outcome: the run landed — its draft PR is https://github.com/ztrange/veri/pull/6718.
Lane: ready-for-agent
Codebase health: commit=c68d5bf9539a764594dfafe5a200b33957e3a44a cores=4 unit_tests=15735 total_tests=18995 unit_seconds=111 functions=4187 functions_tested=3992 code_files=608 code_lines=61372 test_files=847 test_lines=300283 code_files_over=4 test_files_over=72 build_bytes=20211846 dependencies=10 dependencies_direct=5 full_seconds=562 full_source=ci
Rework: rejected=2.82 repairs=4.42 lost=0.00 conductor=2.39 total=20.92
Cost is every leaf of the run, and the conductor own spending.
Conductor own spending: $5.20 over 72 turns, in 1 sessions (estimate).
The Conductor own spending figure is estimated: the output tokens of a session without a result record are not yet known.
Models requested: VERI_MODEL unset, VERI_MODEL_DEVELOPER unset, VERI_MODEL_VERIFIER unset, VERI_MODEL_REVISE unset, VERI_MODEL_REVISE_GREEN unset, VERI_EFFORT_VERIFIER unset; models that answered: claude-opus-5-6, claude-sonnet-5-5, claude-sonnet-5-6.

#### By phase

| phase | attempts | PASS | REJECT | kills | wall s | API s | turns | input | output | cache read | cache creation | $ |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| contradiction | 2 | 0 | 0 | 0 | 14 | 11 | 2 | 4 | 1686 | 3108 | 2856 | 0.02 |
| legacy | 1 | 0 | 0 | 0 | 37 | 21 | 7 | 10 | 3231 | 134679 | 50240 | 0.17 |
| plan | 1 | 1 | 0 | 0 | 56 | 50 | 11 | 14 | 7575 | 327547 | 70920 | 0.29 |
| red | 32 | 13 | 1 | 0 | 1944 | 655 | 231 | 390 | 97194 | 4861776 | 940310 | 3.95 |
| green | 26 | 13 | 0 | 0 | 2532 | 504 | 182 | 308 | 71755 | 3960386 | 703734 | 2.87 |
| refactor | 17 | 2 | 1 | 0 | 955 | 328 | 94 | 164 | 45487 | 2001340 | 485924 | 2.02 |
| pin | 4 | 4 | 0 | 0 | 92 | 54 | 19 | 32 | 7804 | 295485 | 88782 | 0.33 |
| prose | 8 | 0 | 0 | 0 | 57 | 41 | 8 | 16 | 7362 | 15841 | 15163 | 0.11 |
| skill-edit | 2 | 0 | 0 | 0 | 94 | 28 | 8 | 16 | 4330 | 127607 | 41087 | 0.16 |
| trace-rows | 2 | 0 | 0 | 0 | 20 | 15 | 7 | 12 | 1954 | 67771 | 30847 | 0.10 |
| diff | 18 | 8 | 1 | 0 | 2392 | 430 | 154 | 244 | 63470 | 3014474 | 546389 | 2.43 |
| predicate | 1 | 0 | 0 | 0 | 14 | 12 | 4 | 8 | 1729 | 71043 | 18789 | 0.07 |
| cover | 1 | 0 | 0 | 0 | 34 | 15 | 7 | 14 | 2052 | 125740 | 17198 | 0.08 |
| structural | 1 | 0 | 0 | 0 | 39 | 21 | 9 | 14 | 3275 | 174952 | 26736 | 0.12 |
| transform | 1 | 1 | 0 | 0 | 83 | 10 | 5 | 10 | 1410 | 79680 | 14391 | 0.06 |
| test-quality | 1 | 0 | 0 | 0 | 84 | 81 | 13 | 8 | 12239 | 127310 | 298077 | 0.88 |
| branch | 4 | 1 | 3 | 0 | 4190 | 323 | 69 | 96 | 48376 | 1937183 | 551850 | 2.06 |

#### REJECT outcomes

| phase | REJECT | caught | flipped | overturned | unresolved | pending | untracked |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| red | 1 | 1 | 0 | 0 | 0 | 0 | 0 |
| refactor | 1 | 1 | 0 | 0 | 0 | 0 | 0 |
| diff | 1 | 1 | 0 | 0 | 0 | 0 | 0 |
| branch | 3 | 3 | 0 | 0 | 0 | 0 | 0 |

#### By model

| role | model | attempts | PASS | REJECT | kills | wall s | API s | turns | input | output | cache read | cache creation | $ |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| developer | claude-sonnet-5-6 | 53 | 0 | 0 | 0 | 3867 | 1205 | 410 | 706 | 177501 | 9493143 | 1923524 | 7.53 |
| verifier | claude-sonnet-5-6 | 51 | 43 | 6 | 0 | 8112 | 1156 | 353 | 538 | 169816 | 6578580 | 1694329 | 6.59 |
| developer | claude-opus-5-6 | 6 | 0 | 0 | 0 | 493 | 158 | 49 | 80 | 20234 | 1107643 | 226334 | 1.30 |

#### Rework and waste, by phase

| phase | rework wall s | rework $ | waste wall s | waste $ |
| --- | ---: | ---: | ---: | ---: |
| contradiction | 0 | 0.00 | 0 | 0.00 |
| legacy | 0 | 0.00 | 0 | 0.00 |
| plan | 0 | 0.00 | 0 | 0.00 |
| red | 265 | 0.65 | 0 | 0.00 |
| green | 0 | 0.00 | 0 | 0.00 |
| refactor | 609 | 0.71 | 0 | 0.00 |
| pin | 0 | 0.00 | 0 | 0.00 |
| prose | 0 | 0.00 | 0 | 0.00 |
| skill-edit | 0 | 0.00 | 0 | 0.00 |
| trace-rows | 0 | 0.00 | 0 | 0.00 |
| diff | 490 | 0.58 | 0 | 0.00 |
| predicate | 0 | 0.00 | 0 | 0.00 |
| cover | 0 | 0.00 | 0 | 0.00 |
| structural | 0 | 0.00 | 0 | 0.00 |
| transform | 0 | 0.00 | 0 | 0.00 |
| test-quality | 0 | 0.00 | 0 | 0.00 |
| branch | 0 | 0.00 | 0 | 0.00 |

#### By step

| step | attempts | PASS | REJECT | kills | retries | no-verdict | API s | turns | input | output | cache read | cache creation | $ | wall s | revise | refactor | stopped | crossed at | split | kind |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | --- | --- | --- | --- | --- | --- | --- |
| When an extra-code step passes and its leaf's report also holds a `NEEDED: <behaviour> | <why>` line for a behaviour the step does not name, `diff-step.sh` appends one red/green step for that behaviour too, marked `⟦branch-repair⟧` alone and holding `what verify-branch rejected: <behaviour>` with the ledger's marks neutralised, in the same one `plan:` commit before the tick as the named `NEEDED:` behaviours' steps, whose subject is not `plan: verify-branch repair step`, so it counts as no new repair round; the one case has a named `NEEDED:` behaviour whose own text holds a `|`, which gets its own step once and is not taken for an unnamed one, beside the unnamed one ⟦criterion 1⟧ | 10 | 4 | 0 | 0 | 0 | 0 | 188 | 58 | 104 | 27865 | 1255621 | 278287 | 1.10 | 1132 | unknown | 0/5 | nothing-left |  |  | full |
| When an extra-code step passes and a reasoned `NEEDED:` line for a behaviour the step does not name has a `|` inside that behaviour, in backticks, the red/green step `diff-step.sh` appends holds the behaviour whole, not cut at its first `|` ⟦added⟧ ⟦criterion 1⟧ | 6 | 3 | 0 | 0 | 0 | 0 | 108 | 37 | 64 | 14542 | 798870 | 161299 | 0.63 | 727 | unknown | 1/5 | nothing-structural |  |  | full |
| When an extra-code step passes and a `NEEDED:` line for a behaviour the step does not name has a `|` in backticks inside that behaviour and nothing after its real separator, `diff-step.sh` appends no step for that line: the text after the backticked `|` is not taken for a reason ⟦added⟧ ⟦criterion 1⟧ | 5 | 2 | 0 | 0 | 0 | 0 | 63 | 22 | 44 | 8865 | 459458 | 111348 | 0.41 | 540 | unknown | 0/5 | nothing-left |  |  | full |
| When an extra-code step passes and a `NEEDED:` line for a behaviour the step does not name has no reason after its `|`, `diff-step.sh` appends no step for that line ⟦passes-at-base⟧ ⟦criterion 1⟧ | 2 | 1 | 0 | 0 | 0 | 0 | 19 | 8 | 16 | 2823 | 160115 | 50112 | 0.17 | unknown | unknown | unknown | unknown |  |  | already-satisfied |
| An extra-code step whose report holds a reasoned `NEEDED:` line for a behaviour it does not name, but no line for one of the behaviours it does name, is still a verify-diff REJECT that names the unanswered behaviour: the extra line stands in for no named one ⟦passes-at-base⟧ ⟦criterion 1⟧ | 2 | 1 | 0 | 0 | 0 | 0 | 44 | 19 | 34 | 6435 | 448300 | 57861 | 0.25 | 200 | unknown | unknown | unknown |  |  | pin |
| A later REJECT whose `UNPINNED:` line names a behaviour that an extra-code step did not name but its leaf answered `NEEDED:`, the step `extra_code.repairs` wrote for it being closed in the ledger, bails `branch-rejected` at once and appends no step; test-only, no production change: the first step of this plan makes it hold, so its new case in `skills/tdd/scripts/tests/py/unit/test_verify_branch.py`, which takes the closed step's text from `extra_code.repairs`, passes when it is written ⟦criterion 1⟧ | 2 | 1 | 0 | 0 | 0 | 0 | 41 | 12 | 20 | 6534 | 241704 | 63497 | 0.25 | 197 | unknown | unknown | unknown |  |  | pin |
| In a run whose ledger has `## Extra code this run removed`, `build-develop-prompt.sh` lists the behaviours of that section, without their reasons, in the prompt of an extra-code step, `diff` and `revise diff` alike, after the whole `_develop-diff-extra-code.md` fragment; the ledger is the `issue-<n>.md` beside the `issue-<n>-spec.md` the prompt is built from, so no caller changes; one case over both phases, with a bullet whose behaviour itself holds a `|` (the ledger's closed extra-code step names it) listed whole and no part of any reason in the prompt ⟦criterion 2⟧ | 8 | 3 | 1 | 0 | 0 | 0 | 284 | 84 | 132 | 39889 | 2151504 | 280820 | 1.47 | 1479 | 1/2 | 1/5 | structural-owed |  |  | full |
| `build-develop-prompt.sh` lists no removed behaviour in the prompt of an extra-code step whose ledger has no `## Extra code this run removed` section, one with a closed extra-code step whose behaviours were all `NEEDED:` included, nor, in a run whose ledger has the section, in the prompt of any step that is not an extra-code step: one parametrized case, each prompt the same as with no ledger there ⟦passes-at-base⟧ ⟦criterion 2⟧ | 5 | 2 | 0 | 0 | 0 | 0 | 128 | 33 | 60 | 18762 | 793082 | 168555 | 0.69 | 470 | unknown | 0/5 | nothing-left |  |  | full |
| In a run whose ledger has `## Extra code this run removed`, `build-verify-prompt.sh diff` lists the behaviours of that section in the prompt of an extra-code step, after the whole `_verify-diff-extra-code.md` fragment, and no part of any reason, since the verifier is blind; the ledger is found beside the spec file as for the developer's prompt, and the case has a bullet whose behaviour itself holds a `|` (the ledger's closed extra-code step names it), listed whole ⟦criterion 2⟧ | 7 | 2 | 1 | 0 | 0 | 0 | 152 | 52 | 80 | 21046 | 989887 | 225722 | 1.02 | 794 | 1/2 | 0/5 | nothing-left |  |  | full |
| `build-verify-prompt.sh diff` lists no removed behaviour in the prompt of an extra-code step whose ledger has no `## Extra code this run removed` section, one with a closed extra-code step whose behaviours were all `NEEDED:` included, nor, in a run whose ledger has the section, in the prompt of any step that is not an extra-code step: one parametrized case, each prompt the same as with no ledger there ⟦passes-at-base⟧ ⟦criterion 2⟧ | 2 | 1 | 0 | 0 | 0 | 0 | 44 | 17 | 26 | 6613 | 329040 | 53373 | 0.23 | 165 | unknown | unknown | unknown |  |  | pin |
| When the run has removed no behaviour (no ledger beside the spec, or one with no `## Extra code this run removed` section), the developer's prompt (`diff` and `revise diff`) and the verifier's `diff` prompt of an extra-code step hold no sentence introducing a list of removed behaviours either: nothing at all is added after the `_develop-diff-extra-code.md` or `_verify-diff-extra-code.md` fragment, where today an introducing line stands with an empty list under it; the case compares with the text the prompt has without the listing, not with another render that holds the same line ⟦added⟧ ⟦criterion 2⟧ | 5 | 2 | 0 | 0 | 0 | 0 | 91 | 33 | 54 | 13443 | 615903 | 134213 | 0.53 | 606 | unknown | 0/5 | nothing-left |  |  | full |
| `skills/tdd/SCRIPTS.md` (the entries of `diff-step.sh`, `build-develop-prompt.sh` and `build-verify-prompt.sh`), `skills/tdd/scripts/veri/README.md` (the same modules and `extra_code`) and the **Extra-code step** entry of `CONTEXT.md` state the extra `NEEDED:` line for a behaviour the step does not name, the red/green step it becomes, and the list of already removed behaviours, without their reasons, in the developer's and the verifier's prompt of an extra-code step; no sentence of them still says that only a behaviour the step names gets such a step ⟦diff-checked⟧ ⟦criterion 3⟧ | 7 | 2 | 0 | 0 | 0 | 0 | 211 | 64 | 86 | 32555 | 1127303 | 481612 | 1.64 | 346 | unknown | unknown | unknown |  |  | full |
| delete the redundant cases skills/tdd/scripts/tests/py/unit/test_verify_branch.py::test_5343_a_reject_whose_reason_holds_two_unpinned_lines_appends_branch_repair_steps_naming_each_behaviour, covered by kept skills/tdd/scripts/tests/py/unit/test_verify_branch.py::test_5343_the_branch_repair_steps_of_two_unpinned_lines_land_in_one_plan_verify_branch_repair_step_commit: uses the same reason and ledger, asserts both behaviours are named and also checks the commit; delete only those cases, no production code ⟦redundant-case⟧ ⟦diff-checked⟧ ⟦added⟧ ⟦criterion 3⟧ | 2 | 1 | 0 | 0 | 0 | 0 | 28 | 15 | 26 | 4160 | 350605 | 60129 | 0.23 | 274 | n/a | n/a | n/a |  |  | full |
| fix the weak-assertion case skills/tdd/scripts/tests/py/unit/test_build_develop_prompt_diff_test_quality.py::test_6715_the_extra_code_prompt_lists_the_ledgers_removed_behaviours_without_their_reasons: no named behaviour is missing from the removed section, so a bug that lists a `NEEDED:` behaviour of an extra-code step as removed would pass; edit only that case, no production code ⟦test-quality⟧ ⟦diff-checked⟧ ⟦added⟧ ⟦criterion 3⟧ | 2 | 1 | 0 | 0 | 0 | 0 | 31 | 12 | 24 | 4479 | 219120 | 35006 | 0.15 | 218 | n/a | n/a | n/a |  |  | full |
| fix the weak-assertion case skills/tdd/scripts/tests/py/unit/test_build_verify_prompt.py::test_6715_the_extra_code_verify_prompt_lists_the_ledgers_removed_behaviours_without_their_reasons: every behaviour named in the ledger beside the spec is in its removed section, so a bug that tells the verifier a kept `NEEDED:` behaviour was removed would pass; edit only that case, no production code ⟦test-quality⟧ ⟦diff-checked⟧ ⟦added⟧ ⟦criterion 3⟧ | 2 | 1 | 0 | 0 | 0 | 0 | 32 | 14 | 26 | 4344 | 247475 | 36841 | 0.16 | 277 | n/a | n/a | n/a |  |  | full |
| fix the implementation-coupled case skills/tdd/scripts/tests/py/unit/test_build_develop_prompt_diff_test_quality.py::test_6715_an_extra_code_prompt_with_no_removed_behaviour_has_nothing_added_after_its_fragment: it stubs `extra_code.removed_listing` and takes its expected prompts from the builders under test, so text added outside that helper appears on both sides and passes; edit only that case, no production code ⟦test-quality⟧ ⟦diff-checked⟧ ⟦added⟧ ⟦criterion 3⟧ | 2 | 1 | 0 | 0 | 0 | 0 | 70 | 24 | 38 | 10903 | 565050 | 64611 | 0.33 | 328 | n/a | n/a | n/a |  |  | full |
| delete the extra code of what verify-branch rejected: UNPINNED: the developer's and verifier's prompts of an extra-code step list a removed behaviour that is the last (or only) one an earlier extra-code step names ⟦diff-checked⟧ ⟦branch-repair⟧ ⟦criterion 3⟧ | 2 | 1 | 0 | 0 | 0 | 0 | 52 | 14 | 26 | 7905 | 294427 | 54037 | 0.24 | 407 | n/a | n/a | n/a |  |  | full |
| fix what verify-branch rejected: UNPINNED: the developer's and verifier's prompts of an extra-code step list a removed behaviour that is the last (or only) one an earlier extra-code step names ⟦branch-repair⟧ ⟦criterion 3⟧ | 5 | 2 | 0 | 0 | 0 | 0 | 82 | 35 | 56 | 12549 | 596218 | 113572 | 0.47 | 583 | unknown | 0/5 | nothing-left |  |  | full |
| delete the extra code of what verify-branch rejected: UNPINNED: when a passed extra-code step's report holds two or more reasoned `NEEDED:` lines for behaviours the step does not name, each gets its own repair step ⟦diff-checked⟧ ⟦branch-repair⟧ ⟦criterion 3⟧ | 4 | 1 | 1 | 0 | 0 | 0 | 80 | 27 | 42 | 10784 | 424202 | 119943 | 0.58 | 552 | 1/2 | unknown | unknown |  |  | full |
| fix what verify-branch rejected: UNPINNED: when a passed extra-code step's report holds two or more reasoned `NEEDED:` lines for behaviours the step does not name, each gets its own repair step ⟦branch-repair⟧ ⟦criterion 3⟧ | 5 | 2 | 0 | 0 | 0 | 0 | 68 | 29 | 50 | 9925 | 556147 | 131878 | 0.48 | 580 | unknown | 0/5 | nothing-left |  |  | full |
| delete the extra code of what verify-branch rejected: UNPINNED: the list of removed behaviours in both prompts is introduced by the line `Behaviours this run has already removed:`; UNPINNED: each removed behaviour is listed in both prompts as its own `- ` line; UNPINNED: only the ledger's `## Extra code this run removed` section says which behaviours are removed, not a matching line elsewhere in the ledger ⟦diff-checked⟧ ⟦branch-repair⟧ ⟦criterion 3⟧ | 2 | 1 | 0 | 0 | 0 | 0 | 65 | 22 | 30 | 9045 | 365017 | 69401 | 0.30 | 322 | n/a | n/a | n/a |  |  | full |
| fix what verify-branch rejected: UNPINNED: the list of removed behaviours in both prompts is introduced by the line `Behaviours this run has already removed:` ⟦branch-repair⟧ ⟦criterion 3⟧ | 5 | 2 | 0 | 0 | 0 | 0 | 76 | 31 | 52 | 11078 | 572480 | 129884 | 0.49 | 586 | unknown | 0/5 | nothing-left |  |  | full |
| fix what verify-branch rejected: UNPINNED: each removed behaviour is listed in both prompts as its own `- ` line ⟦branch-repair⟧ ⟦criterion 3⟧ | 5 | 2 | 0 | 0 | 0 | 0 | 73 | 26 | 50 | 9970 | 563666 | 128600 | 0.48 | 532 | unknown | 0/5 | nothing-left |  |  | full |
| fix what verify-branch rejected: UNPINNED: only the ledger's `## Extra code this run removed` section says which behaviours are removed, not a matching line elsewhere in the ledger ⟦branch-repair⟧ ⟦criterion 3⟧ | 5 | 2 | 0 | 0 | 0 | 0 | 80 | 30 | 52 | 11901 | 586992 | 129729 | 0.50 | 523 | unknown | 0/5 | nothing-left |  |  | full |

The figure comparable across runs is turns, the same measurement on any model; dollars are not comparable, the same measurement only at the same VERI_MODEL, VERI_MODEL_DEVELOPER, VERI_MODEL_VERIFIER, VERI_MODEL_REVISE and VERI_MODEL_REVISE_GREEN.

#### By refactor pass

| step | pass | refactor | stopped | verdict | revise | wall s | $ |
| --- | ---: | ---: | --- | --- | ---: | ---: | ---: |
| When an extra-code step passes and its leaf's report also holds a `NEEDED: <behaviour> | <why>` line for a behaviour the step does not name, `diff-step.sh` appends one red/green step for that behaviour too, marked `⟦branch-repair⟧` alone and holding `what verify-branch rejected: <behaviour>` with the ledger's marks neutralised, in the same one `plan:` commit before the tick as the named `NEEDED:` behaviours' steps, whose subject is not `plan: verify-branch repair step`, so it counts as no new repair round; the one case has a named `NEEDED:` behaviour whose own text holds a `|`, which gets its own step once and is not taken for an unnamed one, beside the unnamed one ⟦criterion 1⟧ | 2 | 0/5 | nothing-left | skipped | 0 | 44 | 0.24 |
| When an extra-code step passes and a reasoned `NEEDED:` line for a behaviour the step does not name has a `|` inside that behaviour, in backticks, the red/green step `diff-step.sh` appends holds the behaviour whole, not cut at its first `|` ⟦added⟧ ⟦criterion 1⟧ | 1 | 1/5 | nothing-structural | PASS | 0 | 162 | 0.25 |
| When an extra-code step passes and a `NEEDED:` line for a behaviour the step does not name has a `|` in backticks inside that behaviour and nothing after its real separator, `diff-step.sh` appends no step for that line: the text after the backticked `|` is not taken for a reason ⟦added⟧ ⟦criterion 1⟧ | 1 | 0/5 | nothing-left | skipped | 0 | 16 | 0.07 |
| In a run whose ledger has `## Extra code this run removed`, `build-develop-prompt.sh` lists the behaviours of that section, without their reasons, in the prompt of an extra-code step, `diff` and `revise diff` alike, after the whole `_develop-diff-extra-code.md` fragment; the ledger is the `issue-<n>.md` beside the `issue-<n>-spec.md` the prompt is built from, so no caller changes; one case over both phases, with a bullet whose behaviour itself holds a `|` (the ledger's closed extra-code step names it) listed whole and no part of any reason in the prompt ⟦criterion 2⟧ | 1 | 1/5 | structural-owed | PASS | 1 | 609 | 0.71 |
| `build-develop-prompt.sh` lists no removed behaviour in the prompt of an extra-code step whose ledger has no `## Extra code this run removed` section, one with a closed extra-code step whose behaviours were all `NEEDED:` included, nor, in a run whose ledger has the section, in the prompt of any step that is not an extra-code step: one parametrized case, each prompt the same as with no ledger there ⟦passes-at-base⟧ ⟦criterion 2⟧ | 1 | 0/5 | nothing-left | skipped | 0 | 20 | 0.13 |
| In a run whose ledger has `## Extra code this run removed`, `build-verify-prompt.sh diff` lists the behaviours of that section in the prompt of an extra-code step, after the whole `_verify-diff-extra-code.md` fragment, and no part of any reason, since the verifier is blind; the ledger is found beside the spec file as for the developer's prompt, and the case has a bullet whose behaviour itself holds a `|` (the ledger's closed extra-code step names it), listed whole ⟦criterion 2⟧ | 1 | 0/5 | nothing-left | skipped | 0 | 17 | 0.13 |
| When the run has removed no behaviour (no ledger beside the spec, or one with no `## Extra code this run removed` section), the developer's prompt (`diff` and `revise diff`) and the verifier's `diff` prompt of an extra-code step hold no sentence introducing a list of removed behaviours either: nothing at all is added after the `_develop-diff-extra-code.md` or `_verify-diff-extra-code.md` fragment, where today an introducing line stands with an empty list under it; the case compares with the text the prompt has without the listing, not with another render that holds the same line ⟦added⟧ ⟦criterion 2⟧ | 1 | 0/5 | nothing-left | skipped | 0 | 13 | 0.09 |
| fix what verify-branch rejected: UNPINNED: the developer's and verifier's prompts of an extra-code step list a removed behaviour that is the last (or only) one an earlier extra-code step names ⟦branch-repair⟧ ⟦criterion 3⟧ | 1 | 0/5 | nothing-left | skipped | 0 | 13 | 0.08 |
| fix what verify-branch rejected: UNPINNED: when a passed extra-code step's report holds two or more reasoned `NEEDED:` lines for behaviours the step does not name, each gets its own repair step ⟦branch-repair⟧ ⟦criterion 3⟧ | 1 | 0/5 | nothing-left | skipped | 0 | 23 | 0.11 |
| fix what verify-branch rejected: UNPINNED: the list of removed behaviours in both prompts is introduced by the line `Behaviours this run has already removed:` ⟦branch-repair⟧ ⟦criterion 3⟧ | 1 | 0/5 | nothing-left | skipped | 0 | 11 | 0.07 |
| fix what verify-branch rejected: UNPINNED: each removed behaviour is listed in both prompts as its own `- ` line ⟦branch-repair⟧ ⟦criterion 3⟧ | 1 | 0/5 | nothing-left | skipped | 0 | 12 | 0.08 |
| fix what verify-branch rejected: UNPINNED: only the ledger's `## Extra code this run removed` section says which behaviours are removed, not a matching line elsewhere in the ledger ⟦branch-repair⟧ ⟦criterion 3⟧ | 1 | 0/5 | nothing-left | skipped | 0 | 15 | 0.08 |

#### Structural pass

Stopped: nothing-structural

#### Refactor totals

| step | passes | transforms | landed nothing | stopped |
| --- | ---: | ---: | ---: | --- |
| When an extra-code step passes and its leaf's report also holds a `NEEDED: <behaviour> | <why>` line for a behaviour the step does not name, `diff-step.sh` appends one red/green step for that behaviour too, marked `⟦branch-repair⟧` alone and holding `what verify-branch rejected: <behaviour>` with the ledger's marks neutralised, in the same one `plan:` commit before the tick as the named `NEEDED:` behaviours' steps, whose subject is not `plan: verify-branch repair step`, so it counts as no new repair round; the one case has a named `NEEDED:` behaviour whose own text holds a `|`, which gets its own step once and is not taken for an unnamed one, beside the unnamed one ⟦criterion 1⟧ | 1 | 0 | 1 | nothing-left 1 |
| When an extra-code step passes and a reasoned `NEEDED:` line for a behaviour the step does not name has a `|` inside that behaviour, in backticks, the red/green step `diff-step.sh` appends holds the behaviour whole, not cut at its first `|` ⟦added⟧ ⟦criterion 1⟧ | 1 | 1 | 0 | nothing-structural 1 |
| When an extra-code step passes and a `NEEDED:` line for a behaviour the step does not name has a `|` in backticks inside that behaviour and nothing after its real separator, `diff-step.sh` appends no step for that line: the text after the backticked `|` is not taken for a reason ⟦added⟧ ⟦criterion 1⟧ | 1 | 0 | 1 | nothing-left 1 |
| In a run whose ledger has `## Extra code this run removed`, `build-develop-prompt.sh` lists the behaviours of that section, without their reasons, in the prompt of an extra-code step, `diff` and `revise diff` alike, after the whole `_develop-diff-extra-code.md` fragment; the ledger is the `issue-<n>.md` beside the `issue-<n>-spec.md` the prompt is built from, so no caller changes; one case over both phases, with a bullet whose behaviour itself holds a `|` (the ledger's closed extra-code step names it) listed whole and no part of any reason in the prompt ⟦criterion 2⟧ | 1 | 1 | 0 | structural-owed 1 |
| `build-develop-prompt.sh` lists no removed behaviour in the prompt of an extra-code step whose ledger has no `## Extra code this run removed` section, one with a closed extra-code step whose behaviours were all `NEEDED:` included, nor, in a run whose ledger has the section, in the prompt of any step that is not an extra-code step: one parametrized case, each prompt the same as with no ledger there ⟦passes-at-base⟧ ⟦criterion 2⟧ | 1 | 0 | 1 | nothing-left 1 |
| In a run whose ledger has `## Extra code this run removed`, `build-verify-prompt.sh diff` lists the behaviours of that section in the prompt of an extra-code step, after the whole `_verify-diff-extra-code.md` fragment, and no part of any reason, since the verifier is blind; the ledger is found beside the spec file as for the developer's prompt, and the case has a bullet whose behaviour itself holds a `|` (the ledger's closed extra-code step names it), listed whole ⟦criterion 2⟧ | 1 | 0 | 1 | nothing-left 1 |
| When the run has removed no behaviour (no ledger beside the spec, or one with no `## Extra code this run removed` section), the developer's prompt (`diff` and `revise diff`) and the verifier's `diff` prompt of an extra-code step hold no sentence introducing a list of removed behaviours either: nothing at all is added after the `_develop-diff-extra-code.md` or `_verify-diff-extra-code.md` fragment, where today an introducing line stands with an empty list under it; the case compares with the text the prompt has without the listing, not with another render that holds the same line ⟦added⟧ ⟦criterion 2⟧ | 1 | 0 | 1 | nothing-left 1 |
| fix what verify-branch rejected: UNPINNED: the developer's and verifier's prompts of an extra-code step list a removed behaviour that is the last (or only) one an earlier extra-code step names ⟦branch-repair⟧ ⟦criterion 3⟧ | 1 | 0 | 1 | nothing-left 1 |
| fix what verify-branch rejected: UNPINNED: when a passed extra-code step's report holds two or more reasoned `NEEDED:` lines for behaviours the step does not name, each gets its own repair step ⟦branch-repair⟧ ⟦criterion 3⟧ | 1 | 0 | 1 | nothing-left 1 |
| fix what verify-branch rejected: UNPINNED: the list of removed behaviours in both prompts is introduced by the line `Behaviours this run has already removed:` ⟦branch-repair⟧ ⟦criterion 3⟧ | 1 | 0 | 1 | nothing-left 1 |
| fix what verify-branch rejected: UNPINNED: each removed behaviour is listed in both prompts as its own `- ` line ⟦branch-repair⟧ ⟦criterion 3⟧ | 1 | 0 | 1 | nothing-left 1 |
| fix what verify-branch rejected: UNPINNED: only the ledger's `## Extra code this run removed` section says which behaviours are removed, not a matching line elsewhere in the ledger ⟦branch-repair⟧ ⟦criterion 3⟧ | 1 | 0 | 1 | nothing-left 1 |
| issue | 13 | ? | ? | nothing-left 10, nothing-structural 2, structural-owed 1 |

#### Test-command seconds, by tier

| tier | run 1 s | run 2 s | run 3 s | run 4 s | run 5 s | run 6 s | run 7 s | run 8 s | run 9 s | run 10 s | run 11 s | run 12 s | run 13 s | run 14 s | run 15 s | run 16 s | run 17 s | run 18 s | run 19 s | run 20 s | run 21 s | run 22 s | run 23 s | run 24 s | run 25 s | run 26 s | run 27 s | run 28 s | run 29 s | run 30 s | run 31 s | run 32 s | run 33 s | run 34 s | run 35 s | run 36 s | run 37 s | run 38 s | run 39 s | run 40 s | run 41 s | run 42 s | run 43 s | run 44 s | run 45 s | run 46 s | run 47 s | run 48 s | run 49 s | run 50 s | run 51 s | run 52 s | run 53 s | run 54 s | run 55 s | run 56 s | run 57 s | run 58 s | run 59 s | run 60 s | run 61 s | run 62 s | run 63 s | run 64 s | run 65 s | run 66 s | run 67 s | run 68 s | run 69 s | run 70 s | run 71 s | run 72 s | run 73 s | run 74 s | run 75 s | run 76 s | run 77 s | run 78 s | run 79 s | run 80 s | run 81 s | run 82 s | run 83 s | run 84 s | run 85 s | run 86 s | run 87 s | run 88 s | run 89 s | run 90 s | run 91 s | run 92 s | run 93 s | run 94 s | run 95 s | run 96 s | run 97 s | run 98 s | run 99 s | run 100 s |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| changed | 10 | 11 | 11 | 37 | 112 | 37 | 11 | 11 | 42 | 41 | 10 | 12 | 39 | 107 | 39 | 37 | 11 | 11 | 11 | 43 | 116 | 0 | 3 | 14 | 16 | 15 | 14 | 42 | 42 | 115 | 40 | 54 | 44 | 15 | 41 | 11 | 10 | 19 | 21 | 0 | 11 | 8 | 13 | 12 | 38 | 38 | 103 | 0 | 8 | 10 | 10 | 11 | 39 | 107 | 42 | 29 | 66 | 16 | 14 | 13 | 11 | 64 | 13 | 11 | 11 | 64 | 10 | 64 | 104 | 36 | 11 | 10 | 40 | 100 | 41 | 67 | 37 | 61 | 10 | 11 | 42 | 108 | 38 | 36 | 66 | 12 | 11 | 42 | 104 | 43 | 11 | 10 | 44 | 99 | 0 | 11 | 10 | 37 | 99 | 0 |
| fast | 50 | 83 | 0 | 54 | 57 | 54 | 65 | 0 | 53 | 54 | 72 | 0 | 57 | 56 | 76 | 0 | 59 | 59 | 62 | 54 | 65 | 0 | 55 | 54 | 65 | 0 | 54 | 66 | 0 | 65 | 62 | 55 | 59 | 58 | 57 | 54 | 56 | 59 | 56 | 60 | 55 | 53 | 54 | 63 | 0 | 56 | 57 | 55 | 56 | 54 | 67 | 0 | 53 | 53 | 54 | 65 | 0 | 53 | 65 | 0 | 50 | 60 | 0 |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |
| target | 3 | 3 | 3 | 3 | 3 | 3 | 3 | 3 | 3 | 3 | 2 | 2 | 2 | 3 | 3 | 3 | 3 | 2 | 3 |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |

#### Stages

| stage | runs | ok | failed | no answer | nothing | unended | wall s |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| preflight | 1 | 1 | 0 | 0 | 0 | 0 | 106 |
| baseline | 1 | 1 | 0 | 0 | 0 | 0 | 66 |
| plan | 1 | 1 | 0 | 0 | 0 | 0 | 80 |
| push | 43 | 43 | 0 | 0 | 0 | 0 | 92 |
| draft-pr | 1 | 1 | 0 | 0 | 0 | 0 | 2 |
| refactor-loop | 12 | 12 | 0 | 0 | 0 | 0 | 1769 |
| rebase | 15 | 3 | 1 | 8 | 3 | 0 | 46 |
| structural | 1 | 1 | 0 | 0 | 0 | 0 | 203 |
| branch-checks | 6 | 6 | 0 | 0 | 0 | 0 | 456 |

#### Total

| run | turns | input | output | cache read | cache creation | $ |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| total | 830 | 1360 | 380929 | 17325922 | 3903293 | 20.92 (estimate) |

Not counted: the CI wait after readying and `pr-finish.sh`, which run after this report is committed.

Green rejects by route: none

#### Launch cost, by role

| role | model | leaves | first-turn cache creation | first-turn cache read | first-turn input |
| --- | --- | ---: | ---: | ---: | ---: |
| grader | claude-sonnet-5-5 | 10 | 18019 | 18949 | 20 |
| developer | claude-sonnet-5-6 | 56 | 653877 | 363715 | 112 |
| verifier | claude-sonnet-5-6 | 51 | 570862 | 350536 | 102 |
| developer | claude-opus-5-6 | 3 | 51465 | 0 | 6 |
| author | claude-sonnet-5-6 | 2 | 10319 | 13226 | 4 |

Gradings: 4, PASS 2, REJECT 2, cost $0.07, efforts default
