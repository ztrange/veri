"""Real-process cases for session-cost.sh, the Stop hook, against a real git and a bare local origin."""
import json
import os
import socket
import subprocess
from pathlib import Path

import pytest

import session_cost
from repo_builder import commit_all, git, new_repo
from stub_script import write_stub

SCRIPT = Path(__file__).resolve().parents[2] / "session-cost.sh"


@pytest.mark.process("session-cost.sh started for real, pushing to a real bare local origin")
def test_a_stop_hook_appending_a_line_in_a_clone_with_a_reachable_origin_publishes_the_session_file_as_a_parentless_commit_under_refs_veri_sessions(
        tmp_path):
    origin = tmp_path / "origin.git"
    clone = tmp_path / "clone"
    new_repo(origin)
    new_repo(clone)
    git(clone, "remote", "add", "origin", str(origin))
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
    env = {key: value for key, value in os.environ.items() if key != "CLAUDE_CODE_REMOTE"}
    env.setdefault("VERI_VENV", os.path.expanduser("~/.veri-tools/venv"))
    env.update(VERI_HOME=str(home), HOME=str(home), GIT_CONFIG_NOSYSTEM="1",
               GIT_AUTHOR_NAME="t", GIT_AUTHOR_EMAIL="t@example.com",
               GIT_COMMITTER_NAME="t", GIT_COMMITTER_EMAIL="t@example.com")

    done = subprocess.run(["sh", str(SCRIPT)], input=json.dumps(payload), capture_output=True, text=True,
                          cwd=clone, env=env)

    assert (done.returncode, done.stdout, done.stderr) == (0, "", "")
    ref = "refs/veri/sessions/abc-123"
    assert git(origin, "rev-list", "--parents", "-n1", ref).count(" ") == 0
    assert git(origin, "ls-tree", "-r", "--name-only", ref).splitlines() == ["sessions/abc-123.jsonl"]
    published = git(origin, "show", ref + ":sessions/abc-123.jsonl")
    assert published == (home / "sessions" / "abc-123.jsonl").read_text().strip()


@pytest.mark.process("session-cost.sh started for real, in a real git clone with no origin")
def test_a_stop_hook_appending_a_line_in_a_clone_with_no_origin_pushes_nowhere_and_stays_silent(tmp_path):
    clone = tmp_path / "clone"
    new_repo(clone)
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
    env = {key: value for key, value in os.environ.items() if key != "CLAUDE_CODE_REMOTE"}
    env.setdefault("VERI_VENV", os.path.expanduser("~/.veri-tools/venv"))
    env.update(VERI_HOME=str(home), HOME=str(tmp_path), GIT_CONFIG_NOSYSTEM="1",
               GIT_AUTHOR_NAME="t", GIT_AUTHOR_EMAIL="t@example.com",
               GIT_COMMITTER_NAME="t", GIT_COMMITTER_EMAIL="t@example.com")

    done = subprocess.run(["sh", str(SCRIPT)], input=json.dumps(payload), capture_output=True, text=True,
                          cwd=clone, env=env)

    assert (done.returncode, done.stdout, done.stderr) == (0, "", "")
    assert len((home / "sessions" / "abc-123.jsonl").read_text().splitlines()) == 1


