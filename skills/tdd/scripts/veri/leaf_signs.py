"""The signs that tell whether a running leaf is stuck."""
import collections
import contextlib
import json
import os
import re

import tunables
from pid_file import same_start

TYPE_KEY = "type"

Reading = collections.namedtuple("Reading", "at cpu")


def poll_interval():
    return tunables.read("VERI_POLL", unless_empty="1")


def _log_entries(text):
    for line in text.splitlines():
        try:
            record = json.loads(line)
            if record.get(TYPE_KEY) == "tool_progress":
                progress, content = record, ()
            else:
                progress, content = None, record["message"]["content"]
            blocks = iter(content)
        except (AttributeError, KeyError, TypeError, ValueError):
            continue
        yield progress, (block for block in blocks if isinstance(block, dict))


def _find_open_call(entries):
    last, results, elapsed = None, set(), {}
    for progress, blocks in entries:
        if progress is not None:
            elapsed[progress.get("parent_tool_use_id")] = progress.get("elapsed_time_seconds", 0)
        for block in blocks:
            kind = block.get(TYPE_KEY)
            if kind == "tool_use":
                last = block
            elif kind == "tool_result":
                results.add(block.get("tool_use_id"))
    if last is None or last.get("id") in results:
        return None
    return last, elapsed.get(last.get("id"), 0)


def _label(call, head_of):
    name = f"{call.get('name')}"
    tool_input = call.get("input")
    if isinstance(tool_input, dict) and isinstance(tool_input.get("command"), str):
        return f"{name}: {head_of(tool_input['command'])}"
    return name


def open_tool_call(text, head_of):
    found = _find_open_call(_log_entries(text))
    if found is None:
        return None
    call, seconds = found
    return f"{_label(call, head_of)} ({seconds}s)"


def lock_waited(marker):
    try:
        with open(marker, newline="", errors="replace") as f:
            text = f.read()
    except OSError:
        return False
    if not text.encode().strip():
        return True
    lines = text.split("\n")
    first = lines[0].strip(" \t")
    if not re.fullmatch(r"[0-9]+", first):
        return False
    pid = int(first)
    if pid < 1 or len(lines) < 2:
        return False
    try:
        with contextlib.suppress(PermissionError):
            os.kill(pid, 0)
    except (OSError, OverflowError):
        return False
    started = lines[1].strip()
    return bool(started) and same_start(started, pid)


def tool_idleness(seen, reading, lines, window, old_window=None):
    if not isinstance(reading, Reading):
        reading, lines, window = Reading(reading, lines), window, old_window
    if reading.cpu is None or reading.cpu != seen[1] or any(line.strip() for line in lines):
        return tuple(reading), ""
    if reading.at - seen[0] < window:
        return seen, ""
    return seen, f"no descendant CPU for {reading.at - seen[0]}s (VERI_TOOL_IDLE window {window}s)"


def leaf_end(leaf, rcfile):
    if os.path.isfile(rcfile):
        with open(rcfile) as f:
            rc = f.read().rstrip("\n")
        return "success" if rc == "0" else "failure", "", rc
    if leaf.poll() is None or os.path.isfile(rcfile):
        return None
    return "killed-external", "killed-external", "0"
