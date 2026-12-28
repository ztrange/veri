"""Small cases for veri.status reading a preflight-refused end mark."""
import importlib
import json
import os

import pytest


def test_2481_a_run_ending_in_a_preflight_refused_event_with_no_launch_is_refused_with_its_check_in_text_and_json(tmp_path):
    status = importlib.import_module("veri.status")
    run = tmp_path / "wt" / "7"
    (run / ".tdd").mkdir(parents=True)
    (run / ".tdd" / "events.jsonl").write_text(json.dumps(
        {"ts": 100, "issue": "7", "event": "preflight-refused", "check": "full-tier baseline red",
         "cause": "preflight-refused", "classification": "system"}) + "\n")

    text = status.run_activity(str(run))
    obj = json.loads(status.run_activity(str(run), True) or "{}")

    assert ((text or "").endswith("  refused full-tier baseline red"), obj.get("state")) == (True, "refused")


def test_2545_a_run_whose_events_log_vanishes_between_the_check_and_the_read_is_absent_not_a_crash(tmp_path, monkeypatch, fake_processes):
    status = importlib.import_module("veri.status")
    run = tmp_path / ".tdd" / "wt" / "7"
    (run / ".tdd").mkdir(parents=True)
    (run / ".tdd" / "issue-7.md").write_text("# Plan for #7 — t\n")
    (run / ".tdd" / "events.jsonl").write_text(json.dumps({"ts": 100, "issue": "7", "event": "launch"}) + "\n")
    real_read_events = status.read_events

    def read_after_removal(path, *args, **kwargs):
        (run / ".tdd" / "events.jsonl").unlink()
        return real_read_events(path, *args, **kwargs)

    monkeypatch.setattr(status.run_dir, "main_tree", lambda **_: str(tmp_path))
    fake_processes.answers({"git -C": (0, "b\n", "")})
    monkeypatch.setattr(status, "read_events", read_after_removal)

    try:
        code, _ = status.json_document(scope="", read_states=False)
    except FileNotFoundError:
        code = "FileNotFoundError"

    assert code in (0, 3)


def test_2545_a_run_whose_ledger_vanishes_between_the_check_and_the_read_is_absent_not_a_crash(tmp_path, monkeypatch, fake_processes):
    status = importlib.import_module("veri.status")
    run = tmp_path / ".tdd" / "wt" / "7"
    (run / ".tdd").mkdir(parents=True)
    ledger = run / ".tdd" / "issue-7.md"
    ledger.write_text("# Plan for #7 — t\n")
    real_isfile = os.path.isfile

    def isfile_then_removal(path):
        found = real_isfile(path)
        if str(path) == str(ledger) and found:
            ledger.unlink()
        return found

    monkeypatch.setattr(status.run_dir, "main_tree", lambda **_: str(tmp_path))
    fake_processes.answers({"git -C": (0, "b\n", "")})
    monkeypatch.setattr(os.path, "isfile", isfile_then_removal)

    try:
        code, _ = status.json_document(scope="", read_states=False)
    except FileNotFoundError:
        code = "FileNotFoundError"

    assert code in (0, 3)


def test_2700_text_lists_a_run_with_events_but_no_ledger_whose_only_event_is_preflight_refused_as_its_issue_and_refused_check(tmp_path, monkeypatch, capsys, fake_processes):
    status = importlib.import_module("veri.status")
    run = tmp_path / ".tdd" / "wt" / "7"
    (run / ".tdd").mkdir(parents=True)
    (run / ".tdd" / "events.jsonl").write_text(json.dumps(
        {"ts": 100, "issue": "7", "event": "preflight-refused", "check": "baseline",
         "cause": "preflight-refused", "classification": "system"}) + "\n")
    monkeypatch.setattr(status.run_dir, "main_tree", lambda **_: str(tmp_path))
    fake_processes.answers({"git -C": (0, "b\n", "")})

    status.render(False, "", False)

    lines = capsys.readouterr().out.splitlines()
    assert [line for line in lines if line.startswith("#7") and line.endswith("refused baseline")] != []


