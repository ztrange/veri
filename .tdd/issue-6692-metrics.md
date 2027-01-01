### 📊 Metrics — issue 6692

Wall time for the issue: 5282 s, summed over the run's launches, without the time between them.
Seconds the machine was not running inside that span: 1 s, excluded from it.
Steps done: 7 of 7 planned.
GitHub calls: 174; largest kinds: GET repos/{owner}/{repo}/issues/{n} 26, GET repos/{owner}/{repo}/issues/{n}/comments?per_page={v}&page={v} 19, GET repos/{owner}/{repo}/pulls?state={v}&per_page={v}&head={v}&page={v} 18
Outcome: the run landed — its draft PR is https://github.com/ztrange/veri/pull/6729.
Lane: ready-for-agent
Codebase health: commit=e0063f41280faf7af8838f04d99da5b618236826 cores=4 unit_tests=15825 total_tests=19087 unit_seconds=199 functions=4192 functions_tested=3997 code_files=613 code_lines=61451 test_files=847 test_lines=300853 code_files_over=3 test_files_over=72 build_bytes=20241351 dependencies=10 dependencies_direct=5 full_seconds=483 full_source=ci
Rework: rejected=0.00 repairs=0.00 lost=0.00 conductor=0.00 total=7.70
Cost is every leaf of the run, and the conductor own spending.
Conductor own spending: $4.63 over 90 turns, in 3 sessions, on opus (estimate).
The Conductor own spending figure is estimated: the output tokens of a session without a result record are not yet known.
Conductor context: first turn 22147 tokens, largest 132706 tokens
Conductor context: first turn 22147 tokens, largest 167257 tokens
Conductor context: first turn 22147 tokens, largest 128021 tokens
The per-turn dollars are estimated: each turn's non-output usage priced, plus a share of the result record's remaining cost.

#### Conductor per turn

| turn | dollars | context |
| --- | ---: | ---: |
| 1 | $0.16 | 22147 |
| 2 | $0.03 | 23357 |
| 3 | $0.05 | 26689 |
| 4 | $0.17 | 45444 |
| 5 | $0.21 | 67367 |
| 6 | $0.23 | 92734 |
| 7 | $0.09 | 98984 |
| 8 | $0.09 | 105893 |
| 9 | $0.07 | 109084 |
| 10 | $0.05 | 111234 |
| 11 | $0.13 | 121971 |
| 12 | $0.05 | 123424 |
| 13 | $0.06 | 125180 |
| 14 | $0.07 | 128409 |
| 15 | $0.07 | 131830 |
| 16 | $0.05 | 132706 |
| 17 | $0.02 | 22147 |
| 18 | $0.03 | 23779 |
| 19 | $0.04 | 26766 |
| 20 | $0.19 | 47730 |
| 21 | $0.20 | 70093 |
| 22 | $0.08 | 75827 |
| 23 | $0.04 | 77705 |
| 24 | $0.06 | 81518 |
| 25 | $0.04 | 83236 |
| 26 | $0.06 | 86061 |
| 27 | $0.18 | 104412 |
| 28 | $0.04 | 106001 |
| 29 | $0.05 | 107431 |
| 30 | $0.06 | 110270 |
| 31 | $0.04 | 111305 |
| 32 | $0.07 | 115074 |
| 33 | $0.06 | 117804 |
| 34 | $0.05 | 119737 |
| 35 | $0.05 | 121130 |
| 36 | $0.30 | 154017 |
| 37 | $0.06 | 155283 |
| 38 | $0.07 | 159231 |
| 39 | $0.09 | 164399 |
| 40 | $0.07 | 167257 |
| 41 | $0.01 | 22147 |
| 42 | $0.04 | 27154 |
| 43 | $0.07 | 35770 |
| 44 | $0.11 | 48228 |
| 45 | $0.08 | 57215 |
| 46 | $0.08 | 65629 |
| 47 | $0.13 | 79834 |
| 48 | $0.11 | 91799 |
| 49 | $0.04 | 95035 |
| 50 | $0.03 | 95884 |
| 51 | $0.04 | 97890 |
| 52 | $0.13 | 111684 |
| 53 | $0.09 | 120579 |
| 54 | $0.04 | 122008 |
| 55 | $0.06 | 126196 |
| 56 | $0.04 | 128021 |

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
| between | 52 | 4.18 |
| plan | 1 | 0.09 |
| untimed | 34 | 0.00 |
| verify-diff | 1 | 0.30 |
| structural | 2 | 0.07 |

