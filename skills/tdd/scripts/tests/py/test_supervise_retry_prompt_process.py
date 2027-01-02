"""Cases for supervise.sh and a run-leaf's prompt file: the retry's prompt and a missing or empty one."""
import importlib
import os
import subprocess
import sys

import pytest

from conftest import SCRIPTS
from supervise_process_support import (
    clean_env,
    spy_leaf_start,
    work_tree_hashes_to_tree,  # noqa: F401
)

RETRY_STUB = """#!/bin/sh
n=$(ls %(inputs)s | wc -l | tr -d ' ')
cat >%(inputs)s/input-$n
printf '%%s\\n' "$@" >%(argvs)s/argv-$n
if [ "$n" -lt %(hangs)s ]; then
  cat %(stream)s
  echo $$ >%(hung)s/hung-$n
  exec sleep 60
fi
sleep %(settle)s
exit 0
"""


HUNG_ONLY_CLOCK = """#!/bin/sh
touch %(ticks)s
for pidfile in %(hung)s/hung-*; do
  if [ -f "$pidfile" ] && ps -o stat= -p "$(cat "$pidfile")" | grep -qv '^Z' && grep -q tool_use %(log)s 2>/dev/null; then
    printf x >>%(ticks)s
  fi
done
printf '%%d\\n' "$(wc -c <%(ticks)s)"
"""


def run_hanging_leaf(tmp_path, retries, hangs, before=lambda work: None, settle=0):
    """supervise.sh over run-leaf.sh with a trailing claude argument, its CLAUDE_BIN stub streaming a `make test`
    call and hanging on its first `hangs` attempts: `(ran, work, inputs, argvs)`, one input and argv per attempt."""
    work = tmp_path / "work"
    work.mkdir()
    subprocess.run(["git", "init", "-q"], cwd=work, check=True)
    before(work)
    inputs, argvs, hung = tmp_path / "inputs", tmp_path / "argvs", tmp_path / "hung"
    inputs.mkdir()
    argvs.mkdir()
    hung.mkdir()
    stream = tmp_path / "stream.jsonl"
    stream.write_text(
        '{"type":"system","subtype":"init","session_id":"s"}\n'
        '{"type":"assistant","message":{"content":[{"type":"tool_use","id":"toolu_X","name":"Bash",'
        '"input":{"command":"make test"}}]},"session_id":"s"}\n')
    stub = tmp_path / "claude"
    stub.write_text(RETRY_STUB % {"inputs": inputs, "argvs": argvs, "stream": stream, "hangs": hangs, "settle": settle,
                                  "hung": hung})
    clock = tmp_path / "awake-clock"
    clock.write_text(HUNG_ONLY_CLOCK % {"hung": hung, "ticks": tmp_path / "ticks", "log": work / ".tdd" / "develop-red.log"})
    clock.chmod(0o755)
    stub.chmod(0o755)
    prompt = tmp_path / "prompt.txt"
    prompt.write_text("write the failing test")
    ran = subprocess.run([str(SCRIPTS / "supervise.sh"), "develop-red", str(SCRIPTS / "run-leaf.sh"), str(prompt),
                          "--permission-mode", "bypassPermissions"],
                         cwd=work, capture_output=True, text=True, timeout=50,
                         env={"VERI_HOME": os.environ["VERI_HOME"], "HOME": str(tmp_path),
                              "PATH": os.path.dirname(sys.executable) + ":/usr/bin:/bin",
                              "VERI_STUCK_RETRIES": str(retries), "VERI_POLL": "0.05", "VERI_TOOL_IDLE": "1",
                              "VERI_TIMEOUT": "600", "VERI_HEARTBEAT": "600", "CLAUDE_BIN": str(stub),
                              "VERI_ISSUE": "5355", "VERI_STEP": "1", "PYTHONDONTWRITEBYTECODE": "1",
                              "VERI_AWAKE_CLOCK": str(clock)})
    attempts = range(len(list(inputs.iterdir())))
    return (ran, work, [(inputs / f"input-{n}").read_text() for n in attempts],
            [(argvs / f"argv-{n}").read_text().splitlines() for n in attempts])


