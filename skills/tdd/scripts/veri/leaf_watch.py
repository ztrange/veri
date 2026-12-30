"""When a running leaf is stuck: its clocks, its stream log, and the watch loop that kills it."""
import json
import os
import re
import sys
import time
from typing import NamedTuple

import event
import leaf_signs
import tunables
from awake_clock import awake_seconds, seam_or
from pid_file import same_start
from process_tree import descendant_starts, kill_tree, tree_cpu_seconds


class Watch(NamedTuple):
    watched: bool
    timeout: str
    heartbeat: str
    poll: str
    kill_poll: float
    tool_idle: str = "600"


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
    return isinstance(record, dict) and record.get("type") == "tool_progress" and record.get("heartbeat") is True


TOOL_COMMAND_LIMIT = 120


def command_head(command):
    """A command's first line, cut to TOOL_COMMAND_LIMIT characters with a trailing `…` when longer."""
    first = (command.splitlines() or [""])[0]
    return first if len(first) <= TOOL_COMMAND_LIMIT else first[:TOOL_COMMAND_LIMIT] + "…"


def in_flight_tool(text):
    """The last `tool_use` in a stream log with no `tool_result` after it, as `<name>: <command_head> (<secs>s)`, else
    None."""
    call, answered, secs = None, set(), {}
    for line in text.splitlines():
        try:
            record = json.loads(line)
        except ValueError:
            continue
        if not isinstance(record, dict):
            continue
        if record.get("type") == "tool_progress":
            secs[record.get("parent_tool_use_id")] = record.get("elapsed_time_seconds", 0)
            continue
        message = record.get("message")
        content = message.get("content") if isinstance(message, dict) else None
        for block in content if isinstance(content, list) else []:
            if isinstance(block, dict) and block.get("type") == "tool_use":
                call = block
            elif isinstance(block, dict) and block.get("type") == "tool_result":
                answered.add(block.get("tool_use_id"))
    if call is None or call.get("id") in answered:
        return None
    tool_input = call.get("input")
    command = tool_input.get("command") if isinstance(tool_input, dict) else None
    label = f"{call.get('name')}: {command_head(command)}" if isinstance(command, str) else f"{call.get('name')}"
    return f"{label} ({secs.get(call.get('id'), 0)}s)"


def log_in_flight_tool(log):
    """`leaf_signs.open_tool_call` over the log at `log`, None when it cannot be read (read_log already reports that)."""
    try:
        with open(log, "rb") as f:
            return leaf_signs.open_tool_call(f.read().decode("utf-8", errors="replace"), command_head)
    except OSError:
        return None


def poll_setting():
    return tunables.read("VERI_POLL", unless_empty="1")


def pause(poll):
    try:
        secs = float(poll)
    except ValueError:
        print(f"sleep: invalid time interval '{poll}'", file=sys.stderr)
        return
    time.sleep(secs)


def lock_waiting(marker):
    """Whether the lock-wait marker at <marker> says a pytest leg is waiting for the full-run lock (#3989).

    An empty marker (an older leg's) does; one naming a pid of at least 1 does only while that pid answers `kill 0`
    under the start time on its line 2, as `pid_file.same_start` compares it, both lines taken from the one read, so a
    marker removed after it is judged by what was read and never raises (#4415). A missing, unreadable or malformed
    one, pid 0, or one whose waiter's start time was not recorded or cannot be read now, does not, so a leaf's timers
    run."""
    try:
        with open(marker, "rb") as f:
            text = f.read()
    except OSError:
        return False
    if not text.strip():
        return True
    lines = text.split(b"\n")
    first = lines[0].strip(b" \t")
    pid = int(first) if re.fullmatch(rb"[0-9]+", first) else 0
    if pid < 1:
        return False
    try:
        os.kill(pid, 0)
    except PermissionError:
        pass
    except (OSError, OverflowError):
        return False
    started = (lines[1:2] or [b""])[0].decode(errors="replace").strip()
    return bool(started) and same_start(started, pid)


class Clocks:
    """One attempt's kill windows: hard timeout, log silence, idle tool, and the lock wait that shifts all three."""

    def __init__(self, log, waitfile, watch, t0, a0):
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

    def idle_tool(self, a, pid):
        cpu = tree_cpu_seconds(pid)
        lines, self.log_offset = log_growth(self.log, self.log_offset)
        streamed = any(line.strip() and not heartbeat_line(line) for line in lines)
        if cpu is None or cpu != self.last_cpu or streamed:
            self.idle_since, self.last_cpu = a, cpu
        elif a - self.idle_since >= self.tool_idle:
            return f"no descendant CPU for {a - self.idle_since}s (VERI_TOOL_IDLE window {self.tool_idle}s)"
        return ""

    def stuck_reason(self, t, a, pid):
        """Why this turn kills the leaf, or "": the hard timeout first; an idle tool outranks a silent log."""
        if reason := self.hard_timeout(a):
            return reason
        if not self.watch.watched:
            return ""
        silent = self.log_silence(t)
        cpu = tree_cpu_seconds(pid)
        lines, self.log_offset = log_growth(self.log, self.log_offset)
        output = (line for line in lines if not heartbeat_line(line))
        (self.idle_since, self.last_cpu), idle = leaf_signs.tool_idleness(
            (self.idle_since, self.last_cpu), a, cpu, output, self.tool_idle)
        return idle or silent


def how_it_ended(leaf, rcfile):
    """(status, reason, rc) of a leaf that has ended, else None; the exit-code file is read before the leaf is
    polled."""
    if os.path.isfile(rcfile):
        with open(rcfile) as f:
            rc = f.read().rstrip("\n")
        return "success" if rc == "0" else "failure", "", rc
    if leaf.poll() is not None and not os.path.isfile(rcfile):
        return "killed-external", "killed-external", "0"
    return None


def kill_stuck(launch, leaf, reason):
    """Kills the stuck leaf's tree; `reason`, with the tool call its log then shows in flight."""
    kill_tree(leaf, launch.watch.kill_poll)
    tool = log_in_flight_tool(launch.log)
    return f"{reason}; in-flight tool call {tool}" if tool else reason


def watch_leaf(holder, launch, leaf, clocks, alive_every):
    """Turn by turn until the leaf ends or is killed as stuck: (status, reason, rc)."""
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