def test_2700_text_lists_a_run_with_no_ledger_and_no_launch_or_end_mark_and_a_live_conductor_as_its_issue_and_running(tmp_path, monkeypatch, capsys, fake_processes):
    from conftest import live_conductor
    status = importlib.import_module("veri.status")
    run = tmp_path / ".tdd" / "wt" / "7"
    (run / ".tdd").mkdir(parents=True)
    (run / ".tdd" / "events.jsonl").write_text(json.dumps(
        {"ts": 100, "issue": "7", "event": "preflight-start"}) + "\n")
    live_conductor(monkeypatch, run / ".tdd", 7)
    monkeypatch.setattr(status.run_dir, "main_tree", lambda **_: str(tmp_path))
    fake_processes.answers({"git -C": (0, "b\n", "")})

    status.render(False, "", False)

    lines = capsys.readouterr().out.splitlines()
    assert [line for line in lines if line.startswith("#7") and line.endswith("running")] != []


def test_2700_json_scope_totals_attempted_equals_the_runs_listed_when_a_ledgerless_run_has_an_empty_events_log_and_no_live_conductor(tmp_path, monkeypatch, fake_processes):
    status = importlib.import_module("veri.status")
    run = tmp_path / ".tdd" / "wt" / "7"
    (run / ".tdd").mkdir(parents=True)
    (run / ".tdd" / "events.jsonl").write_text("")
    monkeypatch.setattr(status.run_dir, "main_tree", lambda **_: str(tmp_path))
    fake_processes.answers({"git -C": (0, "b\n", "")})
    monkeypatch.setattr(status, "solvable_count", lambda name: "0")

    _, out = status.json_document(scope="s", read_states=False)

    document = json.loads(out)
    assert document["scope"]["attempted"] == len(document["runs"])


def test_2700_text_lists_a_run_with_no_ledger_and_a_live_conductor_whose_only_event_is_an_earlier_preflight_refused_as_running(tmp_path, monkeypatch, capsys, fake_processes):
    from conftest import live_conductor
    status = importlib.import_module("veri.status")
    run = tmp_path / ".tdd" / "wt" / "7"
    (run / ".tdd").mkdir(parents=True)
    (run / ".tdd" / "events.jsonl").write_text(json.dumps(
        {"ts": 100, "issue": "7", "event": "preflight-refused", "check": "baseline",
         "cause": "preflight-refused", "classification": "system"}) + "\n")
    live_conductor(monkeypatch, run / ".tdd", 7)
    monkeypatch.setattr(status.run_dir, "main_tree", lambda **_: str(tmp_path))
    fake_processes.answers({"git -C": (0, "b\n", "")})

    status.render(False, "", False)

    lines = capsys.readouterr().out.splitlines()
    assert [line for line in lines if line.startswith("#7") and line.endswith("running")] != []


def test_2700_text_lists_a_run_with_no_ledger_and_no_launch_or_end_mark_and_no_live_conductor_as_its_issue_and_stale(tmp_path, monkeypatch, capsys, fake_processes):
    status = importlib.import_module("veri.status")
    run = tmp_path / ".tdd" / "wt" / "7"
    (run / ".tdd").mkdir(parents=True)
    (run / ".tdd" / "events.jsonl").write_text(json.dumps(
        {"ts": 100, "issue": "7", "event": "preflight-start"}) + "\n")
    monkeypatch.setattr(status.run_dir, "main_tree", lambda **_: str(tmp_path))
    fake_processes.answers({"git -C": (0, "b\n", "")})

    status.render(False, "", False)

    lines = capsys.readouterr().out.splitlines()
    assert [line for line in lines if line.startswith("#7") and line.endswith("stale")] != []


def test_2700_text_lists_a_run_with_no_ledger_an_empty_events_log_and_a_live_conductor_as_its_issue_and_running(tmp_path, monkeypatch, capsys, fake_processes):
    from conftest import live_conductor
    status = importlib.import_module("veri.status")
    run = tmp_path / ".tdd" / "wt" / "7"
    (run / ".tdd").mkdir(parents=True)
    (run / ".tdd" / "events.jsonl").write_text("")
    live_conductor(monkeypatch, run / ".tdd", 7)
    monkeypatch.setattr(status.run_dir, "main_tree", lambda **_: str(tmp_path))
    fake_processes.answers({"git -C": (0, "b\n", "")})

    code = status.render(False, "", False)

    lines = capsys.readouterr().out.splitlines()
    assert (code, [line for line in lines if line.startswith("#7") and line.endswith("running")] != []) == (0, True)


