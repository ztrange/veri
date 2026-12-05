"""session-cost.sh's logic, run in-process."""
if __name__ == "__main__": __import__("runpy").run_path(__import__("sys").path[0] + "/pycache_prefix.py")
import json
import os
import re
import sys
import time

import entry
import event
import tunables
from metrics import priced_turns

USAGE = "usage: session-cost.sh (the Stop hook payload on stdin)"


def main(argv):
    refused = entry.no_arguments(argv, USAGE)
    if refused:
        return refused
    payload = json.load(sys.stdin)
    with open(payload["transcript_path"]) as lines:
        rows = [json.loads(line) for line in lines]
    turns, _cache_read, dollars = priced_turns(rows)
    content = next(row["message"]["content"] for row in rows if row["type"] == "user")
    text = content if isinstance(content, str) else content[0]["text"]
    named = re.search("<command-name>(.*?)</command-name>", text)
    command = named[1] if named else text.split()[0]
    repo = "/".join(event.origin_slug(payload["cwd"]) or ())
    issues = {int(number)
              for row in rows if row["type"] == "assistant"
              for block in row["message"].get("content", []) if block["type"] == "tool_use"
              for number in re.findall(r'run-conductor\.sh["\']? (\d+)(?![\d>])', block["input"].get("command", ""))}
    directory = os.path.join(tunables.read("VERI_HOME", os.path.expanduser("~/.veri")), "sessions")
    os.makedirs(directory, exist_ok=True)
    record = {"event": "session-cost", "ts": int(time.time()), "session": payload["session_id"],
              "command": command, "turns": turns, "cost_usd": dollars,
              "issues": ",".join(map(str, sorted(issues))), "repo": repo, "checkpoint": "stop"}
    with open(os.path.join(directory, payload["session_id"] + ".jsonl"), "a") as out:
        out.write(json.dumps(record) + "\n")
    return 0


if __name__ == "__main__":
    entry.run(main, sys.argv[1:])
