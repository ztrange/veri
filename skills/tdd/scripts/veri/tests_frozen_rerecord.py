"""tests-frozen.sh's rerecord-* commands and the ledger tick's re-records."""
import collections
import functools
import os
import re
import sys

import case_history
import case_identity
import event
import frozen_record
import ledger
import renamed_case
import tests_frozen_rewritten
import tunables
from case_reader import cut_cases, is_test_path
from entry import write
from frozen_record import body_digest, body_line, body_record, record_path
from ledger import KIND_RE, trailing_markers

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


def _read_text(path):
    with open(path, encoding="utf-8") as handle:
        return handle.read()


def _read_lines(path):
    return _read_text(path).splitlines()


def earlier_records(lines, step, strict=False):
    for line in lines:
        match = ledger.ITEM_RE.match(line)
        if not match or match.group(1) == " " or match.group(2) == step:
            continue
        path = record_path(match.group(2))
        if not os.path.exists(path):
            path = record_path(match.group(2).removesuffix(ledger.PENDING_MARK))
        try:
            yield match.group(2), path, _read_lines(path)
        except FileNotFoundError:
            continue
        except OSError:
            if strict:
                raise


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


def _sole_holder(name, case):
    """(path, bodies) of the one other file holding `case` at HEAD, when HEAD no longer holds `name`; else None."""
    if name in case_history.paths_at("HEAD", os.path.dirname(name)):
        return None
    holders = []
    holding = case_history.paths_holding if name.endswith((".py", ".go")) else case_history.paths_holding_escaped
    for path in holding("HEAD", case):
        if not is_test_path(path) or any(part.startswith(".") for part in path.split("/")[:-1]):
            continue
        bodies = case_identity.bodies_of(case_history.text_at("HEAD", path, quiet=True), case)
        if bodies:
            holders.append((path, bodies))
    return holders[0] if len(holders) == 1 else None


def _moved_to(name, case, recorded):
    """`_sole_holder`'s answer when its body keeps `recorded`'s assertion lines; else None."""
    found = _sole_holder(name, case)
    if not found or len(found[1]) != 1:
        return None
    path, (body,) = found
    if case_identity.assertion_lines(body) == case_identity.assertion_lines(recorded):
        return path, body
    return None


def _enter_step_base(ledger, step):
    """Enter the repository root; (ledger lines, the step's base revision)."""
    root = case_history.toplevel()
    if root is None:
        raise _NoAnswer("not inside a git repository\n%s" % USAGE)
    try:
        lines = _read_lines(ledger)
    except OSError as error:
        raise _NoAnswer("%s\n%s" % (error, USAGE)) from error
    ledger = os.path.abspath(ledger)
    os.chdir(root)
    base = case_history.first_revision_with(step, ledger)
    if not base:
        raise _NoAnswer("no commit touches the ledger %s, so the step base is unknown" % ledger)
    return lines, base


def _recorded_base(base, frozen, since):
    name, case, digest = frozen
    for rev in case_history.revisions(name, since=since):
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
        old_text = case_history.text_at(_recorded_base(base, frozen, base), name, quiet=True)
        case = renamed_case.renamed_and_changed_to(old, old_text, head_text, set(before))
    return case


EarlierRun = collections.namedtuple("EarlierRun", "base after seen moved")


def _earlier_line(run, record, frozen):
    """`record`, or the lines that replace it now that HEAD holds the `frozen` (name, case, digest) otherwise."""
    name, case, digest = frozen
    if name not in run.after:
        run.after[name] = case_history.cases_at("HEAD", name)
    before = case_history.cases_at(_recorded_base(run.base, frozen, run.base), name)
    now = run.after[name].get(case)
    head_text = case_history.text_at("HEAD", name, quiet=True)
    if now is None:
        case = _renamed_case(run.base, frozen, head_text, before)
        now = run.after[name].get(case)
        if now is None:
            recorded = case_history.cases_at(_recorded_base(run.base, frozen, None), name)
            found = _moved_to(name, frozen[1], recorded.get(frozen[1], ""))
            if found:
                run.moved.append((frozen[1], found[0]))
                return _moved_line(found, frozen[1])
    k = run.seen[(name, case)] = run.seen.get((name, case), -1) + 1
    before_now = before.get(case)
    if now is not None and len(case_identity.bodies_of(head_text, case)) > 1:
        now = tests_frozen_rewritten.nth(head_text, case, k)
        before_text = case_history.text_at(_recorded_base(run.base, (name, case, digest), run.base), name, quiet=True)
        before_now = tests_frozen_rewritten.nth(before_text, case, k)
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
        if not rewrite_records(earlier_records(lines, step), tests_frozen_rewritten.by_line(rewrite)):
            return 2
    except OSError as error:
        raise _NoAnswer(error) from error
    for case, at in run.moved:
        tests_frozen_rewritten.mark_rerecorded(case, at, case_history.commit_of("HEAD"))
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
    records = _read_lines(path)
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


