"""In-process cases for veri/supervise.py, the module supervise.sh is a shim over."""
import importlib
import os
import pathlib
import signal
import subprocess

import pytest
from veri import leaf_watch

import process_fakes

SCRIPTS = pathlib.Path(__file__).resolve().parents[3]
USAGE = b"usage: supervise.sh <name> <cmd> [args...]\n"


@pytest.fixture
def supervise():
    return importlib.import_module("veri.supervise")


def test_cli_refuses_no_argument_an_empty_name_and_a_name_alone_through_run_cli_with_exit_2_its_usage_line_nothing_on_stdout_and_no_tdd(
        monkeypatch, tmp_path, supervise, run_cli, fake_processes):
    monkeypatch.chdir(tmp_path)
    calls = fake_processes()
    usage = USAGE.decode()

    answers = [(argv, run_cli(supervise, argv, cwd=tmp_path)) for argv in ([], [""], ["develop-red"])]

    assert answers == [
        ([], (2, "", usage)),
        ([""], (2, "", usage)),
        (["develop-red"], (2, "", "supervise: missing <cmd>\n" + usage)),
    ]
    assert calls == []
    assert sorted(os.listdir(tmp_path)) == []


SET_BY_CLEAN_ENV = set()


REAL_WORK_TREE_HASH = importlib.import_module("frozen_record").work_tree_hash


@pytest.fixture(autouse=True)
def work_tree_hashes_to_tree(monkeypatch):
    """A directory that is no git repository hashes to "tree"; a repository, as it really does."""
    for name in ("frozen_record", "tests_frozen_check_earlier"):
        monkeypatch.setattr(importlib.import_module(name), "work_tree_hash",
                            lambda: REAL_WORK_TREE_HASH() if os.path.isdir(".git") else "tree")


def clean_env(monkeypatch, **env):
    """No VERI_* variable but the ones given."""
    for key in list(os.environ):
        if key in SET_BY_CLEAN_ENV:
            monkeypatch.delenv(key)
    for key, value in env.items():
        monkeypatch.setenv(key, value)
        SET_BY_CLEAN_ENV.add(key)


def test_cli_refuses_a_kill_poll_that_is_not_a_number_through_run_cli_with_exit_2_one_stderr_line_naming_it_and_its_value_starting_nothing(
        monkeypatch, tmp_path, supervise, run_cli, fake_processes):
    monkeypatch.chdir(tmp_path)
    calls = fake_processes()
    clean_env(monkeypatch, VERI_TIMEOUT="900")

    answers = [run_cli(supervise, ["develop-red", "true"], env={"VERI_KILL_POLL": value}, cwd=tmp_path)
               for value in ("fast", "1e3")]

    assert answers == [
        (2, "", "supervise: VERI_KILL_POLL must be a non-negative number: fast\n"),
        (2, "", "supervise: VERI_KILL_POLL must be a non-negative number: 1e3\n"),
    ]
    assert calls == []
    assert sorted(os.listdir(tmp_path)) == []


def test_header_names_the_watchdogs_clock_source_and_why_it_pauses_while_the_machine_is_suspended_for_macos_and_linux_472():
    import re
    header = []
    for line in (SCRIPTS / "supervise.sh").read_text().splitlines()[1:]:
        if not line.startswith("#"):
            break
        header.append(re.sub(r"^# ?", "", line))
    text = " ".join(header)
    claims = {
        "clock-source": r"monotonic",
        "macos": r"macOS.{0,200}(suspend|sleep)|(suspend|sleep).{0,200}macOS",
        "linux": r"Linux.{0,200}(suspend|sleep)|(suspend|sleep).{0,200}Linux",
        "pauses-in-suspend": r"(not advance|stop[a-z]* advancing|pause[a-z]*|stand[a-z]* still|stop[a-z]*).{0,160}(suspend|asleep|sleep)",
    }
    assert [name for name, pattern in claims.items() if not re.search(pattern, text)] == []


def test_cli_refuses_a_develop_green_launch_on_a_step_whose_red_launch_has_no_pass_verdict_after_it_reading_past_an_invalid_utf_8_byte_in_the_events_log(
        monkeypatch, tmp_path, supervise, run_cli, fake_processes):
    monkeypatch.chdir(tmp_path)
    (tmp_path / ".tdd").mkdir()
    fake_processes()
    monkeypatch.setattr(importlib.import_module("process_tree"), "captured", lambda *args: subprocess.CompletedProcess(list(args), 128, "", ""))
    clean_env(monkeypatch, VERI_TIMEOUT="900", VERI_STEP="1")
    log = tmp_path / ".tdd" / "events.jsonl"
    launch = b'{"event": "launch", "phase": "red", "step": 1}\n'
    verdict = b'{"event": "verdict", "phase": "red", "step": 1, "verdict": "PASS"}\n'

    log.write_bytes(b'{"note": "bad \xff byte"}\n' + launch)
    code, _, err = run_cli(supervise, ["develop-green", "true"], cwd=tmp_path)
    assert (code, err) == (2, "supervise: refusing to launch develop-green: step 1 has no verify-red PASS after its latest red leaf\n")

    log.write_bytes(b'{"note": "bad \xff byte"}\n' + launch + verdict)
    _, _, err = run_cli(supervise, ["develop-green", "true"], cwd=tmp_path)
    assert "has no verify-red PASS" not in err


def ps_answering(monkeypatch, supervise, rows):
    def captured(*args):
        assert args[0] == "ps", args
        return subprocess.CompletedProcess(list(args), 0, "".join(f"{row}\n" for row in rows), "")
    monkeypatch.setattr(importlib.import_module("process_tree"), "captured", captured)


def leaf_launched(monkeypatch, fake_processes, table, on_launch=lambda: None):
    """Installs `table` on fake_processes with the leaf's launch (`sh -c ...`) answered as a child that never ends by
    itself, its `wait` returning 0; `on_launch()` runs as the leaf starts."""
    def launch(line, **_):
        on_launch()
        return process_fakes.HANGS

    monkeypatch.setattr(process_fakes.FakePopen, "wait", lambda self, timeout=None: 0)
    return fake_processes.answers({**table, "sh -c": launch}, default=(0, "", ""))


def watched_leaf_under_tool_idle(monkeypatch, tmp_path, supervise, run_cli, fake_processes, rows_at):
    """Runs `supervise.sh develop-green` over a leaf that ends 2000 s in, 30 s per poll, under VERI_TOOL_IDLE=600, `ps`
    answering `rows_at(clock)` for the CPU read; the leaf's tree is pid 4242. Returns (exit code, stderr)."""
    monkeypatch.chdir(tmp_path)
    (tmp_path / ".tdd").mkdir()
    clock = {"t": 1000}
    leaf_launched(monkeypatch, fake_processes, {
        "ps -A -o pid=,ppid=,time=,comm=": lambda line, **_: (0, "".join(f"{row}\n" for row in rows_at(clock["t"])), ""),
    })
    clean_env(monkeypatch, VERI_TIMEOUT="100000", VERI_HEARTBEAT="100000", VERI_TOOL_IDLE="600")
    rcfile = tmp_path / ".tdd" / "develop-green.rc"

    def pause(_poll):
        clock["t"] += 30
        if clock["t"] >= 3000:
            rcfile.write_text("0\n")

    monkeypatch.setattr(supervise, "answered", lambda *_args: None)
    monkeypatch.setattr(supervise, "now", lambda: str(clock["t"]))
    monkeypatch.setattr(leaf_watch, "now", lambda: str(clock["t"]))
    monkeypatch.setattr(supervise, "awake_seconds", lambda: clock["t"])
    monkeypatch.setattr(leaf_watch, "awake_seconds", lambda: clock["t"])
    monkeypatch.setattr(supervise, "pause", pause)
    monkeypatch.setattr(leaf_watch, "pause", pause)
    monkeypatch.setattr(os, "killpg", lambda *_: None)
    monkeypatch.setattr(os, "kill", lambda *_: None)
    monkeypatch.setattr(supervise.time, "sleep", lambda _s: None)
    code, _, err = run_cli(supervise, ["develop-green", "true"], cwd=tmp_path)
    return code, err


def test_a_leaf_whose_descendants_gain_cpu_only_in_claude_itself_or_outside_its_tree_is_killed_stuck_for_no_descendant_cpu_2566(
        monkeypatch, tmp_path, supervise, run_cli, fake_processes):
    def rows_at(t):
        return ["    1     0   9:59:59.00 /sbin/launchd",
                " 4242     1   0:00.10 /bin/sh",
                f" 4243  4242  {t}:00.00 /Users/someone/.local/bin/claude",
                " 4244  4243   0:01.50 /bin/bash",
                " 4245  4244   0:00.40 sleep",
                f" 5000     1  {t}:00.00 node"]

    code, err = watched_leaf_under_tool_idle(monkeypatch, tmp_path, supervise, run_cli, fake_processes, rows_at)

    assert code == 2
    assert "no descendant CPU for 600s (VERI_TOOL_IDLE window 600s)" in err, err