#### Conductor by kind of turn (estimated)

| kind | turns | output tokens | $ |
| --- | ---: | ---: | ---: |
| other | 54 | 30135 | 4.57 |
| next | 2 | 1613 | 0.06 |
| unseen | 34 | 0 | 0.00 |

Models requested: VERI_MODEL unset, VERI_MODEL_DEVELOPER unset, VERI_MODEL_VERIFIER unset, VERI_MODEL_REVISE unset, VERI_MODEL_REVISE_GREEN unset, VERI_EFFORT_VERIFIER unset; models that answered: claude-opus-5-6, claude-sonnet-5-6.

#### By phase

| phase | attempts | PASS | REJECT | kills | wall s | API s | turns | input | output | cache read | cache creation | $ |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| legacy | 1 | 0 | 0 | 0 | 30 | 16 | 4 | 8 | 1952 | 67120 | 33210 | 0.11 |
| plan | 2 | 2 | 0 | 0 | 79 | 69 | 15 | 20 | 10019 | 365071 | 110206 | 0.41 |
| seam | 1 | 0 | 0 | 0 | 17 | 15 | 5 | 8 | 1934 | 73336 | 24107 | 0.09 |
| surround | 2 | 1 | 0 | 0 | 99 | 71 | 14 | 26 | 10747 | 394612 | 61513 | 0.30 |
| red | 8 | 4 | 0 | 0 | 590 | 94 | 42 | 76 | 13170 | 618550 | 119293 | 0.49 |
| green | 8 | 4 | 0 | 0 | 547 | 89 | 44 | 80 | 12430 | 736759 | 145407 | 0.56 |
| refactor | 4 | 0 | 0 | 0 | 46 | 38 | 11 | 18 | 5438 | 116141 | 77078 | 0.26 |
| breaks | 1 | 0 | 0 | 0 | 10 | 7 | 2 | 4 | 1144 | 19049 | 13506 | 0.05 |
| migrate | 2 | 1 | 0 | 0 | 193 | 27 | 11 | 22 | 3952 | 213449 | 40811 | 0.16 |
| contract-b | 2 | 1 | 0 | 0 | 205 | 29 | 13 | 24 | 4143 | 219661 | 38003 | 0.16 |
| diff | 2 | 1 | 0 | 0 | 271 | 33 | 15 | 26 | 4185 | 237528 | 48390 | 0.19 |
| predicate | 1 | 0 | 0 | 0 | 6 | 4 | 3 | 6 | 667 | 41461 | 15638 | 0.05 |
| test-quality | 1 | 0 | 0 | 0 | 22 | 20 | 4 | 6 | 2870 | 46678 | 21366 | 0.09 |
| branch | 1 | 1 | 0 | 0 | 515 | 22 | 5 | 10 | 3504 | 65560 | 44128 | 0.15 |

#### By model

| role | model | attempts | PASS | REJECT | kills | wall s | API s | turns | input | output | cache read | cache creation | $ |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| developer | claude-sonnet-5-6 | 21 | 0 | 0 | 0 | 1042 | 314 | 114 | 208 | 44555 | 2042147 | 448003 | 1.77 |
| verifier | claude-sonnet-5-6 | 15 | 15 | 0 | 0 | 1588 | 220 | 74 | 126 | 31600 | 1172828 | 344653 | 1.30 |

#### Rework and waste, by phase

