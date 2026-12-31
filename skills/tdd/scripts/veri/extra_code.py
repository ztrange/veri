"""The ledger step that removes the code of the behaviours a branch REJECT left unpinned."""
import ledger


def step(behaviours):
    return ("delete the extra code of what verify-branch rejected: %s ⟦diff-checked⟧ ⟦branch-repair⟧"
            % "; ".join(ledger.unmarked(behaviour) for behaviour in behaviours))