def test_a_leaf_whose_descendants_gain_cpu_read_as_ps_d_hh_mm_ss_mm_ss_and_hh_mm_ss_is_not_killed_stuck_2566(
        monkeypatch, tmp_path, supervise, run_cli, fake_processes):
    def rows_at(t):
        return [" 4242     1   0:00.00 /bin/sh",
                f" 4244  4242   {max(t, 2320)}-02:03:04 /bin/bash",
                f" 4245  4244   {min(max(t, 1660), 2320)}:00:00 make",
                f" 4246  4244   {min(t, 1660)}:30.50 python3"]

    code, err = watched_leaf_under_tool_idle(monkeypatch, tmp_path, supervise, run_cli, fake_processes, rows_at)

    assert (code, "killed-stuck" in err) == (0, False), err


def test_a_ps_row_of_fewer_than_four_fields_is_skipped_and_the_idle_leaf_is_still_killed_stuck_2566(
        monkeypatch, tmp_path, supervise, run_cli, fake_processes):
    def rows_at(_t):
        return [" 4242     1   0:00.00 /bin/sh",
                " 4244  4242   0:01.50 /bin/bash",
                " 4245  4244   0:00.40",
                ""]

    code, err = watched_leaf_under_tool_idle(monkeypatch, tmp_path, supervise, run_cli, fake_processes, rows_at)

    assert code == 2
    assert "no descendant CPU" in err and "Traceback" not in err, err


def test_tree_cpu_seconds_skips_a_ps_row_of_fewer_than_four_fields_and_still_counts_the_other_descendants_6130(
        monkeypatch, supervise):
    ps_answering(monkeypatch, supervise, [" 100     1   0:00.00 claude",
                                          " 200   100   0:01.00 sh",
                                          " 300   100   0:09.00",
                                          "",
                                          " 400   200   5:00.00 node"])

    assert supervise.tree_cpu_seconds(100) == 301.0


def test_tree_cpu_seconds_leaves_out_a_descendant_claudes_own_cpu_and_counts_its_childrens_6130(
        monkeypatch, supervise):
    ps_answering(monkeypatch, supervise, [" 100     1   0:00.00 sh",
                                          " 200   100   5:00.00 /Users/someone/.local/bin/claude",
                                          " 300   200   0:01.00 node"])

    assert supervise.tree_cpu_seconds(100) == 1.0


def test_tree_cpu_seconds_leaves_out_the_roots_own_cpu_when_the_root_is_not_a_claude_6130(monkeypatch, supervise):
    ps_answering(monkeypatch, supervise, [" 100     1   5:00.00 node",
                                          " 200   100   0:01.00 sh"])

    assert supervise.tree_cpu_seconds(100) == 1.0


def test_tree_cpu_seconds_gives_none_for_a_root_with_no_descendant_6130(monkeypatch, supervise):
    ps_answering(monkeypatch, supervise, [" 100     1   5:00.00 sh",
                                          " 200     1   0:01.00 node"])

    assert supervise.tree_cpu_seconds(100) is None


def test_tree_cpu_seconds_counts_a_descendant_ps_lists_before_its_parent_and_the_processes_under_it_6130(
        monkeypatch, supervise):
    reproduction = [" 90 200 00:05:00 node",
                    " 100 1 00:00:01 claude",
                    " 200 100 00:00:01 sh"]
    answers = []
    for rows in (reproduction, [" 80 90 00:01:00 esbuild", *reproduction]):
        ps_answering(monkeypatch, supervise, rows)
        answers.append(supervise.tree_cpu_seconds(100))

    assert answers == [301.0, 361.0]


def test_now_with_veri_wall_clock_set_runs_that_command_split_on_spaces_and_returns_its_stdout_through_bin_sh_when_it_is_not_executable_4129(
        monkeypatch, tmp_path, supervise, run_cli, fake_processes):
    import errno
    monkeypatch.chdir(tmp_path)
    (tmp_path / ".tdd").mkdir()
    fake = leaf_launched(monkeypatch, fake_processes, {
        "plain --at": OSError(errno.ENOEXEC, "Exec format error"),
        "sh plain --at": [(0, "1000\n", "")] + [(0, "1500\n", "")] * 20,
        "awake": [(0, "0\n", "")] * 2 + [(0, "500\n", "")] * 20,
    })
    clean_env(monkeypatch, VERI_TIMEOUT="100000", VERI_HEARTBEAT="100", VERI_TOOL_IDLE="100000", VERI_STUCK_RETRIES="0",
              VERI_WALL_CLOCK="plain --at", VERI_AWAKE_CLOCK="awake")

    monkeypatch.setattr(supervise, "answered", lambda *_args: None)
    monkeypatch.setattr(os, "killpg", lambda *_: None)
    monkeypatch.setattr(os, "kill", lambda *_: None)
    monkeypatch.setattr(supervise.time, "sleep", lambda _s: None)
    code, _, err = run_cli(supervise, ["develop-green", "true"], cwd=tmp_path)

    assert code == 2
    assert "no heartbeat for 500s (window 100s)" in err, err
    assert "plain --at" in fake.calls and "sh plain --at" in fake.calls


def test_now_with_veri_wall_clock_unset_or_empty_returns_int_time_time_as_text_4129(monkeypatch, supervise, fake_processes):
    import time
    fake_processes.answers({"date": (0, "5\n", "")})
    monkeypatch.setattr(time, "time", lambda: 1700000000.9)

    monkeypatch.delenv("VERI_WALL_CLOCK", raising=False)
    unset = supervise.now()
    monkeypatch.setenv("VERI_WALL_CLOCK", "")
    empty = supervise.now()

    assert (unset, empty) == ("1700000000", "1700000000")


def test_6584_every_trailing_newline_is_stripped_from_a_clock_seam_commands_stdout(monkeypatch, supervise, fake_processes):
    fake_processes.answers({"wall": (0, "1500\n\n\n", "")})
    monkeypatch.setenv("VERI_WALL_CLOCK", "wall")

    assert supervise.now() == "1500"


def test_a_red_leafs_edit_to_the_pytest_leg_is_restored_with_a_production_file_restored_event_like_a_veri_module_in_veris_own_tree_4262(
        monkeypatch, tmp_path, supervise, run_cli, fake_processes):
    monkeypatch.chdir(tmp_path)
    (tmp_path / ".tdd").mkdir()
    (tmp_path / "skills/tdd/scripts/tests/py").mkdir(parents=True)
    leg, module = "skills/tdd/scripts/tests/leg/pytest_leg.py", "skills/tdd/scripts/veri/full_run_lock.py"
    for path in (leg, module):
        (tmp_path / path).parent.mkdir(parents=True, exist_ok=True)
        (tmp_path / path).write_bytes(b"before\n")

    def edit_and_finish():
        for path in (leg, module):
            (tmp_path / path).write_bytes(b"the red leaf's edit\n")
        (tmp_path / ".tdd" / "develop-red.rc").write_text("0\n")

    leaf_launched(monkeypatch, fake_processes, {"git ls-files -m -z": (0, f"{leg}\0{module}\0", "")}, edit_and_finish)
    events = []
    monkeypatch.setattr(supervise, "mark", lambda role, env, *fields: events.append(fields))
    monkeypatch.setattr(supervise, "answered", lambda *_args: None)
    monkeypatch.setattr(supervise, "drop_records", lambda *_args: None)
    monkeypatch.setattr(os, "killpg", lambda *_: None)
    monkeypatch.setattr(os, "kill", lambda *_: None)
    monkeypatch.setattr(supervise.time, "sleep", lambda _s: None)

    run_cli(supervise, ["develop-red", "true"], cwd=tmp_path)

    assert [(tmp_path / path).read_bytes() for path in (leg, module)] == [b"before\n", b"before\n"]
    assert [e for e in events if e[0] == "production-file-restored"] == [
        ("production-file-restored", "name=develop-red", f"file={leg}"),
        ("production-file-restored", "name=develop-red", f"file={module}")]