| phase | rework wall s | rework $ | waste wall s | waste $ |
| --- | ---: | ---: | ---: | ---: |
| legacy | 0 | 0.00 | 0 | 0.00 |
| plan | 0 | 0.00 | 0 | 0.00 |
| seam | 0 | 0.00 | 0 | 0.00 |
| surround | 0 | 0.00 | 0 | 0.00 |
| red | 0 | 0.00 | 0 | 0.00 |
| green | 0 | 0.00 | 0 | 0.00 |
| refactor | 0 | 0.00 | 0 | 0.00 |
| breaks | 0 | 0.00 | 0 | 0.00 |
| migrate | 0 | 0.00 | 0 | 0.00 |
| contract-b | 0 | 0.00 | 0 | 0.00 |
| diff | 0 | 0.00 | 0 | 0.00 |
| predicate | 0 | 0.00 | 0 | 0.00 |
| test-quality | 0 | 0.00 | 0 | 0.00 |
| branch | 0 | 0.00 | 0 | 0.00 |

#### By step

| step | attempts | PASS | REJECT | kills | retries | no-verdict | API s | turns | input | output | cache read | cache creation | $ | wall s | revise | refactor | stopped | crossed at | split | kind |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | --- | --- | --- | --- | --- | --- | --- |
| Surround `ConductorLog.take_line` in `skills/tdd/scripts/veri/metrics_sessions.py`, the region, through `main` of `skills/tdd/scripts/veri/metrics.py`, the entry point `metrics.sh` runs and outside the region, driven in-process on a journal and a `conductor-<n>.log` written under `tmp_path`: small cases in the new file `skills/tdd/scripts/tests/py/unit/test_conductor_log_line_pins.py` pin the conductor's spending, sessions and turns in the markdown report and under `--json` for a log whose valid records stand before and after a line that is not valid JSON (the `MOVED_GAP:` line of the issue), an empty line, a line that is valid JSON but not an object (a list, a number, a string, `null`), and a `result` record whose `total_cost_usd` is `NaN` after a priced turn, whose counting raises a `ValueError` that is swallowed today, the records after it still counted; no production change, and no case name holds the region's name ⟦phases: seam,surround⟧ ⟦criterion 3⟧ | 2 | 0 | 0 | 0 | 0 | 0 | 70 | 16 | 28 | 10434 | 423871 | 67940 | 0.32 | unknown | unknown | unknown | unknown |  |  | full |
| Surround `ConductorLog.take_line` in `skills/tdd/scripts/veri/metrics_sessions.py`, the region, through `main` of `skills/tdd/scripts/veri/metrics.py`, the entry point `metrics.sh` runs and outside the region, driven in-process on a journal and a `conductor-<n>.log` written under `tmp_path`: small cases in the new file `skills/tdd/scripts/tests/py/unit/test_conductor_log_line_pins.py` pin the conductor's spending, sessions and turns in the markdown report and under `--json` for a log whose valid records stand before and after a line that is not valid JSON (the `MOVED_GAP:` line of the issue), an empty line, a line that is valid JSON but not an object (a list, a number, a string, `null`), and a `result` record whose `total_cost_usd` is `NaN` after a priced turn, whose counting raises a `ValueError` that is swallowed today, the records after it still counted; no production change, and no case name holds the region's name ⟦phases: seam,surround⟧ ⟦criterion 3⟧ ⟂ seam done | 1 | 1 | 0 | 0 | 0 | 0 | 16 | 3 | 6 | 2247 | 44077 | 17680 | 0.07 | unknown | unknown | unknown | unknown |  |  | full |
| A new module `skills/tdd/scripts/veri/conductor_records.py`, written from scratch beside the old code, has a function `each_record(lines, take)` that calls `take` with the object each line of `lines` holds as JSON, in the order of the lines: one case of two lines holding two objects; a line that is not valid JSON, one that holds no object and a `take` that raises are the next three steps' work, and this step's code looks at none of them; the module is listed in `skills/tdd/scripts/veri/README.md` in the same step; the case, like every `conductor_records` case below, is small, calls the component itself and stands in the existing `skills/tdd/scripts/tests/py/unit/test_metrics_sessions.py`, importing `veri.conductor_records`, so that `unit/test_module_importers.py` stays green until the migrate step ⟦replacement⟧ ⟦criterion 1⟧ | 5 | 2 | 0 | 0 | 0 | 0 | 52 | 24 | 44 | 7403 | 381162 | 91221 | 0.34 | 572 | unknown | 0/5 | nothing-left |  |  | full |
| `conductor_records.each_record` skips a line that is not valid JSON and still gives `take` the valid lines after it: one case of a valid line, a broken line and a valid line, which fails when the broken line stops the reading or keeps the line after it from being taken; only the parse is guarded, a `ValueError` out of `take` being the last `conductor_records` step's work ⟦replacement⟧ ⟦criterion 2⟧ | 5 | 2 | 0 | 0 | 0 | 0 | 47 | 24 | 42 | 6909 | 341803 | 74006 | 0.29 | 484 | unknown | 0/5 | nothing-left |  |  | full |
| `conductor_records.each_record` never gives `take` a line that is valid JSON but not an object, and still gives it the object on the line after: one parametrized case over a list, a number, a string and `null`; a line that holds an object is pinned by the first `conductor_records` step ⟦replacement⟧ ⟦criterion 3⟧ | 5 | 2 | 0 | 0 | 0 | 0 | 57 | 26 | 44 | 8108 | 374583 | 90128 | 0.34 | 480 | unknown | 0/5 | nothing-left |  |  | full |
| `conductor_records.each_record` goes on to the next line when `take` raises a `ValueError` on a record, as the old code does for a `result` record whose cost is `NaN`: one case whose `take` raises on the first of two objects and is still given the second; a `take` that raises nothing is pinned by the first `conductor_records` step ⟦replacement⟧ ⟦criterion 3⟧ | 5 | 2 | 0 | 0 | 0 | 0 | 65 | 23 | 44 | 8618 | 373902 | 86423 | 0.34 | 488 | unknown | 0/5 | nothing-left |  |  | full |
| `conductor_sessions` in `skills/tdd/scripts/veri/metrics_sessions.py` reads its stream log with `conductor_records.each_record`, handing it the log's lines and the `take_record` of its `ConductorLog`; `ConductorLog.take_line` is deleted, with the imports only it used; the rest of the file is not changed, every figure `metrics.sh` prints for a conductor log stays what it was, and the pins stay unchanged and green ⟦phases: migrate, contract-b⟧ ⟦criterion 1⟧ | 1 | 0 | 0 | 0 | 0 | 0 | 7 | 2 | 4 | 1144 | 19049 | 13506 | 0.05 | unknown | unknown | unknown | unknown |  |  | full |
| `conductor_sessions` in `skills/tdd/scripts/veri/metrics_sessions.py` reads its stream log with `conductor_records.each_record`, handing it the log's lines and the `take_record` of its `ConductorLog`; `ConductorLog.take_line` is deleted, with the imports only it used; the rest of the file is not changed, every figure `metrics.sh` prints for a conductor log stays what it was, and the pins stay unchanged and green ⟦phases: migrate, contract-b⟧ ⟦criterion 1⟧ ⟂ proof done | 2 | 1 | 0 | 0 | 0 | 0 | 27 | 11 | 22 | 3952 | 213449 | 40811 | 0.16 | unknown | unknown | unknown | unknown |  |  | full |
| `conductor_sessions` in `skills/tdd/scripts/veri/metrics_sessions.py` reads its stream log with `conductor_records.each_record`, handing it the log's lines and the `take_record` of its `ConductorLog`; `ConductorLog.take_line` is deleted, with the imports only it used; the rest of the file is not changed, every figure `metrics.sh` prints for a conductor log stays what it was, and the pins stay unchanged and green ⟦phases: migrate, contract-b⟧ ⟦criterion 1⟧ ⟂ proof done ⟂ migrate done | 2 | 1 | 0 | 0 | 0 | 0 | 29 | 13 | 24 | 4143 | 219661 | 38003 | 0.16 | unknown | unknown | unknown | unknown |  |  | full |
| The pins of the replaced line reading, the file `skills/tdd/scripts/tests/py/unit/test_conductor_log_line_pins.py`, are deleted; no production file changes ⟦retire-pins⟧ ⟦diff-checked⟧ ⟦criterion 1⟧ | 4 | 1 | 0 | 0 | 0 | 0 | 57 | 22 | 38 | 7722 | 325667 | 85394 | 0.32 | 635 | unknown | unknown | unknown |  |  | full |

