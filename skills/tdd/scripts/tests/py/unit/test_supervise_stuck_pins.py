"""Pins of supervise.py's stuck and ended decisions, driven through `supervise.main` with faked processes and clocks."""
import importlib
import json
import os
import signal
import time

import pytest

import process_fakes

NAME = "develop-green"
START = "Mon Jan  5 10:00:00 2026"
CPU_PS = "ps -A -o pid=,ppid=,time=,comm="
STUCK = f"supervise[{NAME}]: killed-stuck — "


class World:
    """One supervised leaf: a clock that moves 30 s per poll pause, and a leaf that ends `0` after `turns` pauses."""

    def __init__(self, monkeypatch, tmp_path, run_cli, fake_processes):
        self.monkeypatch, self.tmp, self.run_cli, self.fake = monkeypatch, tmp_path, run_cli, fake_processes
        self.tdd = tmp_path / ".tdd"
        self.tdd.mkdir()
        self.log, self.rcfile = self.tdd / f"{NAME}.log", self.tdd / f"{NAME}.rc"
        self.marker = tmp_path / "lock-wait"
        self.clock, self.sleeps, self.turn, self.signals_sent = 1000, [], 0, []
        self.turns, self.rc_text = 40, b"0\n"
        self.at_launch = lambda: None
        self.on_turn = lambda turn: None
        self.on_cpu_read = lambda: None
        self.cpu_rows = []
        self.kill_zero = lambda pid: None
        self.lstart = lambda line, **_: (0, f"{START}\n", "")
        self.ends_at_once = False

    def pause(self, seconds):
        if seconds == 0:
            return
        self.sleeps.append(seconds)
        self.clock += 30
        self.turn += 1
        assert self.turn < 500, "the leaf never ended"
        self.on_turn(self.turn)
        if self.turn == self.turns:
            self.rcfile.write_bytes(self.rc_text)

    def kill(self, pid, sig):
        if sig == 0:
            self.kill_zero(pid)
        else:
            self.signals_sent.append((pid, sig))

    def run(self, argv=(NAME, "true"), **env):
        for key in list(os.environ):
            if key.startswith(("VERI_", "PYTEST_LEG_")):
                self.monkeypatch.delenv(key)
        settings = {"VERI_TIMEOUT": "100000", "VERI_HEARTBEAT": "100000", "VERI_TOOL_IDLE": "100000",
                    "VERI_STUCK_RETRIES": "0", "VERI_KILL_POLL": "0",
                    "PYTEST_LEG_LOCK_WAIT_MARKER": str(self.marker), **env}
        for key, value in settings.items():
            self.monkeypatch.setenv(key, value)

        def launch(line, **_):
            self.at_launch()
            return (0, "", "") if self.ends_at_once else process_fakes.HANGS

        def cpu(line, **_):
            self.on_cpu_read()
            return 0, "".join(f"{row}\n" for row in self.cpu_rows), ""

        self.monkeypatch.setattr(process_fakes.FakePopen, "wait", lambda popen, timeout=None: 0)
        self.fake.answers({"sh -c": launch, CPU_PS: cpu, "ps -o lstart= -p": lambda line, **kw: self.lstart(line, **kw)},
                          default=(0, "", ""))
        self.monkeypatch.setattr(time, "time", lambda: float(self.clock))
        self.monkeypatch.setattr(time, "clock_gettime", lambda _id: float(self.clock))
        self.monkeypatch.setattr(time, "sleep", self.pause)
        self.monkeypatch.setattr(os, "kill", self.kill)
        self.monkeypatch.setattr(os, "killpg", lambda pgid, sig: self.signals_sent.append((pgid, sig)))
        supervise = importlib.import_module("veri.supervise")
        self.monkeypatch.setattr(importlib.import_module("veri.launch_gates"), "answered", lambda *_: None)
        self.code, self.out, self.err = self.run_cli(supervise, list(argv), cwd=self.tmp)
        return self

    def said(self):
        """The one stderr line saying how the leaf ended."""
        prefixes = tuple(f"supervise[{NAME}]: {status}" for status in ("success", "failure", "killed-"))
        lines = [line for line in self.err.split("\n") if line.startswith(prefixes)]
        assert len(lines) == 1, self.err
        return lines[0]

    def assert_crashed(self, error):
        """An exception escaped: exit 2, one stderr line naming it, no `.exit` file and no exit event."""
        (line,) = [line for line in self.err.split("\n") if line.startswith("supervise.sh: ")]
        assert (self.code, line.startswith(f"supervise.sh: {error}")) == (2, True), self.err
        assert not (self.tdd / f"{NAME}.exit").exists()
        assert self.events("exit") == []

    def events(self, kind):
        records = [json.loads(line) for line in (self.tdd / "events.jsonl").read_bytes().split(b"\n") if line]
        return [record for record in records if record["event"] == kind]

    def exit_record(self):
        (record,) = self.events("exit")
        exit_file = (self.tdd / f"{NAME}.exit").read_text()
        return self.code, exit_file, record["status"], record.get("cause"), record["secs"]


