"""Cases for run-conductor.sh that start a real process."""
import importlib
import json
import os
import re
import subprocess
import sys
import tempfile

import pytest

from conftest import SCRIPTS
from run_conductor_process_support import (  # noqa: F401  (other test files import them from here)
    conductor_that_prints,
    events_named,
    fake_claude_exiting,
    fake_pin,
    fake_snapshot,
    issue_body_fetch_answers_empty,  # noqa: F401
    past_the_guards,
    result_record,
    scratch_tmpdir,
    state_label_clearing_answers_removed,  # noqa: F401
)


@pytest.mark.process("run-conductor.sh run as a real shim over veri/run_conductor.py, refusing an empty issue before any fetch")
def test_run_conductor_sh_with_an_empty_issue_forwards_it_to_the_module_and_returns_2_with_the_usage_line_alone(tmp_path):
    ran = subprocess.run([str(SCRIPTS / "run-conductor.sh"), ""], cwd=tmp_path, capture_output=True, text=True,
                         env={"VERI_HOME": os.environ["VERI_HOME"],
                              "PATH": os.path.dirname(sys.executable) + ":/usr/bin:/bin", "VERI_BASH_MAJOR": "5",
                              "PYTHONDONTWRITEBYTECODE": "1"})

    assert (ran.returncode, ran.stdout, ran.stderr) == (2, "", "usage: run-conductor.sh <issue>\n")


@pytest.mark.process("a real stub process standing in for claude -p, started by conductor_launch.conduct")
def test_conduct_appends_one_conductor_usage_line_from_the_streams_result_record_to_the_worktree_and_the_journal_5164(
        tmp_path, monkeypatch):
    record = {"type": "result", "subtype": "success", "is_error": False, "result": "ok", "duration_ms": 228265,
              "duration_api_ms": 84513, "num_turns": 12, "total_cost_usd": 1.2345,
              "usage": {"input_tokens": 31, "output_tokens": 4200, "cache_read_input_tokens": 90000,
                        "cache_creation_input_tokens": 1500},
              "modelUsage": {"claude-opus": {"costUSD": 1.2345}}}
    (tmp_path / ".git").mkdir()
    worktree = tmp_path / ".tdd" / "wt" / "5164"
    (worktree / ".git").mkdir(parents=True)
    (worktree / ".git" / "config").write_text('[remote "origin"]\n\turl = https://github.com/acme/widgets.git\n')
    (tmp_path / "stream").write_text(json.dumps(record) + "\n")
    stub = tmp_path / "stub-claude"
    stub.write_text('#!/bin/sh\ncat > /dev/null\ncat "%s/stream"\n' % tmp_path)
    stub.chmod(0o755)
    monkeypatch.chdir(tmp_path)
    monkeypatch.setenv("CLAUDE_BIN", str(stub))
    monkeypatch.setenv("VERI_HOME", str(tmp_path / "home"))
    monkeypatch.setenv("PATH", os.path.dirname(sys.executable) + ":/usr/bin:/bin")
    conductor_launch = importlib.import_module("veri.conductor_launch")
    monkeypatch.setattr(conductor_launch, "closed", lambda issue: True)

    conductor_launch.conduct("", "5164", dict(os.environ))

    expected = {"event": "usage", "issue": "5164", "actor": "conductor", "phase": "", "step": "",
                "duration_ms": "228265", "duration_api_ms": "84513", "num_turns": "12", "total_cost_usd": "1.2345",
                "input_tokens": "31", "output_tokens": "4200", "cache_read_input_tokens": "90000",
                "cache_creation_input_tokens": "1500", "model": "claude-opus",
                "model_usage": '{"claude-opus": {"costUSD": 1.2345}}'}
    found = {}
    for name, path in (("worktree", worktree / ".tdd" / "events.jsonl"),
                       ("journal", tmp_path / "home" / "runs" / "acme-widgets" / "5164.jsonl")):
        rows = [json.loads(row) for row in path.read_text().splitlines()]
        found[name] = ([row["event"] for row in rows],
                       [{key: value for key, value in row.items()
                         if key not in ("ts", "awake", "attempt", "skill_commit")}
                        for row in rows if row["event"] == "usage"])
    appended = (["conductor-start", "usage"], [expected])
    assert found == {"worktree": appended, "journal": appended}