The figure comparable across runs is turns, the same measurement on any model; dollars are not comparable, the same measurement only at the same VERI_MODEL, VERI_MODEL_DEVELOPER, VERI_MODEL_VERIFIER, VERI_MODEL_REVISE and VERI_MODEL_REVISE_GREEN.

#### By refactor pass

| step | pass | refactor | stopped | verdict | revise | wall s | $ |
| --- | ---: | ---: | --- | --- | ---: | ---: | ---: |
| A new module `skills/tdd/scripts/veri/conductor_records.py`, written from scratch beside the old code, has a function `each_record(lines, take)` that calls `take` with the object each line of `lines` holds as JSON, in the order of the lines: one case of two lines holding two objects; a line that is not valid JSON, one that holds no object and a `take` that raises are the next three steps' work, and this step's code looks at none of them; the module is listed in `skills/tdd/scripts/veri/README.md` in the same step; the case, like every `conductor_records` case below, is small, calls the component itself and stands in the existing `skills/tdd/scripts/tests/py/unit/test_metrics_sessions.py`, importing `veri.conductor_records`, so that `unit/test_module_importers.py` stays green until the migrate step ⟦replacement⟧ ⟦criterion 1⟧ | 1 | 0/5 | nothing-left | skipped | 0 | 8 | 0.06 |
| `conductor_records.each_record` skips a line that is not valid JSON and still gives `take` the valid lines after it: one case of a valid line, a broken line and a valid line, which fails when the broken line stops the reading or keeps the line after it from being taken; only the parse is guarded, a `ValueError` out of `take` being the last `conductor_records` step's work ⟦replacement⟧ ⟦criterion 2⟧ | 1 | 0/5 | nothing-left | skipped | 0 | 10 | 0.05 |
| `conductor_records.each_record` never gives `take` a line that is valid JSON but not an object, and still gives it the object on the line after: one parametrized case over a list, a number, a string and `null`; a line that holds an object is pinned by the first `conductor_records` step ⟦replacement⟧ ⟦criterion 3⟧ | 1 | 0/5 | nothing-left | skipped | 0 | 11 | 0.07 |
| `conductor_records.each_record` goes on to the next line when `take` raises a `ValueError` on a record, as the old code does for a `result` record whose cost is `NaN`: one case whose `take` raises on the first of two objects and is still given the second; a `take` that raises nothing is pinned by the first `conductor_records` step ⟦replacement⟧ ⟦criterion 3⟧ | 1 | 0/5 | nothing-left | skipped | 0 | 17 | 0.07 |

