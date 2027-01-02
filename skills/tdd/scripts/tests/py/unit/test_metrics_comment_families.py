"""In-process cases for veri/metrics.py: the comment family table."""
import importlib
import json

import pytest
from metrics_support import (
    ONE_STEP,
    no_records_on_origin,  # noqa: F401
    render,
    table,
    write_log,
)


@pytest.fixture
def metrics():
    return importlib.import_module("veri.metrics")


def test_the_report_gives_the_conductor_turns_and_output_tokens_spent_composing_each_comment_family(tmp_path, monkeypatch, capsys, metrics):
    write_log(tmp_path, ONE_STEP)

    def turn(output_tokens, body=None):
        content = [{"type": "text", "text": "working"}]
        if body is not None:
            content.append({"type": "tool_use", "name": "Bash",
                            "input": {"command": "gh issue comment 108 --body '%s'" % body}})
        return {"type": "assistant", "message": {"usage": {"input_tokens": 10, "output_tokens": output_tokens},
                                                 "content": content}}

    records = [{"type": "system", "subtype": "init"},
               turn(100, "🟢 Green: step 1"),
               turn(40, "🟢 Green: step 2"),
               turn(7),
               turn(25, "🔎 verify-green: PASS"),
               turn(30, "🟢 Green: step 3 🔎 verify-green: PASS"),
               turn(60, "⛔ Bailed: stuck"),
               {"type": "result", "total_cost_usd": 1.0, "num_turns": 6}]
    (tmp_path / ".tdd" / "conductor-108.log").write_text("".join(json.dumps(r) + "\n" for r in records))
    monkeypatch.chdir(tmp_path)

    out = render(metrics, capsys)

    rows = {row["family"]: (row["turns"], row["output tokens"])
            for row in table(out, "#### Conductor comments, by family")}
    assert list(rows) == ["✅ Step done", "✅ Done", "🔴 Red", "🟢 Green", "🛠️ Refactor", "🔎 verify-green",
                          "🔎 verify-refactor", "🔎 verify-<phase> (revised)", "🗺️ Plan", "🗺️ verify-plan",
                          "▶️ Resuming", "⛔ Bailed", "⏹️ Stopped", "Total"]
    assert (rows["🟢 Green"], rows["🔎 verify-green"], rows["⛔ Bailed"], rows["✅ Done"], rows["Total"]) == (
        ("3", "170"), ("2", "55"), ("1", "60"), ("0", "0"), ("5", "255"))


def test_a_revised_verify_comment_counts_only_in_the_revised_family_and_a_verify_red_comment_in_the_red_family(tmp_path, monkeypatch, capsys, metrics):
    write_log(tmp_path, ONE_STEP)

    def turn(output_tokens, body, content_head=()):
        content = list(content_head) + [{"type": "tool_use", "name": "Bash",
                                         "input": {"command": "gh issue comment 108 --body '%s'" % body}}]
        return {"type": "assistant", "message": {"usage": {"input_tokens": 10, "output_tokens": output_tokens},
                                                 "content": content}}

    records = [{"type": "system", "subtype": "init"},
               turn(30, "🔎 verify-green (revised): PASS", content_head=["stray text block"]),
               turn(20, "🔎 verify-refactor (revised): PASS"),
               turn(11, "🔎 verify-red: PASS"),
               {"type": "result", "total_cost_usd": 1.0, "num_turns": 3}]
    (tmp_path / ".tdd" / "conductor-108.log").write_text("".join(json.dumps(r) + "\n" for r in records))
    monkeypatch.chdir(tmp_path)

    out = render(metrics, capsys)

    rows = {row["family"]: (row["turns"], row["output tokens"])
            for row in table(out, "#### Conductor comments, by family")}
    assert (rows["🔎 verify-<phase> (revised)"], rows["🔎 verify-green"], rows["🔎 verify-refactor"],
            rows["🔴 Red"]) == (("2", "50"), ("0", "0"), ("0", "0"), ("1", "11"))


