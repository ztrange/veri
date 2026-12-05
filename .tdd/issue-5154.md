# Plan for #5154 — Cover the behaviour #5143 refactors

- [x] `fused_step.gain`'s `record-refreshed` event carries the step it was given: a small in-process case (no git, no subprocess, under `skills/tdd/scripts/tests/py/unit/`) calls `gain` with a non-empty step on a record lacking the value and asserts the written `record-refreshed` event's `step` equals that step, so it goes red when `"step": step` is replaced with `"step": ""` or with `"step": "exp-wrong-step"`; test only, no production change ⟦criterion 1⟧