def test_2700_json_lists_a_run_with_no_ledger_whose_only_event_is_preflight_refused_as_its_directory_name_refused_with_empty_step_and_title(tmp_path, monkeypatch, fake_processes):
    status = importlib.import_module("veri.status")
    run = tmp_path / ".tdd" / "wt" / "7"
    (run / ".tdd").mkdir(parents=True)
    (run / ".tdd" / "events.jsonl").write_text(json.dumps(
        {"ts": 100, "issue": "7", "event": "preflight-refused", "check": "baseline",
         "cause": "preflight-refused", "classification": "system"}) + "\n")
    monkeypatch.setattr(status.run_dir, "main_tree", lambda **_: str(tmp_path))
    fake_processes.answers({"git -C": (0, "b\n", "")})

    _, out = status.json_document(read_states=False)

    listed = [(r.get("issue"), r.get("state"), r.get("step"), r.get("title")) for r in json.loads(out)["runs"]]
    assert listed == [("7", "refused", "", "")]


def test_2700_json_lists_a_run_with_no_ledger_no_launch_or_end_mark_and_a_live_conductor_as_its_directory_name_running_with_empty_step_and_title(tmp_path, monkeypatch, fake_processes):
    from conftest import live_conductor
    status = importlib.import_module("veri.status")
    run = tmp_path / ".tdd" / "wt" / "7"
    (run / ".tdd").mkdir(parents=True)
    (run / ".tdd" / "events.jsonl").write_text(json.dumps(
        {"ts": 100, "issue": "7", "event": "preflight-start"}) + "\n")
    live_conductor(monkeypatch, run / ".tdd", 7)
    monkeypatch.setattr(status.run_dir, "main_tree", lambda **_: str(tmp_path))
    fake_processes.answers({"git -C": (0, "b\n", "")})

    _, out = status.json_document(read_states=False)

    listed = [(r.get("issue"), r.get("state"), r.get("step"), r.get("title")) for r in json.loads(out)["runs"]]
    assert listed == [("7", "running", "", "")]


def test_2700_json_scope_totals_attempted_counts_a_ledgerless_refused_run_once_beside_a_ledger_run_and_both_are_listed(tmp_path, monkeypatch, fake_processes):
    status = importlib.import_module("veri.status")
    ledgered = tmp_path / ".tdd" / "wt" / "6"
    (ledgered / ".tdd").mkdir(parents=True)
    (ledgered / ".tdd" / "issue-6.md").write_text("# Plan for #6 — t\n")
    (ledgered / ".tdd" / "events.jsonl").write_text(json.dumps({"ts": 100, "issue": "6", "event": "launch"}) + "\n")
    refused = tmp_path / ".tdd" / "wt" / "7"
    (refused / ".tdd").mkdir(parents=True)
    (refused / ".tdd" / "events.jsonl").write_text(json.dumps(
        {"ts": 100, "issue": "7", "event": "preflight-refused", "check": "baseline",
         "cause": "preflight-refused", "classification": "system"}) + "\n")
    monkeypatch.setattr(status.run_dir, "main_tree", lambda **_: str(tmp_path))
    fake_processes.answers({"git -C": (0, "b\n", "")})
    monkeypatch.setattr(status, "solvable_count", lambda name: "0")

    _, out = status.json_document(scope="s", read_states=False)

    document = json.loads(out)
    assert (len(document["runs"]), document["scope"]["attempted"]) == (2, 2)


def test_2700_json_scope_totals_attempted_counts_a_run_with_a_ledger_and_no_events_log_so_it_equals_the_runs_listed(tmp_path, monkeypatch, fake_processes):
    status = importlib.import_module("veri.status")
    run = tmp_path / ".tdd" / "wt" / "7"
    (run / ".tdd").mkdir(parents=True)
    (run / ".tdd" / "issue-7.md").write_text("# Plan for #7 — t\n")
    monkeypatch.setattr(status.run_dir, "main_tree", lambda **_: str(tmp_path))
    fake_processes.answers({"git -C": (0, "b\n", "")})
    monkeypatch.setattr(status, "solvable_count", lambda name: "0")

    _, out = status.json_document(scope="s", read_states=False)

    document = json.loads(out)
    assert (len(document["runs"]), document["scope"]["attempted"]) == (1, 1)


