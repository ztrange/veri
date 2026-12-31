### 📊 Metrics — issue 6660

Wall time for the issue: 24753 s, summed over the run's launches, without the time between them.
Seconds the machine was not running inside that span: 0 s, excluded from it.
Steps done: 39 of 39 planned.
GitHub calls: 416; largest kinds: GET repos/{owner}/{repo}/issues/{n} 79, GET repos/{owner}/{repo}/issues/{n}/comments?per_page={v}&page={v} 64, GET repos/{owner}/{repo}/pulls?state={v}&per_page={v}&head={v}&page={v} 64
Outcome: the run landed — its draft PR is https://github.com/ztrange/veri/pull/6678.
Lane: ready-for-agent
Cost is every leaf of the run, and the conductor own spending.
Conductor own spending: $5.97 over 63 turns, in 1 sessions, on opus (estimate).
The Conductor own spending figure is estimated: the output tokens of a session without a result record are not yet known.
Conductor context: first turn 22130 tokens, largest 383662 tokens

#### Conductor per turn

| turn | dollars | context |
| --- | ---: | ---: |
| 1 | $0.14 | 22130 |
| 2 | $0.04 | 26643 |
| 3 | $0.08 | 36058 |
| 4 | $0.11 | 48643 |
| 5 | $0.17 | 68368 |
| 6 | $0.28 | 101914 |
| 7 | $0.30 | 136708 |
| 8 | $0.25 | 164461 |
| 9 | $0.16 | 179770 |
| 10 | $0.22 | 202193 |
| 11 | $0.12 | 212133 |
| 12 | $0.20 | 231389 |
| 13 | $0.12 | 240206 |
| 14 | $0.06 | 242274 |
| 15 | $0.11 | 249653 |
| 16 | $0.07 | 252167 |
| 17 | $0.05 | 252681 |
| 18 | $0.08 | 256194 |
| 19 | $0.08 | 259991 |
| 20 | $0.06 | 261315 |
| 21 | $0.15 | 273834 |
| 22 | $0.07 | 275978 |
| 23 | $0.07 | 277717 |
| 24 | $0.12 | 286059 |
| 25 | $0.09 | 290564 |
| 26 | $0.10 | 295581 |
| 27 | $0.08 | 298375 |
| 28 | $0.10 | 303065 |
| 29 | $0.07 | 304187 |
| 30 | $0.10 | 309622 |
| 31 | $0.09 | 312909 |
| 32 | $0.11 | 318463 |
| 33 | $0.08 | 320356 |
| 34 | $0.07 | 321671 |
| 35 | $0.11 | 327969 |
| 36 | $0.15 | 338100 |
| 37 | $0.12 | 344774 |
| 38 | $0.11 | 350309 |
| 39 | $0.10 | 353721 |
| 40 | $0.13 | 361396 |
| 41 | $0.10 | 364995 |
| 42 | $0.08 | 366309 |
| 43 | $0.08 | 367357 |
| 44 | $0.14 | 375620 |
| 45 | $0.12 | 381710 |
| 46 | $0.08 | 382740 |
| 47 | $0.08 | 383662 |
| 48 | $0.10 | 17777 |
| 49 | $0.02 | 19707 |
| 50 | $0.04 | 23955 |
| 51 | $0.05 | 29338 |
| 52 | $0.02 | 31021 |
| 53 | $0.03 | 34113 |
| 54 | $0.01 | 35111 |
| 55 | $0.02 | 37299 |
| 56 | $0.01 | 37983 |
| 57 | $0.02 | 39788 |
| 58 | $0.03 | 43034 |
| 59 | $0.02 | 44094 |
| 60 | $0.03 | 46849 |
| 61 | $0.07 | 54243 |
| 62 | $0.02 | 55374 |
| 63 | $0.02 | 56955 |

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
| between | 43 | 3.18 |
| plan | 9 | 1.80 |
| refactor-loop | 8 | 0.79 |
| revise-red | 1 | 0.10 |
| verify-green | 1 | 0.08 |
| verify-branch | 1 | 0.02 |

Models requested: VERI_MODEL unset, VERI_MODEL_DEVELOPER unset, VERI_MODEL_VERIFIER unset, VERI_MODEL_REVISE unset, VERI_MODEL_REVISE_GREEN unset, VERI_EFFORT_VERIFIER unset; models that answered: claude-opus-5-6, claude-sonnet-5-5, claude-sonnet-5-6.

#### By phase

| phase | attempts | PASS | REJECT | kills | wall s | API s | turns | input | output | cache read | cache creation | $ |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| legacy | 1 | 0 | 0 | 0 | 97 | 43 | 13 | 16 | 6545 | 407279 | 88895 | 0.33 |
| plan | 1 | 1 | 0 | 0 | 115 | 108 | 19 | 16 | 16585 | 706182 | 145046 | 0.60 |
| diff | 18 | 7 | 2 | 0 | 2407 | 545 | 175 | 284 | 79721 | 4454011 | 687519 | 3.10 |
| red | 49 | 20 | 1 | 0 | 3000 | 1144 | 426 | 670 | 162604 | 9670768 | 1798541 | 7.25 |
| green | 41 | 19 | 1 | 0 | 4244 | 1109 | 364 | 598 | 158251 | 9562373 | 1531473 | 6.51 |
| refactor | 20 | 1 | 0 | 0 | 485 | 364 | 103 | 178 | 49791 | 2022040 | 650096 | 2.33 |
| pin | 8 | 8 | 0 | 0 | 181 | 109 | 41 | 72 | 15441 | 689268 | 198455 | 0.72 |
| red-contradicted | 1 | 0 | 0 | 0 | 49 | 24 | 8 | 12 | 3699 | 149769 | 28985 | 0.12 |
| prose | 18 | 0 | 0 | 0 | 245 | 212 | 18 | 32 | 35537 | 68790 | 305436 | 1.13 |
| skill-edit | 4 | 0 | 0 | 0 | 68 | 55 | 23 | 38 | 7752 | 524503 | 154356 | 0.52 |
| trace-rows | 4 | 0 | 0 | 0 | 60 | 50 | 31 | 40 | 6947 | 451222 | 110266 | 0.39 |
| predicate | 9 | 0 | 0 | 0 | 104 | 86 | 32 | 62 | 10920 | 473950 | 139184 | 0.50 |
| cover | 7 | 0 | 0 | 0 | 526 | 125 | 46 | 92 | 17561 | 973452 | 159255 | 0.67 |
| structural | 6 | 0 | 0 | 0 | 268 | 87 | 36 | 72 | 12501 | 809465 | 136366 | 0.55 |
| transform | 5 | 4 | 1 | 0 | 431 | 58 | 29 | 50 | 7936 | 422052 | 81805 | 0.33 |
| test-quality | 1 | 0 | 0 | 0 | 135 | 132 | 37 | 20 | 14802 | 1441361 | 456541 | 1.64 |
| branch | 2 | 1 | 1 | 0 | 1497 | 277 | 60 | 80 | 40740 | 3038890 | 369204 | 1.63 |

#### REJECT outcomes

| phase | REJECT | caught | flipped | overturned | unresolved | pending | untracked |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| diff | 2 | 1 | 0 | 0 | 0 | 1 | 0 |
| red | 1 | 1 | 0 | 0 | 0 | 0 | 0 |
| green | 1 | 1 | 0 | 0 | 0 | 0 | 0 |
| transform | 1 | 1 | 0 | 0 | 0 | 0 | 0 |
| branch | 1 | 1 | 0 | 0 | 0 | 0 | 0 |

#### By model

