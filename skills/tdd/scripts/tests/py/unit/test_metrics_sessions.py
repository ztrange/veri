"""veri/metrics_sessions.py: the guards the split moved out of metrics.py."""
import importlib
import json

import pytest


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


def read_one_turn(tmp_path, **message_fields):
    usage = {"input_tokens": 100, "cache_read_input_tokens": 200, "cache_creation_input_tokens": 300,
             "output_tokens": 400}
    record = {"type": "assistant", "session_id": "s",
              "message": {"id": "msg_1", "content": [], "usage": usage, **message_fields}}
    (tmp_path / "conductor-9.log").write_text(json.dumps(record) + "\n")
    return sessions_module().conductor_sessions("9", str(tmp_path / "events.jsonl"))


def test_6623_a_conductor_turn_whose_record_names_no_model_is_counted_as_unpriced_and_its_open_session_carries_no_dollars(
        tmp_path):
    sessions, turn_rows = read_one_turn(tmp_path)

    assert list(turn_rows) == [["1", "unpriced", "600"]]
    assert turn_rows.session_contexts == [[600]]
    assert sessions == [{"total_cost_usd": None, "num_turns": 1, "open": True, "session_id": "s"}]


def test_6623_a_conductor_turn_of_an_opus_model_the_table_does_not_name_is_counted_as_unpriced_and_its_open_session_carries_no_dollars(
        tmp_path):
    sessions, turn_rows = read_one_turn(tmp_path, model="claude-opus-4")

    assert list(turn_rows) == [["1", "unpriced", "600"]]
    assert sessions == [{"total_cost_usd": None, "num_turns": 1, "open": True, "session_id": "s"}]


def test_each_record_takes_the_object_of_every_line_in_the_order_of_the_lines():
    taken = []

    importlib.import_module("veri.conductor_records").each_record(['{"n": 1}', '{"n": 2}'], taken.append)

    assert taken == [{"n": 1}, {"n": 2}]


def test_each_record_skips_a_line_that_is_not_json_and_still_takes_the_line_after_it():
    taken = []

    importlib.import_module("veri.conductor_records").each_record(['{"n": 1}', '{"n": 2', '{"n": 3}'], taken.append)

    assert taken == [{"n": 1}, {"n": 3}]


@pytest.mark.parametrize("line", ["[1, 2]", "7", '"text"', "null"], ids=["list", "number", "string", "null"])
def test_each_record_never_takes_a_line_that_is_json_but_no_object_and_still_takes_the_object_after_it(line):
    taken = []

    importlib.import_module("veri.conductor_records").each_record([line, '{"n": 2}'], taken.append)

    assert taken == [{"n": 2}]


def test_each_record_still_takes_the_next_object_when_take_raises_a_value_error_on_one():
    taken = []

    def take(record):
        taken.append(record)
        if record["n"] == 1:
            raise ValueError("cost is not a number")

    importlib.import_module("veri.conductor_records").each_record(['{"n": 1}', '{"n": 2}'], take)

    assert taken == [{"n": 1}, {"n": 2}]
