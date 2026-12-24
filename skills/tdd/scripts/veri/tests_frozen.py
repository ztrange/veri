"""tests-frozen.sh's record and check, run in-process."""
if __name__ == "__main__": __import__("runpy").run_path(__import__("sys").path[0] + "/pycache_prefix.py")
import dataclasses
import difflib
import hashlib
import os
import re
import sys

import case_history
import case_identity
import entry
import event
import frozen_record
import git
import replaces_case
import run_dir
import run_pins
import tests_frozen_rerecord as tests_frozen_rerecord
from case_reader import UnclosedCase, cut_cases, old_cut_cases_all
from frozen_record import (
    body_digest,
    body_record,
    commit,
    git_env,
    helper_records,
    read_bytes,
    record_path,
    remove_pass_marker,
    stage,
    work_tree_hash,
    write_pass_marker,
)
from frozen_record import (
    body_line as body_line,
)
from ledger import carries_mark, trailing_markers
from tests_frozen_rerecord import (
    earlier_records,
    issue,
    rerecord_approved,
    rerecord_earlier,
    rerecord_rebased,
    rewrite_records,
)
from tests_frozen_rerecord import rerecord_committed as rerecord_committed
from tests_frozen_rerecord import rerecord_refactored as rerecord_refactored

USAGE = tests_frozen_rerecord.USAGE
REPAIR_MARKS = ("suite-repair", "ci-repair", "fixture-repair")


def _digest(path):
    with open(path, "rb") as handle:
        return hashlib.sha256(handle.read()).hexdigest()


def _toplevel():
    return case_history.toplevel()


def _has_head():
    return case_history.has_rev("HEAD")


def _enter_root(record, files):
    root = _toplevel()
    record = os.path.abspath(record)
    files = [os.path.relpath(os.path.realpath(name), os.path.realpath(root)) for name in files]
    os.chdir(root)
    return record, files


def _refused_outside_repository():
    if _toplevel() is not None:
        return False
    write(sys.stderr, "tests-frozen.sh: not inside a git repository")
    return True


def differing_tests():
    return case_history.changed_test_files()


_FIXTURE_FILE = re.compile(r"repairs the fixture '[^']*' in (\S+?),")


def _guard_subjects(step):
    return re.findall(r"⟦guard-subject: ([^⟧]+)⟧", trailing_markers(step))


def _accepted_per_digest(digests, nows, olds):
    """Each recorded digest's accepted bodies: the n-th digest for a name against that name's n-th case.

    Same-named twins are matched by order, never through a dict, whose last twin would hide the others.
    When the counts differ (a step recorded only the twin it edited), a digest is accepted against any twin."""
    def accepted(*bodies):
        return {body_digest(body) for body in bodies if body is not None}
    if len(digests) == len(nows):
        return [accepted(now, olds[i] if i < len(olds) else None) for i, now in enumerate(nows)]
    return [accepted(*nows, *olds)] * len(digests)


def _head_cases_all(name):
    return cut_cases(case_history.text_at("HEAD", name, quiet=True))


def _head_and_new_cases(name):
    with open(name, encoding="utf-8", errors="replace") as handle:
        new = handle.read()
    return case_history.cases_at("HEAD", name), cut_cases(new)


def _added_cases(name):
    before, new = _head_and_new_cases(name)
    names = [case for case, _ in new]
    if len(set(names)) == len(names):
        return [(case, body) for case, body in new if before.get(case) != body]
    held = {}
    for case, body in _head_cases_all(name):
        held.setdefault(case, set()).add(body)
    return [(case, body) for case, body in new if body not in held.get(case, ())]


def _recorded_digests(record, name):
    try:
        with open(record, encoding="utf-8") as handle:
            return {r[1]: r[2] for r in map(body_record, handle.read().splitlines()) if r and r[0] == name}
    except OSError:
        return {}


def _step_commits(step):
    """The commits that are `step`'s own (case_history.step_commits) in the issue VERI_ISSUE or the branch names."""
    return case_history.step_commits(step, issue())