@pytest.mark.process("session-cost.sh started twice for real, pushing to a real bare local origin")
def test_a_second_appended_line_replaces_origins_session_ref_with_a_new_parentless_commit_holding_both_lines(
        tmp_path):
    origin = tmp_path / "origin.git"
    clone = tmp_path / "clone"
    new_repo(origin)
    new_repo(clone)
    git(clone, "remote", "add", "origin", str(origin))
    usage = {"input_tokens": 1000000, "cache_read_input_tokens": 0, "cache_creation_input_tokens": 0,
             "output_tokens": 0}
    rows = [{"type": "user", "message": {"role": "user", "content": "/vdev 3154"}},
            {"type": "assistant", "timestamp": "2026-11-07T12:00:00.000Z",
             "message": {"id": "msg_1", "model": "claude-opus-5-5", "usage": usage}}]
    transcript = tmp_path / "abc-123.jsonl"
    home = tmp_path / "home"
    home.mkdir()
    payload = {"session_id": "abc-123", "transcript_path": str(transcript), "cwd": str(clone)}
    env = {key: value for key, value in os.environ.items() if key != "CLAUDE_CODE_REMOTE"}
    env.setdefault("VERI_VENV", os.path.expanduser("~/.veri-tools/venv"))
    env.update(VERI_HOME=str(home), HOME=str(home), GIT_CONFIG_NOSYSTEM="1",
               GIT_AUTHOR_NAME="t", GIT_AUTHOR_EMAIL="t@example.com",
               GIT_COMMITTER_NAME="t", GIT_COMMITTER_EMAIL="t@example.com")

    def run_hook():
        transcript.write_text("".join(json.dumps(row) + "\n" for row in rows))
        return subprocess.run(["sh", str(SCRIPT)], input=json.dumps(payload), capture_output=True, text=True,
                              cwd=clone, env=env)

    run_hook()
    ref = "refs/veri/sessions/abc-123"
    first = git(origin, "rev-parse", ref)
    rows.append({"type": "assistant", "timestamp": "2026-11-07T12:05:00.000Z",
                 "message": {"id": "msg_2", "model": "claude-opus-5-5", "usage": usage}})
    done = run_hook()

    assert (done.returncode, done.stdout, done.stderr) == (0, "", "")
    second = git(origin, "rev-parse", ref)
    assert second != first
    assert git(origin, "rev-list", "--parents", "-n1", ref).count(" ") == 0
    published = git(origin, "show", ref + ":sessions/abc-123.jsonl")
    assert published == (home / "sessions" / "abc-123.jsonl").read_text().strip()
    assert len(published.splitlines()) == 2


@pytest.mark.process("session-cost.sh started twice for real, pushing to a real bare local origin")
def test_a_stop_payload_that_appends_nothing_leaves_origins_session_ref_on_the_commit_it_held(tmp_path):
    origin = tmp_path / "origin.git"
    clone = tmp_path / "clone"
    new_repo(origin)
    new_repo(clone)
    git(clone, "remote", "add", "origin", str(origin))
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
    env = {key: value for key, value in os.environ.items() if key != "CLAUDE_CODE_REMOTE"}
    env.setdefault("VERI_VENV", os.path.expanduser("~/.veri-tools/venv"))
    env.update(VERI_HOME=str(home), HOME=str(tmp_path), GIT_CONFIG_NOSYSTEM="1",
               GIT_AUTHOR_NAME="t", GIT_AUTHOR_EMAIL="t@example.com",
               GIT_COMMITTER_NAME="t", GIT_COMMITTER_EMAIL="t@example.com")

    def run_hook():
        return subprocess.run(["sh", str(SCRIPT)], input=json.dumps(payload), capture_output=True, text=True,
                              cwd=clone, env=env)

    run_hook()
    ref = "refs/veri/sessions/abc-123"
    first = git(origin, "rev-parse", ref)
    done = run_hook()

    assert (done.returncode, done.stdout, done.stderr) == (0, "", "")
    assert len((home / "sessions" / "abc-123.jsonl").read_text().splitlines()) == 1
    assert git(origin, "rev-parse", ref) == first


@pytest.mark.process("session-cost.sh started for real, pushing to a real bare local origin")
def test_a_token_shaped_string_in_the_session_line_reaches_origin_redacted_while_the_local_file_keeps_it(tmp_path):
    origin = tmp_path / "origin.git"
    clone = tmp_path / "clone"
    new_repo(origin)
    new_repo(clone)
    git(clone, "remote", "add", "origin", str(origin))
    token = "ghp_" + "A" * 36
    usage = {"input_tokens": 1000000, "cache_read_input_tokens": 0, "cache_creation_input_tokens": 0,
             "output_tokens": 0}
    rows = [{"type": "user", "message": {"role": "user", "content": token + " 3154"}},
            {"type": "assistant", "timestamp": "2026-11-07T12:00:00.000Z",
             "message": {"id": "msg_1", "model": "claude-opus-5-5", "usage": usage}}]
    transcript = tmp_path / "abc-123.jsonl"
    transcript.write_text("".join(json.dumps(row) + "\n" for row in rows))
    home = tmp_path / "home"
    home.mkdir()
    payload = {"session_id": "abc-123", "transcript_path": str(transcript), "cwd": str(clone)}
    env = {key: value for key, value in os.environ.items() if key != "CLAUDE_CODE_REMOTE"}
    env.setdefault("VERI_VENV", os.path.expanduser("~/.veri-tools/venv"))
    env.update(VERI_HOME=str(home), HOME=str(tmp_path), GIT_CONFIG_NOSYSTEM="1",
               GIT_AUTHOR_NAME="t", GIT_AUTHOR_EMAIL="t@example.com",
               GIT_COMMITTER_NAME="t", GIT_COMMITTER_EMAIL="t@example.com")

    done = subprocess.run(["sh", str(SCRIPT)], input=json.dumps(payload), capture_output=True, text=True,
                          cwd=clone, env=env)

    assert (done.returncode, done.stdout, done.stderr) == (0, "", "")
    published = git(origin, "show", "refs/veri/sessions/abc-123:sessions/abc-123.jsonl")
    assert token not in published
    assert json.loads(published)["command"] == "[redacted]"
    assert json.loads((home / "sessions" / "abc-123.jsonl").read_text())["command"] == token


