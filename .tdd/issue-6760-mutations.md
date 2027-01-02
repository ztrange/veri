# #6760: the cases left in `test_revise.py`

File: `skills/tdd/scripts/tests/py/unit/test_revise.py`. The issue counts 175 cases; #6866 has since split the file, and this run judges the cases left in it.

| | cases | run time, wall (median of 5) | run time pytest reports (median of 5) |
|---|---|---|---|
| branch base `35001bf122` | 29 | 1.08 s | 0.71 s |
| after the deletions | 26 | 1.10 s | 0.69 s |

Each run was `python3 -m pytest -q -p no:cacheprovider unit/test_revise.py` from `skills/tdd/scripts/tests/py`, one at a time, base and head in turn, on a 4-core machine with a load average of about 1 to 2. The difference is within the spread of the runs (0.95 to 1.17 s wall): the deletions save no measurable time.

## Breaks still caught after the deletions

`python3 .tdd/issue-6760-recheck.py`, each recorded break applied alone in a scratch copy of HEAD, exit 0:

    26 cases; 524 breaks tried, 524 still caught, 77 s

380 of the 524 are breaks of `skills/tdd/scripts/veri/revise.py`, the other 144 of `revise_checks.py`, `revise_verdict.py`, `green_half.py` and `fused.py`; each was caught by a case before the deletions.

## Each case left, with a break only it catches

Each break below was applied alone to the production code, and the whole file run: the named case failed and no other. The ids are the run's numbers for its recorded breaks. None of the cases needs another reason to stay.

### `test_green_attempt_1_builds_the_prompt_posts_the_revise_comment_marks_it_and_launches_revise_green_1_exiting_3`

B324: `skills/tdd/scripts/veri/revise.py`, lines 199-200

```diff
-    fused.checked("2", fused.script("build-develop-prompt.sh"), "revise", phase, SPEC % n, step, fast,
-                  ".tdd/verify-%s.reason" % phase, fast, cwd=wt, env=fused.step_env(n, step),
+    fused.checked("2", fused.script("build-develop-prompt.sh"), "revise", phase, SPEC % n, step, ".tdd/verify-%s.reason" % phase, fast, cwd=wt, env=fused.step_env(n, step),
```

### `test_a_bad_phase_or_argument_or_a_missing_preflight_is_exit_2_before_any_inner_call[argv0-missing0]`

B043: `skills/tdd/scripts/veri/revise.py`, line 39

```diff
-    if len(argv) != 2 or not argv[0].isdigit() or argv[1] not in PHASES:
+    if False or not argv[0].isdigit() or argv[1] not in PHASES:
```

### `test_a_bad_phase_or_argument_or_a_missing_preflight_is_exit_2_before_any_inner_call[argv1-missing1]`

B044: `skills/tdd/scripts/veri/revise.py`, line 39

```diff
-    if len(argv) != 2 or not argv[0].isdigit() or argv[1] not in PHASES:
+    if len(argv) != 2 or not argv[0].isdigit() or False:
```

### `test_a_bad_phase_or_argument_or_a_missing_preflight_is_exit_2_before_any_inner_call[argv2-missing2]`

B045: `skills/tdd/scripts/veri/revise.py`, line 39

```diff
-    if len(argv) != 2 or not argv[0].isdigit() or argv[1] not in PHASES:
+    if len(argv) != 2 or False or argv[1] not in PHASES:
```

### `test_a_bad_phase_or_argument_or_a_missing_preflight_is_exit_2_before_any_inner_call[argv3-missing3]`

B064: `skills/tdd/scripts/veri/revise.py`, line 55

```diff
-        return 2
+        return None
```

### `test_called_again_it_only_waits_then_checks_cost_and_frozen_tests_and_launches_verdict_green_exiting_3`

B155: `skills/tdd/scripts/veri/revise.py`, line 94

