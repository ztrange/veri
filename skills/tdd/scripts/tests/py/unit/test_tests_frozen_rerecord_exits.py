"""tests_frozen_rerecord's exit-2 paths, cwd restore and suite-repair refusal, in-process with git faked (#5141)."""
import importlib
import os

import pytest


@pytest.fixture
def rerecord():
    return importlib.import_module("veri.tests_frozen_rerecord")


DIFF_CHECKED = "step two ⟦diff-checked⟧ ⟦criterion 1⟧"
CASE_FILE = "tests/test_suite.py"


def test_rerecord_earlier_exits_2_outside_a_git_repository(rerecord, monkeypatch, tmp_path, capfd):
    monkeypatch.setattr(rerecord.case_history, "toplevel", lambda: None)

    code = rerecord.rerecord_earlier(str(tmp_path / "ledger.md"), DIFF_CHECKED)

    assert (code, "not inside a git repository" in capfd.readouterr().err) == (2, True)


def test_rerecord_earlier_exits_2_when_the_ledger_cannot_be_read(rerecord, monkeypatch, tmp_path, capfd):
    monkeypatch.setattr(rerecord.case_history, "toplevel", lambda: str(tmp_path))
    missing = tmp_path / "no-such-ledger.md"

    code = rerecord.rerecord_earlier(str(missing), DIFF_CHECKED)

    assert (code, "no-such-ledger.md" in capfd.readouterr().err) == (2, True)


def _stale_record(rerecord, monkeypatch, tmp_path, fresh):
    """A record holding case test_old; HEAD holds the `fresh` cases (name to body) and no test_old."""
    record = tmp_path / "step.record"
    record.write_text(rerecord.body_line(CASE_FILE, "test_old", "old body") + "\n")
    monkeypatch.setattr(rerecord, "record_path", lambda step: str(record))
    monkeypatch.setattr(rerecord.case_history, "cases_at", lambda rev, name: dict(fresh))
    monkeypatch.setattr(rerecord.case_history, "has_rev", lambda rev: False)
    return record


def test_rerecord_committed_exits_2_when_the_record_cannot_be_written(rerecord, monkeypatch, tmp_path):
    _stale_record(rerecord, monkeypatch, tmp_path, {"test_new": "new body"})
    monkeypatch.setattr(rerecord, "write_record", lambda path, out: False)

    assert rerecord.rerecord_committed("step", str(tmp_path)) == 2


def test_rerecord_committed_rewrites_the_record_to_the_new_case_and_exits_0(rerecord, monkeypatch, tmp_path):
    record = _stale_record(rerecord, monkeypatch, tmp_path, {"test_new": "new body"})

    code = rerecord.rerecord_committed("step", str(tmp_path))

    assert (code, record.read_text()) == (0, rerecord.body_line(CASE_FILE, "test_new", "new body") + "\n")


def test_rerecord_committed_exits_2_when_two_new_cases_could_pair_with_the_recorded_one(
        rerecord, monkeypatch, tmp_path, capfd):
    record = _stale_record(rerecord, monkeypatch, tmp_path, {"test_a": "a", "test_b": "b"})
    before = record.read_text()

    code = rerecord.rerecord_committed("step", str(tmp_path))

    assert (code, record.read_text(), "cannot pair" in capfd.readouterr().err) == (2, before, True)


def test_rerecord_committed_leaves_a_record_alone_when_no_new_case_appeared(rerecord, monkeypatch, tmp_path):
    record = _stale_record(rerecord, monkeypatch, tmp_path, {"test_old": "old body"})
    before = record.read_text()

    code = rerecord.rerecord_committed("step", str(tmp_path))

    assert (code, record.read_text()) == (0, before)


def test_rerecord_committed_restores_the_working_directory_after_it_returns(rerecord, monkeypatch, tmp_path):
    here = tmp_path / "here"
    there = tmp_path / "there"
    here.mkdir()
    there.mkdir()
    monkeypatch.chdir(here)
    monkeypatch.setattr(rerecord, "record_path", lambda step: str(tmp_path / "no-such.record"))

    code = rerecord.rerecord_committed("step", str(there))

    assert (code, os.getcwd()) == (0, str(here.resolve()))


def test_rerecord_committed_restores_the_working_directory_when_the_rerecord_raises(rerecord, monkeypatch, tmp_path):
    here = tmp_path / "here"
    there = tmp_path / "there"
    here.mkdir()
    there.mkdir()
    monkeypatch.chdir(here)

    def failing(step):
        raise OSError("boom")

    monkeypatch.setattr(rerecord, "record_path", failing)

    with pytest.raises(OSError):
        rerecord.rerecord_committed("step", str(there))

    assert os.getcwd() == str(here.resolve())


def test_suite_repair_green_refuses_when_the_green_commit_cannot_be_resolved(rerecord, monkeypatch):
    def unresolvable(rev):
        raise OSError("git failed")

    monkeypatch.setattr(rerecord.case_history, "commit_of", unresolvable)
    ticked_repair = ["- [x] repair the suite ⟦suite-repair⟧"]
    monkeypatch.setattr(rerecord.case_history, "step_commits", lambda step, issue: ["abc"])

    assert rerecord._is_suite_repair_green(ticked_repair, "green") is False


def test_rerecord_earlier_exits_3_for_a_step_that_is_not_diff_checked(rerecord):
    assert rerecord.rerecord_earlier("never-read.md", "step one adds a case") == 3


def test_rerecord_earlier_exits_2_when_no_commit_touches_the_ledger(rerecord, monkeypatch, tmp_path, capfd):
    ledger = tmp_path / "ledger.md"
    ledger.write_text("- [x] %s\n" % DIFF_CHECKED)
    monkeypatch.chdir(tmp_path)
    monkeypatch.setattr(rerecord.case_history, "toplevel", lambda: str(tmp_path))
    monkeypatch.setattr(rerecord.case_history, "first_revision_with", lambda step, path: "")

    code = rerecord.rerecord_earlier(str(ledger), DIFF_CHECKED)

    assert (code, "no commit touches the ledger" in capfd.readouterr().err) == (2, True)