@pytest.mark.process("session-cost.sh started for real, pushing to a real bare local origin")
def test_in_a_cloud_session_the_appended_line_goes_to_origins_veri_sessions_branch_and_origin_gains_no_session_ref(
        tmp_path):
    origin = tmp_path / "origin.git"
    clone = tmp_path / "clone"
    new_repo(origin)
    new_repo(clone)
    git(clone, "remote", "add", "origin", str(origin))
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
    env = dict(os.environ)
    env.setdefault("VERI_VENV", os.path.expanduser("~/.veri-tools/venv"))
    env.update(CLAUDE_CODE_REMOTE="true", VERI_HOME=str(home), HOME=str(home), GIT_CONFIG_NOSYSTEM="1",
               GIT_AUTHOR_NAME="t", GIT_AUTHOR_EMAIL="t@example.com",
               GIT_COMMITTER_NAME="t", GIT_COMMITTER_EMAIL="t@example.com")

    done = subprocess.run(["sh", str(SCRIPT)], input=json.dumps(payload), capture_output=True, text=True,
                          cwd=clone, env=env)

    assert (done.returncode, done.stdout, done.stderr) == (0, "", "")
    refs = git(origin, "for-each-ref", "--format=%(refname)").splitlines()
    assert refs == ["refs/heads/veri-sessions/abc-123"]
    published = git(origin, "show", "refs/heads/veri-sessions/abc-123:sessions/abc-123.jsonl")
    assert published == (home / "sessions" / "abc-123.jsonl").read_text().strip()


@pytest.mark.process("session-cost.sh started for real, in a clone whose main tree holds a Git Operations outage")
def test_while_an_outage_holds_git_operations_the_appended_line_is_pushed_nowhere_and_stays_local(tmp_path):
    origin = tmp_path / "origin.git"
    clone = tmp_path / "clone"
    new_repo(origin)
    new_repo(clone)
    git(clone, "remote", "add", "origin", str(origin))
    (clone / ".tdd").mkdir()
    (clone / ".tdd" / "github-outage").write_text("Git down\tGit Operations\t2026-11-16 05:30\t30\n")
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
    env = {key: value for key, value in os.environ.items() if key != "CLAUDE_CODE_REMOTE"}
    env.setdefault("VERI_VENV", os.path.expanduser("~/.veri-tools/venv"))
    env.update(VERI_HOME=str(home), HOME=str(tmp_path), GIT_CONFIG_NOSYSTEM="1",
               GIT_AUTHOR_NAME="t", GIT_AUTHOR_EMAIL="t@example.com",
               GIT_COMMITTER_NAME="t", GIT_COMMITTER_EMAIL="t@example.com")

    done = subprocess.run(["sh", str(SCRIPT)], input=json.dumps(payload), capture_output=True, text=True,
                          cwd=clone, env=env)

    assert (done.returncode, done.stdout, done.stderr) == (0, "", "")
    assert len((home / "sessions" / "abc-123.jsonl").read_text().splitlines()) == 1
    assert git(origin, "for-each-ref", "--format=%(refname)") == ""