def marker_outcome(monkeypatch, tmp_path, supervise, run_cli, fake_processes, marker_text, on_kill=lambda: None,
                   started=None, rewrite=False, log_text=None):
    """`supervise.sh develop-red` under a 600 s hard timeout, 30 s per poll, over a leaf that writes `marker_text` (none
    when None) to its lock-wait marker at launch and finishes 630 s in, so only a lock wait read as live lets it finish:
    (exit code, stderr's last line). Pid 4343 answers `kill 0` (after `on_kill` runs) and its start time reads as
    `started`, or cannot be read when `started` is None. With `rewrite`, the marker's second read is followed by
    another marker naming pid 0 renamed over it."""
    monkeypatch.chdir(tmp_path)
    (tmp_path / ".tdd").mkdir()
    clean_env(monkeypatch, VERI_TIMEOUT="600", VERI_HEARTBEAT="100000", VERI_TOOL_IDLE="100000",
              VERI_STUCK_RETRIES="0")
    marker = tmp_path / "wait"
    clock = {"t": 1000}

    def launched():
        if marker_text is not None:
            marker.write_text(marker_text)
        if log_text is not None:
            (tmp_path / ".tdd" / "develop-red.log").write_text(log_text)

    leaf_launched(monkeypatch, fake_processes, {}, launched)

    def pause(_poll):
        clock["t"] += 30
        if clock["t"] >= 1630:
            (tmp_path / ".tdd" / "develop-red.rc").write_text("0\n")

    def kill(pid, sig):
        if sig == 0 and pid == 4343:
            on_kill()
        elif sig == 0:
            raise ProcessLookupError(pid)

    real_open, opened = open, []

    def open_then_rewrite(file, *args, **kwargs):
        handle = real_open(file, *args, **kwargs)
        opened.append(str(file)) if str(file) == str(marker) else None
        if rewrite and opened == [str(marker)] * 2:
            (tmp_path / "next").write_text("0\n")
            os.replace(tmp_path / "next", marker)
        return handle

    pid_file = importlib.import_module("veri.pid_file")
    monkeypatch.setattr(supervise, "answered", lambda *_args: None)
    monkeypatch.setattr(supervise, "now", lambda: str(clock["t"]))
    monkeypatch.setattr(leaf_watch, "now", lambda: str(clock["t"]))
    monkeypatch.setattr(supervise, "awake_seconds", lambda: clock["t"])
    monkeypatch.setattr(leaf_watch, "awake_seconds", lambda: clock["t"])
    monkeypatch.setattr(supervise, "pause", pause)
    monkeypatch.setattr(leaf_watch, "pause", pause)
    monkeypatch.setattr(supervise.time, "sleep", lambda _s: None)
    monkeypatch.setattr(supervise, "open", open_then_rewrite, raising=False)
    monkeypatch.setattr(leaf_watch, "open", open_then_rewrite, raising=False)
    monkeypatch.setattr(os, "kill", kill)
    monkeypatch.setattr(os, "killpg", lambda *_: None)
    monkeypatch.setattr(pid_file, "ps_field", lambda field, pid: started if (field, int(pid)) == ("lstart", 4343) else None)
    monkeypatch.setattr(pid_file, "caller_start", lambda pid: started if int(pid) == 4343 else None)
    code, _, err = run_cli(supervise, ["develop-red", "true"], env={"PYTEST_LEG_LOCK_WAIT_MARKER": str(marker)},
                           cwd=tmp_path)
    return code, err.splitlines()[-1]


HARD_TIMEOUT = (2, "supervise[develop-red]: killed-stuck — hard timeout 600s exceeded")


def test_the_exit_events_secs_leaves_out_the_time_the_leaf_waited_for_the_full_run_lock_6536(
        monkeypatch, tmp_path, supervise, run_cli, fake_processes):
    marked = []
    monkeypatch.setattr(supervise, "mark", lambda role, env, *fields: marked.append(fields))

    marker_outcome(monkeypatch, tmp_path, supervise, run_cli, fake_processes, "4343\nMon Nov 16 10:00:00 2026\n",
                   started="Mon Nov 16 10:00:00 2026")

    assert [field for fields in marked if fields[0] == "exit" for field in fields if field.startswith("secs=")] == [
        "secs=30"]


def test_a_lock_wait_marker_its_waiter_removes_after_the_read_reads_as_not_waiting_never_raising_4415(
        monkeypatch, tmp_path, supervise, run_cli, fake_processes):
    marker = tmp_path / "wait"

    assert marker_outcome(monkeypatch, tmp_path, supervise, run_cli, fake_processes, "4343\nMon Nov 16 10:00:00 2026\n",
                          on_kill=lambda: marker.unlink(missing_ok=True)) == HARD_TIMEOUT


def test_a_lock_wait_marker_rewritten_after_the_read_is_judged_by_the_pid_that_was_read_4415(
        monkeypatch, tmp_path, supervise, run_cli, fake_processes):
    assert marker_outcome(monkeypatch, tmp_path, supervise, run_cli, fake_processes, "4343\nMon Nov 16 10:00:00 2026\n",
                          started="Mon Nov 16 10:00:00 2026", rewrite=True) == (0, "supervise[develop-red]: success")


def test_a_developer_leaf_killed_at_the_hard_timeout_is_retried_under_the_original_limit_in_clock_and_environment_6244(
        monkeypatch, tmp_path, supervise, run_cli, fake_processes):
    monkeypatch.chdir(tmp_path)
    (tmp_path / ".tdd").mkdir()
    clean_env(monkeypatch, VERI_TIMEOUT="600", VERI_HEARTBEAT="100000", VERI_TOOL_IDLE="100000",
              VERI_STUCK_RETRIES="1")
    clock, limits, lived = {"t": 1000}, [], []

    def launch(line, env=None, **_):
        limits.append((env["VERI_TIMEOUT"], clock["t"]))
        return process_fakes.HANGS

    def killpg(_pid, sig):
        if sig == signal.SIGTERM:
            lived.append(clock["t"] - limits[-1][1])

    def pause(_poll):
        clock["t"] += 30

    monkeypatch.setattr(process_fakes.FakePopen, "wait", lambda self, timeout=None: 0)
    fake_processes.answers({"sh -c": launch}, default=(0, "", ""))
    monkeypatch.setattr(supervise, "answered", lambda *_args: None)
    monkeypatch.setattr(supervise, "now", lambda: str(clock["t"]))
    monkeypatch.setattr(leaf_watch, "now", lambda: str(clock["t"]))
    monkeypatch.setattr(supervise, "awake_seconds", lambda: clock["t"])
    monkeypatch.setattr(leaf_watch, "awake_seconds", lambda: clock["t"])
    monkeypatch.setattr(supervise, "pause", pause)
    monkeypatch.setattr(leaf_watch, "pause", pause)
    monkeypatch.setattr(supervise.time, "sleep", lambda _s: None)
    monkeypatch.setattr(os, "kill", lambda *_: None)
    monkeypatch.setattr(os, "killpg", killpg)

    code, _, _ = run_cli(supervise, ["develop-red", "true"], cwd=tmp_path)

    assert (code, [limit for limit, _ in limits], lived) == (2, ["600", "600"], [600, 600])


@pytest.mark.parametrize("name", ["verdict-final", "verify-final"])
def test_a_verifier_killed_at_the_hard_timeout_is_retried_under_twice_the_original_limit_and_never_four_times_in_clock_and_environment_6244(
        monkeypatch, tmp_path, supervise, run_cli, fake_processes, name):
    monkeypatch.chdir(tmp_path)
    (tmp_path / ".tdd").mkdir()
    clean_env(monkeypatch, VERI_TIMEOUT="600", VERI_HEARTBEAT="100000", VERI_TOOL_IDLE="100000",
              VERI_STUCK_RETRIES="2")
    clock, limits, lived = {"t": 1000}, [], []

    def launch(line, env=None, **_):
        limits.append((env["VERI_TIMEOUT"], clock["t"]))
        return process_fakes.HANGS

    def killpg(_pid, sig):
        if sig == signal.SIGTERM:
            lived.append(clock["t"] - limits[-1][1])

    def pause(_poll):
        clock["t"] += 30

    monkeypatch.setattr(process_fakes.FakePopen, "wait", lambda self, timeout=None: 0)
    fake_processes.answers({"sh -c": launch}, default=(0, "", ""))
    monkeypatch.setattr(supervise, "answered", lambda *_args: None)
    monkeypatch.setattr(supervise, "now", lambda: str(clock["t"]))
    monkeypatch.setattr(leaf_watch, "now", lambda: str(clock["t"]))
    monkeypatch.setattr(supervise, "awake_seconds", lambda: clock["t"])
    monkeypatch.setattr(leaf_watch, "awake_seconds", lambda: clock["t"])
    monkeypatch.setattr(supervise, "pause", pause)
    monkeypatch.setattr(leaf_watch, "pause", pause)
    monkeypatch.setattr(supervise.time, "sleep", lambda _s: None)
    monkeypatch.setattr(os, "kill", lambda *_: None)
    monkeypatch.setattr(os, "killpg", killpg)

    code, _, _ = run_cli(supervise, [name, "true"], cwd=tmp_path)

    assert (code, [limit for limit, _ in limits], lived) == (2, ["600", "1200", "1200"], [600, 1200, 1200])


