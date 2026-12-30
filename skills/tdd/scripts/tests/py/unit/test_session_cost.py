"""In-process cases for veri/session_cost.py, the module session-cost.sh is a shim over."""
import importlib
import json
import time

import pytest


def test_a_stop_payload_from_a_clone_with_no_origin_appends_one_session_cost_line_pricing_the_whole_transcript_as_session_spend_does(
        tmp_path, run_cli):
    session_cost = importlib.import_module("veri.session_cost")
    metrics_fold = importlib.import_module("veri.metrics_fold")
    clone = tmp_path / "clone"
    (clone / ".git").mkdir(parents=True)
    (clone / ".git" / "config").write_text("[core]\n\tbare = false\n")
    usage = {"input_tokens": 0, "cache_read_input_tokens": 0, "cache_creation_input_tokens": 0, "output_tokens": 0}
    first = {"type": "assistant", "timestamp": "2026-11-06T12:00:00.000Z",
             "message": {"id": "msg_1", "model": "claude-opus-5-6",
                         "usage": dict(usage, cache_read_input_tokens=1000000, output_tokens=20000)}}
    second = {"type": "assistant", "timestamp": "2026-11-07T12:00:00.000Z",
              "message": {"id": "msg_2", "model": "claude-opus-5-5",
                          "usage": dict(usage, input_tokens=1000000, cache_read_input_tokens=2000000)}}
    transcripts = tmp_path / "transcripts"
    transcripts.mkdir()
    transcript = transcripts / "abc-123.jsonl"
    rows = [{"type": "user", "message": {"role": "user", "content": "/vdev 3154"}}, first, first, second]
    transcript.write_text("".join(json.dumps(row) + "\n" for row in rows))
    home = tmp_path / "home"
    record = home / "sessions" / "abc-123.jsonl"
    record.parent.mkdir(parents=True)
    earlier = json.dumps({"event": "session-cost", "session": "abc-123", "cost_usd": 3.0}) + "\n"
    record.write_text(earlier)
    payload = {"session_id": "abc-123", "transcript_path": str(transcript), "cwd": str(clone)}

    before = int(time.time())
    code, out, err = run_cli(session_cost, [], stdin=json.dumps(payload), env={"VERI_HOME": str(home)})
    after = time.time()

    assert (code, out, err) == (0, "", "")
    text = record.read_text()
    assert text.startswith(earlier) and text.endswith("\n")
    appended = text[len(earlier):].splitlines()
    assert len(appended) == 1
    line = json.loads(appended[0])
    assert {key: line.get(key) for key in ("event", "session", "issues", "repo", "checkpoint")} == {
        "event": "session-cost", "session": "abc-123", "issues": "", "repo": "", "checkpoint": "stop"}
    assert before <= line["ts"] <= after
    turns, _cache_read, dollars = metrics_fold.session_spend(str(transcripts), "/vdev", None)
    assert (turns, dollars) == (2, pytest.approx(5.0))
    assert (line["turns"], line["cost_usd"]) == (turns, pytest.approx(dollars))


def test_a_stop_payload_given_a_veri_home_with_no_sessions_directory_creates_it_and_appends_the_session_cost_line(
        tmp_path, run_cli):
    session_cost = importlib.import_module("veri.session_cost")
    clone = tmp_path / "clone"
    (clone / ".git").mkdir(parents=True)
    (clone / ".git" / "config").write_text("[core]\n\tbare = false\n")
    usage = {"input_tokens": 1000000, "cache_read_input_tokens": 0, "cache_creation_input_tokens": 0,
             "output_tokens": 0}
    rows = [{"type": "user", "message": {"role": "user", "content": "/vdev 3154"}},
            {"type": "assistant", "timestamp": "2026-11-07T12:00:00.000Z",
             "message": {"id": "msg_1", "model": "claude-opus-5-5", "usage": usage}}]
    transcript = tmp_path / "abc-123.jsonl"
    transcript.write_text("".join(json.dumps(row) + "\n" for row in rows))
    home = tmp_path / "home"
    home.mkdir()
    payload = {"session_id": "abc-123", "transcript_path": str(transcript), "cwd": str(clone)}

    code, out, err = run_cli(session_cost, [], stdin=json.dumps(payload), env={"VERI_HOME": str(home)})

    assert (code, out, err) == (0, "", "")
    appended = (home / "sessions" / "abc-123.jsonl").read_text().splitlines()
    assert len(appended) == 1
    line = json.loads(appended[0])
    assert (line["event"], line["session"], line["checkpoint"]) == ("session-cost", "abc-123", "stop")


def test_a_stop_payload_with_veri_home_unset_appends_the_session_cost_line_under_dot_veri_in_home(
        tmp_path, run_cli, monkeypatch):
    session_cost = importlib.import_module("veri.session_cost")
    clone = tmp_path / "clone"
    (clone / ".git").mkdir(parents=True)
    (clone / ".git" / "config").write_text("[core]\n\tbare = false\n")
    usage = {"input_tokens": 1000000, "cache_read_input_tokens": 0, "cache_creation_input_tokens": 0,
             "output_tokens": 0}
    rows = [{"type": "user", "message": {"role": "user", "content": "/vdev 3154"}},
            {"type": "assistant", "timestamp": "2026-11-07T12:00:00.000Z",
             "message": {"id": "msg_1", "model": "claude-opus-5-5", "usage": usage}}]
    transcript = tmp_path / "abc-123.jsonl"
    transcript.write_text("".join(json.dumps(row) + "\n" for row in rows))
    home = tmp_path / "home"
    home.mkdir()
    elsewhere = tmp_path / "elsewhere"
    elsewhere.mkdir()
    monkeypatch.delenv("VERI_HOME")
    payload = {"session_id": "abc-123", "transcript_path": str(transcript), "cwd": str(clone)}

    code, out, err = run_cli(session_cost, [], stdin=json.dumps(payload), env={"HOME": str(home)}, cwd=elsewhere)

    assert (code, out, err) == (0, "", "")
    record = home / ".veri" / "sessions" / "abc-123.jsonl"
    assert record.exists()
    appended = record.read_text().splitlines()
    assert len(appended) == 1
    line = json.loads(appended[0])
    assert (line["event"], line["session"], line["checkpoint"]) == ("session-cost", "abc-123", "stop")