@pytest.mark.process("session-cost.sh started for real, pushing to an origin that does not exist")
def test_when_the_push_fails_the_line_stays_local_and_one_stderr_line_names_the_session_ref_and_the_hook_exits_zero(
        tmp_path):
    clone = tmp_path / "clone"
    new_repo(clone)
    git(clone, "remote", "add", "origin", str(tmp_path / "missing-origin.git"))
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
    env = {key: value for key, value in os.environ.items() if key != "CLAUDE_CODE_REMOTE"}
    env.setdefault("VERI_VENV", os.path.expanduser("~/.veri-tools/venv"))
    env.update(VERI_HOME=str(home), HOME=str(tmp_path), GIT_CONFIG_NOSYSTEM="1",
               GIT_AUTHOR_NAME="t", GIT_AUTHOR_EMAIL="t@example.com",
               GIT_COMMITTER_NAME="t", GIT_COMMITTER_EMAIL="t@example.com")

    done = subprocess.run(["sh", str(SCRIPT)], input=json.dumps(payload), capture_output=True, text=True,
                          cwd=clone, env=env)

    assert done.returncode == 0
    assert done.stdout == ""
    assert len((home / "sessions" / "abc-123.jsonl").read_text().splitlines()) == 1
    assert len(done.stderr.splitlines()) == 1
    assert "refs/veri/sessions/abc-123" in done.stderr


@pytest.mark.process("owed-ops.sh prune started for real, against a real bare local origin")
def test_prune_deletes_an_old_session_ref_from_origin_when_the_local_clone_does_not_hold_its_commit(
        tmp_path, monkeypatch):
    origin = tmp_path / "origin.git"
    seed = tmp_path / "seed"
    clone = tmp_path / "clone"
    new_repo(origin)
    new_repo(seed)
    new_repo(clone)
    monkeypatch.setenv("GIT_COMMITTER_DATE", "2020-01-01T00:00:00Z")
    commit_all(seed, "session", allow_empty=True)
    ref = "refs/veri/sessions/abc-123"
    git(seed, "push", "-q", str(origin), "HEAD:" + ref)
    git(clone, "remote", "add", "origin", str(origin))
    env = {key: value for key, value in os.environ.items()
           if key not in ("CLAUDE_CODE_REMOTE", "VERI_SESSION_RECORD_DAYS")}
    env.setdefault("VERI_VENV", os.path.expanduser("~/.veri-tools/venv"))
    env.update(HOME=str(tmp_path), GIT_CONFIG_NOSYSTEM="1")

    done = subprocess.run(["sh", str(SCRIPT.with_name("owed-ops.sh")), "prune"], capture_output=True, text=True,
                          cwd=clone, env=env)

    assert (done.returncode, done.stdout, git(origin, "for-each-ref", "--format=%(refname)")) == (
        0, "pruned " + ref + "\n", "")


@pytest.mark.process("session-cost.sh started for real, pushing to a real bare local origin")
def test_a_stop_hook_appending_a_line_with_its_cwd_in_a_subdirectory_of_a_clone_with_an_origin_publishes_the_session_file_to_origin(
        tmp_path):
    origin = tmp_path / "origin.git"
    clone = tmp_path / "clone"
    new_repo(origin)
    new_repo(clone)
    git(clone, "remote", "add", "origin", str(origin))
    usage = {"input_tokens": 1000000, "cache_read_input_tokens": 0, "cache_creation_input_tokens": 0,
             "output_tokens": 0}
    rows = [{"type": "user", "message": {"role": "user", "content": "/vdev 3154"}},
            {"type": "assistant", "timestamp": "2026-11-07T12:00:00.000Z",
             "message": {"id": "msg_1", "model": "claude-opus-5-5", "usage": usage}}]
    transcript = tmp_path / "abc-123.jsonl"
    transcript.write_text("".join(json.dumps(row) + "\n" for row in rows))
    home = tmp_path / "home"
    home.mkdir()
    subdirectory = clone / "docs" / "notes"
    subdirectory.mkdir(parents=True)
    payload = {"session_id": "abc-123", "transcript_path": str(transcript), "cwd": str(subdirectory)}
    env = {key: value for key, value in os.environ.items() if key != "CLAUDE_CODE_REMOTE"}
    env.setdefault("VERI_VENV", os.path.expanduser("~/.veri-tools/venv"))
    env.update(VERI_HOME=str(home), HOME=str(home), GIT_CONFIG_NOSYSTEM="1",
               GIT_AUTHOR_NAME="t", GIT_AUTHOR_EMAIL="t@example.com",
               GIT_COMMITTER_NAME="t", GIT_COMMITTER_EMAIL="t@example.com")

    done = subprocess.run(["sh", str(SCRIPT)], input=json.dumps(payload), capture_output=True, text=True,
                          cwd=subdirectory, env=env)

    assert (done.returncode, done.stdout, done.stderr) == (0, "", "")
    ref = "refs/veri/sessions/abc-123"
    assert git(origin, "for-each-ref", "--format=%(refname)").splitlines() == [ref]
    published = git(origin, "show", ref + ":sessions/abc-123.jsonl")
    assert published == (home / "sessions" / "abc-123.jsonl").read_text().strip()


