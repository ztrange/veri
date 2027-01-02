"""In-process cases for veri/restart_conductor.py: the bail after the last extra launch."""
import importlib
import json

from restart_conductor_support import (
    growth_knob,  # noqa: F401
    no_run_conductor_processes,  # noqa: F401
    recorded_signal_handlers,  # noqa: F401
)


def test_6162_when_the_last_extra_launch_also_ends_on_an_api_error_with_no_turn_done_one_system_killed_external_bail_is_written_to_the_runs_events_log(tmp_path, run_cli, monkeypatch):
    restart_conductor = importlib.import_module("veri.restart_conductor")
    (tmp_path / ".tdd").mkdir()
    log = tmp_path / ".tdd" / "conductor-7.log"
    events = tmp_path / ".tdd" / "wt" / "7" / ".tdd" / "events.jsonl"
    init = {"type": "system", "subtype": "init"}
    def usage(n):
        return {"type": "assistant", "message": {"id": f"m{n}", "usage": {"input_tokens": n, "cache_read_input_tokens": 0, "cache_creation_input_tokens": 0}}}
    refused = {"type": "result", "subtype": "success", "is_error": True, "num_turns": 1, "terminal_reason": "api_error",
               "usage": {"input_tokens": 0, "output_tokens": 0},
               "result": "Authentication error · Claude Code isn't signed in inside this container"}
    def append(records):
        with open(log, "a") as f:
            f.write("".join(json.dumps(r) + "\n" for r in records))
    append([init, usage(1000), usage(60500)])
    live_reads = [2, 2, 2, 2]
    launches = []

    def conductor_alive(run):
        current = len(launches)
        if current < len(live_reads) and live_reads[current]:
            live_reads[current] -= 1
            return True
        return False

    def detach_leaf(run):
        launches.append(run)
        append([init, refused])

    monkeypatch.setattr(restart_conductor, "conductor_alive", conductor_alive, raising=False)
    monkeypatch.setattr(restart_conductor, "run_state", lambda run: "✅ Done" if launches else "stopped", raising=False)
    monkeypatch.setattr(restart_conductor, "stop_run", lambda mode, run: None, raising=False)
    monkeypatch.setattr(restart_conductor, "detach_leaf", detach_leaf, raising=False)
    monkeypatch.setattr(restart_conductor, "sleep", lambda seconds: None, raising=False)

    code, out, err = run_cli(restart_conductor, ["7"], cwd=tmp_path)

    lines = [json.loads(line) for line in events.read_text().splitlines()] if events.exists() else []
    bails = [(e.get("cause"), e.get("classification")) for e in lines if e.get("event") == "bail"]
    assert bails == [("killed-external", "system")], (out, err)


def test_6162_the_bail_after_the_last_extra_launch_labels_the_issue_bailed_with_no_state_label_issue_in_the_environment(tmp_path, run_cli, monkeypatch):
    restart_conductor = importlib.import_module("veri.restart_conductor")
    github = importlib.import_module("github")
    (tmp_path / ".tdd").mkdir()
    log = tmp_path / ".tdd" / "conductor-7.log"
    init = {"type": "system", "subtype": "init"}
    def usage(n):
        return {"type": "assistant", "message": {"id": f"m{n}", "usage": {"input_tokens": n, "cache_read_input_tokens": 0, "cache_creation_input_tokens": 0}}}
    refused = {"type": "result", "subtype": "success", "is_error": True, "num_turns": 1, "terminal_reason": "api_error",
               "usage": {"input_tokens": 0, "output_tokens": 0},
               "result": "Authentication error · Claude Code isn't signed in inside this container"}
    def append(records):
        with open(log, "a") as f:
            f.write("".join(json.dumps(r) + "\n" for r in records))
    append([init, usage(1000), usage(60500)])
    live_reads = [2, 2, 2, 2]
    launches = []
    labels = []

    def conductor_alive(run):
        current = len(launches)
        if current < len(live_reads) and live_reads[current]:
            live_reads[current] -= 1
            return True
        return False

    def detach_leaf(run):
        launches.append(run)
        append([init, refused])

    monkeypatch.delenv("VERI_STATE_LABEL_ISSUE", raising=False)
    monkeypatch.setattr(github, "gh_label_exists", lambda label: True)
    monkeypatch.setattr(github, "gh_issue_add_label", lambda issue, label: labels.append(("add", issue, label)))
    monkeypatch.setattr(github, "gh_issue_remove_label", lambda issue, label: labels.append(("remove", issue, label)))
    monkeypatch.setattr(github, "gh_issue_comment", lambda issue, body: None)
    monkeypatch.setattr(restart_conductor, "conductor_alive", conductor_alive, raising=False)
    monkeypatch.setattr(restart_conductor, "run_state", lambda run: "✅ Done" if launches else "stopped", raising=False)
    monkeypatch.setattr(restart_conductor, "stop_run", lambda mode, run: None, raising=False)
    monkeypatch.setattr(restart_conductor, "detach_leaf", detach_leaf, raising=False)
    monkeypatch.setattr(restart_conductor, "sleep", lambda seconds: None, raising=False)

    code, out, err = run_cli(restart_conductor, ["7"], cwd=tmp_path)

    assert labels == [("add", "7", "bailed"), ("remove", "7", "pr-ready")], (out, err)