def _introduced_by(name, own):
    """The cases of `name` that the commits `own` introduced: in the file at the last of them that touched it,
    absent at the revision just before the first of them."""
    revs = case_history.revisions(name)
    mine = [at for at, rev in enumerate(revs) if rev in own]
    if not mine:
        return set()
    before = case_history.cases_at(revs[mine[-1] + 1], name) if mine[-1] + 1 < len(revs) else {}
    return set(case_history.cases_at(revs[mine[0]], name)) - set(before)


@dataclasses.dataclass(frozen=True)
class _RecordedFile:
    """One test file as `step` freezes it in the record file `record`."""
    record: str
    name: str
    step: str

    def digests(self):
        return _recorded_digests(self.record, self.name)


def _kept_cases(recorded, skip=()):
    """The cases `recorded` holds that HEAD still has, each recorded case gone from it replaced by its renamed
    successor, plus every other committed case whose first commit is one of its step's own. A case a later step
    added to the file is in no record of this step and in none of its commits, so it is never kept."""
    name = recorded.name
    held = recorded.digests()
    with open(name, encoding="utf-8", errors="replace") as handle:
        text = handle.read()
    new = cut_cases(text)
    names = {case for case, _ in new}
    owned = names & set(held)
    consumed = set(owned)
    for case, digest in held.items():
        if case not in names:
            other = case_identity.renamed_to(name, case, digest, text, consumed)
            if other and other in names:
                owned.add(other)
    extra = [case for case in names - owned - set(skip)] if held and recorded.step else []
    if extra:
        owned |= set(extra) & _introduced_by(name, _step_commits(recorded.step))
    return [(case, body) for case, body in new if case in owned]


def _recorded_cases_intact(record, name):
    with open(record, encoding="utf-8") as handle:
        held = [r for r in map(body_record, handle.read().splitlines()) if r and r[0] == name]
    with open(name, encoding="utf-8", errors="replace") as handle:
        now = cut_cases(handle.read())
    return bool(held) and all(digest in {body_digest(body) for c, body in now if c == case} for _, case, digest in held)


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


def _parse_replaces(step):
    return replaces_case.parse(step) if replaces_case.is_replaces_case_step(step) else None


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
        olds = [body for c, body in old_cut_cases_all(text, marked) if c == case]
        if moved != name:
            nows = [case_identity.as_recorded(b, digests) for b in nows]
            olds = [case_identity.as_recorded(b, digests) for b in olds]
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


def _entered_ledger(ledger, step):
    """The lines of the run's ledger `ledger`, the repository root entered; None when no answer could be obtained, the
    pass marker removed and the reason said on stderr."""
    root = _toplevel()
    if root is None:
        remove_pass_marker(step)
        write(sys.stderr, "tests-frozen.sh: not inside a git repository\n%s" % USAGE)
        return None
    given = os.path.realpath(ledger)
    try:
        with open(ledger, encoding="utf-8") as handle:
            lines = handle.read().splitlines()
    except OSError as error:
        os.chdir(root)
        remove_pass_marker(step)
        write(sys.stderr, "tests-frozen.sh: %s\n%s" % (error, USAGE))
        return None
    os.chdir(root)
    number = issue()
    run_ledger = run_dir.ledger("", number)
    if number and given != os.path.realpath(run_ledger):
        remove_pass_marker(step)
        write(sys.stderr, "tests-frozen.sh: %s is not the run's ledger %s" % (ledger, run_ledger))
        return None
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
    if (os.path.exists(record_path(step)) and not _verify_green_skipped(issue())
            and _left_to_verify_green(frozen, nows)):
        write(sys.stderr, "tests-frozen.sh: %s: its assertions are kept: left to verify-green" % entry)
        return None
    if nows and case_identity.changed_by_refactor(frozen.name, frozen.case):
        entry += ": the record is stale against a verified refactor"
    return entry


