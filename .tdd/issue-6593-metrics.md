### 📊 Metrics — issue 6593

Wall time for the issue: 8026 s, summed over the run's launches, without the time between them.
Seconds the machine was not running inside that span: 1 s, excluded from it.
Steps done: 15 of 15 planned.
GitHub calls: 253; largest kinds: GET repos/{owner}/{repo}/issues/{n} 48, GET repos/{owner}/{repo}/issues/{n}/comments?per_page={v}&page={v} 25, GET repos/{owner}/{repo}/pulls?state={v}&per_page={v}&head={v}&page={v} 22
Outcome: the run landed — its draft PR is https://github.com/ztrange/veri/pull/6595.
Lane: ready-for-agent
Cost is every leaf of the run, and the conductor own spending.
Conductor own spending: $9.87 over 113 turns, in 4 sessions, on opus (estimate).
The Conductor own spending figure is estimated: the output tokens of a session without a result record are not yet known.
Conductor context: first turn 22125 tokens, largest 154952 tokens
Conductor context: first turn 22125 tokens, largest 153781 tokens
Conductor context: first turn 22125 tokens, largest 147885 tokens
Conductor context: first turn 22125 tokens, largest 134226 tokens
The per-turn dollars are estimated: each turn's non-output usage priced, plus a share of the result record's remaining cost.

#### Conductor per turn

| turn | dollars | context |
| --- | ---: | ---: |
| 1 | $0.23 | 22125 |
| 2 | $-0.12 | 26651 |
| 3 | $-0.16 | 29879 |
| 4 | $0.24 | 46264 |
| 5 | $-0.04 | 52361 |
| 6 | $0.26 | 68444 |
| 7 | $0.68 | 97334 |
| 8 | $0.00 | 102214 |
| 9 | $0.02 | 107607 |
| 10 | $0.35 | 123979 |
| 11 | $0.12 | 131596 |
| 12 | $0.07 | 136923 |
| 13 | $0.04 | 141465 |
| 14 | $-0.03 | 142999 |
| 15 | $0.16 | 151252 |
| 16 | $0.01 | 153711 |
| 17 | $-0.03 | 154952 |
| 18 | $-0.18 | 22125 |
| 19 | $-0.03 | 27185 |
| 20 | $-0.07 | 30800 |
| 21 | $0.36 | 48243 |
| 22 | $0.14 | 57740 |
| 23 | $-0.08 | 59500 |
| 24 | $-0.04 | 62053 |
| 25 | $-0.04 | 64751 |
| 26 | $-0.09 | 65843 |
| 27 | $-0.09 | 66783 |
| 28 | $-0.09 | 67632 |
| 29 | $-0.07 | 69104 |
| 30 | $0.12 | 76793 |
| 31 | $0.07 | 82310 |
| 32 | $0.12 | 89244 |
| 33 | $-0.05 | 90411 |
| 34 | $1.02 | 126995 |
| 35 | $0.15 | 133000 |
| 36 | $0.09 | 136484 |
| 37 | $0.02 | 137192 |
| 38 | $0.15 | 142808 |
| 39 | $0.19 | 149038 |
| 40 | $0.12 | 152848 |
| 41 | $0.05 | 153781 |
| 42 | $-0.22 | 22125 |
| 43 | $-0.04 | 28286 |
| 44 | $-0.02 | 34622 |
| 45 | $0.05 | 43246 |
| 46 | $0.58 | 68865 |
| 47 | $-0.10 | 70648 |
| 48 | $-0.07 | 73128 |
| 49 | $0.28 | 87460 |
| 50 | $0.00 | 91440 |
| 51 | $0.16 | 100941 |
| 52 | $0.42 | 118284 |
| 53 | $-0.01 | 120416 |
| 54 | $0.04 | 124270 |
| 55 | $0.15 | 131743 |
| 56 | $0.18 | 139720 |
| 57 | $0.08 | 143883 |
| 58 | $0.04 | 146552 |
| 59 | $0.01 | 147885 |
| 60 | $0.03 | 22125 |
| 61 | $0.11 | 24838 |
| 62 | $0.51 | 40535 |
| 63 | $0.17 | 44149 |
| 64 | $0.30 | 51849 |
| 65 | $0.11 | 53071 |
| 66 | $0.30 | 60519 |
| 67 | $0.27 | 66509 |
| 68 | $0.48 | 79257 |
| 69 | $0.63 | 96293 |
| 70 | $0.81 | 118526 |
| 71 | $0.28 | 121976 |
| 72 | $0.26 | 124672 |
| 73 | $0.47 | 134226 |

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
| between | 59 | 7.35 |
| plan | 3 | 0.90 |
| refactor-loop | 7 | 0.74 |
| untimed | 40 | 0.00 |
| verify-branch | 4 | 0.89 |

