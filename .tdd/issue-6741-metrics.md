### 📊 Metrics — issue 6741

Wall time for the issue: 19330 s, summed over the run's launches, without the time between them.
Seconds the machine was not running inside that span: 2 s, excluded from it.
Steps done: 23 of 23 planned.
GitHub calls: 370; largest kinds: GET repos/{owner}/{repo}/issues/{n} 66, GET repos/{owner}/{repo}/issues/{n}/comments?per_page={v}&page={v} 48, GET repos/{owner}/{repo}/pulls?state={v}&per_page={v}&head={v}&page={v} 46
Outcome: the run landed — its draft PR is https://github.com/ztrange/veri/pull/6817.
Lane: ready-for-agent
Codebase health: commit=fee3ee567955f999d0feba267110145b6bd4e8de cores=4 unit_tests=15873 total_tests=19152 unit_seconds=200 functions=4233 functions_tested=4030 code_files=616 code_lines=61923 test_files=845 test_lines=302208 code_files_over=4 test_files_over=73 build_bytes=20353041 dependencies=10 dependencies_direct=5 full_seconds=539 full_source=ci
Rework: rejected=2.84 repairs=2.10 lost=0.00 conductor=3.03 total=28.06
Cost is every leaf of the run, and the conductor own spending.
Conductor own spending: $10.66 over 188 turns, in 4 sessions, on opus (estimate).
The Conductor own spending figure is estimated: the output tokens of a session without a result record are not yet known.
Conductor context: first turn 22146 tokens, largest 252841 tokens
Conductor context: first turn 22146 tokens, largest 130980 tokens
Conductor context: first turn 22146 tokens, largest 243291 tokens
Conductor context: first turn 22146 tokens, largest 151713 tokens
The per-turn dollars are estimated: each turn's non-output usage priced, plus a share of the result record's remaining cost.

#### Conductor per turn

| turn | dollars | context |
| --- | ---: | ---: |
| 1 | $0.17 | 22146 |
| 2 | $0.05 | 25309 |
| 3 | $0.07 | 29907 |
| 4 | $0.13 | 42299 |
| 5 | $0.18 | 60635 |
| 6 | $0.28 | 91371 |
| 7 | $0.33 | 126270 |
| 8 | $0.31 | 159663 |
| 9 | $0.36 | 197194 |
| 10 | $0.17 | 209576 |
| 11 | $0.13 | 217468 |
| 12 | $0.10 | 221914 |
| 13 | $0.08 | 223495 |
| 14 | $0.08 | 224282 |
| 15 | $0.10 | 228252 |
| 16 | $0.11 | 232693 |
| 17 | $0.12 | 238103 |
| 18 | $0.08 | 239990 |
| 19 | $0.09 | 241756 |
| 20 | $0.09 | 243436 |
| 21 | $0.08 | 244713 |
| 22 | $0.13 | 250575 |
| 23 | $0.08 | 251664 |
| 24 | $0.09 | 252841 |
| 25 | $0.01 | 22146 |
| 26 | $0.07 | 29590 |
| 27 | $0.03 | 31259 |
| 28 | $0.09 | 40289 |
| 29 | $0.08 | 48623 |
| 30 | $0.02 | 49134 |
| 31 | $0.03 | 50119 |
| 32 | $0.18 | 70730 |
| 33 | $0.05 | 73740 |
| 34 | $0.06 | 78447 |
| 35 | $0.05 | 81516 |
| 36 | $0.05 | 84932 |
| 37 | $0.03 | 85828 |
| 38 | $0.03 | 86488 |
| 39 | $0.03 | 87033 |
| 40 | $0.03 | 87696 |
| 41 | $0.03 | 88178 |
| 42 | $0.03 | 88681 |
| 43 | $0.03 | 89375 |
| 44 | $0.03 | 90026 |
| 45 | $0.03 | 90675 |
| 46 | $0.03 | 91313 |
| 47 | $0.04 | 91972 |
| 48 | $0.03 | 92590 |
| 49 | $0.15 | 108010 |
| 50 | $0.06 | 112529 |
| 51 | $0.04 | 113579 |
| 52 | $0.04 | 114892 |
| 53 | $0.07 | 119654 |
| 54 | $0.04 | 120904 |
| 55 | $0.04 | 121546 |
| 56 | $0.04 | 122002 |
| 57 | $0.04 | 122645 |
| 58 | $0.04 | 123932 |
| 59 | $0.04 | 124637 |
| 60 | $0.05 | 126931 |
| 61 | $0.05 | 129795 |
| 62 | $0.05 | 130980 |
| 63 | $0.16 | 22146 |
| 64 | $0.04 | 24829 |
| 65 | $0.06 | 29840 |
| 66 | $0.13 | 43674 |
| 67 | $0.13 | 56591 |
| 68 | $0.04 | 58934 |
| 69 | $0.08 | 64890 |
| 70 | $0.05 | 67903 |
| 71 | $0.12 | 79854 |
| 72 | $0.15 | 94330 |
| 73 | $0.21 | 116185 |
| 74 | $0.05 | 117533 |
| 75 | $0.06 | 119664 |
| 76 | $0.08 | 125224 |
| 77 | $0.06 | 127587 |
| 78 | $0.12 | 137907 |
| 79 | $0.07 | 140499 |
| 80 | $0.08 | 145871 |
| 81 | $0.07 | 149411 |
| 82 | $0.06 | 151001 |
| 83 | $0.06 | 151935 |
| 84 | $0.07 | 155388 |
| 85 | $0.06 | 157113 |
| 86 | $0.08 | 161268 |
| 87 | $0.06 | 162921 |
| 88 | $0.06 | 163878 |
| 89 | $0.06 | 165456 |
| 90 | $0.07 | 169128 |
| 91 | $0.07 | 170854 |
| 92 | $0.06 | 172926 |
| 93 | $0.08 | 176347 |
| 94 | $0.06 | 177165 |
| 95 | $0.10 | 183559 |
| 96 | $0.07 | 185485 |
| 97 | $0.10 | 192343 |
| 98 | $0.07 | 194050 |
| 99 | $0.06 | 194982 |
| 100 | $0.22 | 214696 |
| 101 | $0.13 | 223890 |
| 102 | $0.14 | 234288 |
| 103 | $0.09 | 237147 |
| 104 | $0.08 | 239296 |
| 105 | $0.06 | 239922 |
| 106 | $0.08 | 242042 |
| 107 | $0.08 | 243291 |
| 108 | $0.14 | 22146 |
| 109 | $0.06 | 29496 |
| 110 | $0.10 | 41659 |
| 111 | $0.04 | 44992 |
| 112 | $0.04 | 48798 |
| 113 | $0.08 | 57766 |
| 114 | $0.04 | 61139 |
| 115 | $0.03 | 63375 |
| 116 | $0.04 | 67370 |
| 117 | $0.03 | 69308 |
| 118 | $0.07 | 75820 |
| 119 | $0.11 | 88168 |
| 120 | $0.09 | 97817 |
| 121 | $0.06 | 102772 |
| 122 | $0.04 | 105160 |
| 123 | $0.10 | 115112 |
| 124 | $0.04 | 117437 |
| 125 | $0.04 | 119250 |
| 126 | $0.16 | 135891 |
| 127 | $0.09 | 144295 |
| 128 | $0.05 | 147498 |
| 129 | $0.06 | 151713 |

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
| between | 102 | 7.49 |
| preflight | 1 | 0.06 |
| plan | 9 | 1.95 |
| develop-legacy | 2 | 0.18 |
| untimed | 59 | 0.00 |
| refactor-loop | 2 | 0.06 |
| develop-refactor | 2 | 0.07 |
| revise-diff | 2 | 0.26 |
| verify-diff | 1 | 0.06 |
| structural | 6 | 0.40 |
| verify-branch | 2 | 0.15 |