def test_a_stop_payload_for_a_transcript_whose_first_user_message_is_vdev_with_an_argument_records_vdev_as_the_command(
        tmp_path, run_cli):
    session_cost = importlib.import_module("veri.session_cost")
    clone = tmp_path / "clone"
    (clone / ".git").mkdir(parents=True)
    (clone / ".git" / "config").write_text("[core]\n\tbare = false\n")
    usage = {"input_tokens": 1000000, "cache_read_input_tokens": 0, "cache_creation_input_tokens": 0,
             "output_tokens": 0}
    rows = [{"type": "user", "message": {"role": "user", "content": "/vdev 3154"}},
            {"type": "assistant", "timestamp": "2026-11-07T12:00:00.000Z",
             "message": {"id": "msg_1", "model": "claude-opus-5-5", "usage": usage}},
            {"type": "user", "message": {"role": "user", "content": "/vgroom"}}]
    transcript = tmp_path / "abc-123.jsonl"
    transcript.write_text("".join(json.dumps(row) + "\n" for row in rows))
    home = tmp_path / "home"
    home.mkdir()
    payload = {"session_id": "abc-123", "transcript_path": str(transcript), "cwd": str(clone)}

    code, out, err = run_cli(session_cost, [], stdin=json.dumps(payload), env={"VERI_HOME": str(home)})

    assert (code, out, err) == (0, "", "")
    line = json.loads((home / "sessions" / "abc-123.jsonl").read_text())
    assert line.get("command") == "/vdev"


def test_a_stop_payload_for_a_transcript_whose_first_record_is_an_assistant_message_records_the_command_of_the_first_user_message(
        tmp_path, run_cli):
    session_cost = importlib.import_module("veri.session_cost")
    clone = tmp_path / "clone"
    (clone / ".git").mkdir(parents=True)
    (clone / ".git" / "config").write_text("[core]\n\tbare = false\n")
    usage = {"input_tokens": 1000000, "cache_read_input_tokens": 0, "cache_creation_input_tokens": 0,
             "output_tokens": 0}
    rows = [{"type": "assistant", "timestamp": "2026-11-07T12:00:00.000Z",
             "message": {"id": "msg_1", "model": "claude-opus-5-5", "usage": usage}},
            {"type": "user", "message": {"role": "user", "content": "/vdev 3154"}}]
    transcript = tmp_path / "abc-123.jsonl"
    transcript.write_text("".join(json.dumps(row) + "\n" for row in rows))
    home = tmp_path / "home"
    home.mkdir()
    payload = {"session_id": "abc-123", "transcript_path": str(transcript), "cwd": str(clone)}

    code, out, err = run_cli(session_cost, [], stdin=json.dumps(payload), env={"VERI_HOME": str(home)})

    assert (code, out, err) == (0, "", "")
    line = json.loads((home / "sessions" / "abc-123.jsonl").read_text())
    assert line.get("command") == "/vdev"


def test_a_stop_payload_for_a_transcript_holding_a_record_with_no_message_key_appends_the_session_cost_line(
        tmp_path, run_cli):
    session_cost = importlib.import_module("veri.session_cost")
    clone = tmp_path / "clone"
    (clone / ".git").mkdir(parents=True)
    (clone / ".git" / "config").write_text("[core]\n\tbare = false\n")
    usage = {"input_tokens": 1000000, "cache_read_input_tokens": 0, "cache_creation_input_tokens": 0,
             "output_tokens": 0}
    rows = [{"type": "user", "message": {"role": "user", "content": "/vdev 3154"}},
            {"type": "file-history-snapshot", "snapshot": {}},
            {"type": "assistant", "timestamp": "2026-11-07T12:00:00.000Z",
             "message": {"id": "msg_1", "model": "claude-opus-5-5", "usage": usage}}]
    transcript = tmp_path / "abc-123.jsonl"
    transcript.write_text("".join(json.dumps(row) + "\n" for row in rows))
    home = tmp_path / "home"
    home.mkdir()
    payload = {"session_id": "abc-123", "transcript_path": str(transcript), "cwd": str(clone)}

    code, out, err = run_cli(session_cost, [], stdin=json.dumps(payload), env={"VERI_HOME": str(home)})

    assert (code, out, err) == (0, "", "")
    line = json.loads((home / "sessions" / "abc-123.jsonl").read_text())
    assert (line["event"], line["session"], line["turns"]) == ("session-cost", "abc-123", 1)
    assert line["cost_usd"] > 0


def test_a_stop_payload_for_a_transcript_whose_first_user_message_is_a_list_content_slash_command_in_markup_records_vdev_as_the_command(
        tmp_path, run_cli):
    session_cost = importlib.import_module("veri.session_cost")
    clone = tmp_path / "clone"
    (clone / ".git").mkdir(parents=True)
    (clone / ".git" / "config").write_text("[core]\n\tbare = false\n")
    usage = {"input_tokens": 1000000, "cache_read_input_tokens": 0, "cache_creation_input_tokens": 0,
             "output_tokens": 0}
    markup = ("<command-message>vdev</command-message>\n<command-name>/vdev</command-name>\n"
              "<command-args>3154</command-args>")
    rows = [{"type": "user", "message": {"role": "user", "content": [{"type": "text", "text": markup}]}},
            {"type": "assistant", "timestamp": "2026-11-07T12:00:00.000Z",
             "message": {"id": "msg_1", "model": "claude-opus-5-5", "usage": usage}}]
    transcript = tmp_path / "abc-123.jsonl"
    transcript.write_text("".join(json.dumps(row) + "\n" for row in rows))
    home = tmp_path / "home"
    home.mkdir()
    payload = {"session_id": "abc-123", "transcript_path": str(transcript), "cwd": str(clone)}

    code, out, err = run_cli(session_cost, [], stdin=json.dumps(payload), env={"VERI_HOME": str(home)})

    assert (code, out, err) == (0, "", "")
    line = json.loads((home / "sessions" / "abc-123.jsonl").read_text())
    assert line.get("command") == "/vdev"


