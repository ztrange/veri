# Plan for #4970 — A re-verify MISSING_TEST: REJECT inside revise.sh spends a REVISE_BUDGET attempt and a revise leaf before it is rerouted as missing

- [x] run-step.sh hands revise.sh green's stop on a re-verify `MISSING_TEST:` REJECT (last line `stopped at <k> MISSING_TEST: …`) to reroute.sh on `.tdd/verify-green.reason`, so the step takes the `missing` route (a `reroute` event `kind=missing`) ⟦criterion 3⟧
- [x] In `revise.sh <n> green`, a re-verify REJECT whose reason carries no `MISSING_TEST:` line still launches `revise-green-<k+1>`, writes its `revise` event and spends one `REVISE_BUDGET` attempt ⟦criterion 4⟧
- [x] In `revise.sh <n> green`, a re-verify REJECT whose `.tdd/verify-green.reason` carries a `MISSING_TEST:` line stops the loop, launching no `revise-green-<k+1>` leaf and writing no `revise` event (a case in `skills/tdd/scripts/tests/py/unit/test_revise.py`) ⟦criterion 1⟧ ⟂ refactor pending
- [ ] In `revise.sh <n> green`, a re-verify REJECT with no `MISSING_TEST:` line past `REVISE_BUDGET` still stops as revise-exhausted, launching no further revise leaf ⟦criterion 4⟧
- [ ] After a re-verify `MISSING_TEST:` REJECT stopped the loop, the step's next non-missing REJECT is charged the `REVISE_BUDGET` attempt number it would have had without it (the spent count is unchanged, so it does not stop revise-exhausted early) ⟦criterion 2⟧
- [ ] A re-verify `MISSING_TEST:` REJECT handed to reroute.sh once the step has taken `VERI_MISSING_REROUTE_BUDGET` missing reroutes bails `missing-reroutes-exhausted`, not `revise-exhausted` ⟦criterion 3⟧