@pytest.mark.parametrize(("name", "outer", "deadlines"), [
    ("develop-red", None, ["1600", "2200"]),
    ("develop-red", "9999", ["1600", "2200"]),
    ("develop-red", "", ["1600", "2200"]),
    ("develop-red", "soon", ["1600", "2200"]),
    ("verify-final", None, ["1600", "2800"]),
], ids=["unset", "later", "empty", "soon", "verifier-unset"])
def test_each_attempts_leaf_gets_in_veri_leaf_deadline_the_awake_second_its_own_hard_timeout_ends_it_6584(
        monkeypatch, tmp_path, supervise, run_cli, fake_processes, name, outer, deadlines):
    monkeypatch.chdir(tmp_path)
    (tmp_path / ".tdd").mkdir()
    clean_env(monkeypatch, VERI_TIMEOUT="600", VERI_HEARTBEAT="100000", VERI_TOOL_IDLE="100000",
              VERI_STUCK_RETRIES="1")
    monkeypatch.delenv("VERI_LEAF_DEADLINE", raising=False)
    if outer is not None:
        monkeypatch.setenv("VERI_LEAF_DEADLINE", outer)
    clock, given = {"t": 1000}, []

    def launch(line, env=None, **_):
        given.append(env.get("VERI_LEAF_DEADLINE"))
        return process_fakes.HANGS

    def pause(_poll):
        clock["t"] += 30

    monkeypatch.setattr(process_fakes.FakePopen, "wait", lambda self, timeout=None: 0)
    fake_processes.answers({"sh -c": launch}, default=(0, "", ""))
    monkeypatch.setattr(supervise, "answered", lambda *_args: None)
    monkeypatch.setattr(supervise, "now", lambda: str(clock["t"]))
    monkeypatch.setattr(leaf_watch, "now", lambda: str(clock["t"]))
    monkeypatch.setattr(supervise, "awake_seconds", lambda: clock["t"])
    monkeypatch.setattr(leaf_watch, "awake_seconds", lambda: clock["t"])
    monkeypatch.setattr(supervise, "pause", pause)
    monkeypatch.setattr(leaf_watch, "pause", pause)
    monkeypatch.setattr(supervise.time, "sleep", lambda _s: None)
    monkeypatch.setattr(os, "kill", lambda *_: None)
    monkeypatch.setattr(os, "killpg", lambda *_: None)

    code, _, _ = run_cli(supervise, [name, "true"], cwd=tmp_path)

    assert (code, given) == (2, deadlines)


@pytest.mark.parametrize(("outer", "deadlines"), [
    ("1300", ["1300", "1300"]),
    ("1900", ["1600", "1900"]),
], ids=["earlier-than-both", "between"])
def test_each_attempts_leaf_gets_the_supervisors_own_earlier_veri_leaf_deadline_6584(
        monkeypatch, tmp_path, supervise, run_cli, fake_processes, outer, deadlines):
    monkeypatch.chdir(tmp_path)
    (tmp_path / ".tdd").mkdir()
    clean_env(monkeypatch, VERI_TIMEOUT="600", VERI_HEARTBEAT="100000", VERI_TOOL_IDLE="100000",
              VERI_STUCK_RETRIES="1")
    monkeypatch.setenv("VERI_LEAF_DEADLINE", outer)
    clock, given = {"t": 1000}, []

    def launch(line, env=None, **_):
        given.append(env.get("VERI_LEAF_DEADLINE"))
        return process_fakes.HANGS

    def pause(_poll):
        clock["t"] += 30

    monkeypatch.setattr(process_fakes.FakePopen, "wait", lambda self, timeout=None: 0)
    fake_processes.answers({"sh -c": launch}, default=(0, "", ""))
    monkeypatch.setattr(supervise, "answered", lambda *_args: None)
    monkeypatch.setattr(supervise, "now", lambda: str(clock["t"]))
    monkeypatch.setattr(leaf_watch, "now", lambda: str(clock["t"]))
    monkeypatch.setattr(supervise, "awake_seconds", lambda: clock["t"])
    monkeypatch.setattr(leaf_watch, "awake_seconds", lambda: clock["t"])
    monkeypatch.setattr(supervise, "pause", pause)
    monkeypatch.setattr(leaf_watch, "pause", pause)
    monkeypatch.setattr(supervise.time, "sleep", lambda _s: None)
    monkeypatch.setattr(os, "kill", lambda *_: None)
    monkeypatch.setattr(os, "killpg", lambda *_: None)

    code, _, _ = run_cli(supervise, ["develop-red", "true"], cwd=tmp_path)

    assert (code, given) == (2, deadlines)


def test_a_supervisors_own_veri_leaf_deadline_of_zero_is_the_earlier_time_each_attempts_leaf_gets_6584(
        monkeypatch, tmp_path, supervise, run_cli, fake_processes):
    monkeypatch.chdir(tmp_path)
    (tmp_path / ".tdd").mkdir()
    clean_env(monkeypatch, VERI_TIMEOUT="600", VERI_HEARTBEAT="100000", VERI_TOOL_IDLE="100000",
              VERI_STUCK_RETRIES="1")
    monkeypatch.setenv("VERI_LEAF_DEADLINE", "0")
    clock, given = {"t": 1000}, []

    def launch(line, env=None, **_):
        given.append(env.get("VERI_LEAF_DEADLINE"))
        return process_fakes.HANGS

    def pause(_poll):
        clock["t"] += 30

    monkeypatch.setattr(process_fakes.FakePopen, "wait", lambda self, timeout=None: 0)
    fake_processes.answers({"sh -c": launch}, default=(0, "", ""))
    monkeypatch.setattr(supervise, "answered", lambda *_args: None)
    monkeypatch.setattr(supervise, "now", lambda: str(clock["t"]))
    monkeypatch.setattr(leaf_watch, "now", lambda: str(clock["t"]))
    monkeypatch.setattr(supervise, "awake_seconds", lambda: clock["t"])
    monkeypatch.setattr(leaf_watch, "awake_seconds", lambda: clock["t"])
    monkeypatch.setattr(supervise, "pause", pause)
    monkeypatch.setattr(leaf_watch, "pause", pause)
    monkeypatch.setattr(supervise.time, "sleep", lambda _s: None)
    monkeypatch.setattr(os, "kill", lambda *_: None)
    monkeypatch.setattr(os, "killpg", lambda *_: None)

    code, _, _ = run_cli(supervise, ["develop-red", "true"], cwd=tmp_path)

    assert (code, given) == (2, ["0", "0"])


def test_a_killed_stuck_verdict_on_a_tree_that_cannot_be_snapshotted_is_still_retried_records_exit_2_and_restores_nothing_6272(
        monkeypatch, tmp_path, supervise, run_cli, fake_processes):
    monkeypatch.chdir(tmp_path)
    (tmp_path / ".tdd").mkdir()
    (tmp_path / "app.py").write_text("first\n")
    monkeypatch.delenv("VERI_ISSUE", raising=False)
    monkeypatch.delenv("VERI_STEP", raising=False)
    clean_env(monkeypatch, VERI_TIMEOUT="600", VERI_HEARTBEAT="100000", VERI_TOOL_IDLE="100000",
              VERI_STUCK_RETRIES="1")
    clock, attempts = {"t": 1000}, []

    def launch(line, **_):
        attempts.append(line)
        (tmp_path / "app.py").write_text("mutant\n")
        return process_fakes.HANGS

    def pause(_poll):
        clock["t"] += 600

    monkeypatch.setattr(process_fakes.FakePopen, "wait", lambda self, timeout=None: 0)
    fake_processes.answers({"sh -c": launch}, default=(0, "", ""))
    monkeypatch.setattr(supervise.leaf_tree_guard, "snapshot",
                        lambda: supervise.leaf_tree_guard.Unreadable("Permission denied"))
    monkeypatch.setattr(supervise, "answered", lambda *_args: None)
    monkeypatch.setattr(supervise, "now", lambda: str(clock["t"]))
    monkeypatch.setattr(leaf_watch, "now", lambda: str(clock["t"]))
    monkeypatch.setattr(supervise, "awake_seconds", lambda: clock["t"])
    monkeypatch.setattr(leaf_watch, "awake_seconds", lambda: clock["t"])
    monkeypatch.setattr(supervise, "pause", pause)
    monkeypatch.setattr(leaf_watch, "pause", pause)
    monkeypatch.setattr(supervise.time, "sleep", lambda _s: None)
    monkeypatch.setattr(os, "kill", lambda *_: None)
    monkeypatch.setattr(os, "killpg", lambda *_: None)

    code, _, _ = run_cli(supervise, ["verdict-final", "true"], cwd=tmp_path)

    assert (code, len(attempts), (tmp_path / ".tdd" / "verdict-final.exit").read_text(),
            (tmp_path / "app.py").read_text()) == (2, 2, "2\n", "mutant\n")


