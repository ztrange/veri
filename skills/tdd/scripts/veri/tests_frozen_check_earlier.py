"""tests-frozen.sh's check-earlier command, and the judgement of a frozen case it shares with check."""
import dataclasses
import functools
import os
import re
import sys

import case_history
import case_identity
import frozen_record
import moved_helper
import run_dir
import run_pins
import tests_frozen_rerecord
import tests_frozen_shared
from case_reader import UnclosedCase, brace_cut_go, cut_cases, old_cut_cases_all, old_cut_cases_go_and_js
from frozen_record import (
    body_digest,
    body_record,
    helper_records,
    record_path,
    remove_pass_marker,
    work_tree_hash,
    write_pass_marker,
)
from ledger import STEP_RE, trailing_markers, unphased
from tests_frozen_rerecord import USAGE, earlier_records, issue
from tests_frozen_shared import (
    NoAnswer,
    fixture_file,
    no_answer,
    parse_replaces,
    toplevel,
    write,
)


def _accepted_per_digest(digests, nows, olds):
    """Each recorded digest's accepted bodies: the n-th digest for a name against that name's n-th case.

    Same-named twins are matched by order, never through a dict, whose last twin would hide the others.
    When the counts differ (a step recorded only the twin it edited), a digest is accepted against any twin."""
    def accepted(*bodies):
        return {body_digest(body) for body in bodies if body is not None}
    cuts = [brace_cut_go(old) for old in olds]
    if len(digests) == len(nows):
        return [accepted(now, *olds[i:i + 1], *cuts[i:i + 1]) for i, now in enumerate(nows)]
    return [accepted(*nows, *olds, *cuts)] * len(digests)


def _helper_callers(digests, nows, olds):
    """The bodies a helpers digest may be read from: the case's own, and its earlier cut when `digests` hold that."""
    cuts = [brace_cut_go(old) for old in olds]
    held = set(digests) <= {body_digest(cut) for cut in cuts}
    return ["\n".join(nows)] + (["\n".join(cuts)] if held else [])


@dataclasses.dataclass(frozen=True)
class _HelperRecord:
    """The helpers digest `recorded` for `case` of `name`, against its body `body` in `text`, read beside `at`."""
    name: str
    case: str
    recorded: str
    text: str
    body: str
    at: str


def _helpers_stale(held):
    recorded, text, body, at = held.recorded, held.text, held.body, held.at
    # A Go case's helper may live in a sibling _test.go file (#4606): rerecord-refactored records the digest over
    # the case's file plus those siblings, so weakening the sibling's helper makes this record stale. A record
    # written from the case's own file alone still matches the first digest.
    beside = (case_identity.helper_digest(text, body),
              case_identity.helper_digest_beside(case_identity.CaseText(at, text, body)),
              case_identity.helper_digest_imported(case_identity.CaseText(at, text, body)))
    return recorded not in beside and recorded not in moved_helper.helper_digests_moved(at, text, body)


def _current_bodies(key, held, consumed):
    """(path, text, bodies now, bodies cut as recorded) of the case `key` holds; None when it is in no revision."""
    name, case = key
    digests, owner, marked = held
    text = ""
    moved = name
    try:
        moved = case_identity.moved_path(name, case, digests)
        with open(moved, encoding="utf-8", errors="replace") as handle:
            text = handle.read()
        nows = case_identity.bodies_of(text, case)
        old_cut = old_cut_cases_go_and_js if marked else old_cut_cases_all
        olds = [body for c, body in old_cut(text) if c == case]
        if moved != name:
            nows = [case_identity.as_recorded(b, digests) for b in nows]
            olds = [case_identity.as_recorded(b, digests) for b in olds]
        nows = nows or olds
        if not nows:
            other = case_identity.renamed_to(case_identity.Recorded(name, case, digests[-1]), text, consumed)
            if other:
                nows = olds = [dict(cut_cases(text))[other].replace(other, case, 1)]
            elif not any(case in case_history.cases_at(rev, name) for rev in case_history.revisions(name)):
                write(sys.stderr, "tests-frozen.sh: %s (%s, %s) is in no revision of this branch: skipped"
                      % (case, owner, record_path(owner)))
                return None
    except OSError:
        nows = olds = []
    return moved, text, nows, olds


