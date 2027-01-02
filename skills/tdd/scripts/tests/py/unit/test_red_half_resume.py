"""In-process cases for veri/red_half.py called again on a saved wait record or after a revised pass (#4026, #5517)."""
import json

import pytest
from red_half_support import STEP, _pid, make_red


@pytest.fixture
def red(monkeypatch, run_cli, tmp_path):
    """The shared red runner (red_half_support.make_red) for this file's cases."""
    return make_red(monkeypatch, run_cli, tmp_path)


@pytest.mark.parametrize("leaf", ["develop-red", "verdict-red"])
def test_4026_a_wait_whose_slice_ran_out_exits_3_on_a_waiting_on_line(red, leaf):
    code, out, err, fake = red(answers={("wait-leaf.sh", leaf): (3, "")})

    assert (code, out.splitlines()[-1]) == (3, "waiting on " + leaf)
    assert not (red.wt / ".tdd" / "issue-12-red-half").exists()


def test_4026_called_again_after_a_develop_red_wait_it_only_waits_again_then_goes_on(red):
    _pid(red, "111\nTue Nov 17 07:00:00 2026\n")
    first = red(answers={("wait-leaf.sh", "develop-red"): (3, ""), ("refresh-spec.sh", None): (2, "")})[0]
    code, out, err, fake = red()

    assert (first, code) == (3, 0)
    assert fake.calls[0][:2] == ("wait-leaf.sh", ("develop-red",))
    assert fake.launched() == ["verdict-red"]
    assert "refresh-spec.sh" not in fake.names()
    assert "capture" in (red.wt / ".tdd" / "red-half-note.md").read_text()


def test_4026_called_again_after_a_verdict_red_wait_it_only_waits_again_then_records_and_comments(red):
    _pid(red, "111\nTue Nov 17 07:00:00 2026\n")
    first = red(answers={("wait-leaf.sh", "verdict-red"): (3, "")})[0]
    code, out, err, fake = red()

    assert (first, code) == (3, 0)
    assert [c[0] for c in fake.calls[:3]] == ["wait-leaf.sh", "step-cost.sh", "step-budget.sh"]
    assert fake.calls[0][1] == ("verdict-red",)
    assert fake.launched() == []
    assert [c[1][1] for c in fake.calls if c[0] == "comment.sh"] == ["red", "verify-red"]
    assert not (red.wt / ".tdd" / "issue-12-red-half-wait").exists()
    assert (red.wt / ".tdd" / "issue-12-red-half").read_text().startswith("step=" + STEP + "\ntest_path=tests/")


def test_5517_a_verdict_red_wait_record_saved_for_another_step_is_not_resumed_by_the_open_step(red):
    _pid(red, "111\nTue Nov 17 07:00:00 2026\n")
    (red.wt / ".tdd" / "issue-12-red-half-wait").write_text(json.dumps({
        "conductor": {"pid": "111", "started": "Tue Nov 17 07:00:00 2026"}, "at": "verdict-red", "step": "an earlier step",
        "values": {"test_path": "tests/test_old.py", "target_test": "tests/test_old.py::test_old", "revised": True}}))
    code, out, err, fake = red(answers={("wait-leaf.sh", "develop-red"): (3, "")})

    assert fake.launched() == ["develop-red"]
    assert [c[1][:1] for c in fake.calls if c[0] == "wait-leaf.sh"] == [("develop-red",)]


def test_5517_a_stale_revised_record_for_another_step_does_not_skip_the_open_steps_frozen_tests_record(red):
    _pid(red, "111\nTue Nov 17 07:00:00 2026\n")
    (red.wt / ".tdd" / "issue-12-red-half-wait").write_text(json.dumps({
        "conductor": {"pid": "111", "started": "Tue Nov 17 07:00:00 2026"}, "at": "verdict-red", "step": "an earlier step",
        "values": {"test_path": "tests/test_old.py", "target_test": "tests/test_old.py::test_old", "revised": True}}))
    code, out, err, fake = red()

    assert fake.launched() == ["develop-red", "verdict-red"]
    records = [c[1] for c in fake.calls if c[0] == "tests-frozen.sh" and c[1][:1] == ("record",)]
    assert [r[:3] for r in records] == [("record", "--step", STEP)]


