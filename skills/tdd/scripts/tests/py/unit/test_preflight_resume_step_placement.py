"""In-process cases for where veri/preflight.py puts a puts-back step and the criterion it carries (#6484)."""
import importlib
import os

import pytest
from preflight_resume_support import (
    LOCKED_FILE,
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


def test_6484_a_reject_on_a_ledger_with_no_unchecked_step_adds_the_step_after_its_last_step(drive, monkeypatch):
    wt = drive.wt
    step = _finished_step(wt)
    ledger = wt / ".tdd" / "issue-12.md"
    ledger.write_text("- [x] %s\n- [x] add two ⟦criterion 1⟧\n" % step)
    (wt / ".tdd" / "verify-test-change.reason").write_text("an assert was dropped\nVERDICT: REJECT\n")
    fake = _verdict_ends(wt, monkeypatch, step, 1)

    drive(handed_back=True, fake=fake)

    added = [args for script, args, _, _ in fake.calls if script == "add-ledger-step.sh"]
    assert len(added) == 1, added
    path, where, anchor, *texts = added[0]
    anchored = [line for line in ledger.read_text().splitlines() if anchor in line]
    marked = [text.endswith(" ⟦puts-back: tests/test_one.py::test_same⟧ ⟦diff-checked⟧") for text in texts]
    assert (path, where, anchored, marked) == (
        ".tdd/issue-12.md", "after", ["- [x] add two ⟦criterion 1⟧"], [True])


def test_6484_a_reject_before_an_untagged_next_step_adds_a_step_with_the_locking_steps_criterion(drive, monkeypatch):
    wt = drive.wt
    step = "add two ⟦criterion 2⟧"
    (wt / frozen_record.record_path(step)).write_text(
        frozen_record.body_line(LOCKED_FILE, "test_same", step) + "\n")
    ledger = wt / ".tdd" / "issue-12.md"
    ledger.write_text("- [x] add one ⟦criterion 1⟧\n- [x] %s\n- [ ] add three\n" % step)
    with open(run_dir.issue_file(run_dir.main_tree_from_files(str(wt)), 12, "-branch-base"), "w") as record:
        record.write("c" * 40 + "\n")
    (wt / ".tdd" / "verify-test-change.reason").write_text("an assert was dropped\nVERDICT: REJECT\n")
    add_ledger_step = importlib.import_module("veri.add_ledger_step")

    class AddsForReal(Fake):
        def __call__(self, name, *args, cwd=None, env=None):
            answer = super().__call__(name, *args, cwd=cwd, env=env)
            if os.path.basename(name) != "add-ledger-step.sh":
                return answer
            return add_ledger_step.main(list(args)), "", ""

    fake = _routed(monkeypatch, AddsForReal(wt, {**_refusing(step), ("wait-leaf.sh", "verdict-test-change"): (1, "")}))

    code, _, _ = drive(handed_back=True, fake=fake)

    added = [line for line in ledger.read_text().splitlines() if "⟦puts-back: " in line]
    assert (code, [line.endswith(" ⟦added⟧ ⟦criterion 2⟧") for line in added]) == (0, [True])


def test_6484_a_reject_of_cases_from_two_criteria_before_an_untagged_step_tags_each_added_step_with_its_own(
        drive, monkeypatch):
    wt = drive.wt
    owned = {"add one ⟦criterion 2⟧": "tests/test_one.py::test_same",
             "add two ⟦criterion 3⟧": "tests/test_two.py::test_other"}
    for step, case in owned.items():
        (wt / frozen_record.record_path(step)).write_text(frozen_record.body_line(*case.split("::"), step) + "\n")
    ledger = wt / ".tdd" / "issue-12.md"
    ledger.write_text("".join("- [x] %s\n" % step for step in owned) + "- [ ] add three\n")
    with open(run_dir.issue_file(run_dir.main_tree_from_files(str(wt)), 12, "-branch-base"), "w") as record:
        record.write("c" * 40 + "\n")
    (wt / ".tdd" / "verify-test-change.reason").write_text(
        "%s and %s each lost an assert\nVERDICT: REJECT\n" % tuple(owned.values()))
    refusal = "".join("%s (%s)\n" % (case.split("::")[1], step) for step, case in owned.items())
    add_ledger_step = importlib.import_module("veri.add_ledger_step")

    class AddsForReal(Fake):
        def __call__(self, name, *args, cwd=None, env=None):
            answer = super().__call__(name, *args, cwd=cwd, env=env)
            if os.path.basename(name) != "add-ledger-step.sh":
                return answer
            return add_ledger_step.main(list(args)), "", ""

    fake = _routed(monkeypatch, AddsForReal(wt, {("tests-frozen.sh", "rerecord-rebased"): (1, refusal),
                                                 ("stop-requested.sh", None): (3, ""),
                                                 ("wait-leaf.sh", "verdict-test-change"): (1, "")}))

    code, _, _ = drive(handed_back=True, fake=fake)

    added = [line for line in ledger.read_text().splitlines() if "⟦puts-back: " in line]
    tagged = [(case, line.rsplit(" ⟦added⟧ ", 1)[-1]) for line in added
              for case in owned.values() if "⟦puts-back: %s⟧" % case in line]
    assert (code, tagged) == (0, [("tests/test_one.py::test_same", "⟦criterion 2⟧"),
                                  ("tests/test_two.py::test_other", "⟦criterion 3⟧")])


@pytest.mark.parametrize("others, criterion", [
    ("- [x] add one ⟦criterion 3⟧\n- [x] add zero ⟦criterion 2⟧\n", 3), ("", 1)], ids=["first named", "none named"])
def test_6484_a_reject_with_neither_next_nor_locking_step_tagged_adds_a_step_with_the_ledgers_first_criterion_else_1(
        drive, monkeypatch, others, criterion):
    wt = drive.wt
    step = "add two"
    (wt / frozen_record.record_path(step)).write_text(
        frozen_record.body_line(LOCKED_FILE, "test_same", step) + "\n")
    ledger = wt / ".tdd" / "issue-12.md"
    ledger.write_text("- [x] %s\n%s- [ ] add three\n" % (step, others))
    with open(run_dir.issue_file(run_dir.main_tree_from_files(str(wt)), 12, "-branch-base"), "w") as record:
        record.write("c" * 40 + "\n")
    (wt / ".tdd" / "verify-test-change.reason").write_text("an assert was dropped\nVERDICT: REJECT\n")
    add_ledger_step = importlib.import_module("veri.add_ledger_step")

    class AddsForReal(Fake):
        def __call__(self, name, *args, cwd=None, env=None):
            answer = super().__call__(name, *args, cwd=cwd, env=env)
            if os.path.basename(name) != "add-ledger-step.sh":
                return answer
            return add_ledger_step.main(list(args)), "", ""

    fake = _routed(monkeypatch, AddsForReal(wt, {**_refusing(step), ("wait-leaf.sh", "verdict-test-change"): (1, "")}))

    code, _, _ = drive(handed_back=True, fake=fake)

    added = [line for line in ledger.read_text().splitlines() if "⟦puts-back: " in line]
    assert (code, [line.endswith(" ⟦added⟧ ⟦criterion %d⟧" % criterion) for line in added]) == (0, [True])


def test_6484_the_put_back_step_goes_before_the_next_handed_out_step_past_open_full_suite_and_human_owed_ones(
        drive, monkeypatch):
    wt = drive.wt
    step = _finished_step(wt)
    owed = ["- [ ] run the whole suite ⟦full-suite⟧ ⟦criterion 1⟧",
            "- [ ] rotate the key ⟦human-owed⟧ ⟦criterion 1⟧"]
    ledger = wt / ".tdd" / "issue-12.md"
    ledger.write_text("".join(line + "\n" for line in ["- [x] " + step, *owed, "- [ ] add three ⟦criterion 1⟧"]))
    (wt / ".tdd" / "verify-test-change.reason").write_text("an assert was dropped\nVERDICT: REJECT\n")
    add_ledger_step = importlib.import_module("veri.add_ledger_step")

    class AddsForReal(Fake):
        def __call__(self, name, *args, cwd=None, env=None):
            answer = super().__call__(name, *args, cwd=cwd, env=env)
            if os.path.basename(name) != "add-ledger-step.sh":
                return answer
            return add_ledger_step.main(list(args)), "", ""

    fake = _routed(monkeypatch, AddsForReal(wt, {**_refusing(step), ("wait-leaf.sh", "verdict-test-change"): (1, "")}))

    code, _, _ = drive(handed_back=True, fake=fake)

    opened = [line for line in ledger.read_text().splitlines() if line.startswith("- [ ] ")]
    assert (code, ["⟦puts-back: " in line for line in opened], opened[:2]) == (0, [False, False, True, False], owed)
