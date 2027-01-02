"""Cases for the model and environment supervise.sh hands a leaf."""
import importlib
import os
import subprocess

import pytest

from supervise_process_support import (
    SET_BY_CLEAN_ENV,
    as_asked,
    checked_step,
    clean_env,
    fake_git_only,
    fake_leaf_launch,
    work_tree_hashes_to_tree,  # noqa: F401
)


@pytest.fixture
def supervise():
    return importlib.import_module("veri.supervise")


def test_main_resolves_the_model_in_process_marks_it_on_the_launch_and_hands_the_leaf_its_own_environment_plus_veri_leaf_model_and_veri_skill_commit(
        monkeypatch, tmp_path, capsysbinary, supervise, events):
    import signal
    import time
    monkeypatch.setattr(signal, "signal", lambda *_: None)
    monkeypatch.setattr(time, "sleep", lambda *_: None)
    monkeypatch.setattr(time, "clock_gettime", lambda *_: 5000.0)
    monkeypatch.setenv("VERI_LEAF_MODEL", "ambient")
    monkeypatch.setenv("VERI_SKILL_COMMIT", "ambient")
    SET_BY_CLEAN_ENV.update(("VERI_LEAF_MODEL", "VERI_SKILL_COMMIT"))
    here = os.path.dirname(os.path.dirname(os.path.abspath(supervise.__file__)))
    sha = "0123456789abcdef0123456789abcdef01234567"
    whitespace = b"leaf-model: model 'opus x' contains whitespace (a model id or alias is one word)"

    def run_one(label, git_ok, **env):
        work = tmp_path / label
        work.mkdir()
        monkeypatch.chdir(work)
        clean_env(monkeypatch, VERI_TIMEOUT="900", VERI_PYTEST_LEGS=str(tmp_path / "legs"), **env)
        fake_leaf_launch(monkeypatch)
        launching = subprocess.Popen
        leaf_envs = []

        def git(args, kwargs):
            if list(args) == ["git", "-C", here, "rev-parse", "HEAD"] and git_ok:
                return 0, as_asked(f"{sha}\n", kwargs)
            return 128, as_asked("", kwargs)

        def run(args, *a, **kwargs):
            args = [str(x) for x in args]
            if args[:1] == ["git"]:
                code, out = git(args, kwargs)
                if code and kwargs.get("check"):
                    raise subprocess.CalledProcessError(code, args, out)
                return subprocess.CompletedProcess(args, code, out, "" if isinstance(out, str) else b"")
            out = as_asked("1000\n", kwargs)
            return subprocess.CompletedProcess(args, 0, out, "" if isinstance(out, str) else b"")

        def check_output(args, *a, **kwargs):
            if [str(x) for x in args][:1] == ["git"]:
                code, out = git([str(x) for x in args], kwargs)
                if code:
                    raise subprocess.CalledProcessError(code, args, out)
                return out
            return run(args, *a, **kwargs).stdout

        def popen(args, *a, **kwargs):
            if list(args[:2]) == ["/bin/sh", "-c"]:
                given = kwargs.get("env")
                leaf_envs.append(dict(os.environ if given is None else given))
            return launching(args, *a, **kwargs)

        monkeypatch.setattr(subprocess, "run", run)
        monkeypatch.setattr(subprocess, "check_output", check_output)
        monkeypatch.setattr(subprocess, "call", lambda args, *a, **k: run(args, *a, **k).returncode)
        monkeypatch.setattr(subprocess, "Popen", popen)
        events.refuse_event_sh()
        before = dict(os.environ)
        code = supervise.main(["develop-red", "sh", "-c", "exit 0"])
        _, err = capsysbinary.readouterr()
        launches = [{k: r[k] for k in ("actor", "phase", "attempt", "model", "skill_commit")}
                    for r in events.records(work) if r["event"] == "launch"]
        handed = ("VERI_LEAF_MODEL", "VERI_SKILL_COMMIT")
        compared = [{k: v for k, v in e.items() if k != "VERI_LEAF_DEADLINE"} for e in leaf_envs]
        added = [{**{k: v for k, v in e.items() if k not in before or before[k] != v},
                  **{k: e.get(k) for k in handed}} for e in compared]
        dropped = [sorted(k for k in before if k not in e and k != "VERI_LEAF_DEADLINE") for e in compared]
        return code, launches, added, dropped, err.splitlines().count(whitespace)

    def leaf(model, commit):
        return [{"VERI_LEAF_MODEL": model, "VERI_SKILL_COMMIT": commit,
                 "PYTEST_LEG_LOCK_WAIT_MARKER": "%s-full.lock.wait-%d" % (tmp_path / "legs", os.getpid())}]

    def launch(model, commit):
        return [{"actor": "developer", "phase": "red", "attempt": "1", "model": model, "skill_commit": commit}]

    answers = {
        "chosen": run_one("chosen", True, VERI_MODEL="opus-x"),
        "none": run_one("none", True),
        "whitespace": run_one("whitespace", True, VERI_MODEL="opus x"),
        "dash-n": run_one("dash-n", True, VERI_MODEL="-n"),
        "dash-e": run_one("dash-e", True, VERI_MODEL="-e"),
        "dash-E": run_one("dash-upper-e", True, VERI_MODEL="-E"),
        "git-beats-inherited": run_one("git-beats-inherited", True, VERI_SKILL_COMMIT="inherited"),
        "inherited": run_one("inherited", False, VERI_SKILL_COMMIT="inherited"),
        "inherited-empty": run_one("inherited-empty", False, VERI_SKILL_COMMIT=""),
        "unknown": run_one("unknown", False),
    }

    assert answers == {
        "chosen": (0, launch("opus-x", sha), leaf("opus-x", sha), [[]], 0),
        "none": (0, launch("sonnet", sha), leaf("sonnet", sha), [[]], 0),
        "whitespace": (0, launch("", sha), leaf("", sha), [[]], 1),
        "dash-n": (0, launch("", sha), leaf("", sha), [[]], 0),
        "dash-e": (0, launch("", sha), leaf("", sha), [[]], 0),
        "dash-E": (0, launch("", sha), leaf("", sha), [[]], 0),
        "git-beats-inherited": (0, launch("sonnet", sha), leaf("sonnet", sha), [[]], 0),
        "inherited": (0, launch("sonnet", "inherited"), leaf("sonnet", "inherited"), [[]], 0),
        "inherited-empty": (0, launch("sonnet", "unknown"), leaf("sonnet", "unknown"), [[]], 0),
        "unknown": (0, launch("sonnet", "unknown"), leaf("sonnet", "unknown"), [[]], 0),
    }