def test_6162_after_the_bail_one_bailed_comment_quotes_the_error_of_the_last_launch(tmp_path, run_cli, monkeypatch):
    restart_conductor = importlib.import_module("veri.restart_conductor")
    github = importlib.import_module("github")
    (tmp_path / ".tdd").mkdir()
    log = tmp_path / ".tdd" / "conductor-7.log"
    events = tmp_path / ".tdd" / "wt" / "7" / ".tdd" / "events.jsonl"
    init = {"type": "system", "subtype": "init"}
    def usage(n):
        return {"type": "assistant", "message": {"id": f"m{n}", "usage": {"input_tokens": n, "cache_read_input_tokens": 0, "cache_creation_input_tokens": 0}}}
    def refused(error):
        return {"type": "result", "subtype": "success", "is_error": True, "num_turns": 1, "terminal_reason": "api_error",
                "usage": {"input_tokens": 0, "output_tokens": 0}, "result": error}
    errors = ["Authentication error · first launch refused", "Authentication error · second launch refused",
              "Authentication error · third launch refused"]
    def append(records):
        with open(log, "a") as f:
            f.write("".join(json.dumps(r) + "\n" for r in records))
    append([init, usage(1000), usage(60500)])
    live_reads = [2, 2, 2, 2]
    launches = []
    comments = []

    def conductor_alive(run):
        current = len(launches)
        if current < len(live_reads) and live_reads[current]:
            live_reads[current] -= 1
            return True
        return False

    def detach_leaf(run):
        append([init, refused(errors[len(launches)])])
        launches.append(run)

    def gh_issue_comment(issue, body):
        comments.append((issue, body, events.exists() and '"bail"' in events.read_text()))
        return "https://example.test/comment"

    monkeypatch.setattr(github, "gh_label_exists", lambda label: True)
    monkeypatch.setattr(github, "gh_issue_add_label", lambda issue, label: None)
    monkeypatch.setattr(github, "gh_issue_remove_label", lambda issue, label: None)
    monkeypatch.setattr(github, "gh_issue_comment", gh_issue_comment)
    monkeypatch.setattr(restart_conductor, "conductor_alive", conductor_alive, raising=False)
    monkeypatch.setattr(restart_conductor, "run_state", lambda run: "✅ Done" if launches else "stopped", raising=False)
    monkeypatch.setattr(restart_conductor, "stop_run", lambda mode, run: None, raising=False)
    monkeypatch.setattr(restart_conductor, "detach_leaf", detach_leaf, raising=False)
    monkeypatch.setattr(restart_conductor, "sleep", lambda seconds: None, raising=False)

    code, out, err = run_cli(restart_conductor, ["7"], cwd=tmp_path)

    seen = [(issue, body.startswith("### ⛔ Bailed"), [e for e in errors if e in body], after_bail)
            for issue, body, after_bail in comments]
    assert seen == [("7", True, [errors[-1]], True)], (out, err)


def test_6162_when_the_last_extra_launch_exits_before_it_is_ever_seen_alive_the_watcher_bails_labels_comments_the_error_and_exits_2(tmp_path, run_cli, monkeypatch):
    restart_conductor = importlib.import_module("veri.restart_conductor")
    github = importlib.import_module("github")
    (tmp_path / ".tdd").mkdir()
    log = tmp_path / ".tdd" / "conductor-7.log"
    events = tmp_path / ".tdd" / "wt" / "7" / ".tdd" / "events.jsonl"
    init = {"type": "system", "subtype": "init"}
    def usage(n):
        return {"type": "assistant", "message": {"id": f"m{n}", "usage": {"input_tokens": n, "cache_read_input_tokens": 0, "cache_creation_input_tokens": 0}}}
    error = "Authentication error · Claude Code isn't signed in inside this container"
    refused = {"type": "result", "subtype": "success", "is_error": True, "num_turns": 1, "terminal_reason": "api_error",
               "usage": {"input_tokens": 0, "output_tokens": 0}, "result": error}
    def append(records):
        with open(log, "a") as f:
            f.write("".join(json.dumps(r) + "\n" for r in records))
    append([init, usage(1000), usage(60500)])
    live_reads = [2]
    launches = []
    labels = []
    comments = []

    def conductor_alive(run):
        if not launches and live_reads[0]:
            live_reads[0] -= 1
            return True
        return False

    def detach_leaf(run):
        launches.append(run)
        append([init, refused])

    monkeypatch.setattr(github, "gh_label_exists", lambda label: True)
    monkeypatch.setattr(github, "gh_issue_add_label", lambda issue, label: labels.append(("add", issue, label)))
    monkeypatch.setattr(github, "gh_issue_remove_label", lambda issue, label: labels.append(("remove", issue, label)))
    monkeypatch.setattr(github, "gh_issue_comment", lambda issue, body: comments.append((issue, error in body)))
    monkeypatch.setattr(restart_conductor, "conductor_alive", conductor_alive, raising=False)
    monkeypatch.setattr(restart_conductor, "run_state", lambda run: "✅ Done" if launches else "stopped", raising=False)
    monkeypatch.setattr(restart_conductor, "stop_run", lambda mode, run: None, raising=False)
    monkeypatch.setattr(restart_conductor, "detach_leaf", detach_leaf, raising=False)
    monkeypatch.setattr(restart_conductor, "sleep", lambda seconds: None, raising=False)

    code, out, err = run_cli(restart_conductor, ["7"], cwd=tmp_path)

    lines = [json.loads(line) for line in events.read_text().splitlines()] if events.exists() else []
    bails = [(e.get("cause"), e.get("classification")) for e in lines if e.get("event") == "bail"]
    assert (code, len(launches), bails, labels, comments) == (
        2, 3, [("killed-external", "system")], [("add", "7", "bailed"), ("remove", "7", "pr-ready")],
        [("7", True)]), (out, err)