#### Conductor by kind of turn (estimated)

| kind | turns | output tokens | $ |
| --- | ---: | ---: | ---: |
| other | 119 | 69883 | 9.13 |
| next | 2 | 2050 | 0.10 |
| read | 8 | 8860 | 1.44 |
| unseen | 59 | 0 | 0.00 |

Models requested: VERI_MODEL unset, VERI_MODEL_DEVELOPER unset, VERI_MODEL_VERIFIER unset, VERI_MODEL_REVISE unset, VERI_MODEL_REVISE_GREEN unset, VERI_EFFORT_VERIFIER unset; models that answered: claude-opus-5-6, claude-sonnet-5-5, claude-sonnet-5-6.

#### By phase

| phase | attempts | PASS | REJECT | kills | wall s | API s | turns | input | output | cache read | cache creation | $ |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| contradiction | 4 | 0 | 0 | 0 | 23 | 14 | 4 | 8 | 2030 | 3501 | 26947 | 0.09 |
| legacy | 1 | 0 | 0 | 0 | 701 | 34 | 14 | 16 | 5374 | 287947 | 154930 | 0.47 |
| plan | 4 | 2 | 2 | 0 | 442 | 394 | 69 | 74 | 58173 | 3069745 | 466181 | 2.05 |
| red | 28 | 13 | 0 | 0 | 2007 | 504 | 202 | 324 | 74836 | 3978394 | 813921 | 3.18 |
| green | 26 | 12 | 0 | 0 | 2356 | 520 | 199 | 306 | 74349 | 3879300 | 768241 | 3.27 |
| refactor | 12 | 0 | 0 | 0 | 230 | 192 | 49 | 92 | 26448 | 952446 | 324004 | 1.17 |
| pin | 2 | 2 | 0 | 0 | 56 | 37 | 15 | 20 | 5708 | 193250 | 77149 | 0.27 |
| prose | 14 | 0 | 0 | 0 | 122 | 94 | 14 | 28 | 16346 | 37361 | 62949 | 0.32 |
| skill-edit | 7 | 0 | 0 | 0 | 353 | 120 | 37 | 72 | 17559 | 765733 | 158668 | 0.65 |
| trace-rows | 5 | 0 | 0 | 0 | 110 | 96 | 42 | 56 | 14096 | 861990 | 164995 | 0.64 |
| diff | 12 | 4 | 2 | 0 | 2313 | 430 | 144 | 190 | 62056 | 2955452 | 500069 | 2.61 |
| predicate | 8 | 0 | 0 | 0 | 85 | 66 | 26 | 52 | 9007 | 342142 | 89356 | 0.35 |
| cover | 4 | 0 | 0 | 0 | 237 | 48 | 19 | 38 | 7194 | 321174 | 63129 | 0.26 |
| structural | 4 | 0 | 0 | 0 | 187 | 60 | 26 | 52 | 8363 | 553880 | 90325 | 0.36 |
| transform | 4 | 4 | 0 | 0 | 575 | 39 | 23 | 40 | 5321 | 295476 | 48821 | 0.20 |
| red-contradicted | 1 | 0 | 0 | 0 | 44 | 20 | 6 | 12 | 2793 | 180539 | 36944 | 0.14 |
| test-quality | 1 | 0 | 0 | 0 | 61 | 59 | 20 | 12 | 9204 | 128724 | 291408 | 0.83 |
| branch | 1 | 1 | 0 | 0 | 975 | 77 | 17 | 20 | 11680 | 391493 | 143267 | 0.51 |

#### REJECT outcomes

| phase | REJECT | caught | flipped | overturned | unresolved | pending | untracked |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| plan | 2 | 2 | 0 | 0 | 0 | 0 | 0 |
| diff | 2 | 2 | 0 | 0 | 0 | 0 | 0 |

#### By model

