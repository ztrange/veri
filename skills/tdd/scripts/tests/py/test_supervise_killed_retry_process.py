"""Cases for supervise.sh retrying a killed-stuck leaf and recording each attempt."""
import importlib
import json
import os
import pathlib
import subprocess
import sys
import time

import pytest

from conftest import SCRIPTS, supervised
from supervise_process_support import (
    REAL_LEAF_ENV,
    Runaway,
    StubLeaf,
    as_asked,
    clean_env,
    fake_clocked_leaf,
    install_awake_fakes,
    patch_clocks,
    prepare_real_leaf,
    work_tree_hashes_to_tree,  # noqa: F401
)


@pytest.mark.process("supervise.sh runs a real leaf whose whole process group the test SIGKILLs from outside")
@pytest.mark.timeout(60)
def test_2427_a_leaf_sigkilled_by_another_process_exits_2_with_cause_killed_external_and_is_not_retried(tmp_path):
    work = tmp_path / "work"
    work.mkdir()
    subprocess.run(["git", "init", "-q"], cwd=work, check=True)
    pidfile = tmp_path / "leaf.pid"
    leaf = None
    with supervised([str(SCRIPTS / "supervise.sh"), "develop-red", "sh", "-c",
                     'echo $$ > "$1"; exec sleep 60', "sh", str(pidfile)],
                    cwd=work, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True,
                    env={"VERI_HOME": os.environ["VERI_HOME"],
                         "PATH": os.path.dirname(sys.executable) + ":/usr/bin:/bin", "VERI_STUCK_RETRIES": "1",
                         "VERI_POLL": "0.05", "VERI_TIMEOUT": "3", "VERI_HEARTBEAT": "600",
                         "VERI_ISSUE": "2427", "VERI_STEP": "1", "PYTHONDONTWRITEBYTECODE": "1"}) as ran:
        while ran.poll() is None and leaf is None:
            text = pidfile.read_text().strip() if pidfile.exists() else ""
            leaf = int(text) if text.isdigit() else None
            time.sleep(0.02)
        if leaf is not None:
            os.killpg(os.getpgid(leaf), 9)
        out, err = ran.communicate(timeout=20)
    events = [json.loads(line) for line in (work / ".tdd" / "events.jsonl").read_text().splitlines()]
    exits = [e for e in events if e.get("event") == "exit"]

    assert (ran.returncode, [e for e in events if e.get("event") == "retry"] == [],
            [e.get("cause") for e in exits]) == (2, True, ["killed-external"]), err


@pytest.mark.process("supervise.sh runs a real leaf that outlives VERI_TIMEOUT, so supervise.sh itself SIGKILLs it")
@pytest.mark.timeout(60)
def test_2427_a_leaf_killed_by_the_supervisors_own_hard_timeout_stays_killed_stuck_and_is_retried_within_its_budget(tmp_path):
    work = tmp_path / "work"
    work.mkdir()
    subprocess.run(["git", "init", "-q"], cwd=work, check=True)
    ran = subprocess.run([str(SCRIPTS / "supervise.sh"), "develop-red", "sleep", "60"],
                         cwd=work, capture_output=True, text=True, timeout=30,
                         env={"VERI_HOME": os.environ["VERI_HOME"],
                              "PATH": os.path.dirname(sys.executable) + ":/usr/bin:/bin", "VERI_STUCK_RETRIES": "1",
                              "VERI_POLL": "0.05", "VERI_TIMEOUT": "1", "VERI_HEARTBEAT": "600",
                              "VERI_ISSUE": "2427", "VERI_STEP": "1", "PYTHONDONTWRITEBYTECODE": "1"})
    events = [json.loads(line) for line in (work / ".tdd" / "events.jsonl").read_text().splitlines()]
    retries = [e for e in events if e.get("event") == "retry"]
    exits = [e for e in events if e.get("event") == "exit"]

    assert (ran.returncode, len(retries), [e.get("cause") for e in exits]) == (
        2, 1, ["hard timeout 1s exceeded"]), ran.stderr


@pytest.mark.process("supervise.sh runs a real hanging verifier stub as verdict-green past VERI_TIMEOUT, then classify-bail.sh"
                     " classifies the cause its verdict event carries")