def _entered_ledger(ledger):
    """The lines of the run's ledger `ledger`, the repository root entered."""
    root = toplevel()
    if root is None:
        raise NoAnswer("not inside a git repository\n%s" % USAGE)
    given = os.path.realpath(ledger)
    try:
        with open(ledger, encoding="utf-8") as handle:
            lines = handle.read().splitlines()
    except OSError as error:
        os.chdir(root)
        raise NoAnswer("%s\n%s" % (error, USAGE)) from error
    os.chdir(root)
    number = issue()
    run_ledger = run_dir.ledger("", number)
    if number and given != os.path.realpath(run_ledger):
        raise NoAnswer("%s is not the run's ledger %s" % (ledger, run_ledger))
    return lines


@dataclasses.dataclass(frozen=True)
class _LatestRecords:
    """`latest`, {(name, case): (digests, owner, marked)} as the latest earlier step froze each case, and the
    `helper_digests`."""
    latest: dict
    helper_digests: dict


def _latest_records(lines, step):
    """The _LatestRecords of the steps before `step` in the ledger `lines`."""
    latest = {}
    helper_digests = {}
    for owner, _, records in earlier_records(lines, step):
        helper_digests.update(helper_records(records))
        bodies = [r for r in map(body_record, records) if r]
        marked = frozen_record.is_marked(records)
        for name, case, digest in bodies:
            held = latest.get((name, case))
            latest[(name, case)] = (held[0] + [digest] if held and held[1] == owner else [digest], owner, marked)
    return _LatestRecords(latest, helper_digests)


def _bodies_changed(digests, nows, olds):
    return not nows or any(d not in held for d, held in zip(
        digests, _accepted_per_digest(digests, nows, olds), strict=True))


@dataclasses.dataclass(frozen=True)
class _ChangedCase:
    """The changed case `frozen` of the step `owner`, its bodies `nows` now."""
    frozen: "FrozenCase"
    owner: str
    nows: list


def _entry(changed):
    return "%s (%s)" % (changed.frozen.case, changed.owner)


def _changed_line(changed):
    """What `check-earlier` says of `changed`."""
    frozen = changed.frozen
    entry = _entry(changed)
    if changed.nows and case_identity.changed_by_refactor(frozen.name, frozen.case):
        entry += ": the record is stale against a verified refactor"
    return entry


def _line_unless_left(step, changed):
    """_changed_line of `changed`; None when it is left to verify-green."""
    if (os.path.exists(record_path(step)) and not verify_green_skipped(issue())
            and _left_to_verify_green(changed.frozen, changed.nows)):
        write(sys.stderr, "tests-frozen.sh: %s: its assertions are kept: left to verify-green" % _entry(changed))
        return None
    return _changed_line(changed)


def put_back_keys(lines):
    """The (file, case) keys the unticked steps of `lines` name in a trailing ⟦puts-back: …⟧ mark."""
    keys = []
    for line in lines:
        found = STEP_RE.fullmatch(line)
        if found and found.group(2) == " ":
            keys += re.findall(r"⟦puts-back: ([^⟧]+)::([^⟧]+)⟧", trailing_markers(line))
    return keys


def _tick_finder(ledger):
    """The commit that ticked a step in `ledger`, "" when none did; git is asked once for each step."""
    @functools.lru_cache(maxsize=None)
    def ticked_at(step):
        return case_history.first_revision_with("[x] " + unphased(step), ledger)
    return ticked_at


def _helper_left_changed(name, recorded, case_texts, frozen_at):
    return bool(frozen_at) and all(
        moved_helper.helper_unheld(name, recorded, frozen_at, case_text) for case_text in case_texts)


