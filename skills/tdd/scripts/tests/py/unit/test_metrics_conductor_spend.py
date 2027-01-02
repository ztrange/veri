"""In-process cases for veri/metrics.py: the conductor's own spending, its turns and its context lines."""
import importlib
import json
import re
from pathlib import Path

import pytest
from metrics_support import (
    ONE_STEP,
    cells,
    conductor,
    no_records_on_origin,  # noqa: F401
    render,
    write_log,
)


@pytest.fixture
def metrics():
    return importlib.import_module("veri.metrics")


def test_main_reports_the_conductor_total_dollars_and_turns_summed_over_every_session_of_its_stream_log(tmp_path, monkeypatch, capsys, metrics):
    write_log(tmp_path, ONE_STEP)
    sessions = [{"type": "system", "subtype": "init"},
                {"type": "result", "total_cost_usd": 1.25, "num_turns": 40},
                {"type": "system", "subtype": "init"},
                {"type": "result", "total_cost_usd": 2.5, "num_turns": 17}]
    (tmp_path / ".tdd" / "conductor-108.log").write_text("".join(json.dumps(r) + "\n" for r in sessions))
    monkeypatch.chdir(tmp_path)

    out = render(metrics, capsys)

    assert "Conductor own spending: $3.75 over 57 turns, in 2 sessions.\n" in out
    assert "spending is not in it" not in out


def test_issue_4599_a_session_woken_again_under_the_same_session_id_is_priced_at_its_last_cumulative_total_and_counted_once(tmp_path, monkeypatch, capsys, metrics):
    write_log(tmp_path, ONE_STEP)
    sessions = [{"type": "system", "subtype": "init", "session_id": "a"},
                {"type": "result", "session_id": "a", "total_cost_usd": 2.0, "num_turns": 30},
                {"type": "system", "subtype": "init", "session_id": "a"},
                {"type": "result", "session_id": "a", "total_cost_usd": 5.0, "num_turns": 8},
                {"type": "system", "subtype": "init", "session_id": "b"},
                {"type": "result", "session_id": "b", "total_cost_usd": 1.0, "num_turns": 4}]
    (tmp_path / ".tdd" / "conductor-108.log").write_text("".join(json.dumps(r) + "\n" for r in sessions))
    monkeypatch.chdir(tmp_path)

    out = render(metrics, capsys)

    assert "Conductor own spending: $6.00 over 42 turns, in 2 sessions.\n" in out


def test_issue_1868_a_report_with_a_conductor_session_lacking_a_result_record_says_its_own_spending_is_estimated_for_want_of_output_tokens(tmp_path, monkeypatch, capsys, metrics):
    write_log(tmp_path, ONE_STEP)
    turn = {"type": "assistant", "message": {"model": "claude-opus-5-5", "usage": {"input_tokens": 10, "output_tokens": 5}}}
    sessions = [{"type": "system", "subtype": "init"}, turn]
    (tmp_path / ".tdd" / "conductor-108.log").write_text("".join(json.dumps(r) + "\n" for r in sessions))
    monkeypatch.chdir(tmp_path)

    out = render(metrics, capsys)

    assert re.search(r"Conductor own spending: \$\d+\.\d\d over 1 turns, in 1 sessions[^\n]*\.\n", out)
    assert re.search(r"Conductor own spending[^\n]*\n[^\n]*estimated[^\n]*output tokens[^\n]*not yet known", out)


