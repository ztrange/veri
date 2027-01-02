"""In-process cases for veri/step_close.py: the mirror and criterion ticks after the push (#4029, #4481)."""
import pytest
from step_close_support import BODY, STEP, make_close


@pytest.fixture
def close(monkeypatch, run_cli, tmp_path):
    return make_close(monkeypatch, run_cli, tmp_path)


def test_4029_after_the_push_it_mirrors_the_step_ticks_its_finished_criterion_and_marks_step_done(close):
    code, out, err, fake = close()

    made = [(c[0], c[1]) for c in fake.calls if c[0] != "stop-requested.sh"]
    tail = made[next(i for i, c in enumerate(made) if c[0] == "event.sh" and c[1][:1] == ("stage-end",)) + 1:]
    assert tail[:6] == [("comment.sh", ("12", "step-done")), ("criterion-finished.sh", ("1",)),
                        ("gh", ("api", "repos/{owner}/{repo}/issues/12", "-q", ".body")),
                        ("ledger-steps.sh", ("criterion", "1")), ("tick-issue-criterion.sh", ("12", "one thing works")),
                        ("ledger-steps.sh", ("last-done",))]
    assert tail[6] == ("event.sh", ("step-done",))
    assert fake.call("criterion-finished.sh")[4]["stdin"] == (close.wt / ".tdd" / "issue-12.md").read_text()
    assert fake.call("criterion-finished.sh")[4]["err"] == ".tdd/criterion-finished.err"
    assert fake.call("ledger-steps.sh", "criterion")[4]["stdin"] == BODY
    done = fake.call("event.sh", "step-done")[3]
    assert (done["VERI_ISSUE"], done["VERI_ACTOR"], done["VERI_STEP"]) == ("12", "conductor", STEP)


def test_4029_a_criterion_not_yet_finished_ticks_nothing(close):
    code, out, err, fake = close(answers={("criterion-finished.sh", None): (3, "")})

    assert code == 0
    assert "tick-issue-criterion.sh" not in fake.names() and "gh" not in fake.names()


def test_4481_an_already_ticked_criterion_still_marks_step_done_and_exits_0(close):
    code, out, err, fake = close(answers={("tick-issue-criterion.sh", None): (3, "")})

    assert code == 0, out
    assert ("event.sh", ("step-done",)) in [(c[0], c[1]) for c in fake.calls]


def test_4481_a_tick_issue_criterion_exit_1_stops_at_6_with_1_before_the_step_done_mark(close):
    code, out, err, fake = close(answers={("tick-issue-criterion.sh", None): (1, "")})

    assert (code, out.splitlines()[-1].split(" 12 ")[0]) == (1, "stopped at 6 tick-issue-criterion.sh")
    assert ("event.sh", ("step-done",)) not in [(c[0], c[1]) for c in fake.calls]


def test_4481_a_tick_issue_criterion_exit_2_stops_at_6_with_2_before_the_step_done_mark(close):
    code, out, err, fake = close(answers={("tick-issue-criterion.sh", None): (2, "")})

    assert (code, out.splitlines()[-1].split(" 12 ")[0]) == (2, "stopped at 6 tick-issue-criterion.sh")
    assert ("event.sh", ("step-done",)) not in [(c[0], c[1]) for c in fake.calls]


@pytest.mark.parametrize("inner", [1, 2])
def test_4029_an_unreadable_criterion_stops_it_with_its_code_before_the_step_done_mark(close, inner):
    code, out, err, fake = close(answers={("criterion-finished.sh", None): (inner, "")})

    assert (code, out.splitlines()[-1]) == (inner, "stopped at 6 criterion-finished.sh 1 2> .tdd/criterion-finished.err exit %d" % inner)
    assert fake.calls[-1][0] == "criterion-finished.sh"


def test_4029_a_step_with_no_criterion_asks_nothing(close):
    code, out, err, fake = close(step="one thing works")

    assert code == 0
    assert not {"criterion-finished.sh", "tick-issue-criterion.sh", "gh"} & set(fake.names())
    assert "event.sh" in fake.names()[fake.names().index("comment.sh"):]


def test_4029_a_step_with_two_criteria_asks_each_in_order(close):
    code, out, err, fake = close(step="one thing works ⟦criterion 1⟧ ⟦criterion 3⟧")

    assert [c[1] for c in fake.calls if c[0] == "criterion-finished.sh"] == [("1",), ("3",)]
