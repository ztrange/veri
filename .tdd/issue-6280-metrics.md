### 📊 Metrics — issue 6280

Wall time for the issue: 3614 s, summed over the run's launches, without the time between them.
Seconds the machine was not running inside that span: 0 s, excluded from it.
Steps done: 4 of 4 planned.
Outcome: the run landed — its draft PR is https://github.com/ztrange/veri/pull/6386.
Lane: ready-for-agent
Cost is every leaf of the run, and the conductor own spending.
Conductor own spending: $7.54 over 63 turns, in 2 sessions, on opus (estimate).
The Conductor own spending figure is estimated: the output tokens of a session without a result record are not yet known.
Conductor context: first turn 22009 tokens, largest 216661 tokens
Conductor context: first turn 22009 tokens, largest 123139 tokens
The per-turn dollars are estimated: each turn's non-output usage priced, plus a share of the result record's remaining cost.

#### Conductor per turn

| turn | dollars | context |
| --- | ---: | ---: |
| 1 | $0.21 | 22009 |
| 2 | $-0.18 | 25326 |
| 3 | $-0.21 | 27913 |
| 4 | $-0.18 | 30927 |
| 5 | $0.09 | 42835 |
| 6 | $0.42 | 65185 |
| 7 | $0.26 | 81144 |
| 8 | $0.36 | 99850 |
| 9 | $-0.06 | 103115 |
| 10 | $0.05 | 110228 |
| 11 | $0.25 | 123686 |
| 12 | $0.09 | 131007 |
| 13 | $0.01 | 135288 |
| 14 | $-0.06 | 137291 |
| 15 | $0.03 | 141847 |
| 16 | $-0.02 | 144595 |
| 17 | $0.04 | 149319 |
| 18 | $0.00 | 152311 |
| 19 | $0.39 | 168355 |
| 20 | $0.43 | 184544 |
| 21 | $0.38 | 198644 |
| 22 | $0.07 | 201789 |
| 23 | $0.09 | 205149 |
| 24 | $0.18 | 211362 |
| 25 | $0.12 | 215236 |
| 26 | $0.05 | 216661 |
| 27 | $0.03 | 22009 |
| 28 | $0.19 | 27106 |
| 29 | $0.14 | 30529 |
| 30 | $0.63 | 49902 |
| 31 | $0.24 | 55288 |
| 32 | $0.14 | 57027 |
| 33 | $0.20 | 60873 |
| 34 | $0.79 | 84254 |
| 35 | $0.28 | 89397 |
| 36 | $0.16 | 90294 |
| 37 | $0.20 | 92407 |
| 38 | $0.41 | 101471 |
| 39 | $0.21 | 103382 |
| 40 | $0.20 | 104937 |
| 41 | $0.67 | 121917 |
| 42 | $0.22 | 123139 |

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
| between | 35 | 5.63 |
| plan | 5 | 1.03 |
| untimed | 21 | 0.00 |
| verify-branch | 2 | 0.87 |

Models requested: VERI_MODEL unset, VERI_MODEL_DEVELOPER unset, VERI_MODEL_VERIFIER unset, VERI_MODEL_REVISE unset, VERI_MODEL_REVISE_GREEN unset, VERI_EFFORT_VERIFIER unset; models that answered: claude-opus-5-6, claude-sonnet-5-6.

#### By phase

| phase | attempts | PASS | REJECT | kills | wall s | API s | turns | input | output | cache read | cache creation | $ |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| plan | 1 | 1 | 0 | 0 | 64 | 35 | 9 | 10 | 5321 | 225396 | 82547 | 0.28 |
| expand | 2 | 1 | 0 | 0 | 284 | 54 | 18 | 28 | 8550 | 343849 | 54575 | 0.26 |
| cover-new | 2 | 1 | 0 | 0 | 172 | 58 | 18 | 30 | 9174 | 397455 | 76493 | 0.32 |
| dual-stub | 2 | 1 | 0 | 0 | 193 | 37 | 16 | 30 | 5426 | 281570 | 38085 | 0.18 |
| migrate | 2 | 1 | 0 | 0 | 263 | 27 | 13 | 24 | 3967 | 212571 | 35102 | 0.15 |
| contract-a | 2 | 1 | 0 | 0 | 149 | 50 | 17 | 28 | 8029 | 374544 | 65029 | 0.28 |
| contract-b | 2 | 1 | 0 | 0 | 247 | 27 | 13 | 22 | 4222 | 204510 | 38891 | 0.16 |
| diff | 4 | 2 | 0 | 0 | 547 | 63 | 29 | 52 | 9222 | 510886 | 83684 | 0.35 |
| test-quality | 1 | 0 | 0 | 0 | 51 | 49 | 16 | 14 | 7445 | 737773 | 203402 | 0.66 |
| branch | 1 | 1 | 0 | 0 | 609 | 26 | 7 | 14 | 3880 | 130330 | 54310 | 0.19 |