def test_the_comment_family_table_prices_each_families_output_tokens_at_the_output_rate_of_the_model_of_each_turn(tmp_path, monkeypatch, capsys, metrics):
    write_log(tmp_path, ONE_STEP)

    def turn(model, output_tokens, body):
        return {"type": "assistant", "message": {"model": model, "usage": {"input_tokens": 10, "output_tokens": output_tokens},
                                                 "content": [{"type": "tool_use", "name": "Bash",
                                                              "input": {"command": "gh issue comment 108 --body '%s'" % body}}]}}

    prices = importlib.import_module("prices").PRICES
    monkeypatch.setitem(prices, "claude-dear-1", dict(prices["claude-opus-5-5"], output=75.00))
    records = [{"type": "system", "subtype": "init"},
               turn("claude-dear-1", 100000, "🟢 Green: step 1"),
               turn("claude-opus-5-5", 50000, "🟢 Green: step 2"),
               turn("claude-opus-5-5", 20000, "🔎 verify-green: PASS"),
               {"type": "result", "total_cost_usd": 1.0, "num_turns": 3}]
    (tmp_path / ".tdd" / "conductor-108.log").write_text("".join(json.dumps(r) + "\n" for r in records))
    monkeypatch.chdir(tmp_path)

    out = render(metrics, capsys)

    rows = {row["family"]: row["dollars"] for row in table(out, "#### Conductor comments, by family")}
    assert (rows["🟢 Green"], rows["🔎 verify-green"], rows["✅ Done"]) == ("$8.50", "$0.40", "$0.00")


def test_the_comment_family_table_prices_a_named_models_turn_and_leaves_a_turn_of_an_unpriced_model_out_of_the_dollars(tmp_path, monkeypatch, capsys, metrics):
    write_log(tmp_path, ONE_STEP)

    def turn(message_extra, output_tokens, body):
        return {"type": "assistant", "message": dict(message_extra, usage={"input_tokens": 10, "output_tokens": output_tokens},
                                                     content=[{"type": "tool_use", "name": "Bash",
                                                               "input": {"command": "gh issue comment 108 --body '%s'" % body}}])}

    records = [{"type": "system", "subtype": "init"},
               turn({"model": "claude-opus-5-5"}, 10000, "🟢 Green: step 1"),
               turn({"model": "mystery-model-9"}, 10000, "🔎 verify-green: PASS"),
               {"type": "result", "total_cost_usd": 1.0, "num_turns": 2}]
    (tmp_path / ".tdd" / "conductor-108.log").write_text("".join(json.dumps(r) + "\n" for r in records))
    monkeypatch.chdir(tmp_path)

    out = render(metrics, capsys)

    rows = {row["family"]: (row["turns"], row["dollars"]) for row in table(out, "#### Conductor comments, by family")}
    assert (rows["🟢 Green"], rows["🔎 verify-green"]) == (("1", "$0.20"), ("1", "$0.00"))


def test_the_comment_family_table_counts_a_message_written_as_several_records_once_with_output_tokens_split_from_the_result_total(tmp_path, monkeypatch, capsys, metrics):
    write_log(tmp_path, ONE_STEP)

    def record(message_id, body=None):
        content = [{"type": "text", "text": "working"}]
        if body is not None:
            content.append({"type": "tool_use", "name": "Bash",
                            "input": {"command": "gh issue comment 108 --body '%s'" % body}})
        return {"type": "assistant", "message": {"id": message_id, "usage": {"input_tokens": 10, "output_tokens": 1},
                                                 "content": content}}

    records = [{"type": "system", "subtype": "init"},
               record("msg_a", "🟢 Green: step 1"), record("msg_a", "🟢 Green: step 1"), record("msg_a", "🟢 Green: step 1"),
               record("msg_b"),
               record("msg_c", "🔎 verify-green: PASS"), record("msg_c", "🔎 verify-green: PASS"),
               {"type": "result", "total_cost_usd": 1.0, "num_turns": 3, "usage": {"output_tokens": 300}}]
    (tmp_path / ".tdd" / "conductor-108.log").write_text("".join(json.dumps(r) + "\n" for r in records))
    monkeypatch.chdir(tmp_path)

    out = render(metrics, capsys)

    rows = {row["family"]: (row["turns"], row["output tokens"])
            for row in table(out, "#### Conductor comments, by family")}
    assert (rows["🟢 Green"], rows["🔎 verify-green"]) == (("1", "100"), ("1", "100"))


