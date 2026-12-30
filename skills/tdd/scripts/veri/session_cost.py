"""session-cost.sh's logic, run in-process."""
if __name__ == "__main__": __import__("runpy").run_path(__import__("sys").path[0] + "/pycache_prefix.py")
import itertools
import json
import os
import re
import shlex
import sys
import time

import entry
import git
import github_outage
import journal_files
import redaction
import run_dir
import run_records
from metrics import priced_turns

USAGE = "usage: session-cost.sh (the Stop hook payload on stdin)"
PREFIX = "session-cost.sh: "
OPERATORS = ";&|()\n"
LAUNCHERS = {"detach-leaf.sh"}
SESSION_ID = "session_id"


def ran_conductor(command):
    """The issue numbers `command` runs `run-conductor.sh` on, as the command word of a shell command,
    or after the launchers that run their arguments as one."""
    lexer = shlex.shlex(command, posix=True, punctuation_chars=OPERATORS)
    lexer.whitespace = " \t\r"
    lexer.whitespace_split = True
    try:
        words = list(lexer)
    except ValueError:  # an unterminated quote: the shell refuses to run it, so it ran no conductor
        return []
    numbers, at_command = [], True
    for word, following in itertools.pairwise(words):
        name = os.path.basename(word)
        if at_command and name == "run-conductor.sh" and following.isdigit():
            numbers.append(following)
        at_command = word[:1] in tuple(OPERATORS) or (at_command and name in LAUNCHERS)
    return numbers


def main(argv):
    refused = entry.no_arguments(argv, USAGE)
    if refused:
        return refused
    try:
        return append_line()
    except Exception as exc:  # a Stop hook's exit 2 would block the session (SN4)
        entry.refuse(f"no line recorded: {exc!r}", prefix=PREFIX)
        return 0


def append_line():
    payload = json.load(sys.stdin)
    with open(payload["transcript_path"]) as lines:
        rows = [json.loads(line) for line in lines]
    turns, _cache_read, dollars = priced_turns(rows)
    if not turns:
        return 0
    record = session_record(payload, rows, turns, dollars)
    directory = os.path.join(journal_files.veri_home(), "sessions")
    os.makedirs(directory, exist_ok=True)
    path = os.path.join(directory, payload[SESSION_ID] + ".jsonl")
    if os.path.exists(path):
        with open(path) as recorded:
            last = recorded.read().splitlines()[-1:]
        previous = json.loads(last[0]) if last else {}
        if previous.get("cost_usd") == dollars and (dollars is not None or previous.get("turns") == turns):
            return 0
    with open(path, "a") as out:
        out.write(json.dumps(record) + "\n")
    if record["repo"]:
        try:
            publish(payload, path)
        except Exception as exc:
            entry.refuse(f"the line was kept in the local session file and not published: {exc!r}", prefix=PREFIX)
    return 0


def session_record(payload, rows, turns, dollars):
    content = next(row["message"]["content"] for row in rows if row["type"] == "user")
    text = content if isinstance(content, str) else content[0]["text"]
    named = re.search("<command-name>(.*?)</command-name>", text)
    command = named[1] if named else text.split()[0]
    repo = "/".join(journal_files.origin_slug(payload["cwd"]) or ())
    issues = {int(number)
              for row in rows if row["type"] == "assistant"
              for block in row["message"].get("content", []) if block["type"] == "tool_use"
              for number in ran_conductor(block["input"].get("command", ""))}
    return {"event": "session-cost", "ts": int(time.time()), "session": payload[SESSION_ID],
            "command": command, "turns": turns, "cost_usd": dollars,
            "issues": ",".join(map(str, sorted(issues))), "repo": repo, "checkpoint": "stop"}


def publish(payload, path):
    main_tree = run_dir.main_tree_from_files(payload["cwd"])
    if github_outage.git_operations_down(main_tree):
        return
    name = f"{payload[SESSION_ID]}.jsonl"

    def run(*args, data=None, env=None):
        done = git.git(*args, cwd=payload["cwd"], input=data, capture_output=True, check=True,
                       env=None if env is None else {**os.environ, **env})
        return os.fsdecode(done.stdout).strip()

    redactions = redaction.redactions_for(main_tree)
    with open(path) as recorded:
        lines = [json.dumps(redaction.redact_value(json.loads(line), redactions)) + "\n" for line in recorded]
    stamp = "%d +0000" % int(time.time())
    commit = run_records.parentless_commit(run, {name: "".join(lines).encode()}, "sessions",
                                           f"session {payload[SESSION_ID]}",
                                           env={**run_records.IDENTITY, "GIT_AUTHOR_DATE": stamp,
                                                "GIT_COMMITTER_DATE": stamp})
    cloud = os.environ.get("CLAUDE_CODE_REMOTE") == "true"
    target = ("refs/heads/veri-sessions/" if cloud else "refs/veri/sessions/") + payload[SESSION_ID]
    git.network("push", "--force", "origin", f"{commit}:{target}", cwd=payload["cwd"]).check_returncode()


if __name__ == "__main__":
    entry.run(main, sys.argv[1:])