```diff
-        if values["phase"] not in ("refactor", "diff"):  # REVISE.md *The diff phase*: no step-cost line
+        if (values["phase"] in ("refactor", "diff")):  # REVISE.md *The diff phase*: no step-cost line
```

### `test_on_a_revised_pass_it_posts_verify_revised_resaves_green_halfs_wait_at_verdict_green_and_exits_0`

B524: `skills/tdd/scripts/veri/revise_verdict.py`, line 131

```diff
-        os.remove(fused.wait_record(wt, n, stage + "-rejected"))
+        os.remove(fused.wait_record(wt, n, stage + '-rejectedX'))
```

### `test_a_reverify_reject_spends_attempt_k_and_goes_on_to_k_plus_1_unless_same_reject_says_it_repeats[2]`

B302: `skills/tdd/scripts/veri/revise.py`, line 193

```diff
-                      ".tdd/verify-%s.reason" % phase, cwd=wt, ok=(1, 2))
+                      ".tdd/verify-%s.reason" % phase, cwd=wt, ok=(1, 3))
```

### `test_a_reverify_reject_spends_attempt_k_and_goes_on_to_k_plus_1_unless_same_reject_says_it_repeats[0]`

B296: `skills/tdd/scripts/veri/revise.py`, line 192

```diff
-        fused.checked("1", fused.script("same-reject.sh"), ".tdd/verify-%s-%d.reason" % (phase, k - 1),
+        fused.checked('1X', fused.script("same-reject.sh"), ".tdd/verify-%s-%d.reason" % (phase, k - 1),
```

### `test_once_revise_budget_attempts_are_spent_it_stops_with_exit_1_naming_the_budget_launching_nothing_more`

B307: `skills/tdd/scripts/veri/revise.py`, line 196

```diff
-        raise fused.Stop("budget", "REVISE_BUDGET=%s attempts spent" % budget, 1)
+        pass
```

### `test_the_attempt_is_read_from_the_open_steps_revise_events_for_the_phase_so_a_resumed_call_goes_on_at_the_next`

B249: `skills/tdd/scripts/veri/revise.py`, line 169

```diff
-    for e in event_log.events(wt, "revise", "step-added", "replanned", skip_unreadable=True):
+    for e in event_log.events(wt, 'reviseX', "step-added", "replanned", skip_unreadable=True):
```

### `test_a_tests_frozen_check_exit_1_spends_the_attempt_without_a_verifier_and_its_exit_2_is_exit_2[2]`

B395: `skills/tdd/scripts/veri/revise_checks.py`, line 43

```diff
-        raise fused.Stop(CHECKS, fused.label("tests-frozen.sh", "check", "--step", step) + " exit %d" % code, code)
+        pass
```

### `test_a_refused_revise_green_attempt_is_reverted_to_its_frozen_content_and_its_reason_says_so_4898`

B009: `skills/tdd/scripts/veri/revise_checks.py`, line 45

```diff
-        with open(os.path.join(wt, ".tdd", "verify-%s.reason" % values["phase"]), "w") as f:
+        with open(os.path.join(wt, ".tdd", "other-%s.reason" % values["phase"]), "w") as f:
```

### `test_a_tests_frozen_restore_exit_2_after_a_refused_revise_green_attempt_is_exit_2_4898`

B001: `skills/tdd/scripts/veri/revise_checks.py`, line 48

```diff
-        fused.checked(CHECKS, fused.script("tests-frozen.sh"), "restore", "--step", step, cwd=wt)
+        fused.checked(CHECKS, fused.script("tests-frozen.sh"), "restore", "--step", step, cwd=wt, ok=(0, 2))
```

### `test_with_the_phase_switched_off_it_marks_the_skip_writes_skipped_and_goes_on_as_on_a_pass`

B465: `skills/tdd/scripts/veri/revise_verdict.py`, line 38

```diff
-        fused_step.skip_verdict("5", ctx, phase)
+        pass
```

### `test_a_prompt_supervisor_or_verifier_exit_2_is_exit_2_with_nothing_after_it[prompt]`

