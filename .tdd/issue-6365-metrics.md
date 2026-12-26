### 📊 Metrics — issue 6365

Wall time for the issue: 7882 s, summed over the run's launches, without the time between them.
Seconds the machine was not running inside that span: 0 s, excluded from it.
Steps done: 19 of 19 planned.
GitHub calls: 295; largest kinds: GET repos/{owner}/{repo}/issues/{n} 53, GET repos/{owner}/{repo}/issues/{n}/comments?per_page={v}&page={v} 33, GET repos/{owner}/{repo}/pulls?state={v}&per_page={v}&head={v}&page={v} 32
Outcome: the run landed — its draft PR is https://github.com/ztrange/veri/pull/6479.
Lane: ready-for-agent
Cost is every leaf of the run, and the conductor own spending.
Conductor own spending: $10.34 over 117 turns, in 4 sessions, on opus (estimate).
The Conductor own spending figure is estimated: the output tokens of a session without a result record are not yet known.
Conductor context: first turn 22056 tokens, largest 149525 tokens
Conductor context: first turn 22056 tokens, largest 143402 tokens
Conductor context: first turn 22056 tokens, largest 167017 tokens
Conductor context: first turn 22056 tokens, largest 125667 tokens
The per-turn dollars are estimated: each turn's non-output usage priced, plus a share of the result record's remaining cost.

#### Conductor per turn

| turn | dollars | context |
| --- | ---: | ---: |
| 1 | $0.20 | 22056 |
| 2 | $-0.24 | 24147 |
| 3 | $-0.19 | 27541 |
| 4 | $0.07 | 39476 |
| 5 | $0.30 | 58646 |
| 6 | $0.97 | 98886 |
| 7 | $0.10 | 108455 |
| 8 | $0.22 | 121316 |
| 9 | $0.33 | 137348 |
| 10 | $0.07 | 143691 |
| 11 | $-0.01 | 147286 |
| 12 | $-0.06 | 148822 |
| 13 | $-0.09 | 149525 |
| 14 | $-0.17 | 22056 |
| 15 | $-0.05 | 26350 |
| 16 | $-0.04 | 30495 |
| 17 | $0.29 | 45581 |
| 18 | $-0.05 | 48750 |
| 19 | $-0.10 | 49792 |
| 20 | $-0.03 | 53110 |
| 21 | $-0.06 | 55257 |
| 22 | $0.07 | 61771 |
| 23 | $0.18 | 71695 |
| 24 | $0.06 | 77068 |
| 25 | $0.01 | 80491 |
| 26 | $0.02 | 83965 |
| 27 | $0.55 | 105125 |
| 28 | $0.32 | 117276 |
| 29 | $-0.01 | 117990 |
| 30 | $0.14 | 123701 |
| 31 | $0.03 | 125469 |
| 32 | $0.07 | 128293 |
| 33 | $0.21 | 135935 |
| 34 | $0.13 | 140384 |
| 35 | $0.08 | 142823 |
| 36 | $0.02 | 143402 |
| 37 | $0.21 | 22056 |
| 38 | $-0.17 | 26060 |
| 39 | $0.01 | 35831 |
| 40 | $0.04 | 46092 |
| 41 | $-0.18 | 48333 |
| 42 | $0.02 | 57493 |
| 43 | $0.98 | 97873 |
| 44 | $0.13 | 107931 |
| 45 | $0.18 | 119495 |
| 46 | $-0.03 | 123276 |
| 47 | $0.00 | 127750 |
| 48 | $0.09 | 134965 |
| 49 | $0.27 | 148061 |
| 50 | $0.14 | 156000 |
| 51 | $0.16 | 163984 |
| 52 | $0.01 | 167017 |
| 53 | $0.03 | 22056 |
| 54 | $0.15 | 26048 |
| 55 | $0.18 | 30887 |
| 56 | $0.49 | 45734 |
| 57 | $0.49 | 59685 |
| 58 | $0.18 | 62841 |
| 59 | $0.61 | 80189 |
| 60 | $0.15 | 81314 |
| 61 | $0.56 | 95849 |
| 62 | $0.30 | 100903 |
| 63 | $0.47 | 111480 |
| 64 | $0.22 | 113397 |
| 65 | $0.22 | 115028 |
| 66 | $0.21 | 116332 |
| 67 | $0.22 | 117914 |
| 68 | $0.28 | 121435 |
| 69 | $0.31 | 125667 |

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
| between | 56 | 7.52 |
| preflight | 1 | -0.23 |
| plan | 5 | 1.93 |
| untimed | 48 | 0.00 |
| develop-red | 1 | 0.55 |
| develop-green | 1 | 0.32 |
| verify-red | 1 | -0.01 |
| develop-diff | 1 | 0.03 |
| verify-transform | 1 | -0.00 |
| structural | 1 | 0.09 |
| develop-test-quality | 1 | 0.16 |