def test_2739_text_and_json_leave_unlisted_a_run_with_no_ledger_no_events_log_and_no_conductor_pid_or_a_dead_one(tmp_path, monkeypatch, capsys, fake_processes):
    status = importlib.import_module("veri.status")
    for issue in ("7", "8"):
        (tmp_path / ".tdd" / "wt" / issue / ".tdd").mkdir(parents=True)
    (tmp_path / ".tdd" / "wt" / "8" / ".tdd" / "conductor.pid").write_text("99999999\n")
    monkeypatch.setattr(status.run_dir, "main_tree", lambda **_: str(tmp_path))
    fake_processes.answers({"git -C": (0, "b\n", "")})

    status.render(False, "", False)
    text = capsys.readouterr().out
    _, out = status.json_document(read_states=False)

    assert (text.count("#7") + text.count("#8"), json.loads(out)["runs"]) == (0, [])


def test_2739_text_lists_a_run_with_a_live_conductor_no_ledger_and_no_events_log_as_its_issue_and_running(tmp_path, monkeypatch, capsys, fake_processes):
    from conftest import live_conductor
    status = importlib.import_module("veri.status")
    run = tmp_path / ".tdd" / "wt" / "7"
    (run / ".tdd").mkdir(parents=True)
    live_conductor(monkeypatch, run / ".tdd", 7)
    monkeypatch.setattr(status.run_dir, "main_tree", lambda **_: str(tmp_path))
    fake_processes.answers({"git -C": (0, "b\n", "")})

    code = status.render(False, "", False)

    lines = capsys.readouterr().out.splitlines()
    assert (code, [line for line in lines if line.startswith("#7") and line.endswith("running")] != []) == (0, True)


def test_2739_json_lists_a_run_with_a_live_conductor_no_ledger_and_no_events_log_as_its_directory_name_running_with_empty_step_and_title(tmp_path, monkeypatch, fake_processes):
    from conftest import live_conductor
    status = importlib.import_module("veri.status")
    run = tmp_path / ".tdd" / "wt" / "7"
    (run / ".tdd").mkdir(parents=True)
    live_conductor(monkeypatch, run / ".tdd", 7)
    monkeypatch.setattr(status.run_dir, "main_tree", lambda **_: str(tmp_path))
    fake_processes.answers({"git -C": (0, "b\n", "")})

    _, out = status.json_document(read_states=False)

    listed = [(r.get("issue"), r.get("state"), r.get("step"), r.get("title")) for r in json.loads(out)["runs"]]
    assert listed == [("7", "running", "", "")]


def test_2739_json_lists_a_run_with_a_ledger_and_a_live_conductor_but_no_events_log_as_running_keeping_its_title_and_step_and_scope_counts_it_once(tmp_path, monkeypatch, fake_processes):
    from conftest import live_conductor
    status = importlib.import_module("veri.status")
    run = tmp_path / ".tdd" / "wt" / "7"
    (run / ".tdd").mkdir(parents=True)
    (run / ".tdd" / "issue-7.md").write_text("# Plan for #7 — My title\n- [x] one\n- [ ] two\n")
    live_conductor(monkeypatch, run / ".tdd", 7)
    monkeypatch.setattr(status.run_dir, "main_tree", lambda **_: str(tmp_path))
    fake_processes.answers({"git -C": (0, "b\n", "")})
    monkeypatch.setattr(status, "solvable_count", lambda name: "0")

    _, out = status.json_document(scope="s", read_states=False)

    document = json.loads(out)
    listed = [(r.get("issue"), r.get("state"), r.get("step"), r.get("title")) for r in document["runs"]]
    assert (listed, document["scope"]["attempted"]) == ([("7", "running", "2 of 2", "My title")], 1)