@pytest.mark.parametrize("heartbeat, tool_idle", [("100", "100000"), ("100000", "100")], ids=["silence", "idle"])
def test_a_verifier_leaf_killed_for_silence_or_idleness_is_retried_under_the_original_limit_in_clock_and_environment_6244(
        monkeypatch, tmp_path, supervise, run_cli, fake_processes, heartbeat, tool_idle):
    monkeypatch.chdir(tmp_path)
    (tmp_path / ".tdd").mkdir()
    clean_env(monkeypatch, VERI_TIMEOUT="600", VERI_HEARTBEAT=heartbeat, VERI_TOOL_IDLE=tool_idle,
              VERI_STUCK_RETRIES="1")
    clock, limits, lived = {"t": 1000}, [], []

    def launch(line, env=None, **_):
        limits.append((env["VERI_TIMEOUT"], clock["t"]))
        return process_fakes.HANGS

    def killpg(_pid, sig):
        if sig == signal.SIGTERM:
            lived.append(clock["t"] - limits[-1][1])

    def pause(_poll):
        clock["t"] += 30

    def progress(*_):
        return clock["t"] if len(limits) > 1 else 0

    monkeypatch.setattr(process_fakes.FakePopen, "wait", lambda self, timeout=None: 0)
    fake_processes.answers({"sh -c": launch}, default=(0, "", ""))
    monkeypatch.setattr(supervise, "answered", lambda *_args: None)
    monkeypatch.setattr(supervise, "now", lambda: str(clock["t"]))
    monkeypatch.setattr(leaf_watch, "now", lambda: str(clock["t"]))
    monkeypatch.setattr(supervise, "awake_seconds", lambda: clock["t"])
    monkeypatch.setattr(leaf_watch, "awake_seconds", lambda: clock["t"])
    monkeypatch.setattr(supervise, "pause", pause)
    monkeypatch.setattr(leaf_watch, "pause", pause)
    monkeypatch.setattr(supervise, "mtime_of", progress)
    monkeypatch.setattr(leaf_watch, "mtime_of", progress)
    monkeypatch.setattr(supervise, "tree_cpu_seconds", progress)
    monkeypatch.setattr(leaf_watch, "tree_cpu_seconds", progress)
    monkeypatch.setattr(supervise.time, "sleep", lambda _s: None)
    monkeypatch.setattr(os, "kill", lambda *_: None)
    monkeypatch.setattr(os, "killpg", killpg)

    code, _, _ = run_cli(supervise, ["verify-final", "true"], cwd=tmp_path)

    assert (code, [limit for limit, _ in limits], lived) == (2, ["600", "600"], [120, 600])


def test_a_verifier_leafs_second_retry_after_a_hard_timeout_then_a_silence_kill_is_under_the_original_limit_in_clock_and_environment_6244(
        monkeypatch, tmp_path, supervise, run_cli, fake_processes):
    monkeypatch.chdir(tmp_path)
    (tmp_path / ".tdd").mkdir()
    clean_env(monkeypatch, VERI_TIMEOUT="600", VERI_HEARTBEAT="100", VERI_TOOL_IDLE="100000",
              VERI_STUCK_RETRIES="2")
    clock, limits, lived = {"t": 1000}, [], []

    def launch(line, env=None, **_):
        limits.append((env["VERI_TIMEOUT"], clock["t"]))
        return process_fakes.HANGS

    def killpg(_pid, sig):
        if sig == signal.SIGTERM:
            lived.append(clock["t"] - limits[-1][1])

    def pause(_poll):
        clock["t"] += 30

    def progress(*_):
        return 0 if len(limits) == 2 else clock["t"]

    monkeypatch.setattr(process_fakes.FakePopen, "wait", lambda self, timeout=None: 0)
    fake_processes.answers({"sh -c": launch}, default=(0, "", ""))
    monkeypatch.setattr(supervise, "answered", lambda *_args: None)
    monkeypatch.setattr(supervise, "now", lambda: str(clock["t"]))
    monkeypatch.setattr(leaf_watch, "now", lambda: str(clock["t"]))
    monkeypatch.setattr(supervise, "awake_seconds", lambda: clock["t"])
    monkeypatch.setattr(leaf_watch, "awake_seconds", lambda: clock["t"])
    monkeypatch.setattr(supervise, "pause", pause)
    monkeypatch.setattr(leaf_watch, "pause", pause)
    monkeypatch.setattr(supervise, "mtime_of", progress)
    monkeypatch.setattr(leaf_watch, "mtime_of", progress)
    monkeypatch.setattr(supervise, "tree_cpu_seconds", progress)
    monkeypatch.setattr(leaf_watch, "tree_cpu_seconds", progress)
    monkeypatch.setattr(supervise.time, "sleep", lambda _s: None)
    monkeypatch.setattr(os, "kill", lambda *_: None)
    monkeypatch.setattr(os, "killpg", killpg)

    code, _, _ = run_cli(supervise, ["verify-final", "true"], cwd=tmp_path)

    assert (code, len(limits), lived, limits[-1][0]) == (2, 3, [600, 120, 600], "600")


@pytest.mark.parametrize("source, limit", [("environment", 600), ("pin", 600), ("default", 900)],
                         ids=["environment", "pin", "default"])
def test_a_verifier_needing_one_and_a_half_limits_returns_its_verdict_on_a_retry_holding_twice_the_limit_from_each_source_6244(
        monkeypatch, tmp_path, supervise, run_cli, fake_processes, source, limit):
    monkeypatch.chdir(tmp_path)
    (tmp_path / ".tdd").mkdir()
    monkeypatch.delenv("VERI_TIMEOUT", raising=False)
    monkeypatch.delenv("VERI_ISSUE", raising=False)
    monkeypatch.delenv("VERI_STEP", raising=False)
    clean_env(monkeypatch, VERI_HEARTBEAT="100000", VERI_TOOL_IDLE="100000", VERI_STUCK_RETRIES="1")
    if source == "environment":
        monkeypatch.setenv("VERI_TIMEOUT", str(limit))
    if source == "pin":
        monkeypatch.setenv("VERI_ISSUE", "6244")
        (tmp_path / ".tdd" / "issue-6244-timeout").write_text(f"{limit}\n")
    clock, attempts, needed = {"t": 1000}, [], limit * 3 // 2

    def launch(line, env=None, **_):
        attempts.append((env.get("VERI_TIMEOUT"), clock["t"]))
        return process_fakes.HANGS

    def pause(_poll):
        clock["t"] += 30
        held, started = attempts[-1]
        inner_limit = int(held or limit)
        lived, finished = clock["t"] - started, inner_limit >= needed
        if (finished and lived >= needed) or lived > inner_limit and not finished:
            (tmp_path / ".tdd" / "verdict-final.log").write_text("VERDICT: PASS\n" if finished else "")
            (tmp_path / ".tdd" / "verdict-final.rc").write_text("0\n" if finished else "2\n")

    monkeypatch.setattr(process_fakes.FakePopen, "wait", lambda self, timeout=None: 0)
    fake_processes.answers({"sh -c": launch}, default=(0, "", ""))
    monkeypatch.setattr(supervise, "answered",
                        lambda *args: str(tmp_path) if args[-1] == "--show-toplevel" else None)
    monkeypatch.setattr(supervise, "now", lambda: str(clock["t"]))
    monkeypatch.setattr(leaf_watch, "now", lambda: str(clock["t"]))
    monkeypatch.setattr(supervise, "awake_seconds", lambda: clock["t"])
    monkeypatch.setattr(leaf_watch, "awake_seconds", lambda: clock["t"])
    monkeypatch.setattr(supervise, "pause", pause)
    monkeypatch.setattr(leaf_watch, "pause", pause)
    monkeypatch.setattr(supervise.time, "sleep", lambda _s: None)
    monkeypatch.setattr(os, "kill", lambda *_: None)
    monkeypatch.setattr(os, "killpg", lambda *_: None)

    code, out, _ = run_cli(supervise, ["verdict-final", "true"], cwd=tmp_path)

    assert (code, out, [held for held, _ in attempts][1:]) == (0, "VERDICT: PASS\n", [str(2 * limit)])


def tool_use(call_id, command, name="Bash"):
    return {"type": "assistant", "message": {"content": [{"type": "tool_use", "id": call_id, "name": name,
                                                          "input": command}]}}


def tool_progress(call_id, secs):
    return {"type": "tool_progress", "tool_use_id": call_id + "-heartbeat", "tool_name": "Bash",
            "parent_tool_use_id": call_id, "elapsed_time_seconds": secs, "heartbeat": True}


def tool_result(call_id):
    return {"type": "user", "message": {"content": [{"type": "tool_result", "tool_use_id": call_id, "content": "ok"}]}}