@pytest.mark.process("a real stub process standing in for claude -p, started by conductor_launch.conduct")
def test_conduct_relays_a_stream_with_a_non_utf8_line_before_the_result_record_in_full_and_appends_the_one_conductor_usage_line_5164(
        tmp_path, monkeypatch, capfdbinary):
    record = {"type": "result", "subtype": "success", "is_error": False, "result": "ok", "duration_ms": 228265,
              "duration_api_ms": 84513, "num_turns": 12, "total_cost_usd": 1.2345,
              "usage": {"input_tokens": 31, "output_tokens": 4200, "cache_read_input_tokens": 90000,
                        "cache_creation_input_tokens": 1500},
              "modelUsage": {"claude-opus": {"costUSD": 1.2345}}}
    stream = b'{"type":"assistant","text":"\xff\xfe"}\n' + json.dumps(record).encode() + b"\n"
    (tmp_path / ".git").mkdir()
    worktree = tmp_path / ".tdd" / "wt" / "5164"
    (worktree / ".git").mkdir(parents=True)
    (worktree / ".git" / "config").write_text('[remote "origin"]\n\turl = https://github.com/acme/widgets.git\n')
    (tmp_path / "stream").write_bytes(stream)
    stub = tmp_path / "stub-claude"
    stub.write_text('#!/bin/sh\ncat > /dev/null\ncat "%s/stream"\n' % tmp_path)
    stub.chmod(0o755)
    monkeypatch.chdir(tmp_path)
    monkeypatch.setenv("CLAUDE_BIN", str(stub))
    monkeypatch.setenv("VERI_HOME", str(tmp_path / "home"))
    monkeypatch.setenv("PATH", os.path.dirname(sys.executable) + ":/usr/bin:/bin")
    conductor_launch = importlib.import_module("veri.conductor_launch")
    monkeypatch.setattr(conductor_launch, "closed", lambda issue: True)

    conductor_launch.conduct("", "5164", dict(os.environ))

    relayed = capfdbinary.readouterr().out
    found = {}
    for name, path in (("worktree", worktree / ".tdd" / "events.jsonl"),
                       ("journal", tmp_path / "home" / "runs" / "acme-widgets" / "5164.jsonl")):
        rows = [json.loads(row) for row in path.read_text().splitlines()]
        found[name] = [(row["actor"], row["total_cost_usd"]) for row in rows if row["event"] == "usage"]
    appended = [("conductor", "1.2345")]
    assert (relayed, found) == (stream, {"worktree": appended, "journal": appended})


@pytest.mark.process("a real stub process standing in for claude -p, started by conductor_launch.conduct")
def test_conduct_appends_no_usage_line_to_the_worktree_or_the_journal_when_the_stream_carries_no_result_record_5164(
        tmp_path, monkeypatch):
    turn = {"type": "assistant", "message": {"role": "assistant", "model": "claude-opus",
            "usage": {"input_tokens": 31, "output_tokens": 4200, "cache_read_input_tokens": 90000,
                      "cache_creation_input_tokens": 1500}}}
    (tmp_path / ".git").mkdir()
    worktree = tmp_path / ".tdd" / "wt" / "5164"
    (worktree / ".git").mkdir(parents=True)
    (worktree / ".git" / "config").write_text('[remote "origin"]\n\turl = https://github.com/acme/widgets.git\n')
    (tmp_path / "stream").write_text(json.dumps(turn) + "\n")
    stub = tmp_path / "stub-claude"
    stub.write_text('#!/bin/sh\ncat > /dev/null\ncat "%s/stream"\n' % tmp_path)
    stub.chmod(0o755)
    monkeypatch.chdir(tmp_path)
    monkeypatch.setenv("CLAUDE_BIN", str(stub))
    monkeypatch.setenv("VERI_HOME", str(tmp_path / "home"))
    monkeypatch.setenv("PATH", os.path.dirname(sys.executable) + ":/usr/bin:/bin")
    conductor_launch = importlib.import_module("veri.conductor_launch")

    conductor_launch.conduct("", "5164", dict(os.environ))

    found = {}
    for name, path in (("worktree", worktree / ".tdd" / "events.jsonl"),
                       ("journal", tmp_path / "home" / "runs" / "acme-widgets" / "5164.jsonl")):
        found[name] = [json.loads(row)["event"] for row in path.read_text().splitlines()]
    assert found == {"worktree": ["conductor-start"], "journal": ["conductor-start"]}


@pytest.mark.process("a real stub process standing in for claude -p, started by conductor_launch.conduct")
def test_conduct_rewrites_the_metrics_file_beside_the_journal_after_the_conductor_usage_line_with_its_exact_cost_5164(
        tmp_path, monkeypatch):
    record = {"type": "result", "subtype": "success", "is_error": False, "result": "ok", "duration_ms": 228265,
              "duration_api_ms": 84513, "num_turns": 12, "total_cost_usd": 1.2345,
              "usage": {"input_tokens": 31, "output_tokens": 4200, "cache_read_input_tokens": 90000,
                        "cache_creation_input_tokens": 1500},
              "modelUsage": {"claude-opus": {"costUSD": 1.2345}}}
    (tmp_path / ".git").mkdir()
    worktree = tmp_path / ".tdd" / "wt" / "5164"
    (worktree / ".git").mkdir(parents=True)
    (worktree / ".git" / "config").write_text('[remote "origin"]\n\turl = https://github.com/acme/widgets.git\n')
    (tmp_path / "stream").write_text(json.dumps(record) + "\n")
    stub = tmp_path / "stub-claude"
    stub.write_text('#!/bin/sh\ncat > /dev/null\ncat "%s/stream"\n' % tmp_path)
    stub.chmod(0o755)
    monkeypatch.chdir(tmp_path)
    monkeypatch.setenv("CLAUDE_BIN", str(stub))
    monkeypatch.setenv("VERI_HOME", str(tmp_path / "home"))
    monkeypatch.setenv("PATH", os.path.dirname(sys.executable) + ":/usr/bin:/bin")
    conductor_launch = importlib.import_module("veri.conductor_launch")
    monkeypatch.setattr(conductor_launch, "closed", lambda issue: True)

    conductor_launch.conduct("", "5164", dict(os.environ))

    published = tmp_path / "home" / "runs" / "acme-widgets" / "5164.metrics.json"
    conductor = json.loads(published.read_text())["conductor"] if published.exists() else {}
    assert (conductor.get("cost_usd"), conductor.get("estimated")) == (1.2345, False)