def test_the_comment_family_table_counts_turns_of_a_transcript_with_no_result_record_with_each_turns_own_output_tokens(tmp_path, monkeypatch, capsys, metrics):
    write_log(tmp_path, ONE_STEP)

    def record(message_id, output_tokens, body):
        return {"type": "assistant", "message": {"id": message_id, "usage": {"input_tokens": 10, "output_tokens": output_tokens},
                                                 "content": [{"type": "tool_use", "name": "Bash",
                                                              "input": {"command": "gh issue comment 108 --body '%s'" % body}}]}}

    records = [{"type": "system", "subtype": "init"},
               record("msg_a", 7, "🟢 Green: step 1"),
               record("msg_b", 5, "🔎 verify-green: PASS")]
    (tmp_path / ".tdd" / "conductor-108.log").write_text("".join(json.dumps(r) + "\n" for r in records))
    monkeypatch.chdir(tmp_path)

    out = render(metrics, capsys)

    rows = {row["family"]: (row["turns"], row["output tokens"])
            for row in table(out, "#### Conductor comments, by family")}
    assert (rows["🟢 Green"], rows["🔎 verify-green"]) == (("1", "7"), ("1", "5"))


def test_the_comment_family_table_counts_a_comment_whose_tool_use_sits_only_in_a_later_record_of_its_message(tmp_path, monkeypatch, capsys, metrics):
    write_log(tmp_path, ONE_STEP)

    def record(content):
        return {"type": "assistant", "message": {"id": "msg_a", "usage": {"input_tokens": 10, "output_tokens": 1},
                                                 "content": content}}

    records = [{"type": "system", "subtype": "init"},
               record([{"type": "text", "text": "working"}]),
               record([{"type": "tool_use", "name": "Bash",
                        "input": {"command": "gh issue comment 108 --body '🟢 Green: step 1'"}}]),
               {"type": "result", "total_cost_usd": 1.0, "num_turns": 1, "usage": {"output_tokens": 100}}]
    (tmp_path / ".tdd" / "conductor-108.log").write_text("".join(json.dumps(r) + "\n" for r in records))
    monkeypatch.chdir(tmp_path)

    out = render(metrics, capsys)

    rows = {row["family"]: (row["turns"], row["output tokens"])
            for row in table(out, "#### Conductor comments, by family")}
    assert rows["🟢 Green"] == ("1", "100")


def test_the_comment_family_table_total_row_counts_a_comment_matching_two_families_once(tmp_path, monkeypatch, capsys, metrics):
    write_log(tmp_path, ONE_STEP)
    body = "🔴 Red: step 1 🔎 verify-red: PASS"
    records = [{"type": "system", "subtype": "init"},
               {"type": "assistant", "message": {"id": "msg_a", "usage": {"input_tokens": 10, "output_tokens": 1},
                                                 "content": [{"type": "tool_use", "name": "Bash",
                                                              "input": {"command": "gh issue comment 108 --body '%s'" % body}}]}},
               {"type": "result", "total_cost_usd": 1.0, "num_turns": 1, "usage": {"output_tokens": 100}}]
    (tmp_path / ".tdd" / "conductor-108.log").write_text("".join(json.dumps(r) + "\n" for r in records))
    monkeypatch.chdir(tmp_path)

    out = render(metrics, capsys)

    rows = {row["family"]: row["turns"] for row in table(out, "#### Conductor comments, by family")}
    assert rows.get("Total") == "1"


def test_issue_3288_a_later_record_of_a_message_id_after_the_result_that_flushed_its_turn_still_counts_its_comment_family(tmp_path, metrics):
    def record(content):
        return {"type": "assistant", "message": {"id": "m1", "content": content, "usage": {"output_tokens": 10}}}

    comment = [{"type": "tool_use", "name": "Bash", "input": {"command": "gh issue comment 1 --body '🟢 Green'"}}]
    records = [record([]), {"type": "result", "usage": {"output_tokens": 10}}, record(comment)]
    (tmp_path / "conductor-108.log").write_text("".join(json.dumps(r) + "\n" for r in records))

    _, turn_rows = metrics.conductor_sessions("108", str(tmp_path / "events.jsonl"))

    assert turn_rows.families["🟢 Green"][0] == 1


def test_issue_3288_a_later_record_after_the_flushing_result_counts_a_new_family_once_and_a_repeated_family_not_again(tmp_path, metrics):
    def record(command):
        content = [{"type": "tool_use", "name": "Bash", "input": {"command": command}}]
        return {"type": "assistant", "message": {"id": "m1", "content": content, "usage": {"output_tokens": 10}}}

    green = "gh issue comment 1 --body '🟢 Green'"
    red = "gh issue comment 1 --body '🔴 Red'"
    records = [record(green), {"type": "result", "usage": {"output_tokens": 10}}, record(green + "; " + red)]
    (tmp_path / "conductor-108.log").write_text("".join(json.dumps(r) + "\n" for r in records))

    _, turn_rows = metrics.conductor_sessions("108", str(tmp_path / "events.jsonl"))

    assert turn_rows.families["🔴 Red"][0] == 1
    assert turn_rows.families["🟢 Green"][0] == 1