@pytest.mark.timeout(60)
def test_5149_an_outer_verdict_supervision_killed_stuck_after_its_retries_records_verify_timeout_a_process_cause(tmp_path):
    work = tmp_path / "work"
    work.mkdir()
    subprocess.run(["git", "init", "-q"], cwd=work, check=True)
    verifier = tmp_path / "hung-verifier"
    verifier.write_text("#!/bin/sh\nexec sleep 60\n")
    verifier.chmod(0o755)
    env = {"VERI_HOME": os.environ["VERI_HOME"], "PATH": os.path.dirname(sys.executable) + ":/usr/bin:/bin",
           "VERI_STUCK_RETRIES": "1", "VERI_POLL": "0.05", "VERI_TIMEOUT": "1", "VERI_HEARTBEAT": "1",
           "VERI_ISSUE": "5149", "VERI_STEP": "1", "PYTHONDONTWRITEBYTECODE": "1"}
    ran = subprocess.run([str(SCRIPTS / "supervise.sh"), "verdict-green", str(verifier)],
                         cwd=work, capture_output=True, text=True, timeout=30, env=env)
    journal = work / ".tdd" / "events.jsonl"
    events = [json.loads(line) for line in journal.read_text().splitlines()] if journal.exists() else []
    verdicts = [(e.get("actor"), e.get("phase"), e.get("verdict"), e.get("cause"))
                for e in events if e.get("event") == "verdict"]
    classified = subprocess.run([str(SCRIPTS / "classify-bail.sh"), *[cause for *_, cause in verdicts[:1]]],
                                capture_output=True, text=True, timeout=30, env=env)

    assert (ran.returncode, "supervise[verdict-green]: killed-stuck" in ran.stderr, verdicts,
            classified.returncode, classified.stdout) == (
        2, True, [("verifier", "green", "malformed", "verify-timeout")], 0, "process\n"), ran.stderr


@pytest.fixture
def supervise():
    return importlib.import_module("veri.supervise")