def _judge_earlier(step, latest, helper_digests, spared):
    """The lines naming the changed cases of `latest`, those in `spared` (exempt cases, sanctioned keys) apart, and
    the helpers digests to re-record; None when no answer could be obtained, the reason said on stderr."""
    exempt, sanctioned = spared
    fixture = _FIXTURE_FILE.search(step) if carries_mark(trailing_markers(step), "fixture-repair") else None
    changed = []
    consumed = set()
    releg = {}
    for (name, case), (digests, owner, marked) in latest.items():
        try:
            current = _current_bodies((name, case), (digests, owner, marked), consumed)
        except UnclosedCase as error:
            remove_pass_marker(step)
            write(sys.stderr, "tests-frozen.sh: %s: %s" % (name, error))
            return None
        if current is None:
            continue
        moved, text, nows, olds = current
        if case not in exempt and (name, case) not in sanctioned and not (fixture and name == fixture.group(1)) and (
                _bodies_changed(digests, nows, olds)
                or ((name, case) in helper_digests
                    and _helpers_stale(releg, _HelperRecord(
                        name, case, helper_digests[(name, case)], text, "\n".join(nows), moved)))):
            line = _changed_line(step, _FrozenCase(name, case, digests, text, helper_digests), owner, nows)
            if line is not None:
                changed.append(line)
    return changed, releg


def _rerecord_helpers(lines, step, releg):
    """Write the helpers digests `releg` into the earlier records; False when they cannot be rewritten."""
    def rewrite(_, record, name, case, __):
        if (name, case) in releg:
            return record + "\n" + frozen_record.helpers_line(name, case, releg[(name, case)])
        return record
    if not rewrite_records(earlier_records(lines, step), rewrite):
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


def _check_earlier(ledger, step, exempt=(), sanctioned=()):
    lines = _entered_ledger(ledger, step)
    if lines is None:
        return 2
    parsed = _parse_replaces(step)
    exempt = list(exempt) + (parsed[0] if parsed else [])
    latest, helper_digests = _latest_records(lines, step)
    judged = _judge_earlier(step, latest, helper_digests, (exempt, sanctioned))
    if judged is None:
        return 2
    changed, releg = judged
    for line in changed:
        write(sys.stdout, line)
    if releg and not changed and not _rerecord_helpers(lines, step, releg):
        return 2
    return _settle_pass_marker(step, changed)


# Spellings the process suite reads off this module (it never patches them); the rules live in case_identity.
_helper_digest = case_identity.helper_digest
_bodies_of = case_identity.bodies_of
_assertion_lines = case_identity.assertion_lines

_said = []


def write(stream, text):
    _said.append(text)
    entry.write(stream, text)


def _no_answer(error):
    write(sys.stderr, "tests-frozen.sh: %s" % error)
    return 2


def _log_refusal(code):
    """Journal a refused `record` (exit 1 or 2) as a tests-frozen-refused event: the exit code and the last thing
    said."""
    reason = " ".join(_said[-1].split()) if _said else ""
    event.mark_at(event.RunPlace(".", event.context(os.environ)), "tests-frozen-refused",
                  ["exit=%d" % code, "reason=" + reason])


def _take_red_case(files):
    if "--red-case" not in files:
        return None
    at = files.index("--red-case")
    if at + 1 == len(files):
        write(sys.stderr, "tests-frozen.sh: --red-case needs a <red-test-id>\n%s" % USAGE)
        return 2
    value = files[at + 1]
    if not all(value.partition("::")[::2]):
        write(sys.stderr, "tests-frozen.sh: --red-case %s needs a path and a case around '::'" % value)
        return 2
    path, _, case = value.partition("::")
    try:
        with open(path, encoding="utf-8", errors="replace") as handle:
            present = any(case == title or case.endswith((" > " + title, " " + title))
                          for title, _ in cut_cases(handle.read()))
    except FileNotFoundError:
        present = False
    if not present:
        write(sys.stdout, "tests-frozen.sh: red case %s::%s no longer exists\n" % (path, case))
        return 1
    del files[at:at + 2]
    return None


def main(argv):
    del _said[:]
    case_history.shown_texts = {}
    try:
        code = _main(argv)
    finally:
        case_history.shown_texts = None
    if argv[:1] == ["record"] and code in (1, 2):
        _log_refusal(code)
    elif argv[:2] == ["check", "--step"] and code == 1:
        _log_refusal(code)
    return code


