"""Cases for how supervise.sh launches a leaf and records its exit."""
import importlib
import os
import subprocess
import sys

import pytest

from supervise_process_support import (
    checked_step,
    clean_env,
    fake_leaf_launch,
    work_tree_hashes_to_tree,  # noqa: F401
)


@pytest.fixture
def supervise():
    return importlib.import_module("veri.supervise")


def test_main_launches_the_leaf_through_one_sh_wrapper_in_its_own_group_logging_it_and_recording_its_rc_then_reports_success_or_failure(
        monkeypatch, tmp_path, capsysbinary, supervise):
    import signal
    import time
    monkeypatch.setattr(signal, "signal", lambda *_: None)
    monkeypatch.setattr(time, "sleep", lambda *_: None)
    clean_env(monkeypatch)

    answers = []
    for rc in (0, 1):
        work = tmp_path / f"rc-{rc}"
        work.mkdir()
        monkeypatch.chdir(work)
        launches = fake_leaf_launch(monkeypatch)
        leaf = ["sh", "-c", f"printf 'leaf out\\n'; printf 'leaf err\\n' >&2; exit {rc}"]
        code = supervise.main(["verdict-red", *leaf])
        out, err = capsysbinary.readouterr()

        def read(name, work=work):
            path = work / ".tdd" / name
            return path.read_bytes() if path.exists() else None

        answers.append((
            code, out, err.splitlines()[-1:],
            read("verdict-red.log"), read("verdict-red.rc"), read("verdict-red.exit"),
            [(args[:2], kwargs.get("process_group"), kwargs.get("stdin")) for args, kwargs in launches],
        ))

    assert answers == [
        (0, b"leaf out\nleaf err\n", [b"supervise[verdict-red]: success"],
         b"leaf out\nleaf err\n", b"0\n", b"0\n", [(["/bin/sh", "-c"], 0, None)]),
        (1, b"leaf out\nleaf err\n", [b"supervise[verdict-red]: failure"],
         b"leaf out\nleaf err\n", b"1\n", b"1\n", [(["/bin/sh", "-c"], 0, None)]),
    ]


def test_main_maps_the_leaf_rc_to_its_exit_code_records_its_own_pid_and_clears_a_stale_log_rc_and_exit_before_the_launch_leaving_a_leafs_own_exit_record(
        monkeypatch, tmp_path, capsysbinary, supervise):
    import signal
    import time
    monkeypatch.setattr(signal, "signal", lambda *_: None)
    monkeypatch.setattr(time, "sleep", lambda *_: None)
    clean_env(monkeypatch)
    monkeypatch.setattr(importlib.import_module("pid_file"), "ps_field",
                        lambda field, pid: "Thu Nov 11 09:00:00 2026", raising=True)

    leaves = {
        "rc-2": ("exit 2", False),
        "rc-3": ("exit 3", False),
        "rc-126": ("exit 126", False),
        "rc-127": ("exit 127", False),
        "rc-empty": ("exit 0", True),
        "own-exit": ("printf '7\\n' > .tdd/verdict-red.exit; exit 1", False),
    }
    real_popen = subprocess.Popen
    answers = {}
    for label, (script, empty_rc) in leaves.items():
        work = tmp_path / label
        (work / ".tdd").mkdir(parents=True)
        tdd = work / ".tdd"
        (tdd / "verdict-red.log").write_bytes(b"stale log\n")
        (tdd / "verdict-red.rc").write_bytes(b"0\n")
        (tdd / "verdict-red.exit").write_bytes(b"5\n")
        monkeypatch.chdir(work)
        monkeypatch.setattr(subprocess, "Popen", real_popen)
        fake_leaf_launch(monkeypatch)
        launching = subprocess.Popen
        seen = []

        def popen(args, *a, _launching=launching, _tdd=tdd, _empty_rc=empty_rc, _seen=seen, **kwargs):
            if list(args[:2]) == ["/bin/sh", "-c"]:
                def read(name):
                    path = _tdd / name
                    return path.read_bytes() if path.exists() else None
                _seen.append((read("verdict-red.pid"), read("verdict-red.log"),
                              read("verdict-red.rc"), read("verdict-red.exit")))
            leaf = _launching(args, *a, **kwargs)
            if _empty_rc and list(args[:2]) == ["/bin/sh", "-c"]:
                (_tdd / "verdict-red.rc").write_bytes(b"")
            return leaf

        monkeypatch.setattr(subprocess, "Popen", popen)
        code = supervise.main(["verdict-red", "sh", "-c", script])
        _, err = capsysbinary.readouterr()
        answers[label] = (code, err.splitlines()[-1:], (tdd / "verdict-red.exit").read_bytes(), seen)

    before = (f"{os.getpid()}\nThu Nov 11 09:00:00 2026\n".encode(), b"", None, None)
    failure = [b"supervise[verdict-red]: failure"]
    assert answers == {
        "rc-2": (2, failure, b"2\n", [before]),
        "rc-3": (1, failure, b"1\n", [before]),
        "rc-126": (1, failure, b"1\n", [before]),
        "rc-127": (1, failure, b"1\n", [before]),
        "rc-empty": (1, failure, b"1\n", [before]),
        "own-exit": (1, failure, b"7\n", [before]),
    }