@pytest.fixture
def world(monkeypatch, tmp_path, run_cli, fake_processes):
    handlers = {sig: signal.getsignal(sig) for sig in (signal.SIGTERM, signal.SIGINT, signal.SIGHUP)}
    yield World(monkeypatch, tmp_path, run_cli, fake_processes)
    for sig, handler in handlers.items():
        signal.signal(sig, handler)


@pytest.mark.parametrize("env, paused", [
    ({}, 1.0), ({"VERI_POLL": ""}, 1.0), ({"VERI_POLL": "5"}, 5.0), ({"VERI_POLL": "0.25"}, 0.25),
    ({"VERI_POLL": " 2 "}, 2.0),
], ids=["unset", "empty", "whole", "fraction", "spaced"])
def test_the_pause_between_polls_is_veri_poll_and_one_second_when_unset_or_empty(world, env, paused):
    world.turns = 3
    world.run(**env)

    assert (world.sleeps, world.code, world.said()) == ([paused] * 3, 0, f"supervise[{NAME}]: success")


@pytest.mark.parametrize("value", [" ", "soon"])
def test_a_veri_poll_that_is_no_number_is_said_on_stderr_at_every_turn_and_nothing_is_slept(world, value):
    reads = []

    def read():
        reads.append(1)
        if len(reads) == 3:
            world.rcfile.write_text("0\n")

    world.on_cpu_read = read
    world.run(VERI_POLL=value)

    complaint = f"sleep: invalid time interval '{value}'\n"
    assert (world.sleeps, world.code, world.err.count(complaint)) == ([], 0, 3)


def use(ident="t1", name="Bash", tool_input=None, **extra):
    block = {"type": "tool_use", "id": ident, "name": name,
             "input": {"command": "make test"} if tool_input is None else tool_input}
    return {"type": "assistant", "message": {"content": [{**block, **extra}]}}


def result(ident="t1"):
    return {"type": "user", "message": {"content": [{"type": "tool_result", "tool_use_id": ident}]}}


def progress(ident="t1", secs=45):
    return {"type": "tool_progress", "parent_tool_use_id": ident, "elapsed_time_seconds": secs}


def encoded(*records):
    return b"".join((r if isinstance(r, bytes) else json.dumps(r).encode()) + b"\n" for r in records)


def stuck_over(world, data, **env):
    world.at_launch = lambda: world.log.write_bytes(data)
    world.run(**{"VERI_TIMEOUT": "60", **env})
    return world


def bare(ident="t1"):
    block = {"type": "tool_use", "id": ident}
    return {"message": {"content": [block]}}