def _file_case_lines(recorded):
    """The case lines `record` writes for the file `recorded`; None, the reason said on stderr, when every case
    recorded for it is gone."""
    name = recorded.name
    try:
        added = _added_cases(name)
        if name in _guard_subjects(recorded.step):
            added = [c for c in added if c[0] not in _head_and_new_cases(name)[0]]
        kept = [c for c in _kept_cases(recorded, [a[0] for a in added])
                if c[0] not in {a[0] for a in added}]
    except UnclosedCase as error:
        raise LookupError("%s: %s" % (name, error)) from error
    if recorded.digests() and not kept and not added:
        write(sys.stderr, "tests-frozen.sh: step %s: every case recorded for %s is gone from HEAD "
              "with no renamed successor: nothing left to record\n" % (recorded.step, name))
        return None
    lines = []
    for case, body in added + kept:
        lines += frozen_record.case_lines(name, case, body)
    return lines


def _enter_step(record_file, files):
    """Enter the repository root: the record path, `files` with the test files that differ from HEAD added, and those
    of them that are deleted; None when no answer could be obtained, the reason said on stderr."""
    record_file, files = _enter_root(record_file, files)
    try:
        differing = differing_tests()
    except OSError as error:
        _no_answer(error)
        return None
    deleted = []
    for name in differing:
        if name in files or name in deleted:
            continue
        (files if os.path.exists(name) else deleted).append(name)
    return record_file, files, deleted


def _record_lines(record_file, files, deleted, step):
    """The lines of the record file; None when `_file_case_lines` gives none for a file."""
    lines = ["%s  %s\n" % (_digest(name), name) for name in files]
    lines += ["deleted  %s\n" % name for name in deleted]
    if step is None:
        return lines
    if files:
        lines.append(frozen_record.format_line())
    for name in files:
        case_lines = _file_case_lines(_RecordedFile(record_file, name, step))
        if case_lines is None:
            return None
        lines += case_lines
    return lines


def _keep_copies(record_file, files):
    for name in files:
        kept_copy = _kept_path(record_file, name)
        os.makedirs(os.path.dirname(kept_copy), exist_ok=True)
        with open(name) as source, open(kept_copy, "w") as target:
            target.write(source.read())


def record(record_file, files, step=None):
    """`record`: freeze `files` (and the steps's cases when `step` is given) in `record_file`; the exit code.

    `files` may hold `--red-case <test-id>`, which is taken off it. Without `step` it writes one digest line per file;
    with it, it enters the repository root, adds the test files that differ from HEAD and records the step's cases."""
    by_step = step is not None
    files = list(files)
    refused = _take_red_case(files)
    if refused is not None:
        return refused
    if by_step and _refused_outside_repository():
        return 2
    deleted = []
    if by_step:
        entered = _enter_step(record_file, files)
        if entered is None:
            return 2
        record_file, files, deleted = entered
    if not files and not deleted:
        write(sys.stderr, "tests-frozen.sh: record needs at least one test file")
        return 2
    try:
        lines = _record_lines(record_file, files, deleted, step)
        if lines is None:
            return 2
        with open(record_file, "w") as handle:
            handle.writelines(lines)
        if by_step:
            _keep_copies(record_file, files)
    except (OSError, LookupError) as error:
        return _no_answer(error)
    return 0


def check(record_file, step=None):
    """`check`: the exit code of comparing `record_file`'s files with the tree (0 intact, 1 changed, 2 no answer),
    naming each changed file on stdout; with `step`, also the test files that differ from HEAD and are not recorded."""
    changed = _changed(record_file, step)
    if changed is None:
        return 2
    for name, _ in changed:
        write(sys.stdout, name)
    return 1 if changed else 0


def _record_entries(record_file):
    """The digest entries of `record_file`; None when it is missing or malformed, the reason said on stderr."""
    try:
        with open(record_file) as handle:
            entries = [entry for entry in map(frozen_record.digest_entry, handle) if entry]
    except OSError:
        write(sys.stderr, "tests-frozen.sh: record %s is missing" % record_file)
        return None
    if not entries or any(len(entry) != 2 for entry in entries):
        write(sys.stderr, "tests-frozen.sh: record %s is malformed" % record_file)
        return None
    return entries