#### By model

| role | model | attempts | PASS | REJECT | kills | wall s | API s | turns | input | output | cache read | cache creation | $ |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| verifier | claude-sonnet-5-6 | 10 | 10 | 0 | 0 | 1746 | 196 | 75 | 122 | 29022 | 1287482 | 302040 | 1.17 |
| developer | claude-sonnet-5-6 | 9 | 0 | 0 | 0 | 833 | 230 | 81 | 130 | 36214 | 2131402 | 430078 | 1.65 |

#### Rework and waste, by phase

| phase | rework wall s | rework $ | waste wall s | waste $ |
| --- | ---: | ---: | ---: | ---: |
| plan | 0 | 0.00 | 0 | 0.00 |
| expand | 0 | 0.00 | 284 | 0.26 |
| cover-new | 0 | 0.00 | 172 | 0.32 |
| dual-stub | 0 | 0.00 | 193 | 0.18 |
| migrate | 0 | 0.00 | 263 | 0.15 |
| contract-a | 0 | 0.00 | 149 | 0.28 |
| contract-b | 0 | 0.00 | 247 | 0.16 |
| diff | 0 | 0.00 | 0 | 0.00 |
| test-quality | 0 | 0.00 | 0 | 0.00 |
| branch | 0 | 0.00 | 0 | 0.00 |

#### By step