@pytest.mark.process("a real stub process standing in for claude -p, started by conductor_launch.conduct")
def test_conduct_keeps_the_conductors_exit_code_and_names_the_append_in_one_stderr_line_when_the_usage_line_is_short_written_5164(
        tmp_path, monkeypatch, capfd):
    record = {"type": "result", "subtype": "error_during_execution", "is_error": True, "result": "no",
              "duration_ms": 228265, "duration_api_ms": 84513, "num_turns": 12, "total_cost_usd": 1.2345,
              "usage": {"input_tokens": 31, "output_tokens": 4200, "cache_read_input_tokens": 90000,
                        "cache_creation_input_tokens": 1500},
              "modelUsage": {"claude-opus": {"costUSD": 1.2345}}}
    (tmp_path / ".git").mkdir()
    (tmp_path / ".tdd" / "wt" / "5164" / ".git").mkdir(parents=True)
    (tmp_path / "stream").write_text(json.dumps(record) + "\n")
    stub = tmp_path / "stub-claude"
    stub.write_text('#!/bin/sh\ncat > /dev/null\ncat "%s/stream"\nexit 1\n' % tmp_path)
    stub.chmod(0o755)
    monkeypatch.chdir(tmp_path)
    monkeypatch.setenv("CLAUDE_BIN", str(stub))
    monkeypatch.setenv("VERI_HOME", str(tmp_path / "home"))
    monkeypatch.setenv("PATH", os.path.dirname(sys.executable) + ":/usr/bin:/bin")
    conductor_launch = importlib.import_module("veri.conductor_launch")
    write = os.write

    def short_on_the_usage_line(fd, data):
        if re.search(rb'"event": ?"usage"', data) and re.search(rb'"actor": ?"conductor"', data):
            return write(fd, data[:-1])
        return write(fd, data)

    monkeypatch.setattr(os, "write", short_on_the_usage_line)

    try:
        code = conductor_launch.conduct("", "5164", dict(os.environ))
    except SystemExit as exc:
        code = exc.code

    lines = capfd.readouterr().err.splitlines()
    assert (code, len(lines), all("events.jsonl" in line for line in lines)) == (1, 1, True), lines


@pytest.mark.process("a real stub process standing in for claude -p, started by conductor_launch.conduct")
def test_conduct_keeps_the_conductors_exit_code_and_names_the_rewrite_in_one_stderr_line_when_the_metrics_file_cannot_be_written_after_the_usage_line_5164(
        tmp_path, monkeypatch, capfd):
    record = {"type": "result", "subtype": "error_during_execution", "is_error": True, "result": "no",
              "duration_ms": 228265, "duration_api_ms": 84513, "num_turns": 12, "total_cost_usd": 1.2345,
              "usage": {"input_tokens": 31, "output_tokens": 4200, "cache_read_input_tokens": 90000,
                        "cache_creation_input_tokens": 1500},
              "modelUsage": {"claude-opus": {"costUSD": 1.2345}}}
    (tmp_path / ".git").mkdir()
    worktree = tmp_path / ".tdd" / "wt" / "5164"
    (worktree / ".git").mkdir(parents=True)
    (worktree / ".git" / "config").write_text('[remote "origin"]\n\turl = https://github.com/acme/widgets.git\n')
    (tmp_path / "stream").write_text(json.dumps(record) + "\n")
    stub = tmp_path / "stub-claude"
    stub.write_text('#!/bin/sh\ncat > /dev/null\ncat "%s/stream"\nexit 1\n' % tmp_path)
    stub.chmod(0o755)
    monkeypatch.chdir(tmp_path)
    monkeypatch.setenv("CLAUDE_BIN", str(stub))
    monkeypatch.setenv("VERI_HOME", str(tmp_path / "home"))
    monkeypatch.setenv("PATH", os.path.dirname(sys.executable) + ":/usr/bin:/bin")
    conductor_launch = importlib.import_module("veri.conductor_launch")
    runs = tmp_path / "home" / "runs" / "acme-widgets"
    mkstemp = tempfile.mkstemp

    def refused_beside_the_journal(*args, **kwargs):
        if os.path.realpath(kwargs.get("dir") or "") == os.path.realpath(runs):
            raise PermissionError(13, "Permission denied", str(runs))
        return mkstemp(*args, **kwargs)

    monkeypatch.setattr(tempfile, "mkstemp", refused_beside_the_journal)

    try:
        code = conductor_launch.conduct("", "5164", dict(os.environ))
    except SystemExit as exc:
        code = exc.code

    lines = capfd.readouterr().err.splitlines()
    target = str(runs / "5164.metrics.json")
    assert (code, len(lines), all(target in line for line in lines)) == (1, 1, True), lines