@pytest.mark.process("session_cost.py run in-process, pushing with a real git to a real bare local origin")
def test_a_local_path_host_name_and_account_name_in_the_session_line_reach_origin_redacted_while_the_local_file_keeps_them(
        tmp_path, monkeypatch, run_cli):
    origin = tmp_path / "origin.git"
    clone = tmp_path / "clone"
    new_repo(origin)
    new_repo(clone)
    git(clone, "remote", "add", "origin", str(origin))
    command = "/home/zelda-account/notes/zelda-account@zelda-host"
    usage = {"input_tokens": 1000000, "cache_read_input_tokens": 0, "cache_creation_input_tokens": 0,
             "output_tokens": 0}
    rows = [{"type": "user", "message": {"role": "user", "content": command + " 3154"}},
            {"type": "assistant", "timestamp": "2026-11-07T12:00:00.000Z",
             "message": {"id": "msg_1", "model": "claude-opus-5-5", "usage": usage}}]
    transcript = tmp_path / "abc-123.jsonl"
    transcript.write_text("".join(json.dumps(row) + "\n" for row in rows))
    home = tmp_path / "veri-home"
    payload = {"session_id": "abc-123", "transcript_path": str(transcript), "cwd": str(clone)}
    monkeypatch.delenv("CLAUDE_CODE_REMOTE", raising=False)
    monkeypatch.setattr(socket, "gethostname", lambda: "zelda-host")
    env = {"VERI_HOME": str(home), "HOME": "/home/zelda-account", "GIT_CONFIG_NOSYSTEM": "1",
           "GIT_AUTHOR_NAME": "t", "GIT_AUTHOR_EMAIL": "t@example.com",
           "GIT_COMMITTER_NAME": "t", "GIT_COMMITTER_EMAIL": "t@example.com"}

    done = run_cli(session_cost, [], stdin=json.dumps(payload), env=env, cwd=clone)

    assert done == (0, "", "")
    published = git(origin, "show", "refs/veri/sessions/abc-123:sessions/abc-123.jsonl")
    assert json.loads(published)["command"] == "~/notes/<user>@<host>"
    assert json.loads((home / "sessions" / "abc-123.jsonl").read_text())["command"] == command


@pytest.mark.process("session_cost.py run in-process, pushing with a real git to a real bare origin that does not answer")
def test_when_the_push_gets_no_answer_within_the_network_timeout_it_is_ended_and_one_stderr_line_says_so(
        tmp_path, monkeypatch, run_cli):
    origin = tmp_path / "origin.git"
    clone = tmp_path / "clone"
    new_repo(origin)
    new_repo(clone)
    git(clone, "remote", "add", "origin", str(origin))
    stall = origin / ".git" / "hooks" / "pre-receive"
    stall.parent.mkdir(exist_ok=True)
    write_stub(stall, "sleep 3\n")
    usage = {"input_tokens": 1000000, "cache_read_input_tokens": 0, "cache_creation_input_tokens": 0,
             "output_tokens": 0}
    rows = [{"type": "user", "message": {"role": "user", "content": "/vdev 3154"}},
            {"type": "assistant", "timestamp": "2026-11-07T12:00:00.000Z",
             "message": {"id": "msg_1", "model": "claude-opus-5-5", "usage": usage}}]
    transcript = tmp_path / "abc-123.jsonl"
    transcript.write_text("".join(json.dumps(row) + "\n" for row in rows))
    home = tmp_path / "veri-home"
    payload = {"session_id": "abc-123", "transcript_path": str(transcript), "cwd": str(clone)}
    monkeypatch.delenv("CLAUDE_CODE_REMOTE", raising=False)
    env = {"VERI_HOME": str(home), "HOME": str(tmp_path / "home"), "GIT_CONFIG_NOSYSTEM": "1",
           "VERI_GIT_NETWORK_TIMEOUT": "1",
           "GIT_AUTHOR_NAME": "t", "GIT_AUTHOR_EMAIL": "t@example.com",
           "GIT_COMMITTER_NAME": "t", "GIT_COMMITTER_EMAIL": "t@example.com"}

    code, stdout, stderr = run_cli(session_cost, [], stdin=json.dumps(payload), env=env, cwd=clone)

    assert (code, stdout, len(stderr.splitlines()), git(origin, "for-each-ref", "--format=%(refname)")) == (
        0, "", 1, "")
    assert len((home / "sessions" / "abc-123.jsonl").read_text().splitlines()) == 1


