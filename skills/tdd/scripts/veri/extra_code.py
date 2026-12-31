"""The ledger step that removes the code of the behaviours a branch REJECT left unpinned."""
import ledger

PREFIX = "delete the extra code of what verify-branch rejected: "
SEPARATOR = "; "


def step(behaviours):
    return (PREFIX + "%s ⟦diff-checked⟧ ⟦branch-repair⟧"
            % SEPARATOR.join(ledger.unmarked(behaviour) for behaviour in behaviours))


def named(body):
    return body.partition(PREFIX)[2].split(SEPARATOR)
