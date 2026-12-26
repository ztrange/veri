### With `VERI_REFACTOR_BUDGET=0` (`refactor-budget.sh 0` exits 3, so no refactor leaf is launched) and no `.tdd/develop-refactor.out`, `refactor-half.sh` settles the step with exit 0, where `comment.sh <n> refactor` exits 2 for want of that report as the real one does ⟦criterion 1⟧
- Magic Literal: Replace Magic Literal — name `".tdd/develop-refactor.out"`, written out 4 times in `skills/tdd/scripts/veri/refactor_half.py`
- Long Function: Extract Function — `develop` in `skills/tdd/scripts/veri/refactor_half.py` has a body over 30 lines; extract the leaf launch
- Long Parameter List: Introduce Parameter Object — `develop`, `verify`, `launch_verdict` and `finish` in `skills/tdd/scripts/veri/refactor_half.py` each take more than 4 parameters
- test-only | Large Module: Extract Class — split `skills/tdd/scripts/tests/py/unit/test_refactor_half.py`, which is over 400 lines
taken | Magic Literal: Replace Magic Literal — name `".tdd/develop-refactor.out"`, written out 4 times in `skills/tdd/scripts/veri/refactor_half.py`
applied | dd869ca1775cdf4966f0bc44104bd4063be11dd8 | Magic Literal: Replace Magic Literal — name `".tdd/develop-refactor.out"`, written out 4 times in `skills/tdd/scripts/veri/refactor_half.py`	refactor: Replace Magic Literal — name the refactor leaf's report path OUTPUT in refactor_half.py (#6448)
taken | Long Function: Extract Function — `develop` in `skills/tdd/scripts/veri/refactor_half.py` has a body over 30 lines; extract the leaf launch
applied | 3ffd66edf84a0689953f1b4d3f362541ab10fa67 | Long Function: Extract Function — `develop` in `skills/tdd/scripts/veri/refactor_half.py` has a body over 30 lines; extract the leaf launch	refactor: Extract Function — move the develop-refactor leaf launch out of develop into launch_develop (#6448)
taken | Long Parameter List: Introduce Parameter Object — `develop`, `verify`, `launch_verdict` and `finish` in `skills/tdd/scripts/veri/refactor_half.py` each take more than 4 parameters
not-done | transform-rejected | Long Parameter List: Introduce Parameter Object — `develop`, `verify`, `launch_verdict` and `finish` in `skills/tdd/scripts/veri/refactor_half.py` each take more than 4 parameters
