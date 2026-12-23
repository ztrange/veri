"""wrong-test-route.sh's decision, run in-process."""
if __name__ == "__main__": __import__("runpy").run_path(__import__("sys").path[0] + "/pycache_prefix.py")
import collections
import os
import re
import shlex
import sys

import entry
import frozen_record
import reroute_events
import tunables
from case_reader import (
    _js_title_pattern,
    cut_prefix,
    defined_name,
    file_defines,
    is_test_path,
    live_titles,
    strip_param_suffix,
)
from wrong_test_claims import (
    cited_as_pattern,
    claims,
    contradicted,
    files,
    fixture,
    helper_file,
    is_none,
    named_cases,
    prose_claim,
    spellings,
    test_files,
    text,
    wrong_test_cases,
)

USAGE = ("usage: wrong-test-route.sh --spec <spec-file> <green-report> <red-test-id> (prints red <case>,"
         " fixture <path> <name>, repair <case> <superseded>…, supersede <cases>,"
         " supersede-diff <cases>, prep <cases>, test-text <path>:<line>… or revise; repair-exhausted <case> on exit 1;"
         " a WRONG_TEST naming no case gets one extra repair after the free reroute, then repair-exhausted and exit 1)")

GreenStep = collections.namedtuple("GreenStep", "report own_id step")
REVISE = "revise"