def test_a_stop_payload_from_a_clone_with_an_origin_remote_records_its_owner_and_repo_as_repo(
        tmp_path, run_cli, fake_processes):
    fake_processes.answers({}, default=(0, "", ""))
    session_cost = importlib.import_module("veri.session_cost")
    clone = tmp_path / "clone"
    (clone / ".git").mkdir(parents=True)
    (clone / ".git" / "config").write_text(
        '[core]\n\tbare = false\n[remote "origin"]\n\turl = git@github.com:acme/widgets.git\n')
    usage = {"input_tokens": 1000000, "cache_read_input_tokens": 0, "cache_creation_input_tokens": 0,
             "output_tokens": 0}
    rows = [{"type": "user", "message": {"role": "user", "content": "/vdev 3154"}},
            {"type": "assistant", "timestamp": "2026-11-07T12:00:00.000Z",
             "message": {"id": "msg_1", "model": "claude-opus-5-5", "usage": usage}}]
    transcript = tmp_path / "abc-123.jsonl"
    transcript.write_text("".join(json.dumps(row) + "\n" for row in rows))
    home = tmp_path / "home"
    home.mkdir()
    payload = {"session_id": "abc-123", "transcript_path": str(transcript), "cwd": str(clone)}

    code, out, err = run_cli(session_cost, [], stdin=json.dumps(payload), env={"VERI_HOME": str(home)})

    assert (code, out, err) == (0, "", "")
    line = json.loads((home / "sessions" / "abc-123.jsonl").read_text())
    assert line["repo"] == "acme/widgets"


def test_a_stop_payload_for_a_transcript_whose_tool_calls_ran_run_conductor_records_each_issue_number_once_comma_joined_ascending(
        tmp_path, run_cli):
    session_cost = importlib.import_module("veri.session_cost")
    clone = tmp_path / "clone"
    (clone / ".git").mkdir(parents=True)
    (clone / ".git" / "config").write_text("[core]\n\tbare = false\n")
    usage = {"input_tokens": 1000000, "cache_read_input_tokens": 0, "cache_creation_input_tokens": 0,
             "output_tokens": 0}

    def ran(message_id, command):
        call = {"type": "tool_use", "id": "toolu_" + message_id, "name": "Bash", "input": {"command": command}}
        return {"type": "assistant", "timestamp": "2026-11-07T12:00:00.000Z",
                "message": {"id": message_id, "model": "claude-opus-5-5", "usage": usage, "content": [call]}}

    rows = [{"type": "user", "message": {"role": "user", "content": "/vdev 3154"}},
            ran("msg_1", "/skills/tdd/scripts/run-conductor.sh 3154"),
            ran("msg_2", "/skills/tdd/scripts/run-conductor.sh 900"),
            ran("msg_3", "/skills/tdd/scripts/run-conductor.sh 3154")]
    transcript = tmp_path / "abc-123.jsonl"
    transcript.write_text("".join(json.dumps(row) + "\n" for row in rows))
    home = tmp_path / "home"
    home.mkdir()
    payload = {"session_id": "abc-123", "transcript_path": str(transcript), "cwd": str(clone)}

    code, out, err = run_cli(session_cost, [], stdin=json.dumps(payload), env={"VERI_HOME": str(home)})

    assert (code, out, err) == (0, "", "")
    line = json.loads((home / "sessions" / "abc-123.jsonl").read_text())
    assert line["issues"] == "900,3154"


def test_a_stop_payload_for_a_transcript_with_text_thinking_and_commandless_tool_calls_records_the_numbers_run_through_a_quoted_path(
        tmp_path, run_cli):
    session_cost = importlib.import_module("veri.session_cost")
    clone = tmp_path / "clone"
    (clone / ".git").mkdir(parents=True)
    (clone / ".git" / "config").write_text("[core]\n\tbare = false\n")
    usage = {"input_tokens": 1000000, "cache_read_input_tokens": 0, "cache_creation_input_tokens": 0,
             "output_tokens": 0}

    def said(message_id, block):
        return {"type": "assistant", "timestamp": "2026-11-07T12:00:00.000Z",
                "message": {"id": message_id, "model": "claude-opus-5-5", "usage": usage, "content": [block]}}

    def called(message_id, name, tool_input):
        return said(message_id, {"type": "tool_use", "id": "toolu_" + message_id, "name": name, "input": tool_input})

    rows = [{"type": "user", "message": {"role": "user", "content": "/vdev 3154"}},
            said("msg_1", {"type": "thinking", "thinking": "Read the plan first.", "signature": "sig"}),
            said("msg_2", {"type": "text", "text": "Starting the run."}),
            called("msg_3", "Read", {"file_path": "/skills/tdd/SKILL.md"}),
            called("msg_4", "Bash", {"command": '"$S/run-conductor.sh" 3154'}),
            called("msg_5", "Bash", {"command": '"$S/run-conductor.sh" 900'})]
    transcript = tmp_path / "abc-123.jsonl"
    transcript.write_text("".join(json.dumps(row) + "\n" for row in rows))
    home = tmp_path / "home"
    home.mkdir()
    payload = {"session_id": "abc-123", "transcript_path": str(transcript), "cwd": str(clone)}

    code, out, err = run_cli(session_cost, [], stdin=json.dumps(payload), env={"VERI_HOME": str(home)})

    assert (code, out, err) == (0, "", "")
    line = json.loads((home / "sessions" / "abc-123.jsonl").read_text())
    assert line["issues"] == "900,3154"


def test_a_stop_payload_for_a_transcript_whose_tool_call_ran_a_single_quoted_run_conductor_path_records_the_issue_number(
        tmp_path, run_cli):
    session_cost = importlib.import_module("veri.session_cost")
    clone = tmp_path / "clone"
    (clone / ".git").mkdir(parents=True)
    (clone / ".git" / "config").write_text("[core]\n\tbare = false\n")
    usage = {"input_tokens": 1000000, "cache_read_input_tokens": 0, "cache_creation_input_tokens": 0,
             "output_tokens": 0}
    call = {"type": "tool_use", "id": "toolu_1", "name": "Bash", "input": {"command": "'$S/run-conductor.sh' 3154"}}
    rows = [{"type": "user", "message": {"role": "user", "content": "/vdev 3154"}},
            {"type": "assistant", "timestamp": "2026-11-07T12:00:00.000Z",
             "message": {"id": "msg_1", "model": "claude-opus-5-5", "usage": usage, "content": [call]}}]
    transcript = tmp_path / "abc-123.jsonl"
    transcript.write_text("".join(json.dumps(row) + "\n" for row in rows))
    home = tmp_path / "home"
    home.mkdir()
    payload = {"session_id": "abc-123", "transcript_path": str(transcript), "cwd": str(clone)}

    code, out, err = run_cli(session_cost, [], stdin=json.dumps(payload), env={"VERI_HOME": str(home)})

    assert (code, out, err) == (0, "", "")
    line = json.loads((home / "sessions" / "abc-123.jsonl").read_text())
    assert line["issues"] == "3154"