| role | model | attempts | PASS | REJECT | kills | wall s | API s | turns | input | output | cache read | cache creation | $ |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| developer | claude-sonnet-5-6 | 96 | 0 | 0 | 0 | 6268 | 2321 | 807 | 1338 | 325503 | 21280356 | 3784394 | 15.06 |
| verifier | claude-sonnet-5-6 | 71 | 61 | 6 | 0 | 6550 | 1680 | 549 | 820 | 242107 | 11838965 | 2486365 | 9.82 |
| developer | claude-opus-5-6 | 6 | 0 | 0 | 0 | 781 | 260 | 64 | 104 | 36434 | 2152761 | 310872 | 1.81 |

#### Revise-green, by model

| model | leaves | PASS | REJECT |
| --- | ---: | ---: | ---: |
| claude-opus-5-6 | 1 | 1 | 0 |

#### Rework and waste, by phase

| phase | rework wall s | rework $ | waste wall s | waste $ |
| --- | ---: | ---: | ---: | ---: |
| legacy | 0 | 0.00 | 0 | 0.00 |
| plan | 0 | 0.00 | 0 | 0.00 |
| diff | 758 | 1.43 | 0 | 0.00 |
| red | 354 | 0.87 | 0 | 0.00 |
| green | 547 | 1.06 | 0 | 0.00 |
| refactor | 0 | 0.00 | 0 | 0.00 |
| pin | 0 | 0.00 | 0 | 0.00 |
| red-contradicted | 0 | 0.00 | 0 | 0.00 |
| prose | 0 | 0.00 | 0 | 0.00 |
| skill-edit | 0 | 0.00 | 0 | 0.00 |
| trace-rows | 0 | 0.00 | 0 | 0.00 |
| predicate | 0 | 0.00 | 0 | 0.00 |
| cover | 0 | 0.00 | 0 | 0.00 |
| structural | 0 | 0.00 | 0 | 0.00 |
| transform | 431 | 0.33 | 0 | 0.00 |
| test-quality | 0 | 0.00 | 0 | 0.00 |
| branch | 0 | 0.00 | 0 | 0.00 |

#### By step

