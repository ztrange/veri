"""The ledger step that removes the code of the behaviours a branch REJECT left unpinned."""
import re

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


def key(behaviour):
    return ledger.flat(re.sub("(?i)unpinned:", "", behaviour).strip().strip("`"))


def unjudged(step, lines):
    """The behaviours <step> names that do not have exactly one `<behaviour> | <why>` in <lines>."""
    behaviours = named(step.removesuffix(ledger.trailing_markers(step)))
    judged = []
    for line in lines:
        for bar in re.finditer(r"\|", line):
            if line[bar.end():].strip():
                judged.append(key(line[:bar.start()]))
    return [behaviour for behaviour in behaviours if judged.count(key(behaviour)) != 1]


def judged(step, lines):
    """<step> with <lines> before its trailing markers, so that it is still recognised."""
    markers = ledger.trailing_markers(step)
    return "\n".join((step.removesuffix(markers), *lines, markers))
