### `report.sh --report` prints, for a PRD with two open children and a rate of 10 a day, `ETA: 0.20 to 0.20 days`: the PRD's own issue counts in neither bound; the `left:` line stays as it is; pinned by one small in-process case in `skills/tdd/scripts/tests/py/unit/test_prd_report.py` ⟦criterion 1⟧
- Long Parameter List: Introduce Parameter Object — `_print_prd` in `skills/tdd/scripts/veri/prd_report.py` takes 6 parameters
- Data Clumps: Introduce Parameter Object — `stored, nnn, issue` travel together in `_stale` and `_print_owed`
- Dead Code: Remove Dead Code — `_print_left` never reads its `nnn` or `issue` parameters
- Leaky Scope: Move Statements into Function — `USAGE` is used only by `_main`
- test-only | Duplicated Code: Extract Function — share the setup (import, stubs, `.git`/`.tdd` directories, timestamps, `issue()` helper, cache write) that the new `test_6253_…` case repeats from the other ETA cases in `skills/tdd/scripts/tests/py/unit/test_prd_report.py`
- test-only | Large Module: Extract Class — split `skills/tdd/scripts/tests/py/unit/test_prd_report.py` (931 lines) by report line