def test_main_counts_a_still_running_conductor_session_from_its_assistant_messages_and_their_usage(tmp_path, monkeypatch, capsys, metrics):
    write_log(tmp_path, ONE_STEP)
    turn = {"type": "assistant", "message": {"model": "claude-opus-5-5", "usage": {"input_tokens": 10, "output_tokens": 500,
                                                       "cache_read_input_tokens": 120000,
                                                       "cache_creation_input_tokens": 2000}}}
    sessions = [{"type": "system", "subtype": "init"},
                {"type": "result", "total_cost_usd": 1.25, "num_turns": 40},
                {"type": "system", "subtype": "init"}, turn, turn, turn]
    (tmp_path / ".tdd" / "conductor-108.log").write_text("".join(json.dumps(r) + "\n" for r in sessions))
    monkeypatch.chdir(tmp_path)

    out = render(metrics, capsys)

    assert re.search(r"Conductor own spending: \$1\.38 over 43 turns, in 2 sessions[^\n]*\.\n", out)


def test_main_counts_a_finished_conductor_session_once_from_its_result_record_and_not_again_from_its_assistant_messages(tmp_path, monkeypatch, capsys, metrics):
    write_log(tmp_path, ONE_STEP)
    turn = {"type": "assistant", "message": {"usage": {"input_tokens": 10, "output_tokens": 500,
                                                       "cache_read_input_tokens": 120000,
                                                       "cache_creation_input_tokens": 2000}}}
    sessions = [{"type": "system", "subtype": "init"}, turn, turn, turn,
                {"type": "result", "total_cost_usd": 1.25, "num_turns": 3}]
    (tmp_path / ".tdd" / "conductor-108.log").write_text("".join(json.dumps(r) + "\n" for r in sessions))
    monkeypatch.chdir(tmp_path)

    out = render(metrics, capsys)

    assert "Conductor own spending: $1.25 over 3 turns, in 1 sessions.\n" in out


def test_main_run_from_the_issue_worktree_finds_the_conductor_stream_log_the_launcher_wrote_under_the_primary_checkout(tmp_path, monkeypatch, capsys, metrics):
    worktree = tmp_path / ".tdd" / "wt" / "108"
    worktree.mkdir(parents=True)
    write_log(worktree, ONE_STEP)
    sessions = [{"type": "result", "total_cost_usd": 1.25, "num_turns": 40}]
    (tmp_path / ".tdd" / "conductor-108.log").write_text("".join(json.dumps(r) + "\n" for r in sessions))
    monkeypatch.chdir(worktree)

    out = render(metrics, capsys)

    assert "Conductor own spending: $1.25 over 40 turns, in 1 sessions.\n" in out


def test_main_run_from_the_issue_worktree_names_the_conductor_model_the_launcher_recorded_under_the_primary_checkout(tmp_path, monkeypatch, capsys, metrics):
    worktree = tmp_path / ".tdd" / "wt" / "108"
    worktree.mkdir(parents=True)
    write_log(worktree, ONE_STEP)
    sessions = [{"type": "result", "total_cost_usd": 1.25, "num_turns": 40}]
    (tmp_path / ".tdd" / "conductor-108.log").write_text("".join(json.dumps(r) + "\n" for r in sessions))
    (tmp_path / ".tdd" / "issue-108-conductor-model").write_text("sonnet\n")
    monkeypatch.chdir(worktree)

    out = render(metrics, capsys)

    line = next(line for line in out.splitlines() if line.startswith("Conductor own spending:"))
    assert "sonnet" in line


def test_main_lists_the_conductor_dollars_and_context_size_of_each_turn_in_turn_order_across_sessions(tmp_path, monkeypatch, capsys, metrics):
    write_log(tmp_path, ONE_STEP)
    usages = [{"input_tokens": 10, "cache_read_input_tokens": 120000, "cache_creation_input_tokens": 2000},
              {"input_tokens": 5, "cache_read_input_tokens": 160000, "cache_creation_input_tokens": 0},
              {"input_tokens": 0, "cache_read_input_tokens": 200000, "cache_creation_input_tokens": 0}]
    turns = [{"type": "assistant", "message": {"model": "claude-opus-5-5", "usage": usage}} for usage in usages]
    sessions = [{"type": "system", "subtype": "init"}, turns[0], turns[1],
                {"type": "result", "total_cost_usd": 0.46, "num_turns": 2},
                {"type": "system", "subtype": "init"}, turns[2],
                {"type": "result", "total_cost_usd": 0.3, "num_turns": 1}]
    (tmp_path / ".tdd" / "conductor-108.log").write_text("".join(json.dumps(r) + "\n" for r in sessions))
    monkeypatch.chdir(tmp_path)

    out = render(metrics, capsys)

    assert "\n#### Conductor per turn\n" in out
    assert cells(out, "#### Conductor per turn", ["dollars", "context"]) == {
        "1": ["$0.23", "122010"], "2": ["$0.23", "160005"], "3": ["$0.30", "200000"]}