| role | model | attempts | PASS | REJECT | kills | wall s | API s | turns | input | output | cache read | cache creation | $ |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| developer | claude-sonnet-5-6 | 61 | 0 | 0 | 0 | 4125 | 1155 | 427 | 702 | 167757 | 8759542 | 2061547 | 7.71 |
| verifier | claude-sonnet-5-6 | 47 | 38 | 4 | 0 | 5385 | 1187 | 379 | 518 | 175264 | 8085628 | 1696846 | 6.80 |
| developer | claude-opus-5-6 | 5 | 0 | 0 | 0 | 869 | 234 | 65 | 84 | 31581 | 1546782 | 274347 | 1.82 |

#### Revise-green, by model

| model | leaves | PASS | REJECT |
| --- | ---: | ---: | ---: |
| claude-opus-5-6 | 1 | 0 | 0 |

#### Rework and waste, by phase

| phase | rework wall s | rework $ | waste wall s | waste $ |
| --- | ---: | ---: | ---: | ---: |
| contradiction | 0 | 0.00 | 0 | 0.00 |
| legacy | 0 | 0.00 | 0 | 0.00 |
| plan | 0 | 0.00 | 0 | 0.00 |
| red | 0 | 0.00 | 202 | 0.25 |
| green | 0 | 0.00 | 298 | 0.54 |
| refactor | 0 | 0.00 | 0 | 0.00 |
| pin | 0 | 0.00 | 0 | 0.00 |
| prose | 0 | 0.00 | 0 | 0.00 |
| skill-edit | 0 | 0.00 | 0 | 0.00 |
| trace-rows | 0 | 0.00 | 0 | 0.00 |
| diff | 1225 | 1.69 | 0 | 0.00 |
| predicate | 0 | 0.00 | 0 | 0.00 |
| cover | 0 | 0.00 | 0 | 0.00 |
| structural | 0 | 0.00 | 0 | 0.00 |
| transform | 0 | 0.00 | 0 | 0.00 |
| red-contradicted | 0 | 0.00 | 44 | 0.14 |
| test-quality | 0 | 0.00 | 0 | 0.00 |
| branch | 0 | 0.00 | 0 | 0.00 |

#### By step

