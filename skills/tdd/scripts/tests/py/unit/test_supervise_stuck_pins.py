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


def encoded(*records):
    return b"".join((r if isinstance(r, bytes) else json.dumps(r).encode()) + b"\n" for r in records)


def stuck_over(world, data, **env):
    world.at_launch = lambda: world.log.write_bytes(data)
    world.run(**{"VERI_TIMEOUT": "60", **env})
    return world


IN_FLIGHT = {
    "bytes that are not UTF-8": (
        encoded(b'{"message": {"content": [{"type": "tool_use", "name": "B\xff"}]}}'), "B\ufffd (0s)"),
}


@pytest.mark.parametrize("data, tool", IN_FLIGHT.values(), ids=IN_FLIGHT.keys())
def test_the_kill_reason_names_the_last_tool_call_of_the_log_that_has_no_result(world, data, tool):
    stuck_over(world, data)

    reason = "hard timeout 60s exceeded" + (f"; in-flight tool call {tool}" if tool else "")
    assert world.said() == STUCK + reason
    assert world.exit_record() == (2, "2\n", "2", reason, "60")
