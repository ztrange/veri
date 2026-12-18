"""In-process cases for veri/supervise.py, the module supervise.sh is a shim over."""
import importlib
import os
import pathlib
import subprocess

import pytest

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
    for name in ("frozen_record", "tests_frozen"):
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
    monkeypatch.setattr(supervise, "captured", lambda *args: subprocess.CompletedProcess(list(args), 128, "", ""))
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
    monkeypatch.setattr(supervise, "captured", captured)


def watched_leaf_under_tool_idle(monkeypatch, tmp_path, supervise, run_cli, fake_processes, rows_at):
    """Runs `supervise.sh develop-green` over a leaf that ends 2000 s in, 30 s per poll, under VERI_TOOL_IDLE=600, `ps`
    answering `rows_at(clock)` for the CPU read; the leaf's tree is pid 4242. Returns (exit code, stderr)."""
    monkeypatch.chdir(tmp_path)
    (tmp_path / ".tdd").mkdir()
    clock = {"t": 1000}
    fake_processes.answers({
        "ps -A -o pid=,ppid=,time=,comm=": lambda line, **_: (0, "".join(f"{row}\n" for row in rows_at(clock["t"])), ""),
    }, default=(0, "", ""))
    clean_env(monkeypatch, VERI_TIMEOUT="100000", VERI_HEARTBEAT="100000", VERI_TOOL_IDLE="600")
    rcfile = tmp_path / ".tdd" / "develop-green.rc"

    class Leaf:
        pid = 4242

        def poll(self):
            return None

        def wait(self):
            return 0

    def pause(_poll):
        clock["t"] += 30
        if clock["t"] >= 3000:
            rcfile.write_text("0\n")

    monkeypatch.setattr(supervise.subprocess, "Popen", lambda *_a, **_k: Leaf())
    monkeypatch.setattr(supervise, "answered", lambda *_args: None)
    monkeypatch.setattr(supervise, "now", lambda: str(clock["t"]))
    monkeypatch.setattr(supervise, "awake_seconds", lambda: clock["t"])
    monkeypatch.setattr(supervise, "pause", pause)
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
                f" 5000     1  {t}:00.00 claude"]

    code, err = watched_leaf_under_tool_idle(monkeypatch, tmp_path, supervise, run_cli, fake_processes, rows_at)

    assert code == 2
    assert "no descendant CPU for 600s (VERI_TOOL_IDLE window 600s)" in err, err


def test_a_leaf_whose_descendants_gain_cpu_read_as_ps_d_hh_mm_ss_mm_ss_and_hh_mm_ss_is_not_killed_stuck_2566(
        monkeypatch, tmp_path, supervise, run_cli, fake_processes):
    def rows_at(t):
        return [" 4242     1   0:00.00 /bin/sh",
                f" 4244  4242   1-02:03:{(t // 30) % 60:02d} /bin/bash",
                " 4245  4244   01:00:00 make",
                " 4246  4244   2:30.50 python3"]

    code, err = watched_leaf_under_tool_idle(monkeypatch, tmp_path, supervise, run_cli, fake_processes, rows_at)

    assert (code, "no descendant CPU" in err) == (0, False), err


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


def test_now_with_veri_wall_clock_set_runs_that_command_split_on_spaces_and_returns_its_stdout_through_bin_sh_when_it_is_not_executable_4129(
        monkeypatch, supervise, fake_processes):
    import errno
    fake = fake_processes.answers({
        "clock --at 1000": (0, "1000\n", ""),
        "plain --at 2000": OSError(errno.ENOEXEC, "Exec format error"),
        "sh plain --at 2000": (0, "2000\n", ""),
    }, exact=True)

    readings = []
    for command in ("clock --at 1000", "plain --at 2000"):
        monkeypatch.setenv("VERI_WALL_CLOCK", command)
        readings.append(supervise.now())

    assert (readings, fake.calls) == (["1000", "2000"], ["clock --at 1000", "plain --at 2000", "sh plain --at 2000"])