def test_main_preserves_each_killed_attempt_when_issue_step_and_head_are_there_and_retries_a_killed_leaf_while_tries_are_below_veri_stuck_retries_read_as_bash_arithmetic(
        monkeypatch, tmp_path, capsysbinary, supervise, events):
    import signal
    import time
    monkeypatch.setattr(signal, "signal", lambda *_: None)
    preserver = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(supervise.__file__))),
                             "preserve-attempt.sh")

    def stuck(label, ends_at=None, preserve_rc=0, head_ok=True, **env):
        work = tmp_path / label
        work.mkdir()
        monkeypatch.chdir(work)
        clean_env(monkeypatch, VERI_TIMEOUT="5000", VERI_HEARTBEAT="3", VERI_KILL_POLL="0.25", **env)
        clock = {"wall": 1000, "dates": 0}
        leaves, preserved = [], []

        def signalled(*_):
            leaves[-1].returncode = -signal.SIGTERM

        monkeypatch.setattr(os, "killpg", signalled)
        monkeypatch.setattr(os, "kill", signalled)
        monkeypatch.setattr(time, "sleep", lambda secs: None)
        monkeypatch.setattr(time, "clock_gettime", lambda *_: float(clock["wall"] + 4000))

        def wall():
            clock["dates"] += 1
            if clock["dates"] > 2000:
                raise Runaway()
            clock["wall"] += 1
            return str(clock["wall"])

        patch_clocks(monkeypatch, wall, lambda _log: "1000")

        def run(args, *_, **kwargs):
            words = [str(a) for a in args]
            code, out = 0, ""
            if words[:1] == ["git"]:
                if words[1:] == ["rev-parse", "--verify", "-q", "HEAD"]:
                    code = 0 if head_ok else 1
                out = "0123456789abcdef0123456789abcdef01234567\n" if code == 0 else ""
                if "--show-toplevel" in words:
                    out = os.getcwd() + "\n"
                elif "commit-tree" in words:
                    out = "c" * 40 + "\n"
                elif "update-ref" in words:
                    preserved.append(words[2:])
                    code, out = preserve_rc, ""
            elif words and words[0] == preserver:
                raise AssertionError(f"preserve-attempt.sh started as a process: {words}")
            out = as_asked(out, kwargs) if kwargs.get("stdout") == subprocess.PIPE else None
            return subprocess.CompletedProcess(args, code, out, None)

        def popen(args, *_, **kwargs):
            if list(args[:2]) != ["/bin/sh", "-c"]:
                raise AssertionError(f"unexpected Popen: {args}")
            leaf = StubLeaf()
            leaves.append(leaf)
            if len(leaves) == ends_at:
                pathlib.Path(args[5]).write_text("0\n")
                leaf.returncode = 0
            return leaf

        monkeypatch.setattr(subprocess, "run", run)
        monkeypatch.setattr(subprocess, "check_output", lambda args, *a, **k: run(args, **k).stdout)
        monkeypatch.setattr(subprocess, "call", lambda args, *a, **k: run(args, **k).returncode)
        monkeypatch.setattr(subprocess, "check_call", lambda args, *a, **k: run(args, **k).returncode)
        monkeypatch.setattr(subprocess, "Popen", popen)
        events.refuse_event_sh()

        try:
            code = supervise.main(["develop-red", "leaf-hang"])
        except Runaway:
            code = "<never ended>"
        except Exception as error:
            code = repr(error)
        out, err = capsysbinary.readouterr()
        return {"code": code, "launches": len(leaves), "preserved": preserved,
                "retries": [r for r in events.records(work) if r["event"] == "retry"],
                "refused": [r for r in events.records(work) if r["event"] == "launch-refused"],
                "out": out, "err": err.decode(errors="replace")}

    def kept(*attempts):
        return [[f"refs/veri/attempts/1073/27/develop-red-{a}", "c" * 40] for a in attempts]

    retry = {"issue": "1073", "actor": "developer", "phase": "red", "step": "27", "event": "retry", "attempt": "1",
             "skill_commit": "0123456789abcdef0123456789abcdef01234567", "cause": "no heartbeat for 4s (window 3s)",
             "name": "develop-red"}
    issue_step = {"VERI_ISSUE": "1073", "VERI_STEP": "27"}

    default = stuck("default", **issue_step)
    assert (default["code"], default["launches"], default["preserved"], default["retries"], default["out"]) == (
        2, 2, kept(1, 2), [retry], b"")
    assert "supervise[develop-red]: retry 1/1 after killed-stuck\n" in default["err"]

    failing = stuck("failing", preserve_rc=1, VERI_STUCK_RETRIES="0", **issue_step)
    assert (failing["code"], failing["preserved"]) == (2, kept(1))
    assert ("supervise[develop-red]: could not preserve the stuck attempt"
            " (issue 1073 step 27 develop-red attempt 1)\n") in failing["err"]

    empty_step = stuck("no-step", VERI_STUCK_RETRIES="0", VERI_ISSUE="1073", VERI_STEP="")
    assert (empty_step["code"], empty_step["launches"], empty_step["preserved"], empty_step["out"]) == (2, 0, [], b"")
    assert len(empty_step["err"].splitlines()) == 1 and "VERI_STEP" in empty_step["err"], empty_step["err"]
    assert [(r["name"], bool(r["reason"])) for r in empty_step["refused"]] == [("develop-red", True)], empty_step["refused"]

    unpreserved = [stuck("no-issue", VERI_STUCK_RETRIES="0", VERI_ISSUE="", VERI_STEP="27"),
                   stuck("no-head", head_ok=False, VERI_STUCK_RETRIES="0", **issue_step)]
    assert [(r["code"], r["launches"], r["preserved"]) for r in unpreserved] == [(2, 1, [])] * 2

    budgets = {retries: stuck(f"budget{retries}", VERI_STUCK_RETRIES=retries, **issue_step)
               for retries in ("0", "-1", "010", "abc")}
    budgets["08"] = stuck("budget08", ends_at=4, VERI_STUCK_RETRIES="08", **issue_step)
    assert {k: (r["code"], r["launches"], r["preserved"], len(r["retries"])) for k, r in budgets.items()} == {
        "0": (2, 1, kept(1), 0),
        "-1": (2, 0, [], 0),
        "010": (2, 11, kept(*range(1, 12)), 10),
        "abc": (2, 0, [], 0),
        "08": (0, 4, kept(1, 2, 3), 3),
    }