def test_a_stop_payload_for_a_transcript_with_a_redirected_and_a_mention_only_run_conductor_call_records_only_the_issue_number_run(
        tmp_path, run_cli):
    session_cost = importlib.import_module("veri.session_cost")
    clone = tmp_path / "clone"
    (clone / ".git").mkdir(parents=True)
    (clone / ".git" / "config").write_text("[core]\n\tbare = false\n")
    usage = {"input_tokens": 1000000, "cache_read_input_tokens": 0, "cache_creation_input_tokens": 0,
             "output_tokens": 0}

    def ran(message_id, command):
        call = {"type": "tool_use", "id": "toolu_" + message_id, "name": "Bash", "input": {"command": command}}
        return {"type": "assistant", "timestamp": "2026-11-07T12:00:00.000Z",
                "message": {"id": message_id, "model": "claude-opus-5-5", "usage": usage, "content": [call]}}

    rows = [{"type": "user", "message": {"role": "user", "content": "/vdev 3154"}},
            ran("msg_1", '"$S/run-conductor.sh" 2>/dev/null'),
            ran("msg_2", 'grep -n usage "$S/run-conductor.sh"'),
            ran("msg_3", '"$S/run-conductor.sh" 3154')]
    transcript = tmp_path / "abc-123.jsonl"
    transcript.write_text("".join(json.dumps(row) + "\n" for row in rows))
    home = tmp_path / "home"
    home.mkdir()
    payload = {"session_id": "abc-123", "transcript_path": str(transcript), "cwd": str(clone)}

    code, out, err = run_cli(session_cost, [], stdin=json.dumps(payload), env={"VERI_HOME": str(home)})

    assert (code, out, err) == (0, "", "")
    line = json.loads((home / "sessions" / "abc-123.jsonl").read_text())
    assert line["issues"] == "3154"


def test_a_stop_payload_for_a_transcript_whose_run_conductor_call_redirects_a_multi_digit_descriptor_records_no_number_from_it(
        tmp_path, run_cli):
    session_cost = importlib.import_module("veri.session_cost")
    clone = tmp_path / "clone"
    (clone / ".git").mkdir(parents=True)
    (clone / ".git" / "config").write_text("[core]\n\tbare = false\n")
    usage = {"input_tokens": 1000000, "cache_read_input_tokens": 0, "cache_creation_input_tokens": 0,
             "output_tokens": 0}

    def ran(message_id, command):
        call = {"type": "tool_use", "id": "toolu_" + message_id, "name": "Bash", "input": {"command": command}}
        return {"type": "assistant", "timestamp": "2026-11-07T12:00:00.000Z",
                "message": {"id": message_id, "model": "claude-opus-5-5", "usage": usage, "content": [call]}}

    rows = [{"type": "user", "message": {"role": "user", "content": "/vdev 3154"}},
            ran("msg_1", '"$S/run-conductor.sh" 10>run.lock'),
            ran("msg_2", '"$S/run-conductor.sh" 3154')]
    transcript = tmp_path / "abc-123.jsonl"
    transcript.write_text("".join(json.dumps(row) + "\n" for row in rows))
    home = tmp_path / "home"
    home.mkdir()
    payload = {"session_id": "abc-123", "transcript_path": str(transcript), "cwd": str(clone)}

    code, out, err = run_cli(session_cost, [], stdin=json.dumps(payload), env={"VERI_HOME": str(home)})

    assert (code, out, err) == (0, "", "")
    line = json.loads((home / "sessions" / "abc-123.jsonl").read_text())
    assert line["issues"] == "3154"


def test_a_stop_payload_for_a_transcript_whose_only_tool_call_echoes_a_run_conductor_mention_records_issues_empty(
        tmp_path, run_cli):
    session_cost = importlib.import_module("veri.session_cost")
    clone = tmp_path / "clone"
    (clone / ".git").mkdir(parents=True)
    (clone / ".git" / "config").write_text("[core]\n\tbare = false\n")
    usage = {"input_tokens": 1000000, "cache_read_input_tokens": 0, "cache_creation_input_tokens": 0,
             "output_tokens": 0}

    def ran(message_id, command):
        call = {"type": "tool_use", "id": "toolu_" + message_id, "name": "Bash", "input": {"command": command}}
        return {"type": "assistant", "timestamp": "2026-11-07T12:00:00.000Z",
                "message": {"id": message_id, "model": "claude-opus-5-5", "usage": usage, "content": [call]}}

    rows = [{"type": "user", "message": {"role": "user", "content": "/vdev 3154"}},
            ran("msg_1", 'echo "run-conductor.sh 3154"')]
    transcript = tmp_path / "abc-123.jsonl"
    transcript.write_text("".join(json.dumps(row) + "\n" for row in rows))
    home = tmp_path / "home"
    home.mkdir()
    payload = {"session_id": "abc-123", "transcript_path": str(transcript), "cwd": str(clone)}

    code, out, err = run_cli(session_cost, [], stdin=json.dumps(payload), env={"VERI_HOME": str(home)})

    assert (code, out, err) == (0, "", "")
    line = json.loads((home / "sessions" / "abc-123.jsonl").read_text())
    assert line["issues"] == ""