LONG_FIRST = "make test TESTS=" + "x" * 200
EXACT_FIRST = "make test TESTS=" + "x" * 104


@pytest.mark.parametrize("lines, named", [
    ([tool_use("toolu_X", {"command": "make test"}), tool_progress("toolu_X", 870), tool_result("toolu_X")],
     None),
    ([tool_use("toolu_X", {"command": LONG_FIRST + "\necho done"})], "Bash: " + LONG_FIRST[:120] + "… (0s)"),
    ([tool_use("toolu_A", {"command": "git status"}), tool_progress("toolu_A", 4), tool_result("toolu_A"),
      tool_use("toolu_B", {"command": "make test"}), tool_progress("toolu_B", 870), tool_progress("toolu_A", 5)],
     "Bash: make test (870s)"),
    ([tool_use("toolu_X", {"command": EXACT_FIRST})], "Bash: " + EXACT_FIRST + " (0s)"),
    ([tool_use("toolu_X", ["make", "test"]), tool_progress("toolu_X", 870)], "Bash (870s)"),
    ([tool_use("toolu_X", {"command": 7}), tool_progress("toolu_X", 870)], "Bash (870s)"),
    ([tool_use("toolu_X", {"command": "make test\necho done"})], "Bash: make test (0s)"),
    (["7", '"x"', "[]", tool_use("toolu_X", {"command": "make test"}), "[]", '"x"', "7"], "Bash: make test (0s)"),
], ids=["answered", "long-multi-line", "second-unanswered", "exactly-120", "input-a-list", "command-a-number",
        "short-multi-line", "non-object-lines"])
def test_a_kill_names_the_unanswered_tool_call_in_the_stream_log_by_its_tool_and_first_command_line_cut_to_120_characters_4627(
        monkeypatch, tmp_path, supervise, run_cli, fake_processes, lines, named):
    import json
    log = "".join((line if isinstance(line, str) else json.dumps(line)) + "\n" for line in lines)

    code, last = marker_outcome(monkeypatch, tmp_path, supervise, run_cli, fake_processes, None, log_text=log)

    assert (code, last) == (HARD_TIMEOUT[0], HARD_TIMEOUT[1] + (f"; in-flight tool call {named}" if named else ""))


STARTED = "Mon Dec  7 10:00:00 2026"


def killed_with_tree(monkeypatch, tmp_path, supervise, run_cli, fake_processes, tree=(), starts=(), alive=None,
                     dies_on=None, refuses=(), during_pause=None):
    """`supervise.sh develop-red` under a 600 s hard timeout over a leaf (pid 4242) that never ends: the signals sent,
    in order, as (call, pid, signal). `ps` answers `tree` (pid/ppid rows) and `starts` (pid/ppid/pgid/lstart rows);
    a pid in `dies_on` leaves `alive` when it gets that signal; a pid in `refuses` raises PermissionError.
    `during_pause(handlers)` runs at the second poll with the handlers installed for signals."""
    monkeypatch.chdir(tmp_path)
    (tmp_path / ".tdd").mkdir()
    clean_env(monkeypatch, VERI_TIMEOUT="600", VERI_HEARTBEAT="100000", VERI_TOOL_IDLE="100000",
              VERI_STUCK_RETRIES="0")
    leaf_launched(monkeypatch, fake_processes, {
        "ps -A -o pid=,ppid=,pgid=,lstart=": (0, "".join(f"{row}\n" for row in starts), ""),
        "ps -A -o pid=,ppid=": (0, "".join(f"{row}\n" for row in tree), ""),
    })
    clock, sent, handlers, alive, dies_on = {"t": 1000}, [], {}, alive or {}, dies_on or {}

    def pause(_poll):
        clock["t"] += 30
        if during_pause and clock["t"] == 1060:
            during_pause(handlers)

    def kill(pid, sig):
        if sig == 0:
            raise ProcessLookupError(pid)
        if pid in refuses:
            raise PermissionError(1, "Operation not permitted")
        sent.append(("kill", pid, sig))
        if dies_on.get(pid) == sig:
            alive.pop(pid)

    def leave(code):
        raise SystemExit(code)

    monkeypatch.setattr(supervise, "answered", lambda *_args: None)
    monkeypatch.setattr(supervise, "now", lambda: str(clock["t"]))
    monkeypatch.setattr(leaf_watch, "now", lambda: str(clock["t"]))
    monkeypatch.setattr(supervise, "awake_seconds", lambda: clock["t"])
    monkeypatch.setattr(leaf_watch, "awake_seconds", lambda: clock["t"])
    monkeypatch.setattr(supervise, "pause", pause)
    monkeypatch.setattr(leaf_watch, "pause", pause)
    monkeypatch.setattr(supervise.time, "sleep", lambda _s: None)
    monkeypatch.setattr(importlib.import_module("process_tree"), "same_start", lambda started, pid: alive.get(pid) == started)
    monkeypatch.setattr(supervise.signal, "signal", lambda sig, handler: handlers.__setitem__(sig, handler))
    monkeypatch.setattr(os, "kill", kill)
    monkeypatch.setattr(os, "killpg", lambda pid, sig: sent.append(("killpg", pid, sig)))
    monkeypatch.setattr(os, "_exit", leave)
    code, _, _ = run_cli(supervise, ["develop-red", "true"], cwd=tmp_path)
    return code, sent


TERM, KILL = 15, 9


@pytest.mark.parametrize("refuses, signalled", [
    ((), [11, 12]),
    ((11,), [12]),
], ids=["all-signalled", "one-refuses"])
def test_a_killed_stuck_leaf_has_every_descendant_by_ancestry_and_never_an_unrelated_pid_signalled_before_its_group_even_when_one_refuses_5408(
        monkeypatch, tmp_path, supervise, run_cli, fake_processes, refuses, signalled):
    tree = ["4242     1", "  11  4242", "  12    11", "  13     1", "  14    13"]

    code, sent = killed_with_tree(monkeypatch, tmp_path, supervise, run_cli, fake_processes, tree=tree,
                                  refuses=refuses)

    def one_round(sig):
        return [("kill", pid, sig) for pid in signalled] + [("killpg", 4242, sig)]

    assert (code, sent) == (2, one_round(TERM) + one_round(KILL))


@pytest.mark.parametrize("alive, dies_on, signalled", [
    ({21: STARTED, 22: "Tue Dec  8 09:00:00 2026"}, {21: TERM}, [("kill", 21, TERM)]),
    ({41: STARTED, 42: STARTED}, {42: TERM, 41: KILL},
     [("kill", 41, TERM), ("kill", 42, TERM), ("kill", 41, KILL)]),
], ids=["recycled-pid-spared", "sigkill-for-a-survivor"])
def test_a_killed_stuck_leaf_ends_the_descendants_it_saw_outside_its_group_by_sigterm_then_sigkill_never_a_recycled_pid_5408(
        monkeypatch, tmp_path, supervise, run_cli, fake_processes, alive, dies_on, signalled):
    starts = [f" {pid} 4242 9999 {STARTED}" for pid in alive]

    code, sent = killed_with_tree(monkeypatch, tmp_path, supervise, run_cli, fake_processes, starts=starts,
                                  alive=dict(alive), dies_on=dies_on)

    assert (code, sent) == (2, [("killpg", 4242, TERM), ("killpg", 4242, KILL)] + signalled)


def test_a_signal_to_the_supervisor_kills_the_leaf_tree_then_ends_the_descendants_it_saw_5408(
        monkeypatch, tmp_path, supervise, run_cli, fake_processes):
    def signal_supervisor(handlers):
        handlers[supervise.signal.SIGTERM](supervise.signal.SIGTERM, None)

    code, sent = killed_with_tree(monkeypatch, tmp_path, supervise, run_cli, fake_processes,
                                  starts=[f" 31 4242 9999 {STARTED}"], alive={31: STARTED}, dies_on={31: TERM},
                                  during_pause=signal_supervisor)

    assert (code, sent) == (2, [("killpg", 4242, TERM), ("killpg", 4242, KILL), ("kill", 31, TERM)])



