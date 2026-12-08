"""The later-owner reads: which later open step of the ledger owns a behaviour refactor-half.sh asks about."""
import re

import ledger as ledger_file


def _criterion(spec, name):
    marker = re.search(r"⟦criterion (\d+)⟧", name)
    if marker is None:
        return None
    with open(spec, encoding="utf-8") as handle:
        body = handle.read().partition("## Acceptance criteria")[2]
    boxes = [m.group(2) for m in ledger_file.ledger_items(body)]
    index = int(marker.group(1)) - 1
    return boxes[index] if index < len(boxes) else None


def later_owner(behaviour, spec, after):
    """The first of the step names <after> whose criterion text in <spec> contains <behaviour> or is contained in it,
    compared case-insensitively; None for none."""
    wanted = behaviour.lower()
    for name in after:
        text = (_criterion(spec, name) or "").lower()
        if text and (text in wanted or wanted in text):
            return name
    return None


IDENTIFIER = re.compile(r"⟦criterion (\d+)⟧|\bcriterion (\d+)\b|\b([A-Z]+\d+)\b")


def later_owner_by_id(behaviour, spec, after):
    """The first of the step names <after> that <behaviour> names by an identifier: `criterion <k>` or `⟦criterion k⟧`
    naming the step's own ⟦criterion k⟧, or a requirement id (letters then digits, such as RPR3) the step's text or its
    criterion text in <spec> carries as a whole word; None for none (#4438)."""
    found = IDENTIFIER.findall(behaviour)
    numbers = {k or j for k, j, _ in found if k or j}
    ids = [i for _, _, i in found if i]
    for name in after:
        marker = re.search(r"⟦criterion (\d+)⟧", name)
        if marker and marker.group(1) in numbers:
            return name
        text = name + "\n" + (_criterion(spec, name) or "")
        if any(re.search(r"\b%s\b" % i, text) for i in ids):
            return name
    return None