| step | attempts | PASS | REJECT | kills | retries | no-verdict | API s | turns | input | output | cache read | cache creation | $ | wall s | revise | refactor | stopped | crossed at | split | kind |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | --- | --- | --- | --- | --- | --- | --- |
| When `red-half.sh` exits 1 on the last line `stopped at 2 verify-pin PASS, early-code step inserted: <target-test-id>`, `run-step.sh` ends on `seam=red-half code=1 next=PIN.md` and launches no revise, as it does on the `verify-pin PASS:` line (one small case in `unit/test_run_step.py`) ⟦criterion 1⟧ | 5 | 2 | 0 | 0 | 0 | 0 | 63 | 30 | 46 | 9068 | 461534 | 111382 | 0.42 | 739 | unknown | 0/5 | nothing-left |  |  | full |
| When `discard-passing.sh` exits 0 and its stdout holds a line `early-code step inserted`, `red-half.sh` stops with exit 1 on `stopped at 2 verify-pin PASS, early-code step inserted: <target-test-id>` in place of its `verify-pin PASS:` line: one parametrized small case in `unit/test_red_half.py` over a first Red's PASS and a call that finishes a discard cut off earlier (`.tdd/issue-<n>-discarded` names the open step), the id being the one that record holds on the latter; with no such stdout line the stop stays as the existing cases pin it ⟦criterion 1⟧ | 5 | 2 | 0 | 0 | 0 | 0 | 98 | 36 | 56 | 13142 | 664599 | 156795 | 0.59 | 560 | unknown | 0/5 | nothing-left |  |  | full |
| When `red-half.sh` stops on its `verify-pin PASS, early-code step inserted:` line it leaves no `.tdd/issue-<n>-red-half-wait` behind, so the same conductor's next `red-half.sh` call on that step launches develop-red instead of resuming at the pin: with pin switched off a revised Red's `PASSES` leaves that record at `skipped-pin` (`revise_verdict.finish`) and nothing removes it (one small case in `unit/test_red_half.py` that starts from such a record, calls `red-half.sh` with a `discard-passing.sh` that inserts, then calls it again) ⟦criterion 3⟧ | 5 | 2 | 0 | 0 | 0 | 0 | 90 | 40 | 60 | 12932 | 791946 | 181301 | 0.66 | 600 | unknown | 0/5 | nothing-left |  |  | full |
| `add-ledger-step.sh` inserts a `⟦early-code⟧ ⟦diff-checked⟧` text before a plain step that carries no criterion tag, with exit 0 and no tag, where any other `⟦diff-checked⟧` text is refused as the existing cases pin: a gap step has no criterion and its early code is redone too (one small case in `unit/test_add_ledger_step.py`) ⟦criterion 1⟧ | 5 | 2 | 0 | 0 | 0 | 0 | 80 | 30 | 48 | 11498 | 480730 | 109946 | 0.44 | 613 | unknown | 0/5 | nothing-left |  |  | full |
| On a `.tdd/fails-at-base.record` whose answer is 0, `discard-passing.sh <n>` puts the changed test files back and inserts right before the open step, which stays unticked, one step whose text names the behaviour by quoting the open step's text, without its trailing marks, on one line and with its first space written as a no-break space (as `extra_code.step` does for its separator, so that no ledger line but the open step's own holds its text as a substring and a later `add-ledger-step.sh` or `tick-ledger.sh` call naming it still finds that one step), and ends in `⟦early-code⟧ ⟦diff-checked⟧` ahead of the marks `add-ledger-step.sh` adds, prints `early-code step inserted` and exits 0: one parametrized medium case, `@pytest.mark.process("git")`, in `test_discard_passing_process.py` over `.tdd/verdict-pin.exit` holding `0` with an open step that carries a criterion tag and `skipped` with one that carries no mark at all; the step's text comes from the new module `skills/tdd/scripts/veri/early_code.py`, listed in `skills/tdd/scripts/veri/README.md`; this step's code inserts on every answer but 1, does not commit the insertion, does not look for an earlier `⟦early-code⟧` step and does not remove `.tdd/issue-<n>-discarded`, later steps' work, and its case asserts none of these four ⟦criterion 1⟧ | 5 | 2 | 0 | 0 | 0 | 0 | 148 | 47 | 60 | 21909 | 863748 | 174803 | 0.74 | 598 | unknown | 0/5 | nothing-left |  |  | full |
| On an answer of 2 in `.tdd/fails-at-base.record`, `discard-passing.sh <n>` inserts no step and retires the open step ` ⟂ retired already holds`, as it does on 1, which an existing case pins (one case in `test_discard_passing_process.py`) ⟦criterion 1⟧ | 5 | 2 | 0 | 0 | 0 | 0 | 57 | 23 | 44 | 8335 | 425488 | 107252 | 0.39 | 495 | unknown | 0/5 | nothing-left |  |  | full |
| The insertion is one commit whose subject starts with `plan:` but with neither `plan: scope` nor `plan: rewrite`, which `ledger-growth.sh plan-sha` reads as a baseline, and which changes only the ledger and `.tdd/issue-<n>-added.md` (one case in `test_discard_passing_process.py`) ⟦criterion 1⟧ | 5 | 2 | 0 | 0 | 0 | 0 | 92 | 33 | 50 | 13598 | 604323 | 146857 | 0.56 | 536 | unknown | 0/5 | nothing-left |  |  | full |
| When the ledger already holds a ticked `⟦early-code⟧` step made for the open step, its text in the exact form the insertion gives it (the case builds it with `early_code`), `discard-passing.sh <n>` on an answer of 0 inserts no second one and retires the open step ` ⟂ retired already holds`; the ledger alone decides it, so it holds after a resume too (one case in `test_discard_passing_process.py`); this step's code does not compare which step the `⟦early-code⟧` step was made for, the next step's work ⟦criterion 3⟧ | 5 | 2 | 0 | 0 | 0 | 0 | 91 | 31 | 58 | 12995 | 644953 | 125617 | 0.51 | 555 | unknown | 0/5 | nothing-left |  |  | full |
| When the ledger's only `⟦early-code⟧` step was made for another step than the open one, `discard-passing.sh <n>` on an answer of 0 still inserts one for the open step (one case in `test_discard_passing_process.py`) ⟦criterion 1⟧ | 5 | 2 | 0 | 0 | 0 | 0 | 70 | 26 | 48 | 10376 | 533006 | 117376 | 0.45 | 518 | unknown | 0/5 | nothing-left |  |  | full |
| An insertion leaves no `.tdd/issue-<n>-discarded` behind, and removes it before the `plan:` commit is made, so `red-half.sh` runs the open step's Red again after the `⟦early-code⟧` step, also on a resume of a run killed right after that commit, where a record left behind would retire the step with no Red: one parametrized case in `test_discard_passing_process.py` over a commit that succeeds and one a `pre-commit` hook refuses ⟦criterion 3⟧ | 5 | 2 | 0 | 0 | 0 | 0 | 92 | 35 | 58 | 13311 | 656473 | 134964 | 0.54 | 560 | unknown | 0/5 | nothing-left |  |  | full |
| The open step's second Red goes its usual way: once the earlier steps of this plan have left neither a `.tdd/issue-<n>-discarded` nor a `.tdd/issue-<n>-red-half-wait` record naming it, `red-half.sh` launches develop-red as on any step, and a failing test goes on to verify-red and Green: already covered by the existing cases `test_6739_a_discarded_record_naming_another_step_launches_develop_red_with_no_discard` and `test_4026_a_clean_run_makes_the_calls_of_the_ordered_list_in_its_order` of `unit/test_red_half.py` (no production change) ⟦criterion 3⟧ | 2 | 1 | 0 | 0 | 0 | 0 | 26 | 13 | 18 | 4103 | 167239 | 67161 | 0.23 | unknown | unknown | unknown | unknown |  |  | already-satisfied |
| `build-develop-prompt.sh` puts `skills/tdd/scripts/prompts/_develop-diff-early-code.md` into the prompt of a step carrying the `⟦early-code⟧` mark in its trailing marks, `diff` and `revise diff` alike, and into no other step's; the fragment is created here from this issue's two requirement rows for it, and the same step adds its section, holding those rows, to `skills/tdd/scripts/prompts/REQUIREMENTS.md`, so the new prompt is a listed unit that only owes its grade until its skill-edit step; one case in `unit/test_build_develop_prompt_diff_test_quality.py` over both phases asserts whether the whole fragment is there, never its wording ⟦criterion 2⟧ | 5 | 2 | 0 | 0 | 0 | 0 | 90 | 33 | 56 | 13167 | 753381 | 161870 | 0.61 | 615 | unknown | 0/5 | nothing-left |  |  | full |
| `build-verify-prompt.sh diff` puts `skills/tdd/scripts/prompts/_verify-diff-early-code.md` into the prompt of a step carrying the `⟦early-code⟧` mark in its trailing marks and into no other step's; the fragment is created here from this issue's two requirement rows for it, and the same step adds its section, holding those rows, to `skills/tdd/scripts/prompts/REQUIREMENTS.md`, so the new prompt is a listed unit that only owes its grade until its skill-edit step; one case in `unit/test_build_verify_prompt.py` asserts whether the whole fragment is there, never its wording ⟦criterion 2⟧ | 5 | 2 | 0 | 0 | 0 | 0 | 124 | 46 | 70 | 18262 | 1049459 | 158281 | 0.68 | 648 | unknown | 0/5 | nothing-left |  |  | full |
| A develop-diff leaf that commits nothing and says so goes on to its blind verifier: already covered by the existing cases `test_4435_a_diff_checked_step_runs_its_clean_path_in_order_over_three_sliced_calls_ending_on_step_ticks_next` of `unit/test_diff_step.py`, whose leaf makes no commit, and `test_issue_3351_no_commit_since_the_step_base_exits_3_and_appends_no_event` of `test_diff_leaf_deviation_process.py` (no production change) ⟦criterion 2⟧ | 2 | 1 | 0 | 0 | 0 | 0 | 37 | 13 | 22 | 5679 | 285932 | 79216 | 0.28 | unknown | unknown | unknown | unknown |  |  | already-satisfied |
| The docs state the `⟦early-code⟧` mark and its route: `CONTEXT.md` (a glossary entry, and the **Pin** entry), `skills/tdd/SCRIPTS.md` (the entries of `discard-passing.sh`, `red-half.sh`, `run-step.sh`, `add-ledger-step.sh`, `build-develop-prompt.sh` and `build-verify-prompt.sh`) and `skills/tdd/scripts/veri/README.md` (the same modules and `early_code`), with the usage header of `discard-passing.sh`; a new ADR `docs/adr/0050-*.md` records that code a run wrote ahead of its test is deleted and written again test first, at most once per step, and ADR 0049, whose sentence that the code is kept no longer holds for such code, points to it; `skills/tdd/RED.md` is not edited, the issue stating no row for it and its text, which leaves a verify-pin PASS to `PIN.md`, staying true ⟦diff-checked⟧ ⟦criterion 4⟧ | 26 | 5 | 2 | 0 | 0 | 0 | 548 | 197 | 296 | 78791 | 3716994 | 668698 | 3.28 | unknown | 2/2 | unknown | unknown |  |  | full |
| fix the branch-checks failure of `make test PY_SELECT='-m tree_audit'`: skills/tdd/scripts/tests/py/unit/test_shared_test_file_rules.py — FAILED skills/tdd/scripts/tests/py/unit/test_shared_test_file_rules.py::test_the_real_test_files_obey_every_shared_rule - AssertionError: ['test_discard_passing_process.py'] write their own #!/bin/sh stub: use stub_script.write_stub(path, body) instead. FILES_WITH_AN_INLINE_STUB only shrinks, never add to it ⟦suite-repair⟧ ⟦criterion 4⟧ | 6 | 1 | 0 | 0 | 0 | 0 | 174 | 55 | 72 | 24963 | 929842 | 478846 | 1.76 | unknown | 1/2 | unknown | unknown |  |  | full |
| update the older case `skills/tdd/scripts/tests/py/test_discard_passing_process.py::test_6741_discard_passing_removes_the_discarded_record_before_it_commits_the_inserted_step` so that it holds both before and after the next step's change: it builds its `pre-commit` hook with `stub_script.write_stub` in place of an inline `#!/bin/sh` string, the hook's body and every assertion unchanged; no production code is edited ⟦diff-checked⟧ ⟦added⟧ ⟦criterion 4⟧ | 2 | 1 | 0 | 0 | 0 | 0 | 30 | 14 | 26 | 3877 | 260567 | 44141 | 0.18 | 312 | n/a | n/a | n/a |  |  | full |
| fix the implementation-coupled case skills/tdd/scripts/tests/py/test_discard_passing_process.py::test_6741_discard_passing_inserts_an_early_code_step_when_the_ledgers_only_one_was_made_for_another_step: the expected inserted ledger line is computed with `early_code.step(STEP)`, the code under test, instead of being written out; edit only that case, no production code ⟦test-quality⟧ ⟦diff-checked⟧ ⟦added⟧ ⟦criterion 4⟧ | 2 | 1 | 0 | 0 | 0 | 0 | 32 | 11 | 22 | 4516 | 214363 | 38400 | 0.16 | unknown | n/a | n/a | n/a |  |  | full |
| delete the redundant cases skills/tdd/scripts/tests/py/unit/test_add_ledger_step.py::test_main_refusing_too_few_arguments_prints_a_usage_line_naming_planned_alongside_criterion_1579, covered by kept skills/tdd/scripts/tests/py/unit/test_add_ledger_step.py::test_main_refuses_bad_arguments_with_exit_2_and_inserts_after_the_anchor: it already asserts for `[]` exit 2, empty stdout and the exact one-line usage naming both `--planned` and `--criterion`; delete only those cases, no production code ⟦redundant-case⟧ ⟦diff-checked⟧ ⟦added⟧ ⟦criterion 4⟧ | 2 | 1 | 0 | 0 | 0 | 0 | 33 | 16 | 28 | 4757 | 276200 | 40461 | 0.18 | unknown | n/a | n/a | n/a |  |  | full |