def test_issue_1815_a_conductor_turn_with_both_one_hour_and_five_minute_cache_writes_prices_each_at_its_own_rate(tmp_path, monkeypatch, capsys, metrics):
    write_log(tmp_path, ONE_STEP)
    usage = {"input_tokens": 0, "output_tokens": 0, "cache_read_input_tokens": 0,
             "cache_creation_input_tokens": 2000000,
             "cache_creation": {"ephemeral_1h_input_tokens": 1000000, "ephemeral_5m_input_tokens": 1000000}}
    sessions = [{"type": "system", "subtype": "init"}, {"type": "assistant", "message": {"model": "claude-opus-5-5", "usage": usage}}]
    (tmp_path / ".tdd" / "conductor-108.log").write_text("".join(json.dumps(r) + "\n" for r in sessions))
    monkeypatch.chdir(tmp_path)

    out = render(metrics, capsys)

    assert cells(out, "#### Conductor per turn", ["dollars"]) == {"1": ["$13.00"]}
    line = next(line for line in out.splitlines() if line.startswith("Conductor own spending:"))
    assert re.fullmatch(r"Conductor own spending: \$13\.00 over 1 turns, in 1 sessions\W.*estimate\W*", line, re.I)


def test_issue_1815_a_conductor_turn_is_priced_from_the_price_table(tmp_path, monkeypatch, capsys, metrics):
    write_log(tmp_path, ONE_STEP)
    for rate, dollars in {"input": 1.0, "output": 2.0, "cache_read": 3.0, "cache_write_5m": 4.0, "cache_write_1h": 5.0}.items():
        monkeypatch.setitem(importlib.import_module("prices").PRICES["claude-opus-5-5"], rate, dollars)
    usage = {"input_tokens": 1000000, "cache_read_input_tokens": 1000000,
             "cache_creation_input_tokens": 2000000,
             "cache_creation": {"ephemeral_1h_input_tokens": 1000000, "ephemeral_5m_input_tokens": 1000000}}
    sessions = [{"type": "system", "subtype": "init"}, {"type": "assistant", "message": {"model": "claude-opus-5-5", "usage": usage}}]
    (tmp_path / ".tdd" / "conductor-108.log").write_text("".join(json.dumps(r) + "\n" for r in sessions))
    monkeypatch.chdir(tmp_path)

    out = render(metrics, capsys)

    assert cells(out, "#### Conductor per turn", ["dollars"]) == {"1": ["$13.00"]}


def test_main_says_the_conductor_spend_is_missing_rather_than_zero_when_neither_a_stream_log_nor_a_conductor_usage_event_exists(tmp_path, monkeypatch, capsys, metrics):
    write_log(tmp_path, ONE_STEP)
    monkeypatch.chdir(tmp_path)

    out = render(metrics, capsys)

    assert "the conductor own spending is not in it: this log carries no usage record of the conductor own." in out
    assert "Conductor own spending:" not in out
    assert "Conductor per turn" not in out


