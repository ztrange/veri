"""tests-frozen.sh's check-earlier command, and the judgement of a frozen case it shares with check."""
import dataclasses
import os
import sys

import case_history
import case_identity
import frozen_record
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
from tests_frozen_rerecord import USAGE, earlier_records, issue, rewrite_records
from tests_frozen_rewritten import by_line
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


def _helpers_stale(releg, held):
    recorded, text, body, at = held.recorded, held.text, held.body, held.at
    current = case_identity.helper_digest(text, body)
    # A Go case's helper may live in a sibling _test.go file (#4606): rerecord-refactored records the digest over
    # the case's file plus those siblings, so weakening the sibling's helper makes this record stale. A record
    # written from the case's own file alone (every record before #4606) still matches `current`.
    if recorded in (current, case_identity.helper_digest_beside(at, text, body)):
        return False
    # A record from before the transitive walk (#4642) holds the digest over the helpers the case calls directly.
    if recorded in (case_identity.helper_digest(text, body, transitive=False),
                    case_identity.helper_digest_beside(at, text, body, transitive=False)):
        return False
    # A record from before #4868 holds a digest over helpers that ran on through the cases below them.
    unscoped = {digest for transitive in (True, False) for digest in (
        case_identity.helper_digest(text, body, transitive=transitive, scoped=False),
        case_identity.helper_digest_beside(at, text, body, transitive=transitive, scoped=False))}
    if recorded not in unscoped and recorded != case_identity.helper_digest(text, body, legacy=True):
        return True
    releg[(held.name, held.case)] = current
    return False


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
            other = case_identity.renamed_to(name, case, digests[-1], text, consumed)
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


def _latest_records(lines, step):
    """{(name, case): (digests, owner, marked)} as the latest earlier step froze each case, and the helpers
    digests."""
    latest = {}
    helper_digests = {}
    for owner, _, records in earlier_records(lines, step):
        helper_digests.update(helper_records(records))
        bodies = [r for r in map(body_record, records) if r]
        marked = frozen_record.is_marked(records)
        for name, case, digest in bodies:
            held = latest.get((name, case))
            latest[(name, case)] = (held[0] + [digest] if held and held[1] == owner else [digest], owner, marked)
    return latest, helper_digests


def _bodies_changed(digests, nows, olds):
    return not nows or any(d not in held for d, held in zip(
        digests, _accepted_per_digest(digests, nows, olds), strict=True))


def _changed_line(step, frozen, owner, nows):
    """What `check-earlier` says of the changed case `frozen`; None when it is left to verify-green."""
    entry = "%s (%s)" % (frozen.case, owner)
    if (os.path.exists(record_path(step)) and not verify_green_skipped(issue())
            and _left_to_verify_green(frozen, nows)):
        write(sys.stderr, "tests-frozen.sh: %s: its assertions are kept: left to verify-green" % entry)
        return None
    if nows and case_identity.changed_by_refactor(frozen.name, frozen.case):
        entry += ": the record is stale against a verified refactor"
    return entry


def _judge_earlier(step, latest, helper_digests, spared):
    """The lines naming the changed cases of `latest`, those in `spared` (exempt cases, sanctioned keys) apart, and
    the helpers digests to re-record."""
    exempt, sanctioned = spared
    fixture = fixture_file(step)
    changed = []
    consumed = set()
    releg = {}
    for (name, case), (digests, owner, marked) in latest.items():
        try:
            current = _current_bodies((name, case), (digests, owner, marked), consumed)
        except UnclosedCase as error:
            raise NoAnswer("%s: %s" % (name, error)) from error
        if current is None:
            continue
        moved, text, nows, olds = current
        if case not in exempt and (name, case) not in sanctioned and name != fixture and (
                _bodies_changed(digests, nows, olds)
                or ((name, case) in helper_digests
                    and all(_helpers_stale(releg, _HelperRecord(
                        name, case, helper_digests[(name, case)], text, body, moved))
                        for body in _helper_callers(digests, nows, olds)))):
            line = _changed_line(step, FrozenCase(name, case, digests, text, helper_digests), owner, nows)
            if line is not None:
                changed.append(line)
    return changed, releg


def _rerecord_helpers(lines, step, releg):
    """Write the helpers digests `releg` into the earlier records; False when they cannot be rewritten."""
    def rewrite(line):
        name, case, _ = line.frozen
        if (name, case) in releg:
            return line.text + "\n" + frozen_record.helpers_line(name, case, releg[(name, case)])
        return line.text
    if not rewrite_records(earlier_records(lines, step), by_line(rewrite)):
        return False
    for name, case in releg:
        write(sys.stderr, "tests-frozen.sh: %s (%s): its helpers digest was re-recorded from the legacy formula"
              % (case, name))
    return True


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
    try:
        lines = _entered_ledger(ledger)
        parsed = parse_replaces(step)
        exempt = list(exempt) + (parsed[0] if parsed else [])
        latest, helper_digests = _latest_records(lines, step)
        changed, releg = _judge_earlier(step, latest, helper_digests, (exempt, sanctioned))
    except NoAnswer as error:
        remove_pass_marker(step)
        return no_answer(error)
    for line in changed:
        write(sys.stdout, line)
    if releg and not changed and not _rerecord_helpers(lines, step, releg):
        return 2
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
                     and _helpers_stale({}, _HelperRecord(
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