def _snapshot(lines):
    """Each earlier record's path and text, to write back when a rewrite must not stand."""
    return {path: _read_text(path) for _, path, __ in earlier_records(lines, "")}


def assertions_kept(frozen, new):
    return not collections.Counter(case_identity.assertion_statements(frozen)) - collections.Counter(
        case_identity.assertion_statements(new))


def _ledger_lines_from_toplevel(ledger):
    lines = _read_lines(ledger)
    os.chdir(case_history.toplevel())
    return lines


def rerecord_refactored(ledger, green, check_earlier):
    lines = _ledger_lines_from_toplevel(ledger)
    passed = tests_frozen_rewritten.read_verdicts()
    if not any(passed.values()):
        return 3

    recorded_helpers = tests_frozen_rewritten.helpers_recorded_in(earlier_records(lines, ""))
    exempt = tests_frozen_rewritten.exempt_cases(lines)
    rerecorded = []
    shown = tests_frozen_rewritten.shown_cases([p for p in ("green", "refactor") if passed[p] and p != "skipped"])
    kept = (shown, [], passed["refactor"])
    rewrite = tests_frozen_rewritten.refactored_rewrite(tests_frozen_rewritten.RefactoredRun(
        lines, green, exempt, recorded_helpers, rerecorded, kept, issue))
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
        tests_frozen_rewritten.log_rerecords(green, rerecorded, kept[1])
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


def _approved_file(name, case):
    found = _sole_holder(name, case)
    return found[0] if found else name


def _approved_line(texts, seen, key, name):
    case = key[1]
    k = seen[key] = seen.get(key, -1) + 1
    twins = case_identity.bodies_of(texts[name], case)
    head = twins[min(k, len(twins) - 1)]
    return body_line(name, case, head) + "\n" + frozen_record.helpers_line(
        name, case, case_identity.helper_digest(texts[name], head))


@_exits_2_without_answer
def rerecord_approved(ledger, approval, cases):
    """`rerecord-approved`: re-record the named `cases` of every earlier record at their HEAD bodies, each with its
    `helpers:` line, on a human's non-empty `approval`; every other record line is left as it was. A case whose
    recorded file is gone is read at the one other file holding it. Each re-recorded case logs one
    `tests-frozen-rerecord-approved` event carrying the approval as given."""
    lines = _ledger_lines_from_toplevel(ledger)
    recorded = {(body[0], body[1]) for _, __, records in earlier_records(lines, "")
                for body in filter(None, map(body_record, records))}
    chosen = _chosen_cases(recorded, cases)
    at = {key: _approved_file(*key) for key in chosen}
    texts = {name: case_history.text_at("HEAD", name, quiet=True) for name in at.values()}
    heads = {key: "\n".join(case_identity.bodies_of(texts[at[key]], key[1])) for key in chosen}
    gone = ["%s (%s)" % (case, name) for name, case in sorted(heads) if not heads[(name, case)]]
    if gone:
        raise _NoAnswer("HEAD does not hold %s" % ", ".join(gone))
    seen = {}

    def rewrite(line):
        key = line.frozen[:2]
        return _approved_line(texts, seen, key, at[key]) if key in chosen else line.text
    snapshot = _snapshot(lines)
    if rewrite_records(earlier_records(lines, ""), tests_frozen_rewritten.by_line(rewrite)):
        for name, case in sorted(heads):
            event.mark_at(event.RunPlace(".", event.context(os.environ)), "tests-frozen-rerecord-approved",
                          ["case=" + case, "file=" + at[(name, case)], "approval=" + approval])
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


@_exits_2_without_answer
def rerecord_rebased(ledger, pre):
    try:
        lines = _read_lines(ledger)
    except FileNotFoundError:
        return 3
    path = os.path.realpath(ledger)
    root = case_history.toplevel()
    os.chdir(root)
    upstream = "origin/" + case_history.default_branch()
    earlier = _rebased_records(lines, pre)
    run = tests_frozen_rewritten.rebased_run(pre, upstream, earlier,
                                                  os.path.relpath(path, os.path.realpath(root)))
    if not rewrite_records(earlier, tests_frozen_rewritten.rebased_rewrite(run)):
        return 2
    tests_frozen_rewritten.log_rebased_rerecords(run)
    if run.missing:
        write(sys.stderr, "\n".join(run.missing))
        return 2
    for line in run.refused:
        write(sys.stdout, line)
    return 1 if run.refused else 0 if run.stale else 3