def test_conductor_sessions_counts_a_message_repeated_across_assistant_records_once_1859(tmp_path, metrics):
    def block(message_id, cache_read):
        return {"type": "assistant", "message": {"id": message_id, "model": "claude-opus-5-5", "usage": {"cache_read_input_tokens": cache_read}}}

    records = [{"type": "system", "subtype": "init"},
               block("msg_a", 100000), block("msg_a", 100000), block("msg_a", 100000), block("msg_b", 100000)]
    (tmp_path / "conductor-108.log").write_text("".join(json.dumps(r) + "\n" for r in records))

    sessions, turn_rows = metrics.conductor_sessions("108", str(tmp_path / "events.jsonl"))

    assert [session["num_turns"] for session in sessions] == [2]
    assert [session["total_cost_usd"] for session in sessions] == pytest.approx([0.04])
    assert len(turn_rows) == 2


def test_conductor_sessions_prices_a_turn_by_the_model_its_record_names_1859(tmp_path, monkeypatch, metrics):
    monkeypatch.setitem(importlib.import_module("prices").PRICES, "sonnet",
                        {"input": 1.0, "cache_read": 1.0, "cache_write_5m": 1.0, "cache_write_1h": 1.0, "output": 3.0})
    message = {"id": "msg_a", "model": "claude-sonnet-5-5", "usage": {"input_tokens": 3000000}}
    records = [{"type": "system", "subtype": "init"}, {"type": "assistant", "message": message}]
    (tmp_path / "conductor-108.log").write_text("".join(json.dumps(r) + "\n" for r in records))

    sessions, turn_rows = metrics.conductor_sessions("108", str(tmp_path / "events.jsonl"))

    assert [session["total_cost_usd"] for session in sessions] == pytest.approx([3.00])
    assert [row[1] for row in turn_rows] == ["$3.00"]


def test_main_names_no_dollar_figure_for_a_conductor_turn_whose_model_the_price_table_lacks_1859(tmp_path, monkeypatch, capsys, metrics):
    write_log(tmp_path, ONE_STEP)
    message = {"id": "msg_a", "model": "claude-mystery-9", "usage": {"output_tokens": 1000000}}
    records = [{"type": "system", "subtype": "init"}, {"type": "assistant", "message": message}]
    (tmp_path / ".tdd" / "conductor-108.log").write_text("".join(json.dumps(r) + "\n" for r in records))
    monkeypatch.chdir(tmp_path)

    out = render(metrics, capsys)

    assert re.findall(r"Conductor own spending:[^\n]*", out) == [
        "Conductor own spending: unpriced over 1 turns, in 1 sessions (estimate)."]


def recorded_opus_5_5_conductor_log():
    fixture = Path(__file__).parent.parent.parent / "fixtures" / "conductor-log" / "conductor-opus-5-5-recorded.log"
    log = fixture.read_text()
    result = next(r for r in map(json.loads, log.splitlines()) if r.get("type") == "result")
    return log, result


def test_issue_1859_the_opus_5_5_price_entry_matches_a_recorded_conductor_result_and_its_per_turn_estimate_stays_close(tmp_path, metrics):
    log, result = recorded_opus_5_5_conductor_log()
    usage = result["usage"]
    prices = importlib.import_module("prices").PRICES["claude-opus-5-5"]

    priced = (usage["input_tokens"] * prices["input"]
              + usage["output_tokens"] * prices["output"]
              + usage["cache_read_input_tokens"] * prices["cache_read"]
              + usage["cache_creation"]["ephemeral_5m_input_tokens"] * prices["cache_write_5m"]
              + usage["cache_creation"]["ephemeral_1h_input_tokens"] * prices["cache_write_1h"]) / 1e6
    assert priced == pytest.approx(result["total_cost_usd"], rel=0.01)

    (tmp_path / "conductor-108.log").write_text("".join(
        line + "\n" for line in log.splitlines() if json.loads(line).get("type") != "result"))
    _, turn_rows = metrics.conductor_sessions("108", str(tmp_path / "events.jsonl"))
    estimate = sum(float(row[1].lstrip("$")) for row in turn_rows)
    # assistant records carry output_tokens as of the start of streaming, so per-turn output under-counts
    assert estimate == pytest.approx(result["total_cost_usd"], rel=0.25)