| step | attempts | PASS | REJECT | kills | retries | no-verdict | API s | turns | input | output | cache read | cache creation | $ | wall s | revise | refactor | stopped | crossed at | split | kind |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | --- | --- | --- | --- | --- | --- | --- |
| test-only, no production change: the older cases of `skills/tdd/scripts/tests/py/unit/test_verify_branch.py` that pin the text, the number or the marks of the steps a REJECT with `UNPINNED:` lines appends (the two `test_5343_…` cases on two unpinned lines, the `test_5343_…` one on fewer repair commits, `test_4707_an_unpinned_line_indented_or_written_as_a_backticked_bullet…`, the two `test_6172_…`, `test_6324_…`, `test_6569_…_and_a_moved_gap_line_appends_a_step_for_the_unpinned_line_alone`, `test_6655_…_appends_a_step_for_each_unpinned_line_alone`, the three `test_6593_…` on numbered or bulleted `UNPINNED:` lines, `test_6607_…_no_closed_branch_repair_step_holds_appends_its_step_and_does_not_bail`, the empty-text rows of `test_6620_a_reject_with_an_empty_text_is_never_a_returned_behaviour…`, and any other such case of the file) ask only what holds both before and after the next steps: every behaviour is named, its text kept, by an appended open `⟦branch-repair⟧` step, all appended steps are in one `plan: verify-branch repair step` commit, and nothing bails where nothing bailed; a case whose name states the old step kind is renamed in a commit of its own, its body unchanged in that commit; every other assertion is unchanged ⟦diff-checked⟧ ⟦criterion 1⟧ | 4 | 1 | 1 | 0 | 0 | 0 | 206 | 43 | 60 | 30726 | 1128527 | 203281 | 1.07 | 538 | 1/2 | unknown | unknown |  |  | full |
| On a REJECT with two `UNPINNED:` lines and rounds left, in a run with no `⟦replacement⟧` step, `verify-branch.sh` appends exactly one step, marked `⟦diff-checked⟧ ⟦branch-repair⟧`, whose text names both behaviours and opens with a phrase no other repair step has, and no `⟦passes-at-base⟧` step; the step's text is written by the new module `skills/tdd/scripts/veri/extra_code.py`, listed in `skills/tdd/scripts/veri/README.md` in this same step, and the template that wrote `⟦passes-at-base⟧ ⟦branch-repair⟧` steps is gone from `skills/tdd/scripts/veri/verify_branch.py`; a REJECT with no `UNPINNED:` line keeps the step it adds today, pinned by the committed case `test_6164_a_reject_with_no_unpinned_line_appends_one_diff_checked_branch_repair_step_without_passes_at_base` ⟦criterion 1⟧ | 5 | 2 | 0 | 0 | 0 | 0 | 133 | 39 | 66 | 19683 | 1050402 | 191491 | 0.78 | 459 | unknown | 0/5 | nothing-left |  |  | full |
| On the same REJECT in a run whose ledger holds a `⟦replacement⟧` step, `verify-branch.sh` appends that same one `⟦diff-checked⟧ ⟦branch-repair⟧` step, and no `⟦replacement⟧` step: the rebuild pair per line is gone from `skills/tdd/scripts/veri/verify_branch.py` ⟦criterion 1⟧ | 5 | 2 | 0 | 0 | 0 | 0 | 82 | 29 | 54 | 11714 | 633525 | 149781 | 0.56 | 416 | unknown | 0/5 | nothing-left |  |  | full |
| On a REJECT whose only `UNPINNED:` line has no text after the colon, so that it names no behaviour, `verify-branch.sh` appends the step a REJECT with no `UNPINNED:` line adds, `fix what verify-branch rejected: …` carrying the reason ⟦criterion 1⟧ | 5 | 2 | 0 | 0 | 0 | 0 | 77 | 28 | 48 | 11398 | 505423 | 127840 | 0.48 | 426 | unknown | 0/5 | nothing-left |  |  | full |
| A later REJECT whose `UNPINNED:` line names one of the several behaviours that a closed extra-code step (the one-step form of the steps above) names bails `branch-rejected` at once and appends no step, whether that behaviour was settled as needed or not; a REJECT naming a behaviour no closed step holds still appends its step, pinned by the committed `test_6607_…_no_closed_branch_repair_step_holds_…` case under the name the first step leaves it ⟦criterion 3⟧ | 5 | 2 | 0 | 0 | 0 | 0 | 135 | 38 | 60 | 18135 | 709746 | 136953 | 0.59 | 524 | unknown | 0/5 | nothing-left |  |  | full |
| a behaviour whose own text contains `"; "`, named in a closed extra-code step beside other behaviours, is split by `extra_code.named`, so a later REJECT naming it appends a step instead of bailing | criterion 3: "A later REJECT naming a behaviour already settled either way bails `branch-rejected`" ⟦added⟧ ⟦criterion 3⟧ | 5 | 2 | 0 | 0 | 0 | 0 | 89 | 27 | 46 | 12688 | 472263 | 122964 | 0.48 | 457 | unknown | 0/5 | nothing-left |  |  | full |
| `build-develop-prompt.sh` puts `skills/tdd/scripts/prompts/_develop-diff-extra-code.md` into the prompt of an extra-code step (one `extra_code` recognises by its opening phrase and its `⟦branch-repair⟧` mark), `diff` and `revise diff` alike, and into no other step's, a `⟦branch-repair⟧` step carrying a plain reason included; the fragment is created here from this issue's three requirement rows for it, and the same step adds its section, holding those rows, to `skills/tdd/scripts/prompts/REQUIREMENTS.md`, so the new prompt is a listed unit that only owes its grade until its skill-edit step; one case over both phases asserts whether the whole fragment is there, never its wording ⟦criterion 2⟧ | 5 | 2 | 0 | 0 | 0 | 0 | 132 | 52 | 78 | 19922 | 1360919 | 174710 | 0.77 | 684 | unknown | 0/5 | structural-owed |  |  | full |
| `build-verify-prompt.sh diff` puts `skills/tdd/scripts/prompts/_verify-diff-extra-code.md` into the prompt of an extra-code step and of no other step, a `⟦branch-repair⟧` step carrying a plain reason included; the fragment is created here from this issue's two requirement rows for it, and the same step adds its section, holding those rows, to `skills/tdd/scripts/prompts/REQUIREMENTS.md`, so the new prompt is a listed unit that only owes its grade until its skill-edit step; the case asserts whether the whole fragment is there, never its wording ⟦criterion 2⟧ | 5 | 2 | 0 | 0 | 0 | 0 | 106 | 39 | 62 | 15206 | 852418 | 170584 | 0.66 | 548 | unknown | 0/5 | nothing-left |  |  | full |
| `diff-step.sh` rejects an extra-code step, before any verifier is launched, as a verify-diff REJECT `revise.sh <n> diff` takes up (exit 1, the reason in `.tdd/verify-diff.reason` naming the behaviour), when the report of its leaf does not hold exactly one line for a behaviour the step names, `NEEDED: <behaviour> | <why>` or `NOT_NEEDED: <behaviour> | <why>`, with a non-empty reason: one parametrized case over no line, two lines, one line of each kind and a line with no reason; the behaviour is compared with ledger marks, spacing, enclosing backticks and a leading `UNPINNED:` aside, and may itself hold a `|` ⟦criterion 2⟧ | 5 | 2 | 0 | 0 | 0 | 0 | 158 | 47 | 70 | 22742 | 1051745 | 206471 | 0.85 | 811 | unknown | 0/5 | nothing-left |  |  | full |
| When the leaf's report answers every behaviour of an extra-code step once with a reason, `diff-step.sh` launches `verdict-diff` with a `--step` text that still is that extra-code step's and also holds the report's `NEEDED:` and `NOT_NEEDED:` lines, since the verifier judges those lines as claims; nothing else of the report reaches it, and the wait record and the ledger keep the step's own text ⟦criterion 2⟧ | 5 | 2 | 0 | 0 | 0 | 0 | 154 | 41 | 74 | 21292 | 1151005 | 194455 | 0.81 | 862 | unknown | 0/5 | nothing-left |  |  | full |
| `revise.sh <n> diff` spends the attempt on an extra-code step, launching no verifier and leaving a reason that names the behaviour in `.tdd/verify-diff.reason`, when the revise leaf's own report does not hold exactly one `NEEDED:` or `NOT_NEEDED:` line with a reason for it ⟦criterion 2⟧ | 5 | 2 | 0 | 0 | 0 | 0 | 122 | 52 | 70 | 18236 | 1384120 | 264221 | 0.98 | 827 | unknown | 0/5 | nothing-left |  |  | full |
| When the revise leaf's report answers every behaviour of an extra-code step, `revise.sh <n> diff` launches `verdict-diff` with a `--step` text holding the lines of that revise report, not those of the first attempt's ⟦criterion 2⟧ | 5 | 2 | 0 | 0 | 0 | 0 | 119 | 50 | 74 | 16266 | 1184507 | 204926 | 0.79 | 666 | unknown | 0/5 | nothing-left |  |  | full |
| When an extra-code step passes, `diff-step.sh` appends, before the tick, one red/green step marked `⟦branch-repair⟧` alone (no `⟦diff-checked⟧`, `⟦replacement⟧` or `⟦passes-at-base⟧`) per behaviour its last leaf answered `NEEDED:`, in one `plan:` commit whose subject is not `plan: verify-branch repair step`, so `verify-branch.sh` counts no new repair round and `plan-reverify.sh` sees an amendment verify-plan has not judged; each step's text holds `what verify-branch rejected: <behaviour>`, as today's repair steps do; the case answers two of three behaviours `NEEDED:` and the third `NOT_NEEDED:`, which gets no step ⟦criterion 3⟧ | 9 | 2 | 2 | 0 | 0 | 0 | 317 | 95 | 158 | 43826 | 2778336 | 418054 | 2.07 | 1757 | red 1/2, green 1/2 | 0/5 | nothing-left |  |  | full |
| When every behaviour of a passed extra-code step was answered `NOT_NEEDED:`, `diff-step.sh` appends no step, makes no `plan:` commit and ticks the step ⟦criterion 3⟧ | 2 | 1 | 0 | 0 | 0 | 0 | 38 | 13 | 24 | 5051 | 269229 | 57836 | 0.22 | 197 | unknown | unknown | unknown |  |  | pin |
| When `add-ledger-step.sh` refuses the steps of the `NEEDED:` behaviours, `diff-step.sh` stops with exit 2 and does not tick the extra-code step ⟦criterion 3⟧ | 2 | 1 | 0 | 0 | 0 | 0 | 40 | 18 | 28 | 5797 | 417995 | 80374 | 0.30 | 195 | unknown | unknown | unknown |  |  | pin |
| On a red/green `⟦branch-repair⟧` step, a develop-red report of `AGAINST_UNMODIFIED: PASSES` makes `red-half.sh` leave the Red as a rejected one for `revise.sh <n> red`, as a `⟦replacement⟧` step's is, and launch no `verdict-pin`; a report of `HOLDS`, which adds no test, stays as today ⟦criterion 3⟧ | 5 | 2 | 0 | 0 | 0 | 0 | 138 | 44 | 70 | 20444 | 992890 | 181672 | 0.76 | 563 | unknown | 0/5 | nothing-left |  |  | full |
| A `⟦passes-at-base⟧ ⟦branch-repair⟧` step, left open in the ledger of a run an older skill started, still goes to `verdict-pin` on `AGAINST_UNMODIFIED: PASSES`, `⟦passes-at-base⟧` staying for the steps marked so ⟦passes-at-base⟧ ⟦criterion 3⟧ | 2 | 1 | 0 | 0 | 0 | 0 | 32 | 12 | 20 | 4945 | 221288 | 52556 | 0.20 | 173 | unknown | unknown | unknown |  |  | pin |
| On a red/green `⟦branch-repair⟧` step without `⟦passes-at-base⟧`, a revise of red whose report says `AGAINST_UNMODIFIED: PASSES` spends the attempt in `revise.sh <n> red`, with that reason in `.tdd/verify-red.reason`, and launches no `verdict-pin` ⟦criterion 3⟧ | 5 | 2 | 0 | 0 | 0 | 0 | 102 | 46 | 68 | 14070 | 1091611 | 182279 | 0.71 | 672 | unknown | 0/5 | nothing-left |  |  | full |
| When an extra-code step passes, `diff-step.sh` writes each `NOT_NEEDED:` behaviour with its reason as one bullet under the heading `## Extra code this run removed` at the end of the run's ledger `.tdd/issue-<n>.md`, the committed file a resume on any machine has, the ledger's marks neutralised in the text; the write goes into the step's own plan or tick commit, and the ledger's steps read as before ⟦criterion 4⟧ | 8 | 3 | 0 | 0 | 0 | 0 | 206 | 55 | 84 | 30082 | 1135733 | 278042 | 1.11 | 966 | unknown | 0/5 | nothing-left |  |  | full |
| When every behaviour of a passed extra-code step was answered `NEEDED:`, the ledger gets no `## Extra code this run removed` heading ⟦criterion 4⟧ | 5 | 2 | 0 | 0 | 0 | 0 | 66 | 30 | 50 | 9246 | 581919 | 157491 | 0.54 | 658 | unknown | 0/5 | nothing-left |  |  | full |
| When a second extra-code step of the run passes with a `NOT_NEEDED:` behaviour, its bullet joins the first one's under the one `## Extra code this run removed` heading of the ledger ⟦criterion 4⟧ | 5 | 2 | 0 | 0 | 0 | 0 | 107 | 39 | 72 | 13373 | 997679 | 187835 | 0.70 | 695 | unknown | 0/5 | nothing-left |  |  | full |
| `pr-body.sh` ends the run's marked part, after the moved-gaps and unchecked sections, with `## Extra code this run removed` and the bullets the ledger `issue-<n>.md` beside the body file holds under that heading, `<n>` read from the body's `Closes #<n>`; the case gives it no other file of the run, as after a resume on another machine ⟦criterion 4⟧ | 6 | 3 | 0 | 0 | 0 | 0 | 148 | 49 | 84 | 21343 | 1149629 | 207167 | 0.85 | 790 | unknown | 1/5 | nothing-structural |  |  | full |
| When the ledger beside the body file has no `## Extra code this run removed` heading, `pr-body.sh` writes no such section ⟦criterion 4⟧ | 2 | 1 | 0 | 0 | 0 | 0 | 32 | 11 | 22 | 4532 | 270802 | 56913 | 0.21 | 171 | unknown | unknown | unknown |  |  | pin |
| A second `pr-body.sh` write over a body that already holds the `## Extra code this run removed` section leaves that section there once ⟦criterion 4⟧ | 2 | 1 | 0 | 0 | 0 | 0 | 26 | 10 | 20 | 3637 | 219579 | 45589 | 0.17 | 215 | unknown | unknown | unknown |  |  | pin |
| `skills/tdd/SCRIPTS.md` (the entries of `verify-branch.sh`, `diff-step.sh`, `revise.sh`, `red-half.sh`, `pr-body.sh`, `build-develop-prompt.sh` and `build-verify-prompt.sh`), `skills/tdd/scripts/veri/README.md` (the same modules and `extra_code`) and `CONTEXT.md` (a glossary entry for the extra-code step, and **Rebuild pair** no longer appended by `verify-branch`) state the `NEEDED:` and `NOT_NEEDED:` lines, the one step per REJECT, the red/green steps it leads to, the Red that may not pass first and the pull request's section, and no sentence of these three files still says `verify-branch` appends a `⟦passes-at-base⟧` step, one step per line or a rebuild pair ⟦diff-checked⟧ ⟦criterion 4⟧ | 29 | 5 | 1 | 0 | 0 | 0 | 439 | 170 | 316 | 62249 | 3503422 | 643075 | 2.58 | 360 | unknown | unknown | unknown |  |  | full |
| apply the owed refactoring: Mysterious Name: Rename Variable — `TEST_QUALITY_SLOT` and its `{{TEST_QUALITY}}` placeholder also carry the redundant-case, retire-pins and extra-code fragments, so rename them to say they hold the diff step's kind-specific fragment; behaviour stays unchanged; a test file changes only to follow a name this refactoring moved or changed; no assertion line changes, not even to follow such a name; a refactoring that needs an assertion line changed is not started and nothing is committed ⟦owed-refactor⟧ ⟦diff-checked⟧ ⟦added⟧ ⟦criterion 4⟧ | 4 | 0 | 1 | 0 | 0 | 0 | 62 | 29 | 44 | 8585 | 764977 | 79721 | 0.36 | 321 | unknown | unknown | unknown |  |  | full |
| apply the owed refactoring: Leaky Scope: Move Statements into Function — move `INSIDE` in skills/tdd/scripts/veri/extra_code.py into `step`, its only user; behaviour stays unchanged; a test file changes only to follow a name this refactoring moved or changed; no assertion line changes, not even to follow such a name; a refactoring that needs an assertion line changed is not started and nothing is committed ⟦owed-refactor⟧ ⟦diff-checked⟧ ⟦added⟧ ⟦criterion 4⟧ | 2 | 1 | 0 | 0 | 0 | 0 | 22 | 11 | 20 | 2926 | 179029 | 40564 | 0.15 | 301 | n/a | n/a | n/a |  |  | full |
| apply the owed refactoring: Magic Literal: Replace Magic Literal — give the `⟦branch-repair⟧` mark one named constant beside `ledger.REPLACEMENT_MARK` and use it in `red_half.py`, `extra_code.py`, `diff_step.py`, `run_step.py` and `verify_branch.py`; behaviour stays unchanged; a test file changes only to follow a name this refactoring moved or changed; no assertion line changes, not even to follow such a name; a refactoring that needs an assertion line changed is not started and nothing is committed ⟦owed-refactor⟧ ⟦diff-checked⟧ ⟦added⟧ ⟦criterion 4⟧ | 2 | 1 | 0 | 0 | 0 | 0 | 57 | 24 | 42 | 8353 | 677258 | 81214 | 0.35 | 468 | n/a | n/a | n/a |  |  | full |
| fix the failure of the branch checks, `make test PY_SELECT='-m tree_audit'`: `skills/tdd/scripts/tests/py/unit/test_veri_interface_index.py` — FAILED `test_every_module_is_in_exactly_one_group_of_the_index` - AssertionError: modules in two groups: 'extra_code': ['Run state and journal', 'Conductors and operator tools']; `test_every_section_sits_in_the_group_that_lists_its_module` - AssertionError: sections outside their module's group: extra_code; `test_no_group_imports_against_the_directions_the_index_states` - AssertionError: imports against veri/README.md's directions: 'extra_code -> ledger'; `skills/tdd/scripts/veri/README.md` lists `extra_code` once, in one group whose stated directions allow its import of `ledger` and every import of it, with its section in that group; no behaviour changes and no case of that file is edited ⟦suite-repair⟧ ⟦criterion 4⟧ | 6 | 2 | 0 | 0 | 0 | 0 | 205 | 66 | 70 | 24701 | 1993895 | 619093 | 2.21 | 964 | unknown | 0/5 | nothing-left |  |  | full |
| fix the weak-assertion case skills/tdd/scripts/tests/py/unit/test_verify_branch.py::test_4707_an_unpinned_line_indented_or_written_as_a_backticked_bullet_is_still_named_by_a_branch_repair_step: If an indented or backticked-bullet `UNPINNED:` line stopped being recognised, the fallback fix step would still contain "a gear meshes", so the extra-code removal step could be lost unnoticed; edit only that case, no production code ⟦test-quality⟧ ⟦diff-checked⟧ ⟦added⟧ ⟦criterion 4⟧ | 2 | 1 | 0 | 0 | 0 | 0 | 39 | 17 | 26 | 5779 | 292285 | 55540 | 0.23 | 237 | n/a | n/a | n/a |  |  | full |
| fix the weak-assertion case skills/tdd/scripts/tests/py/unit/test_verify_branch.py::test_6569_a_reject_whose_reason_holds_an_unpinned_line_and_a_moved_gap_line_appends_a_step_for_the_unpinned_line_alone: If `UNPINNED:` lines were ignored when a `MOVED_GAP:` line shares the reason, the fallback step would still name the behaviour and omit the gap, so the case would pass; edit only that case, no production code ⟦test-quality⟧ ⟦diff-checked⟧ ⟦added⟧ ⟦criterion 4⟧ | 2 | 1 | 0 | 0 | 0 | 0 | 41 | 13 | 26 | 5662 | 328930 | 59819 | 0.24 | 382 | n/a | n/a | n/a |  |  | full |
| fix the weak-assertion case skills/tdd/scripts/tests/py/unit/test_verify_branch.py::test_6655_a_reject_whose_reason_holds_unpinned_lines_and_unchecked_lines_appends_steps_naming_the_unpinned_behaviours_alone: If `UNPINNED:` lines were ignored when `UNCHECKED:` lines share the reason, the fallback step (which drops `UNCHECKED:` lines) would satisfy all five checks; edit only that case, no production code ⟦test-quality⟧ ⟦diff-checked⟧ ⟦added⟧ ⟦criterion 4⟧ | 2 | 1 | 0 | 0 | 0 | 0 | 35 | 13 | 26 | 4359 | 258502 | 40915 | 0.17 | 230 | n/a | n/a | n/a |  |  | full |
| fix what verify-branch rejected: UNPINNED: `pr-body.sh` puts `## Extra code this run removed` last in the run's marked part, after `## Untested code this run only moved` and `## Behaviours the last review could not check` ⟦passes-at-base⟧ ⟦branch-repair⟧ ⟦criterion 4⟧ | 2 | 1 | 0 | 0 | 0 | 0 | 27 | 12 | 20 | 3918 | 208775 | 49925 | 0.18 | 179 | unknown | unknown | unknown |  |  | pin |
| fix what verify-branch rejected: UNPINNED: on the extra-code step, a report missing exactly one reasoned `NEEDED:` or `NOT_NEEDED:` line for a behaviour is a REJECT even with `diff` verification switched off ⟦passes-at-base⟧ ⟦branch-repair⟧ ⟦criterion 4⟧ | 2 | 1 | 0 | 0 | 0 | 0 | 44 | 18 | 24 | 6426 | 412247 | 86920 | 0.32 | 202 | unknown | unknown | unknown |  |  | pin |
| fix what verify-branch rejected: UNPINNED: when `add-ledger-step.sh` refuses the needed steps of a passed extra-code step, no `NOT_NEEDED:` bullet is written to the ledger ⟦passes-at-base⟧ ⟦branch-repair⟧ ⟦criterion 4⟧ | 2 | 1 | 0 | 0 | 0 | 0 | 47 | 19 | 34 | 5915 | 437899 | 57949 | 0.25 | 209 | unknown | unknown | unknown |  |  | pin |