def _defining_files(case):
    return [os.path.relpath(os.path.join(root, name)) for root, name, *_ in test_files()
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
    for root, name, py_file, go_file, js_file in test_files():
        content = text(os.path.join(root, name))
        defined = defined_name(case, content, py_file, go_file)
        if defined:
            return defined
        found = live_titles(case, content) if js_file else []
        if found and cut is None:
            return found[0]
        titles.update(found)
    return titles.pop() if len(titles) == 1 else None


def _resolves(name):
    return any(file_defines(os.path.join(root, file), name, any_title=True) for root, file, *_ in test_files())


def _seen_as_title(name):
    """True when name is the title argument of an it(…)/test(…) call, or sits inside an emit(…) call, in any
    searched file, live or not: a .d.ts, a config file, a comment and markdown count (#1957, #3543)."""
    title = _js_title_pattern(name)
    emit = re.compile(r"\bemit\([^)\n]*?" + re.escape(name))
    for root, file in files():
        content = text(os.path.join(root, file))
        if name in content and (title.search(content) or emit.search(content)):
            return True
    return False


def _names_a_case(name, own_id):
    """A spelling counts as a named case when it is case-shaped (test_…, Test…: a misspelt or vanished case
    still names one), is the own red case, resolves to a defined case or helper, or is seen in title position
    (an it(…)/test(…) title or inside emit(…)) anywhere in the searched files; any other backticked or quoted
    value is prose (#3543)."""
    return (re.fullmatch(r"test_\w+|Test[A-Z]\w*", name) or _is_own(name, own_id) or _resolves(name)
            or helper_file(name, own_id) is not None or _seen_as_title(name))


def _supersedes_own(report, own_id):
    """A SUPERSEDED: name that expands to the own red case names a case: #1957 owns revise for it."""
    for claim in claims(report, "SUPERSEDED"):
        case = _superseded_claim_case(claim)
        found = case and _exists(case)
        if found and _is_own(found, own_id):
            return True
    return False


def _unparseable_claim(report, own_id):
    if any(_names_a_case(c, own_id) for c in named_cases(report)) or _supersedes_own(report, own_id):
        return False
    for claim in claims(report, "WRONG_TEST"):
        if not is_none(claim.strip()):
            return True
    return any(prose_claim(line) and not any(True for _ in spellings(line)) for line in text(report).splitlines())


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
    return _existing_other(contradicted(report), own_id)


def _recorded_cases(step):
    return frozen_record.recorded_cases(step)


def _recorded(report, step, own_id):
    cases = _recorded_cases(step)
    own = _case_name(own_id)
    if own in set(named_cases(report)) and route(report, own_id) is not None:
        cases.add(own)
    for case in named_cases(report):
        case = case.rpartition(" > ")[2]
        if case in cases:
            return case
    return None


def _superseded_case(body):
    quoted = re.match(r'(?:`[^`]+`\s+)?(?:"([^"]+)"|“([^”]+)”)', body)
    if quoted:
        return quoted.group(1) or quoted.group(2)
    separated = re.match(r'\S.*\s+[›>]\s+(?:"([^"]+)"$|(\S.*)$)', body)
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


def _superseded(green):
    report, own_id, step = green
    own = _recorded_cases(step)
    cases = []
    for claim in claims(report, "SUPERSEDED"):
        case = _superseded_claim_case(claim)
        if case in own:
            continue
        if not case:
            entry.write(sys.stderr, "the line carried no case name: SUPERSEDED:" + claim)
            continue
        found = _exists(case)
        if found is None:
            entry.write(sys.stderr, "no defined test case resolves: SUPERSEDED:" + claim)
        if found and found not in cases and not (own_id and _is_own(found, own_id)):
            cases.append(found)
    return cases


def _unresolved_superseded(green):
    report, own_id, step = green
    own = _recorded_cases(step)
    cases = (_superseded_claim_case(claim) for claim in claims(report, "SUPERSEDED"))
    return [case for case in cases
            if case and case not in own and not _is_own(case, own_id) and not os.path.isfile(case)
            and (_exists(case) is None or len(_defining_files(case)) > 1)]


def production_finding(reason):
    for line in reason.splitlines():
        if not line.startswith("TEST_TEXT:"):
            for found in re.finditer(r"(?<![\w./-])([\w./-]+):\d+\b", line):
                if not is_test_path(found.group(1)):
                    return True
    return False


def _test_text(report, step):
    """Every `TEST_TEXT: <path>:<line>` value of <report> when each names a test path the step's
    frozen record holds; else [] (#4885)."""
    cited = [claim.strip() for claim in claims(report, "TEST_TEXT")]
    if production_finding(text(report)):
        return []
    frozen = frozen_record.recorded_paths(step)
    paths = [re.match(r"^(\S+):\d+$", claim) for claim in cited]
    if not all(m and os.path.normpath(m.group(1)) in frozen for m in paths):
        return []
    return cited


def _supersede(report, own_id, older, recorded):
    if any(c not in older and _exists(c) for c in named_cases(report)):
        entry.write(sys.stdout, REVISE)
        return 3
    own = _case_name(own_id)
    if own in recorded:
        entry.write(sys.stdout, "supersede-diff " + " ".join(older))
    else:
        where = [_defining_file(c) for c in older]
        if None in where:
            entry.write(sys.stderr, "a superseded case is defined in no test file or in several: %s"
                  % " ".join(c for f, c in zip(where, older, strict=True) if f is None))
            return 2
        ids = (shlex.quote(_file_case(f, c)) for f, c in zip(where, older, strict=True))
        entry.write(sys.stdout, "supersede " + " ".join(ids))
    return 0


def _contradicted_file(report, case):
    given = [m.group(1) for m in (re.search(r"(\S+)::" + re.escape(case) + r"\s*$", line)
                                  for line in ("CONTRADICTS:" + c for c in claims(report, "CONTRADICTS"))) if m]
    return given[-1] if given else _defining_file(case)


def _routes_to_repair(green, rerouted):
    report, own_id, step = green
    return _unparseable_claim(report, own_id) or not rerouted and (
        _existing_other(named_cases(report), own_id)
        or any(cited_as_pattern(report, c) for c in named_cases(report))
        or any(_is_own(c, own_id) for c in contradicted(report))
        or reroute_events.green_revised(step) and any(_is_own(c, own_id) for c in wrong_test_cases(report))
        or fixture(report, own_id) is not None and any(_is_own(c, own_id) for c in wrong_test_cases(report)))


def _answer_repair(report, own_id, step, repair):
    superseded = _superseded(GreenStep(report, None, step))
    if superseded != _superseded(GreenStep(report, own_id, step)):
        entry.write(sys.stdout, REVISE)
        return 3
    entry.write(sys.stdout, " ".join(shlex.quote(c) for c in
        ["repair", repair] + [c for c in superseded if c != repair and c not in _recorded_cases(step)]))
    return 0


def _answer_repair_exhausted(report, own_id, step):
    if _unparseable_claim(report, own_id) and any(
            e.get("kind") == "repair" for e in reroute_events.reroutes(step)[1:]):
        entry.write(sys.stdout, "repair-exhausted " + _case_name(own_id))
        return 1
    return None


def _answer_red(report, own_id, step, case):
    where = None
    if "::" not in case:
        where = _contradicted_file(report, case)
        if where is None:
            entry.write(sys.stderr, "the contradicted case %s is defined in no test file or in several" % case)
            return 2
    exhausted = _answer_repair_exhausted(report, own_id, step)
    if exhausted is not None:
        return exhausted
    entry.write(sys.stdout, "red " + shlex.quote(_file_case(where, case) if where else case))
    return 0


def _answer_fixture(report, own_id, step, rerouted):
    helper = None if rerouted or "⟦fixture-repair⟧" in step or any(
        _is_own(c, own_id) for c in contradicted(report)) else fixture(report, own_id)
    if helper is not None and not any(_is_own(c, own_id) for c in wrong_test_cases(report)):
        entry.write(sys.stdout, "fixture %s %s" % helper)
        return 0
    return None


def _answer_undefined(report, own_id, step):
    ghosts = [c for c in contradicted(report) if not _is_own(c, own_id) and not _exists(c)]
    if _existing_other(wrong_test_cases(report), own_id):
        ghosts = [c for c in ghosts if re.match(r"test_|Test[A-Z]", c)]
    if ghosts:
        entry.write(sys.stderr, "the contradicted case %s is defined in no test file" % " ".join(ghosts))
        return 2
    unresolved = _unresolved_superseded(GreenStep(report, own_id, step))
    if unresolved:
        entry.write(
            sys.stderr, "the superseded case %s is defined in no test file or in several" % " ".join(unresolved)
        )
        return 2
    return None


def _answer_prep(report, own_id, step):
    cases = _superseded(GreenStep(report, own_id, step))
    other = route(report, own_id)
    if other is not None:
        defining = _defining_files(other)
        if len(defining) != 1:
            entry.write(sys.stderr, "the contradicted case %s is not defined in exactly one test file: %s"
                  % (other, " ".join(defining)))
            return 2
        cases.append(other)
    prep = [_file_case(_defining_file(c), c) for c in cases]
    if prep:
        entry.write(sys.stdout, "prep " + " ".join(prep))
        return 0
    return None


def _answer_without_case(report, own_id, step, rerouted):
    code = _answer_fixture(report, own_id, step, rerouted)
    if code is None:
        code = _answer_repair_exhausted(report, own_id, step)
    if code is None:
        code = _answer_undefined(report, own_id, step)
    if code is not None:
        return code
    if _routes_to_repair(GreenStep(report, own_id, step), rerouted):
        file, sep, _ = own_id.partition("::")
        entry.write(sys.stdout, "repair " + shlex.quote((file + sep if sep else "") + _case_name(own_id)))
        return 0
    code = _answer_prep(report, own_id, step) if rerouted else None
    if code is not None:
        return code
    entry.write(sys.stdout, REVISE)
    return 3


def main(argv):
    if len(argv) != 4 or argv[0] != "--spec" or not all(argv[1:]):
        entry.write(sys.stderr, USAGE)
        return 2
    report, own_id = argv[2:]
    step = tunables.read("VERI_STEP")
    rerouted = reroute_events.rerouted(step)
    test_text = _test_text(report, step)
    if test_text:
        entry.write(sys.stdout, "test-text " + " ".join(test_text))
        return 0
    repair = None if rerouted else _recorded(report, step, own_id)
    if repair is not None:
        return _answer_repair(report, own_id, step, repair)
    recorded = _recorded_cases(step)
    older = [] if rerouted else [c for c in _superseded(GreenStep(report, own_id, step)) if c not in recorded]
    if len(older) >= 2:
        return _supersede(report, own_id, older, recorded)
    case = None if rerouted else route(report, own_id)
    if case is None and len(older) == 1:
        case = older[0]
    if case is not None:
        return _answer_red(report, own_id, step, case)
    return _answer_without_case(report, own_id, step, rerouted)


if __name__ == "__main__":
    entry.run(main, sys.argv[1:])
