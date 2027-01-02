"""In-process cases for veri/green_half.py: its wait record, a wait that ran out, and re-entry (#4027, #4433, #4479)."""
import importlib
import json
import os

import pytest
from green_half_support import (
    BRANCH_BASE,
    LEDGER,
    RED_HALF,
    STEP,
    Fake,
    make_green,
)


@pytest.fixture
def green(monkeypatch, run_cli, tmp_path):
    return make_green(monkeypatch, run_cli, tmp_path)


def _pid(green, text):
    (green.wt / ".tdd" / "conductor.pid").write_text(text)


@pytest.mark.parametrize("leaf", ["develop-green", "verdict-green"])
def test_4027_a_wait_whose_slice_ran_out_exits_3_on_a_waiting_on_line(green, leaf):
    code, out, err, fake = green(answers={("wait-leaf.sh", leaf): (3, "")})

    assert (code, out.splitlines()[-1]) == (3, "waiting on " + leaf)
    assert "tick-ledger.sh" not in fake.names()


@pytest.mark.parametrize("leaf, launched", [("develop-green", ["verdict-green"]), ("verdict-green", [])])
def test_4027_called_again_after_an_exit_3_it_only_waits_again_then_goes_on_once(green, leaf, launched):
    _pid(green, "111\nTue Nov 17 07:00:00 2026\n")
    first = green(answers={("wait-leaf.sh", leaf): (3, "")})[0]
    code, out, err, fake = green()

    assert (first, code) == (3, 0)
    assert fake.calls[0][:2] == ("wait-leaf.sh", (leaf,))
    assert (fake.launched(), "build-develop-prompt.sh" in fake.names()) == (launched, False)
    assert [c[1][1] for c in fake.calls if c[0] == "comment.sh"] == ["green", "verify-green"]
    assert [c[1][0] for c in fake.calls if c[0] == "git" and c[1][0] == "commit"] == ["commit"]
    assert fake.names().count("push-branch.sh") == 1
    assert not (green.wt / ".tdd" / "issue-12-green-half-wait").exists()


def test_4027_the_wait_record_names_the_conductor_by_the_pid_and_start_time_its_pid_file_held(green):
    _pid(green, "111\nTue Nov 17 07:00:00 2026\n")
    green(answers={("wait-leaf.sh", "verdict-green"): (3, "")})

    record = json.loads((green.wt / ".tdd" / "issue-12-green-half-wait").read_text())
    assert (record["conductor"], record["at"]) == ({"pid": "111", "started": "Tue Nov 17 07:00:00 2026"},
                                                   "verdict-green")


@pytest.mark.parametrize("second", ["222\nTue Nov 17 07:00:00 2026\n", "111\nTue Nov 17 08:00:00 2026\n", None],
                         ids=["another pid", "another start time", "no pid file"])
def test_4027_called_under_another_conductor_it_discards_the_record_and_starts_from_its_first_call(green, second):
    _pid(green, "111\nTue Nov 17 07:00:00 2026\n")
    green(answers={("wait-leaf.sh", "verdict-green"): (3, "")})
    if second is None:
        (green.wt / ".tdd" / "conductor.pid").unlink()
    else:
        _pid(green, second)
    code, out, err, fake = green()

    assert (code, fake.calls[0][0]) == (0, "build-develop-prompt.sh")


@pytest.mark.parametrize("verdict, kept", [(1, True), (2, False)])
def test_a_verdict_reject_keeps_the_stage_wait_record_as_its_rejected_record_and_any_other_code_drops_it_4433(
        green, verdict, kept):
    """PRD 038.9 criterion 5: a REJECT hands the stage's wait values to revise.sh through `<stage>-rejected`."""
    _pid(green, "111\nTue Nov 17 07:00:00 2026\n")
    code, out, err, fake = green(answers={("wait-leaf.sh", "verdict-green"): (verdict, "")})

    rejected = green.wt / ".tdd" / "issue-12-green-half-rejected-wait"
    assert (code, (green.wt / ".tdd" / "issue-12-green-half-wait").exists(), rejected.exists()) == (verdict, False, kept)
    if kept:
        record = json.loads(rejected.read_text())
        assert (record["conductor"], record["at"], record["values"], record["step"]) == (
            {"pid": "111", "started": "Tue Nov 17 07:00:00 2026"}, "verdict-green",
            {"test_path": "tests/test_a.py", "target_test": "tests/test_a.py::test_one"}, STEP)


@pytest.mark.parametrize("at", ["verdict-green", "skipped"])
def test_re_entered_after_a_revised_pass_it_finishes_once_without_a_second_verify_comment_4433(green, at):
    """PRD 038.9 RVS5: revise.sh posted verify-revised before re-saving the wait (`revised`)."""
    values = {"test_path": "tests/test_a.py", "target_test": "tests/test_a.py::test_one", "revised": True}
    if at == "skipped":
        values["posted"] = True
    (green.wt / ".tdd" / "issue-12-green-half-wait").write_text(json.dumps({"conductor": None, "at": at,
                                                                             "values": values}))
    code, out, err, fake = green()

    assert (code, fake.launched()) == (0, [])
    assert [c[1][1] for c in fake.calls if c[0] == "comment.sh"] == ["green"]
    assert [c[1][0] for c in fake.calls if c[0] == "git" and c[1][0] == "commit"] == ["commit"]