| step | attempts | PASS | REJECT | kills | retries | no-verdict | API s | turns | input | output | cache read | cache creation | $ | wall s | revise | refactor | stopped | crossed at | split | kind |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | --- | --- | --- | --- | --- | --- | --- |
| Introduce Parameter Object: in `skills/tdd/scripts/veri/supervise.py` the values of one launch reach `attempt_once` and `trap` as one object, the `Launch` the module already has, so they are called `attempt_once(holder, launch, preexec)` and `trap(holder, launch, ignored, on_exit=lambda: None)`: `attempt_once` reads the name, command, log, exit-code file (`rcfile`), environment and watch from the `Launch`, `trap` its `exitfile` and its watch's `kill_poll`, and `run_attempts` hands a retry a copy of the plan's `Launch` with the retry's command, environment and watch, while the events, the preserved attempt and the exit report keep reading the plan's own; the old interface is the separate parameters `name`, `cmd`, `log`, `rcfile`, `leaf_env` and `watch` of `attempt_once` and `exitfile` and `kill_poll` of `trap`: during expand the old calls still work beside the new ones, a `Launch` as the second argument telling them apart, cover-new calls both functions directly with a `Launch`, dual-stub makes the `attempt_once` stub of `leaf_model_chain` in `test_supervise_process.py`, the one stub that names the old parameters, accept both calls, migrate moves the product callers (`run_attempts` and `main`), contract-a re-points every remaining old-style call and stub in `test_supervise_process.py`, `unit/test_supervise.py` and `unit/test_supervise_launch_failure.py` with no assertion changed and no case removed or renamed, and contract-b drops the old parameters and the code telling the calls apart; `tolerated` stays as it is, and exit codes, stderr, files, events and signal handling are unchanged; predicate, false before and true after: `python3 -c 'import ast; s = open("skills/tdd/scripts/veri/supervise.py").read(); raise SystemExit(any(len(f.args.posonlyargs + f.args.args + f.args.kwonlyargs) > 4 for f in ast.walk(ast.parse(s)) if isinstance(f, (ast.FunctionDef, ast.AsyncFunctionDef, ast.Lambda))))' && grep -qE '^def attempt_once\(holder, launch, preexec\):' skills/tdd/scripts/veri/supervise.py && grep -qE '^def trap\(holder, launch, ignored, on_exit=lambda: None\):' skills/tdd/scripts/veri/supervise.py` ⟦phases: expand, cover-new, dual-stub, migrate, contract-a, contract-b⟧ ⟦criterion 1⟧ | 2 | 1 | 0 | 0 | 0 | 0 | 54 | 18 | 28 | 8550 | 343849 | 54575 | 0.26 | unknown | unknown | unknown | unknown |  |  | full |
| Introduce Parameter Object: in `skills/tdd/scripts/veri/supervise.py` the values of one launch reach `attempt_once` and `trap` as one object, the `Launch` the module already has, so they are called `attempt_once(holder, launch, preexec)` and `trap(holder, launch, ignored, on_exit=lambda: None)`: `attempt_once` reads the name, command, log, exit-code file (`rcfile`), environment and watch from the `Launch`, `trap` its `exitfile` and its watch's `kill_poll`, and `run_attempts` hands a retry a copy of the plan's `Launch` with the retry's command, environment and watch, while the events, the preserved attempt and the exit report keep reading the plan's own; the old interface is the separate parameters `name`, `cmd`, `log`, `rcfile`, `leaf_env` and `watch` of `attempt_once` and `exitfile` and `kill_poll` of `trap`: during expand the old calls still work beside the new ones, a `Launch` as the second argument telling them apart, cover-new calls both functions directly with a `Launch`, dual-stub makes the `attempt_once` stub of `leaf_model_chain` in `test_supervise_process.py`, the one stub that names the old parameters, accept both calls, migrate moves the product callers (`run_attempts` and `main`), contract-a re-points every remaining old-style call and stub in `test_supervise_process.py`, `unit/test_supervise.py` and `unit/test_supervise_launch_failure.py` with no assertion changed and no case removed or renamed, and contract-b drops the old parameters and the code telling the calls apart; `tolerated` stays as it is, and exit codes, stderr, files, events and signal handling are unchanged; predicate, false before and true after: `python3 -c 'import ast; s = open("skills/tdd/scripts/veri/supervise.py").read(); raise SystemExit(any(len(f.args.posonlyargs + f.args.args + f.args.kwonlyargs) > 4 for f in ast.walk(ast.parse(s)) if isinstance(f, (ast.FunctionDef, ast.AsyncFunctionDef, ast.Lambda))))' && grep -qE '^def attempt_once\(holder, launch, preexec\):' skills/tdd/scripts/veri/supervise.py && grep -qE '^def trap\(holder, launch, ignored, on_exit=lambda: None\):' skills/tdd/scripts/veri/supervise.py` ⟦phases: expand, cover-new, dual-stub, migrate, contract-a, contract-b⟧ ⟦criterion 1⟧ ⟂ expand done | 2 | 1 | 0 | 0 | 0 | 0 | 58 | 18 | 30 | 9174 | 397455 | 76493 | 0.32 | unknown | unknown | unknown | unknown |  |  | full |
| Introduce Parameter Object: in `skills/tdd/scripts/veri/supervise.py` the values of one launch reach `attempt_once` and `trap` as one object, the `Launch` the module already has, so they are called `attempt_once(holder, launch, preexec)` and `trap(holder, launch, ignored, on_exit=lambda: None)`: `attempt_once` reads the name, command, log, exit-code file (`rcfile`), environment and watch from the `Launch`, `trap` its `exitfile` and its watch's `kill_poll`, and `run_attempts` hands a retry a copy of the plan's `Launch` with the retry's command, environment and watch, while the events, the preserved attempt and the exit report keep reading the plan's own; the old interface is the separate parameters `name`, `cmd`, `log`, `rcfile`, `leaf_env` and `watch` of `attempt_once` and `exitfile` and `kill_poll` of `trap`: during expand the old calls still work beside the new ones, a `Launch` as the second argument telling them apart, cover-new calls both functions directly with a `Launch`, dual-stub makes the `attempt_once` stub of `leaf_model_chain` in `test_supervise_process.py`, the one stub that names the old parameters, accept both calls, migrate moves the product callers (`run_attempts` and `main`), contract-a re-points every remaining old-style call and stub in `test_supervise_process.py`, `unit/test_supervise.py` and `unit/test_supervise_launch_failure.py` with no assertion changed and no case removed or renamed, and contract-b drops the old parameters and the code telling the calls apart; `tolerated` stays as it is, and exit codes, stderr, files, events and signal handling are unchanged; predicate, false before and true after: `python3 -c 'import ast; s = open("skills/tdd/scripts/veri/supervise.py").read(); raise SystemExit(any(len(f.args.posonlyargs + f.args.args + f.args.kwonlyargs) > 4 for f in ast.walk(ast.parse(s)) if isinstance(f, (ast.FunctionDef, ast.AsyncFunctionDef, ast.Lambda))))' && grep -qE '^def attempt_once\(holder, launch, preexec\):' skills/tdd/scripts/veri/supervise.py && grep -qE '^def trap\(holder, launch, ignored, on_exit=lambda: None\):' skills/tdd/scripts/veri/supervise.py` ⟦phases: expand, cover-new, dual-stub, migrate, contract-a, contract-b⟧ ⟦criterion 1⟧ ⟂ expand done ⟂ cover-new done | 2 | 1 | 0 | 0 | 0 | 0 | 37 | 16 | 30 | 5426 | 281570 | 38085 | 0.18 | unknown | unknown | unknown | unknown |  |  | full |
| Introduce Parameter Object: in `skills/tdd/scripts/veri/supervise.py` the values of one launch reach `attempt_once` and `trap` as one object, the `Launch` the module already has, so they are called `attempt_once(holder, launch, preexec)` and `trap(holder, launch, ignored, on_exit=lambda: None)`: `attempt_once` reads the name, command, log, exit-code file (`rcfile`), environment and watch from the `Launch`, `trap` its `exitfile` and its watch's `kill_poll`, and `run_attempts` hands a retry a copy of the plan's `Launch` with the retry's command, environment and watch, while the events, the preserved attempt and the exit report keep reading the plan's own; the old interface is the separate parameters `name`, `cmd`, `log`, `rcfile`, `leaf_env` and `watch` of `attempt_once` and `exitfile` and `kill_poll` of `trap`: during expand the old calls still work beside the new ones, a `Launch` as the second argument telling them apart, cover-new calls both functions directly with a `Launch`, dual-stub makes the `attempt_once` stub of `leaf_model_chain` in `test_supervise_process.py`, the one stub that names the old parameters, accept both calls, migrate moves the product callers (`run_attempts` and `main`), contract-a re-points every remaining old-style call and stub in `test_supervise_process.py`, `unit/test_supervise.py` and `unit/test_supervise_launch_failure.py` with no assertion changed and no case removed or renamed, and contract-b drops the old parameters and the code telling the calls apart; `tolerated` stays as it is, and exit codes, stderr, files, events and signal handling are unchanged; predicate, false before and true after: `python3 -c 'import ast; s = open("skills/tdd/scripts/veri/supervise.py").read(); raise SystemExit(any(len(f.args.posonlyargs + f.args.args + f.args.kwonlyargs) > 4 for f in ast.walk(ast.parse(s)) if isinstance(f, (ast.FunctionDef, ast.AsyncFunctionDef, ast.Lambda))))' && grep -qE '^def attempt_once\(holder, launch, preexec\):' skills/tdd/scripts/veri/supervise.py && grep -qE '^def trap\(holder, launch, ignored, on_exit=lambda: None\):' skills/tdd/scripts/veri/supervise.py` ⟦phases: expand, cover-new, dual-stub, migrate, contract-a, contract-b⟧ ⟦criterion 1⟧ ⟂ expand done ⟂ cover-new done ⟂ dual-stub done | 2 | 1 | 0 | 0 | 0 | 0 | 27 | 13 | 24 | 3967 | 212571 | 35102 | 0.15 | unknown | unknown | unknown | unknown |  |  | full |
| Introduce Parameter Object: in `skills/tdd/scripts/veri/supervise.py` the values of one launch reach `attempt_once` and `trap` as one object, the `Launch` the module already has, so they are called `attempt_once(holder, launch, preexec)` and `trap(holder, launch, ignored, on_exit=lambda: None)`: `attempt_once` reads the name, command, log, exit-code file (`rcfile`), environment and watch from the `Launch`, `trap` its `exitfile` and its watch's `kill_poll`, and `run_attempts` hands a retry a copy of the plan's `Launch` with the retry's command, environment and watch, while the events, the preserved attempt and the exit report keep reading the plan's own; the old interface is the separate parameters `name`, `cmd`, `log`, `rcfile`, `leaf_env` and `watch` of `attempt_once` and `exitfile` and `kill_poll` of `trap`: during expand the old calls still work beside the new ones, a `Launch` as the second argument telling them apart, cover-new calls both functions directly with a `Launch`, dual-stub makes the `attempt_once` stub of `leaf_model_chain` in `test_supervise_process.py`, the one stub that names the old parameters, accept both calls, migrate moves the product callers (`run_attempts` and `main`), contract-a re-points every remaining old-style call and stub in `test_supervise_process.py`, `unit/test_supervise.py` and `unit/test_supervise_launch_failure.py` with no assertion changed and no case removed or renamed, and contract-b drops the old parameters and the code telling the calls apart; `tolerated` stays as it is, and exit codes, stderr, files, events and signal handling are unchanged; predicate, false before and true after: `python3 -c 'import ast; s = open("skills/tdd/scripts/veri/supervise.py").read(); raise SystemExit(any(len(f.args.posonlyargs + f.args.args + f.args.kwonlyargs) > 4 for f in ast.walk(ast.parse(s)) if isinstance(f, (ast.FunctionDef, ast.AsyncFunctionDef, ast.Lambda))))' && grep -qE '^def attempt_once\(holder, launch, preexec\):' skills/tdd/scripts/veri/supervise.py && grep -qE '^def trap\(holder, launch, ignored, on_exit=lambda: None\):' skills/tdd/scripts/veri/supervise.py` ⟦phases: expand, cover-new, dual-stub, migrate, contract-a, contract-b⟧ ⟦criterion 1⟧ ⟂ expand done ⟂ cover-new done ⟂ dual-stub done ⟂ migrate done | 2 | 1 | 0 | 0 | 0 | 0 | 50 | 17 | 28 | 8029 | 374544 | 65029 | 0.28 | unknown | unknown | unknown | unknown |  |  | full |
| Introduce Parameter Object: in `skills/tdd/scripts/veri/supervise.py` the values of one launch reach `attempt_once` and `trap` as one object, the `Launch` the module already has, so they are called `attempt_once(holder, launch, preexec)` and `trap(holder, launch, ignored, on_exit=lambda: None)`: `attempt_once` reads the name, command, log, exit-code file (`rcfile`), environment and watch from the `Launch`, `trap` its `exitfile` and its watch's `kill_poll`, and `run_attempts` hands a retry a copy of the plan's `Launch` with the retry's command, environment and watch, while the events, the preserved attempt and the exit report keep reading the plan's own; the old interface is the separate parameters `name`, `cmd`, `log`, `rcfile`, `leaf_env` and `watch` of `attempt_once` and `exitfile` and `kill_poll` of `trap`: during expand the old calls still work beside the new ones, a `Launch` as the second argument telling them apart, cover-new calls both functions directly with a `Launch`, dual-stub makes the `attempt_once` stub of `leaf_model_chain` in `test_supervise_process.py`, the one stub that names the old parameters, accept both calls, migrate moves the product callers (`run_attempts` and `main`), contract-a re-points every remaining old-style call and stub in `test_supervise_process.py`, `unit/test_supervise.py` and `unit/test_supervise_launch_failure.py` with no assertion changed and no case removed or renamed, and contract-b drops the old parameters and the code telling the calls apart; `tolerated` stays as it is, and exit codes, stderr, files, events and signal handling are unchanged; predicate, false before and true after: `python3 -c 'import ast; s = open("skills/tdd/scripts/veri/supervise.py").read(); raise SystemExit(any(len(f.args.posonlyargs + f.args.args + f.args.kwonlyargs) > 4 for f in ast.walk(ast.parse(s)) if isinstance(f, (ast.FunctionDef, ast.AsyncFunctionDef, ast.Lambda))))' && grep -qE '^def attempt_once\(holder, launch, preexec\):' skills/tdd/scripts/veri/supervise.py && grep -qE '^def trap\(holder, launch, ignored, on_exit=lambda: None\):' skills/tdd/scripts/veri/supervise.py` ⟦phases: expand, cover-new, dual-stub, migrate, contract-a, contract-b⟧ ⟦criterion 1⟧ ⟂ expand done ⟂ cover-new done ⟂ dual-stub done ⟂ migrate done ⟂ contract-a done | 2 | 1 | 0 | 0 | 0 | 0 | 27 | 13 | 22 | 4222 | 204510 | 38891 | 0.16 | unknown | unknown | unknown | unknown |  |  | full |
| Every caller and test is re-pointed and no test's assertion changes: across the branch's diff no call of `supervise.attempt_once` or `supervise.trap` passes the launch's values as separate arguments, and the edits to test cases that existed at the branch base only re-point how the two functions are called or stubbed, no such case removed or renamed and none of its assertions changed ⟦diff-checked⟧ ⟦criterion 2⟧ | 3 | 1 | 0 | 0 | 0 | 0 | 81 | 31 | 42 | 11982 | 1034689 | 253706 | 0.86 | 452 | unknown | unknown | unknown |  |  | full |
| fix the implementation-coupled case skills/tdd/scripts/tests/py/test_supervise_process.py::test_cli_launches_when_the_recorded_leaf_is_gone_or_finished_under_the_same_name_or_another_and_a_verify_green_from_inside_a_live_verdict_green_supervision_471: the expected `leaf.owner` start time is computed with `veri.pid_file.ps_field`, the same helper `supervise` uses to write that file; edit only that case, change no assertion and no production code ⟦test-quality⟧ ⟦diff-checked⟧ ⟦added⟧ ⟦criterion 2⟧ | 2 | 1 | 0 | 0 | 0 | 0 | 31 | 14 | 24 | 4685 | 213970 | 33380 | 0.15 | unknown | n/a | n/a | n/a |  |  | full |

