"""wrong-test-route.sh's decision, run in-process."""
if __name__ == "__main__": __import__("runpy").run_path(__import__("sys").path[0] + "/pycache_prefix.py")
import os
import re
import sys

import event_log
import frozen_record
import ledger as ledger_file
import tunables
from case_reader import (
    _js_title_pattern,
    cut_prefix,
    defined_name,
    defines_helper,
    file_defines,
    is_go_test_file,
    is_js_test_file,
    is_test_file,
    live_titles,
    strip_param_suffix,
)
from entry import write
from report import report_values

USAGE = ("usage: wrong-test-route.sh --spec <spec-file> <green-report> <red-test-id> (prints red <case>, missing"
         " <behaviour>, later <step>, fixture <path> <name>, repair <case> <superseded>…, supersede <cases>,"
         " supersede-diff <cases>, prep <cases>, test-text <path>:<line>… or revise; repair-exhausted <case> on exit 1;"
         " a WRONG_TEST naming no case gets one extra repair after the free reroute, then repair-exhausted and exit 1)")


SKIPPED = (".git", ".tdd", ".venv", "node_modules")


def _files():
    for root, dirs, files in os.walk("."):
        dirs[:] = [d for d in dirs if d not in SKIPPED]
        for name in files:
            if os.path.isfile(os.path.join(root, name)):
                yield root, name


def _test_files():
    for root, name in _files():
        py = is_test_file(name)
        go = is_go_test_file(name)
        js = is_js_test_file(name, root)
        if py or go or js:
            yield root, name, py, go, js


def _defining_files(case):
    return [os.path.relpath(os.path.join(root, name)) for root, name, *_ in _test_files()
            if file_defines(os.path.join(root, name), case)]


def _defining_file(case):
    found = _defining_files(case)
    return found[0] if len(found) == 1 else None


def _file_case(file, case):
    return file + "::" + case


def _exists(case):
    case = strip_param_suffix(case)
    cut = cut_prefix(case)
    titles = set()
    for root, name, py_file, go_file, js_file in _test_files():
        with open(os.path.join(root, name), encoding="utf-8", errors="replace") as handle:
            text = handle.read()
        defined = defined_name(case, text, py_file, go_file)
        if defined:
            return defined
        found = live_titles(case, text) if js_file else []
        if found and cut is None:
            return found[0]
        titles.update(found)
    return titles.pop() if len(titles) == 1 else None


def _fixture(report, own_id):
    own_file = os.path.normpath(own_id.partition("::")[0]) if "::" in own_id else None
    for name in _named_cases(report):
        if name.startswith(("test_", "Test")) or _cited_as_pattern(report, name):
            continue
        for root, file, py_file, go_file, _js_file in _test_files():
            path = os.path.join(root, file)
            if own_file is not None and os.path.normpath(path) != own_file:
                continue
            with open(path, encoding="utf-8", errors="replace") as handle:
                if defines_helper(name, handle.read(), py_file, go_file):
                    return os.path.normpath(path), name
    return None


def _cited_as_pattern(report, name):
    cited = re.compile(r"`%s`\s+is\s+the\s+correct\b|\bas\s+`%s`\s+does\b" % (re.escape(name), re.escape(name)))
    return any(cited.search(claim) for claim in _claims(report, "WRONG_TEST"))


def _text(report):
    with open(report, encoding="utf-8", errors="replace") as handle:
        return handle.read()


def _claims(report, key):
    """The value of every `key:` line, a bare line-start prefix: no space required, none removed."""
    return report_values(_text(report), key, space="kept", splitlines=True)


def _spellings(line):
    yield from re.findall(r"\btest_\w+", line)
    yield from re.findall(r"\bTest[A-Z]\w*", line)
    yield from re.findall(r"`([^`]+)`", line)
    yield from re.findall(r'"([^"]+)"', line)
    yield from re.findall(r"“([^”]+)”", line)
    yield from re.findall(r"\S\s+›\s+(\S.*?)\s*$", line)


def _contradicted(report):
    for claim in _claims(report, "CONTRADICTS"):
        yield from _spellings(claim)


def _wrong_test_cases(report):
    for claim in _claims(report, "WRONG_TEST"):
        yield from _spellings("WRONG_TEST:" + claim)


def _named_cases(report):
    yield from _contradicted(report)
    yield from _wrong_test_cases(report)


def _is_none(body):
    return re.match(r"none\b", body, re.IGNORECASE)