def test_now_with_veri_wall_clock_unset_or_empty_returns_int_time_time_as_text_4129(monkeypatch, supervise, fake_processes):
    import time
    fake_processes.answers({"date": (0, "5\n", "")})
    monkeypatch.setattr(time, "time", lambda: 1700000000.9)

    monkeypatch.delenv("VERI_WALL_CLOCK", raising=False)
    unset = supervise.now()
    monkeypatch.setenv("VERI_WALL_CLOCK", "")
    empty = supervise.now()

    assert (unset, empty) == ("1700000000", "1700000000")


def test_a_red_leafs_edit_to_the_pytest_leg_is_restored_with_a_production_file_restored_event_like_a_veri_module_in_veris_own_tree_4262(
        monkeypatch, tmp_path, supervise, run_cli, fake_processes):
    monkeypatch.chdir(tmp_path)
    (tmp_path / ".tdd").mkdir()
    (tmp_path / "skills/tdd/scripts/tests/py").mkdir(parents=True)
    leg, module = "skills/tdd/scripts/tests/leg/pytest_leg.py", "skills/tdd/scripts/veri/full_run_lock.py"
    for path in (leg, module):
        (tmp_path / path).parent.mkdir(parents=True, exist_ok=True)
        (tmp_path / path).write_bytes(b"before\n")
    fake_processes.answers({"git ls-files -m -z": (0, f"{leg}\0{module}\0", "")}, default=(0, "", ""))
    events = []
    monkeypatch.setattr(supervise, "mark", lambda role, env, *fields: events.append(fields))
    monkeypatch.setattr(supervise, "answered", lambda *_args: None)
    monkeypatch.setattr(supervise, "drop_records", lambda *_args: None)

    class Leaf:
        pid = 4242

        def poll(self):
            for path in (leg, module):
                (tmp_path / path).write_bytes(b"the red leaf's edit\n")
            (tmp_path / ".tdd" / "develop-red.rc").write_text("0\n")
            return 0

        def wait(self):
            return 0

    monkeypatch.setattr(supervise.subprocess, "Popen", lambda *_a, **_k: Leaf())
    monkeypatch.setattr(os, "killpg", lambda *_: None)
    monkeypatch.setattr(os, "kill", lambda *_: None)
    monkeypatch.setattr(supervise.time, "sleep", lambda _s: None)

    run_cli(supervise, ["develop-red", "true"], cwd=tmp_path)

    assert [(tmp_path / path).read_bytes() for path in (leg, module)] == [b"before\n", b"before\n"]
    assert [e for e in events if e[0] == "production-file-restored"] == [
        ("production-file-restored", "name=develop-red", f"file={leg}"),
        ("production-file-restored", "name=develop-red", f"file={module}")]


def marker_outcome(monkeypatch, tmp_path, supervise, run_cli, fake_processes, marker_text, on_kill=lambda: None,
                   started=None, rewrite=False):
    """`supervise.sh develop-red` under a 600 s hard timeout, 30 s per poll, over a leaf that writes `marker_text` (none
    when None) to its lock-wait marker at launch and finishes 630 s in, so only a lock wait read as live lets it finish:
    (exit code, stderr's last line). Pid 4343 answers `kill 0` (after `on_kill` runs) and its start time reads as
    `started`, or cannot be read when `started` is None. With `rewrite`, the marker's second read is followed by
    another marker naming pid 0 renamed over it."""
    monkeypatch.chdir(tmp_path)
    (tmp_path / ".tdd").mkdir()
    fake_processes.answers({}, default=(0, "", ""))
    clean_env(monkeypatch, VERI_TIMEOUT="600", VERI_HEARTBEAT="100000", VERI_TOOL_IDLE="100000",
              VERI_STUCK_RETRIES="0")
    marker = tmp_path / "wait"
    clock = {"t": 1000}

    class Leaf:
        pid = 4242

        def poll(self):
            return None

        def wait(self):
            return 0

    def popen(*_a, **_k):
        if marker_text is not None:
            marker.write_text(marker_text)
        return Leaf()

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
    monkeypatch.setattr(supervise.subprocess, "Popen", popen)
    monkeypatch.setattr(supervise, "answered", lambda *_args: None)
    monkeypatch.setattr(supervise, "now", lambda: str(clock["t"]))
    monkeypatch.setattr(supervise, "awake_seconds", lambda: clock["t"])
    monkeypatch.setattr(supervise, "pause", pause)
    monkeypatch.setattr(supervise.time, "sleep", lambda _s: None)
    monkeypatch.setattr(supervise, "open", open_then_rewrite, raising=False)
    monkeypatch.setattr(os, "kill", kill)
    monkeypatch.setattr(os, "killpg", lambda *_: None)
    monkeypatch.setattr(pid_file, "ps_field", lambda field, pid: started if (field, int(pid)) == ("lstart", 4343) else None)
    monkeypatch.setattr(pid_file, "caller_start", lambda pid: started if int(pid) == 4343 else None)
    code, _, err = run_cli(supervise, ["develop-red", "true"], env={"PYTEST_LEG_LOCK_WAIT_MARKER": str(marker)},
                           cwd=tmp_path)
    return code, err.splitlines()[-1]