Models requested: VERI_MODEL unset, VERI_MODEL_DEVELOPER unset, VERI_MODEL_VERIFIER unset, VERI_MODEL_REVISE unset, VERI_MODEL_REVISE_GREEN unset, VERI_EFFORT_VERIFIER unset; models that answered: claude-opus-5-6, claude-sonnet-5-6.

#### By phase

| phase | attempts | PASS | REJECT | kills | wall s | API s | turns | input | output | cache read | cache creation | $ |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| plan | 2 | 2 | 0 | 0 | 115 | 103 | 31 | 34 | 15096 | 1055449 | 185581 | 0.72 |
| red | 24 | 9 | 1 | 0 | 1204 | 419 | 165 | 278 | 62993 | 3205575 | 613801 | 2.61 |
| green | 18 | 9 | 0 | 0 | 1043 | 308 | 122 | 194 | 45716 | 2024277 | 374787 | 1.60 |
| refactor | 9 | 0 | 0 | 0 | 179 | 157 | 39 | 62 | 22959 | 620655 | 241340 | 0.90 |
| pin | 4 | 4 | 0 | 0 | 64 | 31 | 13 | 26 | 4631 | 187235 | 62001 | 0.22 |
| diff | 14 | 6 | 1 | 0 | 1461 | 360 | 134 | 204 | 54060 | 2385753 | 398406 | 1.89 |
| predicate | 9 | 0 | 0 | 0 | 106 | 85 | 31 | 62 | 11693 | 434568 | 124041 | 0.47 |
| cover | 6 | 0 | 0 | 0 | 181 | 73 | 30 | 60 | 11149 | 503804 | 100189 | 0.41 |
| structural | 6 | 0 | 0 | 0 | 254 | 89 | 36 | 72 | 13080 | 722443 | 122851 | 0.51 |
| transform | 5 | 5 | 0 | 0 | 322 | 55 | 27 | 50 | 7908 | 363775 | 60120 | 0.27 |
| test-quality | 1 | 0 | 0 | 0 | 80 | 77 | 12 | 6 | 11535 | 39283 | 167372 | 0.54 |
| branch | 1 | 1 | 0 | 0 | 135 | 43 | 20 | 20 | 6707 | 410749 | 66002 | 0.27 |

#### REJECT outcomes

| phase | REJECT | caught | flipped | overturned | unresolved | pending | untracked |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| red | 1 | 1 | 0 | 0 | 0 | 0 | 0 |
| diff | 1 | 1 | 0 | 0 | 0 | 0 | 0 |

#### By model

| role | model | attempts | PASS | REJECT | kills | wall s | API s | turns | input | output | cache read | cache creation | $ |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| verifier | claude-sonnet-5-6 | 38 | 36 | 2 | 0 | 2258 | 610 | 249 | 356 | 90824 | 4138543 | 960763 | 3.72 |
| developer | claude-opus-5-6 | 4 | 0 | 0 | 0 | 314 | 120 | 39 | 50 | 18027 | 587203 | 129273 | 0.80 |
| developer | claude-sonnet-5-6 | 57 | 0 | 0 | 0 | 2572 | 1070 | 372 | 662 | 158676 | 7227820 | 1426455 | 5.88 |

#### Rework and waste, by phase

| phase | rework wall s | rework $ | waste wall s | waste $ |
| --- | ---: | ---: | ---: | ---: |
| plan | 0 | 0.00 | 0 | 0.00 |
| red | 206 | 0.52 | 0 | 0.00 |
| green | 0 | 0.00 | 0 | 0.00 |
| refactor | 0 | 0.00 | 0 | 0.00 |
| pin | 0 | 0.00 | 0 | 0.00 |
| diff | 466 | 0.81 | 995 | 1.08 |
| predicate | 0 | 0.00 | 0 | 0.00 |
| cover | 0 | 0.00 | 0 | 0.00 |
| structural | 0 | 0.00 | 0 | 0.00 |
| transform | 0 | 0.00 | 0 | 0.00 |
| test-quality | 0 | 0.00 | 0 | 0.00 |
| branch | 0 | 0.00 | 0 | 0.00 |

