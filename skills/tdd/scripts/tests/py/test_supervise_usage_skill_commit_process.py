"""Cases for supervise.sh's usage record and the skill commit it records."""
import importlib
import os
import pathlib
import subprocess

import pytest
from veri import launch_gates

from conftest import SCRIPTS
from supervise_process_support import (
    REAL_LEAF_ENV,
    clean_env,
    fake_leaf_launch,
    work_tree_hashes_to_tree,  # noqa: F401
)


def skill_head():
    return subprocess.run(["git", "-C", str(SCRIPTS), "rev-parse", "HEAD"], capture_output=True, text=True).stdout.strip()


@pytest.fixture
def supervise():
    return importlib.import_module("veri.supervise")


def test_main_appends_one_usage_record_for_a_watched_leaf_with_its_role_and_skill_commit_a_log_with_no_closing_result_gets_harvests_diagnostic_on_stderr_before_the_status_line_and_a_verdict_name_none(
        monkeypatch, tmp_path, capfdbinary, supervise, events):
    import json
    import signal
    import time
    monkeypatch.setattr(signal, "signal", lambda *_: None)
    monkeypatch.setattr(time, "sleep", lambda *_: None)
    monkeypatch.setattr(time, "clock_gettime", lambda *_: 5000.0)
    sha = "0123456789abcdef0123456789abcdef01234567"
    closing = json.dumps(
        {"type": "result", "subtype": "success", "is_error": False, "duration_ms": 91234, "duration_api_ms": 40118,
         "num_turns": 7, "result": "done", "session_id": "4d1a", "total_cost_usd": 0.31,
         "usage": {"input_tokens": 37, "cache_creation_input_tokens": 41002, "cache_read_input_tokens": 903117,
                   "output_tokens": 5140}})

    def run_one(name, leaf_says):
        work = tmp_path / f"{name}-{len(leaf_says)}"
        work.mkdir()
        monkeypatch.chdir(work)
        clean_env(monkeypatch, VERI_TIMEOUT="900")
        fake_leaf_launch(monkeypatch)
        code = supervise.main([name, "sh", "-c", f"printf '%s\\n' '{leaf_says}'"])
        out, err = capfdbinary.readouterr()
        lines = [line for line in err.splitlines()
                 if line.startswith((b"harvest-usage.sh:", b"supervise["))]
        usage = [{k: r.get(k) for k in ("actor", "phase", "attempt", "skill_commit", "num_turns")}
                 for r in events.records(work) if r["event"] == "usage"]
        return code, out, (work / ".tdd" / f"{name}.exit").read_bytes(), usage, lines

    assert run_one("develop-red", closing) == (
        0, closing.encode() + b"\n", b"0\n",
        [{"actor": "developer", "phase": "red", "attempt": "1", "skill_commit": sha, "num_turns": "7"}],
        [b"supervise[develop-red]: success"])
    assert run_one("develop-red", "no result here") == (
        0, b"no result here\n", b"0\n", [],
        [b"harvest-usage.sh: no closing result record in .tdd/develop-red.log \xe2\x80\x94 no usage event appended for develop-red",
         b"supervise[develop-red]: success"])
    assert run_one("verdict-red", closing) == (
        0, closing.encode() + b"\n", b"0\n", [], [b"supervise[verdict-red]: success"])