def test_a_stop_payload_for_a_transcript_whose_run_conductor_call_is_detached_by_detach_leaf_records_its_issue_number(
        tmp_path, run_cli):
    session_cost = importlib.import_module("veri.session_cost")
    clone = tmp_path / "clone"
    (clone / ".git").mkdir(parents=True)
    (clone / ".git" / "config").write_text("[core]\n\tbare = false\n")
    usage = {"input_tokens": 1000000, "cache_read_input_tokens": 0, "cache_creation_input_tokens": 0,
             "output_tokens": 0}

    def ran(message_id, command):
        call = {"type": "tool_use", "id": "toolu_" + message_id, "name": "Bash", "input": {"command": command}}
        return {"type": "assistant", "timestamp": "2026-11-07T12:00:00.000Z",
                "message": {"id": message_id, "model": "claude-opus-5-5", "usage": usage, "content": [call]}}

    rows = [{"type": "user", "message": {"role": "user", "content": "/vdev 3154"}},
            ran("msg_1", "$S/detach-leaf.sh $S/run-conductor.sh 3154 >> .tdd/conductor-3154.log 2>&1 < /dev/null")]
    transcript = tmp_path / "abc-123.jsonl"
    transcript.write_text("".join(json.dumps(row) + "\n" for row in rows))
    home = tmp_path / "home"
    home.mkdir()
    payload = {"session_id": "abc-123", "transcript_path": str(transcript), "cwd": str(clone)}

    code, out, err = run_cli(session_cost, [], stdin=json.dumps(payload), env={"VERI_HOME": str(home)})

    assert (code, out, err) == (0, "", "")
    line = json.loads((home / "sessions" / "abc-123.jsonl").read_text())
    assert line["issues"] == "3154"


def test_a_stop_payload_whose_transcript_cost_equals_the_last_recorded_cost_appends_nothing(tmp_path, run_cli):
    session_cost = importlib.import_module("veri.session_cost")
    clone = tmp_path / "clone"
    (clone / ".git").mkdir(parents=True)
    (clone / ".git" / "config").write_text("[core]\n\tbare = false\n")
    usage = {"input_tokens": 1000000, "cache_read_input_tokens": 0, "cache_creation_input_tokens": 0,
             "output_tokens": 0}
    rows = [{"type": "user", "message": {"role": "user", "content": "/vdev 3154"}},
            {"type": "assistant", "timestamp": "2026-11-07T12:00:00.000Z",
             "message": {"id": "msg_1", "model": "claude-opus-5-5", "usage": usage}}]
    transcripts = tmp_path / "transcripts"
    transcripts.mkdir()
    transcript = transcripts / "abc-123.jsonl"
    transcript.write_text("".join(json.dumps(row) + "\n" for row in rows))
    home = tmp_path / "home"
    record = home / "sessions" / "abc-123.jsonl"
    record.parent.mkdir(parents=True)
    recorded = "".join(json.dumps({"event": "session-cost", "session": "abc-123", "cost_usd": cost,
                                   "checkpoint": "stop"}) + "\n" for cost in (0.5, 4.0))
    record.write_text(recorded)
    payload = {"session_id": "abc-123", "transcript_path": str(transcript), "cwd": str(clone)}

    code, out, err = run_cli(session_cost, [], stdin=json.dumps(payload), env={"VERI_HOME": str(home)})

    assert (code, out, err) == (0, "", "")
    assert record.read_text() == recorded


def test_a_stop_payload_whose_transcript_cost_differs_from_the_last_recorded_cost_appends_a_second_line(
        tmp_path, run_cli):
    session_cost = importlib.import_module("veri.session_cost")
    clone = tmp_path / "clone"
    (clone / ".git").mkdir(parents=True)
    (clone / ".git" / "config").write_text("[core]\n\tbare = false\n")
    usage = {"input_tokens": 1000000, "cache_read_input_tokens": 0, "cache_creation_input_tokens": 0,
             "output_tokens": 0}
    rows = [{"type": "user", "message": {"role": "user", "content": "/vdev 3154"}},
            {"type": "assistant", "timestamp": "2026-11-07T12:00:00.000Z",
             "message": {"id": "msg_1", "model": "claude-opus-5-5", "usage": usage}}]
    transcripts = tmp_path / "transcripts"
    transcripts.mkdir()
    transcript = transcripts / "abc-123.jsonl"
    transcript.write_text("".join(json.dumps(row) + "\n" for row in rows))
    home = tmp_path / "home"
    record = home / "sessions" / "abc-123.jsonl"
    record.parent.mkdir(parents=True)
    recorded = json.dumps({"event": "session-cost", "session": "abc-123", "cost_usd": 0.5,
                           "checkpoint": "stop"}) + "\n"
    record.write_text(recorded)
    payload = {"session_id": "abc-123", "transcript_path": str(transcript), "cwd": str(clone)}

    code, out, err = run_cli(session_cost, [], stdin=json.dumps(payload), env={"VERI_HOME": str(home)})

    assert (code, out, err) == (0, "", "")
    first, second = record.read_text().splitlines()
    assert first == recorded.rstrip("\n")
    assert (json.loads(second)["cost_usd"], json.loads(second)["checkpoint"]) == (pytest.approx(4.0), "stop")


def test_6625_a_turn_with_no_tokens_on_a_model_the_price_table_does_not_hold_leaves_the_session_cost_as_it_was(
        tmp_path, run_cli):
    session_cost = importlib.import_module("veri.session_cost")
    clone = tmp_path / "clone"
    (clone / ".git").mkdir(parents=True)
    (clone / ".git" / "config").write_text("[core]\n\tbare = false\n")
    usage = {"input_tokens": 0, "cache_read_input_tokens": 0, "cache_creation_input_tokens": 0, "output_tokens": 0}
    rows = [{"type": "user", "message": {"role": "user", "content": "/vdev 3154"}},
            {"type": "assistant", "timestamp": "2026-11-07T12:00:00.000Z",
             "message": {"id": "msg_1", "model": "claude-opus-5-5", "usage": dict(usage, input_tokens=1000000)}},
            {"type": "assistant", "timestamp": "2026-11-07T12:01:00.000Z",
             "message": {"id": "msg_2", "model": "claude-mystery-9", "usage": usage}}]
    transcript = tmp_path / "abc-123.jsonl"
    transcript.write_text("".join(json.dumps(row) + "\n" for row in rows))
    home = tmp_path / "home"
    payload = {"session_id": "abc-123", "transcript_path": str(transcript), "cwd": str(clone)}

    code, out, err = run_cli(session_cost, [], stdin=json.dumps(payload), env={"VERI_HOME": str(home)})

    assert (code, out, err) == (0, "", "")
    line = json.loads((home / "sessions" / "abc-123.jsonl").read_text())
    assert (line["turns"], line["cost_usd"]) == (2, pytest.approx(4.0))