#### By step

| step | attempts | PASS | REJECT | kills | retries | no-verdict | API s | turns | input | output | cache read | cache creation | $ | wall s | revise | refactor | stopped | crossed at | split | kind |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | --- | --- | --- | --- | --- | --- | --- |
| `ci_decision.decide`, given an observation whose state is `unstarted`, whose `failed` names the checks and whose new `message` field holds GitHub's message, exits 2 with one stderr line naming the pull request, those checks, that GitHub never started them, and that message, and prints nothing on stdout ⟦criterion 2⟧ | 7 | 2 | 1 | 0 | 0 | 0 | 119 | 42 | 62 | 17209 | 574997 | 162507 | 0.76 | 439 | 1/2 | 0/5 | nothing-left |  |  | full |
| `ci_decision.decide` reads an `unstarted` head other than the wanted `<head-sha>` as pending, not as that exit 2 ⟦passes-at-base⟧ ⟦criterion 2⟧ | 2 | 1 | 0 | 0 | 0 | 0 | 24 | 8 | 16 | 3769 | 141507 | 41727 | 0.16 | 137 | unknown | unknown | unknown |  |  | pin |
| `ci_checks.sha_state` answers `unstarted` with the checks' names, not `red`, for a head whose checks are all completed and whose only non-passing ones are check runs concluded `failure`, with an `output.annotations_count` above 0, whose annotations (`repos/<repo>/check-runs/<id>/annotations`) hold a message starting `The job was not started because` ⟦criterion 1⟧ | 5 | 2 | 0 | 0 | 0 | 0 | 112 | 34 | 54 | 16685 | 648698 | 131887 | 0.56 | 372 | unknown | 0/5 | nothing-left |  |  | full |
| `ci_checks.sha_state` still answers `red`, naming the check, for a head whose `failure` check run has annotations of which none starts `The job was not started because` (such as `Process completed with exit code 1.`) ⟦passes-at-base⟧ ⟦criterion 1⟧ | 2 | 1 | 0 | 0 | 0 | 0 | 23 | 10 | 20 | 3552 | 183915 | 33788 | 0.14 | 107 | unknown | unknown | unknown |  |  | pin |
| `ci_checks.sha_state` still answers `red`, naming every non-passing check, for a head with a check GitHub never started beside a check that failed ⟦passes-at-base⟧ ⟦criterion 1⟧ | 2 | 1 | 0 | 0 | 0 | 0 | 25 | 10 | 20 | 3663 | 171278 | 34194 | 0.14 | 114 | unknown | unknown | unknown |  |  | pin |
| `ci_checks.sha_state` still answers `red` for a head with a check GitHub never started beside a commit status that is `failure` ⟦passes-at-base⟧ ⟦criterion 1⟧ | 2 | 1 | 0 | 0 | 0 | 0 | 21 | 9 | 18 | 3194 | 156165 | 34086 | 0.13 | 104 | unknown | unknown | unknown |  |  | pin |
| `ci_checks.sha_state` answers `pending` for a head with a check GitHub never started while another check run of it has not completed, since that one may still fail ⟦criterion 1⟧ | 5 | 2 | 0 | 0 | 0 | 0 | 82 | 28 | 48 | 11673 | 463549 | 100967 | 0.42 | 354 | unknown | 0/5 | nothing-left |  |  | full |
| `ci_checks.sha_state` answers `pending` for a head with a check GitHub never started while a commit status of it is `pending` ⟦criterion 1⟧ | 5 | 2 | 0 | 0 | 0 | 0 | 65 | 27 | 44 | 9454 | 386284 | 90910 | 0.36 | 345 | unknown | 0/5 | nothing-left |  |  | full |
| `ci_checks.sha_state` answers `unstarted`, naming both, for a completed head whose only non-passing checks are one GitHub never started and one `cancelled`, since neither is a failed check ⟦criterion 1⟧ | 5 | 2 | 0 | 0 | 0 | 0 | 72 | 32 | 52 | 10452 | 489096 | 92491 | 0.38 | 408 | unknown | 0/5 | nothing-left |  |  | full |
| `ci_checks.sha_state` raises `NoAnswer`, handing gh's stderr to `on_limit` as a refused check-runs read does, when the annotations of a `failure` check run cannot be read, instead of answering `red` ⟦criterion 1⟧ | 5 | 2 | 0 | 0 | 0 | 0 | 85 | 32 | 52 | 13032 | 529126 | 115355 | 0.47 | 367 | unknown | 0/5 | nothing-left |  |  | full |
| On a head whose only non-passing checks are jobs GitHub never started, `wait-ci.sh` (`wait_ci.main`) exits 2 with GitHub's annotation message and the checks' names on stderr, nothing on stdout, and makes no `gh run rerun` call ⟦criterion 2⟧ | 5 | 2 | 0 | 0 | 0 | 0 | 119 | 46 | 68 | 18495 | 957291 | 157389 | 0.67 | 413 | unknown | 0/5 | nothing-left |  |  | full |
| After `wait-ci.sh` stopped on a head whose jobs GitHub never started, a later call for the same head whose checks are running again waits under a fresh deadline (exit 3 when its slice ends): a CI deadline recorded for the head before that stop and already past does not end it with exit 2 ⟦criterion 3⟧ | 5 | 2 | 0 | 0 | 0 | 0 | 86 | 30 | 54 | 12783 | 691746 | 151904 | 0.58 | 398 | unknown | 0/5 | nothing-left |  |  | full |
| After `wait-ci.sh` stopped on a head whose jobs GitHub never started, a later call for the same head whose checks are queued again waits on: a queued mark recorded before that stop and older than `VERI_CI_QUEUE_WAIT` does not end it with exit 2 ⟦criterion 3⟧ | 5 | 2 | 0 | 0 | 0 | 0 | 82 | 31 | 52 | 12338 | 644090 | 144724 | 0.55 | 384 | unknown | 0/5 | nothing-left |  |  | full |
| The `wait-ci.sh` entry of `skills/tdd/SCRIPTS.md` (exits 1 and 2, the dropped marks), the `ci_checks` and `ci_decision` entries of `skills/tdd/scripts/veri/README.md` and the docstrings of `sha_state` and `Observation` state the `unstarted` answer as the code gives it, and no graded unit is changed ⟦diff-checked⟧ | 31 | 6 | 1 | 0 | 0 | 0 | 523 | 189 | 306 | 78126 | 2828472 | 732481 | 3.01 | 3348 | 1/2 | unknown | unknown |  |  | full |
| Long Parameter List: Introduce Parameter Object — `decide(obs, marks, now, loop, opts)` in `skills/tdd/scripts/veri/ci_decision.py` takes 5 parameters; the signature predates this cycle and `wait_ci.py` calls it; behaviour stays unchanged, no test assertion changes, and a test file changes only to follow a name this refactoring moved or changed ⟦owed-refactor⟧ ⟦diff-checked⟧ ⟦added⟧ ⟦criterion 3⟧ | 2 | 1 | 0 | 0 | 0 | 0 | 34 | 14 | 24 | 5169 | 228640 | 47128 | 0.19 | unknown | n/a | n/a | n/a |  |  | full |
| fix the weak-assertion case skills/tdd/scripts/tests/py/unit/test_wait_ci.py::test_main_reads_the_rollup_and_legacy_status_contexts_to_pending_green_red_or_unreadable: "empty is never 0" asserts only `!= 0`, so a head with no checks could exit 1 (red, leading to a CI repair step) and still pass; edit only that case, no production code ⟦test-quality⟧ ⟦diff-checked⟧ ⟦added⟧ ⟦criterion 3⟧ | 2 | 1 | 0 | 0 | 0 | 0 | 33 | 15 | 28 | 4255 | 278451 | 41314 | 0.17 | unknown | n/a | n/a | n/a |  |  | full |
| fix the weak-assertion case skills/tdd/scripts/tests/py/unit/test_wait_ci.py::test_main_exits_2_saying_the_checks_never_started_when_they_stay_queued_past_the_queue_wait_issue_2145: In the unset and empty cases it only checks past 3600 s, so a much shorter default queue wait that stops runs early would pass; edit only that case, no production code ⟦test-quality⟧ ⟦diff-checked⟧ ⟦added⟧ ⟦criterion 3⟧ | 2 | 1 | 0 | 0 | 0 | 0 | 76 | 25 | 46 | 10993 | 573903 | 57499 | 0.31 | unknown | n/a | n/a | n/a |  |  | full |
| fix the weak-assertion case skills/tdd/scripts/tests/py/unit/test_ci_checks.py::test_since_rerun_keeps_every_check_run_with_no_rerun_of_the_head: It writes no event at all, so dropping the head filter, which lets another head's `ci-rerun` discard this head's failures, would pass; edit only that case, no production code ⟦test-quality⟧ ⟦diff-checked⟧ ⟦added⟧ ⟦criterion 3⟧ | 2 | 1 | 0 | 0 | 0 | 0 | 25 | 11 | 20 | 3781 | 155767 | 28879 | 0.13 | unknown | n/a | n/a | n/a |  |  | full |
| delete the redundant cases skills/tdd/scripts/tests/py/unit/test_wait_ci.py::test_sha_state_answers_red_naming_every_non_passing_check_when_a_cancelled_check_sits_beside_a_failed_one_issue_6121, covered by kept skills/tdd/scripts/tests/py/unit/test_ci_checks.py::test_classify_checks_reads_the_check_runs_and_statuses_to_a_state: its failure-beside-cancelled row already asserts `red` naming both checks; skills/tdd/scripts/tests/py/unit/test_wait_ci.py::test_main_returns_the_answer_of_a_read_that_succeeds_after_more_than_three_http_5xx_failures_before_the_deadline_issue_3089, covered by kept skills/tdd/scripts/tests/py/unit/test_wait_ci.py::test_main_retries_http_5xx_reads_from_its_first_call_with_no_deadline_mark_written_beforehand_issue_3089: it asserts the same exit 0 after 6 status reads, plus the deadline mark; skills/tdd/scripts/tests/py/unit/test_wait_ci.py::test_4332_a_no_checks_pr_under_ci_on_pr_0_exits_0_with_stderr_naming_has_no_checks_the_text_pr_ready_wait_reads, covered by kept skills/tdd/scripts/tests/py/unit/test_ci_decision.py::test_decide_row: its "no checks with VERI_CI_ON_PR=0 is exit 0" row asserts exit 0 and the whole stderr line, including "has no checks"; delete only those cases, no production code ⟦redundant-case⟧ ⟦diff-checked⟧ ⟦added⟧ ⟦criterion 3⟧ | 2 | 1 | 0 | 0 | 0 | 0 | 48 | 16 | 30 | 7101 | 384393 | 65678 | 0.27 | unknown | n/a | n/a | n/a |  |  | full |

