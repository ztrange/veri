"""The ledger step that removes the code of the behaviours a branch REJECT left unpinned."""
import re

import ledger

REJECTED = "what verify-branch rejected: "
PREFIX = "delete the extra code of " + REJECTED
SEPARATOR = "; "
REPAIR_MARK = "⟦branch-repair⟧"


def step(behaviours):
    inside = ";\N{NO-BREAK SPACE}"
    held = (ledger.unmarked(behaviour).replace(SEPARATOR, inside) for behaviour in behaviours)
    return PREFIX + "%s ⟦diff-checked⟧ %s" % (SEPARATOR.join(held), REPAIR_MARK)


def recognises(step):
    return step.startswith(PREFIX) and ledger.carries_mark(ledger.trailing_markers(step), "branch-repair")


def named(body):
    return body.partition(PREFIX)[2].split(SEPARATOR)


def key(behaviour):
    return ledger.flat(re.sub("(?i)unpinned:", "", behaviour).strip().strip("`"))


def unjudged(step, lines):
    """The behaviours <step> names that do not have exactly one `<behaviour> | <why>` in <lines>."""
    behaviours = named(step.removesuffix(ledger.trailing_markers(step)))
    judged = reasoned(lines)
    return [behaviour for behaviour in behaviours if judged.count(key(behaviour)) != 1]


def reasoned(lines):
    """The key of each behaviour a `<behaviour> | <why>` of <lines> gives a reason for."""
    found = []
    for line in lines:
        for bar in re.finditer(r"\|", line):
            if line[bar.end():].strip():
                found.append(key(line[:bar.start()]))
    return found


def repairs(step, needed):
    """One red/green step per behaviour <step> names that a line of <needed> gives a reason for."""
    found = reasoned(needed)
    return ["fix %s%s %s" % (REJECTED, behaviour, REPAIR_MARK)
            for behaviour in named(step.removesuffix(ledger.trailing_markers(step))) if key(behaviour) in found]


def judged(step, lines):
    """<step> with <lines> before its trailing markers, so that it is still recognised."""
    markers = ledger.trailing_markers(step)
    return "\n".join((step.removesuffix(markers), *lines, markers))
