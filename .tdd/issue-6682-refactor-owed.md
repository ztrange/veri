### `GreenRejects.add` of a line with no `check` gives a row whose check is the empty string ⟦replacement⟧ ⟦criterion 5⟧
- test-only | Magic Literal: Replace Magic Literal — the string "veri.metrics_verdict_figures" is written out in the three `GreenRejects` cases of skills/tdd/scripts/tests/py/unit/test_metrics_tally.py; build the component in one fixture, as the file's `metrics_tally` fixture does
### `GreenRejects.add` of a line with no `reason` gives a row whose reason is None ⟦replacement⟧ ⟦criterion 5⟧
- test-only | Duplicated Code: Extract Function — the `GreenRejects` cases in `skills/tdd/scripts/tests/py/unit/test_metrics_tally.py` each repeat the same import-and-construct, `add`, assert-on-rows shape; a fixture or helper could build the `GreenRejects`
