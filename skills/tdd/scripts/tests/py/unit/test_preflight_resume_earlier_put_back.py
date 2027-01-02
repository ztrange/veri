"""In-process cases for a case an earlier puts-back step already names, in veri/preflight.py (#6484, #6565)."""
import importlib
import os

import pytest
from preflight_resume_support import (
    PRE,
    Fake,
    _finished_step,
    _refusing,
    _routed,
    _verdict_ends,
    default_branch_is_main,  # noqa: F401
    make_drive,
)
from veri import frozen_record, run_dir

from preflight_main_tree import main_tree_from_the_listing  # noqa: F401


@pytest.fixture
def drive(monkeypatch, run_cli, tmp_path):
    return make_drive(monkeypatch, run_cli, tmp_path)


def test_6484_a_case_an_unticked_puts_back_step_already_names_is_left_out_of_the_judgement(drive, monkeypatch):
    wt = drive.wt
    owned = {"add one ⟦criterion 1⟧": "tests/test_one.py::test_same",
             "add two ⟦criterion 1⟧": "tests/test_two.py::test_other"}
    repaired, other = owned.values()
    for step, case in owned.items():
        (wt / frozen_record.record_path(step)).write_text(frozen_record.body_line(*case.split("::"), step) + "\n")
    (wt / ".tdd" / "issue-12.md").write_text(
        "".join("- [x] %s\n" % step for step in owned)
        + "- [ ] put the check back ⟦puts-back: %s⟧ ⟦diff-checked⟧ ⟦added⟧ ⟦criterion 1⟧\n" % repaired)
    with open(run_dir.issue_file(run_dir.main_tree_from_files(str(wt)), 12, "-branch-base"), "w") as record:
        record.write("c" * 40 + "\n")
    (wt / ".tdd" / "verify-test-change.reason").write_text("an assert was dropped\nVERDICT: REJECT\n")
    refusal = "".join("%s (%s)\n" % (case.split("::")[1], step) for step, case in owned.items())
    fake = _routed(monkeypatch, Fake(wt, {("tests-frozen.sh", "rerecord-rebased"): (1, refusal),
                                          ("stop-requested.sh", None): (3, ""),
                                          ("wait-leaf.sh", "verdict-test-change"): (1, "")}))

    code, _, _ = drive(handed_back=True, fake=fake)

    judged = [list(args[args.index(".tdd/issue-12-spec.md") + 1:])
              for script, args, _, _ in fake.calls if script == "detach-leaf.sh"]
    marked = [case for script, args, _, _ in fake.calls if script == "add-ledger-step.sh"
              for text in args[3:] for case in owned.values() if "⟦puts-back: %s⟧" % case in text]
    assert (code, judged, marked) == (0, [[other]], [other])


def test_6484_cases_all_named_by_unticked_puts_back_steps_launch_no_test_change_verdict(drive, monkeypatch):
    wt = drive.wt
    step = _finished_step(wt)
    (wt / ".tdd" / "issue-12.md").write_text(
        "- [x] %s\n- [ ] put the check back ⟦puts-back: tests/test_one.py::test_same⟧ ⟦diff-checked⟧ ⟦added⟧ "
        "⟦criterion 1⟧\n" % step)
    fake = _verdict_ends(wt, monkeypatch, step, 0)

    code, _, _ = drive(handed_back=True, fake=fake)

    rerecorded = [args[0] for script, args, _, _ in fake.calls if script == "tests-frozen.sh"]
    launched = [args for script, args, _, _ in fake.calls if script == "detach-leaf.sh"]
    assert (code, "rerecord-rebased" in rerecorded, launched) == (0, True, [])


def test_6484_cases_all_named_by_unticked_puts_back_steps_still_record_the_pre_rebase_sha(drive, monkeypatch):
    wt = drive.wt
    step = _finished_step(wt)
    (wt / ".tdd" / "issue-12.md").write_text(
        "- [x] %s\n- [ ] put the check back ⟦puts-back: tests/test_one.py::test_same⟧ ⟦diff-checked⟧ ⟦added⟧ "
        "⟦criterion 1⟧\n" % step)
    fake = _verdict_ends(wt, monkeypatch, step, 0)

    drive(handed_back=True, fake=fake)

    record = wt / ".tdd" / "issue-12-rebased-from"
    assert record.exists() and record.read_text() == PRE + "\n"


