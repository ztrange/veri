# Plan for #5609 — add-ledger-step.sh refuses a verify-branch ⟦diff-checked⟧ ⟦branch-repair⟧ step when the ledger's last step carries no criterion tag

- [x] add-ledger-step.sh accepts a `⟦diff-checked⟧ ⟦branch-repair⟧` text inserted after an anchor step with no criterion tag: exit 0 and the inserted line carries no `⟦criterion k⟧` (a small case in `skills/tdd/scripts/tests/py/unit/test_add_ledger_step.py`) ⟦criterion 1⟧
- [x] add-ledger-step.sh still refuses a `⟦diff-checked⟧` text with no `⟦branch-repair⟧` mark inserted after that same untagged anchor: exit 2 with "needs a ⟦criterion k⟧ tag" on stderr, the ledger unchanged (a small case in `skills/tdd/scripts/tests/py/unit/test_add_ledger_step.py`) ⟦criterion 2⟧ ⟂ retired already holds