#### Structural pass

| pass | refactor | stopped |
| --- | ---: | --- |
| issue | 0/10 | candidates-done |

#### Refactor totals

| step | passes | transforms | landed nothing | stopped |
| --- | ---: | ---: | ---: | --- |
| A new module `skills/tdd/scripts/veri/conductor_records.py`, written from scratch beside the old code, has a function `each_record(lines, take)` that calls `take` with the object each line of `lines` holds as JSON, in the order of the lines: one case of two lines holding two objects; a line that is not valid JSON, one that holds no object and a `take` that raises are the next three steps' work, and this step's code looks at none of them; the module is listed in `skills/tdd/scripts/veri/README.md` in the same step; the case, like every `conductor_records` case below, is small, calls the component itself and stands in the existing `skills/tdd/scripts/tests/py/unit/test_metrics_sessions.py`, importing `veri.conductor_records`, so that `unit/test_module_importers.py` stays green until the migrate step ⟦replacement⟧ ⟦criterion 1⟧ | 1 | 0 | 1 | nothing-left 1 |
| `conductor_records.each_record` skips a line that is not valid JSON and still gives `take` the valid lines after it: one case of a valid line, a broken line and a valid line, which fails when the broken line stops the reading or keeps the line after it from being taken; only the parse is guarded, a `ValueError` out of `take` being the last `conductor_records` step's work ⟦replacement⟧ ⟦criterion 2⟧ | 1 | 0 | 1 | nothing-left 1 |
| `conductor_records.each_record` never gives `take` a line that is valid JSON but not an object, and still gives it the object on the line after: one parametrized case over a list, a number, a string and `null`; a line that holds an object is pinned by the first `conductor_records` step ⟦replacement⟧ ⟦criterion 3⟧ | 1 | 0 | 1 | nothing-left 1 |
| `conductor_records.each_record` goes on to the next line when `take` raises a `ValueError` on a record, as the old code does for a `result` record whose cost is `NaN`: one case whose `take` raises on the first of two objects and is still given the second; a `take` that raises nothing is pinned by the first `conductor_records` step ⟦replacement⟧ ⟦criterion 3⟧ | 1 | 0 | 1 | nothing-left 1 |
| issue | 5 | 0 | 5 | candidates-done 1, nothing-left 4 |

