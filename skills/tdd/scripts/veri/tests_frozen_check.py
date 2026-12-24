"""tests-frozen.sh's check command, and diff, snapshot and restore over the files it names."""
import dataclasses
import difflib
import os
import sys

import case_history
import frozen_record
import git
import run_dir
from case_reader import UnclosedCase, cut_cases
from frozen_record import (
    body_digest,
    body_record,
    commit,
    git_env,
    helper_records,
    read_bytes,
    stage,
)
from tests_frozen_check_earlier import FrozenCase, keeps_assertions, verify_green_skipped
from tests_frozen_rerecord import earlier_records, issue
from tests_frozen_shared import (
    NoAnswer,
    differing_or_no_answer,
    enter_root,
    file_digest,
    fixture_file,
    guard_subjects,
    has_head,
    kept_path,
    no_answer,
    parse_replaces,
    refusing,
    require_repository,
    write,
)


def _recorded_cases_intact(record, name):
    with open(record, encoding="utf-8") as handle:
        held = [r for r in map(body_record, handle.read().splitlines()) if r and r[0] == name]
    with open(name, encoding="utf-8", errors="replace") as handle:
        now = cut_cases(handle.read())
    return bool(held) and all(digest in {body_digest(body) for c, body in now if c == case} for _, case, digest in held)


@refusing
def check(record_file, step=None):
    """`check`: the exit code of comparing `record_file`'s files with the tree (0 intact, 1 changed, 2 no answer),
    naming each changed file on stdout; with `step`, also the test files that differ from HEAD and are not recorded."""
    changed = _changed(record_file, step)
    for name, _ in changed:
        write(sys.stdout, name)
    return 1 if changed else 0


def _record_entries(record_file):
    """The digest entries of `record_file`; NoAnswer when it is missing or malformed."""
    try:
        with open(record_file) as handle:
            entries = [entry for entry in map(frozen_record.digest_entry, handle) if entry]
    except OSError as error:
        raise NoAnswer("record %s is missing" % record_file) from error
    if not entries or any(len(entry) != 2 for entry in entries):
        raise NoAnswer("record %s is malformed" % record_file)
    return entries


@dataclasses.dataclass(frozen=True)
class _StepRecord:
    """The digest `entries` of the record file `path`, with what its step lets change: the fixture file `loose` and
    the guard `subjects`."""
    path: str
    entries: list
    loose: str | None = None
    subjects: tuple = ()

    def edited(self):
        """The entries whose file no longer matches, `subjects` and an intact `loose` apart, each as
        (name, expected)."""
        return [(name, expected) for expected, name in self.entries if self._is_edited(name, expected)]

    def _is_edited(self, name, expected):
        if expected == "deleted":
            return os.path.exists(name)
        try:
            return (file_digest(name) != expected
                    and not (name == self.loose and _recorded_cases_intact(self.path, name))
                    and name not in self.subjects)
        except OSError:
            return True
        except UnclosedCase as error:
            raise NoAnswer("%s: %s" % (name, error)) from error

    def unrecorded(self, step):
        """The differing test files outside the entries that `step` does not exempt, each as (name, None)."""
        recorded = {name for _, name in self.entries}
        exempt = {self.loose, *self.subjects}
        parsed = parse_replaces(step)
        if parsed:
            exempt.add(parsed[1])
        return [(name, None) for name in differing_or_no_answer()
                if name not in recorded
                and (name not in exempt
                     or (name in self.subjects and not os.path.exists(name)))]


def _changed(record_file, step=None):
    """The files `check` names, each with its record entry (None for a test file outside the record). With `step`, it
    enters the repository root."""
    if step is None:
        return _StepRecord(record_file, _record_entries(record_file)).edited()
    require_repository()
    if not has_head():
        raise NoAnswer("repository has no HEAD commit")
    record_file, _ = enter_root(record_file, [])
    held = _StepRecord(record_file, _record_entries(record_file), fixture_file(step), tuple(guard_subjects(step)))
    return _beyond_earlier_cases(record_file, held.edited() + held.unrecorded(step), step)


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


def _earlier_frozen(step):
    """What the earlier steps of the run's ledger froze: {file: {case: the latest record's digests}} and the helpers
    digests; both empty when the ledger cannot be read or no verify-green will be shown the diff."""
    number = issue()
    if not number or verify_green_skipped(number):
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
    return all(before == after or keeps_assertions(FrozenCase(name, case, cases[case], text, helpers), before, after)
               for (case, before), (_, after) in zip(befores, afters, strict=True))


@refusing
def _over_changed(record_file, step, mode):
    """`mode(record_file, changed)`, the record path made absolute, `changed` what `check --step` would name; 2 where
    `check` gives no answer."""
    record_file = os.path.abspath(record_file)
    return mode(record_file, _changed(record_file, step))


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
        return no_answer(error)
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
    with open(kept_path(record_file, name)) as kept:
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
        return no_answer(" ".join(((getattr(error, "stderr", "") or "") + " " + str(error)).split()))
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
        return no_answer(error)
    return 0