def test_main_gives_the_same_exit_stdout_stderr_and_usage_record_with_any_start_of_harvest_usage_sh_refused_at_the_process_boundary_for_a_log_with_a_closing_result_and_one_without(
        monkeypatch, tmp_path, capfdbinary, supervise, events):
    import json
    import signal
    import time
    monkeypatch.setattr(signal, "signal", lambda *_: None)
    monkeypatch.setattr(time, "sleep", lambda *_: None)
    monkeypatch.setattr(time, "clock_gettime", lambda *_: 5000.0)
    sha = "0123456789abcdef0123456789abcdef01234567"
    closing = json.dumps(
        {"type": "result", "subtype": "success", "is_error": False, "duration_ms": 91234, "duration_api_ms": 40118,
         "num_turns": 7, "result": "done", "session_id": "4d1a", "total_cost_usd": 0.31,
         "usage": {"input_tokens": 37, "cache_creation_input_tokens": 41002, "cache_read_input_tokens": 903117,
                   "output_tokens": 5140}})
    refused = []

    def refuse_harvest_start(monkeypatch_target, attr):
        inner = getattr(monkeypatch_target, attr)

        def guarded(args, *a, **k):
            if "harvest-usage.sh" in " ".join(map(str, args if isinstance(args, (list, tuple)) else [args])):
                refused.append(args)
                raise OSError("harvest-usage.sh start refused")
            return inner(args, *a, **k)

        monkeypatch.setattr(monkeypatch_target, attr, guarded)

    def run_one(name, leaf_says):
        work = tmp_path / f"{name}-{len(leaf_says)}"
        work.mkdir()
        monkeypatch.chdir(work)
        clean_env(monkeypatch, VERI_TIMEOUT="900")
        fake_leaf_launch(monkeypatch)
        for attr in ("run", "Popen", "call", "check_call", "check_output"):
            refuse_harvest_start(subprocess, attr)
        code = supervise.main([name, "sh", "-c", f"printf '%s\\n' '{leaf_says}'"])
        out, err = capfdbinary.readouterr()
        lines = [line for line in err.splitlines()
                 if line.startswith((b"harvest-usage.sh:", b"supervise["))]
        usage = [{k: r.get(k) for k in ("actor", "phase", "attempt", "skill_commit", "num_turns")}
                 for r in events.records(work) if r["event"] == "usage"]
        return code, out, (work / ".tdd" / f"{name}.exit").read_bytes(), usage, lines

    assert run_one("develop-red", closing) == (
        0, closing.encode() + b"\n", b"0\n",
        [{"actor": "developer", "phase": "red", "attempt": "1", "skill_commit": sha, "num_turns": "7"}],
        [b"supervise[develop-red]: success"])
    assert run_one("develop-red", "no result here") == (
        0, b"no result here\n", b"0\n", [],
        [b"harvest-usage.sh: no closing result record in .tdd/develop-red.log \xe2\x80\x94 no usage event appended for develop-red",
         b"supervise[develop-red]: success"])
    assert refused == []


@pytest.mark.process("git runs for real, and the launch event is appended in-process: a launch event's skill_commit is the skill clone's own HEAD, or unknown outside a clone")
@pytest.mark.tree_audit("the shell scripts, veri/ and lib/ under scripts/")
def test_cli_records_the_skill_clones_own_head_in_a_launch_events_skill_commit_and_the_literal_unknown_for_a_skill_outside_a_git_clone(
        monkeypatch, tmp_path, supervise, run_cli):
    import json
    import shutil
    import signal
    monkeypatch.setattr(signal, "signal", lambda *_: None)
    skill = pathlib.Path(__file__).resolve().parents[2]
    outside = tmp_path / "nogit-skill"
    outside.mkdir()
    for script in skill.glob("*.sh"):
        shutil.copy(script, outside / script.name)
    shutil.copytree(skill / "veri", outside / "veri")
    shutil.copytree(skill / "lib", outside / "lib")
    head = skill_head()

    def launch_commit(arm, here):
        clean_env(monkeypatch)
        monkeypatch.setattr(launch_gates, "HERE", str(here))
        work = tmp_path / arm
        work.mkdir()
        code, _, _ = run_cli(supervise, ["develop-red", "sh", "-c", "echo leaf"], cwd=work, env=REAL_LEAF_ENV)
        launches = [json.loads(line) for line in (work / ".tdd" / "events.jsonl").read_text().splitlines()]
        return code, [e.get("skill_commit") for e in launches if e.get("event") == "launch"]

    assert len(head) == 40
    assert [launch_commit("clone", skill), launch_commit("outside", outside)] == [
        (0, [head]),
        (0, ["unknown"]),
    ]