def test_main_marks_a_watched_names_launch_and_exit_as_records_under_its_role_and_none_for_a_verdict_or_refused_name_whose_failure_changes_nothing(
        monkeypatch, tmp_path, capsysbinary, supervise, events):
    import signal
    import time
    monkeypatch.setattr(signal, "signal", lambda *_: None)
    monkeypatch.setattr(time, "sleep", lambda *_: None)
    monkeypatch.setattr(time, "clock_gettime", lambda *_: 5000.0)

    def run_one(label, name, appendable, script, **env):
        work = tmp_path / label
        work.mkdir()
        monkeypatch.chdir(work)
        clean_env(monkeypatch, **env)
        if not appendable:
            events.unappendable(work)
        fake_leaf_launch(monkeypatch)
        events.refuse_event_sh()
        code = supervise.main([name, "sh", "-c", script])
        out, err = capsysbinary.readouterr()
        exit_record = (work / ".tdd" / f"{name}.exit").read_bytes()
        role_lines = [line for line in err.splitlines() if line.startswith(b"leaf-role:")]
        return code, out, exit_record, events.records(work), role_lines

    context = {"issue": "1073", "actor": "developer", "phase": "red", "step": "4", "attempt": "1",
               "skill_commit": "0123456789abcdef0123456789abcdef01234567"}
    marked = [
        {**context, "event": "launch", "name": "develop-red", "cmd": "sh -c printf 'leaf out\\n'; exit 1",
         "model": "opus-x"},
        {**context, "event": "exit", "status": "1", "secs": "0", "name": "develop-red"},
    ]
    leaf = "printf 'leaf out\\n'; exit 1"
    env = {"VERI_ISSUE": "1073", "VERI_STEP": "4", "VERI_MODEL": "opus-x", "VERI_TIMEOUT": "900"}
    assert run_one("ok", "develop-red", True, leaf, **env) == (1, b"leaf out\n", b"1\n", marked, [])
    assert run_one("failing", "develop-red", False, leaf, **env) == (1, b"leaf out\n", b"1\n", [], [])

    assert run_one("verdict", "verdict-plan", True, leaf, **env) == (1, b"leaf out\n", b"1\n", [], [])

    code, out, exit_record, records, role_lines = run_one("bogus", "bogus-x", True, "printf 'leaf out\\n'", **env)
    diagnostic = b"leaf-role: leaf name 'bogus-x' has an unknown leading word (want develop-*|revise-*|verify-*|conductor-*)"
    assert (code, out, exit_record, records, role_lines) == (0, b"leaf out\n", b"0\n", [], [diagnostic, diagnostic])


VERIFIER_FULL_RUN = """\
import os, sys
sys.path[:0] = [%r, %r]
import pytest
sys.path.insert(0, sys.path[0] + "/tests/leg")
import pytest_leg
marks, release = sys.argv[1:3]
def spy(args):
    open(os.path.join(marks, "started-after-release" if os.path.exists(release) else "started-before-release"), "a").close()
    return pytest.ExitCode.OK
pytest.main = spy
sys.exit(pytest_leg.main([]))
"""


@pytest.mark.process("a verify leaf launched through supervise runs a real full-run launcher beside a test-held full-suite flock")
@pytest.mark.timeout(60)
def test_main_hands_a_verify_leaf_veri_test_lock_0_and_a_develop_leaf_no_such_variable_2195(
        monkeypatch, tmp_path, supervise):
    import fcntl
    import signal
    import threading
    import time
    full_run_lock = importlib.import_module("veri.full_run_lock")
    scripts = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
    home, marks, work = tmp_path / "home", tmp_path / "marks", tmp_path / "work"
    for directory in (home, marks, work):
        directory.mkdir()
    release = tmp_path / "release"
    monkeypatch.setattr(signal, "signal", lambda *_: None)
    clean_env(monkeypatch, VERI_STUCK_RETRIES="0", VERI_HEARTBEAT="50", VERI_TIMEOUT="50")
    monkeypatch.setenv("HOME", str(home))
    for variable in ("VERI_PYTEST_IMPORTABLE", "VERI_PYTEST_TIMEOUT_IMPORTABLE", "VERI_PYTEST_XDIST_IMPORTABLE"):
        monkeypatch.setenv(variable, "1")
    monkeypatch.chdir(work)
    fake_leaf_launch(monkeypatch)
    for variable, value in checked_step(work).items():
        monkeypatch.setenv(variable, value)
    script = work / "full_run.py"
    script.write_text(VERIFIER_FULL_RUN % (scripts, os.path.join(scripts, "veri")))

    codes = []
    with open(full_run_lock.path(), "a+") as held:
        fcntl.flock(held, fcntl.LOCK_EX)
        runner = threading.Thread(target=lambda: codes.append(
            supervise.main(["verify-red", sys.executable, str(script), str(marks), str(release)])))
        runner.start()
        log = work / ".tdd" / "verify-red.log"
        deadline = time.monotonic() + 10
        while time.monotonic() < deadline and not (log.exists() and "waiting for the full run" in log.read_text()) \
                and not (marks / "started-before-release").exists():
            time.sleep(0.05)
        release.touch()
        fcntl.flock(held, fcntl.LOCK_UN)
    runner.join(timeout=30)

    assert (sorted(p.name for p in marks.iterdir()), codes) == (["started-after-release"], [0])

    monkeypatch.delenv("VERI_TEST_LOCK", raising=False)
    code = supervise.main(["develop-red", "sh", "-c",
                           'printf "develop VERI_TEST_LOCK %s" "${VERI_TEST_LOCK-unset}" > develop-lock'])
    assert (code, (work / "develop-lock").read_text()) == (0, "develop VERI_TEST_LOCK unset")