def test_cli_appends_one_retry_event_carrying_the_kill_cause_per_relaunch_and_one_exit_event_carrying_the_0_1_2_status_the_kill_cause_and_the_attempts_wall_seconds(
        monkeypatch, tmp_path, supervise, run_cli, events):
    import signal
    monkeypatch.setattr(signal, "signal", lambda *_: None)
    clean_env(monkeypatch)

    def kept(work):
        return [r for r in events.records(work) if r["event"] in ("retry", "exit")]

    def real_leaf(name, script):
        work = prepare_real_leaf(monkeypatch, tmp_path, name)
        events.refuse_event_sh()
        run_cli(supervise, [name, "sh", "-c", script], cwd=work, env=REAL_LEAF_ENV)
        return kept(work)

    def hung_leaf(name, retries):
        work = tmp_path / name
        work.mkdir()
        fake_clocked_leaf(monkeypatch, work, name, True, 10 ** 9)
        launching = subprocess.Popen

        def popen(*a, **k):
            leaf = launching(*a, **k)
            leaf.returncode = None
            return leaf

        monkeypatch.setattr(subprocess, "Popen", popen)
        events.refuse_event_sh()
        run_cli(supervise, [name, "leaf"], cwd=work,
                env={"VERI_STUCK_RETRIES": retries, "VERI_HEARTBEAT": "5", "VERI_TIMEOUT": "5000"})
        return kept(work)

    def shape(records):
        return [{k: v if k != "secs" else "n" if v.isdigit() else v for k, v in r.items()} for r in records]

    cause = "no heartbeat for 6s (window 5s)"
    def context(phase):
        return {"issue": "", "actor": "developer", "phase": phase, "step": "", "attempt": "1",
                "skill_commit": "0123456789abcdef0123456789abcdef01234567"}

    ok = real_leaf("develop-ok", "exit 0")
    failed = real_leaf("develop-fail", "exit 3")
    hung = hung_leaf("develop-hung", "0")
    retried = hung_leaf("develop-retried", "1")
    assert shape(ok) == [{**context("ok"), "event": "exit", "status": "0", "secs": "n", "name": "develop-ok"}]
    assert shape(failed) == [{**context("fail"), "event": "exit", "status": "1", "secs": "n", "name": "develop-fail"}]
    assert shape(hung) == [{**context("hung"), "event": "exit", "status": "2", "cause": cause, "secs": "n",
                           "name": "develop-hung"}]
    assert int(hung[0]["secs"]) >= 5
    assert shape(retried)[:1] == [{**context("retried"), "event": "retry", "cause": cause,
                                     "name": "develop-retried"}]
    assert [r["event"] for r in retried].count("retry") == 1
    assert {k: retried[-1][k] for k in ("event", "status", "cause")} == {"event": "exit", "status": "2", "cause": cause}


def test_cli_ends_a_killed_stuck_leaf_that_succeeds_on_its_retry_in_success_with_the_retrys_output(
        monkeypatch, tmp_path, supervise, run_cli):
    import signal
    monkeypatch.setattr(signal, "signal", lambda *_: None)
    clean_env(monkeypatch)
    work = tmp_path / "flaky"
    work.mkdir()
    real_popen = subprocess.Popen
    fake_clocked_leaf(monkeypatch, work, "flaky", True, 10 ** 9)
    hanging = subprocess.Popen
    launches = []

    def popen(args, *a, **kwargs):
        launches.append(list(args))
        if len(launches) == 1:
            return hanging(args, *a, **kwargs)
        leaf = real_popen(args, *a, **kwargs)
        leaf.wait()
        return leaf

    monkeypatch.setattr(subprocess, "Popen", popen)
    code, out, err = run_cli(supervise, ["flaky", "sh", "-c", "echo 'leaf: recovered on retry'"], cwd=work,
                             env={"VERI_STUCK_RETRIES": "1", "VERI_HEARTBEAT": "5", "VERI_TIMEOUT": "5000"})
    assert (code, out, err.splitlines()[-1:], (work / ".tdd" / "flaky.exit").read_bytes()) == (
        0, "leaf: recovered on retry\n", ["supervise[flaky]: success"], b"0\n")