IN_FLIGHT = {
    "no log lines": (encoded(), None),
    "a call": (encoded(use()), "Bash: make test (0s)"),
    "the latest progress of the call": (encoded(use(), progress(secs=10), progress(secs=45)), "Bash: make test (45s)"),
    "progress read before the call": (encoded(progress(secs=7), use()), "Bash: make test (7s)"),
    "progress of another call": (encoded(use(), progress("other")), "Bash: make test (0s)"),
    "progress with no elapsed time": (
        encoded(use(), progress(), {"type": "tool_progress", "parent_tool_use_id": "t1"}), "Bash: make test (0s)"),
    "elapsed time that is no number": (encoded(use(), progress(secs="soon")), "Bash: make test (soons)"),
    "answered": (encoded(use(), result()), None),
    "answered before it was called": (encoded(result(), use()), None),
    "only the last call counts": (encoded(use("a"), use("b"), result("b")), None),
    "an earlier answered call": (
        encoded(use("a"), result("a"), use("b", "Read", {"file_path": "x"})), "Read (0s)"),
    "a command that is no string": (encoded(use(tool_input={"command": ["ls"]})), "Bash (0s)"),
    "an input that is no object": (encoded(use(tool_input="ls")), "Bash (0s)"),
    "an empty command": (encoded(use(tool_input={"command": ""})), "Bash:  (0s)"),
    "the first line of a command": (encoded(use(tool_input={"command": "ls\nrm x"})), "Bash: ls (0s)"),
    "a long command": (encoded(use(tool_input={"command": "a" * 121})), "Bash: " + "a" * 120 + "… (0s)"),
    "no name": (encoded(bare()), "None (0s)"),
    "no id and a result with no id": (
        encoded(bare(None), {"message": {"content": [{"type": "tool_result"}]}}), None),
    "no id and progress with no parent": (
        encoded(bare(None), {"type": "tool_progress", "elapsed_time_seconds": 3}), "None (3s)"),
    "lines that are not JSON": (encoded(use(), b"not json", b"", b"{"), "Bash: make test (0s)"),
    "records that are not objects": (encoded(use(), b"[1]", b"3", b'"x"', b"null"), "Bash: make test (0s)"),
    "messages that are not objects": (
        encoded(use(), {"message": "text"}, {"message": [1]}, {"message": None}, {"message": 5}),
        "Bash: make test (0s)"),
    "content that is no list": (
        encoded(use(), {"message": {"content": "text"}}, {"message": {"content": {"type": "tool_result"}}},
                {"message": {}}), "Bash: make test (0s)"),
    "blocks that are not objects": (
        encoded({"message": {"content": ["x", 1, None, use()["message"]["content"][0]]}}), "Bash: make test (0s)"),
    "a call inside a progress record": (encoded({**use(), "type": "tool_progress"}), None),
    "a last line with no newline": (encoded(use()).rstrip(b"\n"), "Bash: make test (0s)"),
    "bytes that are not UTF-8": (
        encoded(b'{"message": {"content": [{"type": "tool_use", "name": "B\xff"}]}}'), "B\ufffd (0s)"),
    "an escaped U+2028 in a string": (encoded(use(note="a\u2028b")), "Bash: make test (0s)"),
    "a raw U+2028 in a string of the call": (
        encoded(json.dumps(use(note="a\u2028b"), ensure_ascii=False).encode()), None),
    "a raw U+2028 in a string of the result": (
        encoded(use(), json.dumps({**result(), "note": "a\u2028b"}, ensure_ascii=False).encode()),
        "Bash: make test (0s)"),
}


@pytest.mark.parametrize("data, tool", IN_FLIGHT.values(), ids=IN_FLIGHT.keys())
def test_the_kill_reason_names_the_last_tool_call_of_the_log_that_has_no_result(world, data, tool):
    stuck_over(world, data)

    reason = "hard timeout 60s exceeded" + (f"; in-flight tool call {tool}" if tool else "")
    assert world.said() == STUCK + reason
    assert world.exit_record() == (2, "2\n", "2", reason, "60")


@pytest.mark.parametrize("record", [
    {"type": "tool_progress", "parent_tool_use_id": ["t1"]},
    {"message": {"content": [{"type": "tool_result", "tool_use_id": {}}]}},
], ids=["progress parent", "result id"])
def test_an_unhashable_tool_id_in_the_log_crashes_the_kill_with_a_type_error_and_no_exit_event(world, record):
    stuck_over(world, encoded(use(), record))

    world.assert_crashed("TypeError: ")
    assert "unhashable" in world.err