@pytest.mark.process("supervise.sh runs run-leaf.sh over a CLAUDE_BIN stub that streams a tool call, then hangs once")
@pytest.mark.timeout(60)
def test_5355_a_killed_stuck_run_leaf_retrys_prompt_names_the_hung_call_and_bounds_it(tmp_path):
    ran, _, (first, retry), argvs = run_hanging_leaf(tmp_path, retries=1, hangs=1)
    note = retry[len(first):]

    assert (first, retry.startswith(first), "Bash: make test" in note, "one test file" in note,
            "time-limited" in note, [a[-2:] for a in argvs]) == (
        "write the failing test", True, True, True, True, [["--permission-mode", "bypassPermissions"]] * 2), ran.stderr


@pytest.mark.process("supervise.sh runs run-leaf.sh over a CLAUDE_BIN stub that streams a tool call, then hangs twice")
@pytest.mark.timeout(80)
def test_5355_a_second_killed_stuck_retry_gets_the_original_prompt_and_one_note(tmp_path):
    ran, _, (first, second, third), _ = run_hanging_leaf(tmp_path, retries=2, hangs=2)

    assert (third.startswith(first), third.count("Your previous attempt was killed as stuck"), third == second) == (
        True, 1, True), ran.stderr


@pytest.mark.process("supervise.sh runs run-leaf.sh over a hanging stub where the retry prompt cannot be written")
@pytest.mark.timeout(60)
def test_5355_a_retry_prompt_that_cannot_be_written_retries_the_original_command_and_records_its_exit(tmp_path):
    ran, work, inputs, _ = run_hanging_leaf(
        tmp_path, retries=1, hangs=1, before=lambda w: (w / ".tdd" / "develop-red.retry-prompt").mkdir(parents=True))
    warned = [line for line in ran.stderr.splitlines() if "develop-red.retry-prompt" in line and "Is a directory" in line]

    assert (ran.returncode, inputs, len(warned), (work / ".tdd" / "develop-red.exit").read_text().strip()) == (
        0, ["write the failing test"] * 2, 1, "0"), ran.stderr


@pytest.mark.process("supervise.sh runs run-leaf.sh over a stub that hangs once, then takes two seconds to exit 0")
@pytest.mark.timeout(60)
def test_5505_a_retry_still_running_when_a_whole_second_clock_ticks_past_the_idle_window_is_not_killed_stuck(tmp_path):
    ran, work, inputs, _ = run_hanging_leaf(tmp_path, retries=1, hangs=1, settle=2)

    assert (ran.returncode, len(inputs), (work / ".tdd" / "develop-red.exit").read_text().strip()) == (0, 2, "0"), ran.stderr


VERDICT_RETRY_STUB = """#!/bin/sh
n=$(ls %(argvs)s | wc -l | tr -d ' ')
printf '%%s\\n' "$@" >%(argvs)s/argv-$n
if [ "$n" = 0 ]; then
  cat %(stream)s
  echo $$ >%(hung)s/hung-0
  exec sleep 60
fi
exit 0
"""


@pytest.mark.process("supervise.sh runs a run-verdict.sh-like stub that streams a tool call, then hangs once")
@pytest.mark.timeout(60)
def test_5355_a_killed_stuck_retry_of_a_command_other_than_run_leaf_keeps_its_arguments(tmp_path):
    work = tmp_path / "work"
    work.mkdir()
    subprocess.run(["git", "init", "-q"], cwd=work, check=True)
    argvs = tmp_path / "argvs"
    argvs.mkdir()
    hung = tmp_path / "hung"
    hung.mkdir()
    stream = tmp_path / "stream.jsonl"
    stream.write_text(
        '{"type":"system","subtype":"init","session_id":"s"}\n'
        '{"type":"assistant","message":{"content":[{"type":"tool_use","id":"toolu_X","name":"Bash",'
        '"input":{"command":"make test"}}]},"session_id":"s"}\n')
    verdict = tmp_path / "run-verdict.sh"
    verdict.write_text(VERDICT_RETRY_STUB % {"argvs": argvs, "stream": stream, "hung": hung})
    verdict.chmod(0o755)
    clock = tmp_path / "awake-clock"
    clock.write_text(HUNG_ONLY_CLOCK % {"hung": hung, "ticks": tmp_path / "ticks",
                                        "log": work / ".tdd" / "verdict-green.log"})
    clock.chmod(0o755)
    args = ["--step", "x", "green", "spec", "test"]

    ran = subprocess.run([str(SCRIPTS / "supervise.sh"), "verdict-green", str(verdict), *args],
                         cwd=work, capture_output=True, text=True, timeout=40,
                         env={"VERI_HOME": os.environ["VERI_HOME"], "HOME": str(tmp_path),
                              "PATH": os.path.dirname(sys.executable) + ":/usr/bin:/bin", "VERI_STUCK_RETRIES": "1",
                              "VERI_POLL": "0.05", "VERI_TIMEOUT": "1",
                              "VERI_HEARTBEAT": "600", "VERI_ISSUE": "5355", "VERI_STEP": "1",
                              "PYTHONDONTWRITEBYTECODE": "1", "VERI_AWAKE_CLOCK": str(clock)})
    attempts = [p.read_text().splitlines() for p in sorted(argvs.iterdir())]

    assert (ran.returncode, attempts, "retry-prompt" in ran.stderr) == (0, [args, args], False), ran.stderr