for path in (SCRIPTS, SCRIPTS / "veri"):
    if str(path) not in sys.path:
        sys.path.insert(0, str(path))


def test_cli_with_help_as_the_issue_exits_2_with_the_usage_line_creates_no_run_worktree_and_never_launches_claude_3218(
        tmp_path, monkeypatch, run_cli):
    past_the_guards(monkeypatch)
    monkeypatch.delenv("VERI_NEW_SKILL", raising=False)
    scratch_tmpdir(tmp_path, monkeypatch)
    run_conductor = importlib.import_module("veri.run_conductor")
    launches = fake_claude_exiting(monkeypatch, 0, 0)
    cwd = tmp_path / "cwd"
    cwd.mkdir()

    code, out, err = run_cli(run_conductor, ["--help"], cwd=cwd)

    assert (code, out, err, (cwd / ".tdd" / "wt" / "--help").exists(), [args[:1] for args, _ in launches]) == (
        0, "usage: run-conductor.sh <issue>\n", "", False, [])


def test_cli_with_a_non_numeric_or_zero_issue_exits_2_with_the_usage_line_creates_no_run_worktree_and_never_launches_claude_3218(
        tmp_path, monkeypatch, run_cli):
    past_the_guards(monkeypatch)
    monkeypatch.delenv("VERI_NEW_SKILL", raising=False)
    scratch_tmpdir(tmp_path, monkeypatch)
    run_conductor = importlib.import_module("veri.run_conductor")
    launches = fake_claude_exiting(monkeypatch, 0, 0)
    cwd = tmp_path / "cwd"
    cwd.mkdir()

    results = {}
    for issue in ("abc", "0"):
        code, out, err = run_cli(run_conductor, [issue], cwd=cwd)
        results[issue] = (code, out, err, (cwd / ".tdd" / "wt" / issue).exists(), [args[:1] for args, _ in launches])

    refusal = (2, "", "usage: run-conductor.sh <issue>\n", False, [])
    assert results == {"abc": refusal, "0": refusal}


def test_cli_the_needs_user_bail_also_posts_an_issue_comment_quoting_only_the_last_paragraph_of_the_result_1866(
        tmp_path, monkeypatch, run_cli):
    past_the_guards(monkeypatch)
    scratch_tmpdir(tmp_path, monkeypatch)
    run_conductor = importlib.import_module("veri.run_conductor")
    gh_calls = conductor_that_prints(monkeypatch, tmp_path, ["phase-start"],
                                     result_record("Options A, B or C.\n\nWhich option do you want?"))

    code, _, stderr = run_cli(run_conductor, ["4242"], cwd=tmp_path)

    logged = " ".join(" ".join(call) for call in gh_calls)
    assert (code, "4242" in logged and "Which option do you want?" in logged and "Options A, B or C." not in logged) == (0, True), stderr + logged


def test_cli_the_needs_user_comment_under_the_rest_driver_posts_over_the_issue_comments_route_with_the_body_as_a_field_starts_no_gh_issue_and_quotes_only_the_last_paragraph_1974(
        tmp_path, monkeypatch, run_cli):
    past_the_guards(monkeypatch)
    scratch_tmpdir(tmp_path, monkeypatch)
    monkeypatch.setenv("VERI_GH_DRIVER", "rest")
    run_conductor = importlib.import_module("veri.run_conductor")
    gh_calls = conductor_that_prints(monkeypatch, tmp_path, ["phase-start"],
                                     result_record("Options A, B or C.\n\nWhich option do you want?"))

    code, _, stderr = run_cli(run_conductor, ["4242"], cwd=tmp_path)

    posted = [call for call in gh_calls if call[:2] == ["api", "repos/{owner}/{repo}/issues/4242/comments"]]
    bodies = [arg for call in posted for arg in call if arg.startswith("body=")]
    assert (code, [call for call in gh_calls if call[:1] == ["issue"]], len(bodies),
            "Which option do you want?" in "".join(bodies), "Options A, B or C." in "".join(bodies)) == (
        0, [], 1, True, False), stderr + repr(gh_calls)


def test_cli_a_needs_user_comment_that_github_refuses_is_reported_on_stderr_naming_the_issue_and_the_exit_code_stays_0_1974(
        tmp_path, monkeypatch, run_cli):
    past_the_guards(monkeypatch)
    scratch_tmpdir(tmp_path, monkeypatch)
    run_conductor = importlib.import_module("veri.run_conductor")
    conductor_launch = importlib.import_module("veri.conductor_launch")
    github = conductor_launch.github
    conductor_that_prints(monkeypatch, tmp_path, ["phase-start"], result_record("Which option do you want?"))

    def refuse(number, body):
        raise github.NoAnswer("")

    monkeypatch.setattr(github, "gh_issue_comment", refuse)

    code, _, stderr = run_cli(run_conductor, ["4242"], cwd=tmp_path)

    assert (code, "needs-user comment" in stderr and "4242" in stderr) == (0, True), stderr


