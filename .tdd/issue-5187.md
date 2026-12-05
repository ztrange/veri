# Plan for #5187 — tick-ledger.sh silently drops a --refactor-pending given after <ledger> <matcher>, ticking the step as finished

- [ ] `tick-ledger.sh <ledger> <matcher> <extra>…` exits 2 with the usage on stderr and leaves the ledger byte-identical, whatever the extra argument is (`--refactor-pending` and a plain word included), pinned by an in-process `run_cli` case in `tests/py/unit/test_tick_ledger.py` ⟦criterion 1⟧
