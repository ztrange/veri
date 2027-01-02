"""In-process cases for veri/step_close.py: criterion ticks queued while GitHub is down or limited (#4803, #6331)."""
import importlib
import os

import pytest
from step_close_support import Fake, _queued, make_close


@pytest.fixture
def close(monkeypatch, run_cli, tmp_path):
    return make_close(monkeypatch, run_cli, tmp_path)


def test_4803_with_the_outage_file_each_finished_criterion_is_queued_as_a_tick_without_reading_the_body(close, tmp_path):
    (tmp_path / ".tdd" / "github-outage").write_text("")

    code, out, err, fake = close(step="one thing works ⟦criterion 1⟧ ⟦criterion 3⟧")

    assert code == 0, out
    assert not {"gh", "tick-issue-criterion.sh"} & set(fake.names())
    assert _queued(tmp_path) == [("tick", "12", 1), ("tick", "12", 3)]
    assert fake.call("event.sh", "step-done")


def test_4803_a_body_read_that_gets_no_answer_with_no_incident_still_stops_at_6_with_2(close, tmp_path, monkeypatch):
    monkeypatch.setattr(importlib.import_module("veri.github_queue"), "incident", lambda: False)

    code, out, err, fake = close(answers={("gh", None): (2, "")})

    assert (code, fake.names()[-1]) == (2, "gh")
    assert not (tmp_path / ".tdd" / "github-queue").exists()


def test_4803_a_body_read_refused_with_exit_1_during_an_incident_begun_after_the_up_front_check_still_stops_at_6(
        close, tmp_path, monkeypatch):
    monkeypatch.setattr(importlib.import_module("veri.github_queue"), "incident", iter([False, True]).__next__)

    code, out, err, fake = close(answers={("gh", None): (1, "")})

    assert (code, fake.names()[-1]) == (1, "gh")
    assert not (tmp_path / ".tdd" / "github-queue").exists()


@pytest.mark.parametrize("refused, inner, github_calls", [
    ("gh", 1, ["gh"]),
    ("tick-issue-criterion.sh", 2, ["gh", "tick-issue-criterion.sh"]),
], ids=["body-read", "tick"])
def test_6331_a_tick_refused_by_a_rate_limit_queues_it_and_every_later_one_holds_the_queue_and_marks_step_done(
        close, tmp_path, refused, inner, github_calls):
    class RateLimited(Fake):
        def __call__(self, name, *args, **kw):
            answer = super().__call__(name, *args, **kw)
            if os.path.basename(name) == refused:
                return inner, "", "gh: You have exceeded a secondary rate limit (HTTP 403)\n"
            return answer

    code, out, err, fake = close(step="one thing works ⟦criterion 1⟧ ⟦criterion 3⟧", fake=RateLimited())

    assert code == 0, out
    assert [name for name in fake.names() if name in ("gh", "tick-issue-criterion.sh")] == github_calls
    assert _queued(tmp_path) == [("tick", "12", 1), ("tick", "12", 3)]
    assert importlib.import_module("veri.github_queue").on_hold(str(tmp_path))
    assert fake.call("event.sh", "step-done")


def test_6331_while_the_queue_hold_is_on_each_finished_criterion_is_queued_as_a_tick_with_no_github_call(
        close, tmp_path):
    (tmp_path / ".tdd").mkdir(exist_ok=True)
    importlib.import_module("veri.github_queue").hold_queue(str(tmp_path))

    code, out, err, fake = close(step="one thing works ⟦criterion 1⟧ ⟦criterion 3⟧")

    assert code == 0, out
    assert [name for name in fake.names() if name in ("gh", "tick-issue-criterion.sh")] == []
    assert _queued(tmp_path) == [("tick", "12", 1), ("tick", "12", 3)]


def test_4803_during_an_incident_with_no_outage_file_each_finished_criterion_is_queued_without_reading_the_body(
        close, tmp_path, monkeypatch):
    monkeypatch.setattr(importlib.import_module("veri.github_queue"), "incident", lambda: True)

    code, out, err, fake = close(step="one thing works ⟦criterion 1⟧ ⟦criterion 3⟧")

    assert code == 0, out
    assert not {"gh", "tick-issue-criterion.sh"} & set(fake.names())
    assert _queued(tmp_path) == [("tick", "12", 1), ("tick", "12", 3)]


def test_4803_criteria_after_an_incident_caught_mid_close_are_queued_without_another_body_read(
        close, tmp_path, monkeypatch):
    answers = iter([False])
    monkeypatch.setattr(importlib.import_module("veri.github_queue"), "incident", lambda: next(answers, True))

    code, out, err, fake = close(step="one thing works ⟦criterion 1⟧ ⟦criterion 3⟧", answers={("gh", None): (2, "")})

    assert code == 0, out
    assert fake.names().count("gh") == 1
    assert _queued(tmp_path) == [("tick", "12", 1), ("tick", "12", 3)]


def test_4803_a_close_asks_whether_github_is_down_once_however_many_criteria_finished(close, tmp_path, monkeypatch):
    queue = importlib.import_module("veri.github_queue")
    asked = []
    monkeypatch.setattr(queue, "down", lambda top: asked.append(top) or False)

    code, out, err, fake = close(step="one thing works ⟦criterion 1⟧ ⟦criterion 3⟧")

    assert code == 0, out
    assert len(asked) == 1
    assert fake.names().count("tick-issue-criterion.sh") == 2