@pytest.mark.process("supervise.sh run for real through a symlink to the skill directory from another cwd, with real preserve-attempt.sh and git; every event is appended in-process")
def test_cli_run_through_a_symlink_to_the_skill_directory_from_another_cwd_answers_as_in_place_with_events_usage_and_the_preserved_attempt_in_the_callers_tdd_the_skill_clones_head_and_no_tdd_beside_the_skill(
        monkeypatch, tmp_path):
    import json
    clean_env(monkeypatch)
    for key in ("VERI_SKILL_COMMIT", "VERI_ISSUE", "VERI_STEP"):
        monkeypatch.delenv(key, raising=False)
    skill = SCRIPTS.parent
    home = tmp_path / "home"
    home.mkdir()
    (home / "skill").symlink_to(skill, target_is_directory=True)
    link = home / "skill" / "scripts" / "supervise.sh"
    caller = tmp_path / "caller"
    caller.mkdir()
    identity = {"GIT_AUTHOR_NAME": "veri", "GIT_AUTHOR_EMAIL": "veri@example.test",
                "GIT_COMMITTER_NAME": "veri", "GIT_COMMITTER_EMAIL": "veri@example.test",
                "GIT_CONFIG_GLOBAL": os.devnull, "GIT_CONFIG_NOSYSTEM": "1"}
    git = ["git", "-C", str(caller)]
    subprocess.run([*git, "init", "-q", "-b", "main"], check=True, env={**os.environ, **identity})
    (caller / ".gitignore").write_text(".tdd/\n")
    subprocess.run([*git, "add", "-A"], check=True, env={**os.environ, **identity})
    subprocess.run([*git, "commit", "-q", "-m", "initial"], check=True, env={**os.environ, **identity})
    result = tmp_path / "leaf-result"
    result.write_text("#!/bin/sh\n" + "echo '" + json.dumps(
        {"type": "result", "subtype": "success", "is_error": False, "duration_ms": 91234, "duration_api_ms": 40118,
         "num_turns": 7, "result": "done", "session_id": "4d1a", "total_cost_usd": 0.31,
         "usage": {"input_tokens": 37, "cache_creation_input_tokens": 41002, "cache_read_input_tokens": 903117,
                   "output_tokens": 5140}}) + "'\n")
    result.chmod(0o755)
    hang = tmp_path / "leaf-hang"
    hang.write_text("#!/bin/sh\necho started\nexec sleep 60\n")
    hang.chmod(0o755)
    head = skill_head()
    beside = [SCRIPTS / ".tdd", skill / ".tdd", home / ".tdd"]
    beside_before = [p for p in beside if p.exists()]
    env = {**os.environ, **identity, "VERI_STUCK_RETRIES": "0", "VERI_POLL": "0.02", "VERI_KILL_POLL": "0.01"}

    def supervise_run(name, leaf, extra):
        return subprocess.run([str(link), name, str(leaf)], cwd=caller, env={**env, **extra}, stdin=subprocess.DEVNULL,
                              capture_output=True, text=True).returncode

    ok_code = supervise_run("develop-red", result, {"VERI_HEARTBEAT": "30", "VERI_TIMEOUT": "60"})
    kill_code = supervise_run("develop-green", hang, {"VERI_ISSUE": "1073", "VERI_STEP": "5", "VERI_HEARTBEAT": "1",
                                                      "VERI_TIMEOUT": "30"})

    events = [json.loads(line) for line in (caller / ".tdd" / "events.jsonl").read_text().splitlines()]
    refs = subprocess.run([*git, "for-each-ref", "--format=%(refname)", "refs/veri/attempts/1073/5/"],
                          capture_output=True, text=True, env={**os.environ, **identity}).stdout.split()
    assert len(head) == 40
    assert (ok_code, kill_code,
            [e["event"] for e in events if e["event"] in ("launch", "exit")].count("launch"),
            [e["event"] for e in events].count("exit"),
            [e.get("num_turns") for e in events if e["event"] == "usage"],
            {e.get("skill_commit") for e in events if e["event"] == "launch"},
            len(refs),
            sorted(p.name for p in (caller / ".tdd").iterdir() if p.suffix in (".log", ".exit", ".pid")),
            [p for p in beside if p.exists()] == beside_before) == (
        0, 2, 2, 2, ["7"], {head}, 1,
        ["develop-green.exit", "develop-green.log", "develop-green.pid",
         "develop-red.exit", "develop-red.log", "develop-red.pid"], True)