SILENT_RETRY_STUB = """#!/bin/sh
n=$(ls %(inputs)s | wc -l | tr -d ' ')
cat >%(inputs)s/input-$n
if [ "$n" = 0 ]; then
  echo $$ >%(hung)s/hung-0
  exec sleep 60
fi
exit 0
"""


SILENT_HUNG_ONLY_CLOCK = """#!/bin/sh
touch %(ticks)s
if [ -f %(hung)s/hung-0 ] && ps -o stat= -p "$(cat %(hung)s/hung-0)" | grep -qv '^Z' && [ -s %(inputs)s/input-0 ]; then
  printf x >>%(ticks)s
fi
printf '%%d\\n' "$(wc -c <%(ticks)s)"
"""


@pytest.mark.process("supervise.sh runs run-leaf.sh over a CLAUDE_BIN stub that hangs once with no tool call in flight")
@pytest.mark.timeout(60)
def test_5355_a_killed_stuck_retry_with_no_call_in_flight_gets_the_first_attempts_prompt_unchanged(tmp_path):
    work = tmp_path / "work"
    work.mkdir()
    subprocess.run(["git", "init", "-q"], cwd=work, check=True)
    inputs = tmp_path / "inputs"
    inputs.mkdir()
    hung = tmp_path / "hung"
    hung.mkdir()
    clock = tmp_path / "awake-clock"
    clock.write_text(SILENT_HUNG_ONLY_CLOCK % {"hung": hung, "ticks": tmp_path / "ticks", "inputs": inputs})
    clock.chmod(0o755)
    stub = tmp_path / "claude"
    stub.write_text(SILENT_RETRY_STUB % {"inputs": inputs, "hung": hung})
    stub.chmod(0o755)
    prompt = tmp_path / "prompt.txt"
    prompt.write_text("write the failing test")

    ran = subprocess.run([str(SCRIPTS / "supervise.sh"), "develop-red", str(SCRIPTS / "run-leaf.sh"), str(prompt)],
                         cwd=work, capture_output=True, text=True, timeout=40,
                         env={"VERI_HOME": os.environ["VERI_HOME"], "HOME": str(tmp_path),
                              "PATH": os.path.dirname(sys.executable) + ":/usr/bin:/bin", "VERI_STUCK_RETRIES": "1",
                              "VERI_POLL": "0.05", "VERI_TOOL_IDLE": "1", "VERI_TIMEOUT": "600",
                              "VERI_HEARTBEAT": "600", "CLAUDE_BIN": str(stub), "VERI_ISSUE": "5355", "VERI_STEP": "1",
                              "PYTHONDONTWRITEBYTECODE": "1", "VERI_AWAKE_CLOCK": str(clock)})

    assert [p.read_text() for p in sorted(inputs.iterdir())] == ["write the failing test"] * 2, ran.stderr


@pytest.mark.process("the silent-hang awake clock script run over a real exited, unreaped pid that ps reports as a zombie")
def test_6107_the_silent_hang_awake_clock_does_not_advance_when_the_hung_pid_is_an_unreaped_zombie(tmp_path):
    inputs = tmp_path / "inputs"
    inputs.mkdir()
    (inputs / "input-0").write_text("write the failing test")
    hung = tmp_path / "hung"
    hung.mkdir()
    clock = tmp_path / "awake-clock"
    clock.write_text(SILENT_HUNG_ONLY_CLOCK % {"hung": hung, "ticks": tmp_path / "ticks", "inputs": inputs})
    clock.chmod(0o755)
    exited = subprocess.Popen(["true"])
    try:
        os.waitid(os.P_PID, exited.pid, os.WEXITED | os.WNOWAIT)
        (hung / "hung-0").write_text(f"{exited.pid}\n")
        ran = subprocess.run([str(clock)], capture_output=True, text=True)
    finally:
        exited.wait()

    assert (ran.returncode, ran.stdout) == (0, "0\n"), ran.stderr


