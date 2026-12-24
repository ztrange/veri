"""tests-frozen.sh's commands, run in-process: record, check and check-earlier, dispatched by argv."""
if __name__ == "__main__": __import__("runpy").run_path(__import__("sys").path[0] + "/pycache_prefix.py")
import os
import sys

import case_history
import case_identity
import entry
import event
import frozen_record as frozen_record
import tests_frozen_check as tests_frozen_check
import tests_frozen_check_earlier as tests_frozen_check_earlier
import tests_frozen_record as tests_frozen_record
import tests_frozen_rerecord as tests_frozen_rerecord
import tests_frozen_shared as tests_frozen_shared
from case_reader import UnclosedCase as UnclosedCase
from case_reader import cut_cases as cut_cases
from frozen_record import body_digest as body_digest
from frozen_record import body_line as body_line
from frozen_record import record_path
from frozen_record import work_tree_hash as work_tree_hash
from frozen_record import write_pass_marker as write_pass_marker
from ledger import carries_mark, trailing_markers
from tests_frozen_check import check, diff, restore, snapshot
from tests_frozen_check_earlier import check_earlier
from tests_frozen_record import record
from tests_frozen_rerecord import rerecord_approved, rerecord_earlier, rerecord_rebased
from tests_frozen_rerecord import rerecord_committed as rerecord_committed
from tests_frozen_rerecord import rerecord_refactored as rerecord_refactored
from tests_frozen_shared import differing_tests as differing_tests
from tests_frozen_shared import write

USAGE = tests_frozen_rerecord.USAGE
REPAIR_MARKS = ("suite-repair", "ci-repair", "fixture-repair")

# Spellings the process suite reads off this module (it never patches them); the rules live in case_identity.
_helper_digest = case_identity.helper_digest
_bodies_of = case_identity.bodies_of
_assertion_lines = case_identity.assertion_lines


def _log_refusal(code):
    """Journal a refused `record` (exit 1 or 2) as a tests-frozen-refused event: the exit code and the last thing
    said."""
    reason = " ".join(tests_frozen_shared.said[-1].split()) if tests_frozen_shared.said else ""
    event.mark_at(event.RunPlace(".", event.context(os.environ)), "tests-frozen-refused",
                  ["exit=%d" % code, "reason=" + reason])


def main(argv):
    del tests_frozen_shared.said[:]
    case_history.kept_answers = {}
    try:
        code = _main(argv)
    finally:
        case_history.kept_answers = None
    if argv[:1] == ["record"] and code in (1, 2):
        _log_refusal(code)
    elif argv[:2] == ["check", "--step"] and code == 1:
        _log_refusal(code)
    return code


def _main(argv):
    rest = argv[4:]
    if argv[:1] == ["rerecord-earlier"] and len(argv) == 4 and argv[2] == "--step" and argv[3]:
        return rerecord_earlier(argv[1], argv[3])
    if argv[:1] == ["rerecord-refactored"] and len(argv) == 3:
        return rerecord_refactored(argv[1], argv[2], check_earlier)
    if argv[:1] == ["rerecord-approved"] and len(argv) >= 5 and argv[2] == "--approval" and argv[3]:
        return rerecord_approved(argv[1], argv[3], argv[4:])
    if argv[:1] == ["rerecord-rebased"] and len(argv) == 3:
        return rerecord_rebased(argv[1], argv[2])
    if (argv[:1] == ["check-earlier"] and len(argv) >= 4 and argv[2] == "--step" and argv[3]
            and len(rest) % 2 == 0
            and all(flag == "--except" and name for flag, name in zip(rest[::2], rest[1::2], strict=True))):
        return check_earlier(argv[1], argv[3], rest[1::2])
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