def test_5517_a_verdict_red_wait_record_red_half_left_for_one_step_is_not_resumed_by_the_next_step(red):
    _pid(red, "111\nTue Nov 17 07:00:00 2026\n")
    first = red(answers={("wait-leaf.sh", "verdict-red"): (3, "")})[0]
    (red.wt / ".tdd" / "issue-12.md").write_text(
        "# Plan for #12\n\n- [x] zero ⟦criterion 1⟧\n- [x] %s\n- [ ] two ⟦criterion 2⟧\n" % STEP)
    code, out, err, fake = red(answers={("wait-leaf.sh", "develop-red"): (3, "")})

    assert fake.launched() == ["develop-red"]
    assert [c[1][:1] for c in fake.calls if c[0] == "wait-leaf.sh"] == [("develop-red",)]
    assert (first, code) == (3, 3)


def test_5517_a_develop_red_wait_record_red_half_left_for_one_step_is_not_resumed_by_the_next_step(red):
    _pid(red, "111\nTue Nov 17 07:00:00 2026\n")
    first = red(answers={("wait-leaf.sh", "develop-red"): (3, "")})[0]
    (red.wt / ".tdd" / "issue-12.md").write_text(
        "# Plan for #12\n\n- [x] zero ⟦criterion 1⟧\n- [x] %s\n- [ ] two ⟦criterion 2⟧\n" % STEP)
    code, out, err, fake = red(answers={("wait-leaf.sh", "develop-red"): (3, "")})

    assert fake.launched() == ["develop-red"]
    assert (first, code) == (3, 3)


def test_4026_the_wait_record_names_the_conductor_by_the_pid_and_start_time_its_pid_file_held(red):
    _pid(red, "111\nTue Nov 17 07:00:00 2026\n")
    red(answers={("wait-leaf.sh", "develop-red"): (3, "")})

    record = json.loads((red.wt / ".tdd" / "issue-12-red-half-wait").read_text())
    assert (record["conductor"], record["at"]) == ({"pid": "111", "started": "Tue Nov 17 07:00:00 2026"},
                                                   "develop-red")


@pytest.mark.parametrize("second", ["222\nTue Nov 17 07:00:00 2026\n", "111\nTue Nov 17 08:00:00 2026\n", None],
                         ids=["another pid", "another start time", "no pid file"])
def test_4026_called_under_another_conductor_it_discards_the_record_and_starts_from_its_first_call(red, second):
    _pid(red, "111\nTue Nov 17 07:00:00 2026\n")
    red(answers={("wait-leaf.sh", "verdict-red"): (3, "")})
    if second is None:
        (red.wt / ".tdd" / "conductor.pid").unlink()
    else:
        _pid(red, second)
    code, out, err, fake = red()

    assert (code, fake.calls[0][:2]) == (0, ("refresh-spec.sh", ("12", ".tdd/issue-12-spec.md")))


@pytest.mark.parametrize("at", ["verdict-red", "skipped"])
def test_re_entered_after_a_revised_pass_it_finishes_once_without_a_second_verify_comment_or_record_4433(red, at):
    """PRD 038.9 RVS5: revise.sh re-saved the wait (`revised`) after posting verify-revised and recording the frozen
    tests and red-setup on the revised report, so red-half's finish posts no verify-red and records neither again."""
    values = {"refresh": 0, "test_path": "tests/test_a.py", "target_test": "tests/test_a.py::test_one",
              "revised": True}
    if at == "skipped":
        values["posted"] = True
    (red.wt / ".tdd" / "issue-12-red-half-wait").write_text(json.dumps({"conductor": None, "at": at,
                                                                         "values": values}))
    code, out, err, fake = red()

    assert (code, fake.launched()) == (0, [])
    assert [c[1][1] for c in fake.calls if c[0] == "comment.sh"] == ["red"]
    assert not {"tests-frozen.sh", "red-setup.sh"} & set(fake.names())
    assert (red.wt / ".tdd" / "issue-12-red-half").read_text().splitlines()[0] == "step=" + STEP


def test_re_entered_with_no_refresh_value_it_still_finishes_4433(red):
    """Review of #4437: a revise whose rejected record was dropped (another conductor's, FC7) re-saves red-half's wait
    without the `refresh` its own develop wrote, and finish still posts the Red comment, with no refresh note."""
    (red.wt / ".tdd" / "issue-12-red-half-wait").write_text(json.dumps({
        "conductor": None, "at": "verdict-red",
        "values": {"test_path": "tests/test_a.py", "target_test": "tests/test_a.py::test_one", "revised": True}}))
    code, out, err, fake = red()

    assert (code, [c[1][1] for c in fake.calls if c[0] == "comment.sh"]) == (0, ["red"]), out
    assert (red.wt / ".tdd" / "red-half-note.md").read_text() == "Prediction matched: verify-red judged the test.\n"