def _judge_earlier(step, records, spared, ticked_at):
    """The lines naming the changed cases of `records`, those in `spared` (exempt cases, sanctioned keys) apart."""
    exempt, sanctioned = spared
    fixture = fixture_file(step)
    changed = []
    consumed = set()
    for (name, case), (digests, owner, marked) in records.latest.items():
        try:
            current = _current_bodies((name, case), (digests, owner, marked), consumed)
        except UnclosedCase as error:
            raise NoAnswer("%s: %s" % (name, error)) from error
        if current is None:
            continue
        moved, text, nows, olds = current
        if case in exempt or (name, case) in sanctioned or name == fixture:
            continue
        recorded = records.helper_digests.get((name, case))
        callers = _helper_callers(digests, nows, olds)
        unheld = recorded is not None and _helper_left_changed(
            name, recorded, [case_identity.CaseText(moved, text, body) for body in callers], ticked_at(owner))
        if unheld or _bodies_changed(digests, nows, olds) or (recorded is not None and all(
                _helpers_stale(_HelperRecord(name, case, recorded, text, body, moved)) for body in callers)):
            frozen = FrozenCase(name, case, digests, text, records.helper_digests)
            found = _ChangedCase(frozen, owner, nows)
            line = _changed_line(found) if unheld else _line_unless_left(step, found)
            if line is not None:
                changed.append(line)
    return changed


def _settle_pass_marker(step, changed):
    """Remove `step`'s pass marker when a case changed, else write it; the exit code."""
    if changed:
        remove_pass_marker(step)
    elif step:
        tree = work_tree_hash()
        if not tree:
            remove_pass_marker(step)
            write(sys.stderr,
                  "tests-frozen.sh: the work-tree hash could not be computed: git add -A or git write-tree failed")
            return 2
        write_pass_marker(step, tree)
    return 1 if changed else 0


def check_earlier(ledger, step, exempt=(), sanctioned=()):
    ticked_at = _tick_finder(os.path.abspath(ledger))
    try:
        lines = _entered_ledger(ledger)
        parsed = parse_replaces(step)
        exempt = list(exempt) + (parsed[0] if parsed else [])
        records = _latest_records(lines, step)
        spared = (exempt, list(sanctioned) + put_back_keys(lines))
        changed = _judge_earlier(step, records, spared, ticked_at)
    except NoAnswer as error:
        remove_pass_marker(step)
        return no_answer(error)
    for line in changed:
        write(sys.stdout, line)
    return _settle_pass_marker(step, changed)


def verify_green_skipped(number):
    return "green" in (run_pins.skip_verify(number, ".") or "").replace(",", " ").split()


@dataclasses.dataclass(frozen=True)
class FrozenCase:
    """`case` of `name` as frozen at `digests`, read in the file text `text` against the `helpers` digests."""
    name: str
    case: str
    digests: list
    text: str
    helpers: dict


def keeps_assertions(frozen, before, after):
    """True when the body `before` is a frozen one, `after` keeps its assertion statements and no helper it calls
    lost or changed one."""
    name, case = frozen.name, frozen.case
    return (body_digest(before) in frozen.digests
            and tests_frozen_rerecord.assertions_kept(before, after)
            and not ((name, case) in frozen.helpers
                     and _helpers_stale(_HelperRecord(
                         name, case, frozen.helpers[(name, case)], frozen.text, after, name)))
            and not _helper_modules_changed(after))


def _left_to_verify_green(frozen, nows):
    """True when each body `nows` of the case keeps the assertions of its frozen body at HEAD."""
    befores = [body for c, body in tests_frozen_shared.head_cases_all(frozen.name) if c == frozen.case]
    return bool(nows) and len(befores) == len(nows) and all(
        keeps_assertions(frozen, before, after) for before, after in zip(befores, nows, strict=True))


def _helper_modules_changed(body):
    """True when a file changed since HEAD changes an assertion line of a helper `body` calls."""
    return any(case_identity.helper_digest(case_history.text_at("HEAD", name), body)
               != case_identity.helper_digest(case_identity.tree_text(name), body)
               for name in case_history.changed_files())
