"""Process cases for veri/build_develop_prompt.py, the module build-develop-prompt.sh is a shim over."""
import os
import re
import signal
import subprocess
import time

import pytest

from conftest import SCRIPTS


def _spec(tmp_path, extra=""):
    spec = tmp_path / "spec.md"
    spec.write_text('zorblat("Frob & Nitz/Quux") must return "frob-nitz-quux" — see {ref}\\n done.\n' + extra)
    return str(spec)


@pytest.mark.process("build-develop-prompt.sh run through a symlink to the scripts directory from another working directory")
def test_cli_run_through_a_symlink_to_the_scripts_directory_answers_red_green_and_diff_as_in_place_but_names_the_symlink_in_the_timed_test_run_path(
        tmp_path):
    import subprocess

    spec = _spec(tmp_path)
    step = "QWIXTLE: a seed ending in a newline gains the block and reports added"
    diff_step = "the dead counted line in the status suite is gone ⟦diff-checked⟧ ⟦criterion 5⟧"
    test_cmd = 'make test ZORBLAT=1 -- --only "frob & nitz/quux"'
    linked = tmp_path / "linked"
    linked.mkdir()
    (linked / "veri-scripts").symlink_to(SCRIPTS)
    calls = {
        "red": ["red", spec, step, test_cmd],
        "green": ["green", spec, step, test_cmd, "tests/zorblat/test_frob & nitz.sh",
                  "qwixtle seeds a newline-terminated block", "make unit"],
        "diff": ["diff", spec, diff_step, test_cmd, 'make unit ZORBLAT=fast -- --only "frob & nitz/quux"'],
    }
    problems = []
    for label, argv in calls.items():
        want = subprocess.run([str(SCRIPTS / "build-develop-prompt.sh"), *argv], capture_output=True, text=True,
                              cwd=str(tmp_path))
        got = subprocess.run(["./veri-scripts/build-develop-prompt.sh", *argv], capture_output=True, text=True,
                             cwd=str(linked))
        in_place = f"{SCRIPTS}/timed-test-run.sh"
        if in_place not in want.stdout:
            problems.append(f"{label} in place names no {in_place}")
        affected = f"{SCRIPTS}/affected-suites.sh"
        if affected not in want.stdout:
            problems.append(f"{label} in place names no {affected}")
        expected = want.stdout.replace(in_place, f"{linked}/veri-scripts/timed-test-run.sh")
        expected = expected.replace(affected, f"{linked}/veri-scripts/affected-suites.sh")
        expected = expected.replace(f"{tmp_path}/.tdd/", f"{linked}/.tdd/")
        if label == "red":
            if f"`{tmp_path}/.tdd/red-prediction.md`" not in want.stdout:
                problems.append(f"red in place names no {tmp_path}/.tdd/red-prediction.md")
            if f"`{linked}/.tdd/red-prediction.md`" not in got.stdout:
                problems.append(f"red through the link names no {linked}/.tdd/red-prediction.md")
        if (got.returncode, got.stdout, got.stderr) != (want.returncode, expected, want.stderr):
            problems.append(f"{label} differs through the link")

    assert problems == []


@pytest.mark.process("build-develop-prompt.sh, then the timeout prefix it renders running an sh stub and the sleep that sh starts")
def test_6414_the_time_limit_in_the_rendered_green_prompt_leaves_neither_a_stuck_probe_nor_its_child_running(tmp_path):
    rendered = subprocess.run(
        [str(SCRIPTS / "build-develop-prompt.sh"), "green", _spec(tmp_path), "step", "make test", "tests/test_x.py",
         "test_x", "make unit"],
        cwd=tmp_path, env={**os.environ, "VERI_MUTATION_PROBE_TIMEOUT": "1"}, capture_output=True, text=True,
        timeout=20, check=True).stdout
    prefix = re.search(r"timeout -k 10 1(?!\d)", rendered)
    assert prefix is not None

    pid_files = [tmp_path / "stub.pid", tmp_path / "child.pid"]
    pids = []
    probe = subprocess.Popen(
        [*prefix.group().split(), "sh", "-c", 'echo $$ > "$1"; sleep 30 & echo $! > "$2"; wait', "sh",
         *map(str, pid_files)],
        cwd=tmp_path, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    try:
        try:
            probe.wait(timeout=10)
        except subprocess.TimeoutExpired:
            pass
        pids = [int(path.read_text()) for path in pid_files]
        running = list(pids)
        deadline = time.monotonic() + 5
        while running and time.monotonic() < deadline:
            for pid in list(running):
                try:
                    os.kill(pid, 0)
                except ProcessLookupError:
                    running.remove(pid)
            time.sleep(0.05)
        assert (probe.poll() is not None, running) == (True, [])
    finally:
        if not pids:
            pids = [int(path.read_text()) for path in pid_files if path.exists()]
        for pid in pids:
            try:
                os.kill(pid, signal.SIGKILL)
            except ProcessLookupError:
                pass
        if probe.poll() is None:
            probe.kill()
            probe.wait()
