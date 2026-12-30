"""The conductor's journal writing: its turn lines, written off the relay's thread, and its closing usage line."""
# hazard: run-conductor's python3 may be one it refuses, so nothing here may need more than Python 3.9.
import contextlib
import os
import threading

import event
import harvest_usage
from issue_thread import run_worktree

SESSION_ID = "session_id"


def journal_turn(issue, logs, record):
    if SESSION_ID in record and os.path.isdir(run_worktree(issue)):
        log = logs[record[SESSION_ID]]
        turns = log.opened["turns"]
        log.take_assistant(record)
        if log.opened["turns"] == turns:
            return
        place = event.RunPlace(run_worktree(issue),
                               event.context({"VERI_ISSUE": issue, "VERI_ACTOR": "conductor"}))
        with contextlib.suppress(SystemExit):
            event.mark_at(place, "conductor-turn", ["session=%s" % record[SESSION_ID],
                                                    "num_turns=%d" % log.opened["turns"],
                                                    "total_cost_usd=%s" % log.opened["cost"]])


def write_after(earlier, abandoned, write):
    for writer in earlier:
        writer.join()
    if not abandoned.is_set():
        write()


def start_writer(latest, abandoned, write):
    writer = threading.Thread(target=write_after, args=(latest[:], abandoned, write))
    writer.start()
    latest[:] = [writer]


def record_conductor_usage(issue, records, first_turn):
    if records and "usage" in records[-1] and os.path.isdir(run_worktree(issue)):
        with contextlib.suppress(SystemExit):
            place = event.RunPlace(run_worktree(issue),
                                   event.context({"VERI_ISSUE": issue, "VERI_ACTOR": "conductor"}))
            pairs = harvest_usage.usage_pairs(records[-1])
            for key in ("cache_read_input_tokens", "cache_creation_input_tokens"):
                if first_turn and key in first_turn[0]:
                    pairs.append("first_turn_%s=%s" % (key, first_turn[0][key]))
            if SESSION_ID in records[-1]:
                pairs.append("session=%s" % records[-1][SESSION_ID])
            event.mark_at(place, "usage", pairs)