def test_the_retry_prompt_names_the_tool_call_in_flight_when_the_first_attempt_was_killed(world):
    prompt = world.tmp / "prompt"
    prompt.write_text("do it")
    world.at_launch = lambda: world.log.write_bytes(encoded(use(), progress()))

    world.run(argv=(NAME, "run-leaf.sh", str(prompt)), VERI_TIMEOUT="60", VERI_STUCK_RETRIES="1")

    assert (world.tdd / f"{NAME}.retry-prompt").read_text() == (
        "do it\n\nYour previous attempt was killed as stuck while this tool call was in flight: "
        "Bash: make test (45s). Do not repeat it unbounded: run one test file at a time, time-limited.\n")


def waiting_over(world, marker, **env):
    """A leaf that ends 600 s in under a 100 s hard timeout: it gets there only while the marker reads as waiting."""
    if marker is not None:
        world.at_launch = lambda: world.marker.write_bytes(marker)
    world.turns = 20
    world.run(VERI_TIMEOUT="100", **env)
    return world


def assert_waiting(world, waiting):
    if waiting:
        assert world.said() == f"supervise[{NAME}]: success"
        assert world.exit_record() == (0, "0\n", "0", None, "30")
    else:
        assert world.said() == STUCK + "hard timeout 100s exceeded"
        assert world.exit_record() == (2, "2\n", "2", "hard timeout 100s exceeded", "120")


def marker_for(first, start=None):
    return first + b"\n" + (START.encode() if start is None else start) + b"\n"


@pytest.mark.parametrize("marker, waiting", [
    (None, False),
    (b"", True),
    (b" \n\t\r\n", True),
    (marker_for(b"777"), True),
    (marker_for(b" \t777\t "), True),
    (marker_for(b"007"), True),
    (marker_for(b"777", b"  " + START.encode() + b" \r"), True),
    (marker_for(b"777") + b"more\n", True),
    (b"777\n" + START.encode(), True),
    (b"777", False),
    (b"777\n", False),
    (b"777\n  \n" + START.encode() + b"\n", False),
    (marker_for(b"777", b"Tue Jan  6 10:00:00 2026"), False),
    (marker_for(b"777", b"\xff\xfe"), False),
    (marker_for(b"0"), False),
    (marker_for(b"-777"), False),
    (marker_for(b"+777"), False),
    (marker_for(b"77 7"), False),
    (marker_for(b"777\r"), False),
    (marker_for(b"pid"), False),
    (b"\n777\n" + START.encode() + b"\n", False),
], ids=["no marker", "empty", "blank", "live waiter", "spaces and tabs round the pid", "leading zeros",
        "start line padded", "a third line", "no final newline", "no start line", "empty start line",
        "start on line three", "another start time", "start not UTF-8", "pid 0", "negative pid", "signed pid",
        "space inside pid", "CR after pid", "not a pid", "pid on line two"])
def test_only_an_empty_marker_or_one_naming_a_live_waiter_holds_the_hard_timeout(world, marker, waiting):
    waiting_over(world, marker)

    assert_waiting(world, waiting)


@pytest.mark.parametrize("error, waiting", [
    (PermissionError, True), (ProcessLookupError, False), (OSError, False), (OverflowError, False),
], ids=["not permitted", "no such process", "another OS error", "too large for kill"])
def test_the_markers_pid_is_probed_with_kill_0(world, error, waiting):
    probed = []

    def kill_zero(pid):
        probed.append(pid)
        raise error()

    world.kill_zero = kill_zero
    waiting_over(world, marker_for(b"777"))

    assert set(probed) == {777}
    assert_waiting(world, waiting)


@pytest.mark.parametrize("answer", [(1, "", ""), (0, "", "")], ids=["ps does not know the pid", "ps says nothing"])
def test_a_waiter_whose_start_time_cannot_be_read_now_is_not_waiting(world, answer):
    world.lstart = lambda line, **_: answer
    waiting_over(world, marker_for(b"777"))

    assert_waiting(world, False)


@pytest.mark.parametrize("marker", [b"777", b"777\n", b"777\n  \n"], ids=["no start line", "empty", "blank"])
def test_a_marker_with_no_start_time_is_not_waiting_even_when_ps_says_nothing_for_its_pid(world, marker):
    world.lstart = lambda line, **_: (0, "", "")
    waiting_over(world, marker)

    assert_waiting(world, False)


