"""`rerecord-refactored`'s judgement of each frozen record; `tests_frozen_rerecord` reads and writes the records."""
import collections
import itertools
import os
import re
import sys

import case_history
import case_identity
import event
import frozen_record
import ledger
import replaces_case
from case_reader import old_cut_cases_all
from entry import write
from frozen_record import body_digest, body_line
from ledger import ITEM_RE, carries_mark, trailing_markers


def _is_suite_repair_green(lines, green, issue):
    """True when `green` is one of the own commits of a ticked ⟦suite-repair⟧ step of the ledger `lines`: only
    then may a frozen case's body at `green^` stand for its record. A suite-repair step ticked elsewhere in the
    ledger vouches for its own commits, never for another step's green; any lookup that fails refuses."""
    try:
        sha = case_history.commit_of(green)
    except OSError:
        return False
    for line in lines:
        match = ledger.ITEM_RE.match(line)
        if not match or match.group(1) == " " or not any(
                carries_mark(trailing_markers(match.group(2)), mark) for mark in ("suite-repair", "ci-repair")):
            continue
        try:
            if sha in case_history.step_commits(match.group(2), issue()):
                return True
        except (LookupError, OSError):
            continue
    return False


def _refactor_skip_reason(green, where, bodies, recorded_helpers):
    name, at, case = where
    digest, verified, head, before = bodies
    green_text = case_history.text_at(green, name, quiet=True)
    if verified is None or head is None or digest not in {body_digest(verified), body_digest(head), *map(
            body_digest, (b for c, b in old_cut_cases_all(green_text) if c == case)),
            *([body_digest(before)] if before else [])}:
        return "body digest matches neither green nor HEAD"
    # The record may hold the case's own file's digest (record, rerecord-earlier) or, for a Go case, the digest
    # over its file plus its sibling _test.go files this command writes below (#4606): either one matching green
    # is green's. Accepting only the first would skip a case a later step's refactor edits again.
    green_helpers = set()
    for transitive, scoped in itertools.product((True, False), (True, False)):
        green_helpers.add(case_identity.helper_digest(green_text, verified, transitive=transitive, scoped=scoped))
        green_helpers.add(body_digest("\n".join(sorted(case_identity.assertion_lines(
            case_identity.called_helpers(green, name, verified, transitive, scoped))))))
    if (digest != body_digest(head) or digest == body_digest(verified)) and recorded_helpers.get(
            (name, case), next(iter(green_helpers))) not in green_helpers:
        return "helpers digest differs from green's"
    return _assertion_lines_skip_reason(green, where, verified, head)


def _assertion_lines_skip_reason(green, where, verified, head):
    name, at, _ = where
    helpers = case_identity.called_helpers("HEAD", at, head)
    called = set(re.findall(r"^(?:func|def|function)\s+(\w+)", helpers, re.M))
    head_lines = [line for line in case_identity.checked_lines(head) if line.split("(")[0] not in called]
    verified_lines = case_identity.checked_lines(verified)
    verified_count = collections.Counter(verified_lines + case_identity.checked_lines(
        case_identity.called_helpers(green, name, verified + "\n" + head)))
    carried = collections.Counter(head_lines + case_identity.checked_lines(helpers))
    if (head_lines != verified_lines or not head_lines) and carried != verified_count:
        return "assertion lines of case plus helpers differ from green's"
    if head_lines == verified_lines and len(case_identity.checked_lines(helpers)) \
            != len(case_identity.checked_lines(case_identity.called_helpers(green, name, verified))):
        return "helper assertion count differs from green's"
    if not carried and case_identity.squeezed(head) != case_identity.squeezed(verified):
        return "case has no assertion lines and its body changed"
    return None


def shown_cases(phases):
    shown = set()
    for phase in phases:
        try:
            with open(".tdd/verify-%s-frozen-shown" % phase, encoding="utf-8") as handle:
                shown.update(tuple(line.split("\t")) for line in handle.read().splitlines())
        except OSError:
            continue
    return shown


