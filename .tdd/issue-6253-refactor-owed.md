### `report.sh --report` prints, for a PRD with two open children and a rate of 10 a day, `ETA: 0.20 to 0.20 days`: the PRD's own issue counts in neither bound; the `left:` line stays as it is; pinned by one small in-process case in `skills/tdd/scripts/tests/py/unit/test_prd_report.py` ⟦criterion 1⟧
- Long Parameter List: Introduce Parameter Object — `_print_prd` in `skills/tdd/scripts/veri/prd_report.py` takes 6 parameters
- Data Clumps: Introduce Parameter Object — `stored, nnn, issue` travel together in `_stale` and `_print_owed`
- Dead Code: Remove Dead Code — `_print_left` never reads its `nnn` or `issue` parameters
- Leaky Scope: Move Statements into Function — `USAGE` is used only by `_main`
- test-only | Duplicated Code: Extract Function — share the setup (import, stubs, `.git`/`.tdd` directories, timestamps, `issue()` helper, cache write) that the new `test_6253_…` case repeats from the other ETA cases in `skills/tdd/scripts/tests/py/unit/test_prd_report.py`
- test-only | Large Module: Extract Class — split `skills/tdd/scripts/tests/py/unit/test_prd_report.py` (931 lines) by report line
### An open issue linked from a PRD's body or comments (its number in the PRD issue's cached `links`), without a `PRD <nnn>` title of its own, is counted as one of the PRD's open children in the ETA, per `specs/utility-skills.md` Q3 (a PRD's children are the issues titled or linked for it); the `left:` line stays as it is; pinned by one small in-process case in `skills/tdd/scripts/tests/py/unit/test_prd_report.py` ⟦added⟧ ⟦criterion 1⟧
- Mysterious Name: Rename Variable — `open_children` in `_print_prd` (`skills/tdd/scripts/veri/prd_report.py`) holds the open issues titled for the PRD, including the PRD's own issue and excluding linked ones, so it isn't the PRD's open children that `eta_children` holds
- Dead Code: Remove Dead Code — `_print_left` in `skills/tdd/scripts/veri/prd_report.py` never reads its `nnn` or `issue` parameters
- Long Parameter List: Introduce Parameter Object — `_print_prd` in `skills/tdd/scripts/veri/prd_report.py` takes 6 parameters
- Data Clumps: Introduce Parameter Object — `stored, nnn, issue` travel together in `_stale` and `_print_owed`
- Leaky Scope: Move Statements into Function — `USAGE` is used only by `_main`
- test-only | Duplicated Code: Extract Function — the three `test_6253_…` cases in `skills/tdd/scripts/tests/py/unit/test_prd_report.py` repeat the same setup (import, stub, `.git`/`.tdd` directories, timestamps, `issue()` helper, cache write), as other ETA cases there also do
- test-only | Large Module: Extract Class — split `skills/tdd/scripts/tests/py/unit/test_prd_report.py` (988 lines) by report line
taken | Long Parameter List: Introduce Parameter Object — `_print_prd` in `skills/tdd/scripts/veri/prd_report.py` takes 6 parameters
applied | f159b9417cb95d198c607f5c4ebd45f85fb9ad50 | Long Parameter List: Introduce Parameter Object — `_print_prd` in `skills/tdd/scripts/veri/prd_report.py` takes 6 parameters	refactor: pass _print_prd its report-wide inputs as one _Report (#6253)
taken | Data Clumps: Introduce Parameter Object — `stored, nnn, issue` travel together in `_stale` and `_print_owed`
applied | b98bf1b17baf35930efebd0d916c940f32fc750c | Data Clumps: Introduce Parameter Object — `stored, nnn, issue` travel together in `_stale` and `_print_owed`	refactor: Introduce Parameter Object _OwedPrd for _stale and _print_owed (#6253)
taken | Leaky Scope: Move Statements into Function — `USAGE` is used only by `_main`
not-done | transform-rejected | Leaky Scope: Move Statements into Function — `USAGE` is used only by `_main`
taken | Dead Code: Remove Dead Code — `_print_left` never reads its `nnn` or `issue` parameters
applied | 13ba7e4d2e4764fa13b2a367376eb48b4f6ac3bb | Dead Code: Remove Dead Code — `_print_left` never reads its `nnn` or `issue` parameters	refactor: Remove Dead Code, _print_left's unread nnn and issue parameters (#6253)
taken | Mysterious Name: Rename Variable — `open_children` in `_print_prd` (`skills/tdd/scripts/veri/prd_report.py`) holds the open issues titled for the PRD, including the PRD's own issue and excluding linked ones, so it isn't the PRD's open children that `eta_children` holds
applied | 7f5a5bd88f994c9e39e9ded3ffbfa9bd71775932 | Mysterious Name: Rename Variable — `open_children` in `_print_prd` (`skills/tdd/scripts/veri/prd_report.py`) holds the open issues titled for the PRD, including the PRD's own issue and excluding linked ones, so it isn't the PRD's open children that `eta_children` holds	refactor: Rename Variable, _print_prd's open_children to titled_open (#6253)
taken | Dead Code: Remove Dead Code — `_print_left` in `skills/tdd/scripts/veri/prd_report.py` never reads its `nnn` or `issue` parameters
applied | dec94858c96318202d5d7b81126acbc2c34e0c33 | Dead Code: Remove Dead Code — `_print_left` in `skills/tdd/scripts/veri/prd_report.py` never reads its `nnn` or `issue` parameters	chore: record the structural pass's taken candidate (#6253)