def test_3057_a_run_whose_events_end_in_a_bail_then_a_launch_with_a_live_conductor_reports_running_not_bailed(tmp_path, monkeypatch):
    from conftest import live_conductor
    status = importlib.import_module("veri.status")
    run = tmp_path / "wt" / "7"
    (run / ".tdd").mkdir(parents=True)
    (run / ".tdd" / "events.jsonl").write_text(
        json.dumps({"ts": 100, "issue": "7", "event": "bail", "phase": "rebase", "classification": "process"}) + "\n"
        + json.dumps({"ts": 200, "issue": "7", "event": "launch", "phase": "rebase", "name": "verify-rebase"}) + "\n")
    live_conductor(monkeypatch, run / ".tdd", 7)

    obj = json.loads(status.run_activity(str(run), True) or "{}")

    assert obj.get("state") == "running"


def test_3057_a_run_whose_events_end_in_a_stop_then_a_launch_with_a_live_conductor_reports_running_not_stopped(tmp_path, monkeypatch):
    from conftest import live_conductor
    status = importlib.import_module("veri.status")
    run = tmp_path / "wt" / "7"
    (run / ".tdd").mkdir(parents=True)
    (run / ".tdd" / "events.jsonl").write_text(
        json.dumps({"ts": 100, "issue": "7", "event": "stop", "mode": "graceful"}) + "\n"
        + json.dumps({"ts": 200, "issue": "7", "event": "launch", "phase": "rebase", "name": "verify-rebase"}) + "\n")
    live_conductor(monkeypatch, run / ".tdd", 7)

    obj = json.loads(status.run_activity(str(run), True) or "{}")

    assert obj.get("state") == "running"


def test_3057_a_run_whose_events_end_in_a_done_mark_with_a_live_conductor_still_reports_done_with_its_pr(tmp_path, monkeypatch):
    from conftest import live_conductor
    status = importlib.import_module("veri.status")
    run = tmp_path / "wt" / "7"
    (run / ".tdd").mkdir(parents=True)
    (run / ".tdd" / "events.jsonl").write_text(
        json.dumps({"ts": 100, "issue": "7", "event": "launch", "phase": "rebase", "name": "verify-rebase"}) + "\n"
        + json.dumps({"ts": 200, "issue": "7", "event": "done", "pr": "#99"}) + "\n")
    live_conductor(monkeypatch, run / ".tdd", 7)

    obj = json.loads(status.run_activity(str(run), True) or "{}")

    assert (obj.get("state"), obj.get("pr")) == ("done", "#99")


def test_3057_a_run_whose_events_end_in_a_bail_mark_with_no_live_conductor_still_reports_bailed_with_its_phase_and_classification(tmp_path):
    status = importlib.import_module("veri.status")
    run = tmp_path / "wt" / "7"
    (run / ".tdd").mkdir(parents=True)
    (run / ".tdd" / "events.jsonl").write_text(
        json.dumps({"ts": 100, "issue": "7", "event": "launch", "phase": "rebase", "name": "verify-rebase"}) + "\n"
        + json.dumps({"ts": 200, "issue": "7", "event": "bail", "phase": "rebase", "classification": "process"}) + "\n")

    obj = json.loads(status.run_activity(str(run), True) or "{}")

    assert (obj.get("state"), obj.get("bail_phase"), obj.get("classification")) == ("bailed", "rebase", "process")


def test_5246_a_run_whose_launch_event_has_a_null_ts_is_named_on_stderr_and_the_other_run_is_still_returned(
        tmp_path, monkeypatch, capsys, fake_processes):
    status = importlib.import_module("veri.status")
    for n, line in (("7", {"ts": 100, "issue": "7", "event": "launch", "step": "1"}),
                    ("8", {"event": "launch", "ts": None, "step": "1"})):
        run = tmp_path / ".tdd" / "wt" / n
        (run / ".tdd").mkdir(parents=True)
        (run / ".tdd" / ("issue-%s.md" % n)).write_text("# Plan for #%s — t\n" % n)
        (run / ".tdd" / "events.jsonl").write_text(json.dumps(line) + "\n")
    monkeypatch.setattr(status.run_dir, "main_tree", lambda **_: str(tmp_path))
    fake_processes.answers({"git -C": (0, "b\n", "")})

    code, out = status.json_document(scope="", read_states=False)

    assert (code, [r["issue"] for r in json.loads(out)["runs"]],
            str(tmp_path / ".tdd" / "wt" / "8" / ".tdd" / "events.jsonl") in capsys.readouterr().err) == (0, ["7"], True)


