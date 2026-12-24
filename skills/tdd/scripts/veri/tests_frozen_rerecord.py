"""tests-frozen.sh's rerecord-* commands and the ledger tick's re-records."""
import collections
import functools
import itertools
import os
import re
import sys

import case_history
import case_identity
import event
import frozen_record
import ledger
import renamed_case
import replaces_case
import tunables
from case_reader import cut_cases, old_cut_cases_all
from entry import write
from frozen_record import body_digest, body_line, body_record, helper_records, record_path
from ledger import ITEM_RE, KIND_RE, carries_mark, trailing_markers

USAGE = ("usage: tests-frozen.sh record <record-file>|--step <step-text> [--red-case <red-test-id>] <test-file>... | "
         "check <record-file>|--step <step-text> | diff --step <step-text> | snapshot --step <step-text> | "
         "restore --step <step-text> | check-earlier <ledger> --step <step-text> [--except <case>]... | "
         "rerecord-earlier <ledger> --step <step-text> | rerecord-refactored <ledger> <green-sha> | "
         "rerecord-rebased <ledger> <pre-rebase-sha> | rerecord-approved <ledger> --approval <text> <case>... | "
         "path <step-text>")


def write_record(path, out):
    return frozen_record.write_record(path, out, open)


def rewrite_records(earlier, rewrite):
    return frozen_record.rewrite_records(earlier, rewrite, open)


def earlier_records(lines, step, strict=False):
    for line in lines:
        match = ledger.ITEM_RE.match(line)
        if not match or match.group(1) == " " or match.group(2) == step:
            continue
        path = record_path(match.group(2))
        if not os.path.exists(path):
            path = record_path(match.group(2).removesuffix(ledger.PENDING_MARK))
        try:
            with open(path, encoding="utf-8") as handle:
                records = handle.read().splitlines()
        except FileNotFoundError:
            continue
        except OSError:
            if strict:
                raise
            continue
        yield match.group(2), path, records


def issue():
    """The issue whose ledger holds the step: VERI_ISSUE, else the number of a `tdd/<n>-…` branch."""
    value = tunables.read("VERI_ISSUE")
    if value:
        return value
    found = re.match(r"tdd/(\d+)-", case_history.current_branch())
    return found.group(1) if found else ""


def is_diff_checked(line):
    kind = KIND_RE.search(trailing_markers(line))
    return bool(kind) and kind.group(1) == "diff-checked"


class _NoAnswer(Exception):
    """Why a command has no answer to give."""


def _exits_2_without_answer(command):
    @functools.wraps(command)
    def run(*args):
        try:
            return command(*args)
        except _NoAnswer as reason:
            write(sys.stderr, "tests-frozen.sh: %s" % reason)
            return 2
    return run


def _moved_to(name, case, recorded):
    """(path, body) of the one other file holding `case` at HEAD with `recorded`'s assertion lines, when HEAD no
    longer holds `name`; else None."""
    if case_history.text_at("HEAD", name, quiet=True):
        return None
    holders = []
    quoted_title = not name.endswith((".py", ".go"))
    for path in case_history.paths_holding("HEAD", case, escaped=quoted_title):
        if any(part.startswith(".") for part in path.split("/")[:-1]):
            continue
        bodies = case_identity.bodies_of(case_history.text_at("HEAD", path, quiet=True), case)
        if bodies:
            holders.append((path, bodies))
    if len(holders) != 1 or len(holders[0][1]) != 1:
        return None
    path, (body,) = holders[0]
    if case_identity.assertion_lines(body) != case_identity.assertion_lines(recorded):
        return None
    return path, body


def _enter_step_base(ledger, step):
    """Enter the repository root; (ledger lines, the step's base revision)."""
    root = case_history.toplevel()
    if root is None:
        raise _NoAnswer("not inside a git repository\n%s" % USAGE)
    try:
        with open(ledger, encoding="utf-8") as handle:
            lines = handle.read().splitlines()
    except OSError as error:
        raise _NoAnswer("%s\n%s" % (error, USAGE)) from error
    ledger = os.path.abspath(ledger)
    os.chdir(root)
    base = case_history.first_revision_with(step, ledger)
    if not base:
        raise _NoAnswer("no commit touches the ledger %s, so the step base is unknown" % ledger)
    return lines, base


def _nth(text, case, k):
    found = case_identity.bodies_of(text, case)
    return found[k] if k < len(found) else None


def _recorded_base(base, name, case, digest):
    for rev in case_history.revisions(name, since=base):
        if body_digest(case_history.cases_at(rev, name).get(case, "")) == digest:
            return rev
    return base