def test_cli_a_needs_user_comment_posts_the_conductors_last_paragraph_with_no_absolute_local_path_4270(
        tmp_path, monkeypatch, run_cli):
    past_the_guards(monkeypatch)
    scratch_tmpdir(tmp_path, monkeypatch)
    monkeypatch.setenv("HOME", "/Users/someone-else")
    run_conductor = importlib.import_module("veri.run_conductor")
    conductor_launch = importlib.import_module("veri.conductor_launch")
    github = conductor_launch.github
    conductor_that_prints(monkeypatch, tmp_path, ["phase-start"],
                          result_record("Earlier words.\n\nzulu leak: see /Users/someone/x.py and /tmp/y"))
    posted = []
    monkeypatch.setattr(github, "gh_issue_comment", lambda number, body: posted.append(body))

    code, _, stderr = run_cli(run_conductor, ["4242"], cwd=tmp_path)

    body = posted[0] if posted else ""
    assert (code, len(posted), [p for p in ("/Users/someone/x.py", "/tmp/y") if p in body]) == (0, 1, []), stderr + body
    assert "zulu leak" in body


def test_cli_a_conductor_exiting_0_over_an_open_log_whose_issue_thread_already_carries_a_done_comment_gets_no_needs_user_bail_and_no_comment_2070(
        tmp_path, monkeypatch, run_cli):
    past_the_guards(monkeypatch)
    scratch_tmpdir(tmp_path, monkeypatch)
    run_conductor = importlib.import_module("veri.run_conductor")
    gh_calls = conductor_that_prints(monkeypatch, tmp_path, ["done", "resume"],
                                     result_record("Which option do you want?"))
    done = "### ✅ Done\n\nhttps://github.com/ztrange/veri/pull/2066"
    thread = json.dumps({"comments": [{"author_association": "OWNER", "user": {"login": "veri-operator"}, "body": done}], "body": done})
    recorded = subprocess.run

    def gh_answering_the_thread(args, *a, **kwargs):
        args = list(args)
        if args[:1] == ["gh"] and "needs-user" not in " ".join(args) and "comment" not in args[1:2] and not any(
                arg.startswith("body=") for arg in args):
            gh_calls.append(args[1:])
            return subprocess.CompletedProcess(args, 0, thread.encode() if not kwargs.get("text") else thread, b"")
        return recorded(args, *a, **kwargs)

    monkeypatch.setattr(subprocess, "run", gh_answering_the_thread)

    code, _, stderr = run_cli(run_conductor, ["4242"], cwd=tmp_path)

    posted = [call for call in gh_calls if "needs-user" in " ".join(call)]
    assert (code, [r.get("event") for r in events_named(tmp_path)], posted) == (0, ["done", "resume"], []), stderr


@pytest.mark.parametrize("driver", ["graphql", "auto"])
def test_cli_a_conductor_exiting_0_with_no_run_end_mark_finds_a_done_comment_posted_since_the_last_resume_under_the_graphql_and_auto_drivers_and_writes_no_needs_user_bail_3991(
        tmp_path, monkeypatch, run_cli, driver):
    past_the_guards(monkeypatch)
    scratch_tmpdir(tmp_path, monkeypatch)
    monkeypatch.setenv("VERI_GH_DRIVER", driver)
    run_conductor = importlib.import_module("veri.run_conductor")
    gh_calls = conductor_that_prints(monkeypatch, tmp_path, ["done", "resume"],
                                     result_record("Which option do you want?"))
    done = {"author_association": "OWNER", "user": {"login": "veri-operator"}, "body": "### ✅ Done\n\nhttps://github.com/ztrange/veri/pull/2066", "created_at": "2099-01-02T00:00:00Z"}
    thread = json.dumps([done])
    help_text = "Work seamlessly with GitHub from the command line.\n"
    recorded = subprocess.run

    def gh_reading_the_thread_only_through_gh_api(args, *a, **kwargs):
        args = list(args)
        if args == ["gh"]:
            gh_calls.append([])
            return subprocess.CompletedProcess(args, 0, help_text if kwargs.get("text") else help_text.encode(), b"")
        if args[:2] == ["gh", "api"] and "/issues/4242/comments?" in args[2] and len(args) == 3:
            gh_calls.append(args[1:])
            return subprocess.CompletedProcess(args, 0, thread if kwargs.get("text") else thread.encode(), b"")
        return recorded(args, *a, **kwargs)

    monkeypatch.setattr(subprocess, "run", gh_reading_the_thread_only_through_gh_api)

    code, _, stderr = run_cli(run_conductor, ["4242"], cwd=tmp_path)

    posted = [call for call in gh_calls if "needs-user" in " ".join(call)]
    assert (code, [r.get("event") for r in events_named(tmp_path)], posted) == (0, ["done", "resume"], []), stderr + repr(gh_calls)