B002: `skills/tdd/scripts/veri/revise.py`, line 201

```diff
-                  out=".tdd/%s.prompt" % leaf)
+                  out=".tdd/%s.prompt" % leaf, ok=(0, 2))
```

### `test_a_prompt_supervisor_or_verifier_exit_2_is_exit_2_with_nothing_after_it[launch]`

B003: `skills/tdd/scripts/veri/fused.py`, line 228

```diff
-            out=out, err=err)
+            out=out, err=err, ok=(0, 2))
```

### `test_a_prompt_supervisor_or_verifier_exit_2_is_exit_2_with_nothing_after_it[supervisor]`

B152: `skills/tdd/scripts/veri/revise.py`, line 93

```diff
-            raise fused.Stop("3", "wait-leaf.sh %s exit %d" % (at, code), code)
+            pass
```

### `test_a_prompt_supervisor_or_verifier_exit_2_is_exit_2_with_nothing_after_it[verifier]`

B177: `skills/tdd/scripts/veri/revise.py`, line 108

```diff
-        raise fused.Stop("5", "wait-leaf.sh %s exit %d" % (at, code), code)
+        pass
```

### `test_green_and_refactor_without_a_red_half_record_for_the_step_stop_on_the_record_seam_line_with_exit_1[green]`

B004: `skills/tdd/scripts/veri/revise.py`, line 144

```diff
-    if red is None:
+    if red is None and phase == "refactor":
```

### `test_green_and_refactor_without_a_red_half_record_for_the_step_stop_on_the_record_seam_line_with_exit_1[refactor]`

B071: `skills/tdd/scripts/veri/revise.py`, line 59

```diff
-    step = fused_step.first_step(wt, n, refactor_pending) if phase == "refactor" else fused_step.open_step(wt, n)
+    step = fused_step.first_step(wt, refactor_pending) if phase == "refactor" else fused_step.open_step(wt, n)
```

### `test_it_prints_one_line_per_call_and_never_a_calls_output_or_the_reason_file[red]`

B005: `skills/tdd/scripts/veri/revise.py`, line 43

```diff
-        with fused.quiet():
+        if True:
```

### `test_every_inner_call_in_the_ordered_list_is_a_script_revise_md_names`

B024: `skills/tdd/scripts/veri/revise.py`, line 32

```diff
-CALLS = ("build-develop-prompt.sh", "comment.sh", "event.sh", "stop-requested.sh", "detach-leaf.sh", "supervise.sh",
+CALLS = ('build-develop-prompt.shX', "comment.sh", "event.sh", "stop-requested.sh", "detach-leaf.sh", "supervise.sh",
```

### `test_4547_a_missing_reason_file_exits_2_naming_it_with_no_traceback`

B011: `skills/tdd/scripts/veri/revise.py`, line 189

```diff
-    shutil.copyfile(os.path.join(wt, ".tdd", "verify-%s.reason" % phase),
+    if os.path.exists(os.path.join(wt, ".tdd", "verify-%s.reason" % phase)):
+        shutil.copyfile(os.path.join(wt, ".tdd", "verify-%s.reason" % phase),
```

### `test_4734_a_red_revise_opened_while_a_steps_refactor_is_pending_names_that_step_not_the_next_unchecked`

B204: `skills/tdd/scripts/veri/revise.py`, line 134

```diff
-    if phase == "red":
+    if phase == 'redX':
```

### `test_4860_green_re_verify_runs_the_fast_and_changed_tiers_through_timed_test_run_before_relaunching_verdict_green`

B013: `skills/tdd/scripts/veri/green_half.py`, line 167

```diff
-    _quietly(wt, env, ".tdd/green-pre-run-fast.out", ("timed-test-run.sh", "fast", "", *run_line.argv(fast)))
+    _quietly(wt, env, ".tdd/green-pre-run-fast.out", ("timed-test-run.sh", "fastX", "", *run_line.argv(fast)))
```