@pytest.mark.parametrize("models", [["claude-mystery-9"], ["claude-mystery-9", "claude-opus-5-5"],
                                    ["claude-opus-5-5", "claude-mystery-9"]],
                         ids=["only-turn", "before-a-priced-turn", "after-a-priced-turn"])
def test_6625_a_turn_with_tokens_on_a_model_the_price_table_does_not_hold_records_a_null_session_cost(
        tmp_path, run_cli, models):
    session_cost = importlib.import_module("veri.session_cost")
    clone = tmp_path / "clone"
    (clone / ".git").mkdir(parents=True)
    (clone / ".git" / "config").write_text("[core]\n\tbare = false\n")
    usage = {"input_tokens": 0, "cache_read_input_tokens": 0, "cache_creation_input_tokens": 0, "output_tokens": 1000}
    rows = [{"type": "user", "message": {"role": "user", "content": "/vdev 3154"}}]
    rows += [{"type": "assistant", "timestamp": "2026-11-07T12:00:00.000Z",
              "message": {"id": f"msg_{number}", "model": model, "usage": usage}}
             for number, model in enumerate(models)]
    transcript = tmp_path / "abc-123.jsonl"
    transcript.write_text("".join(json.dumps(row) + "\n" for row in rows))
    home = tmp_path / "home"
    payload = {"session_id": "abc-123", "transcript_path": str(transcript), "cwd": str(clone)}

    code, out, err = run_cli(session_cost, [], stdin=json.dumps(payload), env={"VERI_HOME": str(home)})

    assert (code, out, err) == (0, "", "")
    line = json.loads((home / "sessions" / "abc-123.jsonl").read_text())
    assert (line["turns"], line["cost_usd"]) == (len(models), None)


def test_6625_a_turn_on_an_unnamed_model_whose_only_tokens_are_input_tokens_records_a_null_session_cost(
        tmp_path, run_cli):
    session_cost = importlib.import_module("veri.session_cost")
    clone = tmp_path / "clone"
    (clone / ".git").mkdir(parents=True)
    (clone / ".git" / "config").write_text("[core]\n\tbare = false\n")
    usage = {"input_tokens": 1000, "cache_read_input_tokens": 0, "cache_creation_input_tokens": 0, "output_tokens": 0}
    rows = [{"type": "user", "message": {"role": "user", "content": "/vdev 3154"}},
            {"type": "assistant", "timestamp": "2026-11-07T12:00:00.000Z",
             "message": {"id": "msg_1", "model": "claude-mystery-9", "usage": usage}}]
    transcript = tmp_path / "abc-123.jsonl"
    transcript.write_text("".join(json.dumps(row) + "\n" for row in rows))
    home = tmp_path / "home"
    payload = {"session_id": "abc-123", "transcript_path": str(transcript), "cwd": str(clone)}

    code, out, err = run_cli(session_cost, [], stdin=json.dumps(payload), env={"VERI_HOME": str(home)})

    assert (code, out, err) == (0, "", "")
    line = json.loads((home / "sessions" / "abc-123.jsonl").read_text())
    assert (line["turns"], line["cost_usd"]) == (1, None)


def test_6625_a_turn_on_an_unnamed_model_whose_only_tokens_are_cache_read_tokens_records_a_null_session_cost(
        tmp_path, run_cli):
    session_cost = importlib.import_module("veri.session_cost")
    clone = tmp_path / "clone"
    (clone / ".git").mkdir(parents=True)
    (clone / ".git" / "config").write_text("[core]\n\tbare = false\n")
    usage = {"input_tokens": 0, "cache_read_input_tokens": 1000, "cache_creation_input_tokens": 0, "output_tokens": 0}
    rows = [{"type": "user", "message": {"role": "user", "content": "/vdev 3154"}},
            {"type": "assistant", "timestamp": "2026-11-07T12:00:00.000Z",
             "message": {"id": "msg_1", "model": "claude-mystery-9", "usage": usage}}]
    transcript = tmp_path / "abc-123.jsonl"
    transcript.write_text("".join(json.dumps(row) + "\n" for row in rows))
    home = tmp_path / "home"
    payload = {"session_id": "abc-123", "transcript_path": str(transcript), "cwd": str(clone)}

    code, out, err = run_cli(session_cost, [], stdin=json.dumps(payload), env={"VERI_HOME": str(home)})

    assert (code, out, err) == (0, "", "")
    line = json.loads((home / "sessions" / "abc-123.jsonl").read_text())
    assert (line["turns"], line["cost_usd"]) == (1, None)


def test_6625_a_turn_on_an_unnamed_model_whose_only_tokens_are_cache_write_tokens_records_a_null_session_cost(
        tmp_path, run_cli):
    session_cost = importlib.import_module("veri.session_cost")
    clone = tmp_path / "clone"
    (clone / ".git").mkdir(parents=True)
    (clone / ".git" / "config").write_text("[core]\n\tbare = false\n")
    usage = {"input_tokens": 0, "cache_read_input_tokens": 0, "cache_creation_input_tokens": 1000, "output_tokens": 0}
    rows = [{"type": "user", "message": {"role": "user", "content": "/vdev 3154"}},
            {"type": "assistant", "timestamp": "2026-11-07T12:00:00.000Z",
             "message": {"id": "msg_1", "model": "claude-mystery-9", "usage": usage}}]
    transcript = tmp_path / "abc-123.jsonl"
    transcript.write_text("".join(json.dumps(row) + "\n" for row in rows))
    home = tmp_path / "home"
    payload = {"session_id": "abc-123", "transcript_path": str(transcript), "cwd": str(clone)}

    code, out, err = run_cli(session_cost, [], stdin=json.dumps(payload), env={"VERI_HOME": str(home)})

    assert (code, out, err) == (0, "", "")
    line = json.loads((home / "sessions" / "abc-123.jsonl").read_text())
    assert (line["turns"], line["cost_usd"]) == (1, None)


