"""What tests-frozen.sh's commands share: what they say, the repository they enter and the record's files."""
import functools
import hashlib
import os
import re
import sys

import case_history
import entry
import replaces_case
from case_reader import cut_cases
from ledger import carries_mark, trailing_markers


class NoAnswer(Exception):
    """No answer could be obtained; the message is the reason."""


said = []


def write(stream, text):
    said.append(text)
    entry.write(stream, text)


def no_answer(error):
    write(sys.stderr, "tests-frozen.sh: %s" % error)
    return 2


def refusing(mode):
    """`mode`, returning 2 with the reason said on stderr where it raises NoAnswer."""
    @functools.wraps(mode)
    def answered(*args, **kwargs):
        try:
            return mode(*args, **kwargs)
        except NoAnswer as error:
            return no_answer(error)
    return answered


def file_digest(path):
    with open(path, "rb") as handle:
        return hashlib.sha256(handle.read()).hexdigest()


def toplevel():
    return case_history.toplevel()


def has_head():
    return case_history.has_rev("HEAD")


def enter_root(record, files):
    root = toplevel()
    record = os.path.abspath(record)
    files = [os.path.relpath(os.path.realpath(name), os.path.realpath(root)) for name in files]
    os.chdir(root)
    return record, files


def require_repository():
    if toplevel() is None:
        raise NoAnswer("not inside a git repository")


def differing_tests():
    return case_history.changed_test_files()


def differing_or_no_answer():
    try:
        return differing_tests()
    except OSError as error:
        raise NoAnswer(error) from error


def fixture_file(step):
    """The file whose fixture the fixture-repair step `step` repairs, else None."""
    if not carries_mark(trailing_markers(step), "fixture-repair"):
        return None
    fixture = re.search(r"repairs the fixture '[^']*' in (\S+?),", step)
    return fixture.group(1) if fixture else None


def guard_subjects(step):
    return re.findall(r"⟦guard-subject: ([^⟧]+)⟧", trailing_markers(step))


def head_cases_all(name):
    return cut_cases(case_history.text_at("HEAD", name, quiet=True))


def parse_replaces(step):
    return replaces_case.parse(step) if replaces_case.is_replaces_case_step(step) else None


def kept_path(record_file, name):
    return os.path.join(record_file + ".content", hashlib.sha256(name.encode()).hexdigest()[:16])