def _edited_entries(record_file, entries, loose, subjects):
    """The `entries` whose file no longer matches, `subjects` and an intact `loose` apart, each as (name, expected);
    None when no answer could be obtained, the reason said on stderr."""
    changed = []
    for expected, name in entries:
        if expected == "deleted":
            if os.path.exists(name):
                changed.append((name, expected))
            continue
        try:
            if (_digest(name) != expected and not (name == loose and _recorded_cases_intact(record_file, loose))
                    and name not in subjects):
                changed.append((name, expected))
        except OSError:
            changed.append((name, expected))
        except UnclosedCase as error:
            write(sys.stderr, "tests-frozen.sh: %s: %s" % (name, error))
            return None
    return changed


def _changed(record_file, step=None):
    """The files `check` names, each with its record entry (None for a test file outside the record); None when no
    answer could be obtained, the reason said on stderr. With `step`, it enters the repository root."""
    by_step = step is not None
    if by_step and _refused_outside_repository():
        return None
    if by_step and not _has_head():
        write(sys.stderr, "tests-frozen.sh: repository has no HEAD commit")
        return None
    if by_step:
        record_file, _ = _enter_root(record_file, [])
    entries = _record_entries(record_file)
    if entries is None:
        return None
    fixture = _FIXTURE_FILE.search(step) if by_step and carries_mark(trailing_markers(step), "fixture-repair") else None
    loose = fixture.group(1) if fixture else None
    subjects = _guard_subjects(step) if by_step else []
    changed = _edited_entries(record_file, entries, loose, subjects)
    if changed is None:
        return None
    if by_step:
        unrecorded = _unrecorded_changes(entries, step, loose, subjects)
        if unrecorded is None:
            return None
        changed = _beyond_earlier_cases(record_file, changed + unrecorded, step)
    return changed


def _unrecorded_changes(entries, step, loose, subjects):
    """The differing test files outside `entries` that `step` does not exempt, each as (name, None); None when no
    answer could be obtained, the reason said on stderr."""
    recorded = {name for _, name in entries}
    parsed = _parse_replaces(step)
    exempt = {parsed[1]} if parsed else set()
    if loose:
        exempt.add(loose)
    exempt.update(subjects)
    try:
        differing = differing_tests()
    except OSError as error:
        _no_answer(error)
        return None
    return [(name, None) for name in differing
            if name not in recorded
            and (name not in exempt
                 or (name in subjects and not os.path.exists(name)))]


def _beyond_earlier_cases(record_file, changed, step):
    """The entries of `changed` whose file differs from its base (`_base_text`) by more than
    `_only_earlier_cases_changed` allows, or whose base cannot be read."""
    held, helpers = _earlier_frozen(step) if changed else ({}, {})
    beyond = []
    for name, expected in changed:
        if name in held:
            try:
                base = _base_text(record_file, name, expected) or ""
            except OSError:
                base = None
            if base is not None and _only_earlier_cases_changed(name, base, held[name], helpers):
                continue
        beyond.append((name, expected))
    return beyond


def _verify_green_skipped(number):
    return "green" in (run_pins.skip_verify(number, ".") or "").replace(",", " ").split()


def _earlier_frozen(step):
    """What the earlier steps of the run's ledger froze: {file: {case: the latest record's digests}} and the helpers
    digests; both empty when the ledger cannot be read or no verify-green will be shown the diff."""
    number = issue()
    if not number or _verify_green_skipped(number):
        return {}, {}
    try:
        with open(run_dir.ledger("", number), encoding="utf-8") as handle:
            lines = handle.read().splitlines()
    except OSError:
        return {}, {}
    held, helpers = {}, {}
    for _, _, records in earlier_records(lines, step):
        helpers.update(helper_records(records))
        own = {}
        for name, case, digest in filter(None, map(body_record, records)):
            own.setdefault((name, case), []).append(digest)
        for (name, case), digests in own.items():
            held.setdefault(name, {})[case] = digests
    return held, helpers


