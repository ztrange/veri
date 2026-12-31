"""When a running leaf is stuck: its clocks, its stream log, and the watch loop that kills it."""
import json
import os
import sys
import time
from typing import NamedTuple

import event
import leaf_signs
import tunables
from awake_clock import awake_seconds, seam_or
from process_tree import descendant_starts, kill_tree, tree_cpu_seconds


class Watch(NamedTuple):
    watched: bool
    timeout: str
    heartbeat: str
    poll: str
    kill_poll: float
    tool_idle: str = "600"


class Start(NamedTuple):
    wall: str
    awake: int


def now():
    return seam_or(tunables.read("VERI_WALL_CLOCK"), lambda: str(int(time.time())))


def mtime_of(path):
    try:
        return str(int(os.stat(path).st_mtime))
    except OSError:
        return now()


def log_growth(log, offset):
    try:
        with open(log, "rb") as f:
            if os.fstat(f.fileno()).st_size < offset:
                offset = 0
            f.seek(offset)
            data = f.read()
    except OSError:
        return [], offset
    end = data.rfind(b"\n") + 1
    return data[:end].splitlines(), offset + end


def heartbeat_line(line):
    try:
        record = json.loads(line)
    except ValueError:
        return False
    if not isinstance(record, dict):
        return False
    return record.get(leaf_signs.TYPE_KEY) == "tool_progress" and record.get("heartbeat") is True


TOOL_COMMAND_LIMIT = 120


def command_head(command):
    """A command's first line, cut to TOOL_COMMAND_LIMIT characters with a trailing `…` when longer."""
    first = (command.splitlines() or [""])[0]
    return first if len(first) <= TOOL_COMMAND_LIMIT else first[:TOOL_COMMAND_LIMIT] + "…"


def log_in_flight_tool(log):
    """`leaf_signs.open_tool_call` over the log at `log`, None when unreadable (read_log already reports that)."""
    try:
        with open(log, "rb") as f:
            return leaf_signs.open_tool_call(f.read().decode("utf-8", errors="replace"), command_head)
    except OSError:
        return None


def pause(poll):
    try:
        secs = float(poll)
    except ValueError:
        print(f"sleep: invalid time interval '{poll}'", file=sys.stderr)
        return
    time.sleep(secs)


class Clocks:
    """One attempt's kill windows: hard timeout, log silence, idle tool, and the lock wait that shifts all three."""

    def __init__(self, log, waitfile, watch, start):
        t0, a0 = start
        self.log, self.waitfile, self.watch = log, waitfile, watch
        self.a0, self.prev_t, self.prev_a = a0, int(t0), a0
        self.seen_at = int(t0)
        self.tool_idle = int(watch.tool_idle, 10)
        self.idle_since, self.last_cpu, self.log_offset = a0, None, 0
        if watch.watched:
            self.last_m = mtime_of(log)

    def lock_wait(self, t, a):
        """Takes a suspension off the silence window and a wait for the full-run lock off all three."""
        self.seen_at += (t - self.prev_t) - (a - self.prev_a)
        if leaf_signs.lock_waited(self.waitfile):
            self.a0 += a - self.prev_a
            self.idle_since += a - self.prev_a
            self.seen_at += a - self.prev_a
        self.prev_t, self.prev_a = t, a

    def hard_timeout(self, a):
        timeout = self.watch.timeout
        return f"hard timeout {timeout}s exceeded" if a - self.a0 >= int(timeout, 10) else ""

    def log_silence(self, t):
        heartbeat = self.watch.heartbeat
        m = mtime_of(self.log)
        if m != self.last_m:
            self.last_m, self.seen_at = m, t
        silence = t - self.seen_at
        return f"no heartbeat for {silence}s (window {heartbeat}s)" if silence > int(heartbeat, 10) else ""

    def stuck_reason(self, t, a, pid):
        """Why this turn kills the leaf, or "": the hard timeout first; an idle tool outranks a silent log."""
        if reason := self.hard_timeout(a):
            return reason
        if not self.watch.watched:
            return ""
        silent = self.log_silence(t)
        cpu = tree_cpu_seconds(pid)
        lines, self.log_offset = log_growth(self.log, self.log_offset)
        output = next((line for line in lines if line.strip() and not heartbeat_line(line)), b"")
        (self.idle_since, self.last_cpu), idle = leaf_signs.tool_idleness(
            (self.idle_since, self.last_cpu), leaf_signs.Reading(a, cpu), [output], self.tool_idle)
        return idle or silent


def kill_stuck(launch, leaf, reason):
    """Kills the stuck leaf's tree; `reason`, with the tool call its log then shows in flight."""
    kill_tree(leaf, launch.watch.kill_poll)
    tool = log_in_flight_tool(launch.log)
    return f"{reason}; in-flight tool call {tool}" if tool else reason


def watch_leaf(holder, launch, leaf, clocks, alive_every=None):
    """Turn by turn until the leaf ends or is killed as stuck: (status, reason, rc)."""
    if alive_every is None:
        leaf, clocks, alive_every = holder.leaf, leaf, clocks
    alive_at, scanned_at = clocks.a0, None
    while True:
        if ended := leaf_signs.leaf_end(leaf, launch.rcfile):
            return ended
        t, a = int(now()), awake_seconds()
        clocks.lock_wait(t, a)
        if reason := clocks.stuck_reason(t, a, leaf.pid):
            return "killed-stuck", kill_stuck(launch, leaf, reason), "0"
        if alive_every and a - alive_at >= alive_every:
            alive_at += alive_every
            event.mark_at(event.RunPlace("", event.context(os.environ)), "run-alive", (f"name={launch.name}",))
        if a != scanned_at:
            holder.seen.update(descendant_starts(leaf.pid))
            scanned_at = a
        pause(launch.watch.poll)