#### Test-command seconds, by tier

| tier | run 1 s | run 2 s | run 3 s | run 4 s | run 5 s | run 6 s | run 7 s | run 8 s | run 9 s | run 10 s | run 11 s | run 12 s | run 13 s | run 14 s | run 15 s | run 16 s | run 17 s | run 18 s | run 19 s | run 20 s | run 21 s | run 22 s | run 23 s | run 24 s | run 25 s | run 26 s | run 27 s | run 28 s |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| changed | 3 | 11 | 11 | 11 | 14 | 14 | 0 | 13 | 11 | 11 | 12 | 0 | 11 | 11 | 12 | 12 | 0 | 12 | 11 | 12 | 12 | 0 | 35 | 33 | 39 | 33 | 11 | 38 |
| target | 3 | 2 | 3 | 3 | 3 |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |
| fast | 87 | 116 | 0 | 86 | 114 | 0 | 88 | 107 | 0 | 88 | 104 | 0 | 90 | 95 | 92 | 90 |  |  |  |  |  |  |  |  |  |  |  |  |

#### Stages

| stage | runs | ok | failed | no answer | nothing | unended | wall s |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| preflight | 3 | 3 | 0 | 0 | 0 | 0 | 288 |
| baseline | 3 | 3 | 0 | 0 | 0 | 0 | 223 |
| plan | 1 | 1 | 0 | 0 | 0 | 0 | 23 |
| push | 17 | 17 | 0 | 0 | 0 | 0 | 33 |
| draft-pr | 1 | 1 | 0 | 0 | 0 | 0 | 2 |
| rebase | 5 | 1 | 0 | 2 | 2 | 0 | 9 |
| refactor-loop | 4 | 4 | 0 | 0 | 0 | 0 | 117 |
| structural | 1 | 1 | 0 | 0 | 0 | 0 | 22 |
| branch-checks | 2 | 2 | 0 | 0 | 0 | 0 | 274 |

#### Total

| run | turns | input | output | cache read | cache creation | $ |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| total | 262 | 416 | 107598 | 6816551 | 1065664 | 7.70 (estimate) |

Not counted: the CI wait after readying and `pr-finish.sh`, which run after this report is committed.

Green rejects by route: none

#### Launch cost, by role

| role | model | leaves | first-turn cache creation | first-turn cache read | first-turn input |
| --- | --- | ---: | ---: | ---: | ---: |
| developer | claude-sonnet-5-6 | 21 | 185315 | 132260 | 42 |
| verifier | claude-sonnet-5-6 | 15 | 156865 | 92582 | 30 |
