### `ci_decision.decide`, given an observation whose state is `cancelled` and whose failed names are the cancelled checks, exits 2 with one stderr line naming those checks and the word `cancelled`, and prints nothing on stdout ⟦criterion 3⟧
- Long Function: Extract Function — `decide` in `skills/tdd/scripts/veri/ci_decision.py` is longer than 30 lines; extract the queued-wait and deadline sections into their own functions
- Duplicated Code: Extract Function — the head, none and queued first-sighting blocks in `decide` repeat "read the mark or `now`, record it if absent"; extract one helper
- Long Parameter List: Introduce Parameter Object — `decide(obs, marks, now, loop, opts)` takes 5 parameters
- Magic Literal: Replace Magic Literal — exit code `2` is written out in 3 or more places in `ci_decision.py`