def test_6625_a_stop_payload_whose_unpriced_session_has_the_last_recorded_null_cost_and_turns_appends_nothing(
        tmp_path, run_cli):
    session_cost = importlib.import_module("veri.session_cost")
    clone = tmp_path / "clone"
    (clone / ".git").mkdir(parents=True)
    (clone / ".git" / "config").write_text("[core]\n\tbare = false\n")
    usage = {"input_tokens": 0, "cache_read_input_tokens": 0, "cache_creation_input_tokens": 0, "output_tokens": 1000}
    rows = [{"type": "user", "message": {"role": "user", "content": "/vdev 3154"}},
            {"type": "assistant", "timestamp": "2026-11-07T12:00:00.000Z",
             "message": {"id": "msg_1", "model": "claude-mystery-9", "usage": usage}}]
    transcript = tmp_path / "abc-123.jsonl"
    transcript.write_text("".join(json.dumps(row) + "\n" for row in rows))
    home = tmp_path / "home"
    record = home / "sessions" / "abc-123.jsonl"
    record.parent.mkdir(parents=True)
    recorded = json.dumps({"event": "session-cost", "session": "abc-123", "turns": 1, "cost_usd": None,
                           "checkpoint": "stop"}) + "\n"
    record.write_text(recorded)
    payload = {"session_id": "abc-123", "transcript_path": str(transcript), "cwd": str(clone)}

    code, out, err = run_cli(session_cost, [], stdin=json.dumps(payload), env={"VERI_HOME": str(home)})

    assert (code, out, err) == (0, "", "")
    assert record.read_text() == recorded


def test_6625_a_stop_payload_whose_unpriced_session_has_more_turns_than_the_last_recorded_null_cost_line_appends_a_line(
        tmp_path, run_cli):
    session_cost = importlib.import_module("veri.session_cost")
    clone = tmp_path / "clone"
    (clone / ".git").mkdir(parents=True)
    (clone / ".git" / "config").write_text("[core]\n\tbare = false\n")
    usage = {"input_tokens": 0, "cache_read_input_tokens": 0, "cache_creation_input_tokens": 0, "output_tokens": 1000}
    rows = [{"type": "user", "message": {"role": "user", "content": "/vdev 3154"}}]
    rows += [{"type": "assistant", "timestamp": "2026-11-07T12:00:00.000Z",
              "message": {"id": f"msg_{number}", "model": "claude-mystery-9", "usage": usage}}
             for number in (1, 2)]
    transcript = tmp_path / "abc-123.jsonl"
    transcript.write_text("".join(json.dumps(row) + "\n" for row in rows))
    home = tmp_path / "home"
    record = home / "sessions" / "abc-123.jsonl"
    record.parent.mkdir(parents=True)
    recorded = json.dumps({"event": "session-cost", "session": "abc-123", "turns": 1, "cost_usd": None,
                           "checkpoint": "stop"}) + "\n"
    record.write_text(recorded)
    payload = {"session_id": "abc-123", "transcript_path": str(transcript), "cwd": str(clone)}

    code, out, err = run_cli(session_cost, [], stdin=json.dumps(payload), env={"VERI_HOME": str(home)})

    assert (code, out, err) == (0, "", "")
    lines = [json.loads(line) for line in record.read_text().splitlines()]
    assert [(line["turns"], line["cost_usd"]) for line in lines] == [(1, None), (2, None)]


def test_a_stop_payload_whose_transcript_holds_no_priced_usage_appends_nothing_and_creates_no_file(tmp_path, run_cli):
    session_cost = importlib.import_module("veri.session_cost")
    clone = tmp_path / "clone"
    (clone / ".git").mkdir(parents=True)
    (clone / ".git" / "config").write_text("[core]\n\tbare = false\n")
    rows = [{"type": "user", "message": {"role": "user", "content": "/vdev 3154"}},
            {"type": "assistant", "timestamp": "2026-11-07T12:00:00.000Z",
             "message": {"id": "msg_1", "model": "claude-opus-5-5", "content": [{"type": "text", "text": "hi"}]}}]
    transcript = tmp_path / "abc-123.jsonl"
    transcript.write_text("".join(json.dumps(row) + "\n" for row in rows))
    home = tmp_path / "home"
    home.mkdir()
    payload = {"session_id": "abc-123", "transcript_path": str(transcript), "cwd": str(clone)}

    code, out, err = run_cli(session_cost, [], stdin=json.dumps(payload), env={"VERI_HOME": str(home)})

    assert (code, out, err) == (0, "", "")
    assert list(home.iterdir()) == []


def test_an_unreadable_stop_payload_exits_0_with_at_most_one_stderr_line_and_writes_no_file(tmp_path, run_cli):
    session_cost = importlib.import_module("veri.session_cost")
    home = tmp_path / "home"
    home.mkdir()

    code, out, err = run_cli(session_cost, [], stdin="not json {", env={"VERI_HOME": str(home)})

    assert (code, out) == (0, "")
    assert len(err.splitlines()) <= 1
    assert list(home.iterdir()) == []


def test_a_stop_payload_for_a_transcript_whose_only_tool_call_holds_an_unterminated_quote_appends_its_line_with_issues_empty(
        tmp_path, run_cli):
    session_cost = importlib.import_module("veri.session_cost")
    clone = tmp_path / "clone"
    (clone / ".git").mkdir(parents=True)
    (clone / ".git" / "config").write_text("[core]\n\tbare = false\n")
    usage = {"input_tokens": 1000000, "cache_read_input_tokens": 0, "cache_creation_input_tokens": 0,
             "output_tokens": 0}
    call = {"type": "tool_use", "id": "toolu_1", "name": "Bash", "input": {"command": 'echo "abc'}}
    rows = [{"type": "user", "message": {"role": "user", "content": "/vdev 3154"}},
            {"type": "assistant", "timestamp": "2026-11-07T12:00:00.000Z",
             "message": {"id": "msg_1", "model": "claude-opus-5-5", "usage": usage, "content": [call]}}]
    transcript = tmp_path / "abc-123.jsonl"
    transcript.write_text("".join(json.dumps(row) + "\n" for row in rows))
    home = tmp_path / "home"
    home.mkdir()
    payload = {"session_id": "abc-123", "transcript_path": str(transcript), "cwd": str(clone)}

    code, out, err = run_cli(session_cost, [], stdin=json.dumps(payload), env={"VERI_HOME": str(home)})

    assert (code, out, err) == (0, "", "")
    line = json.loads((home / "sessions" / "abc-123.jsonl").read_text())
    assert line["issues"] == ""