Models requested: VERI_MODEL unset, VERI_MODEL_DEVELOPER unset, VERI_MODEL_VERIFIER unset, VERI_MODEL_REVISE unset, VERI_MODEL_REVISE_GREEN unset, VERI_EFFORT_VERIFIER unset; models that answered: claude-opus-5-6, claude-sonnet-5-6.

#### By phase

| phase | attempts | PASS | REJECT | kills | wall s | API s | turns | input | output | cache read | cache creation | $ |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| legacy | 1 | 0 | 0 | 0 | 75 | 19 | 6 | 10 | 2402 | 75106 | 27020 | 0.10 |
| plan | 3 | 3 | 0 | 0 | 116 | 95 | 20 | 30 | 13420 | 639016 | 197272 | 0.69 |
| red | 17 | 6 | 0 | 0 | 941 | 370 | 137 | 238 | 55915 | 3020009 | 482220 | 2.07 |
| green | 12 | 6 | 0 | 0 | 631 | 177 | 71 | 126 | 24341 | 1235665 | 246872 | 0.98 |
| refactor | 7 | 1 | 0 | 0 | 181 | 109 | 33 | 54 | 15210 | 519567 | 204748 | 0.72 |
| cover | 1 | 0 | 0 | 0 | 41 | 27 | 13 | 22 | 3872 | 237223 | 26093 | 0.13 |
| structural | 1 | 0 | 0 | 0 | 34 | 20 | 8 | 14 | 3035 | 147160 | 21344 | 0.10 |
| pin | 5 | 5 | 0 | 0 | 92 | 53 | 23 | 44 | 7864 | 425083 | 113025 | 0.40 |
| diff | 8 | 4 | 0 | 0 | 802 | 153 | 52 | 86 | 22131 | 899144 | 201479 | 0.82 |
| test-quality | 1 | 0 | 0 | 0 | 65 | 63 | 9 | 8 | 9695 | 147360 | 109543 | 0.39 |
| branch | 2 | 1 | 1 | 0 | 1728 | 99 | 22 | 32 | 15455 | 424471 | 220686 | 0.75 |

#### REJECT outcomes

| phase | REJECT | caught | flipped | overturned | unresolved | pending | untracked |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| branch | 1 | 1 | 0 | 0 | 0 | 0 | 0 |

#### By model

| role | model | attempts | PASS | REJECT | kills | wall s | API s | turns | input | output | cache read | cache creation | $ |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| developer | claude-sonnet-5-6 | 31 | 0 | 0 | 0 | 1687 | 705 | 239 | 412 | 103267 | 5052333 | 998750 | 4.04 |
| verifier | claude-sonnet-5-6 | 27 | 26 | 1 | 0 | 3019 | 480 | 155 | 252 | 70073 | 2717471 | 851552 | 3.10 |

#### Rework and waste, by phase