def test_issue_1868_a_finished_conductor_sessions_per_turn_dollars_sum_to_its_result_total_and_are_said_to_be_estimated(tmp_path, monkeypatch, capsys, metrics):
    log, result = recorded_opus_5_5_conductor_log()
    write_log(tmp_path, ONE_STEP)
    (tmp_path / ".tdd" / "conductor-108.log").write_text(log)
    monkeypatch.chdir(tmp_path)

    out = render(metrics, capsys)

    rows = cells(out, "#### Conductor per turn", ["dollars", "context"])
    assert sum(float(dollars.lstrip("$")) for dollars, _ in rows.values()) == pytest.approx(result["total_cost_usd"], abs=0.01)
    assert re.search(r"per-turn dollars[^\n]*estimated", out)


def test_issue_1868_a_conductor_session_still_open_prices_each_turn_without_its_assistant_records_output_tokens(tmp_path, monkeypatch, capsys, metrics):
    write_log(tmp_path, ONE_STEP)
    for rate, dollars in {"input": 1.0, "output": 2.0}.items():
        monkeypatch.setitem(importlib.import_module("prices").PRICES["claude-opus-5-5"], rate, dollars)
    usage = {"input_tokens": 1000000, "output_tokens": 1000000}
    sessions = [{"type": "system", "subtype": "init"}, {"type": "assistant", "message": {"model": "claude-opus-5-5", "usage": usage}}]
    (tmp_path / ".tdd" / "conductor-108.log").write_text("".join(json.dumps(r) + "\n" for r in sessions))
    monkeypatch.chdir(tmp_path)

    out = render(metrics, capsys)

    assert cells(out, "#### Conductor per turn", ["dollars"]) == {"1": ["$1.00"]}


def test_issue_2309_the_conductor_own_spending_section_prints_one_context_line_per_session_with_its_first_and_largest_turn_context(tmp_path, monkeypatch, capsys, metrics):
    write_log(tmp_path, ONE_STEP)

    def turn(context):
        return {"type": "assistant", "message": {"usage": {"input_tokens": 10, "output_tokens": 5,
                                                           "cache_read_input_tokens": context - 110,
                                                           "cache_creation_input_tokens": 100}}}
    result = {"type": "result", "total_cost_usd": 1.0, "num_turns": 3}
    sessions = [{"type": "system", "subtype": "init"}, turn(1000), turn(5000), turn(3000), result,
                {"type": "system", "subtype": "init"}, turn(2000), turn(9000), result]
    (tmp_path / ".tdd" / "conductor-108.log").write_text("".join(json.dumps(r) + "\n" for r in sessions))
    monkeypatch.chdir(tmp_path)

    out = render(metrics, capsys)

    assert [line for line in out.split("\n") if line.startswith("Conductor context:")] == [
        "Conductor context: first turn 1000 tokens, largest 5000 tokens",
        "Conductor context: first turn 2000 tokens, largest 9000 tokens"]


def test_issue_2309_a_conductor_log_with_no_assistant_turn_prints_no_context_line_and_the_report_still_exits_0(tmp_path, monkeypatch, capsys, metrics):
    write_log(tmp_path, ONE_STEP)
    records = [{"type": "system", "subtype": "init"}, {"type": "result", "total_cost_usd": 1.0, "num_turns": 0}]
    (tmp_path / ".tdd" / "conductor-108.log").write_text("".join(json.dumps(r) + "\n" for r in records))
    monkeypatch.chdir(tmp_path)

    out = render(metrics, capsys)

    assert "Conductor context:" not in out


def context_turn(context):
    return {"type": "assistant", "message": {"usage": {"input_tokens": 10, "output_tokens": 5,
                                                       "cache_read_input_tokens": context - 110,
                                                       "cache_creation_input_tokens": 100}}}