@pytest.mark.process("the hanging-stub awake clock script run over a real exited, unreaped pid that ps reports as a zombie")
def test_6107_the_hung_only_awake_clock_does_not_advance_when_the_hung_pid_is_an_unreaped_zombie(tmp_path):
    log = tmp_path / "develop-red.log"
    log.write_text('{"type":"tool_use"}\n')
    hung = tmp_path / "hung"
    hung.mkdir()
    clock = tmp_path / "awake-clock"
    clock.write_text(HUNG_ONLY_CLOCK % {"hung": hung, "ticks": tmp_path / "ticks", "log": log})
    clock.chmod(0o755)
    exited = subprocess.Popen(["true"])
    try:
        os.waitid(os.P_PID, exited.pid, os.WEXITED | os.WNOWAIT)
        (hung / "hung-0").write_text(f"{exited.pid}\n")
        ran = subprocess.run([str(clock)], capture_output=True, text=True)
    finally:
        exited.wait()

    assert (ran.returncode, ran.stdout) == (0, "0\n"), ran.stderr


@pytest.mark.process("supervise.sh runs run-leaf.sh over a CLAUDE_BIN stub that records its input and exits")
@pytest.mark.timeout(60)
def test_5355_a_run_leaf_first_attempt_gets_its_prompt_files_input_unchanged(tmp_path):
    work = tmp_path / "work"
    work.mkdir()
    subprocess.run(["git", "init", "-q"], cwd=work, check=True)
    inputs = tmp_path / "inputs"
    inputs.mkdir()
    stub = tmp_path / "claude"
    stub.write_text(f"#!/bin/sh\ncat >{inputs}/input-0\n")
    stub.chmod(0o755)
    prompt = tmp_path / "prompt.txt"
    prompt.write_text("write the failing test")

    ran = subprocess.run([str(SCRIPTS / "supervise.sh"), "develop-red", str(SCRIPTS / "run-leaf.sh"), str(prompt)],
                         cwd=work, capture_output=True, text=True, timeout=40,
                         env={"VERI_HOME": os.environ["VERI_HOME"], "HOME": str(tmp_path),
                              "PATH": os.path.dirname(sys.executable) + ":/usr/bin:/bin", "VERI_STUCK_RETRIES": "1",
                              "VERI_POLL": "0.05", "VERI_TIMEOUT": "600", "VERI_HEARTBEAT": "600",
                              "CLAUDE_BIN": str(stub), "VERI_ISSUE": "5355", "VERI_STEP": "1",
                              "PYTHONDONTWRITEBYTECODE": "1"})

    assert [p.read_text() for p in sorted(inputs.iterdir())] == ["write the failing test"], ran.stderr


@pytest.fixture
def supervise():
    return importlib.import_module("veri.supervise")


def test_cli_refuses_a_run_leaf_launch_whose_prompt_file_is_empty_exiting_2_writing_a_launch_refused_event_naming_the_leaf_and_no_launch_event_2928(
        monkeypatch, tmp_path, supervise, run_cli, events):
    clean_env(monkeypatch)
    (tmp_path / ".tdd").mkdir()
    (tmp_path / ".tdd" / "revise-pin-1.prompt").write_text("")
    started = spy_leaf_start(monkeypatch, tmp_path, supervise)

    code, out, err = run_cli(supervise, ["revise-pin-1", "run-leaf.sh", ".tdd/revise-pin-1.prompt"], cwd=tmp_path,
                             env={"VERI_ISSUE": "2928", "VERI_STEP": "1"})

    assert (code, out) == (2, ""), err
    assert bool(started) is False, err
    records = events.records(tmp_path)
    assert [r["event"] for r in records] == ["launch-refused"], records
    assert records[0]["name"] == "revise-pin-1", records


