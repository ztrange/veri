"""Cases that run break-check.sh on real python runs."""
import json
import os
import select
import signal
import subprocess
import sys
import time

import pytest

from conftest import SCRIPTS, run_supervised
from repo_builder import commit_all, git, new_repo


@pytest.mark.process("break-check.sh on real python runs of a two-function module in tmp_path, with bytecode writing on")
def test_6558_of_two_equal_sized_breaks_run_in_one_second_only_the_caught_one_is_reported_caught(tmp_path):
    (tmp_path / "calc.py").write_text("def one():\n    return 1\n\ndef two():\n    return 2\n")
    (tmp_path / "check.py").write_text(
        "import os\nimport sys\n\nos.utime('calc.py', (1_000_000_000, 1_000_000_000))\n"
        "sys.dont_write_bytecode = False\nimport calc\n\nassert calc.one() == 1\n")
    rows = [
        {"name": "one", "file": "calc.py", "old": "return 1", "new": "return 30"},
        {"name": "two", "file": "calc.py", "old": "return 2", "new": "return 40"},
    ]
    (tmp_path / "breaks.jsonl").write_text("".join(json.dumps(row) + "\n" for row in rows))
    ambient = ("PYTHONDONTWRITEBYTECODE", "PYTHONPYCACHEPREFIX")
    env = {name: value for name, value in os.environ.items() if name not in ambient}

    ran = subprocess.run([str(SCRIPTS / "break-check.sh"), "breaks.jsonl", "--", sys.executable, "check.py"],
                         cwd=tmp_path, env=env, capture_output=True, text=True)

    assert (ran.returncode, ran.stdout) == (1, "one: caught\ntwo: unpinned\n"), ran.stderr