def test_5246_a_wt_directory_not_named_for_an_issue_is_absent_from_the_runs_while_a_numeric_one_is_listed(
        tmp_path, monkeypatch, fake_processes):
    status = importlib.import_module("veri.status")
    for n in ("7", "rv5239"):
        run = tmp_path / ".tdd" / "wt" / n
        (run / ".tdd").mkdir(parents=True)
        (run / ".tdd" / "events.jsonl").write_text(
            json.dumps({"ts": 100, "issue": n, "event": "launch", "step": "1"}) + "\n")
    (tmp_path / ".tdd" / "wt" / "7" / ".tdd" / "issue-7.md").write_text("# Plan for #7 — t\n")
    monkeypatch.setattr(status.run_dir, "main_tree", lambda **_: str(tmp_path))
    fake_processes.answers({"git -C": (0, "b\n", "")})

    code, out = status.json_document(scope="", read_states=False)

    assert (code, [r["issue"] for r in json.loads(out)["runs"]]) == (0, ["7"])


def test_6541_a_plan_vanishing_before_its_read_leaves_an_idle_run_unlisted_and_an_active_one_listed_as_its_directory_name(tmp_path, monkeypatch, fake_processes):
    status = importlib.import_module("veri.status")
    ledgers = []
    for name in ("7", "8"):
        run = tmp_path / ".tdd" / "wt" / name
        (run / ".tdd").mkdir(parents=True)
        ledger = run / ".tdd" / ("issue-%s.md" % name)
        ledger.write_text("# Plan for #99 — t\n")
        ledgers.append(ledger)
    (tmp_path / ".tdd" / "wt" / "8" / ".tdd" / "events.jsonl").write_text(
        json.dumps({"ts": 100, "issue": "8", "event": "launch"}) + "\n")
    real_isfile = os.path.isfile

    def isfile_then_removal(path):
        found = real_isfile(path)
        if found and str(path) in [str(ledger) for ledger in ledgers]:
            os.remove(path)
        return found

    monkeypatch.setattr(status.run_dir, "main_tree", lambda **_: str(tmp_path))
    fake_processes.answers({"git -C": (0, "b\n", "")})
    monkeypatch.setattr(os.path, "isfile", isfile_then_removal)

    _, out = status.json_document(read_states=False)

    listed = [(r.get("issue"), r.get("title"), r.get("step")) for r in json.loads(out)["runs"]]
    assert listed == [("8", "", "")]


def test_6541_a_plan_title_containing_a_spaced_em_dash_is_kept_whole(tmp_path, monkeypatch, fake_processes):
    status = importlib.import_module("veri.status")
    run = tmp_path / ".tdd" / "wt" / "7"
    (run / ".tdd").mkdir(parents=True)
    (run / ".tdd" / "issue-7.md").write_text("# Plan for #7 — lamps — the second kind — glow\n")
    monkeypatch.setattr(status.run_dir, "main_tree", lambda **_: str(tmp_path))
    fake_processes.answers({"git -C": (0, "b\n", "")})

    _, out = status.json_document(scope="", read_states=False)

    listed = [(r.get("issue"), r.get("title")) for r in json.loads(out)["runs"]]
    assert listed == [("7", "lamps — the second kind — glow")]


def test_6541_a_plan_heading_with_no_spaced_em_dash_is_both_the_issue_and_the_title(tmp_path, monkeypatch, fake_processes):
    status = importlib.import_module("veri.status")
    run = tmp_path / ".tdd" / "wt" / "7"
    (run / ".tdd").mkdir(parents=True)
    (run / ".tdd" / "issue-7.md").write_text("# Plan for #99 lamps glow\n")
    monkeypatch.setattr(status.run_dir, "main_tree", lambda **_: str(tmp_path))
    fake_processes.answers({"git -C": (0, "b\n", "")})

    _, out = status.json_document(scope="", read_states=False)

    listed = [(r.get("issue"), r.get("title")) for r in json.loads(out)["runs"]]
    assert listed == [("99 lamps glow", "99 lamps glow")]