def test_cli_refuses_a_run_leaf_launch_whose_prompt_file_does_not_exist_exiting_2_writing_a_launch_refused_event_naming_the_leaf_and_no_launch_event_2928(
        monkeypatch, tmp_path, supervise, run_cli, events):
    clean_env(monkeypatch)
    (tmp_path / ".tdd").mkdir()
    started = spy_leaf_start(monkeypatch, tmp_path, supervise)

    code, out, err = run_cli(supervise, ["revise-pin-1", "run-leaf.sh", ".tdd/revise-pin-1.prompt"], cwd=tmp_path,
                             env={"VERI_ISSUE": "2928", "VERI_STEP": "1"})

    assert (code, out) == (2, ""), err
    assert bool(started) is False, err
    records = events.records(tmp_path)
    assert [r["event"] for r in records] == ["launch-refused"], records
    assert records[0]["name"] == "revise-pin-1", records


def test_cli_refuses_a_run_leaf_launch_by_path_whose_prompt_file_is_empty_exiting_2_writing_a_launch_refused_event_naming_the_leaf_and_no_launch_event_2928(
        monkeypatch, tmp_path, supervise, run_cli, events):
    clean_env(monkeypatch)
    (tmp_path / ".tdd").mkdir()
    (tmp_path / ".tdd" / "revise-pin-1.prompt").write_text("")
    started = spy_leaf_start(monkeypatch, tmp_path, supervise)

    code, out, err = run_cli(supervise, ["revise-pin-1", str(tmp_path / "scripts" / "run-leaf.sh"), ".tdd/revise-pin-1.prompt"],
                             cwd=tmp_path, env={"VERI_ISSUE": "2928", "VERI_STEP": "1"})

    assert (code, out) == (2, ""), err
    assert bool(started) is False, err
    records = events.records(tmp_path)
    assert [r["event"] for r in records] == ["launch-refused"], records
    assert records[0]["name"] == "revise-pin-1", records


def test_cli_refuses_a_run_leaf_launch_by_path_whose_prompt_file_does_not_exist_exiting_2_writing_a_launch_refused_event_naming_the_leaf_and_no_launch_event_2928(
        monkeypatch, tmp_path, supervise, run_cli, events):
    clean_env(monkeypatch)
    (tmp_path / ".tdd").mkdir()
    started = spy_leaf_start(monkeypatch, tmp_path, supervise)

    code, out, err = run_cli(supervise, ["revise-pin-1", str(tmp_path / "scripts" / "run-leaf.sh"), ".tdd/revise-pin-1.prompt"],
                             cwd=tmp_path, env={"VERI_ISSUE": "2928", "VERI_STEP": "1"})

    assert (code, out) == (2, ""), err
    assert bool(started) is False, err
    records = events.records(tmp_path)
    assert [r["event"] for r in records] == ["launch-refused"], records
    assert records[0]["name"] == "revise-pin-1", records


def test_cli_refuses_a_run_leaf_launch_with_no_prompt_argument_exiting_2_naming_the_missing_prompt_argument_not_a_traceback_2928(
        monkeypatch, tmp_path, supervise, run_cli, events):
    clean_env(monkeypatch)
    (tmp_path / ".tdd").mkdir()
    started = spy_leaf_start(monkeypatch, tmp_path, supervise)

    code, out, err = run_cli(supervise, ["revise-pin-1", "run-leaf.sh"], cwd=tmp_path,
                             env={"VERI_ISSUE": "2928", "VERI_STEP": "1"})

    assert (code, out) == (2, ""), err
    assert "prompt" in err and "Traceback" not in err, err
    assert bool(started) is False, err


def test_cli_launches_a_leaf_whose_command_is_not_run_leaf_sh_with_an_empty_existing_file_as_its_first_argument_writing_a_launch_event_and_no_launch_refused_event_2928(
        monkeypatch, tmp_path, supervise, run_cli, events):
    clean_env(monkeypatch)
    (tmp_path / ".tdd").mkdir()
    (tmp_path / "empty.txt").write_text("")
    stub = tmp_path / "claude"
    started = spy_leaf_start(monkeypatch, tmp_path, supervise)

    code, out, err = run_cli(supervise, ["develop-red", str(stub), "empty.txt"], cwd=tmp_path,
                             env={"VERI_ISSUE": "2928", "VERI_STEP": "1"})

    assert code == 0, err
    assert bool(started) is True, err
    names = [r["event"] for r in events.records(tmp_path)]
    assert "launch" in names and "launch-refused" not in names, names