The figure comparable across runs is turns, the same measurement on any model; dollars are not comparable, the same measurement only at the same VERI_MODEL, VERI_MODEL_DEVELOPER, VERI_MODEL_VERIFIER, VERI_MODEL_REVISE and VERI_MODEL_REVISE_GREEN.

#### By refactor pass

| step | pass | refactor | stopped | verdict | revise | wall s | $ |
| --- | ---: | ---: | --- | --- | ---: | ---: | ---: |
| On a REJECT with two `UNPINNED:` lines and rounds left, in a run with no `⟦replacement⟧` step, `verify-branch.sh` appends exactly one step, marked `⟦diff-checked⟧ ⟦branch-repair⟧`, whose text names both behaviours and opens with a phrase no other repair step has, and no `⟦passes-at-base⟧` step; the step's text is written by the new module `skills/tdd/scripts/veri/extra_code.py`, listed in `skills/tdd/scripts/veri/README.md` in this same step, and the template that wrote `⟦passes-at-base⟧ ⟦branch-repair⟧` steps is gone from `skills/tdd/scripts/veri/verify_branch.py`; a REJECT with no `UNPINNED:` line keeps the step it adds today, pinned by the committed case `test_6164_a_reject_with_no_unpinned_line_appends_one_diff_checked_branch_repair_step_without_passes_at_base` ⟦criterion 1⟧ | 1 | 0/5 | nothing-left | skipped | 0 | 22 | 0.11 |
| On the same REJECT in a run whose ledger holds a `⟦replacement⟧` step, `verify-branch.sh` appends that same one `⟦diff-checked⟧ ⟦branch-repair⟧` step, and no `⟦replacement⟧` step: the rebuild pair per line is gone from `skills/tdd/scripts/veri/verify_branch.py` ⟦criterion 1⟧ | 1 | 0/5 | nothing-left | skipped | 0 | 17 | 0.11 |
| On a REJECT whose only `UNPINNED:` line has no text after the colon, so that it names no behaviour, `verify-branch.sh` appends the step a REJECT with no `UNPINNED:` line adds, `fix what verify-branch rejected: …` carrying the reason ⟦criterion 1⟧ | 1 | 0/5 | nothing-left | skipped | 0 | 20 | 0.12 |
| A later REJECT whose `UNPINNED:` line names one of the several behaviours that a closed extra-code step (the one-step form of the steps above) names bails `branch-rejected` at once and appends no step, whether that behaviour was settled as needed or not; a REJECT naming a behaviour no closed step holds still appends its step, pinned by the committed `test_6607_…_no_closed_branch_repair_step_holds_…` case under the name the first step leaves it ⟦criterion 3⟧ | 1 | 0/5 | nothing-left | skipped | 0 | 24 | 0.10 |
| a behaviour whose own text contains `"; "`, named in a closed extra-code step beside other behaviours, is split by `extra_code.named`, so a later REJECT naming it appends a step instead of bailing | criterion 3: "A later REJECT naming a behaviour already settled either way bails `branch-rejected`" ⟦added⟧ ⟦criterion 3⟧ | 1 | 0/5 | nothing-left | skipped | 0 | 18 | 0.10 |
| `build-develop-prompt.sh` puts `skills/tdd/scripts/prompts/_develop-diff-extra-code.md` into the prompt of an extra-code step (one `extra_code` recognises by its opening phrase and its `⟦branch-repair⟧` mark), `diff` and `revise diff` alike, and into no other step's, a `⟦branch-repair⟧` step carrying a plain reason included; the fragment is created here from this issue's three requirement rows for it, and the same step adds its section, holding those rows, to `skills/tdd/scripts/prompts/REQUIREMENTS.md`, so the new prompt is a listed unit that only owes its grade until its skill-edit step; one case over both phases asserts whether the whole fragment is there, never its wording ⟦criterion 2⟧ | 1 | 0/5 | structural-owed | skipped | 0 | 17 | 0.11 |
| `build-verify-prompt.sh diff` puts `skills/tdd/scripts/prompts/_verify-diff-extra-code.md` into the prompt of an extra-code step and of no other step, a `⟦branch-repair⟧` step carrying a plain reason included; the fragment is created here from this issue's two requirement rows for it, and the same step adds its section, holding those rows, to `skills/tdd/scripts/prompts/REQUIREMENTS.md`, so the new prompt is a listed unit that only owes its grade until its skill-edit step; the case asserts whether the whole fragment is there, never its wording ⟦criterion 2⟧ | 1 | 0/5 | nothing-left | skipped | 0 | 23 | 0.12 |
| `diff-step.sh` rejects an extra-code step, before any verifier is launched, as a verify-diff REJECT `revise.sh <n> diff` takes up (exit 1, the reason in `.tdd/verify-diff.reason` naming the behaviour), when the report of its leaf does not hold exactly one line for a behaviour the step names, `NEEDED: <behaviour> | <why>` or `NOT_NEEDED: <behaviour> | <why>`, with a non-empty reason: one parametrized case over no line, two lines, one line of each kind and a line with no reason; the behaviour is compared with ledger marks, spacing, enclosing backticks and a leading `UNPINNED:` aside, and may itself hold a `|` ⟦criterion 2⟧ | 1 | 0/5 | nothing-left | skipped | 0 | 20 | 0.13 |
| When the leaf's report answers every behaviour of an extra-code step once with a reason, `diff-step.sh` launches `verdict-diff` with a `--step` text that still is that extra-code step's and also holds the report's `NEEDED:` and `NOT_NEEDED:` lines, since the verifier judges those lines as claims; nothing else of the report reaches it, and the wait record and the ledger keep the step's own text ⟦criterion 2⟧ | 1 | 0/5 | nothing-left | skipped | 0 | 21 | 0.12 |
| `revise.sh <n> diff` spends the attempt on an extra-code step, launching no verifier and leaving a reason that names the behaviour in `.tdd/verify-diff.reason`, when the revise leaf's own report does not hold exactly one `NEEDED:` or `NOT_NEEDED:` line with a reason for it ⟦criterion 2⟧ | 1 | 0/5 | nothing-left | skipped | 0 | 14 | 0.11 |
| When the revise leaf's report answers every behaviour of an extra-code step, `revise.sh <n> diff` launches `verdict-diff` with a `--step` text holding the lines of that revise report, not those of the first attempt's ⟦criterion 2⟧ | 1 | 0/5 | nothing-left | skipped | 0 | 20 | 0.12 |
| When an extra-code step passes, `diff-step.sh` appends, before the tick, one red/green step marked `⟦branch-repair⟧` alone (no `⟦diff-checked⟧`, `⟦replacement⟧` or `⟦passes-at-base⟧`) per behaviour its last leaf answered `NEEDED:`, in one `plan:` commit whose subject is not `plan: verify-branch repair step`, so `verify-branch.sh` counts no new repair round and `plan-reverify.sh` sees an amendment verify-plan has not judged; each step's text holds `what verify-branch rejected: <behaviour>`, as today's repair steps do; the case answers two of three behaviours `NEEDED:` and the third `NOT_NEEDED:`, which gets no step ⟦criterion 3⟧ | 1 | 0/5 | nothing-left | skipped | 0 | 24 | 0.14 |
| On a red/green `⟦branch-repair⟧` step, a develop-red report of `AGAINST_UNMODIFIED: PASSES` makes `red-half.sh` leave the Red as a rejected one for `revise.sh <n> red`, as a `⟦replacement⟧` step's is, and launch no `verdict-pin`; a report of `HOLDS`, which adds no test, stays as today ⟦criterion 3⟧ | 1 | 0/5 | nothing-left | skipped | 0 | 27 | 0.14 |
| On a red/green `⟦branch-repair⟧` step without `⟦passes-at-base⟧`, a revise of red whose report says `AGAINST_UNMODIFIED: PASSES` spends the attempt in `revise.sh <n> red`, with that reason in `.tdd/verify-red.reason`, and launches no `verdict-pin` ⟦criterion 3⟧ | 1 | 0/5 | nothing-left | skipped | 0 | 19 | 0.11 |
| When an extra-code step passes, `diff-step.sh` writes each `NOT_NEEDED:` behaviour with its reason as one bullet under the heading `## Extra code this run removed` at the end of the run's ledger `.tdd/issue-<n>.md`, the committed file a resume on any machine has, the ledger's marks neutralised in the text; the write goes into the step's own plan or tick commit, and the ledger's steps read as before ⟦criterion 4⟧ | 1 | 0/5 | nothing-left | skipped | 0 | 19 | 0.11 |
| When every behaviour of a passed extra-code step was answered `NEEDED:`, the ledger gets no `## Extra code this run removed` heading ⟦criterion 4⟧ | 1 | 0/5 | nothing-left | skipped | 0 | 22 | 0.14 |
| When a second extra-code step of the run passes with a `NOT_NEEDED:` behaviour, its bullet joins the first one's under the one `## Extra code this run removed` heading of the ledger ⟦criterion 4⟧ | 1 | 0/5 | nothing-left | skipped | 0 | 23 | 0.15 |
| `pr-body.sh` ends the run's marked part, after the moved-gaps and unchecked sections, with `## Extra code this run removed` and the bullets the ledger `issue-<n>.md` beside the body file holds under that heading, `<n>` read from the body's `Closes #<n>`; the case gives it no other file of the run, as after a resume on another machine ⟦criterion 4⟧ | 1 | 1/5 | nothing-structural | PASS | 0 | 116 | 0.21 |
| fix the failure of the branch checks, `make test PY_SELECT='-m tree_audit'`: `skills/tdd/scripts/tests/py/unit/test_veri_interface_index.py` — FAILED `test_every_module_is_in_exactly_one_group_of_the_index` - AssertionError: modules in two groups: 'extra_code': ['Run state and journal', 'Conductors and operator tools']; `test_every_section_sits_in_the_group_that_lists_its_module` - AssertionError: sections outside their module's group: extra_code; `test_no_group_imports_against_the_directions_the_index_states` - AssertionError: imports against veri/README.md's directions: 'extra_code -> ledger'; `skills/tdd/scripts/veri/README.md` lists `extra_code` once, in one group whose stated directions allow its import of `ledger` and every import of it, with its section in that group; no behaviour changes and no case of that file is edited ⟦suite-repair⟧ ⟦criterion 4⟧ | 1 | 0/5 | nothing-left | skipped | 0 | 19 | 0.08 |