| phase | rework wall s | rework $ | waste wall s | waste $ |
| --- | ---: | ---: | ---: | ---: |
| legacy | 0 | 0.00 | 0 | 0.00 |
| plan | 0 | 0.00 | 0 | 0.00 |
| red | 0 | 0.00 | 0 | 0.00 |
| green | 0 | 0.00 | 0 | 0.00 |
| refactor | 0 | 0.00 | 0 | 0.00 |
| cover | 0 | 0.00 | 0 | 0.00 |
| structural | 0 | 0.00 | 0 | 0.00 |
| pin | 0 | 0.00 | 0 | 0.00 |
| diff | 0 | 0.00 | 590 | 0.58 |
| test-quality | 0 | 0.00 | 0 | 0.00 |
| branch | 0 | 0.00 | 0 | 0.00 |

#### By step

| step | attempts | PASS | REJECT | kills | retries | no-verdict | API s | turns | input | output | cache read | cache creation | $ | wall s | revise | refactor | stopped | crossed at | split | kind |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | --- | --- | --- | --- | --- | --- | --- |
| On a PASS, a gap whose file and symbol are named by no open `legacy` issue but the run's own issue `<n>` is listed in the issue the run files, not recorded as held by `#<n>` (a unit case in `tests/py/unit/test_verify_branch.py`, with a faked open `legacy` issue numbered `<n>`) ⟦criterion 1⟧ | 8 | 3 | 0 | 0 | 0 | 0 | 153 | 59 | 100 | 21643 | 1140393 | 199328 | 0.83 | 630 | unknown | 1/5 | nothing-left |  |  | full |
| On a PASS, a gap whose file or symbol is empty (`a.py | | module-level code`, ` | mesh | an empty train raises`) is never held by another open `legacy` issue that names its other part, and is listed whole in the issue the run files (one parametrized unit case in `tests/py/unit/test_verify_branch.py`) ⟦criterion 2⟧ | 5 | 2 | 0 | 0 | 0 | 0 | 100 | 35 | 54 | 13167 | 632739 | 122100 | 0.50 | 437 | unknown | 0/5 | nothing-left |  |  | full |
| In the `branch` phase `parse_verdict.branch_verdict` reads a numbered `MOVED_GAP:` or `UNPINNED:` line (`1. MOVED_GAP: …`, `2) UNPINNED: …`) as it reads the plain line, so one written before the verdict line is kept in the reason (one parametrized unit case in `tests/py/unit/test_parse_verdict.py`) ⟦criterion 4⟧ | 5 | 2 | 0 | 0 | 0 | 0 | 62 | 29 | 50 | 8942 | 459150 | 92924 | 0.37 | 379 | unknown | 0/5 | nothing-left |  |  | full |
| On a REJECT, `verify_branch.py` reads a numbered or bulleted `UNPINNED:` line as the plain line is read: it appends the same repair step the plain line appends, with no number or bullet in the step's text (one parametrized unit case in `tests/py/unit/test_verify_branch.py`) ⟦criterion 4⟧ | 5 | 2 | 0 | 0 | 0 | 0 | 87 | 31 | 58 | 12853 | 635928 | 130798 | 0.52 | 418 | unknown | 0/5 | nothing-left |  |  | full |
| On a PASS, `verify_branch.py` records a numbered or bulleted `MOVED_GAP:` line as the plain line, with no number or bullet, so the gap shows with one `- ` bullet in the pull request body section `pr_body.moved_section` makes from the gaps file (one parametrized unit case in `tests/py/unit/test_verify_branch.py`) ⟦criterion 4⟧ | 5 | 2 | 0 | 0 | 0 | 0 | 90 | 34 | 56 | 13285 | 646074 | 141971 | 0.55 | 417 | unknown | 0/5 | nothing-left |  |  | full |
| On a PASS whose only gap line is `MOVED_GAP: none` (any case, optional final full stop, plain or bulleted), the line is no gap: no gaps file is written and no issue is filed (one parametrized unit case in `tests/py/unit/test_verify_branch.py`) ⟦criterion 3⟧ | 5 | 2 | 0 | 0 | 0 | 0 | 80 | 30 | 52 | 11848 | 570255 | 134619 | 0.51 | 416 | unknown | 0/5 | nothing-left |  |  | full |
| On a PASS, a gap whose file name only begins with `none` (`MOVED_GAP: none.py | mesh | an empty train raises`) is still a gap, listed in the issue the run files (a unit case in `tests/py/unit/test_verify_branch.py`) ⟦passes-at-base⟧ ⟦criterion 3⟧ | 2 | 1 | 0 | 0 | 0 | 0 | 34 | 11 | 22 | 5188 | 229154 | 48507 | 0.20 | 177 | unknown | unknown | unknown |  |  | pin |
| The `parse-verdict.sh` and `verify-branch.sh` entries of `skills/tdd/SCRIPTS.md` say that a numbered line is read as a bulleted one is, that a gap is recorded without its number or bullet, that `MOVED_GAP: none` is no gap, and that neither the run's own issue nor, for a gap with an empty file or symbol, any issue holds a gap; no other prose changes ⟦diff-checked⟧ | 3 | 1 | 0 | 0 | 0 | 0 | 101 | 24 | 32 | 15350 | 426926 | 169918 | 0.62 | 1731 | unknown | unknown | unknown |  |  | full |
| fix the weak-assertion case skills/tdd/scripts/tests/py/unit/test_verify_branch.py::test_4709_a_step_only_quoting_branch_repair_in_its_prose_does_not_count_toward_veri_branch_repairs: It asserts only that `bail.sh` was not called, so a REJECT that appends no repair step would pass; with one quoted mark under the default limit of 2, even counting ledger prose would not bail; edit only that case, no production code ⟦test-quality⟧ ⟦diff-checked⟧ ⟦added⟧ ⟦criterion 3⟧ | 2 | 1 | 0 | 0 | 0 | 0 | 39 | 13 | 22 | 5187 | 192642 | 38271 | 0.17 | unknown | n/a | n/a | n/a |  |  | full |
| fix the weak-assertion case skills/tdd/scripts/tests/py/unit/test_parse_verdict.py::test_issue_2797_a_reason_after_the_verdict_is_printed_with_the_missing_test_line_before_it: Two membership checks let through a bug that prints the `MISSING_TEST:` line after the reason, or prints it twice; edit only that case, no production code ⟦test-quality⟧ ⟦diff-checked⟧ ⟦added⟧ ⟦criterion 3⟧ | 2 | 1 | 0 | 0 | 0 | 0 | 22 | 9 | 16 | 3325 | 109716 | 24934 | 0.11 | unknown | n/a | n/a | n/a |  |  | full |
| delete the redundant cases skills/tdd/scripts/tests/py/unit/test_parse_verdict.py::test_issue_2797_a_missing_test_line_before_reason_and_reject_verdict_is_printed_intact, covered by kept skills/tdd/scripts/tests/py/unit/test_parse_verdict.py::test_issue_2846_a_missing_test_line_before_a_multiline_reason_and_reject_verdict_is_printed_intact_then_the_whole_block: asserts the exact output, with the `MISSING_TEST:` line kept and the `REASON:` label stripped; skills/tdd/scripts/tests/py/unit/test_verify_branch.py::test_6569_a_pass_whose_moved_gaps_issue_gets_no_answer_from_github_exits_2, covered by kept skills/tdd/scripts/tests/py/unit/test_verify_branch.py::test_6569_called_again_on_the_same_tip_after_github_gave_no_answer_the_stage_files_the_issue_without_the_reviewer: asserts the same exit 2 on no answer and the same issue title; skills/tdd/scripts/tests/py/unit/test_verify_branch.py::test_4472_on_a_pass_it_writes_the_tips_head_sha_to_the_issues_branch_verified_file, covered by kept skills/tdd/scripts/tests/py/unit/test_verify_branch.py::test_6569_on_a_pass_the_branch_passed_and_branch_verified_files_record_head_as_read_after_the_reviewer_ran: asserts exit 0 and HEAD written to `branch-verified`; skills/tdd/scripts/tests/py/unit/test_verify_branch.py::test_6569_a_gap_of_which_another_open_legacy_issue_names_the_file_but_not_the_symbol_stays_in_the_filed_issues_body, covered by kept skills/tdd/scripts/tests/py/unit/test_verify_branch.py::test_6569_a_gap_whose_symbol_or_file_is_only_part_of_a_longer_name_in_another_open_legacy_issue_stays_in_the_filed_issues_body: its `symbol` row also has the issue name the file but not the symbol, and keeps the gap listed; skills/tdd/scripts/tests/py/unit/test_parse_verdict.py::test_main_returns_2_naming_an_unrecognised_verdict_word_with_nothing_on_stdout, covered by kept skills/tdd/scripts/tests/py/unit/test_parse_verdict.py::test_main_reads_only_a_line_starting_with_a_whitespace_delimited_verdict: asserts exit 2, empty stdout and the unrecognised word named on stderr; delete only those cases, no production code ⟦redundant-case⟧ ⟦diff-checked⟧ ⟦added⟧ ⟦criterion 3⟧ | 2 | 1 | 0 | 0 | 0 | 0 | 54 | 15 | 24 | 7964 | 317220 | 77899 | 0.31 | unknown | n/a | n/a | n/a |  |  | full |
| fix what verify-branch rejected: UNPINNED: `parse_verdict.py` reads a `MOVED_GAP:` or `UNPINNED:` line with a multi-digit list number (`10.`, `10)`) as the plain line ⟦passes-at-base⟧ ⟦branch-repair⟧ | 2 | 1 | 0 | 0 | 0 | 0 | 31 | 13 | 24 | 4797 | 244502 | 43783 | 0.18 | 185 | unknown | unknown | unknown |  |  | pin |
| fix what verify-branch rejected: UNPINNED: `verify_branch.py` reads a `MOVED_GAP:` or `UNPINNED:` line with a multi-digit list number (`10.`, `10)`) as the plain line, stripping the whole number ⟦passes-at-base⟧ ⟦branch-repair⟧ | 2 | 1 | 0 | 0 | 0 | 0 | 51 | 17 | 32 | 7939 | 412399 | 62306 | 0.28 | 174 | unknown | unknown | unknown |  |  | pin |
| fix what verify-branch rejected: UNPINNED: `verify_branch.py` strips only the number or bullet from a line that opens with a backtick, keeping the backtick ⟦passes-at-base⟧ ⟦branch-repair⟧ | 2 | 1 | 0 | 0 | 0 | 0 | 36 | 15 | 28 | 5495 | 357376 | 61632 | 0.24 | 136 | unknown | unknown | unknown |  |  | pin |
| fix what verify-branch rejected: UNPINNED: `MOVED_GAP: none` or `none.` followed by trailing whitespace on a PASS is no gap ⟦passes-at-base⟧ ⟦branch-repair⟧ | 2 | 1 | 0 | 0 | 0 | 0 | 32 | 11 | 22 | 5080 | 256737 | 56334 | 0.22 | 126 | unknown | unknown | unknown |  |  | pin |