The figure comparable across runs is turns, the same measurement on any model; dollars are not comparable, the same measurement only at the same VERI_MODEL, VERI_MODEL_DEVELOPER, VERI_MODEL_VERIFIER, VERI_MODEL_REVISE and VERI_MODEL_REVISE_GREEN.

#### Structural pass

Stopped: nothing-structural

#### Refactor totals

| step | passes | transforms | landed nothing | stopped |
| --- | ---: | ---: | ---: | --- |
| issue | 1 | ? | ? | nothing-structural 1 |

#### Test-command seconds, by tier

| tier | run 1 s | run 2 s | run 3 s | run 4 s | run 5 s | run 6 s | run 7 s | run 8 s | run 9 s | run 10 s | run 11 s | run 12 s | run 13 s | run 14 s | run 15 s | run 16 s |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| changed | 82 | 80 | 9 | 10 | 20 | 19 | 86 | 87 | 21 | 19 | 86 | 78 | 89 | 78 | 20 | 90 |
| fast | 53 | 47 | 44 | 41 | 47 | 46 | 40 | 46 | 42 | 45 | 46 |  |  |  |  |  |

#### Stages

| stage | runs | ok | failed | no answer | nothing | unended | wall s |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| preflight | 2 | 2 | 0 | 0 | 0 | 0 | 102 |
| baseline | 2 | 2 | 0 | 0 | 0 | 0 | 63 |
| plan | 1 | 1 | 0 | 0 | 0 | 0 | 59 |
| push | 12 | 12 | 0 | 0 | 0 | 0 | 18 |
| draft-pr | 1 | 1 | 0 | 0 | 0 | 0 | 2 |
| rebase | 6 | 2 | 0 | 3 | 1 | 0 | 8 |
| branch-checks | 2 | 2 | 0 | 0 | 0 | 0 | 135 |

#### Total

| run | turns | input | output | cache read | cache creation | $ |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| total | 203 | 306 | 89633 | 6532512 | 944052 | 10.36 (estimate) |

Not counted: the CI wait after readying and `pr-finish.sh`, which run after this report is committed.

Green rejects by route: none

#### Launch cost, by role

| role | model | leaves | first-turn cache creation | first-turn cache read | first-turn input |
| --- | --- | ---: | ---: | ---: | ---: |
| verifier | claude-sonnet-5-6 | 10 | 102410 | 59517 | 20 |
| developer | claude-sonnet-5-6 | 9 | 68229 | 59517 | 18 |