#### Structural pass

Stopped: nothing-structural

#### Refactor totals

| step | passes | transforms | landed nothing | stopped |
| --- | ---: | ---: | ---: | --- |
| On a REJECT with two `UNPINNED:` lines and rounds left, in a run with no `⟦replacement⟧` step, `verify-branch.sh` appends exactly one step, marked `⟦diff-checked⟧ ⟦branch-repair⟧`, whose text names both behaviours and opens with a phrase no other repair step has, and no `⟦passes-at-base⟧` step; the step's text is written by the new module `skills/tdd/scripts/veri/extra_code.py`, listed in `skills/tdd/scripts/veri/README.md` in this same step, and the template that wrote `⟦passes-at-base⟧ ⟦branch-repair⟧` steps is gone from `skills/tdd/scripts/veri/verify_branch.py`; a REJECT with no `UNPINNED:` line keeps the step it adds today, pinned by the committed case `test_6164_a_reject_with_no_unpinned_line_appends_one_diff_checked_branch_repair_step_without_passes_at_base` ⟦criterion 1⟧ | 1 | 0 | 1 | nothing-left 1 |
| On the same REJECT in a run whose ledger holds a `⟦replacement⟧` step, `verify-branch.sh` appends that same one `⟦diff-checked⟧ ⟦branch-repair⟧` step, and no `⟦replacement⟧` step: the rebuild pair per line is gone from `skills/tdd/scripts/veri/verify_branch.py` ⟦criterion 1⟧ | 1 | 0 | 1 | nothing-left 1 |
| On a REJECT whose only `UNPINNED:` line has no text after the colon, so that it names no behaviour, `verify-branch.sh` appends the step a REJECT with no `UNPINNED:` line adds, `fix what verify-branch rejected: …` carrying the reason ⟦criterion 1⟧ | 1 | 0 | 1 | nothing-left 1 |
| A later REJECT whose `UNPINNED:` line names one of the several behaviours that a closed extra-code step (the one-step form of the steps above) names bails `branch-rejected` at once and appends no step, whether that behaviour was settled as needed or not; a REJECT naming a behaviour no closed step holds still appends its step, pinned by the committed `test_6607_…_no_closed_branch_repair_step_holds_…` case under the name the first step leaves it ⟦criterion 3⟧ | 1 | 0 | 1 | nothing-left 1 |
| a behaviour whose own text contains `"; "`, named in a closed extra-code step beside other behaviours, is split by `extra_code.named`, so a later REJECT naming it appends a step instead of bailing | criterion 3: "A later REJECT naming a behaviour already settled either way bails `branch-rejected`" ⟦added⟧ ⟦criterion 3⟧ | 1 | 0 | 1 | nothing-left 1 |
| `build-develop-prompt.sh` puts `skills/tdd/scripts/prompts/_develop-diff-extra-code.md` into the prompt of an extra-code step (one `extra_code` recognises by its opening phrase and its `⟦branch-repair⟧` mark), `diff` and `revise diff` alike, and into no other step's, a `⟦branch-repair⟧` step carrying a plain reason included; the fragment is created here from this issue's three requirement rows for it, and the same step adds its section, holding those rows, to `skills/tdd/scripts/prompts/REQUIREMENTS.md`, so the new prompt is a listed unit that only owes its grade until its skill-edit step; one case over both phases asserts whether the whole fragment is there, never its wording ⟦criterion 2⟧ | 1 | 0 | 1 | structural-owed 1 |
| `build-verify-prompt.sh diff` puts `skills/tdd/scripts/prompts/_verify-diff-extra-code.md` into the prompt of an extra-code step and of no other step, a `⟦branch-repair⟧` step carrying a plain reason included; the fragment is created here from this issue's two requirement rows for it, and the same step adds its section, holding those rows, to `skills/tdd/scripts/prompts/REQUIREMENTS.md`, so the new prompt is a listed unit that only owes its grade until its skill-edit step; the case asserts whether the whole fragment is there, never its wording ⟦criterion 2⟧ | 1 | 0 | 1 | nothing-left 1 |
| `diff-step.sh` rejects an extra-code step, before any verifier is launched, as a verify-diff REJECT `revise.sh <n> diff` takes up (exit 1, the reason in `.tdd/verify-diff.reason` naming the behaviour), when the report of its leaf does not hold exactly one line for a behaviour the step names, `NEEDED: <behaviour> | <why>` or `NOT_NEEDED: <behaviour> | <why>`, with a non-empty reason: one parametrized case over no line, two lines, one line of each kind and a line with no reason; the behaviour is compared with ledger marks, spacing, enclosing backticks and a leading `UNPINNED:` aside, and may itself hold a `|` ⟦criterion 2⟧ | 1 | 0 | 1 | nothing-left 1 |
| When the leaf's report answers every behaviour of an extra-code step once with a reason, `diff-step.sh` launches `verdict-diff` with a `--step` text that still is that extra-code step's and also holds the report's `NEEDED:` and `NOT_NEEDED:` lines, since the verifier judges those lines as claims; nothing else of the report reaches it, and the wait record and the ledger keep the step's own text ⟦criterion 2⟧ | 1 | 0 | 1 | nothing-left 1 |
| `revise.sh <n> diff` spends the attempt on an extra-code step, launching no verifier and leaving a reason that names the behaviour in `.tdd/verify-diff.reason`, when the revise leaf's own report does not hold exactly one `NEEDED:` or `NOT_NEEDED:` line with a reason for it ⟦criterion 2⟧ | 1 | 0 | 1 | nothing-left 1 |
| When the revise leaf's report answers every behaviour of an extra-code step, `revise.sh <n> diff` launches `verdict-diff` with a `--step` text holding the lines of that revise report, not those of the first attempt's ⟦criterion 2⟧ | 1 | 0 | 1 | nothing-left 1 |
| When an extra-code step passes, `diff-step.sh` appends, before the tick, one red/green step marked `⟦branch-repair⟧` alone (no `⟦diff-checked⟧`, `⟦replacement⟧` or `⟦passes-at-base⟧`) per behaviour its last leaf answered `NEEDED:`, in one `plan:` commit whose subject is not `plan: verify-branch repair step`, so `verify-branch.sh` counts no new repair round and `plan-reverify.sh` sees an amendment verify-plan has not judged; each step's text holds `what verify-branch rejected: <behaviour>`, as today's repair steps do; the case answers two of three behaviours `NEEDED:` and the third `NOT_NEEDED:`, which gets no step ⟦criterion 3⟧ | 1 | 0 | 1 | nothing-left 1 |
| On a red/green `⟦branch-repair⟧` step, a develop-red report of `AGAINST_UNMODIFIED: PASSES` makes `red-half.sh` leave the Red as a rejected one for `revise.sh <n> red`, as a `⟦replacement⟧` step's is, and launch no `verdict-pin`; a report of `HOLDS`, which adds no test, stays as today ⟦criterion 3⟧ | 1 | 0 | 1 | nothing-left 1 |
| On a red/green `⟦branch-repair⟧` step without `⟦passes-at-base⟧`, a revise of red whose report says `AGAINST_UNMODIFIED: PASSES` spends the attempt in `revise.sh <n> red`, with that reason in `.tdd/verify-red.reason`, and launches no `verdict-pin` ⟦criterion 3⟧ | 1 | 0 | 1 | nothing-left 1 |
| When an extra-code step passes, `diff-step.sh` writes each `NOT_NEEDED:` behaviour with its reason as one bullet under the heading `## Extra code this run removed` at the end of the run's ledger `.tdd/issue-<n>.md`, the committed file a resume on any machine has, the ledger's marks neutralised in the text; the write goes into the step's own plan or tick commit, and the ledger's steps read as before ⟦criterion 4⟧ | 1 | 0 | 1 | nothing-left 1 |
| When every behaviour of a passed extra-code step was answered `NEEDED:`, the ledger gets no `## Extra code this run removed` heading ⟦criterion 4⟧ | 1 | 0 | 1 | nothing-left 1 |
| When a second extra-code step of the run passes with a `NOT_NEEDED:` behaviour, its bullet joins the first one's under the one `## Extra code this run removed` heading of the ledger ⟦criterion 4⟧ | 1 | 0 | 1 | nothing-left 1 |
| `pr-body.sh` ends the run's marked part, after the moved-gaps and unchecked sections, with `## Extra code this run removed` and the bullets the ledger `issue-<n>.md` beside the body file holds under that heading, `<n>` read from the body's `Closes #<n>`; the case gives it no other file of the run, as after a resume on another machine ⟦criterion 4⟧ | 1 | 1 | 0 | nothing-structural 1 |
| fix the failure of the branch checks, `make test PY_SELECT='-m tree_audit'`: `skills/tdd/scripts/tests/py/unit/test_veri_interface_index.py` — FAILED `test_every_module_is_in_exactly_one_group_of_the_index` - AssertionError: modules in two groups: 'extra_code': ['Run state and journal', 'Conductors and operator tools']; `test_every_section_sits_in_the_group_that_lists_its_module` - AssertionError: sections outside their module's group: extra_code; `test_no_group_imports_against_the_directions_the_index_states` - AssertionError: imports against veri/README.md's directions: 'extra_code -> ledger'; `skills/tdd/scripts/veri/README.md` lists `extra_code` once, in one group whose stated directions allow its import of `ledger` and every import of it, with its section in that group; no behaviour changes and no case of that file is edited ⟦suite-repair⟧ ⟦criterion 4⟧ | 1 | 0 | 1 | nothing-left 1 |
| issue | 20 | ? | ? | nothing-left 17, nothing-structural 2, structural-owed 1 |