def test_cli_a_conductor_exiting_0_whose_comments_read_gets_no_answer_exits_2_naming_the_issue_with_no_needs_user_bail_or_comment_3983(
        tmp_path, monkeypatch, run_cli):
    past_the_guards(monkeypatch)
    scratch_tmpdir(tmp_path, monkeypatch)
    run_conductor = importlib.import_module("veri.run_conductor")
    gh_calls = conductor_that_prints(monkeypatch, tmp_path, ["done", "resume"],
                                     result_record("Which option do you want?"))
    recorded = subprocess.run

    def gh_timing_out_on_the_thread(args, *a, **kwargs):
        args = list(args)
        if args[:2] == ["gh", "api"] and "/issues/4242/comments?" in args[2] and len(args) == 3:
            gh_calls.append(args[1:])
            said = "gh api %s: no answer after 300s (VERI_GH_TIMEOUT)\n" % args[2]
            return subprocess.CompletedProcess(args, 124, "" if kwargs.get("text") else b"",
                                               said if kwargs.get("text") else said.encode())
        return recorded(args, *a, **kwargs)

    monkeypatch.setattr(subprocess, "run", gh_timing_out_on_the_thread)

    code, _, stderr = run_cli(run_conductor, ["4242"], cwd=tmp_path)

    posted = [call for call in gh_calls if "needs-user" in " ".join(call)]
    assert (code, [r.get("event") for r in events_named(tmp_path)], posted, "#4242" in stderr) == (
        2, ["done", "resume"], [], True), stderr + repr(gh_calls)


def test_cli_a_resumed_run_stopping_without_a_verdict_still_bails_needs_user_and_comments_when_the_only_done_on_the_thread_predates_its_last_resume_event_2238(
        tmp_path, monkeypatch, run_cli):
    past_the_guards(monkeypatch)
    scratch_tmpdir(tmp_path, monkeypatch)
    run_conductor = importlib.import_module("veri.run_conductor")
    gh_calls = conductor_that_prints(monkeypatch, tmp_path, [], result_record("Which option do you want?"))
    log = tmp_path / ".tdd" / "wt" / "4242" / ".tdd" / "events.jsonl"
    log.parent.mkdir(parents=True)
    log.write_text('{"event": "done", "ts": 1761000000}\n{"event": "resume", "ts": 1761100000}\n')
    earlier_done = {"body": "### ✅ Done\n\nhttps://github.com/ztrange/veri/pull/2066",
                    "created_at": "2025-10-20T22:00:00Z"}
    thread = json.dumps([earlier_done])
    recorded = subprocess.run

    def gh_answering_the_thread(args, *a, **kwargs):
        args = list(args)
        if args[:1] == ["gh"] and "needs-user" not in " ".join(args) and "comment" not in args[1:2] and not any(
                arg.startswith("body=") for arg in args):
            gh_calls.append(args[1:])
            return subprocess.CompletedProcess(args, 0, thread.encode() if not kwargs.get("text") else thread, b"")
        return recorded(args, *a, **kwargs)

    monkeypatch.setattr(subprocess, "run", gh_answering_the_thread)

    code, _, stderr = run_cli(run_conductor, ["4242"], cwd=tmp_path)

    posted = [call for call in gh_calls if "needs-user" in " ".join(call)]
    last = json.loads(log.read_text().splitlines()[-1])
    assert (code, last.get("event"), last.get("cause"), len(posted)) == (0, "bail", "needs-user", 1), stderr + repr(gh_calls)


def test_cli_a_done_comment_that_is_comment_101_or_later_on_a_thread_served_over_several_pages_still_suppresses_the_needs_user_bail_and_comment_2238(
        tmp_path, monkeypatch, run_cli):
    past_the_guards(monkeypatch)
    scratch_tmpdir(tmp_path, monkeypatch)
    run_conductor = importlib.import_module("veri.run_conductor")
    gh_calls = conductor_that_prints(monkeypatch, tmp_path, ["done", "resume"],
                                     result_record("Which option do you want?"))
    chatter = [{"body": "comment %d" % n, "created_at": "2099-01-01T00:00:00Z"} for n in range(100)]
    done = {"author_association": "OWNER", "user": {"login": "veri-operator"}, "body": "### ✅ Done\n\nhttps://github.com/ztrange/veri/pull/2066", "created_at": "2099-01-02T00:00:00Z"}
    pages = {"1": chatter, "2": [done]}
    recorded = subprocess.run

    def gh_serving_the_thread_by_page(args, *a, **kwargs):
        args = list(args)
        if args[:1] == ["gh"] and "needs-user" not in " ".join(args) and "comment" not in args[1:2] and not any(
                arg.startswith("body=") for arg in args):
            gh_calls.append(args[1:])
            page = (re.search(r"[?&]page=(\d+)", args[-1]) or [None, "1"])[1]
            served = json.dumps(pages.get(page, []))
            return subprocess.CompletedProcess(args, 0, served.encode() if not kwargs.get("text") else served, b"")
        return recorded(args, *a, **kwargs)

    monkeypatch.setattr(subprocess, "run", gh_serving_the_thread_by_page)

    code, _, stderr = run_cli(run_conductor, ["4242"], cwd=tmp_path)

    posted = [call for call in gh_calls if "needs-user" in " ".join(call)]
    assert (code, [r.get("event") for r in events_named(tmp_path)], posted) == (0, ["done", "resume"], []), stderr