SESSION_VARS = ("CLAUDECODE", "CLAUDE_CODE_SESSION_ID", "CLAUDE_CODE_HOST_SESSION_ID",
                "CLAUDE_CODE_MESSAGING_SOCKET", "CLAUDE_CODE_MESSAGING_TOKEN", "CLAUDE_PID",
                "CLAUDE_CODE_CHILD_SESSION", "CLAUDE_CODE_ENTRYPOINT", "CLAUDE_AUTO_BACKGROUND_TASKS")


def leaf_model_chain(monkeypatch, tmp_path, supervise, run_cli, name, extra=(), env=None, cwd=None):
    """supervise decides the model and records the exit with the leaf's start spied; run_leaf then builds claude's argv from that environment, claude's start faked."""
    import subprocess
    run_leaf = importlib.import_module("veri.run_leaf")
    started = []

    def attempt_once(_holder, launch, _preexec):
        started.append((launch.cmd, launch.leaf_env))
        return "success", "", "0", 0

    clean_env(monkeypatch)
    fake_git_only(monkeypatch, tmp_path)
    monkeypatch.setattr(supervise, "attempt_once", attempt_once)
    work = cwd or tmp_path / name
    work.mkdir(exist_ok=True)
    step = checked_step(work) if name.startswith("verify-") else {}
    prompt = tmp_path / "prompt.txt"
    prompt.write_text("pick the model")
    code, _, _ = run_cli(supervise, [name, "run-leaf.sh", str(prompt), *extra], cwd=work, env={**step, **(env or {})})
    exit_file = (work / ".tdd" / f"{name}.exit").read_text()
    leaf_env = started[0][1]
    launched = []

    class Claude:
        returncode = 0

        def __init__(self, command, env=None, stdin=None, **_):
            command = list(command)
            if stdin is not None and command[1] == "-p" and command[2].startswith("--"):
                command.insert(2, "pick the model")
            launched.append((command, env))
            reader, writer = os.pipe()
            os.write(writer, b'{"type":"result","subtype":"success","is_error":false,"result":"ok"}\n')
            os.close(writer)
            self.stdout = os.fdopen(reader, "rb", buffering=0)

        def __enter__(self):
            return self

        def __exit__(self, *_):
            self.stdout.close()

    monkeypatch.setattr(subprocess, "Popen", Claude)
    leaf_vars = {k: v for k, v in leaf_env.items() if k == "VERI_LEAF_MODEL" or k in SESSION_VARS or k == "CLAUDE_BIN"}
    leaf_code, _, _ = run_cli(run_leaf, [*started[0][0][1:]], cwd=work, env={"CLAUDE_BIN": "claude", **leaf_vars})
    command, claude_env = launched[0]
    flags = [command[i + 1] for i, a in enumerate(command) if a == "--model"]
    return code, exit_file, leaf_code, flags, command, claude_env