#### Test-command seconds, by tier

| tier | run 1 s | run 2 s | run 3 s | run 4 s | run 5 s | run 6 s | run 7 s | run 8 s | run 9 s | run 10 s | run 11 s | run 12 s | run 13 s | run 14 s | run 15 s | run 16 s | run 17 s | run 18 s | run 19 s | run 20 s | run 21 s | run 22 s | run 23 s | run 24 s | run 25 s | run 26 s | run 27 s | run 28 s | run 29 s | run 30 s | run 31 s | run 32 s | run 33 s | run 34 s | run 35 s | run 36 s | run 37 s | run 38 s | run 39 s | run 40 s | run 41 s | run 42 s | run 43 s | run 44 s | run 45 s | run 46 s | run 47 s | run 48 s | run 49 s | run 50 s | run 51 s | run 52 s | run 53 s | run 54 s | run 55 s | run 56 s | run 57 s | run 58 s | run 59 s | run 60 s | run 61 s | run 62 s | run 63 s | run 64 s | run 65 s | run 66 s | run 67 s | run 68 s | run 69 s | run 70 s | run 71 s | run 72 s | run 73 s | run 74 s | run 75 s | run 76 s | run 77 s | run 78 s | run 79 s | run 80 s | run 81 s | run 82 s | run 83 s | run 84 s | run 85 s | run 86 s | run 87 s | run 88 s | run 89 s | run 90 s | run 91 s | run 92 s | run 93 s | run 94 s | run 95 s | run 96 s | run 97 s | run 98 s | run 99 s | run 100 s | run 101 s | run 102 s | run 103 s | run 104 s | run 105 s | run 106 s | run 107 s | run 108 s | run 109 s | run 110 s | run 111 s | run 112 s | run 113 s | run 114 s | run 115 s | run 116 s | run 117 s | run 118 s | run 119 s | run 120 s | run 121 s | run 122 s | run 123 s | run 124 s | run 125 s | run 126 s | run 127 s | run 128 s | run 129 s | run 130 s | run 131 s | run 132 s | run 133 s | run 134 s | run 135 s | run 136 s | run 137 s | run 138 s | run 139 s | run 140 s | run 141 s | run 142 s | run 143 s | run 144 s | run 145 s | run 146 s | run 147 s | run 148 s | run 149 s | run 150 s | run 151 s | run 152 s | run 153 s | run 154 s | run 155 s | run 156 s | run 157 s | run 158 s | run 159 s | run 160 s | run 161 s | run 162 s |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| fast | 61 | 50 | 48 | 49 | 49 | 97 | 0 | 49 | 82 | 0 | 50 | 87 | 0 | 53 | 87 | 0 | 57 | 88 | 0 | 49 | 47 | 81 | 0 | 46 | 77 | 0 | 50 | 81 | 0 | 49 | 86 | 0 | 49 | 49 | 49 | 83 | 0 | 49 | 48 | 83 | 0 | 50 | 50 | 50 | 84 | 0 | 50 | 84 | 0 | 49 | 85 | 0 | 50 | 50 | 82 | 0 | 48 | 83 | 0 | 50 | 86 | 0 | 50 | 83 | 0 | 49 | 50 | 85 | 0 | 50 | 49 | 49 | 45 | 47 | 48 | 50 | 50 | 50 | 50 | 49 | 49 | 48 | 47 | 48 | 49 | 50 | 85 | 0 | 50 | 49 | 50 | 50 | 50 | 50 | 51 |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |
| changed | 12 | 10 | 11 | 12 | 11 | 12 | 11 | 12 | 0 | 10 | 10 | 11 | 12 | 11 | 11 | 12 | 12 | 13 | 0 | 13 | 11 | 12 | 13 | 0 | 14 | 12 | 12 | 13 | 0 | 11 | 11 | 22 | 22 | 82 | 22 | 11 | 11 | 22 | 43 | 23 | 11 | 11 | 38 | 210 | 38 | 11 | 11 | 38 | 38 | 210 | 38 | 11 | 11 | 21 | 21 | 22 | 153 | 22 | 11 | 11 | 19 | 19 | 98 | 0 | 11 | 11 | 11 | 11 | 40 | 39 | 202 | 40 | 42 | 209 | 42 | 11 | 12 | 12 | 12 | 11 | 22 | 11 | 11 | 11 | 11 | 17 | 16 | 97 | 17 | 11 | 11 | 11 | 11 | 10 | 21 | 150 | 0 | 11 | 11 | 22 | 151 | 22 | 12 | 11 | 22 | 148 | 21 | 7 | 7 | 11 | 10 | 20 | 0 | 10 | 11 | 7 | 7 | 28 | 88 | 87 | 36 | 34 | 18 | 20 | 18 | 36 | 37 | 35 | 36 | 20 | 20 | 21 | 19 | 17 | 16 | 4 | 37 | 13 | 13 | 12 | 18 | 19 | 34 | 88 | 51 | 53 | 98 | 5 | 5 | 7 | 8 | 0 | 5 | 11 | 11 | 10 | 97 | 11 | 11 | 8 | 11 | 11 |
| target | 3 | 3 | 3 | 3 | 3 | 3 | 3 | 0 | 3 | 3 | 3 | 3 | 3 | 3 | 3 | 0 | 3 | 3 | 3 | 3 | 3 | 3 | 3 | 3 | 3 | 3 | 4 | 3 | 3 | 2 |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |

#### Stages

| stage | runs | ok | failed | no answer | nothing | unended | wall s |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| preflight | 1 | 1 | 0 | 0 | 0 | 0 | 120 |
| baseline | 1 | 1 | 0 | 0 | 0 | 0 | 93 |
| plan | 1 | 1 | 0 | 0 | 0 | 0 | 194 |
| push | 63 | 63 | 0 | 0 | 0 | 0 | 132 |
| draft-pr | 1 | 1 | 0 | 0 | 0 | 0 | 2 |
| refactor-loop | 19 | 19 | 0 | 0 | 0 | 0 | 933 |
| rebase | 15 | 4 | 0 | 10 | 1 | 0 | 75 |
| structural | 1 | 1 | 0 | 0 | 0 | 0 | 1516 |
| branch-checks | 6 | 5 | 1 | 0 | 0 | 0 | 721 |

#### Total

| run | turns | input | output | cache read | cache creation | $ |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| total | 1461 | 2332 | 647333 | 35865375 | 7041423 | 34.29 (estimate) |

Not counted: the CI wait after readying and `pr-finish.sh`, which run after this report is committed.

#### Green rejects

| step | attempt | route | check | reason |
| --- | ---: | --- | ---: | --- |
| When an extra-code step passes, `diff-step.sh` appends, before the tick, one red/green step marked `⟦branch-repair⟧` alone (no `⟦diff-checked⟧`, `⟦replacement⟧` or `⟦passes-at-base⟧`) per behaviour its last leaf answered `NEEDED:`, in one `plan:` commit whose subject is not `plan: verify-branch repair step`, so `verify-branch.sh` counts no new repair round and `plan-reverify.sh` sees an amendment verify-plan has not judged; each step's text holds `what verify-branch rejected: <behaviour>`, as today's repair steps do; the case answers two of three behaviours `NEEDED:` and the third `NOT_NEEDED:`, which gets no step ⟦criterion 3⟧ | 1 | revise | 3 | All named tests are green, but when an extra-code step's behaviours are all `NOT_NEEDED:`, `append_needed` (skills/tdd/scripts/veri/diff_step.py:179-183) appends nothing, the `plan:` commit fails with nothing to commit, and the step stops with exit 1 before the tick (reproduced with real git). |

Green rejects by route: revise 1
Green rejects by check: 3 1, unnamed 0

#### Launch cost, by role

| role | model | leaves | first-turn cache creation | first-turn cache read | first-turn input |
| --- | --- | ---: | ---: | ---: | ---: |
| developer | claude-sonnet-5-6 | 99 | 1174829 | 640233 | 198 |
| verifier | claude-sonnet-5-6 | 71 | 821207 | 427026 | 142 |
| developer | claude-opus-5-6 | 3 | 53611 | 0 | 6 |
| grader | claude-sonnet-5-5 | 16 | 305436 | 68790 | 32 |
| author | claude-sonnet-5-6 | 4 | 112477 | 24908 | 8 |
| grader |  | 2 | 0 | 0 | 0 |

Gradings: 8, PASS 5, REJECT 3, cost $0.81, efforts default