def test_4479_a_green_half_wait_record_naming_another_step_is_ignored_and_the_open_step_launches_develop_green(green):
    values = {"test_path": "tests/test_old.py", "target_test": "tests/test_old.py::test_a"}
    (green.wt / ".tdd" / "issue-12-green-half-wait").write_text(json.dumps(
        {"conductor": None, "at": "verdict-green", "values": values, "step": "step A ⟦criterion 1⟧"}))
    (green.wt / ".tdd" / "verdict-green.exit").write_text("0\n")
    code, out, err, fake = green()

    assert fake.launched() == ["develop-green", "verdict-green"]


def test_4479_a_green_half_wait_record_naming_the_open_step_still_resumes_at_its_verdict_and_launches_nothing(green):
    values = {"test_path": "tests/test_a.py", "target_test": "tests/test_a.py::test_one"}
    (green.wt / ".tdd" / "issue-12-green-half-wait").write_text(json.dumps(
        {"conductor": None, "at": "verdict-green", "values": values, "step": STEP}))
    (green.wt / ".tdd" / "verdict-green.exit").write_text("0\n")
    code, out, err, fake = green()

    assert (code, fake.launched()) == (0, [])
    assert [c[1][0] for c in fake.calls if c[0] == "git" and c[1][0] == "commit"] == ["commit"]


def test_4479_the_wait_record_a_revised_green_pass_re_saves_is_not_loaded_once_a_later_step_is_open_and_it_launches_develop_green(
        green, monkeypatch, run_cli, tmp_path):
    fused = importlib.import_module("veri.fused")
    revise = importlib.import_module("veri.revise")
    tdd = green.wt / ".tdd"
    step_a, step_b = STEP, "two things work ⟦criterion 2⟧"
    for name, text in {"issue-12-branch-base": BRANCH_BASE + "\n", "issue-12-spec.md": "# spec\n",
                       "issue-12-preflight": "worktree=%s\nfast_cmd=make unit\n" % green.wt,
                       "issue-12.md": LEDGER % step_a, "issue-12-red-half": RED_HALF % step_a,
                       "verify-green.reason": "VERDICT: REJECT\nhardcoded\n", "revise-green-1.out": "report\n",
                       "verdict-green.exit": "0\n"}.items():
        (tdd / name).write_text(text)
    (tdd / "issue-12-green-half-rejected-wait").write_text(json.dumps(
        {"conductor": None, "at": "verdict-green", "step": step_a,
         "values": {"test_path": "tests/test_a.py", "target_test": "tests/test_a.py::test_one"}}))
    monkeypatch.setattr(fused, "run_script", Fake(wt=green.wt))
    assert run_cli(revise, ["12", "green"], cwd=str(tmp_path))[0] == 0
    (tdd / "issue-12.md").write_text(LEDGER.replace("- [ ] %s\n- [ ] two ⟦criterion 2⟧", "- [x] %s\n- [ ] " + step_b)
                                     % (step_a, ))
    (tdd / "issue-12-red-half").write_text(RED_HALF % step_b)
    code, out, err, fake = green(step=step_b)

    assert fake.launched()[:1] == ["develop-green"]


def _wait_record_then_red_setup(tdd, step):
    values = {"test_path": "tests/test_a.py", "target_test": "tests/test_a.py::test_one"}
    record = tdd / "issue-12-green-half-wait"
    record.write_text(json.dumps({"conductor": None, "at": "verdict-green", "values": values, "step": STEP}))
    (tdd / "verdict-green.exit").write_text("0\n")
    (tdd / "develop-green.exit").write_text("0\n")
    os.utime(record, (1796000000, 1796000000))
    (tdd / "events.jsonl").write_text(json.dumps(
        {"ts": 1796000100, "issue": "12", "step": step, "event": "red-setup", "count": "1", "what": ""}) + "\n")


def test_4966_a_red_redone_after_a_green_half_wait_record_launches_develop_green_and_ticks_nothing(green):
    tdd = green.wt / ".tdd"
    _wait_record_then_red_setup(tdd, STEP)
    code, out, err, fake = green(answers={("wait-leaf.sh", "develop-green"): (3, "")})

    assert (fake.launched(), code) == (["develop-green"], 3)
    assert "tick-ledger.sh" not in fake.names()
    assert "- [ ] " + STEP in (tdd / "issue-12.md").read_text()


def test_4966_a_red_setup_of_another_step_after_the_wait_record_keeps_it_and_resumes_at_verdict_green(green):
    tdd = green.wt / ".tdd"
    _wait_record_then_red_setup(tdd, "zero ⟦criterion 1⟧")
    code, out, err, fake = green()

    assert (code, fake.launched()) == (0, [])
    assert "- [x] " + STEP + " ⟂ refactor pending" in (tdd / "issue-12.md").read_text()