def _moved_line(found, case):
    text = case_history.text_at("HEAD", found[0], quiet=True)
    line = body_line(found[0], case, found[1])
    if case_identity.helpers_in(text, found[1]):
        line += "\n" + frozen_record.helpers_line(found[0], case, case_identity.helper_digest(text, found[1]))
    return line


def _renamed_case(base, frozen, head_text, before):
    name, old, digest = frozen
    case = case_identity.renamed_to(name, old, digest, head_text, set())
    if case is None:
        old_text = case_history.text_at(_recorded_base(base, name, old, digest), name, quiet=True)
        case = renamed_case.renamed_and_changed_to(old, old_text, head_text, set(before))
    return case


_RecordLine = collections.namedtuple("_RecordLine", "owner text frozen")


def _by_line(rewrite):
    return lambda owner, text, *frozen: rewrite(_RecordLine(owner, text, frozen))


EarlierRun = collections.namedtuple("EarlierRun", "base after seen moved")


def _earlier_line(run, record, frozen):
    """`record`, or the lines that replace it now that HEAD holds the `frozen` (name, case, digest) otherwise."""
    name, case, digest = frozen
    if name not in run.after:
        run.after[name] = case_history.cases_at("HEAD", name)
    before = case_history.cases_at(_recorded_base(run.base, name, case, digest), name)
    now = run.after[name].get(case)
    head_text = case_history.text_at("HEAD", name, quiet=True)
    if now is None:
        case = _renamed_case(run.base, frozen, head_text, before)
        now = run.after[name].get(case)
        if now is None:
            found = _moved_to(name, frozen[1], before.get(frozen[1], ""))
            if found:
                run.moved.append((frozen[1], found[0]))
                return _moved_line(found, frozen[1])
    k = run.seen[(name, case)] = run.seen.get((name, case), -1) + 1
    before_now = before.get(case)
    if now is not None and len(case_identity.bodies_of(head_text, case)) > 1:
        now = _nth(head_text, case, k)
        before_text = case_history.text_at(_recorded_base(run.base, name, case, digest), name, quiet=True)
        before_now = _nth(before_text, case, k)
    if now is None or now == before_now:
        return record
    body = "\n".join(case_identity.bodies_of(head_text, case))
    if not case_identity.helpers_in(head_text, body):
        return body_line(name, case, now)
    return body_line(name, case, now) + "\n" + frozen_record.helpers_line(
        name, case, case_identity.helper_digest(head_text, body))


@_exits_2_without_answer
def rerecord_earlier(ledger, step):
    if not is_diff_checked(step):
        return 3
    lines, base = _enter_step_base(ledger, step)
    run = EarlierRun(base, {}, {}, [])

    def rewrite(line):
        return _earlier_line(run, line.text, line.frozen)
    try:
        if not rewrite_records(earlier_records(lines, step), _by_line(rewrite)):
            return 2
    except OSError as error:
        write(sys.stderr, "tests-frozen.sh: %s" % error)
        return 2
    for case, at in run.moved:
        event.mark_at(event.RunPlace(".", event.context(os.environ)), "tests-frozen-rerecorded",
                      ["case=" + case, "file=" + at, "commit=" + case_history.commit_of("HEAD")])
    return 0


def rerecord_committed(step, root):
    here = os.getcwd()
    os.chdir(root)
    try:
        return _rerecord_committed(step)
    finally:
        os.chdir(here)


def _head_and_fresh(name, records):
    """The cases the step's commit left in `name`, and those among them that are new and no record names."""
    at_head = case_history.cases_at("HEAD", name)
    before = case_history.cases_at("HEAD~1", name) if case_history.has_rev("HEAD~1") else {}
    if os.path.exists(name):
        with open(name, encoding="utf-8", errors="replace") as handle:
            tree = dict(cut_cases(handle.read()))
        if tree != at_head:
            at_head, before = tree, case_history.cases_at("HEAD", name)
    recorded = {r[1] for r in map(body_record, records) if r and r[0] == name}
    return at_head, [c for c in at_head if c not in recorded and c not in before]


def _paired_case(case, digest, at_head, fresh):
    """The new case that `case` became; None when several could be and none has its body."""
    new = next((c for c in fresh if body_digest(at_head[c].replace(c, case)) == digest), None)
    if new is None and len(fresh) > 1:
        return None
    return new or fresh[0]


