# Plan for #5352 — verify-green mutation probe outlives VERI_MUTATION_PROBE_TIMEOUT (600s) on a per-file changed command; no-verdict bail

- [x] verify.sh does not relaunch a verifier leaf that finished with no `VERDICT:` line when `mutation-probe.sh` exited 2 because a run outlived its cap during that leaf, and its verdict event carries `cause=verify-timeout`, not `cause=no-verdict` ⟦criterion 1⟧
- [x] verify.sh still relaunches, with a `relaunch cause=no-verdict` event, a verifier leaf that finished with no `VERDICT:` line when the only mutation-probe timeout was recorded before that leaf launched ⟦criterion 1⟧
- [x] bail.sh given cause `no-verdict` records the bail as `cause=verify-timeout classification=process` when the journal's last `verdict` event carries `cause=verify-timeout` and no leaf `launch` event follows it ⟦criterion 1⟧
- [x] bail.sh given cause `no-verdict` still records `cause=no-verdict classification=system` when the journal's last `verdict` event carries no `cause=verify-timeout` ⟦criterion 1⟧
- [x] bail.sh given cause `no-verdict` still records `cause=no-verdict classification=system` when a leaf `launch` event follows the last `verdict` event carrying `cause=verify-timeout` ⟦criterion 1⟧
- [x] mutation-probe.sh, with `VERI_MUTATION_PROBE_TIMEOUT` unset, bounds each run by twice the seconds of the run's latest green `changed` test-run that ran (not reused) when that is above the 600 s default ⟦criterion 2⟧
- [x] mutation-probe.sh bounds each run by `VERI_MUTATION_PROBE_TIMEOUT` when it is set explicitly, even below twice the latest green `changed` test-run's seconds ⟦criterion 2⟧
- [x] mutation-probe.sh, with `VERI_MUTATION_PROBE_TIMEOUT` unset and no green `changed` test-run recorded, bounds each run by the 600 s default ⟦criterion 2⟧ ⟂ retired already holds
- [x] mutation-probe.sh, with `VERI_MUTATION_PROBE_TIMEOUT` unset, bounds each run by the 600 s default when twice the latest green `changed` test-run's seconds is below it ⟦criterion 2⟧
- [x] fix the CI failure: skills/tdd/scripts/tests/py/test_events_jsonl_openers.py — FAILED test_no_module_but_event_and_event_log_opens_events_jsonl - AssertionError: assert ['mutation_probe.py'] == [] (mutation_probe.py opens events.jsonl itself instead of through event_log) ⟦ci-repair⟧ ⟦criterion 2⟧ ⟂ refactor pending