@pytest.mark.process("session_cost.py run in-process, pushing with a real git to a real bare local origin")
def test_the_session_records_commit_carries_veris_identity_and_utc_dates_not_the_operators(
        tmp_path, monkeypatch, run_cli):
    origin = tmp_path / "origin.git"
    clone = tmp_path / "clone"
    new_repo(origin)
    new_repo(clone)
    git(clone, "remote", "add", "origin", str(origin))
    usage = {"input_tokens": 1000000, "cache_read_input_tokens": 0, "cache_creation_input_tokens": 0,
             "output_tokens": 0}
    rows = [{"type": "user", "message": {"role": "user", "content": "/vdev 3154"}},
            {"type": "assistant", "timestamp": "2026-11-07T12:00:00.000Z",
             "message": {"id": "msg_1", "model": "claude-opus-5-5", "usage": usage}}]
    transcript = tmp_path / "abc-123.jsonl"
    transcript.write_text("".join(json.dumps(row) + "\n" for row in rows))
    payload = {"session_id": "abc-123", "transcript_path": str(transcript), "cwd": str(clone)}
    monkeypatch.delenv("CLAUDE_CODE_REMOTE", raising=False)
    env = {"VERI_HOME": str(tmp_path / "veri-home"), "HOME": str(tmp_path), "GIT_CONFIG_NOSYSTEM": "1",
           "TZ": "EXP-05:30",
           "GIT_AUTHOR_NAME": "Zelda Operator", "GIT_AUTHOR_EMAIL": "zelda@example.com",
           "GIT_COMMITTER_NAME": "Zelda Operator", "GIT_COMMITTER_EMAIL": "zelda@example.com"}

    done = run_cli(session_cost, [], stdin=json.dumps(payload), env=env, cwd=clone)

    assert done == (0, "", "")
    written = git(origin, "log", "-n1", "--date=format:%z", "--format=%an <%ae> %ad|%cn <%ce> %cd",
                  "refs/veri/sessions/abc-123")
    assert written == "veri <veri@localhost> +0000|veri <veri@localhost> +0000"


@pytest.mark.process("session_cost.py run in-process, pushing with a real git to an origin that does not exist")
def test_when_the_push_fails_the_stderr_line_says_the_line_was_kept_locally_and_not_published_never_that_none_was_recorded(
        tmp_path, monkeypatch, run_cli):
    clone = tmp_path / "clone"
    new_repo(clone)
    git(clone, "remote", "add", "origin", str(tmp_path / "missing-origin.git"))
    usage = {"input_tokens": 1000000, "cache_read_input_tokens": 0, "cache_creation_input_tokens": 0,
             "output_tokens": 0}
    rows = [{"type": "user", "message": {"role": "user", "content": "/vdev 3154"}},
            {"type": "assistant", "timestamp": "2026-11-07T12:00:00.000Z",
             "message": {"id": "msg_1", "model": "claude-opus-5-5", "usage": usage}}]
    transcript = tmp_path / "abc-123.jsonl"
    transcript.write_text("".join(json.dumps(row) + "\n" for row in rows))
    home = tmp_path / "veri-home"
    payload = {"session_id": "abc-123", "transcript_path": str(transcript), "cwd": str(clone)}
    monkeypatch.delenv("CLAUDE_CODE_REMOTE", raising=False)
    env = {"VERI_HOME": str(home), "HOME": str(tmp_path), "GIT_CONFIG_NOSYSTEM": "1"}

    code, stdout, stderr = run_cli(session_cost, [], stdin=json.dumps(payload), env=env, cwd=clone)

    assert (code, stdout, len(stderr.splitlines())) == (0, "", 1)
    assert len((home / "sessions" / "abc-123.jsonl").read_text().splitlines()) == 1
    assert "no line recorded" not in stderr
    assert "kept in the local session file" in stderr
    assert "not published" in stderr