def _defined_anywhere(name):
    for root, file in _files():
        py, go, js = file.endswith(".py"), file.endswith(".go"), file.endswith((".js", ".jsx", ".ts", ".tsx"))
        if py or go or js:
            with open(os.path.join(root, file), encoding="utf-8", errors="replace") as handle:
                if defines_helper(name, handle.read(), py, go):
                    return True
    return False


def _resolves(name):
    return any(file_defines(os.path.join(root, file), name, any_title=True) for root, file, *_ in _test_files())


def _seen_as_title(name):
    """True when name is the title argument of an it(…)/test(…) call, or sits inside an emit(…) call, in any
    searched file, live or not: a .d.ts, a config file, a comment and markdown count (#1957, #3543)."""
    title = _js_title_pattern(name)
    emit = re.compile(r"\bemit\([^)\n]*?" + re.escape(name))
    for root, file in _files():
        with open(os.path.join(root, file), encoding="utf-8", errors="replace") as handle:
            text = handle.read()
        if name in text and (title.search(text) or emit.search(text)):
            return True
    return False


def _names_a_case(name, own_id):
    """A spelling counts as a named case when it is case-shaped (test_…, Test…: a misspelt or vanished case
    still names one), is the own red case, resolves to a defined case or helper, or is seen in title position
    (an it(…)/test(…) title or inside emit(…)) anywhere in the searched files; any other backticked or quoted
    value is prose (#3543)."""
    return (re.fullmatch(r"test_\w+|Test[A-Z]\w*", name) or _is_own(name, own_id) or _resolves(name)
            or _defined_anywhere(name) or _seen_as_title(name))


def _supersedes_own(report, own_id):
    """A SUPERSEDED: name that expands to the own red case names a case: #1957 owns revise for it."""
    for claim in _claims(report, "SUPERSEDED"):
        case = _superseded_claim_case(claim)
        found = case and _exists(case)
        if found and _is_own(found, own_id):
            return True
    return False


def _unparseable_claim(report, own_id):
    if any(_names_a_case(c, own_id) for c in _named_cases(report)) or _supersedes_own(report, own_id):
        return False
    for claim in _claims(report, "WRONG_TEST"):
        if not _is_none(claim.strip()):
            return True
    return any(_prose_claim(line) and not any(True for _ in _spellings(line)) for line in _text(report).splitlines())


def _prose_claim(line):
    if line.startswith("WRONG_TEST:"):
        return False
    return any(not re.search(r'\bnot\s+(a\s+)?$', line[:m.start()])
               and not re.search(r'[\'"`“‘]$', line[:m.start()])
               for m in re.finditer("WRONG_TEST", line))


def _case_name(test_id):
    return test_id.rpartition("::")[2]


def _is_own(case, own_id):
    tail = _case_name(own_id)
    if case == tail:
        return True
    if not tail.endswith(" " + case):
        return False
    words = tail.split(" ")
    longer = (" ".join(words[i:]) for i in range(len(words)))
    return not any(len(t) > len(case) and t != tail and _exists(t) for t in longer)


def _existing_other(cases, own_id):
    for case in cases:
        if not _is_own(case, own_id):
            found = _exists(case)
            if found and not _is_own(found, own_id):
                return found
    return None


def route(report, own_id):
    return _existing_other(_contradicted(report), own_id)


def _recorded_cases(step):
    return frozen_record.recorded_cases(step)


def _recorded(report, step, own_id):
    cases = _recorded_cases(step)
    own = _case_name(own_id)
    if own in set(_named_cases(report)) and route(report, own_id) is not None:
        cases.add(own)
    for case in _named_cases(report):
        case = case.rpartition(" > ")[2]
        if case in cases:
            return case
    return None


def _superseded_case(body):
    quoted = re.match(r'(?:`[^`]+`\s+)?(?:"([^"]+)"|“([^”]+)”)', body)
    if quoted:
        return quoted.group(1) or quoted.group(2)
    separated = re.match(r'\S+\s+›\s+(?:"([^"]+)"$|(\S.*)$)', body)
    if separated:
        return (separated.group(1) or separated.group(2)).strip()
    if _exists(body.strip()):
        return body.strip()
    prose = re.sub(r"^#\d+\s+", "", body).strip()
    if _exists(prose):
        return prose
    words = body.strip("`").split()
    return words[0].strip("`").rpartition("::")[2] if words else ""


def _superseded_claim_case(claim):
    return _superseded_case(re.sub(r"^[-*]\s+", "", claim.strip()))