def _rerecord_committed(step):
    path = record_path(step)
    if not os.path.exists(path):
        return 0
    with open(path, encoding="utf-8") as handle:
        records = handle.read().splitlines()
    held, out, changed = {}, [], False
    for record in records:
        parsed = body_record(record)
        if parsed:
            name, case = parsed[0], parsed[1]
            if name not in held:
                held[name] = _head_and_fresh(name, records)
            at_head, fresh = held[name]
            if case not in at_head and fresh:
                new = _paired_case(case, parsed[2], at_head, fresh)
                if new is None:
                    write(sys.stderr, "tests-frozen.sh: %s: cannot pair %s with one of %d new cases"
                          % (path, case, len(fresh)))
                    return 2
                fresh.remove(new)
                record = body_line(name, new, at_head[new])
                changed = True
        out.append(record + "\n")
    return 0 if not changed or write_record(path, out) else 2


def _is_suite_repair_green(lines, green):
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


def _snapshot(lines):
    """Each earlier record's path and text, to write back when a rewrite must not stand."""
    snapshot = {}
    for _, path, __ in earlier_records(lines, ""):
        with open(path, encoding="utf-8") as handle:
            snapshot[path] = handle.read()
    return snapshot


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


def _shown_cases(phases):
    shown = set()
    for phase in phases:
        try:
            with open(".tdd/verify-%s-frozen-shown" % phase, encoding="utf-8") as handle:
                shown.update(tuple(line.split("\t")) for line in handle.read().splitlines())
        except OSError:
            continue
    return shown


def assertions_kept(frozen, new):
    return not collections.Counter(case_identity.assertion_statements(frozen)) - collections.Counter(
        case_identity.assertion_statements(new))


def _asserted(rev, name, body):
    return collections.Counter(case_identity.assertion_statements(body)) + collections.Counter(
        case_identity.assertion_statements(case_identity.called_helpers(rev, name, body)))


def _head_record(name, case, head):
    head_text = case_history.text_at("HEAD", name, quiet=True)
    return body_line(name, case, head) + "\n" + frozen_record.helpers_line(
        name, case, case_identity.helper_digest_beside(
            name, head_text, "\n".join(case_identity.bodies_of(head_text, case))))


_RefactoredRun = collections.namedtuple("_RefactoredRun", "lines green exempt recorded_helpers rerecorded kept")


def _skip(name, case, record, reason):
    write(sys.stderr, "skipped: %s %s (%s)" % (name, case, reason))
    return record


def _nth_at(rev, name, case, k):
    return _nth(case_history.text_at(rev, name, quiet=True), case, k)


def _shown_record(run, record, ident, bodies):
    """The record of a case its verifiers were shown changed, else None."""
    name, at, case, k = ident
    digest, head = bodies
    green, kept = run.green, run.kept
    if kept is None or head is None or digest == body_digest(head) or (
            (name, case, body_digest(head)) not in kept[0]
            and (name, case, body_digest(head + "\n")) not in kept[0]):
        return None
    frozen = _nth_at(green + "^", name, case, k)
    if frozen is None or body_digest(frozen) != digest:
        return None
    if _asserted(green, name, frozen) - _asserted("HEAD", at, head):
        return _skip(name, case, record, "an assertion changed")
    kept[1].append((case, name))
    return _head_record(name, case, head)


def _head_place(name, case, digest, k):
    """(file, body) of the case's `k`th twin at HEAD, followed to the file it moved to."""
    head = _nth_at("HEAD", name, case, k)
    if head is not None:
        return name, head
    at = os.path.normpath(case_identity.moved_path(name, case, [digest]))
    return at, _nth_at("HEAD", at, case, k)


def _refactored_rewrite(run):
    lines, green, exempt, recorded_helpers, rerecorded, kept = run
    seen = {}
    repaired = _is_suite_repair_green(lines, green)

    def rewrite(line):
        record, (name, case, digest) = line.text, line.frozen
        if (name, case) in exempt:
            return record
        k = seen[(name, case)] = seen.get((name, case), -1) + 1
        verified = _nth_at(green, name, case, k)
        at, head = _head_place(name, case, digest, k)
        before = _nth_at(green + "^", name, case, k) if repaired else None
        shown = None if repaired else _shown_record(run, record, (name, at, case, k), (digest, head))
        if shown is not None:
            return shown
        if kept is not None and not kept[2]:
            return record
        reason = _refactor_skip_reason(green, (name, at, case), (digest, verified, head, before), recorded_helpers)
        if reason:
            return _skip(name, case, record, reason)
        if repaired and digest != body_digest(head):
            rerecorded.append((case, at))
        return _head_record(at, case, head)
    return _by_line(rewrite)


def _read_verdicts():
    passed = {}
    for phase, ok in (("refactor", ("0", "skipped")), ("green", ("0",))):
        try:
            with open(".tdd/verdict-%s.exit" % phase, encoding="utf-8") as handle:
                passed[phase] = handle.read().strip() in ok
        except FileNotFoundError:
            passed[phase] = False
    return passed