def test_issue_3288_a_message_id_reused_in_the_next_session_counts_as_a_new_turn_while_a_duplicate_inside_an_open_turn_merges(tmp_path, metrics):
    def record(message_id, command=None):
        content = [] if command is None else [{"type": "tool_use", "name": "Bash", "input": {"command": command}}]
        return {"type": "assistant", "message": {"id": message_id, "model": "claude-opus-5-5", "content": content, "usage": {"output_tokens": 10}}}

    result = {"type": "result", "usage": {"output_tokens": 10}}
    green = "gh issue comment 1 --body '🟢 Green'"
    red = "gh issue comment 1 --body '🔴 Red'"
    records = [record("m1"), result, record("m1", green), result,
               record("m2"), record("m2", red), result]
    (tmp_path / "conductor-108.log").write_text("".join(json.dumps(r) + "\n" for r in records))

    _, turn_rows = metrics.conductor_sessions("108", str(tmp_path / "events.jsonl"))

    assert len(turn_rows) == 3
    assert [row[0] for row in turn_rows] == ["1", "2", "3"]
    assert all(row[1].startswith("$") for row in turn_rows)
    assert turn_rows.families["🟢 Green"][0] == 1
    assert turn_rows.families["🔴 Red"][0] == 1
    assert turn_rows.families["Total"][0] == 2


def test_issue_3288_a_reused_id_carrying_comment_names_opens_a_new_turn_while_a_later_name_less_record_of_a_flushed_id_is_a_duplicate(tmp_path, metrics):
    def record(command=None):
        content = [] if command is None else [{"type": "tool_use", "name": "Bash", "input": {"command": command}}]
        return {"type": "assistant", "message": {"id": "m1", "model": "claude-opus-5-5", "content": content, "usage": {"output_tokens": 10}}}

    result = {"type": "result", "usage": {"output_tokens": 10}}
    green = "gh issue comment 1 --body '🟢 Green'"
    red = "gh issue comment 1 --body '🔴 Red'"
    records = [record(green), result, record(red), result, record(), result]
    (tmp_path / "conductor-108.log").write_text("".join(json.dumps(r) + "\n" for r in records))

    _, turn_rows = metrics.conductor_sessions("108", str(tmp_path / "events.jsonl"))

    assert len(turn_rows) == 2
    assert all(row[1].startswith("$") for row in turn_rows)
    assert turn_rows.families["🟢 Green"][0] == 1
    assert turn_rows.families["🔴 Red"][0] == 1


def test_issue_3288_a_reused_id_with_the_same_comment_names_opens_a_new_turn_while_a_later_name_less_record_of_it_stays_a_duplicate(tmp_path, metrics):
    def record(command=None):
        content = [] if command is None else [{"type": "tool_use", "name": "Bash", "input": {"command": command}}]
        return {"type": "assistant", "message": {"id": "m1", "content": content, "usage": {"output_tokens": 10}}}

    result = {"type": "result", "usage": {"output_tokens": 10}}
    green = "gh issue comment 1 --body '🟢 Green'"
    records = [record(green), result, record(green), result, record(), result]
    (tmp_path / "conductor-108.log").write_text("".join(json.dumps(r) + "\n" for r in records))

    _, turn_rows = metrics.conductor_sessions("108", str(tmp_path / "events.jsonl"))

    assert len(turn_rows) == 2
    assert turn_rows.families["🟢 Green"][0] == 2


def test_issue_3288_a_reused_name_less_id_opens_a_new_turn_of_its_own_session(tmp_path, metrics):
    record = {"type": "assistant", "message": {"id": "m1", "model": "claude-opus-5-5", "content": [], "usage": {"output_tokens": 10}}}
    result = {"type": "result", "usage": {"output_tokens": 10}}
    records = [record, result, record, result]
    (tmp_path / "conductor-108.log").write_text("".join(json.dumps(r) + "\n" for r in records))

    _, turn_rows = metrics.conductor_sessions("108", str(tmp_path / "events.jsonl"))

    assert len(turn_rows) == 2
    assert all(row[1].startswith("$") for row in turn_rows)
