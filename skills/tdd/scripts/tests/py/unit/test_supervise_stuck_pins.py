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