def test_6541_the_plan_prefix_is_not_stripped_when_the_heading_does_not_start_with_it(tmp_path, monkeypatch, fake_processes):
    status = importlib.import_module("veri.status")
    run = tmp_path / ".tdd" / "wt" / "7"
    (run / ".tdd").mkdir(parents=True)
    (run / ".tdd" / "issue-7.md").write_text("Old # Plan for #99 — lamps\n")
    monkeypatch.setattr(status.run_dir, "main_tree", lambda **_: str(tmp_path))
    fake_processes.answers({"git -C": (0, "b\n", "")})

    _, out = status.json_document(scope="", read_states=False)

    listed = [(r.get("issue"), r.get("title")) for r in json.loads(out)["runs"]]
    assert listed == [("Old # Plan for #99", "lamps")]


@pytest.mark.parametrize("error", [FileNotFoundError, ValueError])
def test_6541_a_listed_run_whose_activity_read_fails_adds_nothing_to_the_scope_totals(tmp_path, monkeypatch, fake_processes, error):
    status = importlib.import_module("veri.status")
    run = tmp_path / ".tdd" / "wt" / "7"
    (run / ".tdd").mkdir(parents=True)
    (run / ".tdd" / "issue-7.md").write_text("# Plan for #7 — t\n")
    (run / ".tdd" / "events.jsonl").write_text("".join(json.dumps(e) + "\n" for e in (
        {"ts": 100, "issue": "7", "event": "launch"},
        {"ts": 150, "issue": "7", "event": "usage", "total_cost_usd": 2.5},
        {"ts": 200, "issue": "7", "event": "done"},
        {"ts": 300, "issue": "7", "event": "bail"})))

    def unreadable(*args, **kwargs):
        raise error("activity")

    monkeypatch.setattr(status.run_dir, "main_tree", lambda **_: str(tmp_path))
    fake_processes.answers({"git -C": (0, "b\n", "")})
    monkeypatch.setattr(status, "activity", unreadable)
    monkeypatch.setattr(status, "solvable_count", lambda name: "0")

    _, out = status.json_document(scope="s", read_states=False)

    document = json.loads(out)
    totals = [document["scope"][key] for key in ("attempted", "done", "bailed", "wall_seconds", "dollars")]
    assert (len(document["runs"]), totals) == (1, [0, 0, 0, 0, 0])


@pytest.mark.parametrize("error", [FileNotFoundError, ValueError])
def test_6541_a_journalless_live_run_whose_activity_read_fails_is_listed_but_not_counted_as_attempted(tmp_path, monkeypatch, fake_processes, error):
    from conftest import live_conductor
    status = importlib.import_module("veri.status")
    run = tmp_path / ".tdd" / "wt" / "7"
    (run / ".tdd").mkdir(parents=True)
    (run / ".tdd" / "issue-7.md").write_text("# Plan for #7 — t\n")
    live_conductor(monkeypatch, run / ".tdd", 7)

    def unreadable(*args, **kwargs):
        raise error("activity")

    monkeypatch.setattr(status.run_dir, "main_tree", lambda **_: str(tmp_path))
    fake_processes.answers({"git -C": (0, "b\n", "")})
    monkeypatch.setattr(status, "activity", unreadable)
    monkeypatch.setattr(status, "solvable_count", lambda name: "0")

    _, out = status.json_document(scope="s", read_states=False)

    document = json.loads(out)
    assert (len(document["runs"]), document["scope"]["attempted"]) == (1, 0)


def test_6541_the_scope_totals_count_every_listed_run_with_no_journal_as_attempted(tmp_path, monkeypatch, fake_processes):
    status = importlib.import_module("veri.status")
    for issue in ("7", "8"):
        run = tmp_path / ".tdd" / "wt" / issue
        (run / ".tdd").mkdir(parents=True)
        (run / ".tdd" / ("issue-%s.md" % issue)).write_text("# Plan for #%s — t\n" % issue)
    monkeypatch.setattr(status.run_dir, "main_tree", lambda **_: str(tmp_path))
    fake_processes.answers({"git -C": (0, "b\n", "")})
    monkeypatch.setattr(status, "solvable_count", lambda name: "0")

    _, out = status.json_document(scope="s", read_states=False)

    document = json.loads(out)
    assert (len(document["runs"]), document["scope"]["attempted"]) == (2, 2)