The figure comparable across runs is turns, the same measurement on any model; dollars are not comparable, the same measurement only at the same VERI_MODEL, VERI_MODEL_DEVELOPER, VERI_MODEL_VERIFIER, VERI_MODEL_REVISE and VERI_MODEL_REVISE_GREEN.

#### By refactor pass

| step | pass | refactor | stopped | verdict | revise | wall s | $ |
| --- | ---: | ---: | --- | --- | ---: | ---: | ---: |
| On a PASS, a gap whose file and symbol are named by no open `legacy` issue but the run's own issue `<n>` is listed in the issue the run files, not recorded as held by `#<n>` (a unit case in `tests/py/unit/test_verify_branch.py`, with a faked open `legacy` issue numbered `<n>`) ⟦criterion 1⟧ | 1 | 1/5 | nothing-left | PASS | 0 | 102 | 0.21 |
| On a PASS, a gap whose file or symbol is empty (`a.py | | module-level code`, ` | mesh | an empty train raises`) is never held by another open `legacy` issue that names its other part, and is listed whole in the issue the run files (one parametrized unit case in `tests/py/unit/test_verify_branch.py`) ⟦criterion 2⟧ | 1 | 0/5 | nothing-left | skipped | 0 | 16 | 0.08 |
| In the `branch` phase `parse_verdict.branch_verdict` reads a numbered `MOVED_GAP:` or `UNPINNED:` line (`1. MOVED_GAP: …`, `2) UNPINNED: …`) as it reads the plain line, so one written before the verdict line is kept in the reason (one parametrized unit case in `tests/py/unit/test_parse_verdict.py`) ⟦criterion 4⟧ | 1 | 0/5 | nothing-left | skipped | 0 | 15 | 0.09 |
| On a REJECT, `verify_branch.py` reads a numbered or bulleted `UNPINNED:` line as the plain line is read: it appends the same repair step the plain line appends, with no number or bullet in the step's text (one parametrized unit case in `tests/py/unit/test_verify_branch.py`) ⟦criterion 4⟧ | 1 | 0/5 | nothing-left | skipped | 0 | 14 | 0.11 |
| On a PASS, `verify_branch.py` records a numbered or bulleted `MOVED_GAP:` line as the plain line, with no number or bullet, so the gap shows with one `- ` bullet in the pull request body section `pr_body.moved_section` makes from the gaps file (one parametrized unit case in `tests/py/unit/test_verify_branch.py`) ⟦criterion 4⟧ | 1 | 0/5 | nothing-left | skipped | 0 | 18 | 0.12 |
| On a PASS whose only gap line is `MOVED_GAP: none` (any case, optional final full stop, plain or bulleted), the line is no gap: no gaps file is written and no issue is filed (one parametrized unit case in `tests/py/unit/test_verify_branch.py`) ⟦criterion 3⟧ | 1 | 0/5 | nothing-left | skipped | 0 | 16 | 0.11 |