The figure comparable across runs is turns, the same measurement on any model; dollars are not comparable, the same measurement only at the same VERI_MODEL, VERI_MODEL_DEVELOPER, VERI_MODEL_VERIFIER, VERI_MODEL_REVISE and VERI_MODEL_REVISE_GREEN.

#### By refactor pass

| step | pass | refactor | stopped | verdict | revise | wall s | $ |
| --- | ---: | ---: | --- | --- | ---: | ---: | ---: |
| `ci_decision.decide`, given an observation whose state is `unstarted`, whose `failed` names the checks and whose new `message` field holds GitHub's message, exits 2 with one stderr line naming the pull request, those checks, that GitHub never started them, and that message, and prints nothing on stdout ⟦criterion 2⟧ | 1 | 0/5 | nothing-left | skipped | 0 | 15 | 0.08 |
| `ci_checks.sha_state` answers `unstarted` with the checks' names, not `red`, for a head whose checks are all completed and whose only non-passing ones are check runs concluded `failure`, with an `output.annotations_count` above 0, whose annotations (`repos/<repo>/check-runs/<id>/annotations`) hold a message starting `The job was not started because` ⟦criterion 1⟧ | 1 | 0/5 | nothing-left | skipped | 0 | 17 | 0.09 |
| `ci_checks.sha_state` answers `pending` for a head with a check GitHub never started while another check run of it has not completed, since that one may still fail ⟦criterion 1⟧ | 1 | 0/5 | nothing-left | skipped | 0 | 28 | 0.11 |
| `ci_checks.sha_state` answers `pending` for a head with a check GitHub never started while a commit status of it is `pending` ⟦criterion 1⟧ | 1 | 0/5 | nothing-left | skipped | 0 | 24 | 0.10 |
| `ci_checks.sha_state` answers `unstarted`, naming both, for a completed head whose only non-passing checks are one GitHub never started and one `cancelled`, since neither is a failed check ⟦criterion 1⟧ | 1 | 0/5 | nothing-left | skipped | 0 | 17 | 0.08 |
| `ci_checks.sha_state` raises `NoAnswer`, handing gh's stderr to `on_limit` as a refused check-runs read does, when the annotations of a `failure` check run cannot be read, instead of answering `red` ⟦criterion 1⟧ | 1 | 0/5 | nothing-left | skipped | 0 | 19 | 0.10 |
| On a head whose only non-passing checks are jobs GitHub never started, `wait-ci.sh` (`wait_ci.main`) exits 2 with GitHub's annotation message and the checks' names on stderr, nothing on stdout, and makes no `gh run rerun` call ⟦criterion 2⟧ | 1 | 0/5 | nothing-left | skipped | 0 | 20 | 0.12 |
| After `wait-ci.sh` stopped on a head whose jobs GitHub never started, a later call for the same head whose checks are running again waits under a fresh deadline (exit 3 when its slice ends): a CI deadline recorded for the head before that stop and already past does not end it with exit 2 ⟦criterion 3⟧ | 1 | 0/5 | nothing-left | skipped | 0 | 24 | 0.13 |
| After `wait-ci.sh` stopped on a head whose jobs GitHub never started, a later call for the same head whose checks are queued again waits on: a queued mark recorded before that stop and older than `VERI_CI_QUEUE_WAIT` does not end it with exit 2 ⟦criterion 3⟧ | 1 | 0/5 | nothing-left | skipped | 0 | 15 | 0.09 |