def test_a_stop_payload_whose_transcript_path_names_a_missing_file_exits_0_with_at_most_one_stderr_line_and_writes_no_file(
        tmp_path, run_cli):
    session_cost = importlib.import_module("veri.session_cost")
    clone = tmp_path / "clone"
    (clone / ".git").mkdir(parents=True)
    (clone / ".git" / "config").write_text("[core]\n\tbare = false\n")
    home = tmp_path / "home"
    home.mkdir()
    payload = {"session_id": "abc-123", "transcript_path": str(tmp_path / "missing.jsonl"), "cwd": str(clone)}

    code, out, err = run_cli(session_cost, [], stdin=json.dumps(payload), env={"VERI_HOME": str(home)})

    assert (code, out) == (0, "")
    assert len(err.splitlines()) <= 1
    assert list(home.iterdir()) == []


def test_a_stop_payload_whose_veri_home_is_a_regular_file_exits_0_with_at_most_one_stderr_line_and_leaves_it_unchanged(
        tmp_path, run_cli):
    session_cost = importlib.import_module("veri.session_cost")
    clone = tmp_path / "clone"
    (clone / ".git").mkdir(parents=True)
    (clone / ".git" / "config").write_text("[core]\n\tbare = false\n")
    usage = {"input_tokens": 1000000, "cache_read_input_tokens": 0, "cache_creation_input_tokens": 0,
             "output_tokens": 0}
    rows = [{"type": "user", "message": {"role": "user", "content": "/vdev 3154"}},
            {"type": "assistant", "timestamp": "2026-11-07T12:00:00.000Z",
             "message": {"id": "msg_1", "model": "claude-opus-5-5", "usage": usage, "content": []}}]
    transcript = tmp_path / "abc-123.jsonl"
    transcript.write_text("".join(json.dumps(row) + "\n" for row in rows))
    home = tmp_path / "home"
    home.write_text("not a directory\n")
    payload = {"session_id": "abc-123", "transcript_path": str(transcript), "cwd": str(clone)}

    code, out, err = run_cli(session_cost, [], stdin=json.dumps(payload), env={"VERI_HOME": str(home)})

    assert (code, out) == (0, "")
    assert len(err.splitlines()) <= 1
    assert home.read_text() == "not a directory\n"


def test_a_stop_payload_whose_transcript_path_names_a_directory_exits_0_with_at_most_one_stderr_line_and_writes_no_file(
        tmp_path, run_cli):
    session_cost = importlib.import_module("veri.session_cost")
    clone = tmp_path / "clone"
    (clone / ".git").mkdir(parents=True)
    (clone / ".git" / "config").write_text("[core]\n\tbare = false\n")
    home = tmp_path / "home"
    home.mkdir()
    payload = {"session_id": "abc-123", "transcript_path": str(tmp_path), "cwd": str(clone)}

    code, out, err = run_cli(session_cost, [], stdin=json.dumps(payload), env={"VERI_HOME": str(home)})

    assert (code, out) == (0, "")
    assert len(err.splitlines()) <= 1
    assert list(home.iterdir()) == []


def test_a_stop_payload_lacking_transcript_path_exits_0_with_at_most_one_stderr_line_and_writes_no_file(
        tmp_path, run_cli):
    session_cost = importlib.import_module("veri.session_cost")
    clone = tmp_path / "clone"
    (clone / ".git").mkdir(parents=True)
    (clone / ".git" / "config").write_text("[core]\n\tbare = false\n")
    home = tmp_path / "home"
    home.mkdir()
    payload = {"session_id": "abc-123", "cwd": str(clone)}

    code, out, err = run_cli(session_cost, [], stdin=json.dumps(payload), env={"VERI_HOME": str(home)})

    assert (code, out) == (0, "")
    assert len(err.splitlines()) <= 1
    assert list(home.iterdir()) == []


@pytest.mark.parametrize("malformed", ["payload-not-an-object", "payload-lacking-session-id",
                                       "transcript-non-json-line", "sessions-last-line-not-json"])
def test_a_malformed_stop_input_exits_0_with_at_most_one_stderr_line(tmp_path, run_cli, malformed):
    session_cost = importlib.import_module("veri.session_cost")
    clone = tmp_path / "clone"
    (clone / ".git").mkdir(parents=True)
    (clone / ".git" / "config").write_text("[core]\n\tbare = false\n")
    usage = {"input_tokens": 1000, "cache_read_input_tokens": 0, "cache_creation_input_tokens": 0, "output_tokens": 0}
    rows = [{"type": "user", "message": {"role": "user", "content": "/vdev"}},
            {"type": "assistant", "message": {"id": "msg_1", "model": "claude-opus-5-5", "usage": usage}}]
    transcript = tmp_path / "abc-123.jsonl"
    text = "".join(json.dumps(row) + "\n" for row in rows)
    transcript.write_text(text + "{not json\n" if malformed == "transcript-non-json-line" else text)
    home = tmp_path / "home"
    (home / "sessions").mkdir(parents=True)
    if malformed == "sessions-last-line-not-json":
        (home / "sessions" / "abc-123.jsonl").write_text("{not json\n")
    payload = {"session_id": "abc-123", "transcript_path": str(transcript), "cwd": str(clone)}
    if malformed == "payload-lacking-session-id":
        del payload["session_id"]
    stdin = json.dumps([payload] if malformed == "payload-not-an-object" else payload)

    code, out, err = run_cli(session_cost, [], stdin=stdin, env={"VERI_HOME": str(home)})

    assert (code, out) == (0, "")
    assert len(err.splitlines()) <= 1
    recorded = {path.name: path.read_text() for path in (home / "sessions").iterdir()}
    assert recorded == ({"abc-123.jsonl": "{not json\n"} if malformed == "sessions-last-line-not-json" else {})
