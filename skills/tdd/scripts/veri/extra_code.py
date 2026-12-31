"""The ledger step that removes the code of the behaviours a branch REJECT left unpinned."""
import os
import re

import ledger

REJECTED = "what verify-branch rejected: "
PREFIX = "delete the extra code of " + REJECTED
SEPARATOR = "; "
REMOVED_HEADING = "\n## Extra code this run removed\n"


def step(behaviours):
    inside = ";\N{NO-BREAK SPACE}"
    held = (ledger.unmarked(behaviour).replace(SEPARATOR, inside) for behaviour in behaviours)
    return PREFIX + "%s ⟦diff-checked⟧ %s" % (SEPARATOR.join(held), ledger.BRANCH_REPAIR_MARK)


def recognises(step):
    return step.startswith(PREFIX) and ledger.BRANCH_REPAIR_MARK in ledger.trailing_markers(step)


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


def removed(plan):
    """The behaviours <plan>'s extra-code steps name that its removed section gives a reason for."""
    section = plan.partition(REMOVED_HEADING)[2].partition("\n## ")[0]
    found = reasoned(line.removeprefix("- ") for line in section.split("\n"))
    bodies = (ledger.body(each.text) for each in ledger.ledger_steps(plan))
    return [behaviour for body in bodies
            for behaviour in named(body.removesuffix(ledger.trailing_markers(body)))
            if key(behaviour) in found]


def removed_listing(spec):
    """What follows an extra-code fragment: the behaviours the ledger beside <spec> records as removed."""
    path = re.sub(r"-spec\.md$", ".md", spec)
    behaviours = removed(ledger.read_ledger(path)) if os.path.exists(path) else []
    listed = "\n".join(f"- {behaviour}" for behaviour in behaviours)
    return f"\n\nBehaviours this run has already removed:\n{listed}".encode() if behaviours else b""


def repairs(step, needed):
    """One red/green step per behaviour <step> names that a line of <needed> gives a reason for, and one per line
    with a reason naming none of them."""
    found = reasoned(needed)
    behaviours = named(step.removesuffix(ledger.trailing_markers(step)))
    keys = {key(behaviour) for behaviour in behaviours}
    heads = [(re.match(r"(?:`[^`]*`|[^|])*", line)[0], line) for line in needed]
    unnamed = [ledger.flat(head) for head, line in heads
               if line[len(head) + 1:].strip() and keys.isdisjoint(reasoned([line]))]
    return ["fix %s%s %s" % (REJECTED, behaviour, ledger.BRANCH_REPAIR_MARK)
            for behaviour in [each for each in behaviours if key(each) in found] + unnamed]


def judged(step, lines):
    """<step> with <lines> before its trailing markers, so that it is still recognised."""
    markers = ledger.trailing_markers(step)
    return "\n".join((step.removesuffix(markers), *lines, markers))
