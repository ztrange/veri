# Plan for #5267 — exhausted-outcome.sh --fix silently drops the continuation lines of a FIX: answer written over several lines

- [x] A develop-exhausted output whose FIX: line is followed by non-blank continuation lines (each line up to the first blank line, end of input, or the next FIX: line) makes `exhausted-outcome.sh --fix` print the FIX: statement and then every continuation line as written, exit 0, never the first line alone, pinned by a case in skills/tdd/scripts/tests/py/unit/test_exhausted_outcome.py ⟦criterion 1⟧
- [x] A one-line FIX: answer still makes `exhausted-outcome.sh --fix` print that statement alone, exit 0, pinned by a case in skills/tdd/scripts/tests/py/unit/test_exhausted_outcome.py ⟦criterion 2⟧ ⟂ retired already holds