def _superseded(report, step, own_id=None):
    own = _recorded_cases(step)
    cases = []
    for claim in _claims(report, "SUPERSEDED"):
        case = _superseded_claim_case(claim)
        if case in own:
            continue
        if not case:
            write(sys.stderr, "the line carried no case name: SUPERSEDED:" + claim)
            continue
        found = _exists(case)
        if found is None:
            write(sys.stderr, "no defined test case resolves: SUPERSEDED:" + claim)
        if found and found not in cases and not (own_id and _is_own(found, own_id)):
            cases.append(found)
    return cases


def _unresolved_superseded(report, step, own_id):
    own = _recorded_cases(step)
    cases = (_superseded_claim_case(claim) for claim in _claims(report, "SUPERSEDED"))
    return [case for case in cases
            if case and case not in own and not _is_own(case, own_id) and not os.path.isfile(case)
            and (_exists(case) is None or len(_defining_files(case)) > 1)]


def _step_events(step, name):
    try:
        events = event_log.read_events(".tdd/events.jsonl", skip_unreadable=True)
    except OSError:
        return []
    latest_resume = max((i for i, e in enumerate(events) if e.get("event") == "resume"), default=-1)
    return [e for i, e in enumerate(events)
            if i > latest_resume and e.get("event") == name and e.get("step") == step]


def _reroutes(step):
    return _step_events(step, "reroute")


def _green_revised(step):
    return any(e.get("phase") == "green" for e in _step_events(step, "revise"))


def _rerouted(step):
    # A test-text reroute (#4885) sends a verify-green REJECT of frozen test text to a red revise; it is
    # not the step's one free reroute, so it leaves the red, repair, supersede and fixture routes free.
    return any(e.get("kind") != "test-text" for e in _reroutes(step))


def missing_reroutes(step):
    """The `reroute` events of kind `missing` naming <step> since the last `resume`, in `.tdd/events.jsonl` of the
    cwd."""
    return sum(1 for e in _reroutes(step) if e.get("kind") == "missing")


def _test_text(report, step):
    """Every `TEST_TEXT: <path>:<line>` value of <report> when each names a test path the step's
    frozen record holds; else [] (#4885)."""
    cited = [claim.strip() for claim in _claims(report, "TEST_TEXT")]
    frozen = frozen_record.recorded_paths(step)
    paths = [re.match(r"^(\S+):\d+$", claim) for claim in cited]
    if not all(m and os.path.normpath(m.group(1)) in frozen for m in paths):
        return []
    return cited


def _missing(report):
    claims = _claims(report, "MISSING_TEST")
    for claim in claims:
        behaviour = claim.strip()
        if _is_none(behaviour):
            return None
        if behaviour:
            return behaviour
    if claims:
        write(sys.stderr, "no well-formed MISSING_TEST: line was found")
    return None


