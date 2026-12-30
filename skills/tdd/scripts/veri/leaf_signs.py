"""The signs that tell whether a running leaf is stuck."""
import json

import tunables


def poll_interval():
    return tunables.read("VERI_POLL", unless_empty="1")


def open_tool_call(text, head_of):
    call, answered, secs = None, set(), {}
    for line in text.splitlines():
        try:
            record = json.loads(line)
            progress = record.get("type") == "tool_progress"
            blocks = iter(() if progress else record["message"]["content"])
        except (AttributeError, KeyError, TypeError, ValueError):
            continue
        if progress:
            secs[record.get("parent_tool_use_id")] = record.get("elapsed_time_seconds", 0)
        for block in blocks:
            if isinstance(block, dict) and block.get("type") == "tool_use":
                call = block
            elif isinstance(block, dict) and block.get("type") == "tool_result":
                answered.add(block.get("tool_use_id"))
    if call is None or call.get("id") in answered:
        return None
    tool_input = call.get("input")
    command = tool_input.get("command") if isinstance(tool_input, dict) else None
    label = f"{call.get('name')}: {head_of(command)}" if isinstance(command, str) else f"{call.get('name')}"
    return f"{label} ({secs.get(call.get('id'), 0)}s)"