def conductor_over_a_thread(monkeypatch, tmp_path, pages, login="veri-operator"):
    """conductor_that_prints with a resume event and a verdictless result, gh serving the issue's comments <pages>
    (page number → comments), `gh api user` answering <login>; the gh calls are returned."""
    gh_calls = conductor_that_prints(monkeypatch, tmp_path, ["resume"], result_record("Which option do you want?"))
    recorded = subprocess.run

    def gh(args, *a, **kwargs):
        args = list(args)
        if args[:3] == ["gh", "api", "user"]:
            served = json.dumps({"login": login})
        elif args[:2] == ["gh", "api"] and "/issues/4242/comments?" in args[2] and len(args) == 3:
            gh_calls.append(args[1:])
            served = pages(re.search(r"[?&]page=(\d+)", args[2])[1]) if callable(pages) else json.dumps(
                pages.get(re.search(r"[?&]page=(\d+)", args[2])[1], []))
        else:
            return recorded(args, *a, **kwargs)
        return subprocess.CompletedProcess(args, 0, served if kwargs.get("text") else served.encode(), b"")

    monkeypatch.setattr(subprocess, "run", gh)
    return gh_calls


def authored(association, body, login="someone", created_at="2099-01-02T00:00:00Z"):
    return {"author_association": association, "user": {"login": login}, "body": body, "created_at": created_at}


def test_cli_an_untrusted_done_comment_posted_since_the_last_resume_does_not_suppress_the_needs_user_bail_and_comment_3970(
        tmp_path, monkeypatch, run_cli):
    past_the_guards(monkeypatch)
    scratch_tmpdir(tmp_path, monkeypatch)
    run_conductor = importlib.import_module("veri.run_conductor")
    forged = authored("NONE", "### ✅ Done\n\nhttps://github.com/ztrange/veri/pull/2066")
    gh_calls = conductor_over_a_thread(monkeypatch, tmp_path, {"1": [forged]})

    code, _, stderr = run_cli(run_conductor, ["4242"], cwd=tmp_path)

    posted = [call for call in gh_calls if "needs-user" in " ".join(call)]
    last = events_named(tmp_path)[-1]
    assert (code, last.get("event"), last.get("cause"), len(posted)) == (0, "bail", "needs-user", 1), stderr + repr(gh_calls)


def test_cli_a_trusted_done_comment_by_the_authenticated_gh_user_posted_since_the_last_resume_still_suppresses_the_needs_user_bail_3970(
        tmp_path, monkeypatch, run_cli):
    past_the_guards(monkeypatch)
    scratch_tmpdir(tmp_path, monkeypatch)
    run_conductor = importlib.import_module("veri.run_conductor")
    done = authored("MEMBER", "### ✅ Done\n\nhttps://github.com/ztrange/veri/pull/2066", login="veri-operator")
    gh_calls = conductor_over_a_thread(monkeypatch, tmp_path, {"1": [done]})

    code, _, stderr = run_cli(run_conductor, ["4242"], cwd=tmp_path)

    posted = [call for call in gh_calls if "needs-user" in " ".join(call)]
    assert (code, [r.get("event") for r in events_named(tmp_path)], posted) == (0, ["resume"], []), stderr


def test_cli_a_trusted_parked_comment_posted_since_the_last_resume_with_no_done_writes_no_bail_adds_no_bailed_label_and_posts_no_needs_user_comment_5009(
        tmp_path, monkeypatch, run_cli):
    past_the_guards(monkeypatch)
    scratch_tmpdir(tmp_path, monkeypatch)
    run_conductor = importlib.import_module("veri.run_conductor")
    parked = authored("OWNER", "### ⏸ Parked — green (needs the user)\n\nWhich option do you want?",
                      login="veri-operator")
    gh_calls = conductor_over_a_thread(monkeypatch, tmp_path, {"1": [parked]})
    labelled = []
    monkeypatch.setattr(importlib.import_module("run_mirror"), "add_state_label", lambda issue, label: labelled.append((issue, label)))

    code, _, stderr = run_cli(run_conductor, ["4242"], cwd=tmp_path)

    posted = [call for call in gh_calls if "needs-user" in " ".join(call)]
    assert (code, [r.get("event") for r in events_named(tmp_path)], labelled, posted) == (
        0, ["resume"], [], []), stderr + repr(gh_calls)


