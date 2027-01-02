"""In-process cases for veri/metrics.py: the dev session's turns, cache tokens and dollars."""
import importlib
import json

import pytest
from metrics_support import (
    ONE_STEP,
    no_records_on_origin,  # noqa: F401
    render,
    write_log,
)


@pytest.fixture
def metrics():
    return importlib.import_module("veri.metrics")


def transcript(path, prompt, turns):
    lines = [{"type": "user", "message": {"role": "user", "content": prompt}}]
    for number, (usage) in enumerate(turns):
        lines.append({"type": "assistant", "message": {"id": "msg_%s_%d" % (path.stem, number), "model": "claude-opus-5-5",
                                                       "usage": usage}})
    path.write_text("".join(json.dumps(line) + "\n" for line in lines))


def test_the_dev_session_is_the_transcript_whose_first_prompt_invokes_vdev_not_one_sorting_before_it(tmp_path, monkeypatch, capsys, metrics):
    write_log(tmp_path, ONE_STEP)
    transcripts = tmp_path / "transcripts"
    transcripts.mkdir()
    transcript(transcripts / "a_dev.jsonl", "fix the flaky test",
               [{"input_tokens": 1, "cache_read_input_tokens": 7, "cache_creation_input_tokens": 0, "output_tokens": 1}] * 3)
    transcript(transcripts / "z_dev.jsonl", "/vdev 3154",
               [{"input_tokens": 1, "cache_read_input_tokens": 50000, "cache_creation_input_tokens": 0, "output_tokens": 1}])
    monkeypatch.chdir(tmp_path)
    monkeypatch.setenv("VERI_SESSION_TRANSCRIPTS", str(transcripts))

    out = render(metrics, capsys)

    assert "Dev session: 1 turns, 50000 cache tokens read, $" in out


def test_the_report_names_the_dev_sessions_turns_cache_tokens_read_and_dollars(tmp_path, monkeypatch, capsys, metrics):
    write_log(tmp_path, ONE_STEP)
    transcripts = tmp_path / "transcripts"
    transcripts.mkdir()
    transcript(transcripts / "dev.jsonl", "/vdev 3154",
               [{"input_tokens": 0, "cache_read_input_tokens": 1000000, "cache_creation_input_tokens": 0, "output_tokens": 20000},
                {"input_tokens": 0, "cache_read_input_tokens": 2000000, "cache_creation_input_tokens": 0, "output_tokens": 0}])
    monkeypatch.chdir(tmp_path)
    monkeypatch.setenv("VERI_SESSION_TRANSCRIPTS", str(transcripts))

    out = render(metrics, capsys)

    assert "Dev session: 2 turns, 3000000 cache tokens read, $1.00\n" in out


def test_the_report_says_unpriced_for_a_dev_session_with_an_unnamed_models_turn_beside_a_priced_one_issue_6625(tmp_path, monkeypatch, capsys, metrics):
    write_log(tmp_path, ONE_STEP)
    transcripts = tmp_path / "transcripts"
    transcripts.mkdir()
    usage = {"input_tokens": 0, "cache_creation_input_tokens": 0, "output_tokens": 1000}
    rows = [{"type": "user", "message": {"role": "user", "content": "/vdev 6625"}},
            {"type": "assistant", "message": {"id": "msg_priced", "model": "claude-opus-5-5",
                                              "usage": dict(usage, cache_read_input_tokens=1000000)}},
            {"type": "assistant", "message": {"id": "msg_unnamed", "model": "claude-mystery-9",
                                              "usage": dict(usage, cache_read_input_tokens=2000000)}}]
    (transcripts / "dev.jsonl").write_text("".join(json.dumps(row) + "\n" for row in rows))
    monkeypatch.chdir(tmp_path)
    monkeypatch.setenv("VERI_SESSION_TRANSCRIPTS", str(transcripts))

    out = render(metrics, capsys)

    assert "Dev session: 2 turns, 3000000 cache tokens read, unpriced\n" in out, out


def test_a_sessions_assistant_turn_timestamped_before_the_issues_first_event_is_left_out_of_its_reported_turns_cache_tokens_and_dollars(tmp_path, monkeypatch, capsys, metrics):
    write_log(tmp_path, [{"event": "step-start", "step": "1", "ts": 1793966400},
                         {"event": "step-done", "step": "1", "ts": 1793966460}])
    transcripts = tmp_path / "transcripts"
    transcripts.mkdir()
    usage = {"input_tokens": 0, "cache_creation_input_tokens": 0, "output_tokens": 0}
    rows = [{"type": "user", "message": {"role": "user", "content": "/vdev 3154"}},
            {"type": "assistant", "timestamp": "2026-11-06T11:59:00.000Z",
             "message": {"id": "msg_early", "model": "claude-opus-5-5", "usage": dict(usage, cache_read_input_tokens=1000000)}},
            {"type": "assistant", "timestamp": "2026-11-06T12:01:00.000Z",
             "message": {"id": "msg_inside", "model": "claude-opus-5-5", "usage": dict(usage, cache_read_input_tokens=2000000)}}]
    (transcripts / "dev.jsonl").write_text("".join(json.dumps(row) + "\n" for row in rows))
    monkeypatch.chdir(tmp_path)
    monkeypatch.setenv("VERI_SESSION_TRANSCRIPTS", str(transcripts))

    out = render(metrics, capsys)

    assert "Dev session: 1 turns, 2000000 cache tokens read, $0.40\n" in out, out