HARD_TIMEOUT = (2, "supervise[develop-red]: killed-stuck — hard timeout 600s exceeded")


def test_a_lock_wait_marker_its_waiter_removes_after_the_read_reads_as_not_waiting_never_raising_4415(
        monkeypatch, tmp_path, supervise, run_cli, fake_processes):
    marker = tmp_path / "wait"

    assert marker_outcome(monkeypatch, tmp_path, supervise, run_cli, fake_processes, "4343\nMon Nov 16 10:00:00 2026\n",
                          on_kill=lambda: marker.unlink(missing_ok=True)) == HARD_TIMEOUT


def test_a_lock_wait_marker_removed_before_the_read_reads_as_not_waiting_4415(
        monkeypatch, tmp_path, supervise, run_cli, fake_processes):
    assert marker_outcome(monkeypatch, tmp_path, supervise, run_cli, fake_processes, None,
                          started="Mon Nov 16 10:00:00 2026") == HARD_TIMEOUT


def test_a_lock_wait_marker_rewritten_after_the_read_is_judged_by_the_pid_that_was_read_4415(
        monkeypatch, tmp_path, supervise, run_cli, fake_processes):
    assert marker_outcome(monkeypatch, tmp_path, supervise, run_cli, fake_processes, "4343\nMon Nov 16 10:00:00 2026\n",
                          started="Mon Nov 16 10:00:00 2026", rewrite=True) == (0, "supervise[develop-red]: success")


def test_a_stream_log_whose_last_tool_use_has_its_tool_result_names_no_in_flight_tool_call_so_the_kill_keeps_todays_reason_4627(
        supervise):
    log = ('{"type":"system","subtype":"init","session_id":"s"}\n'
           '{"type":"assistant","message":{"content":[{"type":"tool_use","id":"toolu_X","name":"Bash",'
           '"input":{"command":"make test"}}]},"session_id":"s"}\n'
           '{"type":"tool_progress","tool_use_id":"toolu_X-heartbeat-3","tool_name":"Bash",'
           '"parent_tool_use_id":"toolu_X","elapsed_time_seconds":870,"heartbeat":true,"session_id":"s","uuid":"u"}\n'
           '{"type":"user","message":{"content":[{"type":"tool_result","tool_use_id":"toolu_X",'
           '"content":"ok"}]},"session_id":"s"}\n')

    assert supervise.in_flight_tool(log) is None


def test_an_in_flight_tool_calls_multi_line_command_is_named_by_its_first_line_only_cut_to_120_characters_4627(supervise):
    import json
    first = "make test TESTS=" + "x" * 200
    use = {"type": "assistant", "message": {"content": [{"type": "tool_use", "id": "toolu_X", "name": "Bash",
                                                         "input": {"command": first + "\necho done"}}]}}
    log = json.dumps(use) + "\n"

    assert supervise.in_flight_tool(log) == "Bash: " + first[:120] + "… (0s)"