def test_a_start_time_recorded_in_the_callers_own_environment_still_counts_as_waiting(world):
    world.lstart = lambda line, **kw: (0, "pinned\n" if "env" in kw else f"{START}\n", "")
    waiting_over(world, marker_for(b"777"))

    assert_waiting(world, True)


def test_a_marker_that_cannot_be_read_is_not_waiting(world):
    world.at_launch = lambda: world.marker.mkdir()
    waiting_over(world, None)

    assert_waiting(world, False)
    assert f"supervise[{NAME}]: could not remove {world.marker}: " in world.err


def test_a_marker_pid_with_more_digits_than_int_takes_crashes_supervise_with_a_value_error(world):
    waiting_over(world, marker_for(b"9" * 5000))

    world.assert_crashed("ValueError: Exceeds the limit")


IDLE_ROWS = [" 4242     1   0:00.00 sh", " 4244  4242   0:01.50 bash"]


def idle_over(world, each_turn=None, turns=60, window="600", rows=None):
    """A leaf whose descendants gain no CPU, `each_turn(n)` writing its log before the turn `n` reads it."""
    world.cpu_rows = list(IDLE_ROWS if rows is None else rows)
    world.turns = turns
    if each_turn:
        world.on_turn = each_turn
    world.run(VERI_TOOL_IDLE=window)
    return world


def appending(world, data):
    def append(_turn):
        with open(world.log, "ab") as f:
            f.write(data)
    return append


def idle_reason(secs, window=600):
    return f"no descendant CPU for {secs}s (VERI_TOOL_IDLE window {window}s)"


def assert_idle_killed(world, secs=600, window=600, lived=600):
    assert world.said() == STUCK + idle_reason(secs, window)
    assert world.exit_record() == (2, "2\n", "2", idle_reason(secs, window), str(lived))


def assert_ran_to_its_end(world):
    assert world.said() == f"supervise[{NAME}]: success"


@pytest.mark.parametrize("window, secs", [("600", 600), ("590", 600), ("601", 630), ("0600", 600), ("0", 30)])
def test_a_leaf_with_no_descendant_cpu_is_killed_once_the_window_is_reached(world, window, secs):
    idle_over(world, window=window)

    assert_idle_killed(world, secs, int(window), secs)


@pytest.mark.parametrize("data", [
    b"\n", b"   \t \n", b"\r\n",
    b'{"type": "tool_progress", "heartbeat": true}\n',
    b"\n" + b'{"type": "tool_progress", "heartbeat": true}\n' + b"  \n",
    b"x",
], ids=["empty lines", "spaces and tabs", "CRLF", "heartbeats", "blanks round a heartbeat", "a line never ended"])
def test_blank_lines_heartbeats_and_an_unfinished_line_do_not_reset_the_idle_timer(world, data):
    idle_over(world, appending(world, data))

    assert_idle_killed(world)


@pytest.mark.parametrize("data", [
    b'{"type": "assistant"}\n',
    b'{"type": "tool_progress"}\n',
    b'{"type": "tool_progress", "heartbeat": "true"}\n',
    b'{"type": "system", "heartbeat": true}\n',
    b"not json\n",
    b"[1]\n",
    b"x\r",
], ids=["a record", "progress", "heartbeat as text", "another type", "not JSON", "a list", "ended by CR alone"])
def test_any_other_finished_log_line_resets_the_idle_timer(world, data):
    def each_turn(turn):
        appending(world, data)(turn)
        if data.endswith(b"\r") and turn % 2:
            appending(world, b"\n")(turn)

    idle_over(world, each_turn)

    assert_ran_to_its_end(world)


def test_the_idle_window_restarts_at_the_turn_that_reads_a_new_line(world):
    def each_turn(turn):
        if turn == 10:
            appending(world, b"{}\n")(turn)

    idle_over(world, each_turn)

    assert_idle_killed(world, lived=900)


