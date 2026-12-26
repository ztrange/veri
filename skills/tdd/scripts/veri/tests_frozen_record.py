"""tests-frozen.sh's record command."""
import dataclasses
import os
import sys

import case_history
import case_identity
import frozen_record
import tests_frozen_shared
from case_reader import UnclosedCase, cut_cases
from frozen_record import body_record
from tests_frozen_rerecord import USAGE, issue
from tests_frozen_shared import (
    NoAnswer,
    differing_or_no_answer,
    enter_root,
    file_digest,
    guard_subjects,
    kept_path,
    no_answer,
    refusing,
    require_repository,
    write,
)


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
    for case, body in tests_frozen_shared.head_cases_all(name):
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
            other = case_identity.renamed_to(case_identity.Recorded(name, case, digest), text, consumed)
            if other and other in names:
                owned.add(other)
    extra = [case for case in names - owned - set(skip)] if held and recorded.step else []
    if extra:
        owned |= set(extra) & _introduced_by(name, _step_commits(recorded.step))
    return [(case, body) for case, body in new if case in owned]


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


def _file_case_lines(recorded):
    """The case lines `record` writes for the file `recorded`; NoAnswer when every case recorded for it is gone."""
    name = recorded.name
    try:
        added = _added_cases(name)
        if name in guard_subjects(recorded.step):
            added = [c for c in added if c[0] not in _head_and_new_cases(name)[0]]
        kept = [c for c in _kept_cases(recorded, [a[0] for a in added])
                if c[0] not in {a[0] for a in added}]
    except UnclosedCase as error:
        raise LookupError("%s: %s" % (name, error)) from error
    if recorded.digests() and not kept and not added:
        raise NoAnswer("step %s: every case recorded for %s is gone from HEAD "
                        "with no renamed successor: nothing left to record\n" % (recorded.step, name))
    lines = []
    for case, body in added + kept:
        lines += frozen_record.case_lines(name, case, body)
    return lines


def _enter_step(record_file, files):
    """Enter the repository root: the record path, `files` with the test files that differ from HEAD added, and those
    of them that are deleted."""
    record_file, files = enter_root(record_file, files)
    deleted = []
    for name in differing_or_no_answer():
        if name in files or name in deleted:
            continue
        (files if os.path.exists(name) else deleted).append(name)
    return record_file, files, deleted


def _digest_lines(files, deleted):
    return ["%s  %s\n" % (file_digest(name), name) for name in files] + ["deleted  %s\n" % name for name in deleted]


def _step_case_lines(recorded_files):
    """The format line and the case lines of `recorded_files`; none without a file."""
    lines = [frozen_record.format_line()] if recorded_files else []
    for recorded in recorded_files:
        lines += _file_case_lines(recorded)
    return lines


def _keep_copies(record_file, files):
    for name in files:
        kept_copy = kept_path(record_file, name)
        os.makedirs(os.path.dirname(kept_copy), exist_ok=True)
        with open(name) as source, open(kept_copy, "w") as target:
            target.write(source.read())


@refusing
def record(record_file, files, step=None):
    """`record`: freeze `files` (and the steps's cases when `step` is given) in `record_file`; the exit code.

    `files` may hold `--red-case <test-id>`, which is taken off it. Without `step` it writes one digest line per file;
    with it, it enters the repository root, adds the test files that differ from HEAD and records the step's cases."""
    by_step = step is not None
    files = list(files)
    refused = _take_red_case(files)
    if refused is not None:
        return refused
    deleted = []
    if by_step:
        require_repository()
        record_file, files, deleted = _enter_step(record_file, files)
    if not files and not deleted:
        write(sys.stderr, "tests-frozen.sh: record needs at least one test file")
        return 2
    try:
        lines = _digest_lines(files, deleted)
        if by_step:
            lines += _step_case_lines([_RecordedFile(record_file, name, step) for name in files])
        with open(record_file, "w") as handle:
            handle.writelines(lines)
        if by_step:
            _keep_copies(record_file, files)
    except (OSError, LookupError) as error:
        return no_answer(error)
    return 0