#### Structural pass

Stopped: nothing-structural

#### Refactor totals

| step | passes | transforms | landed nothing | stopped |
| --- | ---: | ---: | ---: | --- |
| `ci_decision.decide`, given an observation whose state is `unstarted`, whose `failed` names the checks and whose new `message` field holds GitHub's message, exits 2 with one stderr line naming the pull request, those checks, that GitHub never started them, and that message, and prints nothing on stdout ⟦criterion 2⟧ | 1 | 0 | 1 | nothing-left 1 |
| `ci_checks.sha_state` answers `unstarted` with the checks' names, not `red`, for a head whose checks are all completed and whose only non-passing ones are check runs concluded `failure`, with an `output.annotations_count` above 0, whose annotations (`repos/<repo>/check-runs/<id>/annotations`) hold a message starting `The job was not started because` ⟦criterion 1⟧ | 1 | 0 | 1 | nothing-left 1 |
| `ci_checks.sha_state` answers `pending` for a head with a check GitHub never started while another check run of it has not completed, since that one may still fail ⟦criterion 1⟧ | 1 | 0 | 1 | nothing-left 1 |
| `ci_checks.sha_state` answers `pending` for a head with a check GitHub never started while a commit status of it is `pending` ⟦criterion 1⟧ | 1 | 0 | 1 | nothing-left 1 |
| `ci_checks.sha_state` answers `unstarted`, naming both, for a completed head whose only non-passing checks are one GitHub never started and one `cancelled`, since neither is a failed check ⟦criterion 1⟧ | 1 | 0 | 1 | nothing-left 1 |
| `ci_checks.sha_state` raises `NoAnswer`, handing gh's stderr to `on_limit` as a refused check-runs read does, when the annotations of a `failure` check run cannot be read, instead of answering `red` ⟦criterion 1⟧ | 1 | 0 | 1 | nothing-left 1 |
| On a head whose only non-passing checks are jobs GitHub never started, `wait-ci.sh` (`wait_ci.main`) exits 2 with GitHub's annotation message and the checks' names on stderr, nothing on stdout, and makes no `gh run rerun` call ⟦criterion 2⟧ | 1 | 0 | 1 | nothing-left 1 |
| After `wait-ci.sh` stopped on a head whose jobs GitHub never started, a later call for the same head whose checks are running again waits under a fresh deadline (exit 3 when its slice ends): a CI deadline recorded for the head before that stop and already past does not end it with exit 2 ⟦criterion 3⟧ | 1 | 0 | 1 | nothing-left 1 |
| After `wait-ci.sh` stopped on a head whose jobs GitHub never started, a later call for the same head whose checks are queued again waits on: a queued mark recorded before that stop and older than `VERI_CI_QUEUE_WAIT` does not end it with exit 2 ⟦criterion 3⟧ | 1 | 0 | 1 | nothing-left 1 |
| issue | 10 | ? | ? | nothing-left 9, nothing-structural 1 |