The figure comparable across runs is turns, the same measurement on any model; dollars are not comparable, the same measurement only at the same VERI_MODEL, VERI_MODEL_DEVELOPER, VERI_MODEL_VERIFIER, VERI_MODEL_REVISE and VERI_MODEL_REVISE_GREEN.

#### By refactor pass

| step | pass | refactor | stopped | verdict | revise | wall s | $ |
| --- | ---: | ---: | --- | --- | ---: | ---: | ---: |
| When `red-half.sh` exits 1 on the last line `stopped at 2 verify-pin PASS, early-code step inserted: <target-test-id>`, `run-step.sh` ends on `seam=red-half code=1 next=PIN.md` and launches no revise, as it does on the `verify-pin PASS:` line (one small case in `unit/test_run_step.py`) ⟦criterion 1⟧ | 1 | 0/5 | nothing-left | skipped | 0 | 19 | 0.08 |
| When `discard-passing.sh` exits 0 and its stdout holds a line `early-code step inserted`, `red-half.sh` stops with exit 1 on `stopped at 2 verify-pin PASS, early-code step inserted: <target-test-id>` in place of its `verify-pin PASS:` line: one parametrized small case in `unit/test_red_half.py` over a first Red's PASS and a call that finishes a discard cut off earlier (`.tdd/issue-<n>-discarded` names the open step), the id being the one that record holds on the latter; with no such stdout line the stop stays as the existing cases pin it ⟦criterion 1⟧ | 1 | 0/5 | nothing-left | skipped | 0 | 14 | 0.10 |
| When `red-half.sh` stops on its `verify-pin PASS, early-code step inserted:` line it leaves no `.tdd/issue-<n>-red-half-wait` behind, so the same conductor's next `red-half.sh` call on that step launches develop-red instead of resuming at the pin: with pin switched off a revised Red's `PASSES` leaves that record at `skipped-pin` (`revise_verdict.finish`) and nothing removes it (one small case in `unit/test_red_half.py` that starts from such a record, calls `red-half.sh` with a `discard-passing.sh` that inserts, then calls it again) ⟦criterion 3⟧ | 1 | 0/5 | nothing-left | skipped | 0 | 17 | 0.12 |
| `add-ledger-step.sh` inserts a `⟦early-code⟧ ⟦diff-checked⟧` text before a plain step that carries no criterion tag, with exit 0 and no tag, where any other `⟦diff-checked⟧` text is refused as the existing cases pin: a gap step has no criterion and its early code is redone too (one small case in `unit/test_add_ledger_step.py`) ⟦criterion 1⟧ | 1 | 0/5 | nothing-left | skipped | 0 | 16 | 0.08 |
| On a `.tdd/fails-at-base.record` whose answer is 0, `discard-passing.sh <n>` puts the changed test files back and inserts right before the open step, which stays unticked, one step whose text names the behaviour by quoting the open step's text, without its trailing marks, on one line and with its first space written as a no-break space (as `extra_code.step` does for its separator, so that no ledger line but the open step's own holds its text as a substring and a later `add-ledger-step.sh` or `tick-ledger.sh` call naming it still finds that one step), and ends in `⟦early-code⟧ ⟦diff-checked⟧` ahead of the marks `add-ledger-step.sh` adds, prints `early-code step inserted` and exits 0: one parametrized medium case, `@pytest.mark.process("git")`, in `test_discard_passing_process.py` over `.tdd/verdict-pin.exit` holding `0` with an open step that carries a criterion tag and `skipped` with one that carries no mark at all; the step's text comes from the new module `skills/tdd/scripts/veri/early_code.py`, listed in `skills/tdd/scripts/veri/README.md`; this step's code inserts on every answer but 1, does not commit the insertion, does not look for an earlier `⟦early-code⟧` step and does not remove `.tdd/issue-<n>-discarded`, later steps' work, and its case asserts none of these four ⟦criterion 1⟧ | 1 | 0/5 | nothing-left | skipped | 0 | 23 | 0.11 |
| On an answer of 2 in `.tdd/fails-at-base.record`, `discard-passing.sh <n>` inserts no step and retires the open step ` ⟂ retired already holds`, as it does on 1, which an existing case pins (one case in `test_discard_passing_process.py`) ⟦criterion 1⟧ | 1 | 0/5 | nothing-left | skipped | 0 | 14 | 0.08 |
| The insertion is one commit whose subject starts with `plan:` but with neither `plan: scope` nor `plan: rewrite`, which `ledger-growth.sh plan-sha` reads as a baseline, and which changes only the ledger and `.tdd/issue-<n>-added.md` (one case in `test_discard_passing_process.py`) ⟦criterion 1⟧ | 1 | 0/5 | nothing-left | skipped | 0 | 18 | 0.09 |
| When the ledger already holds a ticked `⟦early-code⟧` step made for the open step, its text in the exact form the insertion gives it (the case builds it with `early_code`), `discard-passing.sh <n>` on an answer of 0 inserts no second one and retires the open step ` ⟂ retired already holds`; the ledger alone decides it, so it holds after a resume too (one case in `test_discard_passing_process.py`); this step's code does not compare which step the `⟦early-code⟧` step was made for, the next step's work ⟦criterion 3⟧ | 1 | 0/5 | nothing-left | skipped | 0 | 14 | 0.07 |
| When the ledger's only `⟦early-code⟧` step was made for another step than the open one, `discard-passing.sh <n>` on an answer of 0 still inserts one for the open step (one case in `test_discard_passing_process.py`) ⟦criterion 1⟧ | 1 | 0/5 | nothing-left | skipped | 0 | 12 | 0.07 |
| An insertion leaves no `.tdd/issue-<n>-discarded` behind, and removes it before the `plan:` commit is made, so `red-half.sh` runs the open step's Red again after the `⟦early-code⟧` step, also on a resume of a run killed right after that commit, where a record left behind would retire the step with no Red: one parametrized case in `test_discard_passing_process.py` over a commit that succeeds and one a `pre-commit` hook refuses ⟦criterion 3⟧ | 1 | 0/5 | nothing-left | skipped | 0 | 26 | 0.09 |
| `build-develop-prompt.sh` puts `skills/tdd/scripts/prompts/_develop-diff-early-code.md` into the prompt of a step carrying the `⟦early-code⟧` mark in its trailing marks, `diff` and `revise diff` alike, and into no other step's; the fragment is created here from this issue's two requirement rows for it, and the same step adds its section, holding those rows, to `skills/tdd/scripts/prompts/REQUIREMENTS.md`, so the new prompt is a listed unit that only owes its grade until its skill-edit step; one case in `unit/test_build_develop_prompt_diff_test_quality.py` over both phases asserts whether the whole fragment is there, never its wording ⟦criterion 2⟧ | 1 | 0/5 | nothing-left | skipped | 0 | 27 | 0.14 |
| `build-verify-prompt.sh diff` puts `skills/tdd/scripts/prompts/_verify-diff-early-code.md` into the prompt of a step carrying the `⟦early-code⟧` mark in its trailing marks and into no other step's; the fragment is created here from this issue's two requirement rows for it, and the same step adds its section, holding those rows, to `skills/tdd/scripts/prompts/REQUIREMENTS.md`, so the new prompt is a listed unit that only owes its grade until its skill-edit step; one case in `unit/test_build_verify_prompt.py` asserts whether the whole fragment is there, never its wording ⟦criterion 2⟧ | 1 | 0/5 | nothing-left | skipped | 0 | 30 | 0.14 |