def test_an_answered_tool_call_followed_by_an_unanswered_one_names_the_second_with_its_own_heartbeats_seconds_4627(
        supervise):
    import json

    def use(call_id, command):
        return {"type": "assistant", "message": {"content": [{"type": "tool_use", "id": call_id, "name": "Bash",
                                                              "input": {"command": command}}]}}

    def progress(call_id, secs):
        return {"type": "tool_progress", "tool_use_id": call_id + "-heartbeat", "tool_name": "Bash",
                "parent_tool_use_id": call_id, "elapsed_time_seconds": secs, "heartbeat": True}

    result = {"type": "user", "message": {"content": [{"type": "tool_result", "tool_use_id": "toolu_A", "content": ""}]}}
    records = [use("toolu_A", "git status"), progress("toolu_A", 4), result,
               use("toolu_B", "make test"), progress("toolu_B", 870), progress("toolu_A", 5)]
    log = "".join(json.dumps(r) + "\n" for r in records)

    assert supervise.in_flight_tool(log) == "Bash: make test (870s)"


def test_an_in_flight_tool_calls_command_of_exactly_120_characters_is_named_whole_without_a_cut_4627(supervise):
    import json
    first = "make test TESTS=" + "x" * 104
    use = {"type": "assistant", "message": {"content": [{"type": "tool_use", "id": "toolu_X", "name": "Bash",
                                                         "input": {"command": first}}]}}

    assert supervise.in_flight_tool(json.dumps(use) + "\n") == "Bash: " + first + " (0s)"


@pytest.mark.parametrize("tool_input", [["make", "test"], {"command": 7}], ids=["input-a-list", "command-a-number"])
def test_an_in_flight_tool_call_whose_input_is_not_an_object_or_command_not_a_string_is_named_by_its_tool_only_4627(
        supervise, tool_input):
    import json
    use = {"type": "assistant", "message": {"content": [{"type": "tool_use", "id": "toolu_X", "name": "Bash",
                                                         "input": tool_input}]}}
    progress = {"type": "tool_progress", "tool_use_id": "toolu_X-heartbeat-3", "tool_name": "Bash",
                "parent_tool_use_id": "toolu_X", "elapsed_time_seconds": 870, "heartbeat": True}
    log = json.dumps(use) + "\n" + json.dumps(progress) + "\n"

    assert supervise.in_flight_tool(log) == "Bash (870s)"


def test_an_in_flight_tool_calls_short_multi_line_command_is_named_by_its_first_line_alone_never_its_later_lines_4627(
        supervise):
    import json
    use = {"type": "assistant", "message": {"content": [{"type": "tool_use", "id": "toolu_X", "name": "Bash",
                                                         "input": {"command": "make test\necho done"}}]}}

    named = supervise.in_flight_tool(json.dumps(use) + "\n")

    assert named == "Bash: make test (0s)"
    assert "echo done" not in named


def test_a_stream_log_holding_json_lines_that_are_not_objects_still_names_the_unanswered_tool_call_without_raising_4627(
        supervise):
    import json
    use = {"type": "assistant", "message": {"content": [{"type": "tool_use", "id": "toolu_X", "name": "Bash",
                                                         "input": {"command": "make test"}}]}}
    log = '7\n"x"\n[]\n' + json.dumps(use) + "\n" + '[]\n"x"\n7\n'

    assert supervise.in_flight_tool(log) == "Bash: make test (0s)"


def test_signal_tree_signals_every_descendant_of_the_pid_before_its_group_5408(monkeypatch, supervise):
    sent = []
    monkeypatch.setattr(supervise, "descendants", lambda pid: [11, 12] if pid == 10 else [])
    monkeypatch.setattr(os, "kill", lambda pid, sig: sent.append(("kill", pid, sig)))
    monkeypatch.setattr(os, "killpg", lambda pid, sig: sent.append(("killpg", pid, sig)))
    supervise.signal_tree(10, 15)
    assert sent == [("kill", 11, 15), ("kill", 12, 15), ("killpg", 10, 15)]