@pytest.mark.process("git, break-check.sh and the sh command it runs, sent SIGTERM midway")
def test_6558_a_term_while_breaks_are_applied_ends_that_run_and_leaves_git_status_empty_and_every_file_as_it_was(
    tmp_path
):
    repo = new_repo(tmp_path / "repo")
    commit_all(repo, "fixture", **{"one.txt": "keep alpha keep\n", "two.txt": "keep gamma keep\n"})
    rows = [
        {"name": "one", "file": "one.txt", "old": "alpha", "new": "beta"},
        {"name": "two", "file": "two.txt", "old": "gamma", "new": "delta"},
    ]
    (tmp_path / "breaks.jsonl").write_text("".join(json.dumps(row) + "\n" for row in rows))
    started = tmp_path / "started"
    command = ["sh", "-c", 'grep -q alpha one.txt && exit 0; echo $$ > "$1"; exec sleep 20', "sh", str(started)]
    checker = subprocess.Popen([str(SCRIPTS / "break-check.sh"), str(tmp_path / "breaks.jsonl"), "--", *command],
                               cwd=repo, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    sleeper = None
    try:
        deadline = time.monotonic() + 10
        while time.monotonic() < deadline and not (started.exists() and started.read_text().endswith("\n")):
            time.sleep(0.02)
        assert started.exists(), "the run with breaks applied never started"
        sleeper = int(started.read_text())
        checker.send_signal(signal.SIGTERM)
        checker.wait(timeout=10)
        deadline = time.monotonic() + 2
        running = True
        while running and time.monotonic() < deadline:
            try:
                os.kill(sleeper, 0)
                time.sleep(0.02)
            except ProcessLookupError:
                running = False
        left = (running, (repo / "one.txt").read_text(), (repo / "two.txt").read_text(),
                git(repo, "status", "--porcelain"))
    finally:
        if sleeper is not None:
            try:
                os.kill(sleeper, signal.SIGKILL)
            except ProcessLookupError:
                pass
        if checker.poll() is None:
            checker.kill()
            checker.wait()
    assert left == (False, "keep alpha keep\n", "keep gamma keep\n", "")


@pytest.mark.process("break-check.sh on an sh command in tmp_path that prints on every run")
def test_6558_stdout_holds_only_the_row_answers_when_the_command_prints(tmp_path):
    (tmp_path / "one.txt").write_text("alpha\n")
    row = {"name": "one", "file": "one.txt", "old": "alpha", "new": "beta"}
    (tmp_path / "breaks.jsonl").write_text(json.dumps(row) + "\n")

    ran = subprocess.run([str(SCRIPTS / "break-check.sh"), "breaks.jsonl", "--", "sh", "-c",
                          "echo printed by the command; grep -q alpha one.txt"],
                         cwd=tmp_path, capture_output=True, text=True)

    assert (ran.returncode, ran.stdout) == (0, "one: caught\n"), ran.stderr


@pytest.mark.process("break-check.sh handing a row's case through sh to the quiet test files command in tmp_path")
def test_6558_the_quiet_test_files_command_receives_a_rows_case_as_its_only_argument(tmp_path):
    (tmp_path / "CLAUDE.md").write_text("veri: quiet test files: sh quiet.sh\n")
    (tmp_path / "quiet.sh").write_text('[ "$#" = 1 ] && [ "$1" = "test one" ] || exit 0\ngrep -q alpha one.txt\n')
    (tmp_path / "one.txt").write_text("alpha\n")
    row = {"name": "one", "file": "one.txt", "old": "alpha", "new": "beta", "case": "test one"}
    (tmp_path / "breaks.jsonl").write_text(json.dumps(row) + "\n")

    ran = subprocess.run([str(SCRIPTS / "break-check.sh"), "breaks.jsonl", "--", "true"],
                         cwd=tmp_path, capture_output=True, text=True)

    assert (ran.returncode, ran.stdout) == (0, "one: caught\n"), ran.stderr


@pytest.mark.process("break-check.sh sent SIGTERM by the sh command it runs with a break applied, in tmp_path")
def test_6558_a_term_makes_break_check_exit_128_plus_the_signal_number_with_no_row_answered(tmp_path):
    (tmp_path / "one.txt").write_text("alpha\n")
    row = {"name": "one", "file": "one.txt", "old": "alpha", "new": "beta"}
    (tmp_path / "breaks.jsonl").write_text(json.dumps(row) + "\n")

    ran = subprocess.run([str(SCRIPTS / "break-check.sh"), "breaks.jsonl", "--", "sh", "-c",
                          "grep -q alpha one.txt || { kill -TERM $PPID; exec sleep 20; }"],
                         cwd=tmp_path, capture_output=True, text=True, timeout=10)

    assert (ran.returncode, ran.stdout) == (128 + signal.SIGTERM, ""), ran.stderr


@pytest.mark.process("break-check.sh whose stdout pipe is read while the sh command it runs waits with a break applied")
def test_6563_a_row_its_own_case_answered_is_read_from_stdout_while_the_later_run_of_the_command_is_still_going(
    tmp_path
):
    (tmp_path / "CLAUDE.md").write_text("veri: quiet test files: sh quiet.sh\n")
    (tmp_path / "quiet.sh").write_text("grep -q alpha one.txt\n")
    (tmp_path / "one.txt").write_text("alpha\n")
    (tmp_path / "two.txt").write_text("gamma\n")
    rows = [
        {"name": "one", "file": "one.txt", "old": "alpha", "new": "beta", "case": "test one"},
        {"name": "two", "file": "two.txt", "old": "gamma", "new": "delta"},
    ]
    (tmp_path / "breaks.jsonl").write_text("".join(json.dumps(row) + "\n" for row in rows))
    started = tmp_path / "started"
    command = ["sh", "-c", "grep -q gamma two.txt && exit 0; echo $$ > started; exec sleep 20"]
    env = {name: value for name, value in os.environ.items() if name != "PYTHONUNBUFFERED"}
    checker = subprocess.Popen([str(SCRIPTS / "break-check.sh"), "breaks.jsonl", "--", *command],
                               cwd=tmp_path, env=env, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL)
    sleeper = None
    try:
        deadline = time.monotonic() + 10
        while time.monotonic() < deadline and not (started.exists() and started.read_text().endswith("\n")):
            time.sleep(0.02)
        assert started.exists(), "the run with the other row's break applied never started"
        sleeper = int(started.read_text())
        readable = select.select([checker.stdout], [], [], 2)[0]
        printed = os.read(checker.stdout.fileno(), 4096) if readable else b""
        read = (printed, checker.poll())
    finally:
        if checker.poll() is None:
            checker.send_signal(signal.SIGTERM)
            try:
                checker.wait(timeout=10)
            except subprocess.TimeoutExpired:
                checker.kill()
                checker.wait()
        checker.stdout.close()
        if sleeper is not None:
            try:
                os.kill(sleeper, signal.SIGKILL)
            except ProcessLookupError:
                pass
    assert read == (b"one: caught\n", None)


@pytest.mark.process("git, break-check.sh and the sh command it runs, which waits past VERI_BREAK_CHECK_BUDGET")
def test_6563_a_budget_that_ends_during_the_halving_stops_that_run_and_prints_each_row_left_as_unchecked(tmp_path):
    repo = new_repo(tmp_path / "repo")
    commit_all(repo, "fixture", **{"one.txt": "alpha\n", "two.txt": "gamma\n", "three.txt": "epsilon\n"})
    rows = [
        {"name": "one", "file": "one.txt", "old": "alpha", "new": "beta"},
        {"name": "two", "file": "two.txt", "old": "gamma", "new": "delta"},
        {"name": "three", "file": "three.txt", "old": "epsilon", "new": "zeta"},
    ]
    (tmp_path / "breaks.jsonl").write_text("".join(json.dumps(row) + "\n" for row in rows))
    started = tmp_path / "started"
    script = ('if grep -q alpha one.txt; then grep -q gamma two.txt && exit 0; echo $$ > "$1"; exec sleep 10; fi; '
              "exit 1")

    ran = subprocess.run(
        [str(SCRIPTS / "break-check.sh"), str(tmp_path / "breaks.jsonl"), "--", "sh", "-c", script, "sh", str(started)],
        cwd=repo, env={**os.environ, "VERI_BREAK_CHECK_BUDGET": "3"}, capture_output=True, text=True, timeout=30)

    assert started.exists(), "the run of the second half never started"
    sleeper = int(started.read_text())
    try:
        os.kill(sleeper, signal.SIGKILL)
        outlived = True
    except ProcessLookupError:
        outlived = False
    files = tuple((repo / name).read_text() for name in ("one.txt", "two.txt", "three.txt"))
    assert (ran.returncode, ran.stdout, outlived, files, git(repo, "status", "--porcelain")) == (
        2, "one: caught\ntwo: unchecked\nthree: unchecked\n", False, ("alpha\n", "gamma\n", "epsilon\n"), ""
    ), ran.stderr


@pytest.mark.process("supervise.sh runs a real sh leaf that waits, then calls break-check.sh on an sh command")
@pytest.mark.timeout(60)
def test_6584_a_break_check_called_late_in_a_supervised_leaf_prints_its_answer_before_the_hard_timeout(tmp_path):
    (tmp_path / "one.txt").write_text("alpha\n")
    row = {"name": "one", "file": "one.txt", "old": "alpha", "new": "beta"}
    (tmp_path / "breaks.jsonl").write_text(json.dumps(row) + "\n")
    leaf = 'sleep 6; "$1" breaks.jsonl -- sh -c "grep -q alpha one.txt && exit 0; exec sleep 30"'
    env = {"VERI_HOME": os.environ["VERI_HOME"], "HOME": str(tmp_path),
           "PATH": os.path.dirname(sys.executable) + ":/usr/bin:/bin", "VERI_TIMEOUT": "12",
           "VERI_STUCK_RETRIES": "0", "VERI_POLL": "0.05", "PYTHONDONTWRITEBYTECODE": "1"}

    ran = run_supervised([str(SCRIPTS / "supervise.sh"), "develop-red", "sh", "-c", leaf, "sh",
                          str(SCRIPTS / "break-check.sh")], 40, cwd=tmp_path, env=env, text=True)

    assert ("one: unchecked\n" in ran.stdout, "killed-stuck" in ran.stderr) == (True, False), ran.stdout + ran.stderr