#### Structural pass

Stopped: nothing-structural

#### Refactor totals

| step | passes | transforms | landed nothing | stopped |
| --- | ---: | ---: | ---: | --- |
| On a PASS, a gap whose file and symbol are named by no open `legacy` issue but the run's own issue `<n>` is listed in the issue the run files, not recorded as held by `#<n>` (a unit case in `tests/py/unit/test_verify_branch.py`, with a faked open `legacy` issue numbered `<n>`) ⟦criterion 1⟧ | 1 | 1 | 0 | nothing-left 1 |
| On a PASS, a gap whose file or symbol is empty (`a.py | | module-level code`, ` | mesh | an empty train raises`) is never held by another open `legacy` issue that names its other part, and is listed whole in the issue the run files (one parametrized unit case in `tests/py/unit/test_verify_branch.py`) ⟦criterion 2⟧ | 1 | 0 | 1 | nothing-left 1 |
| In the `branch` phase `parse_verdict.branch_verdict` reads a numbered `MOVED_GAP:` or `UNPINNED:` line (`1. MOVED_GAP: …`, `2) UNPINNED: …`) as it reads the plain line, so one written before the verdict line is kept in the reason (one parametrized unit case in `tests/py/unit/test_parse_verdict.py`) ⟦criterion 4⟧ | 1 | 0 | 1 | nothing-left 1 |
| On a REJECT, `verify_branch.py` reads a numbered or bulleted `UNPINNED:` line as the plain line is read: it appends the same repair step the plain line appends, with no number or bullet in the step's text (one parametrized unit case in `tests/py/unit/test_verify_branch.py`) ⟦criterion 4⟧ | 1 | 0 | 1 | nothing-left 1 |
| On a PASS, `verify_branch.py` records a numbered or bulleted `MOVED_GAP:` line as the plain line, with no number or bullet, so the gap shows with one `- ` bullet in the pull request body section `pr_body.moved_section` makes from the gaps file (one parametrized unit case in `tests/py/unit/test_verify_branch.py`) ⟦criterion 4⟧ | 1 | 0 | 1 | nothing-left 1 |
| On a PASS whose only gap line is `MOVED_GAP: none` (any case, optional final full stop, plain or bulleted), the line is no gap: no gaps file is written and no issue is filed (one parametrized unit case in `tests/py/unit/test_verify_branch.py`) ⟦criterion 3⟧ | 1 | 0 | 1 | nothing-left 1 |
| issue | 7 | ? | ? | nothing-left 6, nothing-structural 1 |