def test_end_seen_terminates_a_seen_descendant_still_at_its_start_time_and_never_a_recycled_pid_5408(
        monkeypatch, supervise):
    sent = []
    alive = {21: "Mon Dec  7 10:00:00 2026", 22: "Tue Dec  8 09:00:00 2026"}
    monkeypatch.setattr(supervise, "same_start", lambda started, pid: alive.get(pid) == started)
    monkeypatch.setattr(os, "kill", lambda pid, sig: (sent.append((pid, sig)), alive.pop(pid)))
    monkeypatch.setattr(supervise.time, "sleep", lambda _s: None)
    seen = {21: "Mon Dec  7 10:00:00 2026", 22: "Mon Dec  7 10:00:00 2026"}
    supervise.end_seen(seen, 0)
    assert sent == [(21, supervise.signal.SIGTERM)]


def test_a_signal_to_the_supervisor_kills_the_leaf_tree_then_ends_the_descendants_it_saw_5408(
        monkeypatch, tmp_path, supervise):
    handlers, calls = {}, []
    monkeypatch.setattr(supervise.signal, "signal", lambda sig, handler: handlers.__setitem__(sig, handler))
    monkeypatch.setattr(supervise, "kill_tree", lambda leaf, poll: calls.append(("kill_tree", leaf)))
    monkeypatch.setattr(supervise, "end_seen", lambda seen, poll: calls.append(("end_seen", dict(seen))))

    def leave(code):
        raise SystemExit(code)

    monkeypatch.setattr(os, "_exit", leave)
    holder = supervise.LeafHolder()
    holder.leaf, holder.seen = "the-leaf", {31: "Mon Dec  7 10:00:00 2026"}
    supervise.trap(holder, str(tmp_path / "exit"), 0, ())
    with pytest.raises(SystemExit):
        handlers[supervise.signal.SIGTERM](supervise.signal.SIGTERM, None)
    assert calls == [("kill_tree", "the-leaf"), ("end_seen", {31: "Mon Dec  7 10:00:00 2026"})]


def test_descendants_returns_children_and_grandchildren_by_ancestry_and_never_an_unrelated_pid_5408(
        monkeypatch, supervise):
    ps_answering(monkeypatch, supervise, ["  10     1", "  11    10", "  12    11", "  13     1", "  14    13"])
    assert sorted(supervise.descendants(10)) == [11, 12]


def test_end_seen_sends_sigkill_to_a_seen_pid_that_outlives_sigterm_and_still_has_its_start_time_5408(
        monkeypatch, supervise):
    sent = []
    alive = {41: "Mon Dec  7 10:00:00 2026", 42: "Mon Dec  7 10:00:00 2026"}

    def kill(pid, sig):
        sent.append((pid, sig))
        if sig == supervise.signal.SIGKILL or pid == 42:
            alive.pop(pid)

    monkeypatch.setattr(supervise, "same_start", lambda started, pid: alive.get(pid) == started)
    monkeypatch.setattr(os, "kill", kill)
    monkeypatch.setattr(supervise.time, "sleep", lambda _s: None)
    supervise.end_seen({41: "Mon Dec  7 10:00:00 2026", 42: "Mon Dec  7 10:00:00 2026"}, 0)
    assert sent == [(41, supervise.signal.SIGTERM), (42, supervise.signal.SIGTERM), (41, supervise.signal.SIGKILL)]


def test_signal_tree_keeps_signalling_the_other_descendants_and_the_group_when_one_refuses_the_signal_5408(
        monkeypatch, supervise):
    sent = []

    def kill(pid, sig):
        if pid == 11:
            raise PermissionError(1, "Operation not permitted")
        sent.append(("kill", pid, sig))

    monkeypatch.setattr(supervise, "descendants", lambda pid: [11, 12])
    monkeypatch.setattr(os, "kill", kill)
    monkeypatch.setattr(os, "killpg", lambda pid, sig: sent.append(("killpg", pid, sig)))
    supervise.signal_tree(10, 15)
    assert sent == [("kill", 12, 15), ("killpg", 10, 15)]
