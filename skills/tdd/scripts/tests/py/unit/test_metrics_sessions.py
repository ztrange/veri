"""veri/metrics_sessions.py: the guards the split moved out of metrics.py."""
import importlib
import json


def sessions_module():
    return importlib.import_module("veri.metrics_sessions")


def test_an_unreadable_timestamp_is_no_moment_and_a_readable_one_is_epoch_seconds():
    moment = sessions_module().moment
    assert moment("not a timestamp") is None
    assert moment("2026-11-06T12:00:00+00:00") == 1793966400.0


def test_a_log_line_that_is_json_but_no_object_is_skipped_and_the_sessions_around_it_are_read(tmp_path):
    result = {"type": "result", "session_id": "s", "total_cost_usd": 1.5, "num_turns": 1}
    (tmp_path / "conductor-9.log").write_text("[1, 2]\n7\n" + json.dumps(result) + "\n")
    sessions, _turn_rows = sessions_module().conductor_sessions("9", str(tmp_path / "events.jsonl"))
    assert [s["total_cost_usd"] for s in sessions] == [1.5]


def test_a_woken_session_reports_only_its_own_cost_as_the_delta_of_its_cumulative_total():
    earlier = {"session_id": "s", "total_cost_usd": 1.0, "num_turns": 2}
    sessions = [earlier]
    woken = {"type": "result", "session_id": "s", "total_cost_usd": 1.75, "num_turns": 1}
    session, record = sessions_module().result_session(woken, sessions, 1)
    assert sessions == []
    assert record["total_cost_usd"] == 0.75
    assert session["num_turns"] == 3
