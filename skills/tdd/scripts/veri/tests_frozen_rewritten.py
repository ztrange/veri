"""The judgement of a frozen record line after a refactor or a rebase rewrote the history under it."""
import collections
import itertools
import os
import re
import shlex
import sys

import case_history
import case_identity
import event
import event_log
import frozen_record
import ledger
import replaces_case
from case_reader import brace_cut_go, old_cut_cases_all
from entry import write
from frozen_record import body_digest, body_line, body_record, helper_records
from ledger import ITEM_RE, carries_mark, trailing_markers


def nth(text, case, k):
    found = case_identity.bodies_of(text, case)
    return found[k] if k < len(found) else None


_HEAD = "HEAD"
_RecordLine = collections.namedtuple("_RecordLine", "owner text frozen")


def by_line(rewrite):
    return lambda owner, text, *frozen: rewrite(_RecordLine(owner, text, frozen))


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
    helpers = case_identity.called_helpers(_HEAD, at, head)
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


_HeadCase = collections.namedtuple("_HeadCase", "name case head")


def _head_record(found):
    name, case, head = found
    head_text = case_history.text_at(_HEAD, name, quiet=True)
    return body_line(name, case, head) + "\n" + frozen_record.helpers_line(
        name, case, case_identity.helper_digest_beside(
            name, head_text, "\n".join(case_identity.bodies_of(head_text, case))))


RefactoredRun = collections.namedtuple("RefactoredRun", "lines green exempt recorded_helpers rerecorded kept issue")


def _skip(name, case, record, reason):
    write(sys.stderr, "skipped: %s %s (%s)" % (name, case, reason))
    return record


_Twin = collections.namedtuple("_Twin", "name case k")


def _nth_at(rev, twin):
    return nth(case_history.text_at(rev, twin.name, quiet=True), twin.case, twin.k)


def _shown_record(run, record, twin, place):
    """The record of a case its verifiers were shown changed, else None."""
    name, case, _ = twin
    digest = body_record(record)[2]
    at, head = place
    green, kept = run.green, run.kept
    if kept is None or head is None or digest == body_digest(head) or (
            (name, case, body_digest(head)) not in kept[0]
            and (name, case, body_digest(head + "\n")) not in kept[0]):
        return None
    frozen = _nth_at(green + "^", twin)
    if frozen is None or body_digest(frozen) != digest:
        return None
    if _asserted(green, name, frozen) - _asserted(_HEAD, at, head):
        return _skip(name, case, record, "an assertion changed")
    kept[1].append((case, name))
    return _head_record(_HeadCase(name, case, head))


def _head_place(twin, digest):
    """(file, body) of `twin` at HEAD, followed to the file it moved to."""
    head = _nth_at(_HEAD, twin)
    if head is not None:
        return twin.name, head
    at = os.path.normpath(case_identity.moved_path(twin.name, twin.case, [digest]))
    return at, _nth_at(_HEAD, twin._replace(name=at))


def refactored_rewrite(run):
    lines, green, exempt, recorded_helpers, rerecorded, kept, issue = run
    seen = {}
    repaired = _is_suite_repair_green(lines, green, issue)

    def rewrite(line):
        record, (name, case, digest) = line.text, line.frozen
        if (name, case) in exempt:
            return record
        k = seen[(name, case)] = seen.get((name, case), -1) + 1
        twin = _Twin(name, case, k)
        verified = _nth_at(green, twin)
        at, head = _head_place(twin, digest)
        before = _nth_at(green + "^", twin) if repaired else None
        shown = None if repaired else _shown_record(run, record, twin, (at, head))
        if shown is not None:
            return shown
        if kept is not None and not kept[2]:
            return record
        reason = _refactor_skip_reason(green, (name, at, case), (digest, verified, head, before), recorded_helpers)
        if reason:
            return _skip(name, case, record, reason)
        if repaired and digest != body_digest(head):
            rerecorded.append((case, at))
        return _head_record(_HeadCase(at, case, head))
    return by_line(rewrite)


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


def mark_rerecorded(case, at, commit, reason=None):
    event.mark_at(event.RunPlace(".", event.context(os.environ)), "tests-frozen-rerecorded",
                  ["case=" + case, "file=" + at, "commit=" + commit, *(["reason=" + reason] if reason else [])])


def log_rerecords(green, rerecorded, kept_cases):
    for case, at in rerecorded:
        mark_rerecorded(case, at, green)
    for case, at in kept_cases:
        mark_rerecorded(case, at, green, "assertions-kept")


def log_rebased_rerecords(run):
    for case, at in run.passed:
        mark_rerecorded(case, at, case_history.commit_of(_HEAD), "verify-rebase-pass")


def helpers_recorded_in(earlier):
    recorded = {}
    for _, __, records in earlier:
        recorded.update(helper_records(records))
    return recorded


def _helpers_at(rev, name, body):
    """The helpers digest of `body` in `name` read at `rev`: the case's file and its Go siblings as `rev` holds them."""
    helpers = case_identity.called_helpers(rev, name, body)
    return body_digest("\n".join(sorted(case_identity.assertion_lines(helpers))))


_RebasedRun = collections.namedtuple(
    "_RebasedRun", "pre upstream ledger earlier owners helpers approved verified refused missing stale passed")