def _only_earlier_cases_changed(name, base, cases, helpers):
    """True when `name` differs from the text `base` only inside `cases`, each frozen at its `base` body, keeping
    every assertion statement of it, with helpers that are not stale and helper modules that keep their assertions."""
    try:
        with open(name, encoding="utf-8", errors="replace") as handle:
            text = handle.read()
        befores, afters = ([(c, body) for c, body in cut_cases(source) if c in cases] for source in (base, text))
    except (OSError, UnclosedCase):
        return False
    if [c for c, _ in befores] != [c for c, _ in afters]:
        return False
    outside_base, outside_text = base, text
    for (_, before), (_, after) in zip(befores, afters, strict=True):
        outside_base, outside_text = outside_base.replace(before, "\0", 1), outside_text.replace(after, "\0", 1)
    if outside_base != outside_text:
        return False
    return all(before == after or _keeps_assertions(_FrozenCase(name, case, cases[case], text, helpers), before, after)
               for (case, before), (_, after) in zip(befores, afters, strict=True))


@dataclasses.dataclass(frozen=True)
class _FrozenCase:
    """`case` of `name` as frozen at `digests`, read in the file text `text` against the `helpers` digests."""
    name: str
    case: str
    digests: list
    text: str
    helpers: dict


def _keeps_assertions(frozen, before, after):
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
    befores = [body for c, body in _head_cases_all(frozen.name) if c == frozen.case]
    return bool(nows) and len(befores) == len(nows) and all(
        _keeps_assertions(frozen, before, after) for before, after in zip(befores, nows, strict=True))


def _helper_modules_changed(body):
    """True when a file changed since HEAD changes an assertion line of a helper `body` calls."""
    return any(case_identity.helper_digest(case_history.text_at("HEAD", name), body)
               != case_identity.helper_digest(case_identity.tree_text(name), body)
               for name in case_history.changed_files())


def _kept_path(record_file, name):
    return os.path.join(record_file + ".content", hashlib.sha256(name.encode()).hexdigest()[:16])


def _over_changed(record_file, step, mode):
    """`mode(record_file, changed)`, the record path made absolute, `changed` what `check --step` would name; 2 where
    `check` gives no answer."""
    record_file = os.path.abspath(record_file)
    changed = _changed(record_file, step)
    return 2 if changed is None else mode(record_file, changed)


def diff(record_file, step):
    """`diff --step`: print the unified diff of each file `check --step` would name, from the content the freeze
    compares it against (its kept copy when recorded, empty when recorded as deleted, its HEAD content when outside
    the record) to its current content (empty when deleted); the exit code, 2 where `check` gives no answer or a
    recorded file's kept content cannot be read."""
    return _over_changed(record_file, step, _print_diff)


def _print_diff(record_file, changed):
    try:
        for name, expected in changed:
            base = _base_text(record_file, name, expected) or ""
            current = open(name).read() if os.path.exists(name) else ""
            for line in difflib.unified_diff(base.splitlines(), current.splitlines(),
                                             "recorded/" + name, name, lineterm=""):
                write(sys.stdout, line)
    except OSError as error:
        return _no_answer(error)
    return 0


def _base_text(record_file, name, expected, probe_head=False):
    """The content the freeze compares `name` against: its kept copy when recorded, its HEAD content when outside the
    record; None when there is none: recorded as deleted, or, with `probe_head`, outside the record and absent from
    HEAD (without it, such a file's HEAD content reads as empty)."""
    if expected == "deleted":
        return None
    if expected is None:
        if probe_head and not git.out("ls-tree", "--name-only", "HEAD", "--", name):
            return None
        return case_history.text_at("HEAD", name, quiet=True)
    with open(_kept_path(record_file, name)) as kept:
        return kept.read()


def snapshot(record_file, step):
    """`snapshot --step`: print a commit pair's tip. Its parent, the base, is HEAD's child whose tree is the work
    tree's tracked content (`git stash create`, or HEAD when nothing differs) with each file `check --step` would name
    returned to the content `diff --step` diffs it from; the tip is the base with those files at their content on disk,
    a file gone from disk removed. So `git diff <commit>~1 <commit>` shows those files' edits and nothing else, never a
    production change, an untracked test included, and the real index is never written. The exit code, 2 where `diff`
    gives no answer or a git call fails."""
    return _over_changed(record_file, step, _print_snapshot)