#### Structural pass

Stopped: nothing-structural

#### Refactor totals

| step | passes | transforms | landed nothing | stopped |
| --- | ---: | ---: | ---: | --- |
| When `red-half.sh` exits 1 on the last line `stopped at 2 verify-pin PASS, early-code step inserted: <target-test-id>`, `run-step.sh` ends on `seam=red-half code=1 next=PIN.md` and launches no revise, as it does on the `verify-pin PASS:` line (one small case in `unit/test_run_step.py`) ⟦criterion 1⟧ | 1 | 0 | 1 | nothing-left 1 |
| When `discard-passing.sh` exits 0 and its stdout holds a line `early-code step inserted`, `red-half.sh` stops with exit 1 on `stopped at 2 verify-pin PASS, early-code step inserted: <target-test-id>` in place of its `verify-pin PASS:` line: one parametrized small case in `unit/test_red_half.py` over a first Red's PASS and a call that finishes a discard cut off earlier (`.tdd/issue-<n>-discarded` names the open step), the id being the one that record holds on the latter; with no such stdout line the stop stays as the existing cases pin it ⟦criterion 1⟧ | 1 | 0 | 1 | nothing-left 1 |
| When `red-half.sh` stops on its `verify-pin PASS, early-code step inserted:` line it leaves no `.tdd/issue-<n>-red-half-wait` behind, so the same conductor's next `red-half.sh` call on that step launches develop-red instead of resuming at the pin: with pin switched off a revised Red's `PASSES` leaves that record at `skipped-pin` (`revise_verdict.finish`) and nothing removes it (one small case in `unit/test_red_half.py` that starts from such a record, calls `red-half.sh` with a `discard-passing.sh` that inserts, then calls it again) ⟦criterion 3⟧ | 1 | 0 | 1 | nothing-left 1 |
| `add-ledger-step.sh` inserts a `⟦early-code⟧ ⟦diff-checked⟧` text before a plain step that carries no criterion tag, with exit 0 and no tag, where any other `⟦diff-checked⟧` text is refused as the existing cases pin: a gap step has no criterion and its early code is redone too (one small case in `unit/test_add_ledger_step.py`) ⟦criterion 1⟧ | 1 | 0 | 1 | nothing-left 1 |
| On a `.tdd/fails-at-base.record` whose answer is 0, `discard-passing.sh <n>` puts the changed test files back and inserts right before the open step, which stays unticked, one step whose text names the behaviour by quoting the open step's text, without its trailing marks, on one line and with its first space written as a no-break space (as `extra_code.step` does for its separator, so that no ledger line but the open step's own holds its text as a substring and a later `add-ledger-step.sh` or `tick-ledger.sh` call naming it still finds that one step), and ends in `⟦early-code⟧ ⟦diff-checked⟧` ahead of the marks `add-ledger-step.sh` adds, prints `early-code step inserted` and exits 0: one parametrized medium case, `@pytest.mark.process("git")`, in `test_discard_passing_process.py` over `.tdd/verdict-pin.exit` holding `0` with an open step that carries a criterion tag and `skipped` with one that carries no mark at all; the step's text comes from the new module `skills/tdd/scripts/veri/early_code.py`, listed in `skills/tdd/scripts/veri/README.md`; this step's code inserts on every answer but 1, does not commit the insertion, does not look for an earlier `⟦early-code⟧` step and does not remove `.tdd/issue-<n>-discarded`, later steps' work, and its case asserts none of these four ⟦criterion 1⟧ | 1 | 0 | 1 | nothing-left 1 |
| On an answer of 2 in `.tdd/fails-at-base.record`, `discard-passing.sh <n>` inserts no step and retires the open step ` ⟂ retired already holds`, as it does on 1, which an existing case pins (one case in `test_discard_passing_process.py`) ⟦criterion 1⟧ | 1 | 0 | 1 | nothing-left 1 |
| The insertion is one commit whose subject starts with `plan:` but with neither `plan: scope` nor `plan: rewrite`, which `ledger-growth.sh plan-sha` reads as a baseline, and which changes only the ledger and `.tdd/issue-<n>-added.md` (one case in `test_discard_passing_process.py`) ⟦criterion 1⟧ | 1 | 0 | 1 | nothing-left 1 |
| When the ledger already holds a ticked `⟦early-code⟧` step made for the open step, its text in the exact form the insertion gives it (the case builds it with `early_code`), `discard-passing.sh <n>` on an answer of 0 inserts no second one and retires the open step ` ⟂ retired already holds`; the ledger alone decides it, so it holds after a resume too (one case in `test_discard_passing_process.py`); this step's code does not compare which step the `⟦early-code⟧` step was made for, the next step's work ⟦criterion 3⟧ | 1 | 0 | 1 | nothing-left 1 |
| When the ledger's only `⟦early-code⟧` step was made for another step than the open one, `discard-passing.sh <n>` on an answer of 0 still inserts one for the open step (one case in `test_discard_passing_process.py`) ⟦criterion 1⟧ | 1 | 0 | 1 | nothing-left 1 |
| An insertion leaves no `.tdd/issue-<n>-discarded` behind, and removes it before the `plan:` commit is made, so `red-half.sh` runs the open step's Red again after the `⟦early-code⟧` step, also on a resume of a run killed right after that commit, where a record left behind would retire the step with no Red: one parametrized case in `test_discard_passing_process.py` over a commit that succeeds and one a `pre-commit` hook refuses ⟦criterion 3⟧ | 1 | 0 | 1 | nothing-left 1 |
| `build-develop-prompt.sh` puts `skills/tdd/scripts/prompts/_develop-diff-early-code.md` into the prompt of a step carrying the `⟦early-code⟧` mark in its trailing marks, `diff` and `revise diff` alike, and into no other step's; the fragment is created here from this issue's two requirement rows for it, and the same step adds its section, holding those rows, to `skills/tdd/scripts/prompts/REQUIREMENTS.md`, so the new prompt is a listed unit that only owes its grade until its skill-edit step; one case in `unit/test_build_develop_prompt_diff_test_quality.py` over both phases asserts whether the whole fragment is there, never its wording ⟦criterion 2⟧ | 1 | 0 | 1 | nothing-left 1 |
| `build-verify-prompt.sh diff` puts `skills/tdd/scripts/prompts/_verify-diff-early-code.md` into the prompt of a step carrying the `⟦early-code⟧` mark in its trailing marks and into no other step's; the fragment is created here from this issue's two requirement rows for it, and the same step adds its section, holding those rows, to `skills/tdd/scripts/prompts/REQUIREMENTS.md`, so the new prompt is a listed unit that only owes its grade until its skill-edit step; one case in `unit/test_build_verify_prompt.py` asserts whether the whole fragment is there, never its wording ⟦criterion 2⟧ | 1 | 0 | 1 | nothing-left 1 |
| issue | 13 | ? | ? | nothing-left 12, nothing-structural 1 |