def _rebased_helpers_line(run, record, key, head):
    name, case = key
    recorded = run.helpers.get(key)
    if recorded is None:
        return record
    head_text = case_history.text_at(_HEAD, name, quiet=True)
    fresh = case_identity.helper_digest_beside(name, head_text, head)
    # An origin read that fails reads empty; the pre-rebase match keeps that from re-recording a helper the
    # branch added.
    if (recorded == fresh or _helpers_at(run.pre, name, head) != recorded
            or not (run.verified or _helpers_at(run.upstream, name, head) == _helpers_at(_HEAD, name, head))):
        return record
    run.stale.append(key)
    if _helpers_at(run.upstream, name, head) != _helpers_at(_HEAD, name, head):
        run.passed.add((case, name))
    return record.split("\nhelpers: ")[0] + "\n" + frozen_record.helpers_line(name, case, fresh)


def _earlier_cut_digests(rev, name, case):
    text = case_history.text_at(rev, name, quiet=True)
    return {body_digest(brace_cut_go(body)) for c, body in old_cut_cases_all(text) if c == case}


def _rebased_body_line(run, line, head):
    owner, record, (name, case, digest) = line
    helpers_rev = _approval(run, _HeadCase(name, case, head))
    before = case_history.cases_at(run.pre, name).get(case, "")
    if head == before and digest in _earlier_cut_digests(run.pre, name, case):
        run.stale.append((name, case))
        return body_line(name, case, head)
    helpers_kept = (name, case) in run.helpers and run.helpers[(name, case)] in (
        _helpers_at(run.pre, name, before),
        case_identity.helper_digest(case_history.text_at(run.pre, name, quiet=True), before))
    verified = run.verified and (helpers_kept or (name, case) not in run.helpers)
    if helpers_rev is None:
        upstream = case_history.cases_at(run.upstream, name).get(case)
        if body_digest(before) != digest or not (verified or head == upstream):
            run.refused.append("%s (%s)" % (case, owner))
            return record
        if head != upstream:
            run.passed.add((case, name))
    run.stale.append((name, case))
    if helpers_rev is None and run.verified and helpers_kept:
        helpers_rev = _HEAD
        if _helpers_at(run.upstream, name, head) != _helpers_at(_HEAD, name, head):
            run.passed.add((case, name))
    if helpers_rev:
        return body_line(name, case, head) + "\n" + frozen_record.helpers_line(
            name, case, _helpers_at(helpers_rev, name, head))
    return body_line(name, case, head)


def _rebased_line(run, line):
    owner, record, (name, case, digest) = line
    if run.owners.get((name, case), owner) != owner:
        return record
    head = case_history.cases_at(_HEAD, name).get(case)
    if head is None and not case_history.cases_at(run.pre, name).get(case):
        return None
    if head is None:
        paths = [path for who, path, _ in run.earlier if who == owner]
        run.missing.append("tests-frozen.sh: record %s names case %s, which %s does not hold at HEAD"
                           % (paths[0], case, name))
        return record
    if body_digest(head) == digest:
        return _rebased_helpers_line(run, record, (name, case), head)
    return _rebased_body_line(run, line, head)


def _tick_commit(pre, path, step):
    """The commit in the history of `pre` that ticked `step` in the ledger at `path`, else None."""
    tick = None
    for back in itertools.count():
        rev = "%s~%d" % (pre, back)
        items = ledger.ledger_items(case_history.text_at(rev, path, quiet=True))
        ticked = {ledger.unphased(m.group(2)) for m in items if m.group(1) != " "}
        if ledger.unphased(step) not in ticked:
            return tick
        tick = rev


def _approval(run, found):
    """The tick commit that approves `found.head`, None when unapproved."""
    name, case, head = found
    for step in run.approved.get(case, ()):
        tick = _tick_commit(run.pre, run.ledger, step)
        if tick and case_history.cases_at(tick, name).get(case) == head:
            return tick
    return None


_VERDICT = "verdict"


def _rebase_verified(events):
    """True when the last `verify-rebase` verdict is a PASS on a tree HEAD differs from only under .tdd/."""
    last = next((e for e in reversed(events) if e.get("event") == _VERDICT and e.get("phase") == "rebase"), {})
    return last.get(_VERDICT) == "PASS" and case_history.same_outside_tdd(last.get("tree", ""), _HEAD)


def rebased_run(pre, upstream, earlier, ledger_file):
    owners = {(body[0], body[1]): who
              for who, _, records in earlier for body in filter(None, map(body_record, records))}
    named, approved = collections.defaultdict(set), collections.defaultdict(set)
    events = event_log.events(".", "reroute", _VERDICT)
    for e in events:
        if e.get("kind") == "supersede-diff":
            named[e.get("step")].update(shlex.split(e.get("case") or ""))
        elif e.get("phase") == "diff" and e.get(_VERDICT) == "PASS":
            for case in named[e.get("step")]:
                approved[case].add(e.get("step"))
    return _RebasedRun(pre, upstream, ledger_file, earlier, owners, helpers_recorded_in(earlier), approved,
                       _rebase_verified(events), [], [], [], set())


def rebased_rewrite(run):
    def rewrite(line):
        return _rebased_line(run, line)
    return by_line(rewrite)
