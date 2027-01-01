"""The ledger step that removes code written ahead of its test."""
import ledger

MARK = "early-code"


def step(open_step):
    quoted = open_step.removesuffix(ledger.trailing_markers(open_step)).replace(" ", "\N{NO-BREAK SPACE}", 1)
    return "delete the code written ahead of its test: %s ⟦%s⟧ %s" % (quoted, MARK, ledger.DIFF_CHECKED_MARK)