#### Test-command seconds, by tier

| tier | run 1 s | run 2 s | run 3 s | run 4 s | run 5 s | run 6 s | run 7 s | run 8 s | run 9 s | run 10 s | run 11 s | run 12 s | run 13 s | run 14 s | run 15 s | run 16 s | run 17 s | run 18 s | run 19 s | run 20 s | run 21 s | run 22 s | run 23 s | run 24 s | run 25 s | run 26 s | run 27 s | run 28 s | run 29 s | run 30 s | run 31 s | run 32 s | run 33 s | run 34 s | run 35 s | run 36 s | run 37 s | run 38 s | run 39 s | run 40 s | run 41 s | run 42 s | run 43 s | run 44 s | run 45 s | run 46 s | run 47 s | run 48 s | run 49 s | run 50 s | run 51 s | run 52 s | run 53 s | run 54 s | run 55 s | run 56 s | run 57 s | run 58 s | run 59 s | run 60 s | run 61 s | run 62 s | run 63 s | run 64 s | run 65 s | run 66 s | run 67 s | run 68 s | run 69 s | run 70 s | run 71 s | run 72 s | run 73 s | run 74 s | run 75 s | run 76 s | run 77 s | run 78 s | run 79 s | run 80 s | run 81 s | run 82 s | run 83 s | run 84 s | run 85 s | run 86 s | run 87 s | run 88 s | run 89 s | run 90 s | run 91 s | run 92 s | run 93 s | run 94 s | run 95 s |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| changed | 4 | 4 | 18 | 29 | 0 | 6 | 4 | 4 | 11 | 22 | 13 | 3 | 4 | 13 | 33 | 17 | 4 | 4 | 19 | 76 | 21 | 5 | 5 | 11 | 14 | 0 | 5 | 5 | 12 | 14 | 0 | 5 | 5 | 10 | 13 | 0 | 5 | 5 | 11 | 14 | 0 | 6 | 5 | 11 | 15 | 0 | 5 | 5 | 13 | 16 | 0 | 5 | 3 | 4 | 3 | 24 | 39 | 27 | 4 | 4 | 35 | 43 | 0 | 3 | 58 | 124 | 12 | 7 | 117 | 3 | 116 | 11 | 14 | 10 | 12 | 11 | 12 | 26 | 24 | 23 | 124 | 65 | 70 | 25 | 25 | 6 | 18 | 6 | 6 | 5 | 7 | 6 | 7 | 4 | 118 |
| fast | 88 | 119 | 0 | 90 | 122 | 0 | 93 | 137 | 0 | 92 | 109 | 0 | 95 | 110 | 0 | 95 | 106 | 0 | 90 | 104 | 0 | 100 | 111 | 0 | 90 | 106 | 0 | 94 | 112 | 0 | 91 | 110 | 0 | 93 | 108 | 0 | 106 | 96 | 95 | 95 | 97 | 97 | 97 | 100 | 106 | 102 | 102 | 96 | 97 | 104 | 113 | 103 | 100 | 101 |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |
| target | 3 | 3 | 3 | 3 | 5 | 3 | 3 | 3 | 3 | 0 | 3 | 3 | 3 | 3 | 3 | 3 | 3 | 3 |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |

#### Stages

| stage | runs | ok | failed | no answer | nothing | unended | wall s |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| preflight | 4 | 4 | 0 | 0 | 0 | 0 | 601 |
| baseline | 4 | 4 | 0 | 0 | 0 | 0 | 474 |
| plan | 1 | 1 | 0 | 0 | 0 | 0 | 159 |
| push | 45 | 45 | 0 | 0 | 0 | 0 | 92 |
| draft-pr | 1 | 1 | 0 | 0 | 0 | 0 | 2 |
| rebase | 15 | 4 | 1 | 7 | 3 | 0 | 59 |
| refactor-loop | 12 | 12 | 0 | 0 | 0 | 0 | 492 |
| structural | 1 | 1 | 0 | 0 | 0 | 0 | 1251 |
| branch-checks | 4 | 3 | 1 | 0 | 0 | 0 | 500 |

#### Total

| run | turns | input | output | cache read | cache creation | $ |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| total | 1092 | 1626 | 491091 | 32984194 | 4876654 | 28.06 (estimate) |

Not counted: the CI wait after readying and `pr-finish.sh`, which run after this report is committed.

Green rejects by route: none

#### Launch cost, by role

| role | model | leaves | first-turn cache creation | first-turn cache read | first-turn input |
| --- | --- | ---: | ---: | ---: | ---: |
| grader | claude-sonnet-5-5 | 18 | 89896 | 40862 | 36 |
| developer | claude-sonnet-5-6 | 63 | 680942 | 390167 | 126 |
| verifier | claude-sonnet-5-6 | 47 | 521889 | 329176 | 94 |
| author | claude-sonnet-5-6 | 7 | 54026 | 46270 | 14 |
| developer | claude-opus-5-6 | 3 | 40826 | 6145 | 6 |

Gradings: 10, PASS 8, REJECT 2, cost $0.26, efforts default