def test_6484_a_reject_of_a_case_a_ticked_puts_back_step_names_bails_revise_exhausted_and_adds_no_step(
        drive, monkeypatch):
    wt = drive.wt
    step = _finished_step(wt)
    case = "tests/test_one.py::test_same"
    (wt / ".tdd" / "issue-12.md").write_text(
        "- [x] %s\n- [x] put it back ⟦puts-back: %s⟧ ⟦diff-checked⟧ ⟦added⟧ ⟦criterion 1⟧\n"
        "- [ ] add three ⟦criterion 1⟧\n" % (step, case))
    reason = "the merge dropped the assert on the total"
    (wt / ".tdd" / "verify-test-change.reason").write_text(reason + "\nVERDICT: REJECT\n")
    notes = []

    class ReadsTheBailNote(Fake):
        def __call__(self, name, *args, cwd=None, env=None):
            if os.path.basename(name) == "bail.sh" and "--note-file" in args:
                with open(os.path.join(cwd, args[args.index("--note-file") + 1])) as note:
                    notes.append(note.read())
            return super().__call__(name, *args, cwd=cwd, env=env)

    fake = _routed(monkeypatch, ReadsTheBailNote(
        wt, {**_refusing(step), ("wait-leaf.sh", "verdict-test-change"): (1, "")}))

    code, out, _ = drive(handed_back=True, fake=fake)

    bails = [args[:4] for script, args, _, _ in fake.calls if script == "bail.sh"]
    added = [args for script, args, _, _ in fake.calls if script == "add-ledger-step.sh"]
    assert (code, out.splitlines()[-1], bails, added,
            [(case in note, reason in note) for note in notes]) == (
        1, "stopped at 3 bailed revise-exhausted",
        [("12", "revise-exhausted", "test-change", "--note-file")], [], [(True, True)])


def test_6565_a_failing_bail_sh_after_a_second_reject_still_stops_bailed_revise_exhausted(drive, monkeypatch):
    wt = drive.wt
    step = _finished_step(wt)
    (wt / ".tdd" / "issue-12.md").write_text(
        "- [x] %s\n- [x] put it back ⟦puts-back: tests/test_one.py::test_same⟧ ⟦diff-checked⟧ ⟦added⟧ "
        "⟦criterion 1⟧\n" % step)
    (wt / ".tdd" / "verify-test-change.reason").write_text("an assert was dropped\nVERDICT: REJECT\n")
    fake = _routed(monkeypatch, Fake(wt, {**_refusing(step), ("wait-leaf.sh", "verdict-test-change"): (1, ""),
                                          ("bail.sh", None): (7, "")}))

    code, out, _ = drive(handed_back=True, fake=fake)

    bails = [args[:3] for script, args, _, _ in fake.calls if script == "bail.sh"]
    assert (code, out.splitlines()[-1], bails) == (
        1, "stopped at 3 bailed revise-exhausted", [("12", "revise-exhausted", "test-change")])


def test_6484_a_reject_leaving_unnamed_a_case_with_a_ticked_puts_back_step_does_not_bail_and_judges_it_again(
        drive, monkeypatch):
    wt = drive.wt
    owned = {"add one ⟦criterion 1⟧": "tests/test_one.py::test_same",
             "add two ⟦criterion 1⟧": "tests/test_two.py::test_other"}
    named, unnamed = owned.values()
    for step, case in owned.items():
        (wt / frozen_record.record_path(step)).write_text(frozen_record.body_line(*case.split("::"), step) + "\n")
    (wt / ".tdd" / "issue-12.md").write_text(
        "".join("- [x] %s\n" % step for step in owned)
        + "- [x] put it back ⟦puts-back: %s⟧ ⟦diff-checked⟧ ⟦added⟧ ⟦criterion 1⟧\n" % unnamed
        + "- [ ] add three ⟦criterion 1⟧\n")
    with open(run_dir.issue_file(run_dir.main_tree_from_files(str(wt)), 12, "-branch-base"), "w") as record:
        record.write("c" * 40 + "\n")
    refusal = "".join("%s (%s)\n" % (case.split("::")[1], step) for step, case in owned.items())
    verdicts = []

    class RejectsOneThenPasses(Fake):
        def __call__(self, name, *args, cwd=None, env=None):
            answer = super().__call__(name, *args, cwd=cwd, env=env)
            if os.path.basename(name) != "wait-leaf.sh":
                return answer
            verdicts.append(int(not verdicts))
            (wt / ".tdd" / "verify-test-change.reason").write_text(
                "%s lost an assert\nVERDICT: REJECT\n" % named if verdicts[-1] else "VERDICT: PASS\n")
            return verdicts[-1], "", ""

    fake = _routed(monkeypatch, RejectsOneThenPasses(
        wt, {("tests-frozen.sh", "rerecord-rebased"): (1, refusal), ("stop-requested.sh", None): (3, "")}))

    code, _, _ = drive(handed_back=True, fake=fake)

    bails = [args for script, args, _, _ in fake.calls if script == "bail.sh"]
    approved = [case for script, args, _, _ in fake.calls if args[:1] == ("rerecord-approved",)
                for case in args if case in owned.values()]
    assert (code, bails, approved) == (0, [], [unnamed])


def test_6484_a_reject_naming_a_case_id_that_holds_regex_metacharacters_names_that_case_alone():
    named_cases = importlib.import_module("veri.preflight_test_change").named_cases
    literal, fits_as_pattern = "tests/test_one.py::test_x[a.b]", "tests/test_one.py::test_xa"
    reason = "%s lost an assert\nVERDICT: REJECT\n" % literal

    assert named_cases(reason, [literal, fits_as_pattern]) == [literal]
