"""The signs that tell whether a running leaf is stuck."""
import json

import tunables


def poll_interval():
    return tunables.read("VERI_POLL", unless_empty="1")


def open_tool_call(text, head_of):
    call = None
    for line in text.splitlines():
        try:
            for block in json.loads(line)["message"]["content"]:
                if isinstance(block, dict) and block.get("type") == "tool_use":
                    call = block
        except (KeyError, TypeError, ValueError):
            continue
    return None if call is None else f"{call.get('name')} (0s)"
