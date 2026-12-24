### For a journal holding two `bail` events, a `resume` and a `done`, the report holds two `Bail: <ts> <cause>` lines right after its `Lane:` line, in journal order, with each event's own `ts` (whole epoch seconds) and cause; the `--json` figures' `run.bails` entries keep the keys they have today; pinned by a case in `skills/tdd/scripts/tests/py/unit/test_metrics.py` ⟦criterion 1⟧
- Long Function: Extract Function — move the `Outcome:` sentence chain in `print_outcome` (`skills/tdd/scripts/veri/metrics_print.py`, 38 counted lines) into its own function
- test-only | Duplicated Code: Extract Function — share the chdir, `delenv("VERI_LABEL")` and render-and-split lines repeated by the two new `_6224` cases in `skills/tdd/scripts/tests/py/unit/test_metrics.py`
- test-only | Large Module: Extract Class — split `skills/tdd/scripts/tests/py/unit/test_metrics.py` (2681 lines) by report section
not-done | transform-rejected | Large Module: Extract Class — split `metrics.py` (639 lines) along its folding responsibilities
### For a journal holding a `vish-takeover` event among its bails, the report holds one `Switch to vish: <ts> <mode>` line in the same block right after `Lane:`, in journal order with the `Bail:` lines; pinned by a case in `skills/tdd/scripts/tests/py/unit/test_metrics.py` ⟦criterion 2⟧
- Leaky Scope: Move Statements into Function — move `LANE_EVENTS` in `veri/metrics.py` into `journal_fields`, the only function that uses it
- Long Function: Extract Function — `print_outcome` in `veri/metrics_print.py` is over 30 lines; extract the `Lane:` line and the bail and switch lines into their own function
- test-only | Duplicated Code: Extract Function — the three new cases in `tests/py/unit/test_metrics.py` repeat the `chdir`, `delenv("VERI_LABEL")` and render-and-split setup; move it into one helper
- test-only | Large Module: Extract Class — `tests/py/unit/test_metrics.py` is longer than 400 lines
not-done | transform-rejected | Large Module: Move Function — `metrics.py` is longer than 400 lines; move the `fold` field helpers into their own module
not-done | transform-rejected | Long Parameter List: Introduce Parameter Object — `fold` and `publish` each take 5 parameters
### A `bail` or `vish-takeover` event with no `ts` prints no line in that block, while the events beside it that carry a `ts` still print theirs; pinned by a case in `skills/tdd/scripts/tests/py/unit/test_metrics.py` ⟦criterion 3⟧
- Leaky Scope: Move Statements into Function — move `LANE_EVENTS` in `skills/tdd/scripts/veri/metrics.py` into `journal_fields`, the only function that uses it
- test-only | Duplicated Code: Extract Function — the new no-`ts` case in `skills/tdd/scripts/tests/py/unit/test_metrics.py` repeats the `chdir`, `delenv("VERI_LABEL")` and render-and-split lines of the other `_6224` cases; share them in one helper
- test-only | Large Module: Extract Class — split `skills/tdd/scripts/tests/py/unit/test_metrics.py` (2712 lines) by report section
not-done | transform-rejected | Large Module: Extract Class — split `metrics.py` (683 lines) along its folding responsibilities
not-done | transform-rejected | Long Parameter List: Introduce Parameter Object — `fold` and `publish` each take 5 parameters
### A `bail` event with a `ts` and no `cause` prints `Bail: <ts> unknown`; pinned by a case in `skills/tdd/scripts/tests/py/unit/test_metrics.py` ⟦criterion 3⟧
- Long Function: Extract Function — `print_outcome` in `skills/tdd/scripts/veri/metrics_print.py` has 38 non-blank lines (limit 30); move the `if`/`elif` chain that prints the `Outcome:` sentence into its own function
- test-only | Duplicated Code: Extract Function — the five cases for this issue in `skills/tdd/scripts/tests/py/unit/test_metrics.py` repeat the same `chdir`, `delenv` and `render(...).split("\n")` lines; move them into one helper that returns the report's lines
taken | Long Function: Extract Function — move the `Outcome:` sentence chain in `print_outcome` (`skills/tdd/scripts/veri/metrics_print.py`, 38 counted lines) into its own function
applied | c2eb4d0151302c780efc627ba481128dd936d664 | Long Function: Extract Function — move the `Outcome:` sentence chain in `print_outcome` (`skills/tdd/scripts/veri/metrics_print.py`, 38 counted lines) into its own function	refactor: Extract Function — move the Outcome sentence chain out of print_outcome (#6224)
taken | Leaky Scope: Move Statements into Function — move `LANE_EVENTS` in `veri/metrics.py` into `journal_fields`, the only function that uses it
not-done | transform-rejected | Leaky Scope: Move Statements into Function — move `LANE_EVENTS` in `veri/metrics.py` into `journal_fields`, the only function that uses it
taken | Long Function: Extract Function — `print_outcome` in `veri/metrics_print.py` is over 30 lines; extract the `Lane:` line and the bail and switch lines into their own function
not-done | transform-rejected | Long Function: Extract Function — `print_outcome` in `veri/metrics_print.py` is over 30 lines; extract the `Lane:` line and the bail and switch lines into their own function
taken | Leaky Scope: Move Statements into Function — move `LANE_EVENTS` in `skills/tdd/scripts/veri/metrics.py` into `journal_fields`, the only function that uses it
not-done | transform-rejected | Leaky Scope: Move Statements into Function — move `LANE_EVENTS` in `skills/tdd/scripts/veri/metrics.py` into `journal_fields`, the only function that uses it
taken | Long Function: Extract Function — `print_outcome` in `skills/tdd/scripts/veri/metrics_print.py` has 38 non-blank lines (limit 30); move the `if`/`elif` chain that prints the `Outcome:` sentence into its own function
applied | b366d228160fc2f3f4221bab8d790e2b30dfa2ff | Long Function: Extract Function — `print_outcome` in `skills/tdd/scripts/veri/metrics_print.py` has 38 non-blank lines (limit 30); move the `if`/`elif` chain that prints the `Outcome:` sentence into its own function	refactor: Extract Function — move the Outcome sentence chain out of print_outcome (#6224)