def _open_after():
    with open(ledger_file.ledger_path(".", tunables.read("VERI_ISSUE")), encoding="utf-8") as ledger:
        steps = ledger_file.ledger_steps(ledger.read())
    current = tunables.read("VERI_STEP")
    names = [step[6].strip() for step in steps]
    return ([step[6].strip() for step in steps[names.index(current) + 1:] if step[1] == "open"]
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


def _later(report, behaviour, spec):
    for claim in _claims(report, "LATER_STEP"):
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


def _supersede(report, own_id, older, recorded):
    if any(c not in older and _exists(c) for c in _named_cases(report)):
        write(sys.stdout, "revise")
        return 3
    own = _case_name(own_id)
    if own in recorded:
        write(sys.stdout, "supersede-diff " + " ".join(older))
    else:
        where = [_defining_file(c) for c in older]
        if None in where:
            write(sys.stderr, "a superseded case is defined in no test file or in several: %s"
                  % " ".join(c for f, c in zip(where, older, strict=True) if f is None))
            return 2
        write(sys.stdout, "supersede " + " ".join(_file_case(f, c) for f, c in zip(where, older, strict=True)))
    return 0


def _contradicted_file(report, case):
    given = [m.group(1) for m in (re.search(r"(\S+)::" + re.escape(case) + r"\s*$", line)
                                  for line in ("CONTRADICTS:" + c for c in _claims(report, "CONTRADICTS"))) if m]
    return given[-1] if given else _defining_file(case)


def _routes_to_repair(report, own_id, step, rerouted):
    return _unparseable_claim(report, own_id) or not rerouted and (
        _existing_other(_named_cases(report), own_id)
        or any(_cited_as_pattern(report, c) for c in _named_cases(report))
        or any(_is_own(c, own_id) for c in _contradicted(report))
        or _green_revised(step) and any(_is_own(c, own_id) for c in _wrong_test_cases(report))
        or _fixture(report, own_id) is not None and any(_is_own(c, own_id) for c in _wrong_test_cases(report)))


def main(argv):
    if len(argv) != 4 or argv[0] != "--spec" or not all(argv[1:]):
        write(sys.stderr, USAGE)
        return 2
    spec, argv = argv[1], argv[2:]
    step = tunables.read("VERI_STEP")
    rerouted = _rerouted(step)
    missing = _missing(argv[0])
    if missing:
        later = _later(argv[0], missing, spec)
        if later:
            write(sys.stdout, "later " + later)
            return 0
        budget = tunables.get("VERI_MISSING_REROUTE_BUDGET", unless_empty=True)
        if missing_reroutes(step) >= int(budget):
            write(sys.stdout, "missing-exhausted " + missing)
            return 1
        write(sys.stdout, "missing " + missing)
        return 0
    test_text = _test_text(argv[0], step)
    if test_text:
        write(sys.stdout, "test-text " + " ".join(test_text))
        return 0
    repair = None if rerouted else _recorded(argv[0], step, argv[1])
    if repair is not None:
        superseded = _superseded(argv[0], step)
        if superseded != _superseded(argv[0], step, argv[1]):
            write(sys.stdout, "revise")
            return 3
        write(sys.stdout, " ".join(
            ["repair", repair] + [c for c in superseded if c != repair and c not in _recorded_cases(step)]))
        return 0
    recorded = _recorded_cases(step)
    older = [] if rerouted else [c for c in _superseded(argv[0], step, argv[1]) if c not in recorded]
    if len(older) >= 2:
        return _supersede(argv[0], argv[1], older, recorded)
    case = None if rerouted else route(argv[0], argv[1])
    if case is None and len(older) == 1:
        case = older[0]
    where = None
    if case is not None and "::" not in case:
        where = _contradicted_file(argv[0], case)
        if where is None:
            write(sys.stderr, "the contradicted case %s is defined in no test file or in several" % case)
            return 2
    fixture = None if case is not None or rerouted or "⟦fixture-repair⟧" in step or any(
        _is_own(c, argv[1]) for c in _contradicted(argv[0])) else _fixture(argv[0], argv[1])
    if fixture is not None and not any(_is_own(c, argv[1]) for c in _wrong_test_cases(argv[0])):
        write(sys.stdout, "fixture %s %s" % fixture)
        return 0
    if _unparseable_claim(argv[0], argv[1]) and any(e.get("kind") == "repair" for e in _reroutes(step)[1:]):
        write(sys.stdout, "repair-exhausted " + _case_name(argv[1]))
        return 1
    ghosts = [c for c in _contradicted(argv[0]) if not _is_own(c, argv[1]) and not _exists(c)]
    if _existing_other(_wrong_test_cases(argv[0]), argv[1]):
        ghosts = [c for c in ghosts if re.match(r"test_|Test[A-Z]", c)]
    if case is None and ghosts:
        write(sys.stderr, "the contradicted case %s is defined in no test file" % " ".join(ghosts))
        return 2
    unresolved = _unresolved_superseded(argv[0], step, argv[1]) if case is None else []
    if unresolved:
        write(sys.stderr, "the superseded case %s is defined in no test file or in several" % " ".join(unresolved))
        return 2
    if case is None and _routes_to_repair(argv[0], argv[1], step, rerouted):
        file, sep, _ = argv[1].partition("::")
        write(sys.stdout, "repair " + (file + sep if sep else "") + _case_name(argv[1]))
        return 0
    if case is None and rerouted:
        cases = _superseded(argv[0], step, argv[1])
        contradicted = route(argv[0], argv[1])
        if contradicted is not None:
            defining = _defining_files(contradicted)
            if len(defining) != 1:
                write(sys.stderr, "the contradicted case %s is not defined in exactly one test file: %s"
                      % (contradicted, " ".join(defining)))
                return 2
            cases.append(contradicted)
        prep = [_file_case(_defining_file(c), c) for c in cases]
        if prep:
            write(sys.stdout, "prep " + " ".join(prep))
            return 0
    if case is None:
        write(sys.stdout, "revise")
        return 3
    write(sys.stdout, "red " + (_file_case(where, case) if where else case))
    return 0


if __name__ == "__main__":
    import entry
    entry.run(main, sys.argv[1:])