def test_a_log_line_already_read_does_not_reset_the_idle_timer_again(world):
    world.at_launch = lambda: world.log.write_bytes(b"{}\n")

    idle_over(world)

    assert_idle_killed(world)


def test_a_log_rewritten_shorter_is_read_again_from_its_start(world):
    def each_turn(turn):
        if turn == 1:
            world.log.write_bytes(b'{"type": "assistant", "pad": "xxxxxxxx"}\n')
        if turn == 10:
            world.log.write_bytes(b"{}\n")

    idle_over(world, each_turn)

    assert_idle_killed(world, lived=900)


@pytest.mark.parametrize("cpu", [lambda turn: f"0:{turn:02d}.00", lambda turn: f"0:{59 - turn:02d}.00"],
                         ids=["rising", "falling"])
def test_descendant_cpu_that_changes_resets_the_idle_timer(world, cpu):
    def each_turn(turn):
        world.cpu_rows = [IDLE_ROWS[0], f" 4244  4242   {cpu(turn % 60)} bash"]

    idle_over(world, each_turn, turns=50)

    assert_ran_to_its_end(world)


def test_a_leaf_with_no_descendants_to_read_is_never_killed_as_idle(world):
    idle_over(world, rows=[IDLE_ROWS[0]])

    assert_ran_to_its_end(world)


def ended_with(world, rc_bytes):
    world.turns, world.rc_text = 1, rc_bytes
    world.run()
    return world


@pytest.mark.parametrize("text, status, code", [
    (b"0\n", "success", 0), (b"0", "success", 0), (b"0\n\n\n", "success", 0), (b"0\r\n", "success", 0),
    (b"0\r", "success", 0), (b"1\n", "failure", 1), (b"2\n", "failure", 2), (b"143\n", "failure", 1),
    (b" 0 \n", "failure", 1), (b"0 \n", "failure", 1), (b" 0\n", "failure", 1), (b"0\t\n", "failure", 1),
    (b"\n0\n", "failure", 1), (b"00\n", "failure", 1), (b"", "failure", 1), (b" 2 \n", "failure", 1),
])
def test_the_exit_code_file_means_success_only_when_it_is_0_and_trailing_newlines(world, text, status, code):
    ended_with(world, text)

    assert world.said() == f"supervise[{NAME}]: {status}"
    assert world.exit_record() == (code, f"{code}\n", str(code), None, "30")


def test_an_exit_code_file_that_is_not_utf_8_crashes_supervise_with_a_decode_error(world):
    ended_with(world, b"\xff\n")

    world.assert_crashed("UnicodeDecodeError: ")


def assert_killed_external(world):
    assert world.said() == f"supervise[{NAME}]: killed-external — killed-external"
    assert world.exit_record() == (2, "2\n", "2", "killed-external", "0")


def test_a_leaf_that_ended_leaving_no_exit_code_file_is_killed_external(world):
    world.ends_at_once = True
    world.run()

    assert_killed_external(world)
    assert world.sleeps == []


def test_an_exit_code_path_that_is_a_directory_counts_as_no_exit_code_file(world):
    world.ends_at_once = True
    world.at_launch = lambda: world.rcfile.mkdir()
    world.run()

    assert_killed_external(world)


def test_the_exit_code_file_of_a_leaf_that_has_ended_answers_for_it(world):
    world.ends_at_once = True
    world.at_launch = lambda: world.rcfile.write_text("1\n")
    world.run()

    assert world.said() == f"supervise[{NAME}]: failure"
    assert world.code == 1


def test_the_exit_code_file_of_a_leaf_still_running_ends_the_watch(world):
    world.at_launch = lambda: world.rcfile.write_text("0\n")
    world.run()

    assert (world.said(), world.sleeps, world.signals_sent) == (f"supervise[{NAME}]: success", [], [])


def test_an_exit_code_file_written_as_the_leaf_is_polled_is_read_on_the_next_turn(world):
    def poll(popen):
        world.rcfile.write_text("0\n")
        return 0

    world.monkeypatch.setattr(process_fakes.FakePopen, "poll", poll)
    world.run()

    assert (world.said(), world.sleeps) == (f"supervise[{NAME}]: success", [1.0])