#### Test-command seconds, by tier

| tier | run 1 s | run 2 s | run 3 s | run 4 s | run 5 s | run 6 s | run 7 s | run 8 s | run 9 s | run 10 s | run 11 s | run 12 s | run 13 s | run 14 s | run 15 s | run 16 s | run 17 s | run 18 s | run 19 s | run 20 s | run 21 s | run 22 s | run 23 s | run 24 s | run 25 s | run 26 s | run 27 s | run 28 s | run 29 s | run 30 s | run 31 s | run 32 s | run 33 s | run 34 s | run 35 s | run 36 s | run 37 s | run 38 s | run 39 s | run 40 s | run 41 s | run 42 s | run 43 s | run 44 s | run 45 s | run 46 s | run 47 s |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| changed | 10 | 11 | 10 | 11 | 0 | 10 | 11 | 10 | 12 | 10 | 10 | 11 | 0 | 10 | 10 | 10 | 14 | 0 | 10 | 10 | 10 | 12 | 0 | 10 | 10 | 11 | 12 | 0 | 11 | 11 | 11 | 11 | 0 | 12 | 26 | 33 | 3 | 32 | 10 | 29 | 3 | 30 | 6 | 10 | 10 | 11 | 7 |
| fast | 48 | 92 | 0 | 48 | 48 | 91 | 0 | 49 | 81 | 0 | 53 | 83 | 0 | 52 | 80 | 0 | 49 | 83 | 0 | 53 | 53 | 60 | 50 | 53 | 50 | 50 | 50 |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |
| target | 2 | 0 | 3 | 2 | 2 | 3 | 2 | 2 | 3 | 3 | 2 | 2 |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |

#### Stages

| stage | runs | ok | failed | no answer | nothing | unended | wall s |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| preflight | 4 | 4 | 0 | 0 | 0 | 0 | 468 |
| baseline | 4 | 4 | 0 | 0 | 0 | 0 | 365 |
| plan | 1 | 1 | 0 | 0 | 0 | 0 | 43 |
| push | 21 | 21 | 0 | 0 | 0 | 0 | 40 |
| draft-pr | 1 | 1 | 0 | 0 | 0 | 0 | 2 |
| refactor-loop | 6 | 6 | 0 | 0 | 0 | 0 | 422 |
| rebase | 13 | 1 | 0 | 5 | 7 | 0 | 19 |
| branch-checks | 5 | 5 | 0 | 0 | 0 | 0 | 576 |

#### Total

| run | turns | input | output | cache read | cache creation | $ |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| total | 493 | 784 | 214219 | 12858057 | 2257862 | 17.01 (estimate) |

Not counted: the CI wait after readying and `pr-finish.sh`, which run after this report is committed.

Green rejects by route: none

#### Launch cost, by role

| role | model | leaves | first-turn cache creation | first-turn cache read | first-turn input |
| --- | --- | ---: | ---: | ---: | ---: |
| developer | claude-sonnet-5-6 | 31 | 298680 | 198390 | 62 |
| verifier | claude-sonnet-5-6 | 27 | 306077 | 171938 | 54 |