def test_cli_launches_a_supervised_run_leaf_with_model_in_claudes_argv_only_when_the_run_chose_one_and_without_the_callers_session_variables(
        monkeypatch, tmp_path, supervise, run_cli):
    session = {v: "from-the-conductor" for v in SESSION_VARS}
    code, exit_file, leaf_code, flags, command, claude_env = leaf_model_chain(
        monkeypatch, tmp_path, supervise, run_cli, "develop-red", env={**session, "VERI_MODEL": "sonnet"}, cwd=tmp_path / "set")
    today = ["-p", "pick the model", "--output-format", "stream-json", "--verbose"]
    unset = leaf_model_chain(monkeypatch, tmp_path, supervise, run_cli, "develop-red", env=session, cwd=tmp_path / "unset")
    assert [(code, exit_file, leaf_code, command[1:len(today) + 1], flags,
             [v for v in SESSION_VARS if v in claude_env]) for code, exit_file, leaf_code, flags, command, claude_env in
            [(code, exit_file, leaf_code, flags, command, claude_env), unset]] == [
        (0, "0\n", 0, today, ["sonnet"], []),
        (0, "0\n", 0, today, ["sonnet"], []),
    ]
    assert command[-2:] == unset[4][-2:] == ["--model", "sonnet"]


def test_cli_launches_a_revise_leaf_on_veri_model_revise_recording_it_on_the_launch_and_passing_it_as_claudes_model(
        monkeypatch, tmp_path, supervise, run_cli):
    import json
    work = tmp_path / "revise"
    code, _, _, flags, _, _ = leaf_model_chain(
        monkeypatch, tmp_path, supervise, run_cli, "revise-green-2",
        env={"VERI_MODEL_DEVELOPER": "sonnet", "VERI_MODEL_REVISE": "opus"}, cwd=work)
    launches = [json.loads(line) for line in (work / ".tdd" / "events.jsonl").read_text().splitlines()]
    assert (code, [e.get("model") for e in launches if e.get("event") == "launch"], flags) == (0, ["opus"], ["opus"])


def test_cli_launches_develop_red_and_verify_green_on_sonnet_and_revise_green_2_and_develop_exhausted_on_opus_when_no_model_variable_is_set(
        monkeypatch, tmp_path, supervise, run_cli):
    names = ["develop-red", "verify-green", "revise-green-2", "develop-exhausted"]
    got = {}
    for n in names:
        code, _, _, flags, _, _ = leaf_model_chain(monkeypatch, tmp_path, supervise, run_cli, n)
        got[n] = (code, flags[0] if flags else None)
    assert got == {
        "develop-red": (0, "sonnet"), "verify-green": (0, "sonnet"),
        "revise-green-2": (0, "opus"), "develop-exhausted": (0, "opus")}


def test_cli_launches_revise_green_1_on_opus_after_a_verify_green_reject_then_the_next_develop_red_and_develop_refactor_on_sonnet_in_the_same_tdd_directory_when_no_model_variable_is_set(
        monkeypatch, tmp_path, supervise, run_cli):
    work = tmp_path / "one-tdd-dir"
    names = ["verify-green", "revise-green-1", "develop-red", "develop-refactor"]
    got = []
    for n in names:
        code, _, _, flags, _, _ = leaf_model_chain(monkeypatch, tmp_path, supervise, run_cli, n, cwd=work)
        got.append((n, code, flags[0] if flags else None))
    assert got == [
        ("verify-green", 0, "sonnet"), ("revise-green-1", 0, "opus"),
        ("develop-red", 0, "sonnet"), ("develop-refactor", 0, "sonnet")]


def test_cli_launches_a_leaf_whose_own_arguments_carry_model_with_exactly_that_one_model_and_no_default_for_a_verifier_and_a_redo_leaf(
        monkeypatch, tmp_path, supervise, run_cli):
    names = ["verify-green", "revise-green-2", "develop-exhausted"]
    got = {}
    for n in names:
        code, _, _, flags, _, _ = leaf_model_chain(monkeypatch, tmp_path, supervise, run_cli, n, extra=["--model", "x"])
        got[n] = (code, flags)
    assert got == {n: (0, ["x"]) for n in names}