#### Test-command seconds, by tier

| tier | run 1 s | run 2 s | run 3 s | run 4 s | run 5 s | run 6 s | run 7 s | run 8 s | run 9 s | run 10 s | run 11 s | run 12 s | run 13 s | run 14 s | run 15 s | run 16 s | run 17 s | run 18 s | run 19 s | run 20 s | run 21 s | run 22 s | run 23 s | run 24 s | run 25 s | run 26 s | run 27 s | run 28 s | run 29 s | run 30 s | run 31 s | run 32 s | run 33 s | run 34 s | run 35 s | run 36 s | run 37 s | run 38 s | run 39 s | run 40 s | run 41 s | run 42 s | run 43 s | run 44 s | run 45 s | run 46 s | run 47 s | run 48 s | run 49 s | run 50 s | run 51 s | run 52 s | run 53 s | run 54 s | run 55 s | run 56 s | run 57 s | run 58 s | run 59 s | run 60 s | run 61 s | run 62 s | run 63 s | run 64 s | run 65 s | run 66 s | run 67 s | run 68 s | run 69 s | run 70 s | run 71 s | run 72 s | run 73 s | run 74 s | run 75 s | run 76 s | run 77 s | run 78 s | run 79 s | run 80 s | run 81 s | run 82 s | run 83 s | run 84 s | run 85 s | run 86 s | run 87 s |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| changed | 8 | 7 | 8 | 8 | 11 | 11 | 0 | 9 | 8 | 8 | 10 | 12 | 0 | 8 | 10 | 10 | 7 | 10 | 12 | 10 | 0 | 10 | 11 | 13 | 12 | 0 | 9 | 8 | 13 | 12 | 14 | 0 | 11 | 10 | 13 | 10 | 0 | 10 | 9 | 13 | 12 | 13 | 0 | 10 | 9 | 13 | 13 | 0 | 4 | 10 | 9 | 9 | 11 | 10 | 0 | 32 | 33 | 33 | 31 | 35 | 9 | 39 | 8 | 11 | 43 | 8 | 9 | 7 | 8 | 10 | 8 | 7 | 9 | 10 | 34 | 9 | 13 | 31 | 9 | 33 | 9 | 37 | 2 | 9 | 33 | 9 | 36 |
| fast | 41 | 44 | 0 | 42 | 48 | 0 | 48 | 48 | 0 | 49 | 50 | 0 | 46 | 47 | 52 | 0 | 50 | 51 | 0 | 46 | 48 | 0 | 45 | 48 | 0 | 38 | 43 | 0 | 45 | 43 | 42 | 41 | 39 | 44 | 42 | 41 | 42 | 45 | 41 | 41 | 40 | 42 | 44 | 45 | 47 | 43 | 49 |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |
| target | 3 | 2 | 3 | 2 | 2 | 2 | 3 | 2 | 2 | 2 | 2 | 2 | 3 |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |

#### Stages

| stage | runs | ok | failed | no answer | nothing | unended | wall s |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| preflight | 4 | 4 | 0 | 0 | 0 | 0 | 307 |
| baseline | 4 | 4 | 0 | 0 | 0 | 0 | 222 |
| plan | 1 | 1 | 0 | 0 | 0 | 0 | 92 |
| push | 31 | 31 | 0 | 0 | 0 | 0 | 31 |
| draft-pr | 1 | 1 | 0 | 0 | 0 | 0 | 2 |
| rebase | 10 | 3 | 0 | 3 | 4 | 0 | 15 |
| refactor-loop | 9 | 9 | 0 | 0 | 0 | 0 | 350 |
| structural | 1 | 1 | 0 | 0 | 0 | 0 | 960 |
| branch-checks | 3 | 3 | 0 | 0 | 0 | 0 | 183 |

#### Total

| run | turns | input | output | cache read | cache creation | $ |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| total | 760 | 1174 | 312905 | 16321217 | 2944925 | 20.75 (estimate) |

Not counted: the CI wait after readying and `pr-finish.sh`, which run after this report is committed.

Green rejects by route: none

#### Launch cost, by role

| role | model | leaves | first-turn cache creation | first-turn cache read | first-turn input |
| --- | --- | ---: | ---: | ---: | ---: |
| verifier | claude-sonnet-5-6 | 38 | 385699 | 249762 | 76 |
| developer | claude-sonnet-5-6 | 59 | 553239 | 390167 | 118 |
| developer | claude-opus-5-6 | 2 | 30590 | 0 | 4 |