def _asserted(rev, name, body):
    return collections.Counter(case_identity.assertion_statements(body)) + collections.Counter(
        case_identity.assertion_statements(case_identity.called_helpers(rev, name, body)))


def _head_record(name, case, head):
    head_text = case_history.text_at("HEAD", name, quiet=True)
    return body_line(name, case, head) + "\n" + frozen_record.helpers_line(
        name, case, case_identity.helper_digest_beside(
            name, head_text, "\n".join(case_identity.bodies_of(head_text, case))))


RefactoredRun = collections.namedtuple("RefactoredRun", "lines green issue exempt recorded_helpers rerecorded kept")


def refactored_rewrite(run):
    lines, green, issue, exempt, recorded_helpers, rerecorded, kept = run

    def skip(name, case, record, reason):
        write(sys.stderr, "skipped: %s %s (%s)" % (name, case, reason))
        return record

    seen = {}
    repaired = _is_suite_repair_green(lines, green, issue)

    def nth(rev, name, case, k):
        found = case_identity.bodies_of(case_history.text_at(rev, name, quiet=True), case)
        return found[k] if k < len(found) else None

    def rewrite_shown(record, ident, bodies, k):
        name, at, case = ident
        digest, head = bodies
        if kept is None or repaired or head is None or digest == body_digest(head) or (
                (name, case, body_digest(head)) not in kept[0]
                and (name, case, body_digest(head + "\n")) not in kept[0]):
            return None
        frozen = nth(green + "^", name, case, k)
        if frozen is None or body_digest(frozen) != digest:
            return None
        if _asserted(green, name, frozen) - _asserted("HEAD", at, head):
            return skip(name, case, record, "an assertion changed")
        kept[1].append((case, name))
        return _head_record(name, case, head)

    def rewrite(_, record, name, case, digest):
        if (name, case) in exempt:
            return record
        k = seen[(name, case)] = seen.get((name, case), -1) + 1
        verified = nth(green, name, case, k)
        head = nth("HEAD", name, case, k)
        at = name
        if head is None:
            at = os.path.normpath(case_identity.moved_path(name, case, [digest]))
            head = nth("HEAD", at, case, k)
        before = nth(green + "^", name, case, k) if repaired else None
        shown = rewrite_shown(record, (name, at, case), (digest, head), k)
        if shown is not None:
            return shown
        if kept is not None and not kept[2]:
            return record
        reason = _refactor_skip_reason(green, (name, at, case), (digest, verified, head, before), recorded_helpers)
        if reason:
            return skip(name, case, record, reason)
        if repaired and digest != body_digest(head):
            rerecorded.append((case, at))
        return _head_record(at, case, head)
    return rewrite


def read_verdicts():
    passed = {}
    for phase, ok in (("refactor", ("0", "skipped")), ("green", ("0",))):
        try:
            with open(".tdd/verdict-%s.exit" % phase, encoding="utf-8") as handle:
                passed[phase] = handle.read().strip() in ok
        except FileNotFoundError:
            passed[phase] = False
    return passed


def exempt_cases(lines):
    exempt = set()
    for line in lines:
        item = ITEM_RE.match(line)
        parsed = item and replaces_case.is_replaces_case_step(item.group(2)) and replaces_case.parse(item.group(2))
        if parsed:
            exempt.update((parsed[1], c) for c in parsed[0])
    return exempt


def log_rerecords(green, rerecorded, kept_cases):
    for case, at in rerecorded:
        event.mark_at(event.RunPlace(".", event.context(os.environ)), "tests-frozen-rerecorded",
                      ["case=" + case, "file=" + at, "commit=" + green])
    for case, at in kept_cases:
        event.mark_at(event.RunPlace(".", event.context(os.environ)), "tests-frozen-rerecorded",
                      ["case=" + case, "file=" + at, "commit=" + green, "reason=assertions-kept"])