def test_a_leaf_living_2_5_run_alive_intervals_leaves_exactly_two_run_alive_events_5985(monkeypatch, tmp_path, supervise, fake_processes):
    monkeypatch.chdir(tmp_path)
    (tmp_path / ".tdd").mkdir()
    monkeypatch.setenv("VERI_RUN_ALIVE_INTERVAL", "10")
    monkeypatch.setenv("VERI_ISSUE", "42")
    clock = {"t": 1000}
    rcfile = tmp_path / ".tdd" / "develop-red.rc"

    def pause(_poll):
        clock["t"] += 1
        if clock["t"] >= 1025:
            rcfile.write_text("0\n")

    leaf_launched(monkeypatch, fake_processes, {})
    monkeypatch.setattr(supervise, "descendant_starts", lambda _pid: {})
    monkeypatch.setattr(leaf_watch, "descendant_starts", lambda _pid: {})
    monkeypatch.setattr(supervise, "now", lambda: str(clock["t"]))
    monkeypatch.setattr(leaf_watch, "now", lambda: str(clock["t"]))
    monkeypatch.setattr(supervise, "awake_seconds", lambda: clock["t"])
    monkeypatch.setattr(leaf_watch, "awake_seconds", lambda: clock["t"])
    monkeypatch.setattr(supervise, "pause", pause)
    monkeypatch.setattr(leaf_watch, "pause", pause)
    env = {"PYTEST_LEG_LOCK_WAIT_MARKER": str(tmp_path / "wait")}
    watch = supervise.Watch(False, "100000", "180", "1", 0.0)

    status, _reason, _rc, _a0 = supervise.attempt_once(
        supervise.LeafHolder(),
        a_launch(supervise, tmp_path, name="develop-red", cmd=["leaf"], log=".tdd/develop-red.log", rcfile=str(rcfile),
                 leaf_env=env, watch=watch),
        None)

    events = tmp_path / ".tdd" / "events.jsonl"
    lines = events.read_text().splitlines() if events.exists() else []
    alive = [line for line in lines if '"event":"run-alive"' in line.replace(" ", "")]
    assert (status, len(alive), all('"develop-red"' in line and '"42"' in line for line in alive)) == ("success", 2, True)


def test_a_run_alive_interval_of_0_writes_no_run_alive_event_however_long_the_leaf_lives_5985(monkeypatch, tmp_path, supervise, fake_processes):
    monkeypatch.chdir(tmp_path)
    (tmp_path / ".tdd").mkdir()
    monkeypatch.setenv("VERI_RUN_ALIVE_INTERVAL", "0")
    monkeypatch.setenv("VERI_ISSUE", "42")
    clock = {"t": 1000}
    rcfile = tmp_path / ".tdd" / "develop-red.rc"

    def pause(_poll):
        clock["t"] += 1
        if clock["t"] >= 1025:
            rcfile.write_text("0\n")

    leaf_launched(monkeypatch, fake_processes, {})
    monkeypatch.setattr(supervise, "descendant_starts", lambda _pid: {})
    monkeypatch.setattr(leaf_watch, "descendant_starts", lambda _pid: {})
    monkeypatch.setattr(supervise, "now", lambda: str(clock["t"]))
    monkeypatch.setattr(leaf_watch, "now", lambda: str(clock["t"]))
    monkeypatch.setattr(supervise, "awake_seconds", lambda: clock["t"])
    monkeypatch.setattr(leaf_watch, "awake_seconds", lambda: clock["t"])
    monkeypatch.setattr(supervise, "pause", pause)
    monkeypatch.setattr(leaf_watch, "pause", pause)
    env = {"PYTEST_LEG_LOCK_WAIT_MARKER": str(tmp_path / "wait")}
    watch = supervise.Watch(False, "100000", "180", "1", 0.0)

    status, _reason, _rc, _a0 = supervise.attempt_once(
        supervise.LeafHolder(),
        a_launch(supervise, tmp_path, name="develop-red", cmd=["leaf"], log=".tdd/develop-red.log", rcfile=str(rcfile),
                 leaf_env=env, watch=watch),
        None)

    events = tmp_path / ".tdd" / "events.jsonl"
    lines = events.read_text().splitlines() if events.exists() else []
    alive = [line for line in lines if '"event":"run-alive"' in line.replace(" ", "")]
    assert (status, len(alive)) == ("success", 0)


def test_a_turn_arriving_2_5_run_alive_intervals_late_is_made_up_with_a_run_alive_on_that_turn_and_the_next(monkeypatch, tmp_path, supervise, fake_processes):
    monkeypatch.chdir(tmp_path)
    (tmp_path / ".tdd").mkdir()
    monkeypatch.setenv("VERI_RUN_ALIVE_INTERVAL", "10")
    monkeypatch.setenv("VERI_ISSUE", "42")
    launch = a_launch(supervise, tmp_path, watch=supervise.Watch(False, "100000", "180", "1", 0.0))
    clock = {"t": 1000}
    turns = iter([1025, 1026, 1027])

    def pause(_poll):
        later = next(turns, None)
        if later is None:
            pathlib.Path(launch.rcfile).write_text("0\n")
        else:
            clock["t"] = later

    leaf_launched(monkeypatch, fake_processes, {})
    monkeypatch.setattr(supervise, "descendant_starts", lambda _pid: {})
    monkeypatch.setattr(leaf_watch, "descendant_starts", lambda _pid: {})
    monkeypatch.setattr(supervise, "now", lambda: str(clock["t"]))
    monkeypatch.setattr(leaf_watch, "now", lambda: str(clock["t"]))
    monkeypatch.setattr(supervise, "awake_seconds", lambda: clock["t"])
    monkeypatch.setattr(leaf_watch, "awake_seconds", lambda: clock["t"])
    monkeypatch.setattr(supervise, "pause", pause)
    monkeypatch.setattr(leaf_watch, "pause", pause)

    status, _reason, _rc, _a0 = supervise.attempt_once(supervise.LeafHolder(), launch, None)

    events = (tmp_path / ".tdd" / "events.jsonl").read_text().splitlines()
    alive = [line for line in events if '"event":"run-alive"' in line.replace(" ", "")]
    assert (status, len(alive)) == ("success", 2)


def a_launch(supervise, tmp_path, **fields):
    """A Launch of the leaf `exp-leaf` with every file under `tmp_path`; `fields` replace any of them."""
    return supervise.Launch(**{
        "name": "exp-leaf", "cmd": ["leaf", "--flag", "a b"], "role": "", "model": "",
        "leaf_env": {"PYTEST_LEG_LOCK_WAIT_MARKER": str(tmp_path / "wait")},
        "log": str(tmp_path / "leaf.log"), "rcfile": str(tmp_path / "leaf.rc"),
        "exitfile": str(tmp_path / "leaf.exit"), "ownerfile": str(tmp_path / "leaf.owner"), "retries": "0",
        "watch": supervise.Watch(False, "100", "180", "1", 0.0), **fields})


def test_attempt_once_given_a_launch_starts_its_command_in_its_environment_over_its_cleared_files_and_answers_from_its_exit_code_file(
        monkeypatch, tmp_path, supervise, fake_processes):
    launch = a_launch(supervise, tmp_path)
    for stale in (launch.log, launch.rcfile, launch.leaf_env["PYTEST_LEG_LOCK_WAIT_MARKER"]):
        pathlib.Path(stale).write_text("9\n")
    found = []

    def starting():
        found.extend((os.path.exists(launch.rcfile), pathlib.Path(launch.log).read_text(),
                      os.path.exists(launch.leaf_env["PYTEST_LEG_LOCK_WAIT_MARKER"])))
        pathlib.Path(launch.rcfile).write_text("3\n")

    launched = leaf_launched(monkeypatch, fake_processes, {}, on_launch=starting)
    monkeypatch.setattr(supervise, "descendant_starts", lambda _pid: {})
    monkeypatch.setattr(leaf_watch, "descendant_starts", lambda _pid: {})

    def preexec():
        pass

    status, reason, rc, _a0 = supervise.attempt_once(supervise.LeafHolder(), launch, preexec)

    (argv, kwargs), = [(argv, kwargs) for argv, kwargs in launched.seen if argv[0] == "/bin/sh"]
    assert argv[3:] == ["sh", launch.log, launch.rcfile, "leaf", "--flag", "a b"]
    env = {k: v for k, v in kwargs["env"].items() if k != "VERI_LEAF_DEADLINE"}
    assert (env, kwargs["preexec_fn"]) == (launch.leaf_env, preexec)
    assert found == [False, "", False]
    assert (status, reason, rc) == ("failure", "", "3")