def test_cli_trusted_comments_since_the_last_resume_that_are_neither_done_nor_parked_still_bail_needs_user_and_post_the_needs_user_comment_5009(
        tmp_path, monkeypatch, run_cli):
    past_the_guards(monkeypatch)
    scratch_tmpdir(tmp_path, monkeypatch)
    run_conductor = importlib.import_module("veri.run_conductor")
    step_done = authored("OWNER", "### ✅ Step done — 1\n\nabc1234", login="veri-operator")
    revise = authored("OWNER", "### ♻️ Revise — green\n\nWhich option do you want?", login="veri-operator")
    gh_calls = conductor_over_a_thread(monkeypatch, tmp_path, {"1": [step_done, revise]})

    code, _, stderr = run_cli(run_conductor, ["4242"], cwd=tmp_path)

    posted = [call for call in gh_calls if "needs-user" in " ".join(call)]
    last = events_named(tmp_path)[-1]
    assert (code, last.get("event"), last.get("cause"), len(posted)) == (0, "bail", "needs-user", 1), stderr + repr(gh_calls)


def test_cli_a_trusted_done_comment_on_page_2_after_a_full_page_of_untrusted_ones_still_suppresses_the_needs_user_bail_3970(
        tmp_path, monkeypatch, run_cli):
    past_the_guards(monkeypatch)
    scratch_tmpdir(tmp_path, monkeypatch)
    run_conductor = importlib.import_module("veri.run_conductor")
    strangers = [authored("NONE", "### ✅ Done\n\nforged %d" % n) for n in range(100)]
    done = authored("OWNER", "### ✅ Done\n\nhttps://github.com/ztrange/veri/pull/2066", login="veri-operator")
    gh_calls = conductor_over_a_thread(monkeypatch, tmp_path, {"1": strangers, "2": [done]})

    code, _, stderr = run_cli(run_conductor, ["4242"], cwd=tmp_path)

    posted = [call for call in gh_calls if "needs-user" in " ".join(call)]
    read = [call[1] for call in gh_calls if "/comments?" in " ".join(call)]
    assert (code, [r.get("event") for r in events_named(tmp_path)], posted, len(read)) == (0, ["resume"], [], 2), stderr


@pytest.mark.parametrize("answer", ["<html>502 Bad Gateway</html>", "null", '"a string"', "7"])
def test_cli_a_comments_answer_that_is_not_json_exits_2_naming_the_issue_with_no_needs_user_bail_or_comment_3970(
        tmp_path, monkeypatch, run_cli, answer):
    past_the_guards(monkeypatch)
    scratch_tmpdir(tmp_path, monkeypatch)
    run_conductor = importlib.import_module("veri.run_conductor")
    gh_calls = conductor_over_a_thread(monkeypatch, tmp_path, lambda page: answer)

    code, _, stderr = run_cli(run_conductor, ["4242"], cwd=tmp_path)

    posted = [call for call in gh_calls if "needs-user" in " ".join(call)]
    assert (code, [r.get("event") for r in events_named(tmp_path)], posted, "#4242" in stderr) == (
        2, ["resume"], [], True), stderr


@pytest.mark.process("a real stub process standing in for claude -p, started by conductor_launch.conduct")
def test_conduct_puts_the_first_assistant_records_cache_read_and_creation_tokens_on_the_conductor_usage_event_058_2(
        tmp_path, monkeypatch):
    def assistant(read, creation):
        return {"type": "assistant", "message": {"usage": {"input_tokens": 3, "cache_read_input_tokens": read,
                                                           "cache_creation_input_tokens": creation,
                                                           "output_tokens": 9}}}
    result = {"type": "result", "subtype": "success", "is_error": False, "result": "ok", "duration_ms": 1,
              "duration_api_ms": 1, "num_turns": 2, "total_cost_usd": 0.5,
              "usage": {"input_tokens": 31, "output_tokens": 4200, "cache_read_input_tokens": 90000,
                        "cache_creation_input_tokens": 1500},
              "modelUsage": {"claude-opus": {"costUSD": 0.5}}}
    (tmp_path / ".git").mkdir()
    worktree = tmp_path / ".tdd" / "wt" / "5913"
    (worktree / ".git").mkdir(parents=True)
    (worktree / ".git" / "config").write_text('[remote "origin"]\n\turl = https://github.com/acme/widgets.git\n')
    (tmp_path / "stream").write_text("".join(json.dumps(r) + "\n"
                                             for r in (assistant(18600, 65000), assistant(70000, 40), result)))
    stub = tmp_path / "stub-claude"
    stub.write_text('#!/bin/sh\ncat > /dev/null\ncat "%s/stream"\n' % tmp_path)
    stub.chmod(0o755)
    monkeypatch.chdir(tmp_path)
    monkeypatch.setenv("CLAUDE_BIN", str(stub))
    monkeypatch.setenv("VERI_HOME", str(tmp_path / "home"))
    monkeypatch.setenv("PATH", os.path.dirname(sys.executable) + ":/usr/bin:/bin")
    conductor_launch = importlib.import_module("veri.conductor_launch")
    monkeypatch.setattr(conductor_launch, "closed", lambda issue: True)

    conductor_launch.conduct("", "5913", dict(os.environ))

    rows = [json.loads(row) for row in (worktree / ".tdd" / "events.jsonl").read_text().splitlines()]
    usage = [row for row in rows if row["event"] == "usage"]
    assert [(row.get("first_turn_cache_read_input_tokens"), row.get("first_turn_cache_creation_input_tokens"))
            for row in usage] == [("18600", "65000")]