def test_issue_2309_a_trailing_conductor_session_with_no_result_record_still_gets_its_context_line(tmp_path, monkeypatch, capsys, metrics):
    write_log(tmp_path, ONE_STEP)
    sessions = [{"type": "system", "subtype": "init"}, context_turn(1000), context_turn(5000),
                {"type": "result", "total_cost_usd": 1.0, "num_turns": 2},
                {"type": "system", "subtype": "init"}, context_turn(2000), context_turn(7000), context_turn(4000)]
    (tmp_path / ".tdd" / "conductor-108.log").write_text("".join(json.dumps(r) + "\n" for r in sessions))
    monkeypatch.chdir(tmp_path)

    out = render(metrics, capsys)

    line = next(line for line in out.splitlines() if line.startswith("Conductor own spending:"))
    assert re.search(r" in 2 sessions\b.*estimate", line, re.I)
    assert [line for line in out.split("\n") if line.startswith("Conductor context:")] == [
        "Conductor context: first turn 1000 tokens, largest 5000 tokens",
        "Conductor context: first turn 2000 tokens, largest 7000 tokens"]


def test_issue_2309_the_context_line_reports_the_first_turn_even_when_a_later_turn_is_smaller(tmp_path, monkeypatch, capsys, metrics):
    write_log(tmp_path, ONE_STEP)
    sessions = [{"type": "system", "subtype": "init"}, context_turn(4000), context_turn(1000), context_turn(6000),
                {"type": "result", "total_cost_usd": 1.0, "num_turns": 3}]
    (tmp_path / ".tdd" / "conductor-108.log").write_text("".join(json.dumps(r) + "\n" for r in sessions))
    monkeypatch.chdir(tmp_path)

    out = render(metrics, capsys)

    assert [line for line in out.split("\n") if line.startswith("Conductor context:")] == [
        "Conductor context: first turn 4000 tokens, largest 6000 tokens"]


def test_issue_2743_a_conductor_turn_is_priced_at_the_literal_rates_of_each_model_family_the_table_holds(tmp_path, monkeypatch, capsys, metrics):
    write_log(tmp_path, ONE_STEP)
    million = 1_000_000
    old = {"model": "claude-opus-5-6",
           "usage": {"input_tokens": million, "output_tokens": million,
                     "cache_read_input_tokens": million, "cache_creation_input_tokens": million}}
    new = {"model": "claude-opus-5-5",
           "usage": {"input_tokens": million, "output_tokens": million,
                     "cache_read_input_tokens": million,
                     "cache_creation": {"ephemeral_1h_input_tokens": million, "ephemeral_5m_input_tokens": 0}}}
    sessions = [{"type": "system", "subtype": "init"},
                {"type": "assistant", "message": old}, {"type": "assistant", "message": new}]
    (tmp_path / ".tdd" / "conductor-108.log").write_text("".join(json.dumps(r) + "\n" for r in sessions))
    monkeypatch.chdir(tmp_path)

    out = render(metrics, capsys)

    # claude-opus-5-6: 4.00 + 20.00 + 0.20 + 5.00 = 29.20; claude-opus-5-5: 4.00 + 20.00 + 0.20 + 8.00 = 32.20
    assert "Conductor own spending: $61.40 over 2 turns, in 1 sessions" in out


def test_6604_the_report_of_a_journal_whose_only_conductor_record_is_a_turn_line_prints_its_own_spending_as_an_estimate(
        tmp_path, monkeypatch, capsys, metrics):
    write_log(tmp_path, ONE_STEP + conductor("1", 140, "conductor-turn", session="s1", num_turns="5",
                                             total_cost_usd="3.00"))
    monkeypatch.chdir(tmp_path)

    out = render(metrics, capsys)

    assert "Conductor own spending: $3.00 over 5 turns, in 1 sessions (estimate).\n" in out
    assert "this log carries no usage record of the conductor own" not in out