def _exempt_cases(lines):
    exempt = set()
    for line in lines:
        item = ITEM_RE.match(line)
        parsed = item and replaces_case.is_replaces_case_step(item.group(2)) and replaces_case.parse(item.group(2))
        if parsed:
            exempt.update((parsed[1], c) for c in parsed[0])
    return exempt


def _log_rerecords(green, rerecorded, kept_cases):
    for case, at in rerecorded:
        event.mark_at(event.RunPlace(".", event.context(os.environ)), "tests-frozen-rerecorded",
                      ["case=" + case, "file=" + at, "commit=" + green])
    for case, at in kept_cases:
        event.mark_at(event.RunPlace(".", event.context(os.environ)), "tests-frozen-rerecorded",
                      ["case=" + case, "file=" + at, "commit=" + green, "reason=assertions-kept"])


def _recorded_helpers(earlier):
    recorded = {}
    for _, __, records in earlier:
        recorded.update(helper_records(records))
    return recorded


def _ledger_lines_from_toplevel(ledger):
    with open(ledger, encoding="utf-8") as handle:
        lines = handle.read().splitlines()
    os.chdir(case_history.toplevel())
    return lines


def rerecord_refactored(ledger, green, check_earlier):
    lines = _ledger_lines_from_toplevel(ledger)
    passed = _read_verdicts()
    if not any(passed.values()):
        return 3

    recorded_helpers = _recorded_helpers(earlier_records(lines, ""))
    exempt = _exempt_cases(lines)
    rerecorded = []
    shown = _shown_cases([p for p in ("green", "refactor") if passed[p] and p != "skipped"])
    kept = (shown, [], passed["refactor"])
    rewrite = _refactored_rewrite(_RefactoredRun(lines, green, exempt, recorded_helpers, rerecorded, kept))
    snapshot = _snapshot(lines)
    if not rewrite_records(earlier_records(lines, ""), rewrite):
        return 2
    code = check_earlier(ledger, "", sanctioned=exempt)
    if code != 0:
        # A failed check, exit 1 or 2, keeps no rewrite: .tdd/ is gitignored, so a record left at the refactored
        # digests would make the revert route skip every case (#4554).
        for path, text in snapshot.items():
            if not write_record(path, [text]):
                return 2
    else:
        _log_rerecords(green, rerecorded, kept[1])
    return code


def _chosen_cases(recorded, cases):
    """The (file, case) keys of `recorded` the selectors `cases` name."""
    # A selector is `<file>::<case>`, or a bare case name that must match exactly one recorded case.
    chosen, unknown, ambiguous = set(), [], []
    for selector in cases:
        path, sep, case = selector.partition("::")
        found = {key for key in recorded if (key == (path, case) if sep else key[1] == selector)}
        if not found:
            unknown.append(selector)
        elif len(found) > 1:
            ambiguous.append("%s matches %s" % (selector, ", ".join("%s::%s" % key for key in sorted(found))))
        chosen |= found
    if unknown:
        raise _NoAnswer("no earlier record holds %s" % ", ".join(unknown))
    if ambiguous:
        raise _NoAnswer("ambiguous case name, name it <file>::<case>: %s" % "; ".join(ambiguous))
    return chosen


def _approved_line(texts, seen, key):
    name, case = key
    k = seen[key] = seen.get(key, -1) + 1
    twins = case_identity.bodies_of(texts[name], case)
    head = twins[min(k, len(twins) - 1)]
    return body_line(name, case, head) + "\n" + frozen_record.helpers_line(
        name, case, case_identity.helper_digest(texts[name], head))


@_exits_2_without_answer
def rerecord_approved(ledger, approval, cases):
    """`rerecord-approved`: re-record the named `cases` of every earlier record at their HEAD bodies, each with its
    `helpers:` line, on a human's non-empty `approval`; every other record line is left as it was. Each re-recorded case
    logs one `tests-frozen-rerecord-approved` event carrying the approval as given."""
    lines = _ledger_lines_from_toplevel(ledger)
    recorded = {(body[0], body[1]) for _, __, records in earlier_records(lines, "")
                for body in filter(None, map(body_record, records))}
    chosen = _chosen_cases(recorded, cases)
    texts = {name: case_history.text_at("HEAD", name, quiet=True) for name, case in chosen}
    heads = {(name, case): "\n".join(case_identity.bodies_of(texts[name], case)) for name, case in chosen}
    gone = ["%s (%s)" % (case, name) for name, case in sorted(heads) if not heads[(name, case)]]
    if gone:
        raise _NoAnswer("HEAD does not hold %s" % ", ".join(gone))
    seen = {}

    def rewrite(line):
        return _approved_line(texts, seen, line.frozen[:2]) if line.frozen[:2] in chosen else line.text
    snapshot = _snapshot(lines)
    if rewrite_records(earlier_records(lines, ""), _by_line(rewrite)):
        for name, case in sorted(heads):
            event.mark_at(event.RunPlace(".", event.context(os.environ)), "tests-frozen-rerecord-approved",
                          ["case=" + case, "file=" + name, "approval=" + approval])
        return 0
    # A record that could not be written keeps no rewrite of the others: the approval took whole or not at all.
    for path, text in snapshot.items():
        write_record(path, [text])
    return 2