@pytest.mark.process("git and preserve-attempt.sh run for real: a killed-stuck leaf's attempts are written as git refs")
def test_cli_records_its_own_pid_before_the_leaf_launches_and_preserves_the_relaunched_attempt_and_the_final_one_each_as_its_own_tree_and_log(
        monkeypatch, tmp_path, supervise, run_cli):
    import signal
    monkeypatch.setattr(signal, "signal", lambda *_: None)
    clean_env(monkeypatch)
    for key in ("GIT_AUTHOR_NAME", "GIT_AUTHOR_EMAIL", "GIT_COMMITTER_NAME", "GIT_COMMITTER_EMAIL", "EMAIL"):
        monkeypatch.delenv(key, raising=False)
    for key, value in {"GIT_CONFIG_GLOBAL": os.devnull, "GIT_CONFIG_NOSYSTEM": "1", "GIT_CONFIG_COUNT": "1",
                       "GIT_CONFIG_KEY_0": "user.useConfigOnly", "GIT_CONFIG_VALUE_0": "true"}.items():
        monkeypatch.setenv(key, value)
    real_run, real_popen = subprocess.run, subprocess.Popen
    work = tmp_path / "preserve"
    work.mkdir()
    git = ["git", "-C", str(work), "-c", "user.name=veri", "-c", "user.email=veri@example.test"]
    real_run([*git, "init", "-q", "-b", "main"], check=True)
    real_run([*git, "config", "user.name", "veri"], check=True)
    real_run([*git, "config", "user.email", "veri@example.test"], check=True)
    (work / ".gitignore").write_text(".tdd/\n")
    (work / "src.txt").write_text("the step this leaf never finished\n")
    real_run([*git, "add", "-A"], check=True)
    real_run([*git, "commit", "-q", "-m", "initial"], check=True)

    clock = {"wall": 1000, "awake": 5000}
    seen_pids, leaf_box = [], []

    def sleep(_):
        clock["wall"] += 1
        clock["awake"] += 1
        if clock["wall"] > 5000:
            raise AssertionError("never ended")

    patch_clocks(monkeypatch, lambda: str(clock["wall"]), lambda _log: "1000")

    def answer(args):
        return None

    def popen(args, *a, **kwargs):
        if list(args[:2]) != ["/bin/sh", "-c"]:
            return real_popen(args, *a, **kwargs)
        pidfile = work / ".tdd" / "develop-red.pid"
        seen_pids.append(pidfile.read_text().splitlines()[0] if pidfile.exists() else "<missing>")
        attempts = work / "attempts.txt"
        with attempts.open("a") as f:
            f.write("run\n")
        number = len(attempts.read_text().splitlines())
        pathlib.Path(args[4]).write_text(f"leaf: attempt {number}\n")
        leaf = StubLeaf()
        leaf_box.append(leaf)
        return leaf

    def stop(_pid, sig):
        if sig:
            leaf_box[-1].returncode = -sig

    install_awake_fakes(monkeypatch, clock, None, sleep, stop, answer, popen)

    code, _, _ = run_cli(supervise, ["develop-red", "leaf"], cwd=work, env={
        "VERI_ISSUE": "409", "VERI_STEP": "6", "VERI_HEARTBEAT": "1", "VERI_TIMEOUT": "5000"})

    refs = real_run([*git, "for-each-ref", "--format=%(refname)", "refs/veri/attempts/409/6/"],
                    capture_output=True, text=True).stdout.split()
    trees = sorted(len(real_run([*git, "show", f"{ref}:attempts.txt"], capture_output=True, text=True)
                       .stdout.splitlines()) for ref in refs)
    copies = sorted((work / ".tdd" / "attempts").glob("6-develop-red-*.log"))
    logged = sorted(c.read_text().split("leaf: attempt ")[1].split()[0] for c in copies)
    assert (code, seen_pids, len(refs), trees, len(copies), logged) == (
        2, [str(os.getpid()), str(os.getpid())], 2, [1, 2], 2, ["1", "2"])


def test_main_launches_a_leaf_that_never_answers_the_same_number_of_times_with_veri_no_verdict_retries_above_or_below_veri_stuck_retries_as_without_it_1440(
        monkeypatch, tmp_path, supervise, run_cli):
    import signal
    monkeypatch.setattr(signal, "signal", lambda *_: None)

    def launches_of_a_silent_leaf(label, **env):
        work = tmp_path / label
        (work / ".tdd").mkdir(parents=True)
        clean_env(monkeypatch, VERI_STUCK_RETRIES="1", VERI_HEARTBEAT="3", VERI_TIMEOUT="5000", **env)
        clock = {"wall": 1000, "awake": 5000}
        launched = []

        def sleep(_):
            clock["wall"] += 1
            clock["awake"] += 1
            if clock["wall"] > 5000:
                raise AssertionError("never ended")

        def stop(_pid, sig):
            if sig:
                launched[-1].returncode = -sig

        patch_clocks(monkeypatch, lambda: str(clock["wall"]), lambda _log: "1000")

        def answer(args):
            args = [str(a) for a in args]
            if args[:1] == ["git"]:
                return "0123456789abcdef0123456789abcdef01234567\n"
            return ""

        install_awake_fakes(monkeypatch, clock, StubLeaf(), sleep, stop, answer)

        def popen(args, *_, **k):
            launched.append(StubLeaf())
            return launched[-1]

        monkeypatch.setattr(subprocess, "Popen", popen)
        code, _, _ = run_cli(supervise, ["hang", "leaf"], cwd=work)
        return code, len(launched)

    assert launches_of_a_silent_leaf("alone") == (2, 2)
    assert launches_of_a_silent_leaf("with-no-verdict", VERI_NO_VERDICT_RETRIES="5") == (2, 2)
    assert launches_of_a_silent_leaf("with-no-verdict-below", VERI_NO_VERDICT_RETRIES="0") == (2, 2)