def test_a_sessions_assistant_turn_timestamped_after_the_issues_done_event_is_left_out_of_its_reported_turns_cache_tokens_and_dollars(tmp_path, monkeypatch, capsys, metrics):
    write_log(tmp_path, [{"event": "step-start", "step": "1", "ts": 1793966400},
                         {"event": "step-done", "step": "1", "ts": 1793966460},
                         {"event": "done", "ts": 1793966520}])
    transcripts = tmp_path / "transcripts"
    transcripts.mkdir()
    usage = {"input_tokens": 0, "cache_creation_input_tokens": 0, "output_tokens": 0}
    rows = [{"type": "user", "message": {"role": "user", "content": "/vdev 3154"}},
            {"type": "assistant", "timestamp": "2026-11-06T12:01:00.000Z",
             "message": {"id": "msg_inside", "model": "claude-opus-5-5", "usage": dict(usage, cache_read_input_tokens=2000000)}},
            {"type": "assistant", "timestamp": "2026-11-06T12:05:00.000Z",
             "message": {"id": "msg_late", "model": "claude-opus-5-5", "usage": dict(usage, cache_read_input_tokens=1000000)}}]
    (transcripts / "dev.jsonl").write_text("".join(json.dumps(row) + "\n" for row in rows))
    monkeypatch.chdir(tmp_path)
    monkeypatch.setenv("VERI_SESSION_TRANSCRIPTS", str(transcripts))

    out = render(metrics, capsys)

    assert "Dev session: 1 turns, 2000000 cache tokens read, $0.40\n" in out


def test_an_assistant_message_written_as_several_records_sharing_one_message_id_counts_as_one_turn_with_its_usage_counted_once(tmp_path, monkeypatch, capsys, metrics):
    write_log(tmp_path, [{"event": "step-start", "step": "1", "ts": 1793966400},
                         {"event": "step-done", "step": "1", "ts": 1793966460}])
    transcripts = tmp_path / "transcripts"
    transcripts.mkdir()
    usage = {"input_tokens": 0, "cache_creation_input_tokens": 0, "output_tokens": 0}
    rows = [{"type": "user", "message": {"role": "user", "content": "/vdev 3154"}},
            {"type": "assistant", "timestamp": "2026-11-06T12:00:10.000Z",
             "message": {"id": "msg_split", "model": "claude-opus-5-5", "usage": dict(usage, cache_read_input_tokens=1000000)}},
            {"type": "assistant", "timestamp": "2026-11-06T12:00:11.000Z",
             "message": {"id": "msg_split", "model": "claude-opus-5-5", "usage": dict(usage, cache_read_input_tokens=1000000)}},
            {"type": "assistant", "timestamp": "2026-11-06T12:00:30.000Z",
             "message": {"id": "msg_other", "model": "claude-opus-5-5", "usage": dict(usage, cache_read_input_tokens=2000000)}}]
    (transcripts / "dev.jsonl").write_text("".join(json.dumps(row) + "\n" for row in rows))
    monkeypatch.chdir(tmp_path)
    monkeypatch.setenv("VERI_SESSION_TRANSCRIPTS", str(transcripts))

    out = render(metrics, capsys)

    assert "Dev session: 2 turns, 3000000 cache tokens read, $0.60\n" in out


def test_a_timestamped_dev_transcript_is_counted_whole_when_no_event_carries_a_ts_issue_3201(tmp_path, monkeypatch, capsys, metrics):
    write_log(tmp_path, [{"event": "step-start", "step": "1"}, {"event": "step-done", "step": "1"}])
    transcripts = tmp_path / "transcripts"
    transcripts.mkdir()
    usage = {"input_tokens": 0, "cache_creation_input_tokens": 0, "output_tokens": 0}
    rows = [{"type": "user", "message": {"role": "user", "content": "/vdev 3201"}},
            {"type": "assistant", "timestamp": "2026-11-06T12:01:00.000Z",
             "message": {"id": "msg_one", "model": "claude-opus-5-5", "usage": dict(usage, cache_read_input_tokens=2000000)}}]
    (transcripts / "dev.jsonl").write_text("".join(json.dumps(row) + "\n" for row in rows))
    monkeypatch.chdir(tmp_path)
    monkeypatch.setenv("VERI_SESSION_TRANSCRIPTS", str(transcripts))

    out = render(metrics, capsys)

    assert "Dev session: 1 turns, 2000000 cache tokens read, $" in out
