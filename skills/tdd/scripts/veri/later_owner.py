"""The later-owner reads: which later open step of the ledger owns a behaviour wrong-test-route.sh or
refactor-half.sh asks about."""
import re

import ledger as ledger_file
import tunables
from wrong_test_claims import claims


def _open_after():
    with open(ledger_file.ledger_path(".", tunables.read("VERI_ISSUE")), encoding="utf-8") as ledger:
        steps = ledger_file.ledger_steps(ledger.read())
    current = tunables.read("VERI_STEP")
    names = [step[6].strip() for step in steps]
    return ([step[6].strip() for step in steps[names.index(current) + 1:] if step[1] == "open"
                                                          and not ledger_file.is_skill_edit(step[6].strip())]
            if current in names else [])


def _criterion(spec, name):
    marker = re.search(r"⟦criterion (\d+)⟧", name)
    if marker is None:
        return None
    with open(spec, encoding="utf-8") as handle:
        body = handle.read().partition("## Acceptance criteria")[2]
    boxes = [m.group(2) for m in ledger_file.ledger_items(body)]
    index = int(marker.group(1)) - 1
    return boxes[index] if index < len(boxes) else None


def later(report, behaviour, spec):
    for claim in claims(report, "LATER_STEP"):
        named = claim.strip()
        return named if named in _open_after() else None
    try:
        after = _open_after()
    except OSError:
        return None
    return later_owner(behaviour, spec, after) or _ledger_owner(behaviour, tunables.read("VERI_STEP"), after) \
        or _word_owner(behaviour, tunables.read("VERI_STEP"), after)


# Words any step and any MISSING_TEST: line share, so they never tell one step's behaviour from another's.
STOPWORDS = frozenset(
    "when with that from into then this than there their them they what where which while also only each "
    "every have does file files exits exit returns return test tests step steps".split())


def _words(text):
    """The words of four letters or more in <text>, lowercased, with its `⟦criterion N⟧` markers, its `criterion N`
    prefixes and the STOPWORDS left out, and each with one trailing `s` dropped so a plural matches its singular."""
    text = re.sub(r"⟦[^⟧]*⟧|\bcriterion\s+\d+\s*:?", " ", text.lower())
    return {word.removesuffix("s") for word in set(re.findall(r"[^\W\d_]{4,}", text, re.UNICODE)) - STOPWORDS}


def _word_owner(behaviour, current, after):
    """The criterion-marked step of <after> sharing the most words with <behaviour> by _words, when they are at least
    three, at least half of <behaviour>'s words, and more than step <current> shares; the first such step on a tie;
    None for none, so incidental overlap leaves a MISSING_TEST missing (#4899)."""
    wanted = _words(behaviour)
    best, found = max(2, len(_words(current) & wanted)), None
    for name in after:
        shared = len(_words(name) & wanted) if "⟦criterion " in name else 0
        if shared > best and 2 * shared >= len(wanted):
            best, found = shared, name
    return found


def _ledger_owner(behaviour, current, after):
    """The first of the step names <after> that carries <current>'s ⟦criterion N⟧ marker and whose own text, markers
    removed, <behaviour> contains, compared case-insensitively: steps sharing a marker share its criterion text, so
    only their own texts tell them apart (#4721). A step without that marker never matches here."""
    marker = re.search(r"⟦criterion \d+⟧", current)
    wanted = behaviour.lower()
    for name in after:
        text = re.sub(r"⟦[^⟧]*⟧", "", name).strip().lower()
        if marker and marker.group(0) in name and text and text in wanted:
            return name
    return None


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