def _rebased_records(lines, pre):
    """Every earlier record, once `pre` names a commit."""
    # An unknown rev reads as empty, so a helpers check against it would keep every record and exit 3 silently.
    try:
        case_history.commit_of(pre)
    except OSError as error:
        raise _NoAnswer("pre-rebase sha %s names no commit" % pre) from error
    try:
        return list(earlier_records(lines, "", strict=True))
    except OSError as error:
        raise _NoAnswer("a record could not be read: %s" % error) from error


def _helpers_at(rev, name, body):
    """The helpers digest of `body` in `name` read at `rev`: the case's file and its Go siblings as `rev` holds them."""
    helpers = case_identity.called_helpers(rev, name, body)
    return body_digest("\n".join(sorted(case_identity.assertion_lines(helpers))))


_RebasedRun = collections.namedtuple("_RebasedRun", "pre upstream earlier owners helpers refused missing stale")


def _rebased_helpers_line(run, record, key, head):
    name, case = key
    recorded = run.helpers.get(key)
    if recorded is None:
        return record
    head_text = case_history.text_at("HEAD", name, quiet=True)
    fresh = case_identity.helper_digest_beside(name, head_text, head)
    # Helper drift is the default branch's only when the helpers (the case's file and, for Go, every sibling
    # _test.go file) still matched the record at the pre-rebase sha and already read at origin as they do at
    # HEAD: the branch's own commits changed none of them. An origin read that fails reads empty; the
    # pre-rebase match keeps that from re-recording a helper the branch added.
    if (recorded == fresh or _helpers_at(run.pre, name, head) != recorded
            or _helpers_at(run.upstream, name, head) != _helpers_at("HEAD", name, head)):
        return record
    run.stale.append(key)
    return record.split("\nhelpers: ")[0] + "\n" + frozen_record.helpers_line(name, case, fresh)


def _rebased_line(run, owner, record, frozen):
    name, case, digest = frozen
    if run.owners.get((name, case), owner) != owner:
        return record
    head = case_history.cases_at("HEAD", name).get(case)
    if head is None and not case_history.cases_at(run.pre, name).get(case):
        return None
    if head is None:
        paths = [path for who, path, _ in run.earlier if who == owner]
        run.missing.append("tests-frozen.sh: record %s names case %s, which %s does not hold at HEAD"
                           % (paths[0], case, name))
        return record
    if body_digest(head) == digest:
        return _rebased_helpers_line(run, record, (name, case), head)
    if (body_digest(case_history.cases_at(run.pre, name).get(case, "")) != digest
            or head != case_history.cases_at(run.upstream, name).get(case)):
        run.refused.append("%s (%s)" % (case, owner))
        return record
    run.stale.append((name, case))
    return body_line(name, case, head)


def _rebased_run(pre, upstream, earlier):
    owners = {(body[0], body[1]): who
              for who, _, records in earlier for body in filter(None, map(body_record, records))}
    return _RebasedRun(pre, upstream, earlier, owners, _recorded_helpers(earlier), [], [], [])


def _rebased_rewrite(run):
    def rewrite(line):
        return _rebased_line(run, line.owner, line.text, line.frozen)
    return _by_line(rewrite)


@_exits_2_without_answer
def rerecord_rebased(ledger, pre):
    try:
        with open(ledger, encoding="utf-8") as handle:
            lines = handle.read().splitlines()
    except FileNotFoundError:
        return 3
    os.chdir(case_history.toplevel())
    upstream = "origin/" + case_history.default_branch()
    earlier = _rebased_records(lines, pre)
    run = _rebased_run(pre, upstream, earlier)
    if not rewrite_records(earlier, _rebased_rewrite(run)):
        return 2
    if run.missing:
        write(sys.stderr, "\n".join(run.missing))
        return 2
    for line in run.refused:
        write(sys.stdout, line)
    return 1 if run.refused else 0 if run.stale else 3
