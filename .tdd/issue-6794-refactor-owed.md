### build again in `skills/tdd/scripts/veri/reroute.py` the caller's old behaviour `STAGE.at(fused.checked, ` ⟦replacement⟧ ⟦added⟧ ⟦criterion 1⟧
- test-only | Large Module: Extract Class — split `skills/tdd/scripts/tests/py/unit/test_reroute.py` (881 lines) by the behaviour under test
### build again in `skills/tdd/scripts/veri/reroute.py` the caller's old behaviour `STAGE.at(fused_step.skip_verdict, ` ⟦replacement⟧ ⟦added⟧ ⟦criterion 1⟧
- test-only | Large Module: Extract Class — split test_reroute.py (888 lines) into smaller test modules sharing the Fake and fixture from a `tests/` helper
### build again in `skills/tdd/scripts/veri/reroute.py` the caller's old behaviour `STAGE.at(red_half.launch_verdict, ` ⟦replacement⟧ ⟦added⟧ ⟦criterion 1⟧
- test-only | Large Module: Extract Class — `skills/tdd/scripts/tests/py/unit/test_reroute.py` is longer than 400 lines
### `named_stage.Stage(name).rejected(reject, step_run, reason)` calls `reject` with the step run, the stage's name and the reason, in that order, the order every `reject` of a diff step takes them in: one small case in `skills/tdd/scripts/tests/py/unit/test_fused_step.py` ⟦replacement⟧ ⟦criterion 1⟧
- test-only | Duplicated Code: Extract Function — the older 5154/5331 cases in `test_fused_step.py` repeat the `.tdd` record setup and the `events.jsonl` parsing lines; not written by this cycle