def _print_snapshot(record_file, changed):
    index = record_file + ".snapshot-index"
    scratch = dict(os.environ, GIT_INDEX_FILE=index)
    try:
        start = git.out("stash", "create") or git.out("rev-parse", "HEAD")
        git_env(scratch, "read-tree", start)
        for name, expected in changed:
            stage(scratch, name, _base_text(record_file, name, expected, probe_head=True))
        base = commit(scratch, "HEAD", "tests-frozen snapshot base")
        for name, _expected in changed:
            stage(scratch, name, read_bytes(name) if os.path.exists(name) else None)
        tip = commit(scratch, base, "tests-frozen snapshot")
    except (OSError, git.GitFailed) as error:
        return _no_answer(" ".join(((getattr(error, "stderr", "") or "") + " " + str(error)).split()))
    finally:
        if os.path.exists(index):
            os.remove(index)
    write(sys.stdout, tip)
    return 0


def restore(record_file, step):
    """`restore --step`: return each file `check --step` would name to the content `diff --step` diffs it from,
    removing it where there is none, touching no other file; the exit code, 2 where `check` gives no answer or a file
    cannot be written."""
    return _over_changed(record_file, step, _restore_changed)


def _restore_changed(record_file, changed):
    try:
        for name, expected in changed:
            base = _base_text(record_file, name, expected, probe_head=True)
            if base is None:
                if os.path.exists(name):
                    os.remove(name)
                continue
            with open(name, "w", encoding="utf-8", errors="surrogateescape", newline="") as handle:
                handle.write(base)
    except OSError as error:
        return _no_answer(error)
    return 0


def _main(argv):
    rest = argv[4:]
    if argv[:1] == ["rerecord-earlier"] and len(argv) == 4 and argv[2] == "--step" and argv[3]:
        return rerecord_earlier(argv[1], argv[3])
    if argv[:1] == ["rerecord-refactored"] and len(argv) == 3:
        return rerecord_refactored(argv[1], argv[2], _check_earlier)
    if argv[:1] == ["rerecord-approved"] and len(argv) >= 5 and argv[2] == "--approval" and argv[3]:
        return rerecord_approved(argv[1], argv[3], argv[4:])
    if argv[:1] == ["rerecord-rebased"] and len(argv) == 3:
        return rerecord_rebased(argv[1], argv[2])
    if (argv[:1] == ["check-earlier"] and len(argv) >= 4 and argv[2] == "--step" and argv[3]
            and len(rest) % 2 == 0
            and all(flag == "--except" and name for flag, name in zip(rest[::2], rest[1::2], strict=True))):
        return _check_earlier(argv[1], argv[3], rest[1::2])
    mode = argv[0] if argv else ""
    if mode == "check-earlier":
        write(sys.stderr, USAGE)
        return 2
    record_file = argv[1] if len(argv) > 1 else ""
    if not record_file:
        write(sys.stderr, USAGE)
        return 2
    if mode == "path":
        write(sys.stdout, record_path(record_file))
        return 0
    return _step_mode(argv)


def _step_mode(argv):
    """`record`, `check`, `diff`, `snapshot` and `restore`, with `--step <step>` or a record file; the exit code,
    USAGE and 2 for any other argv."""
    mode, record_file = argv[:2]
    step, files = None, argv[2:]
    if record_file == "--step":
        step = argv[2] if len(argv) > 2 else ""
        if not step:
            write(sys.stderr, USAGE)
            return 2
        if any(carries_mark(trailing_markers(step), mark) for mark in REPAIR_MARKS if mark != "fixture-repair"):
            return 0
        record_file, files = record_path(step), argv[3:]
    if mode == "record":
        return record(record_file, files, step)
    if mode == "check":
        return check(record_file, step)
    if mode == "diff" and step is not None:
        return diff(record_file, step)
    if mode == "snapshot" and step is not None:
        return snapshot(record_file, step)
    if mode == "restore" and step is not None:
        return restore(record_file, step)
    write(sys.stderr, USAGE)
    return 2


if __name__ == "__main__":
    entry.run(main, sys.argv[1:])
