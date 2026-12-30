"""The signs that tell whether a running leaf is stuck."""
import json

import tunables


def poll_interval():
    return tunables.read("VERI_POLL", unless_empty="1")


def open_tool_call(text, head_of):
    for line in text.splitlines():
        for block in json.loads(line)["message"]["content"]:
            if block["type"] == "tool_use":
                call = block
    return f"{call['name']} (0s)"
