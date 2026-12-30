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



def test_6623_a_conductor_turn_whose_record_names_no_model_is_counted_as_unpriced_and_its_open_session_carries_no_dollars(
        tmp_path):
    usage = {"input_tokens": 100, "cache_read_input_tokens": 200, "cache_creation_input_tokens": 300,
             "output_tokens": 400}
    record = {"type": "assistant", "session_id": "s", "message": {"id": "msg_1", "content": [], "usage": usage}}
    (tmp_path / "conductor-9.log").write_text(json.dumps(record) + "\n")

    sessions, turn_rows = sessions_module().conductor_sessions("9", str(tmp_path / "events.jsonl"))

    assert list(turn_rows) == [["1", "unpriced", "600"]]
    assert turn_rows.session_contexts == [[600]]
    assert sessions == [{"total_cost_usd": None, "num_turns": 1, "open": True, "session_id": "s"}]


def test_6623_a_conductor_turn_of_an_opus_model_the_table_does_not_name_is_counted_as_unpriced_and_its_open_session_carries_no_dollars(
        tmp_path):
    usage = {"input_tokens": 100, "cache_read_input_tokens": 200, "cache_creation_input_tokens": 300,
             "output_tokens": 400}
    record = {"type": "assistant", "session_id": "s",
              "message": {"id": "msg_1", "model": "claude-opus-4", "content": [], "usage": usage}}
    (tmp_path / "conductor-9.log").write_text(json.dumps(record) + "\n")

    sessions, turn_rows = sessions_module().conductor_sessions("9", str(tmp_path / "events.jsonl"))

    assert list(turn_rows) == [["1", "unpriced", "600"]]
    assert sessions == [{"total_cost_usd": None, "num_turns": 1, "open": True, "session_id": "s"}]