def test_attempt_once_given_a_launch_kills_at_its_watchs_timeout_and_grace_and_names_the_leaf_by_its_name(
        monkeypatch, tmp_path, supervise, fake_processes):
    monkeypatch.chdir(tmp_path)
    (tmp_path / ".tdd").mkdir()
    monkeypatch.setenv("VERI_RUN_ALIVE_INTERVAL", "40")
    monkeypatch.setenv("VERI_ISSUE", "42")
    launch = a_launch(supervise, tmp_path, watch=supervise.Watch(False, "100", "180", "7", 2.5))
    clock, polls, graces = {"t": 1000}, [], []

    def pause(poll):
        polls.append(poll)
        clock["t"] += 30

    leaf_launched(monkeypatch, fake_processes, {})
    monkeypatch.setattr(supervise, "descendant_starts", lambda _pid: {})
    monkeypatch.setattr(leaf_watch, "descendant_starts", lambda _pid: {})
    monkeypatch.setattr(supervise, "kill_tree", lambda _leaf, kill_poll: graces.append(kill_poll))
    monkeypatch.setattr(leaf_watch, "kill_tree", lambda _leaf, kill_poll: graces.append(kill_poll))
    monkeypatch.setattr(supervise, "now", lambda: str(clock["t"]))
    monkeypatch.setattr(leaf_watch, "now", lambda: str(clock["t"]))
    monkeypatch.setattr(supervise, "awake_seconds", lambda: clock["t"])
    monkeypatch.setattr(leaf_watch, "awake_seconds", lambda: clock["t"])
    monkeypatch.setattr(supervise, "pause", pause)
    monkeypatch.setattr(leaf_watch, "pause", pause)

    status, reason, _rc, _a0 = supervise.attempt_once(supervise.LeafHolder(), launch, None)

    events = (tmp_path / ".tdd" / "events.jsonl").read_text()
    assert (status, reason) == ("killed-stuck", "hard timeout 100s exceeded")
    assert (polls, graces) == (["7"] * 4, [2.5])
    assert '"exp-leaf"' in events


@pytest.mark.parametrize("given_on_exit", [True, False], ids=["on_exit", "default"])
def test_trap_given_a_launch_kills_the_leaf_with_its_watchs_grace_and_writes_2_to_its_exit_file_on_a_signal_not_ignored(
        monkeypatch, tmp_path, supervise, given_on_exit):
    launch = a_launch(supervise, tmp_path, watch=supervise.Watch(False, "100", "180", "1", 2.5))
    holder = supervise.LeafHolder()
    holder.launching, holder.leaf, holder.seen = False, object(), {31: "started"}
    calls, handlers = [], {}
    monkeypatch.setattr(supervise.signal, "signal", lambda sig, handler: handlers.setdefault(sig, handler))
    monkeypatch.setattr(supervise, "kill_tree", lambda leaf, grace: calls.append(("kill_tree", leaf, grace)))
    monkeypatch.setattr(leaf_watch, "kill_tree", lambda leaf, grace: calls.append(("kill_tree", leaf, grace)))
    monkeypatch.setattr(supervise, "end_seen", lambda seen, grace: calls.append(("end_seen", seen, grace)))
    monkeypatch.setattr(supervise.os, "_exit", lambda code: calls.append(("_exit", code)))
    on_exit = (lambda: calls.append(("on_exit",)),) if given_on_exit else ()

    supervise.trap(holder, launch, {signal.SIGHUP}, *on_exit)
    handlers[signal.SIGTERM](signal.SIGTERM, None)

    assert set(handlers) == {signal.SIGTERM, signal.SIGINT}
    assert calls == [("kill_tree", holder.leaf, 2.5), ("end_seen", holder.seen, 2.5),
                     *([("on_exit",)] if given_on_exit else []), ("_exit", 2)]
    assert pathlib.Path(launch.exitfile).read_text().strip() == "2"


def test_attempt_once_given_a_leaf_whose_exit_code_file_appears_as_poll_finds_it_ended_answers_from_the_file_not_killed_external(
        monkeypatch, tmp_path, supervise, fake_processes):
    launch = a_launch(supervise, tmp_path)
    leaf_launched(monkeypatch, fake_processes, {})
    monkeypatch.setattr(supervise, "descendant_starts", lambda _pid: {})
    monkeypatch.setattr(leaf_watch, "descendant_starts", lambda _pid: {})
    monkeypatch.setattr(supervise, "pause", lambda _poll: None)
    monkeypatch.setattr(leaf_watch, "pause", lambda _poll: None)

    def poll(_leaf):
        pathlib.Path(launch.rcfile).write_text("0\n")
        return 0

    monkeypatch.setattr(process_fakes.FakePopen, "poll", poll)

    status, reason, rc, _a0 = supervise.attempt_once(supervise.LeafHolder(), launch, None)

    assert (status, reason, rc) == ("success", "", "0")


def test_clocks_stuck_reason_reports_the_idle_tool_over_the_silent_log_when_both_windows_expire_in_the_same_turn_6536(
        monkeypatch, tmp_path, supervise):
    monkeypatch.setattr(supervise, "mtime_of", lambda _log: "1000")
    monkeypatch.setattr(leaf_watch, "mtime_of", lambda _log: "1000")
    monkeypatch.setattr(supervise, "tree_cpu_seconds", lambda _pid: 7.0)
    monkeypatch.setattr(leaf_watch, "tree_cpu_seconds", lambda _pid: 7.0)
    watch = supervise.Watch(True, "100000", "100", "1", 0.0, "100")
    clocks = supervise.Clocks(str(tmp_path / "log"), str(tmp_path / "wait"), watch, "1000", 1000)

    reasons = [clocks.stuck_reason(t, t, 4242) for t in (1000, 1101)]

    assert reasons == ["", "no descendant CPU for 101s (VERI_TOOL_IDLE window 100s)"]


def test_attempt_once_reaps_a_leaf_that_has_written_its_exit_code_file_but_not_yet_exited_before_returning_6536(
        monkeypatch, tmp_path, supervise, fake_processes):
    launch = a_launch(supervise, tmp_path)
    reaped = []
    leaf_launched(monkeypatch, fake_processes, {}, on_launch=lambda: pathlib.Path(launch.rcfile).write_text("0\n"))
    monkeypatch.setattr(process_fakes.FakePopen, "wait", lambda self, timeout=None: reaped.append(self.pid) or 0)
    monkeypatch.setattr(supervise, "descendant_starts", lambda _pid: {})
    monkeypatch.setattr(leaf_watch, "descendant_starts", lambda _pid: {})

    supervise.attempt_once(supervise.LeafHolder(), launch, None)

    assert process_fakes.FakePopen.pid in reaped


def test_attempt_once_removes_the_lock_wait_marker_the_leaf_left_behind_before_returning_6536(
        monkeypatch, tmp_path, supervise, fake_processes):
    launch = a_launch(supervise, tmp_path)
    marker = pathlib.Path(launch.leaf_env["PYTEST_LEG_LOCK_WAIT_MARKER"])

    def launched():
        marker.write_text("")
        pathlib.Path(launch.rcfile).write_text("0\n")

    leaf_launched(monkeypatch, fake_processes, {}, on_launch=launched)
    monkeypatch.setattr(supervise, "descendant_starts", lambda _pid: {})
    monkeypatch.setattr(leaf_watch, "descendant_starts", lambda _pid: {})

    supervise.attempt_once(supervise.LeafHolder(), launch, None)

    assert not marker.exists()


def test_attempt_once_scans_for_the_leafs_descendants_once_per_awake_second_however_many_turns_fall_in_it_6536(
        monkeypatch, tmp_path, supervise, fake_processes):
    monkeypatch.chdir(tmp_path)
    launch = a_launch(supervise, tmp_path)
    clock, scans = {"a": 1000}, []
    later_turns = iter([1000, 1000, 1001, 1001])

    def pause(_poll):
        a = next(later_turns, None)
        if a is None:
            pathlib.Path(launch.rcfile).write_text("0\n")
        else:
            clock["a"] = a

    leaf_launched(monkeypatch, fake_processes, {})
    monkeypatch.setattr(supervise, "descendant_starts", lambda _pid: scans.append(clock["a"]) or {})
    monkeypatch.setattr(leaf_watch, "descendant_starts", lambda _pid: scans.append(clock["a"]) or {})
    monkeypatch.setattr(supervise, "now", lambda: str(clock["a"]))
    monkeypatch.setattr(leaf_watch, "now", lambda: str(clock["a"]))
    monkeypatch.setattr(supervise, "awake_seconds", lambda: clock["a"])
    monkeypatch.setattr(leaf_watch, "awake_seconds", lambda: clock["a"])
    monkeypatch.setattr(supervise, "pause", pause)
    monkeypatch.setattr(leaf_watch, "pause", pause)

    supervise.attempt_once(supervise.LeafHolder(), launch, None)

    assert scans == [1000, 1001]


def test_attempt_once_ends_what_an_ended_leaf_started_with_its_watchs_kill_poll_grace_6536(
        monkeypatch, tmp_path, supervise, fake_processes):
    launch = a_launch(supervise, tmp_path, watch=supervise.Watch(False, "100", "180", "1", 2.5))
    graces = []
    leaf_launched(monkeypatch, fake_processes, {}, on_launch=lambda: pathlib.Path(launch.rcfile).write_text("0\n"))
    monkeypatch.setattr(supervise, "descendant_starts", lambda _pid: {})
    monkeypatch.setattr(leaf_watch, "descendant_starts", lambda _pid: {})
    monkeypatch.setattr(supervise, "end_seen", lambda _seen, grace: graces.append(grace))

    supervise.attempt_once(supervise.LeafHolder(), launch, None)

    assert graces == [2.5]
