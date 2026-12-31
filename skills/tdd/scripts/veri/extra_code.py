"""The ledger step that removes the code of the behaviours a branch REJECT left unpinned."""
import ledger

PREFIX = "delete the extra code of what verify-branch rejected: "
SEPARATOR = "; "
INSIDE = ";\N{NO-BREAK SPACE}"


def step(behaviours):
    held = (ledger.unmarked(behaviour).replace(SEPARATOR, INSIDE) for behaviour in behaviours)
    return PREFIX + "%s ⟦diff-checked⟧ ⟦branch-repair⟧" % SEPARATOR.join(held)


def recognises(step):
    return step.startswith(PREFIX) and ledger.carries_mark(ledger.trailing_markers(step), "branch-repair")


def named(body):
    return body.partition(PREFIX)[2].split(SEPARATOR)
