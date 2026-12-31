"""In-process cases for veri/metrics.py, the module metrics.sh is a shim over."""
import importlib
import json
import os
import re
from pathlib import Path

import pytest

from conftest import fake_pid_file_ps


@pytest.fixture
def metrics():
    return importlib.import_module("veri.metrics")


@pytest.fixture(autouse=True)
def no_records_on_origin(monkeypatch):
    """origin carries no refs/veri/runs/<n> for any case here: the fallback read answers None and starts no git."""
    monkeypatch.setattr(importlib.import_module("veri.run_ref"), "read", lambda issue, name, cwd, fetch=True: None)


def test_main_refuses_a_missing_or_empty_issue_number_with_its_usage_before_reading_any_tdd_file(tmp_path, monkeypatch, capsys, metrics):
    (tmp_path / ".tdd" / "events.jsonl").mkdir(parents=True)
    (tmp_path / ".tdd" / "issue-.md").mkdir()
    monkeypatch.chdir(tmp_path)

    seen = []
    for argv in ([], [""]):
        code = metrics.main(argv)
        out, err = capsys.readouterr()
        seen.append((code, out, err))

    assert seen == [(2, "", "usage: metrics.sh <issue-number> [--json]\n")] * 2


def write_log(root, events, raw=""):
    tdd = root / ".tdd"
    tdd.mkdir(exist_ok=True)
    (tdd / "events.jsonl").write_text("".join(json.dumps(event) + "\n" for event in events) + raw)


ONE_STEP = [{"event": "step-start", "step": "1", "ts": 100},
            {"event": "step-done", "step": "1", "ts": 160}]


def render(metrics, capsys, argv=("108",)):
    code = metrics.main(list(argv))
    out, err = capsys.readouterr()
    assert code == 0, err
    return out


CUT = {"event": "metrics-cut", "issue": "108", "pr": "https://github.com/o/r/pull/7", "ts": 400, "wall_seconds": "300"}


@pytest.mark.parametrize("after, outcome, wall", [  # the JSON figures read the done mark alone, as before #4332
    ([], "Outcome: the run landed — its draft PR is https://github.com/o/r/pull/7.", "300"),
    ([{"event": "step-added", "issue": "108", "ts": 500}], "Outcome: none yet — the run is still going.", "unknown"),
    ([{"event": "resume", "issue": "108", "ts": 500}], "Outcome: none yet — the run is still going.", "unknown"),
    ([{"event": "done", "issue": "108", "pr": "https://github.com/o/r/pull/8", "ts": 900, "wall_seconds": "800"}],
     "Outcome: the run landed — its draft PR is https://github.com/o/r/pull/8.", "800")],
    ids=["the cut stands", "a step-added after it", "a resume after it", "the done mark after it"])
def test_4332_a_standing_metrics_cut_ends_the_report_in_place_of_done_and_a_later_mark_overrides_it(
        tmp_path, monkeypatch, capsys, metrics, after, outcome, wall):
    import conftest
    write_log(tmp_path, ONE_STEP + [CUT] + after)
    conftest.live_conductor(monkeypatch, tmp_path / ".tdd", "108")
    monkeypatch.chdir(tmp_path)

    out = render(metrics, capsys)
    figures = json.loads(render(metrics, capsys, ("108", "--json")))

    assert outcome + "\n" in out
    assert "Wall time for the issue: %s s," % wall in out
    assert (figures["run"]["outcome"], figures["run"]["wall_seconds"]) == (
        ("landed", 800) if after and after[0]["event"] == "done" else ("running", None))


@pytest.mark.parametrize("later", ["done", "bail", "stop", "preflight-refused"])
def test_4332_a_metrics_cut_an_ending_mark_follows_no_longer_stands(metrics, later):
    marks = [dict(ONE_STEP[0]), dict(CUT), {"event": later, "issue": "108", "ts": 900}]

    assert metrics.cut_as_done(marks) == (marks, None)


def table(out, heading):
    """The rows under <heading>, one dict per row keyed by the header cells."""
    lines = out.split("\n")
    at = lines.index(heading) + 2
    head = [cell.strip() for cell in lines[at].strip("|").split("|")]
    rows = []
    for line in lines[at + 2:]:
        if not line.startswith("|"):
            break
        rows.append(dict(zip(head, (cell.strip() for cell in line[1:-1].split("|")), strict=True)))
    return rows


def test_the_report_carries_a_lane_line_naming_veri_label_or_ready_for_agent_when_it_is_unset(tmp_path, monkeypatch, capsys, metrics):
    write_log(tmp_path, ONE_STEP)
    monkeypatch.chdir(tmp_path)

    monkeypatch.delenv("VERI_LABEL", raising=False)
    unset = render(metrics, capsys).split("\n")
    monkeypatch.setenv("VERI_LABEL", "lane-x")
    named = render(metrics, capsys).split("\n")

    assert ([line for line in unset if line.startswith("Lane: ")],
            [line for line in named if line.startswith("Lane: ")]) == (["Lane: ready-for-agent"], ["Lane: lane-x"])


def test_a_journal_with_no_bail_or_vish_takeover_prints_no_bail_or_switch_line_and_nothing_new_after_lane_6224(tmp_path, monkeypatch, capsys, metrics):
    write_log(tmp_path, ONE_STEP)
    monkeypatch.chdir(tmp_path)
    monkeypatch.delenv("VERI_LABEL", raising=False)

    lines = render(metrics, capsys).split("\n")

    assert [line for line in lines if line.startswith(("Bail: ", "Switch to vish: "))] == []
    assert lines[lines.index("Lane: ready-for-agent") + 1].startswith("Cost is every leaf of the run")


def test_6313_the_report_holds_one_github_calls_line_with_the_issues_total_and_three_largest_kinds_from_every_day_file(
        tmp_path, monkeypatch, capsys, metrics):
    write_log(tmp_path, ONE_STEP)
    monkeypatch.chdir(tmp_path)
    issue_path = "repos/{owner}/{repo}/issues/{n}"
    days = {"2025-12-31": [("108", "PATCH", issue_path), ("108", "", "pr view"), ("108", "GET", "rate_limit")],
            "2026-01-01": [("108", "PATCH", issue_path), ("108", "GET", issue_path), ("108", "GET", issue_path),
                           ("108", "", "pr view"), ("108", "", "pr view")]
            + [("109", "GET", "user"), ("", "GET", "user")] * 5}
    (tmp_path / "gh-calls").mkdir()
    for date, calls in days.items():
        (tmp_path / "gh-calls" / (date + ".jsonl")).write_text("".join(
            json.dumps({"ts": 100, "issue": issue, "script": "probe.py", "method": method, "path": path, "exit": 0}) + "\n"
            for issue, method, path in calls))

    lines = render(metrics, capsys).split("\n")

    assert [line for line in lines if line.startswith("GitHub calls:")] == [
        "GitHub calls: 8; largest kinds: pr view 3, GET %s 2, PATCH %s 2" % (issue_path, issue_path)]


def test_6313_the_report_says_the_github_call_count_is_unknown_when_no_call_is_noted_for_the_issue(
        tmp_path, monkeypatch, capsys, metrics):
    write_log(tmp_path, ONE_STEP)
    monkeypatch.chdir(tmp_path)
    (tmp_path / "gh-calls").mkdir()
    (tmp_path / "gh-calls" / "2026-01-01.jsonl").write_text(json.dumps(
        {"ts": 100, "issue": "109", "script": "probe.py", "method": "GET", "path": "user", "exit": 0}) + "\n")

    lines = render(metrics, capsys).split("\n")

    assert [line for line in lines if line.startswith("GitHub calls:")] == ["GitHub calls: unknown"]


def test_each_bail_prints_its_ts_and_cause_right_after_lane_in_journal_order_6224(tmp_path, monkeypatch, capsys, metrics):
    write_log(tmp_path, ONE_STEP + [
        {"event": "bail", "cause": "stuck", "classification": "system",
         "phase": "green", "step": "1", "ts": 1790000200},
        {"event": "resume", "ts": 1790000300},
        {"event": "bail", "cause": "revise-exhausted", "classification": "process",
         "phase": "refactor", "step": "2", "ts": 1790000400},
        {"event": "done", "pr": "https://github.com/o/r/pull/7", "ts": 1790000500}])
    monkeypatch.chdir(tmp_path)
    monkeypatch.delenv("VERI_LABEL", raising=False)

    lines = render(metrics, capsys).split("\n")
    bails = json.loads(render(metrics, capsys, ("108", "--json")))["run"]["bails"]

    at = lines.index("Lane: ready-for-agent") + 1
    assert lines[at:at + 2] == ["Bail: 1790000200 stuck", "Bail: 1790000400 revise-exhausted"]
    assert bails == [{"cause": "stuck", "classification": "system", "phase": "green", "step": "1"},
                     {"cause": "revise-exhausted", "classification": "process", "phase": "refactor", "step": "2"}]


def test_a_vish_takeover_prints_a_switch_line_among_the_bail_lines_after_lane_in_journal_order_6224(tmp_path, monkeypatch, capsys, metrics):
    write_log(tmp_path, ONE_STEP + [
        {"event": "bail", "cause": "stuck", "classification": "system", "ts": 1790000200},
        {"event": "vish-takeover", "mode": "fallback", "ts": 1790000300},
        {"event": "resume", "ts": 1790000350},
        {"event": "bail", "cause": "revise-exhausted", "classification": "process", "ts": 1790000400}])
    monkeypatch.chdir(tmp_path)
    monkeypatch.delenv("VERI_LABEL", raising=False)

    lines = render(metrics, capsys).split("\n")

    at = lines.index("Lane: ready-for-agent") + 1
    assert lines[at:at + 3] == ["Bail: 1790000200 stuck", "Switch to vish: 1790000300 fallback",
                                "Bail: 1790000400 revise-exhausted"]


def test_6645_the_report_prints_one_caused_by_line_from_the_last_event_between_the_bail_lines_and_suite_flakes(
        tmp_path, monkeypatch, capsys, metrics):
    write_log(tmp_path, ONE_STEP + [
        {"event": "caused-by", "caused_by": "8", "ts": 1790000100},
        {"event": "bail", "cause": "stuck", "classification": "system", "ts": 1790000200},
        {"event": "suite-flake", "files": "tests/a.py", "ts": 1790000300},
        {"event": "caused-by", "caused_by": "7", "ts": 1790000400}])
    monkeypatch.chdir(tmp_path)
    monkeypatch.delenv("VERI_LABEL", raising=False)

    lines = render(metrics, capsys).split("\n")

    at = lines.index("Lane: ready-for-agent")
    assert lines[at:at + 4] == ["Lane: ready-for-agent", "Bail: 1790000200 stuck", "Caused by: #7",
                                "Suite flakes: tests/a.py."]
    assert [line for line in lines if line.startswith("Caused by:")] == ["Caused by: #7"]


def test_6606_the_report_prints_one_codebase_health_line_from_the_last_event_between_the_lane_and_bail_lines(
        tmp_path, monkeypatch, capsys, metrics):
    write_log(tmp_path, ONE_STEP + [
        {"event": "codebase-health", "commit": "aaa111", "total_tests": "90", "ts": 1790000100},
        {"event": "bail", "cause": "stuck", "classification": "system", "ts": 1790000200},
        {"event": "codebase-health", "full_source": "ci", "full_seconds": "610", "build_bytes": "4096",
         "unit_tests": "40", "cores": "8", "commit": "bbb222", "ts": 1790000300}])
    monkeypatch.chdir(tmp_path)
    monkeypatch.delenv("VERI_LABEL", raising=False)

    lines = render(metrics, capsys).split("\n")

    at = lines.index("Lane: ready-for-agent")
    assert lines[at:at + 3] == [
        "Lane: ready-for-agent",
        "Codebase health: commit=bbb222 cores=8 unit_tests=40 build_bytes=4096 full_seconds=610 full_source=ci",
        "Bail: 1790000200 stuck"]
    assert len([line for line in lines if line.startswith("Codebase health:")]) == 1


def test_a_bail_or_vish_takeover_with_no_ts_prints_no_line_beside_the_ones_that_have_a_ts_6224(tmp_path, monkeypatch, capsys, metrics):
    write_log(tmp_path, ONE_STEP + [
        {"event": "bail", "cause": "stuck", "classification": "system", "ts": 1790000200},
        {"event": "bail", "cause": "no-ts-bail", "classification": "system"},
        {"event": "vish-takeover", "mode": "no-ts-mode"},
        {"event": "vish-takeover", "mode": "fallback", "ts": 1790000300}])
    monkeypatch.chdir(tmp_path)
    monkeypatch.delenv("VERI_LABEL", raising=False)

    lines = render(metrics, capsys).split("\n")

    assert [line for line in lines if line.startswith(("Bail: ", "Switch to vish: "))] == [
        "Bail: 1790000200 stuck", "Switch to vish: 1790000300 fallback"]


def test_a_bail_with_a_ts_and_no_cause_prints_unknown_in_the_causes_place_6224(tmp_path, monkeypatch, capsys, metrics):
    write_log(tmp_path, ONE_STEP + [{"event": "bail", "classification": "system", "ts": 1790000200}])
    monkeypatch.chdir(tmp_path)
    monkeypatch.delenv("VERI_LABEL", raising=False)

    lines = render(metrics, capsys).split("\n")

    assert [line for line in lines if line.startswith("Bail: ")] == ["Bail: 1790000200 unknown"]


def test_the_planned_count_is_the_number_of_ledger_steps_records_not_of_checkboxes(tmp_path, monkeypatch, capsys, metrics):
    text = ("# Plan\n"
            "  - [X] an indented done step\n"
            "-\t[ ] a tab after the dash\n"
            "* [ ] a star bullet\n"
            "- [y] a box that is neither open nor done\n"
            "text - [ ] a box mid-line\n"
            "- [ ] a plain open step\n")
    write_log(tmp_path, ONE_STEP)
    (tmp_path / ".tdd" / "issue-108.md").write_text(text)
    monkeypatch.chdir(tmp_path)

    out = render(metrics, capsys)

    assert "Steps done: 1 of 3 planned.\n" in out


@pytest.mark.parametrize("ledger", ["no step line", "a directory", "missing"])
def test_the_planned_count_is_unknown_for_a_ledger_with_no_step_line_or_none_readable(tmp_path, monkeypatch, capsys, metrics, ledger):
    write_log(tmp_path, ONE_STEP)
    path = tmp_path / ".tdd" / "issue-108.md"
    if ledger == "no step line":
        path.write_text("# Plan\n\n* [ ] not a step\n")
    elif ledger == "a directory":
        path.mkdir()
    monkeypatch.chdir(tmp_path)

    assert "Steps done: 1 of unknown planned.\n" in render(metrics, capsys)


def test_the_planned_count_drops_nul_bytes_before_reading_the_ledger(tmp_path, monkeypatch, capsys, metrics):
    write_log(tmp_path, ONE_STEP)
    (tmp_path / ".tdd" / "issue-108.md").write_bytes(b"- \0[ ] a step split by a NUL\n")
    monkeypatch.chdir(tmp_path)

    assert "Steps done: 1 of 1 planned.\n" in render(metrics, capsys)


def test_metrics_sh_over_a_ledger_that_is_not_utf8_exits_0_and_prints_its_report_with_nothing_on_stderr(tmp_path, run_cli, metrics):
    write_log(tmp_path, ONE_STEP)
    (tmp_path / ".tdd" / "issue-108.md").write_bytes(b"# Plan \xff\n- [ ] a step \xfe\xff\n")

    code, out, err = run_cli(metrics, ["108"], cwd=tmp_path)

    assert (code, err) == (0, "")
    assert "Steps done: 1 of 1 planned.\n" in out


def test_the_planned_count_counts_every_line_break_splitlines_finds_in_a_step_text(tmp_path, monkeypatch, capsys, metrics):
    write_log(tmp_path, ONE_STEP)
    (tmp_path / ".tdd" / "issue-108.md").write_bytes(
        b"- [ ] a\x0bb\n- [ ] c\x1cd\x1ee\n- [ ] f\rg\n")
    monkeypatch.chdir(tmp_path)

    assert "Steps done: 1 of 7 planned.\n" in render(metrics, capsys)


@pytest.mark.parametrize("log, raised", [
    (None, FileNotFoundError),
    ("not json\n", ValueError),
    ("[1, 2]\n", ValueError),
])
def test_a_missing_or_malformed_log_raises_before_anything_is_printed(tmp_path, monkeypatch, capsys, metrics, log, raised):
    (tmp_path / ".tdd").mkdir()
    if log is not None:
        write_log(tmp_path, ONE_STEP, raw=log)
    monkeypatch.chdir(tmp_path)

    with pytest.raises(raised):
        metrics.main(["108"])

    assert capsys.readouterr().out == ""


def test_a_non_numeric_secs_raises_while_the_log_is_read_before_the_first_line(tmp_path, monkeypatch, capsys, metrics):
    write_log(tmp_path, ONE_STEP + [{"event": "exit", "step": "1", "phase": "red", "attempt": "1",
                                     "status": "0", "secs": "abc"}])
    monkeypatch.chdir(tmp_path)

    with pytest.raises(ValueError):
        metrics.main(["108"])

    assert capsys.readouterr().out == ""


def test_an_exception_after_the_first_line_leaves_the_lines_before_it_on_stdout(tmp_path, monkeypatch, capsys, metrics):
    write_log(tmp_path, ONE_STEP + [{"event": "usage", "step": "1", "phase": "red", "attempt": "1",
                                     "actor": "developer", "model": 5}])
    monkeypatch.chdir(tmp_path)

    with pytest.raises(AttributeError):
        metrics.main(["108"])

    out = capsys.readouterr().out
    assert out.startswith("### 📊 Metrics — issue 108\n")
    assert "Steps done: 1 of unknown planned.\n" in out
    assert "Models requested" not in out


@pytest.mark.parametrize("ending, outcome", [
    ({"event": "done"}, "Outcome: the run landed — its draft PR is unknown.\n"),
    ({"event": "bail"}, "Outcome: the run bailed — unknown, a unknown failure.\n"),
    ({"event": "stop"}, "Outcome: the run was stopped — mode unknown, at unknown.\n"),
])
def test_an_ending_mark_missing_its_keys_prints_unknown_in_their_place(tmp_path, monkeypatch, capsys, metrics, ending, outcome):
    write_log(tmp_path, ONE_STEP + [ending])
    monkeypatch.chdir(tmp_path)

    assert outcome in render(metrics, capsys)


def test_a_resume_after_a_done_with_no_live_conductor_reads_unknown(tmp_path, monkeypatch, capsys, metrics):
    write_log(tmp_path, ONE_STEP + [{"event": "done", "pr": "https://example.test/pr/1"},
                                    {"event": "resume"}])
    monkeypatch.chdir(tmp_path)

    assert "Outcome: unknown — the log carries no mark ending the run.\n" in render(metrics, capsys)


def test_issue_2008_a_bail_then_resume_then_launch_with_a_live_conductor_prints_no_outcome_yet(tmp_path, monkeypatch, capsys, metrics):
    write_log(tmp_path, ONE_STEP + [{"event": "bail", "issue": "108", "cause": "stuck", "classification": "process"},
                                    {"event": "resume", "issue": "108"},
                                    {"event": "launch", "issue": "108", "step": "1", "phase": "red", "attempt": "1"}])
    (tmp_path / ".tdd" / "conductor.pid").write_text("%d\n" % os.getpid())
    fake_pid_file_ps(monkeypatch)
    monkeypatch.chdir(tmp_path)

    out = render(metrics, capsys)

    assert "Outcome: none yet — the run is still going.\n" in out
    assert "bailed" not in out


def test_issue_2008_a_run_with_no_mark_and_no_live_conductor_whose_latest_launch_ended_in_a_usage_limit_prints_it_hit_a_usage_limit(tmp_path, monkeypatch, capsys, metrics):
    write_log(tmp_path, ONE_STEP + [{"event": "launch", "issue": "108", "step": "2", "phase": "red", "attempt": "1"}])
    (tmp_path / ".tdd" / "conductor-108.log").write_text(
        json.dumps({"type": "system", "subtype": "init"}) + "\n"
        + json.dumps({"type": "result", "result": "You have hit your usage limit"}) + "\n")
    monkeypatch.chdir(tmp_path)

    assert "Outcome: the run hit a usage limit.\n" in render(metrics, capsys)


def test_issue_2008_a_run_with_no_mark_and_no_live_conductor_whose_latest_launch_has_no_result_prints_it_was_killed(tmp_path, monkeypatch, capsys, metrics):
    write_log(tmp_path, ONE_STEP + [{"event": "launch", "issue": "108", "step": "2", "phase": "red", "attempt": "1"}])
    (tmp_path / ".tdd" / "conductor-108.log").write_text(json.dumps({"type": "system", "subtype": "init"}) + "\n")
    monkeypatch.chdir(tmp_path)

    assert "Outcome: the run was killed — its conductor's latest launch left no result.\n" in render(metrics, capsys)


def test_issue_2008_the_outcome_is_whatever_run_end_answers_not_the_marks_the_log_carries(tmp_path, monkeypatch, capsys, metrics):
    import run_end
    write_log(tmp_path, ONE_STEP + [{"event": "done", "pr": "https://example.test/pr/1"}])
    monkeypatch.chdir(tmp_path)
    monkeypatch.setattr(run_end, "run_end", lambda run_dir: (False, None, {}))
    live = render(metrics, capsys)

    write_log(tmp_path, ONE_STEP)
    bail = {"event": "bail", "cause": "stuck", "classification": "process"}
    monkeypatch.setattr(run_end, "run_end", lambda run_dir: (True, "bailed", bail))
    ended = render(metrics, capsys)

    assert "Outcome: none yet — the run is still going.\n" in live
    assert "Outcome: the run bailed — stuck, a process failure.\n" in ended


def test_an_exit_whose_status_is_the_integer_2_is_not_counted_as_a_kill(tmp_path, monkeypatch, capsys, metrics):
    attempt = {"step": "1", "phase": "red", "attempt": "1", "secs": "0"}
    write_log(tmp_path, ONE_STEP + [dict(attempt, event="launch"), dict(attempt, event="exit", status=2),
                                    dict(attempt, event="launch", phase="green"),
                                    dict(attempt, event="exit", phase="green", status="2")])
    monkeypatch.chdir(tmp_path)

    phases = {row["phase"]: row["kills"] for row in table(render(metrics, capsys), "#### By phase")}

    assert phases == {"red": "0", "green": "1"}


def test_the_answered_models_are_comma_split_deduplicated_sorted_and_blank_names_dropped(tmp_path, monkeypatch, capsys, metrics):
    usage = {"event": "usage", "step": "1", "phase": "red", "actor": "developer"}
    write_log(tmp_path, ONE_STEP + [dict(usage, attempt="1", model="zeta,alpha"),
                                    dict(usage, attempt="2", model="alpha"),
                                    dict(usage, attempt="3", model=",mid,")])
    monkeypatch.setenv("VERI_MODEL", "")
    monkeypatch.setenv("VERI_MODEL_DEVELOPER", "opus")
    monkeypatch.delenv("VERI_MODEL_VERIFIER", raising=False)
    monkeypatch.delenv("VERI_MODEL_REVISE", raising=False)
    monkeypatch.chdir(tmp_path)

    assert ("Models requested: VERI_MODEL unset, VERI_MODEL_DEVELOPER opus, VERI_MODEL_VERIFIER unset, VERI_MODEL_REVISE unset, "
            "VERI_MODEL_REVISE_GREEN unset, VERI_EFFORT_VERIFIER unset; models that answered: alpha, mid, zeta.\n") in render(metrics, capsys)


def test_the_models_requested_line_lists_veri_model_revise_with_its_value_or_unset(tmp_path, monkeypatch, capsys, metrics):
    write_log(tmp_path, ONE_STEP + [{"event": "usage", "step": "1", "phase": "red", "attempt": "1",
                                     "actor": "developer", "model": "opus"}])
    monkeypatch.chdir(tmp_path)

    def requested():
        line = next(line for line in render(metrics, capsys).splitlines() if line.startswith("Models requested: "))
        return line[len("Models requested: "):line.index(";")].split(", ")

    monkeypatch.setenv("VERI_MODEL_REVISE", "opus")
    assert "VERI_MODEL_REVISE opus" in requested()

    monkeypatch.delenv("VERI_MODEL_REVISE")
    assert "VERI_MODEL_REVISE unset" in requested()


def test_4012_the_models_requested_line_lists_veri_model_revise_green_with_its_value_or_unset(
        tmp_path, monkeypatch, capsys, metrics):
    write_log(tmp_path, ONE_STEP + [{"event": "usage", "step": "1", "phase": "green", "attempt": "2",
                                     "actor": "developer", "model": "sonnet"}])
    monkeypatch.chdir(tmp_path)

    def requested():
        line = next(line for line in render(metrics, capsys).splitlines() if line.startswith("Models requested: "))
        return line[len("Models requested: "):line.index(";")].split(", ")

    monkeypatch.setenv("VERI_MODEL_REVISE_GREEN", "sonnet")
    with_knob = requested()
    monkeypatch.delenv("VERI_MODEL_REVISE_GREEN")
    assert (with_knob[-2], requested()[-2]) == ("VERI_MODEL_REVISE_GREEN sonnet", "VERI_MODEL_REVISE_GREEN unset")


def test_4013_the_models_requested_line_reads_veri_effort_verifier_off_the_verifiers_launch_events_not_the_environment(
        tmp_path, monkeypatch, capsys, metrics):
    usage = {"event": "usage", "step": "1", "phase": "green", "attempt": "1", "actor": "verifier", "model": "sonnet"}
    launch = {"event": "launch", "step": "1", "phase": "green", "attempt": "1", "actor": "verifier",
              "name": "verify-green", "cmd": "x", "model": "sonnet"}
    monkeypatch.chdir(tmp_path)

    def requested(events):
        write_log(tmp_path, ONE_STEP + events)
        line = next(line for line in render(metrics, capsys).splitlines() if line.startswith("Models requested: "))
        return line[len("Models requested: "):line.index(";")].split(", ")[-1]

    monkeypatch.setenv("VERI_EFFORT_VERIFIER", "high")
    assert [requested([launch, usage]), requested([dict(launch, effort="low"), usage]),
            requested([dict(launch, effort="low"), dict(launch, attempt="2", effort="max"), usage])] == [
        "VERI_EFFORT_VERIFIER unset", "VERI_EFFORT_VERIFIER low", "VERI_EFFORT_VERIFIER low,max"]


def test_4013_a_launch_event_whose_effort_is_not_a_string_is_skipped_and_the_models_requested_line_still_printed(
        tmp_path, monkeypatch, capsys, metrics):
    usage = {"event": "usage", "step": "1", "phase": "green", "attempt": "1", "actor": "verifier", "model": "sonnet"}
    launch = {"event": "launch", "step": "1", "phase": "green", "attempt": "1", "actor": "verifier",
              "name": "verify-green", "cmd": "x", "model": "sonnet"}
    write_log(tmp_path, ONE_STEP + [dict(launch, effort=5), dict(launch, attempt="2", effort=["low"]),
                                    dict(launch, attempt="3", effort="max"), usage])
    monkeypatch.chdir(tmp_path)

    line = next(line for line in render(metrics, capsys).splitlines() if line.startswith("Models requested: "))

    assert line[len("Models requested: "):line.index(";")].split(", ")[-1] == "VERI_EFFORT_VERIFIER max"


def test_a_revise_mark_with_no_budget_prints_a_question_mark_for_it(tmp_path, monkeypatch, capsys, metrics):
    write_log(tmp_path, ONE_STEP + [{"event": "launch", "step": "1", "phase": "red", "attempt": "1"},
                                    {"event": "launch", "step": "2", "phase": "red", "attempt": "1"},
                                    {"event": "revise", "step": "1", "phase": "green"},
                                    {"event": "revise", "step": "2", "phase": "red"},
                                    {"event": "revise", "step": "2", "phase": "green", "budget": "2"}])
    monkeypatch.chdir(tmp_path)

    steps = {row["step"]: row["revise"] for row in table(render(metrics, capsys), "#### By step")}

    assert steps == {"1": "1/?", "2": "red 1/?, green 1/2"}


def test_a_refactor_mark_with_empty_transforms_prints_its_by_step_and_per_pass_cells(tmp_path, monkeypatch, capsys, metrics):
    write_log(tmp_path, ONE_STEP + [{"event": "launch", "step": "1", "phase": "refactor", "attempt": "1"},
                                    {"event": "refactor", "step": "1", "pass": "1", "transforms": "",
                                     "budget": "3", "stopped": "budget"}])
    monkeypatch.chdir(tmp_path)

    out = render(metrics, capsys)

    assert [row["refactor"] for row in table(out, "#### By step")] == ["?/3"]
    assert [row["refactor"] for row in table(out, "#### By refactor pass")] == ["/3"]


def test_a_pass_whose_verify_refactor_was_skipped_reads_skipped_beside_a_verified_pass_keeping_its_pass(tmp_path, monkeypatch, capsys, metrics):
    write_log(tmp_path, [{"event": "step-start", "step": "1", "ts": 100},
                         {"event": "launch", "step": "1", "phase": "refactor", "attempt": "1"},
                         {"event": "refactor", "step": "1", "pass": "1", "transforms": "2", "budget": "3",
                          "stopped": "nothing-structural"},
                         {"event": "verdict", "step": "1", "phase": "refactor", "verdict": "PASS"},
                         {"event": "step-done", "step": "1", "ts": 160},
                         {"event": "step-start", "step": "2", "ts": 200},
                         {"event": "refactor", "step": "2", "pass": "1", "transforms": "0", "budget": "3",
                          "stopped": "nothing-structural"},
                         {"event": "verify-refactor-skipped", "step": "2", "reason": "nothing-landed"},
                         {"event": "step-done", "step": "2", "ts": 260}])
    monkeypatch.chdir(tmp_path)

    rows = table(render(metrics, capsys), "#### By refactor pass")

    assert {row["step"]: row["verdict"] for row in rows} == {"1": "PASS", "2": "skipped"}


def test_test_runs_without_seconds_are_skipped_and_a_run_without_a_tier_lands_in_unknown_padded(tmp_path, monkeypatch, capsys, metrics):
    write_log(tmp_path, ONE_STEP + [{"event": "test-run", "tier": "fast", "seconds": 3},
                                    {"event": "test-run", "tier": "fast", "seconds": ""},
                                    {"event": "test-run", "tier": "fast"},
                                    {"event": "test-run", "tier": "fast", "seconds": 4},
                                    {"event": "test-run", "seconds": 7}])
    monkeypatch.chdir(tmp_path)

    out = render(metrics, capsys)

    assert ("#### Test-command seconds, by tier\n\n"
            "| tier | run 1 s | run 2 s |\n"
            "| --- | ---: | ---: |\n"
            "| fast | 3 | 4 |\n"
            "| unknown | 7 |  |\n") in out


def test_a_structural_pass_mark_with_neither_stopped_nor_transforms_prints_stopped_question_mark(tmp_path, monkeypatch, capsys, metrics):
    write_log(tmp_path, ONE_STEP + [{"event": "structural-pass"}])
    monkeypatch.chdir(tmp_path)

    assert "#### Structural pass\n\nStopped: ?\n" in render(metrics, capsys)


def test_refactor_totals_sum_every_pass_of_a_step_not_just_the_last(tmp_path, monkeypatch, capsys, metrics):
    write_log(tmp_path, [{"event": "step-start", "step": "1", "ts": 100},
                         {"event": "refactor", "step": "1", "pass": "1", "transforms": "2", "budget": "3",
                          "stopped": "budget"},
                         {"event": "refactor", "step": "1", "pass": "2", "transforms": "0", "budget": "3",
                          "stopped": "nothing-left"},
                         {"event": "step-done", "step": "1", "ts": 160},
                         {"event": "structural-pass", "transforms": "0", "budget": "3",
                          "stopped": "nothing-structural"}])
    monkeypatch.chdir(tmp_path)

    out = render(metrics, capsys)

    assert "#### Refactor totals" in out.split("\n")
    assert out.index("#### Structural pass") < out.index("#### Refactor totals")
    assert [row for row in table(out, "#### Refactor totals") if row["step"] != "issue"] == [
        {"step": "1", "passes": "2", "transforms": "2", "landed nothing": "1",
         "stopped": "budget 1, nothing-left 1"}]


def test_refactor_totals_end_with_an_issue_row_summing_every_step_and_the_structural_pass(tmp_path, monkeypatch, capsys, metrics):
    write_log(tmp_path, [{"event": "step-start", "step": "1", "ts": 100},
                         {"event": "refactor", "step": "1", "pass": "1", "transforms": "2", "budget": "3",
                          "stopped": "budget"},
                         {"event": "refactor", "step": "1", "pass": "2", "transforms": "0", "budget": "3",
                          "stopped": "nothing-left"},
                         {"event": "step-done", "step": "1", "ts": 160},
                         {"event": "step-start", "step": "2", "ts": 200},
                         {"event": "refactor", "step": "2", "pass": "1", "transforms": "1", "budget": "3",
                          "stopped": "nothing-left"},
                         {"event": "step-done", "step": "2", "ts": 260},
                         {"event": "structural-pass", "transforms": "0", "budget": "3",
                          "stopped": "nothing-structural"}])
    monkeypatch.chdir(tmp_path)

    rows = table(render(metrics, capsys), "#### Refactor totals")

    assert [row["step"] for row in rows][-1:] == ["issue"]
    assert [row for row in rows if row["step"] == "issue"] == [
        {"step": "issue", "passes": "4", "transforms": "3", "landed nothing": "2",
         "stopped": "budget 1, nothing-left 2, nothing-structural 1"}]


def test_issue_row_counts_a_structural_pass_that_landed_transforms_as_a_pass_with_its_transforms_and_not_as_landing_nothing(tmp_path, monkeypatch, capsys, metrics):
    write_log(tmp_path, [{"event": "step-start", "step": "1", "ts": 100},
                         {"event": "refactor", "step": "1", "pass": "1", "transforms": "1", "budget": "3",
                          "stopped": "nothing-left"},
                         {"event": "step-done", "step": "1", "ts": 160},
                         {"event": "structural-pass", "transforms": "2", "budget": "2",
                          "stopped": "budget-spent"}])
    monkeypatch.chdir(tmp_path)

    rows = table(render(metrics, capsys), "#### Refactor totals")

    assert [row for row in rows if row["step"] == "issue"] == [
        {"step": "issue", "passes": "2", "transforms": "3", "landed nothing": "0",
         "stopped": "budget-spent 1, nothing-left 1"}]


def test_issue_row_counts_a_structural_pass_without_transforms_in_passes_and_stopped_only_printing_question_marks(tmp_path, monkeypatch, capsys, metrics):
    write_log(tmp_path, [{"event": "step-start", "step": "1", "ts": 100},
                         {"event": "refactor", "step": "1", "pass": "1", "transforms": "1", "budget": "3",
                          "stopped": "nothing-left"},
                         {"event": "step-done", "step": "1", "ts": 160},
                         {"event": "structural-pass", "stopped": "nothing-structural"}])
    monkeypatch.chdir(tmp_path)

    rows = table(render(metrics, capsys), "#### Refactor totals")

    assert [row for row in rows if row["step"] == "issue"] == [
        {"step": "issue", "passes": "2", "transforms": "?", "landed nothing": "?",
         "stopped": "nothing-left 1, nothing-structural 1"}]


def test_a_refactor_event_without_transforms_counts_as_a_pass_and_prints_question_marks_in_the_step_and_issue_rows(tmp_path, monkeypatch, capsys, metrics):
    write_log(tmp_path, [{"event": "step-start", "step": "1", "ts": 100},
                         {"event": "refactor", "step": "1", "pass": "1", "budget": "3", "stopped": "nothing-left"},
                         {"event": "step-done", "step": "1", "ts": 160},
                         {"event": "step-start", "step": "2", "ts": 200},
                         {"event": "refactor", "step": "2", "pass": "1", "transforms": "0", "budget": "3",
                          "stopped": "nothing-left"},
                         {"event": "step-done", "step": "2", "ts": 260}])
    monkeypatch.chdir(tmp_path)

    rows = table(render(metrics, capsys), "#### Refactor totals")

    assert rows == [
        {"step": "1", "passes": "1", "transforms": "?", "landed nothing": "?", "stopped": "nothing-left 1"},
        {"step": "2", "passes": "1", "transforms": "0", "landed nothing": "1", "stopped": "nothing-left 1"},
        {"step": "issue", "passes": "2", "transforms": "?", "landed nothing": "?", "stopped": "nothing-left 2"}]


def test_two_main_calls_in_one_process_render_independent_reports(tmp_path, monkeypatch, capsys, metrics):
    one, many = tmp_path / "one", tmp_path / "many"
    attempt = {"step": "1", "phase": "red", "attempt": "1", "secs": "5"}
    for root, launches in ((one, 1), (many, 3)):
        root.mkdir()
        write_log(root, ONE_STEP + [dict(attempt, event="launch"), dict(attempt, event="exit", status="0")] * launches
                  + [{"event": "done", "pr": "p"}])

    monkeypatch.chdir(one)
    first = render(metrics, capsys)
    monkeypatch.chdir(many)
    render(metrics, capsys)
    monkeypatch.chdir(one)
    again = render(metrics, capsys)

    assert again == first
    assert [row["attempts"] for row in table(first, "#### By phase")] == ["1"]


def leaf(step, ts, actor, phase, attempt, secs, status="0", usage=None, verdict=None, retries=0):
    mark = {"issue": "108", "actor": actor, "phase": phase, "step": step, "attempt": str(attempt)}
    events = [dict(mark, ts=ts, event="launch", name="%s-%s" % (actor, phase))]
    events += [dict(mark, ts=ts + i + 1, event="retry", cause="no heartbeat") for i in range(retries)]
    events.append(dict(mark, ts=ts + secs, event="exit", status=status, secs=str(secs)))
    if usage is not None:
        events.append(dict(mark, ts=ts + secs, event="usage", **usage))
    if verdict is not None:
        events.append(dict(mark, ts=ts + secs, event="verdict", verdict=verdict))
    return events


def conductor(step, ts, event, phase="", **fields):
    return [{"ts": ts, "issue": "108", "actor": "conductor", "phase": phase, "step": step, "event": event,
             "attempt": "", **fields}]


def cost(turns, dollars, tokens, api_ms="0"):
    return dict(zip(["input_tokens", "output_tokens", "cache_read_input_tokens", "cache_creation_input_tokens"],
                    map(str, tokens), strict=True),
                duration_ms="0", duration_api_ms=str(api_ms), num_turns=str(turns), total_cost_usd=dollars)


def cells(out, heading, columns):
    rows = table(out, heading)
    key = next(iter(rows[0]))
    return {row[key]: [row[c] for c in columns] for row in rows}


def test_main_reports_counts_budgets_times_costs_rework_and_waste_per_phase_and_step(tmp_path, monkeypatch, capsys, metrics):
    def report(name, events):
        root = tmp_path / name
        root.mkdir()
        write_log(root, events)
        monkeypatch.chdir(root)
        return render(metrics, capsys)

    COUNTS = ["attempts", "PASS", "REJECT", "kills"]
    COSTS = ["turns", "input", "output", "cache read", "cache creation", "$"]
    LOST = ["rework wall s", "rework $", "waste wall s", "waste $"]

    phases = report("phases", conductor("s", 990, "step-start")
                    + leaf("s", 1000, "developer", "red", 1, 100) + leaf("s", 1110, "verifier", "red", 1, 20, verdict="PASS")
                    + leaf("s", 1200, "developer", "green", 1, 100) + leaf("s", 1310, "verifier", "green", 1, 20, verdict="REJECT")
                    + leaf("s", 1340, "developer", "green", 2, 60) + leaf("s", 1410, "verifier", "green", 2, 20, verdict="REJECT")
                    + leaf("s", 1440, "developer", "green", 3, 60, status="2") + leaf("s", 1510, "developer", "green", 3, 60, status="2")
                    + leaf("s", 1580, "developer", "green", 3, 60, status="2") + leaf("s", 1650, "developer", "green", 3, 50)
                    + leaf("s", 1710, "verifier", "green", 3, 20, verdict="PASS") + conductor("s", 1740, "step-done"))
    assert cells(phases, "#### By phase", COUNTS) == {"red": ["2", "1", "0", "0"], "green": ["9", "1", "2", "3"]}

    steps = report("steps", conductor("one", 2000, "step-start")
                   + leaf("one", 2010, "developer", "red", 1, 90) + leaf("one", 2110, "verifier", "red", 1, 20, verdict="PASS")
                   + leaf("one", 2200, "developer", "green", 1, 100) + leaf("one", 2310, "verifier", "green", 1, 20, verdict="PASS")
                   + conductor("one", 2340, "step-done") + conductor("two", 2400, "step-start")
                   + leaf("two", 2410, "developer", "red", 1, 90) + leaf("two", 2510, "verifier", "red", 1, 20, verdict="PASS")
                   + leaf("two", 2600, "developer", "green", 1, 100) + leaf("two", 2710, "verifier", "green", 1, 20, verdict="REJECT")
                   + leaf("two", 2740, "developer", "green", 2, 120, status="2", retries=1)
                   + leaf("two", 2870, "developer", "green", 2, 180, status="2", retries=2)
                   + leaf("two", 3060, "developer", "green", 2, 120, status="2", retries=1)
                   + leaf("two", 3190, "developer", "green", 2, 60) + leaf("two", 3260, "verifier", "green", 2, 20, verdict="REJECT"))
    assert cells(steps, "#### By step", COUNTS + ["retries"]) == {
        "one": ["4", "2", "0", "0", "0"], "two": ["9", "1", "2", "3", "4"]}

    def budgeted(step, ts, revises, transforms, stopped):
        events = conductor(step, ts, "step-start") + leaf(step, ts + 10, "developer", "red", 1, 90)
        events += leaf(step, ts + 110, "verifier", "red", 1, 20, verdict="PASS")
        for attempt in range(1, revises + 2):
            at = ts + 100 * attempt + 100
            events += leaf(step, at, "developer", "green", attempt, 60)
            events += leaf(step, at + 70, "verifier", "green", attempt, 20,
                           verdict="PASS" if attempt == revises + 1 else "REJECT")
            if attempt <= revises:
                events += conductor(step, at + 90, "revise", phase="green", attempt=str(attempt), budget="3")
        at = ts + 100 * revises + 300
        events += leaf(step, at, "developer", "refactor", 1, 150)
        events += conductor(step, at + 160, "refactor", phase="refactor", transforms=transforms, budget="5", stopped=stopped)
        events += leaf(step, at + 170, "verifier", "refactor", 1, 20, verdict="PASS")
        return events + conductor(step, at + 200, "step-done")

    budgets = report("budgets", budgeted("frugal", 4000, 1, "2", "nothing left to tidy")
                     + budgeted("spendthrift", 5000, 3, "5", "budget"))
    assert cells(budgets, "#### By step", ["revise", "refactor", "stopped"]) == {
        "frugal": ["1/3", "2/5", "nothing left to tidy"], "spendthrift": ["3/3", "5/5", "budget"]}

    def api(ms):
        return cost(9, "0.5", (1000, 2000, 3000, 4000), api_ms=ms)

    times = report("times", conductor("brisk", 7000, "step-start")
                   + leaf("brisk", 7010, "developer", "red", 1, 90, usage=api(70000))
                   + leaf("brisk", 7110, "verifier", "red", 1, 20, usage=api(15000), verdict="PASS")
                   + leaf("brisk", 7200, "developer", "green", 1, 100, usage=api(80000))
                   + leaf("brisk", 7310, "verifier", "green", 1, 20, usage=api(10000), verdict="PASS")
                   + conductor("brisk", 7400, "step-done") + conductor("slow", 8000, "step-start")
                   + leaf("slow", 8010, "developer", "red", 1, 80, usage=api(60000))
                   + leaf("slow", 8110, "verifier", "red", 1, 20, usage=api(10000), verdict="PASS")
                   + leaf("slow", 8200, "developer", "green", 1, 100, usage=api(85000))
                   + leaf("slow", 8310, "verifier", "green", 1, 20, usage=api(10000), verdict="REJECT")
                   + conductor("slow", 8340, "revise", phase="green", attempt="1", budget="3")
                   + leaf("slow", 8350, "developer", "green", 2, 70, status="2")
                   + leaf("slow", 8430, "developer", "green", 2, 60, usage=api(45000))
                   + leaf("slow", 8500, "verifier", "green", 2, 20, usage=api(10000), verdict="PASS")
                   + conductor("slow", 8600, "step-done") + conductor("slow", 8700, "done", pr="https://example.test/pr/999"))
    assert cells(times, "#### By phase", ["wall s", "API s"]) == {"red": ["210", "155"], "green": ["390", "240"]}
    assert cells(times, "#### By step", ["wall s", "API s"]) == {"brisk": ["400", "175"], "slow": ["600", "220"]}
    assert "Wall time for the issue: 1700 s," in times

    def priced(step, ts, red, verify_red, green, verify_green):
        return (conductor(step, ts, "step-start")
                + leaf(step, ts + 10, "developer", "red", 1, 90, usage=cost(*red))
                + leaf(step, ts + 110, "verifier", "red", 1, 20, usage=cost(*verify_red), verdict="PASS")
                + leaf(step, ts + 200, "developer", "green", 1, 100, usage=cost(*green))
                + leaf(step, ts + 310, "verifier", "green", 1, 20, usage=cost(*verify_green), verdict="PASS")
                + conductor(step, ts + 400, "step-done"))

    costs = report("costs", priced("cheap", 9000, (3, "0.10", (100, 200, 1000, 400)), (2, "0.05", (50, 30, 500, 100)),
                                   (7, "0.40", (300, 600, 4000, 900)), (4, "0.20", (120, 70, 900, 300)))
                   + priced("dear", 9500, (6, "0.25", (210, 340, 2200, 600)), (2, "0.05", (40, 60, 700, 200)),
                            (9, "0.55", (500, 800, 6000, 1500)), (3, "0.15", (90, 110, 1100, 400)))
                   + conductor("dear", 9910, "done", pr="https://example.test/pr/999"))
    assert cells(costs, "#### By phase", COSTS) == {
        "red": ["13", "400", "630", "4400", "1300", "0.45"], "green": ["23", "1010", "1580", "12000", "3100", "1.30"]}
    assert cells(costs, "#### By step", COSTS) == {
        "cheap": ["16", "570", "900", "6400", "1700", "0.75"], "dear": ["20", "840", "1310", "10000", "2700", "1.00"]}
    assert cells(costs, "#### Total", COSTS) == {"total": ["36", "1410", "2210", "16400", "4400", "1.75"]}
    assert ("Cost is every leaf of the run, and the conductor own spending is not in it: "
            "this log carries no usage record of the conductor own.\n") in costs

    counted = report("counted", conductor("one", 9000, "step-start")
                     + leaf("one", 9010, "developer", "red", 1, 90, usage=cost(3, "0.10", (100, 200, 1000, 400)))
                     + conductor("one", 9110, "step-done")
                     + [dict(conductor("", 9200, "usage")[0], **cost(12, "0.90", (800, 400, 20000, 2500)))])
    assert ("Cost is every leaf of the run, and the conductor own closing accounting with them, "
            "which this log carries.\n") in counted

    def reworked(step, ts, red, verify_red, green):
        events = (conductor(step, ts, "step-start")
                  + leaf(step, ts + 10, "developer", "red", 1, red[0], usage=cost(3, red[1], (1, 1, 1, 1)))
                  + leaf(step, ts + 50, "verifier", "red", 1, verify_red[0], usage=cost(2, verify_red[1], (1, 1, 1, 1)),
                         verdict="PASS"))
        for attempt, (secs, dollars, verify_secs, verify_dollars, verdict) in enumerate(green, 1):
            at = ts + 100 * attempt
            events += leaf(step, at, "developer", "green", attempt, secs, usage=cost(5, dollars, (1, 1, 1, 1)))
            events += leaf(step, at + secs, "verifier", "green", attempt, verify_secs,
                           usage=cost(2, verify_dollars, (1, 1, 1, 1)), verdict=verdict)
            if verdict == "REJECT":
                events += conductor(step, at + secs + verify_secs, "revise", phase="green", attempt=str(attempt), budget="3")
        return events

    rework = report("rework", reworked("unrejected", 100, (90, "0.11"), (20, "0.07"), [(80, "0.22", 10, "0.13", "PASS")])
                    + conductor("unrejected", 400, "step-done")
                    + reworked("recovered", 500, (30, "0.03"), (10, "0.02"),
                               [(100, "0.40", 20, "0.10", "REJECT"), (60, "0.24", 20, "0.06", "PASS")])
                    + conductor("recovered", 900, "step-done") + conductor("recovered", 910, "done", pr="p"))
    assert cells(rework, "#### Rework and waste, by phase", LOST) == {
        "red": ["0", "0.00", "0", "0.00"], "green": ["120", "0.50", "0", "0.00"]}

    bail = report("bail", reworked("landed", 7000, (30, "0.03"), (10, "0.02"), [(40, "0.05", 10, "0.01", "PASS")])
                  + conductor("landed", 7200, "step-done")
                  + reworked("bailed", 7300, (100, "0.40"), (20, "0.10"),
                             [(60, "0.20", 20, "0.05", "REJECT"), (50, "0.10", 10, "0.05", "REJECT")])
                  + conductor("bailed", 7700, "bail", phase="green", cause="revise-budget", classification="process"))
    assert cells(bail, "#### Rework and waste, by phase", LOST) == {
        "red": ["0", "0.00", "120", "0.50"], "green": ["0", "0.00", "140", "0.40"]}


def test_main_reports_steps_done_of_planned_the_outcome_and_the_issue_wall_summed_over_a_resumed_run(tmp_path, monkeypatch, capsys, metrics):
    def report(name, events, done, pending=()):
        root = tmp_path / name
        root.mkdir()
        write_log(root, events)
        (root / ".tdd" / "issue-108.md").write_text(
            "".join("- [x] %s\n" % step for step in done) + "".join("- [ ] %s\n" % step for step in pending))
        monkeypatch.chdir(root)
        return render(metrics, capsys)

    def ran(step, ts, gap=100):
        return conductor(step, ts, "step-start") + conductor(step, ts + gap, "step-done")

    resumed_wall = "Wall time for the issue: 270 s,"
    first_event_wall = "Wall time for the issue: 250 s,"

    system = report("system", ran("a", 11000) + conductor("b", 11200, "step-start")
                    + conductor("b", 11300, "bail", phase="green", cause="killed-stuck", classification="system"),
                    ["a"], ["b", "c"])
    assert "Steps done: 1 of 3 planned." in system
    assert "Outcome: the run bailed — killed-stuck, a system failure." in system

    process = report("process", ran("a", 12000) + ran("b", 12200) + conductor("c", 12400, "step-start")
                     + conductor("c", 12500, "bail", phase="green", cause="revise-exhausted", classification="process"),
                     ["a", "b"], ["c", "d"])
    assert "Steps done: 2 of 4 planned." in process
    assert "Outcome: the run bailed — revise-exhausted, a process failure." in process

    landed = report("landed", ran("a", 13000) + ran("b", 13200)
                    + conductor("b", 13400, "done", pr="https://github.com/ztrange/veri/pull/999"), ["a", "b"])
    assert "Steps done: 2 of 2 planned." in landed
    assert "Outcome: the run landed — its draft PR is https://github.com/ztrange/veri/pull/999." in landed
    assert "Wall time for the issue: 400 s," in landed

    unmarked = report("unmarked", leaf("a", 14000, "developer", "red", 1, 100)
                      + leaf("a", 14110, "verifier", "red", 1, 20, verdict="PASS"), [], ["a", "b"])
    assert "Steps done: unknown of 2 planned." in unmarked

    pinned = report("pinned", ran("a", 15000) + conductor("b", 15200, "step-start") + conductor("b", 15300, "pin", phase="pin"),
                    ["a", "b"])
    assert "Steps done: 2 of 2 planned." in pinned

    two_pins = report("two_pins", conductor("a", 16000, "step-start") + conductor("a", 16100, "pin", phase="pin")
                      + conductor("b", 16200, "step-start") + conductor("b", 16300, "pin", phase="pin") + ran("c", 16400),
                      ["a", "b", "c"])
    assert "Steps done: 3 of 3 planned." in two_pins

    unpinned = report("unpinned", ran("a", 17000) + ran("b", 17200) + conductor("c", 17400, "step-start")
                      + leaf("c", 17500, "developer", "red", 1, 10)[:1], ["a", "b"], ["c"])
    assert "Steps done: 2 of 3 planned." in unpinned

    rerun = report("rerun", conductor("a", 18200, "step-start")
                   + conductor("a", 18250, "bail", cause="poisoned-baseline", classification="system")
                   + conductor("a", 18300, "resume") + conductor("a", 18400, "step-done")
                   + conductor("a", 18520, "done", pr="https://github.com/ztrange/veri/pull/998"), ["a"])
    assert "Outcome: the run landed — its draft PR is https://github.com/ztrange/veri/pull/998." in rerun
    assert "bail" not in rerun.split("Outcome:")[1].split("\n")[0]
    assert resumed_wall in rerun

    single = report("single", ran("a", 19000, gap=150)
                    + conductor("a", 19250, "bail", phase="green", cause="killed-stuck", classification="system"), ["a"])
    assert first_event_wall in single
    assert "Outcome: the run bailed — killed-stuck, a system failure." in single

    accrued = report("accrued", conductor("a", 20000, "step-start")
                     + leaf("a", 20010, "developer", "red", 1, 100, usage=cost(3, "0.25", (100, 200, 300, 400)))
                     + leaf("a", 20120, "verifier", "red", 1, 20, usage=cost(2, "0.10", (10, 20, 30, 40)), verdict="REJECT")
                     + conductor("a", 20200, "bail", cause="poisoned-baseline", classification="system")
                     + conductor("a", 20300, "resume")
                     + leaf("a", 20310, "developer", "red", 2, 60, usage=cost(4, "0.40", (1000, 2000, 3000, 4000)))
                     + leaf("a", 20380, "verifier", "red", 2, 30, usage=cost(1, "0.05", (1, 2, 3, 4)), verdict="PASS")
                     + conductor("a", 20500, "step-done")
                     + conductor("a", 20600, "done", pr="https://github.com/ztrange/veri/pull/997"), ["a"])
    assert cells(accrued, "#### By phase", ["attempts", "PASS", "REJECT", "kills", "wall s"]) == {
        "red": ["4", "1", "1", "0", "210"]}
    assert cells(accrued, "#### By phase", ["turns", "input", "output", "cache read", "cache creation", "$"]) == {
        "red": ["10", "1111", "2222", "3333", "4444", "0.80"]}
    assert cells(accrued, "#### Total", ["turns", "input", "output", "cache read", "cache creation", "$"]) == {
        "total": ["10", "1111", "2222", "3333", "4444", "0.80"]}


def test_issue_934_a_ticked_full_suite_line_with_no_step_done_mark_counts_as_done(tmp_path, monkeypatch, capsys, metrics):
    events = []
    for i, step in enumerate("abcd"):
        events += conductor(step, 30000 + 200 * i, "step-start") + conductor(step, 30100 + 200 * i, "step-done")
    write_log(tmp_path, events)
    (tmp_path / ".tdd" / "issue-108.md").write_text(
        "".join("- [x] %s\n" % step for step in "abcd") + "- [x] the full suite passes ⟦full-suite⟧ ⟦criterion 1⟧\n")
    monkeypatch.chdir(tmp_path)

    assert "Steps done: 5 of 5 planned.\n" in render(metrics, capsys)


def test_issue_934_an_unticked_full_suite_line_does_not_count_as_done(tmp_path, monkeypatch, capsys, metrics):
    events = []
    for i, step in enumerate("abcd"):
        events += conductor(step, 30000 + 200 * i, "step-start") + conductor(step, 30100 + 200 * i, "step-done")
    write_log(tmp_path, events)
    (tmp_path / ".tdd" / "issue-108.md").write_text(
        "".join("- [x] %s\n" % step for step in "abcd") + "- [ ] the full suite passes ⟦full-suite⟧ ⟦criterion 1⟧\n")
    monkeypatch.chdir(tmp_path)

    assert "Steps done: 4 of 5 planned.\n" in render(metrics, capsys)


def test_4625_a_resumed_run_whose_ledger_has_every_step_done_counts_them_all_without_the_earlier_step_done_marks(
        tmp_path, monkeypatch, capsys, metrics):
    write_log(tmp_path, conductor("a", 30000, "step-start") + conductor("c", 30500, "resume")
              + conductor("c", 30600, "step-start") + conductor("c", 30700, "step-done"))
    (tmp_path / ".tdd" / "issue-108.md").write_text("".join("- [x] %s\n" % step for step in "abc"))
    monkeypatch.chdir(tmp_path)

    assert "Steps done: 3 of 3 planned.\n" in render(metrics, capsys)


def test_4625_a_ledger_step_ticked_green_but_still_refactor_pending_is_not_counted_as_done(
        tmp_path, monkeypatch, capsys, metrics):
    ledger = importlib.import_module("veri.ledger")
    write_log(tmp_path, conductor("a", 30000, "step-start") + conductor("a", 30100, "step-done")
              + conductor("b", 30200, "step-start"))
    (tmp_path / ".tdd" / "issue-108.md").write_text("- [x] a\n- [x] b%s\n" % ledger.PENDING_MARK)
    monkeypatch.chdir(tmp_path)

    assert "Steps done: 1 of 2 planned.\n" in render(metrics, capsys)


@pytest.mark.parametrize("ledger", ["a directory", "missing"])
def test_4625_a_log_with_no_step_done_and_no_readable_ledger_reports_steps_done_as_unknown(
        tmp_path, monkeypatch, capsys, metrics, ledger):
    write_log(tmp_path, conductor("a", 30000, "step-start"))
    if ledger == "a directory":
        (tmp_path / ".tdd" / "issue-108.md").mkdir()
    monkeypatch.chdir(tmp_path)

    assert "Steps done: unknown of unknown planned.\n" in render(metrics, capsys)


def test_4625_a_log_with_no_step_done_folded_without_a_ledger_reports_steps_done_as_unknown(tmp_path, capsys, metrics):
    write_log(tmp_path, conductor("a", 30000, "step-start"))

    out = metrics.report("108", str(tmp_path / ".tdd" / "events.jsonl"), None)

    assert "Steps done: unknown of unknown planned.\n" in out


def test_issue_934_a_step_of_cover_transform_and_diff_phases_prints_no_unknown_budget_cell(tmp_path, monkeypatch, capsys, metrics):
    events = conductor("1", 40000, "step-start")
    events += leaf("1", 40010, "developer", "cover", 1, 20) + leaf("1", 40040, "verifier", "cover", 1, 10, verdict="PASS")
    events += leaf("1", 40060, "developer", "transform", 1, 20) + leaf("1", 40090, "verifier", "transform", 1, 10, verdict="PASS")
    events += leaf("1", 40110, "developer", "diff", 1, 20) + leaf("1", 40140, "verifier", "diff", 1, 10, verdict="PASS")
    events += conductor("1", 40160, "step-done")
    write_log(tmp_path, events)
    monkeypatch.chdir(tmp_path)

    budgets = cells(render(metrics, capsys), "#### By step", ["revise", "refactor", "stopped"])["1"]

    assert budgets == ["n/a", "n/a", "n/a"]


@pytest.mark.parametrize("mark, column, expected", [
    (conductor("1", 40150, "revise", phase="transform", budget="3"), 0, "1/3"),
    (conductor("1", 40150, "refactor", phase="refactor", transforms="2", budget="4", stopped="budget-spent", **{"pass": "1"}), 1, "2/4"),
])
def test_issue_934_a_step_of_cover_transform_and_diff_phases_with_a_budget_mark_still_prints_it(tmp_path, monkeypatch, capsys, metrics, mark, column, expected):
    events = conductor("1", 40000, "step-start")
    events += leaf("1", 40010, "developer", "cover", 1, 20) + leaf("1", 40040, "verifier", "cover", 1, 10, verdict="PASS")
    events += leaf("1", 40060, "developer", "transform", 1, 20) + leaf("1", 40090, "verifier", "transform", 1, 10, verdict="PASS")
    events += leaf("1", 40110, "developer", "diff", 1, 20) + leaf("1", 40140, "verifier", "diff", 1, 10, verdict="PASS")
    events += mark + conductor("1", 40160, "step-done")
    write_log(tmp_path, events)
    monkeypatch.chdir(tmp_path)

    budgets = cells(render(metrics, capsys), "#### By step", ["revise", "refactor", "stopped"])["1"]

    assert budgets[column] == expected


def test_issue_934_a_step_of_red_green_and_refactor_phases_with_no_budget_mark_still_prints_unknown(tmp_path, monkeypatch, capsys, metrics):
    events = conductor("1", 40000, "step-start")
    events += leaf("1", 40010, "developer", "red", 1, 20) + leaf("1", 40040, "verifier", "red", 1, 10, verdict="PASS")
    events += leaf("1", 40060, "developer", "green", 1, 20) + leaf("1", 40090, "verifier", "green", 1, 10, verdict="PASS")
    events += leaf("1", 40110, "developer", "refactor", 1, 20) + leaf("1", 40140, "verifier", "refactor", 1, 10, verdict="PASS")
    events += conductor("1", 40160, "step-done")
    write_log(tmp_path, events)
    monkeypatch.chdir(tmp_path)

    budgets = cells(render(metrics, capsys), "#### By step", ["revise", "refactor", "stopped"])["1"]

    assert budgets == ["unknown", "unknown", "unknown"]


def test_main_reads_walls_off_the_awake_clock_and_falls_back_to_the_wall_clock_saying_so(tmp_path, monkeypatch, capsys, metrics):
    def report(name, events):
        root = tmp_path / name
        root.mkdir()
        write_log(root, events)
        monkeypatch.chdir(root)
        return render(metrics, capsys)

    def run(ts_awake, attempts=(), done=True):
        (start, start_awake), *rest = ts_awake
        events = conductor("s", start, "step-start")
        if start_awake is not None:
            events[0]["awake"] = start_awake
        for (ts, awake, phase_event, fields) in attempts:
            event = {"ts": ts, "issue": "108", "actor": "developer", "phase": "red", "step": "s",
                     "event": phase_event, **fields}
            if awake is not None:
                event["awake"] = awake
            events.append(event)
        for (ts, awake), kind in zip(rest, ["step-done", "done"] if done else ["step-done"], strict=False):
            extra = {"pr": "https://github.com/ztrange/veri/pull/998"} if kind == "done" else {}
            events += conductor("s", ts, kind, **extra)
            if awake is not None:
                events[-1]["awake"] = awake
        return events

    def line(out, prefix):
        found = [line for line in out.split("\n") if line.startswith(prefix)]
        return found[0][len(prefix):].split(" s", 1)[0] if found else None

    def walls(out):
        return (line(out, "Wall time for the issue: "),
                cells(out, "#### By step", ["wall s"]).get("s", [None])[0],
                {row["phase"]: row["wall s"] for row in table(out, "#### By phase")})

    def wall_clock(out):
        return "Every figure in this report is wall-clock" in out

    not_running = "Seconds the machine was not running inside that span: "

    slept = report("slept", run([(80000, 5000), (80100, 5100), (90217, 5217)]))
    assert line(slept, "Wall time for the issue: ") == "217"
    assert line(slept, not_running) == "10000"

    level = report("level", run([(70000, 4000), (70100, 4100), (70217, 4217)]))
    assert line(level, not_running) == "0"

    ahead = report("ahead", run([(70000, 4000), (70100, 4100), (70217, 4218)]))
    assert line(ahead, not_running) == "0"
    assert line(ahead, "Wall time for the issue: ") == "217"

    step_slept = report("step_slept", run([(60000, 3000), (70100, 3100), (70150, 3150)], attempts=[
        (60010, 3010, "launch", {"attempt": "1", "name": "develop-red"}),
        (70050, 3050, "exit", {"attempt": "1", "status": "0", "secs": "40"})]))
    assert walls(step_slept)[1] == "100"
    assert not wall_clock(step_slept)

    phase_slept = report("phase_slept", run([(50000, 2000), (60100, 2100), (60150, 2150)], attempts=[
        (50010, 2010, "launch", {"attempt": "1", "name": "develop-red"}),
        (60050, 2050, "exit", {"attempt": "1", "status": "0", "secs": "10040"})]))
    assert walls(phase_slept)[2] == {"red": "40"}

    unclocked = report("unclocked", run([(40000, None), (40100, None), (40150, None)], attempts=[
        (40010, None, "launch", {"attempt": "1", "name": "develop-red"}),
        (40050, None, "exit", {"attempt": "1", "status": "0", "secs": "40"})]))
    assert walls(unclocked) == ("150", "100", {"red": "40"})
    assert wall_clock(unclocked)

    mixed = report("mixed", run([(30000, None), (40100, 1100), (40150, 1150)], attempts=[
        (30010, None, "launch", {"attempt": "1", "name": "develop-red"}),
        (30040, None, "exit", {"attempt": "1", "status": "2", "cause": "no heartbeat for 300s (window 120s)", "secs": "30"}),
        (30050, 1050, "launch", {"attempt": "2", "name": "develop-red"}),
        (40090, 1090, "exit", {"attempt": "2", "status": "0", "secs": "10040"})]))
    assert walls(mixed) == ("10150", "10100", {"red": "10070"})
    assert wall_clock(mixed)

    empty = report("empty", [])
    assert wall_clock(empty)


def test_main_renders_per_phase_revise_cells_the_by_step_kind_and_the_note_naming_turns_dollars_and_the_model_knobs(tmp_path, monkeypatch, capsys, metrics):
    def report(name, events):
        root = tmp_path / name
        root.mkdir()
        write_log(root, events)
        monkeypatch.chdir(root)
        return render(metrics, capsys)

    def revise(step, ts, phase, attempt, budget):
        return conductor(step, ts, "revise", phase, attempt=str(attempt), budget=budget)

    def red_launch(step, ts):
        return leaf(step, ts, "developer", "red", 1, 5)[:1]

    def revise_cells(out):
        return cells(out, "#### By step", ["revise"])

    def entries(cell):
        return set(re.findall(r"([a-z]+) ([0-9]+)/([0-9?]+)", cell))

    phased = report("phased", conductor("p", 9000, "step-start") + red_launch("p", 9010)
                    + revise("p", 9100, "red", 1, "3") + revise("p", 9200, "red", 2, "3")
                    + revise("p", 9300, "refactor", 1, "3") + conductor("p", 9400, "step-done"))
    assert entries(revise_cells(phased)["p"][0]) == {("red", "2", "3"), ("refactor", "1", "3")}

    twice = report("twice", conductor("t", 9500, "step-start") + red_launch("t", 9510)
                   + revise("t", 9600, "red", 1, "2") + revise("t", 9700, "refactor", 1, "2")
                   + conductor("t", 9800, "step-done"))
    assert entries(revise_cells(twice)["t"][0]) == {("red", "1", "2"), ("refactor", "1", "2")}

    spent = report("spent", conductor("s", 9900, "step-start") + red_launch("s", 9910)
                   + revise("s", 9920, "red", 1, "2") + revise("s", 9930, "red", 2, "2")
                   + conductor("s", 9940, "step-done"))
    assert re.fullmatch(r"(red )?2/2", revise_cells(spent)["s"][0])

    unrevised = report("unrevised", conductor("u", 10000, "step-start") + red_launch("u", 10010)
                       + conductor("u", 10020, "step-done"))
    assert revise_cells(unrevised)["u"] == ["unknown"]

    def full_step(step, t):
        events = conductor(step, t, "step-start")
        for i, phase in enumerate(["red", "green", "refactor"]):
            events += leaf(step, t + 10 + 30 * i, "developer", phase, 1, 5)[:1]
            events += leaf(step, t + 20 + 30 * i, "verifier", phase, 1, 10, verdict="PASS")
        return events + conductor(step, t + 100, "step-done")

    def satisfied_red(step, t, rejects=0, launches=False):
        events = conductor(step, t, "step-start")
        for attempt in range(1, rejects + 1):
            if launches:
                events += leaf(step, t + 30 * attempt - 20, "developer", "red", attempt, 0)[:1]
                events += leaf(step, t + 30 * attempt - 10, "verifier", "red", attempt, 0)[:1]
            events += leaf(step, t + 30 * attempt, "verifier", "red", attempt, 0, verdict="REJECT")[-1:]
        if launches:
            events += leaf(step, t + 60, "verifier", "pin", 1, 0)[:1]
        events += leaf(step, t + 70, "verifier", "pin", 1, 0, verdict="PASS")[-1:]
        return events

    def kinds(out):
        return {step: cell for step, [cell] in cells(out, "#### By step", ["kind"]).items()}

    pinned = report("pinned", full_step("full", 18000) + satisfied_red("pinned", 18200)
                    + conductor("pinned", 18240, "pin", "pin"))
    assert kinds(pinned) == {"full": "full", "pinned": "pin"}

    satisfied = report("satisfied", full_step("full", 19000) + satisfied_red("satisfied", 19200))
    assert kinds(satisfied) == {"full": "full", "satisfied": "already-satisfied"}

    leafcount = report("leafcount", satisfied_red("many-pin", 20000, rejects=2, launches=True)
                       + conductor("many-pin", 20090, "pin", "pin")
                       + satisfied_red("many-sat", 20100, rejects=2, launches=True)
                       + conductor("two-leaf", 20200, "step-start")
                       + leaf("two-leaf", 20210, "developer", "green", 1, 5)[:1]
                       + leaf("two-leaf", 20220, "verifier", "green", 1, 10, verdict="PASS")
                       + conductor("two-leaf", 20240, "step-done"))
    assert kinds(leafcount) == {"many-pin": "pin", "many-sat": "already-satisfied", "two-leaf": "full"}

    all_full = report("all_full", full_step("first", 21000) + full_step("second", 21200))
    assert kinds(all_full) == {"first": "full", "second": "full"}

    lines = all_full.split("\n")
    at = lines.index("#### By step") + 1
    while not lines[at].startswith("|"):
        at += 1
    while lines[at].startswith("|"):
        at += 1
    note = next(line for line in lines[at:] if line.strip())
    assert not note.startswith("#")
    for word in ("turns", "dollars", "comparable", "VERI_MODEL", "VERI_MODEL_DEVELOPER", "VERI_MODEL_VERIFIER"):
        assert word in note


def test_main_renders_per_pass_refactor_rows_and_the_structural_pass_section_with_its_stops_and_inconsistent_marks(tmp_path, monkeypatch, capsys, metrics):
    def report(name, events):
        root = tmp_path / name
        root.mkdir()
        write_log(root, events)
        monkeypatch.chdir(root)
        return render(metrics, capsys)

    def mark(step, ts, transforms, budget, stopped, index=None):
        fields = dict(transforms=transforms, budget=budget, stopped=stopped)
        if index is not None:
            fields["pass"] = index
        return conductor(step, ts, "refactor", "refactor", **fields)

    def verdict(step, ts, phase, attempt, said):
        return leaf(step, ts, "verifier", phase, attempt, 0, verdict=said)[-1:]

    def passes(out, step, columns):
        return {row["pass"]: [row[c] for c in columns] for row in table(out, "#### By refactor pass")
                if row["step"] == step}

    def money(cells):
        return [cells[0], float(cells[1]), float(cells[2])]

    def usage(dollars):
        return cost(3, dollars, (100, 200, 300, 400))

    twice = report("twice", conductor("t", 50000, "step-start")
                   + leaf("t", 50002, "developer", "refactor", 1, 6)
                   + mark("t", 50010, "2", "5", "nothing-structural", "1")
                   + leaf("t", 50012, "verifier", "refactor", 1, 4, verdict="PASS")
                   + leaf("t", 50102, "developer", "refactor", 2, 6)
                   + mark("t", 50110, "1", "5", "structural-owed", "2")
                   + leaf("t", 50112, "verifier", "refactor", 2, 4, verdict="PASS")
                   + conductor("t", 50120, "step-done"))
    assert passes(twice, "t", ["refactor", "stopped"]) == {"1": ["2/5", "nothing-structural"],
                                                          "2": ["1/5", "structural-owed"]}

    once = report("once", conductor("u", 60000, "step-start") + leaf("u", 60002, "developer", "refactor", 1, 6)
                  + mark("u", 60010, "3", "5", "structural-owed") + conductor("u", 60020, "step-done")
                  + conductor("i", 61000, "step-start") + leaf("i", 61002, "developer", "refactor", 1, 6)
                  + mark("i", 61010, "1", "4", "nothing-structural", "1") + conductor("i", 61020, "step-done"))
    assert cells(once, "#### By step", ["refactor", "stopped"]) == {"u": ["3/5", "structural-owed"],
                                                                     "i": ["1/4", "nothing-structural"]}
    assert [row["step"] for row in table(once, "#### By refactor pass")] == ["u", "i"]

    def two_pass_log(step, order, ending=None):
        def pass_mark(ts, *fields):
            return mark(step, ts, *fields)

        first, second = ("2", "5", "nothing-structural", "1"), ("1", "5", "structural-owed", "2")
        events = conductor(step, 70000, "step-start")
        events += leaf(step, 70001, "developer", "green", 1, 9, usage=usage("0.70"))
        events += leaf(step, 70002, "developer", "refactor", 1, 6, usage=usage("0.30"))
        events += pass_mark(70010, *first) if order == "mark-first" else []
        events += leaf(step, 70012, "verifier", "refactor", 1, 4, usage=usage("0.20"), verdict="PASS")
        events += pass_mark(70017, *first) if order == "verdict-first" else []
        events += leaf(step, 70050, "developer", "green", 2, 8, usage=usage("0.60"))
        events += leaf(step, 70102, "developer", "refactor", 2, 7, usage=usage("0.25"))
        events += pass_mark(70110, *second) if order == "mark-first" else []
        events += leaf(step, 70112, "verifier", "refactor", 2, 5, usage=usage("0.15"), verdict="REJECT")
        events += pass_mark(70118, *second) if order == "verdict-first" else []
        events += leaf(step, 70119, "verifier", "green", 2, 1, usage=usage("0.05"), verdict="PASS")
        if ending is None or ending == "bail":
            events += conductor(step, 70121, "bail", cause="revise-exhausted", classification="process")
        elif ending == "done":
            events += conductor(step, 70122, "done", pr="https://github.com/ztrange/veri/pull/999")
        else:
            events += conductor(step, 70122, "stop", "refactor", mode="at-ledger", at="refactor")
        return events

    COSTED = ["verdict", "wall s", "$"]
    for order in ("mark-first", "verdict-first"):
        costed = report(order, two_pass_log("c", order))
        assert {index: money(row) for index, row in passes(costed, "c", COSTED).items()} == {
            "1": ["PASS", 10.0, 0.50], "2": ["REJECT", 12.0, 0.40]}

    revised = report("revised", conductor("r", 80000, "step-start")
                     + verdict("r", 80010, "refactor", 1, "REJECT")
                     + conductor("r", 80011, "revise", "refactor", attempt="1", budget="3")
                     + verdict("r", 80020, "refactor", 2, "PASS")
                     + mark("r", 80021, "2", "5", "nothing-structural", "1")
                     + verdict("r", 80030, "green", 2, "REJECT")
                     + conductor("r", 80031, "revise", "green", attempt="1", budget="3")
                     + verdict("r", 80040, "green", 3, "PASS")
                     + verdict("r", 80050, "refactor", 3, "REJECT")
                     + conductor("r", 80051, "revise", "refactor", attempt="1", budget="3")
                     + verdict("r", 80060, "refactor", 4, "REJECT")
                     + conductor("r", 80061, "revise", "refactor", attempt="2", budget="3")
                     + verdict("r", 80070, "refactor", 5, "PASS")
                     + mark("r", 80071, "1", "5", "structural-owed", "2")
                     + conductor("r", 80072, "step-done"))
    assert passes(revised, "r", ["revise"]) == {"1": ["1"], "2": ["2"]}

    looped = report("looped", conductor("l", 90000, "step-start")
                    + leaf("l", 90002, "developer", "refactor", 1, 6, usage=usage("0.30"))
                    + leaf("l", 90010, "verifier", "refactor", 1, 4, usage=usage("0.20"), verdict="REJECT")
                    + mark("l", 90015, "2", "5", "nothing-structural", "1")
                    + conductor("l", 90016, "revise", "refactor", attempt="1", budget="3")
                    + leaf("l", 90017, "developer", "refactor", 2, 5, usage=usage("0.10"))
                    + leaf("l", 90023, "verifier", "refactor", 2, 3, usage=usage("0.05"), verdict="PASS")
                    + leaf("l", 90050, "developer", "green", 2, 8, usage=usage("0.60"))
                    + leaf("l", 90060, "developer", "refactor", 3, 7, usage=usage("0.25"))
                    + leaf("l", 90068, "verifier", "refactor", 3, 2, usage=usage("0.15"), verdict="PASS")
                    + mark("l", 90071, "1", "5", "nothing-left", "2")
                    + conductor("l", 90072, "step-done"))
    assert {index: money(row) for index, row in passes(looped, "l", COSTED).items()} == {
        "1": ["PASS", 18.0, 0.65], "2": ["PASS", 9.0, 0.40]}
    assert passes(looped, "l", ["revise"]) == {"1": ["1"], "2": ["0"]}

    for ending in ("done", "bail", "stop"):
        ended = report("ended-" + ending, two_pass_log("e", "verdict-first", ending))
        assert ended.startswith("### 📊 Metrics — issue 108\n")
        assert [line for line in ended.split("\n") if line.startswith("### ")] == ["### 📊 Metrics — issue 108"]
        assert passes(ended, "e", ["refactor", "stopped"]) == {"1": ["2/5", "nothing-structural"],
                                                              "2": ["1/5", "structural-owed"]}

    def header(out, heading):
        lines = out.split("\n")
        return [cell.strip() for cell in lines[lines.index(heading) + 2].strip("|").split("|")]

    headed = report("headed", two_pass_log("h", "verdict-first"))
    assert {heading: header(headed, heading) for heading in
            ("#### By phase", "#### Rework and waste, by phase", "#### By step", "#### Total")} == {
        "#### By phase": ["phase", "attempts", "PASS", "REJECT", "kills", "wall s", "API s", "turns",
                          "input", "output", "cache read", "cache creation", "$"],
        "#### Rework and waste, by phase": ["phase", "rework wall s", "rework $", "waste wall s", "waste $"],
        "#### By step": ["step", "attempts", "PASS", "REJECT", "kills", "retries", "no-verdict", "API s",
                         "turns", "input", "output", "cache read", "cache creation", "$", "wall s",
                         "revise", "refactor", "stopped", "crossed at", "split", "kind"],
        "#### Total": ["run", "turns", "input", "output", "cache read", "cache creation", "$"],
    }
    assert header(headed, "#### Test-command seconds, by tier")[0] == "tier"
    per_pass = header(headed, "#### By refactor pass")
    assert per_pass[:2] == ["step", "pass"] and "kind" not in per_pass

    def structural(name, fields, ending="done"):
        events = (conductor("s", 80000, "step-start") + leaf("s", 80002, "developer", "refactor", 1, 6)
                  + mark("s", 80010, "1", "5", "nothing-structural", "1") + conductor("s", 80020, "step-done"))
        if fields is not None:
            events += conductor("", 80030, "structural-pass", **fields)
        if ending == "done":
            events += conductor("", 80040, "done", pr="https://github.com/ztrange/veri/pull/999")
        out = report(name, events)
        assert cells(out, "#### By step", ["refactor"])["s"] == ["1/5"]
        lines = out.split("\n")
        if "#### Structural pass" not in lines:
            return out, None
        at = lines.index("#### Structural pass") + 1
        end = next((i for i in range(at, len(lines)) if lines[i].startswith("#")), len(lines))
        return out, [line for line in lines[at:end] if line]

    def inconsistent(section):
        return [line for line in section if "inconsistent" in line.lower()]

    spent = dict(transforms="3", budget="10", stopped="budget-spent")
    assert structural("present", spent)[1][:3] == ["| pass | refactor | stopped |", "| --- | ---: | --- |",
                                                    "| issue | 3/10 | budget-spent |"]
    assert structural("absent", None, ending=None)[1] is None

    bare_out, bare = structural("bare", dict(stopped="nothing-structural"))
    assert bare == ["Stopped: nothing-structural"]
    assert "#### Total" in bare_out.split("\n")

    unspent = inconsistent(structural("unspent", dict(transforms="0", budget="10", stopped="budget-spent"))[1])
    assert len(unspent) == 1 and {"0", "10"} <= set(re.findall(r"\b\d+\b", unspent[0]))
    assert inconsistent(structural("all-spent", dict(transforms="10", budget="10", stopped="budget-spent"))[1]) == []

    other = inconsistent(structural("other", dict(transforms="1", budget="3", stopped="test-files-only"))[1])
    assert len(other) == 1 and "test-files-only" in other[0]

    for name, fields in (("no-stop", dict(transforms="1", budget="3")),
                         ("no-budget", dict(transforms="1", stopped="candidates-done")),
                         ("neither", dict(budget="3"))):
        out, section = structural(name, fields)
        assert len(inconsistent(section)) == 1, name
        assert "#### Total" in out.split("\n"), name

    for name, fields, want in (
            ("candidates", dict(transforms="2", budget="3", stopped="candidates-done"),
             ["| pass | refactor | stopped |", "| --- | ---: | --- |", "| issue | 2/3 | candidates-done |"]),
            ("whole", dict(transforms="3", budget="3", stopped="budget-spent"),
             ["| pass | refactor | stopped |", "| --- | ---: | --- |", "| issue | 3/3 | budget-spent |"]),
            ("nothing", dict(stopped="nothing-structural"), ["Stopped: nothing-structural"])):
        assert structural(name, fields)[1] == want, name

    unmarked = structural("unmarked", None)[1]
    assert unmarked is not None and any("not marked" in line.lower() for line in unmarked)


def test_main_renders_a_by_model_table_per_role_and_model_and_states_the_requested_model_knobs(tmp_path, monkeypatch, capsys, metrics):
    def report(name, events):
        root = tmp_path / name
        root.mkdir()
        write_log(root, events)
        monkeypatch.chdir(root)
        return render(metrics, capsys)

    columns = ["attempts", "PASS", "REJECT", "kills", "wall s", "API s", "turns",
               "input", "output", "cache read", "cache creation", "$"]

    def by_model(out):
        return {(row["role"], row["model"]): [row[c] for c in columns] for row in table(out, "#### By model")}

    def used(api_ms, model=None):
        return dict(cost(9, "0.5", [1000, 2000, 3000, 4000], api_ms), **({} if model is None else {"model": model}))

    opus, haiku, sonnet = "claude-opus-5-5", "claude-haiku-4-5-20251001", "claude-sonnet-5-5"
    for knob in ("VERI_MODEL", "VERI_MODEL_DEVELOPER", "VERI_MODEL_VERIFIER", "VERI_MODEL_REVISE"):
        monkeypatch.delenv(knob, raising=False)

    modeled = report("modeled", conductor("1", 9000, "step-start")
                     + leaf("1", 9010, "developer", "red", 1, 90, usage=used(70000, opus))
                     + leaf("1", 9110, "verifier", "red", 1, 20, usage=used(15000, haiku), verdict="PASS")
                     + leaf("1", 9200, "developer", "green", 1, 100, usage=used(80000, opus))
                     + leaf("1", 9310, "verifier", "green", 1, 20, usage=used(10000, haiku), verdict="REJECT")
                     + conductor("1", 9400, "usage", **used(5000, opus))
                     + conductor("1", 9400, "step-done"))
    assert by_model(modeled) == {
        ("developer", opus): ["2", "0", "0", "0", "190", "150", "18", "2000", "4000", "6000", "8000", "1.00"],
        ("verifier", haiku): ["2", "1", "1", "0", "40", "25", "18", "2000", "4000", "6000", "8000", "1.00"]}

    monkeypatch.setenv("VERI_MODEL", "")
    monkeypatch.setenv("VERI_MODEL_DEVELOPER", opus)
    monkeypatch.setenv("VERI_MODEL_VERIFIER", sonnet)
    knobbed = report("knobbed", conductor("1", 9000, "step-start")
                     + [dict(e, model=opus) if e["event"] == "launch" else e
                        for e in leaf("1", 9010, "developer", "red", 1, 90, usage=used(70000, opus))]
                     + [dict(e, model=sonnet) if e["event"] == "launch" else e
                        for e in leaf("1", 9110, "verifier", "red", 1, 20, usage=used(15000, haiku), verdict="PASS")]
                     + conductor("1", 9400, "step-done"))
    assert ("Models requested: VERI_MODEL unset, VERI_MODEL_DEVELOPER %s, VERI_MODEL_VERIFIER %s, VERI_MODEL_REVISE unset, "
            "VERI_MODEL_REVISE_GREEN unset, VERI_EFFORT_VERIFIER unset; models that answered: %s, %s.\n" % (opus, sonnet, haiku, opus)) in knobbed.split("#### ")[0]

    unmodeled = report("unmodeled", conductor("1", 9000, "step-start")
                       + [dict(e, model="") if e["event"] == "launch" else e
                          for e in leaf("1", 9010, "developer", "red", 1, 90, usage=used(70000))]
                       + [dict(e, model="") if e["event"] == "launch" else e
                          for e in leaf("1", 9110, "verifier", "red", 1, 20, usage=used(15000), verdict="PASS")]
                       + conductor("1", 9400, "step-done"))
    assert "Models requested:" not in unmodeled
    assert {key: row[0] for key, row in by_model(unmodeled).items()} == {
        ("developer", "not recorded"): "1", ("verifier", "not recorded"): "1"}


def old_log_events():
    def usage(api_ms, turns, cost):
        return {"duration_ms": "0", "duration_api_ms": api_ms, "num_turns": turns, "total_cost_usd": cost,
                "input_tokens": "100", "output_tokens": "200", "cache_read_input_tokens": "300",
                "cache_creation_input_tokens": "400"}

    full, pin = "a full step", "a pinned step"
    rows = [
        (full, 1000, "conductor", "", "step-start", "", {}),
        (full, 1010, "developer", "red", "launch", 1, {"name": "develop-red"}),
        (full, 1100, "developer", "red", "exit", 1, {"status": "0", "secs": "90"}),
        (full, 1100, "developer", "red", "usage", 1, usage("70000", "5", "0.40")),
        (full, 1110, "verifier", "red", "launch", 1, {"name": "verify-red"}),
        (full, 1130, "verifier", "red", "exit", 1, {"status": "0", "secs": "20"}),
        (full, 1130, "verifier", "red", "usage", 1, usage("15000", "2", "0.10")),
        (full, 1130, "verifier", "red", "verdict", 1, {"verdict": "REJECT", "reason": "wrong reason"}),
        (full, 1140, "developer", "red", "launch", 2, {"name": "revise-red"}),
        (full, 1200, "developer", "red", "exit", 2, {"status": "0", "secs": "60"}),
        (full, 1200, "developer", "red", "usage", 2, usage("50000", "4", "0.30")),
        (full, 1210, "verifier", "red", "launch", 2, {"name": "verify-red"}),
        (full, 1230, "verifier", "red", "exit", 2, {"status": "0", "secs": "20"}),
        (full, 1230, "verifier", "red", "usage", 2, usage("15000", "2", "0.10")),
        (full, 1230, "verifier", "red", "verdict", 2, {"verdict": "PASS", "reason": "fails as written"}),
        (full, 1300, "developer", "green", "launch", 1, {"name": "develop-green"}),
        (full, 1400, "developer", "green", "exit", 1, {"status": "0", "secs": "100"}),
        (full, 1400, "developer", "green", "usage", 1, usage("80000", "9", "0.70")),
        (full, 1410, "verifier", "green", "launch", 1, {"name": "verify-green"}),
        (full, 1430, "verifier", "green", "exit", 1, {"status": "0", "secs": "20"}),
        (full, 1430, "verifier", "green", "usage", 1, usage("10000", "3", "0.20")),
        (full, 1430, "verifier", "green", "verdict", 1, {"verdict": "PASS", "reason": "pinned"}),
        (full, 1500, "conductor", "", "step-done", "", {}),
        (pin, 2000, "conductor", "", "step-start", "", {}),
        (pin, 2010, "developer", "red", "launch", 1, {"name": "develop-red"}),
        (pin, 2100, "developer", "red", "exit", 1, {"status": "0", "secs": "90"}),
        (pin, 2100, "developer", "red", "usage", 1, usage("60000", "6", "0.50")),
        (pin, 2110, "verifier", "pin", "launch", 1, {"name": "verdict-pin"}),
        (pin, 2130, "verifier", "pin", "exit", 1, {"status": "0", "secs": "20"}),
        (pin, 2130, "verifier", "pin", "usage", 1, usage("12000", "2", "0.15")),
        (pin, 2130, "verifier", "pin", "verdict", 1, {"verdict": "PASS", "reason": "already satisfied"}),
        (pin, 2140, "conductor", "pin", "pin", "", {}),
    ]
    return [{"ts": ts, "issue": "108", "actor": actor, "phase": phase, "step": step, "event": event,
             "attempt": str(attempt), "skill_commit": "c0ffee1", **extra}
            for step, ts, actor, phase, event, attempt, extra in rows]


def test_issue_454_every_by_step_column_that_existed_before_and_every_other_section_reads_the_same_for_an_existing_log(tmp_path, run_cli, metrics):
    write_log(tmp_path, old_log_events())

    code, out, err = run_cli(metrics, ["108"], cwd=tmp_path)

    assert (code, err) == (0, "")
    lines = [line for line in out.split("\n") if not line.startswith(("GitHub calls:", "Rework: "))]
    at = lines.index("#### By step") + 2
    drop = [cell.strip() for cell in lines[at].strip("|").split("|")].index("kind")
    end = at
    while lines[end].startswith("|"):
        cells = lines[end][1:-1].split("|")
        lines[end] = "|" + "|".join(cells[:drop] + cells[drop + 1:]) + "|"
        end += 1
    if lines[end + 1] and not lines[end + 1].startswith("#"):
        del lines[end + 1:end + 3]
    lines = [line for line in lines if not line.startswith("Lane: ")]
    lines = [re.sub(r"^(Wall time for the issue: \S+ s).*", r"\1", line) for line in lines]
    assert "\n".join(lines) == OLD_REPORT + "\n"


OLD_REPORT = """### 📊 Metrics — issue 108

Wall time for the issue: unknown s
Every figure in this report is wall-clock: the log carries no awake-clock reading, so time the machine spent asleep is counted in them.
Steps done: 2 of unknown planned.
Outcome: unknown — the log carries no mark ending the run.
Cost is every leaf of the run, and the conductor own spending is not in it: this log carries no usage record of the conductor own.

#### By phase

| phase | attempts | PASS | REJECT | kills | wall s | API s | turns | input | output | cache read | cache creation | $ |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| red | 5 | 1 | 1 | 0 | 280 | 210 | 19 | 500 | 1000 | 1500 | 2000 | 1.40 |
| green | 2 | 1 | 0 | 0 | 120 | 90 | 12 | 200 | 400 | 600 | 800 | 0.90 |
| pin | 1 | 1 | 0 | 0 | 20 | 12 | 2 | 100 | 200 | 300 | 400 | 0.15 |

#### REJECT outcomes

| phase | REJECT | caught | flipped | overturned | unresolved | pending | untracked |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| red | 1 | 0 | 0 | 0 | 0 | 0 | 1 |

#### Rework and waste, by phase

| phase | rework wall s | rework $ | waste wall s | waste $ |
| --- | ---: | ---: | ---: | ---: |
| red | 110 | 0.50 | 0 | 0.00 |
| green | 0 | 0.00 | 0 | 0.00 |
| pin | 0 | 0.00 | 0 | 0.00 |

#### By step

| step | attempts | PASS | REJECT | kills | retries | no-verdict | API s | turns | input | output | cache read | cache creation | $ | wall s | revise | refactor | stopped | crossed at | split |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | --- | --- | --- | --- | --- | --- |
| a full step | 6 | 2 | 1 | 0 | 0 | 0 | 240 | 25 | 600 | 1200 | 1800 | 2400 | 1.80 | 500 | unknown | unknown | unknown |  |  |
| a pinned step | 2 | 1 | 0 | 0 | 0 | 0 | 72 | 8 | 200 | 400 | 600 | 800 | 0.65 | unknown | unknown | unknown | unknown |  |  |

#### Test-command seconds, by tier

| tier |
| --- |

#### Total

| run | turns | input | output | cache read | cache creation | $ |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| total | 33 | 800 | 1600 | 2400 | 3200 | 2.45 |

Not counted: the CI wait after readying and `pr-finish.sh`, which run after this report is committed.

Green rejects by route: none"""


def test_metrics_sh_run_in_a_working_directory_with_no_tdd_events_jsonl_exits_2_and_prints_nothing_on_stdout(tmp_path, run_cli, metrics):
    (tmp_path / ".tdd").mkdir()

    code, out, err = run_cli(metrics, ["108"], cwd=tmp_path)

    assert (code, out) == (2, "")


def test_main_reports_the_conductor_total_dollars_and_turns_summed_over_every_session_of_its_stream_log(tmp_path, monkeypatch, capsys, metrics):
    write_log(tmp_path, ONE_STEP)
    sessions = [{"type": "system", "subtype": "init"},
                {"type": "result", "total_cost_usd": 1.25, "num_turns": 40},
                {"type": "system", "subtype": "init"},
                {"type": "result", "total_cost_usd": 2.5, "num_turns": 17}]
    (tmp_path / ".tdd" / "conductor-108.log").write_text("".join(json.dumps(r) + "\n" for r in sessions))
    monkeypatch.chdir(tmp_path)

    out = render(metrics, capsys)

    assert "Conductor own spending: $3.75 over 57 turns, in 2 sessions.\n" in out
    assert "spending is not in it" not in out


def test_issue_4599_a_session_woken_again_under_the_same_session_id_is_priced_at_its_last_cumulative_total_and_counted_once(tmp_path, monkeypatch, capsys, metrics):
    write_log(tmp_path, ONE_STEP)
    sessions = [{"type": "system", "subtype": "init", "session_id": "a"},
                {"type": "result", "session_id": "a", "total_cost_usd": 2.0, "num_turns": 30},
                {"type": "system", "subtype": "init", "session_id": "a"},
                {"type": "result", "session_id": "a", "total_cost_usd": 5.0, "num_turns": 8},
                {"type": "system", "subtype": "init", "session_id": "b"},
                {"type": "result", "session_id": "b", "total_cost_usd": 1.0, "num_turns": 4}]
    (tmp_path / ".tdd" / "conductor-108.log").write_text("".join(json.dumps(r) + "\n" for r in sessions))
    monkeypatch.chdir(tmp_path)

    out = render(metrics, capsys)

    assert "Conductor own spending: $6.00 over 42 turns, in 2 sessions.\n" in out


def test_issue_1868_a_report_with_a_conductor_session_lacking_a_result_record_says_its_own_spending_is_estimated_for_want_of_output_tokens(tmp_path, monkeypatch, capsys, metrics):
    write_log(tmp_path, ONE_STEP)
    turn = {"type": "assistant", "message": {"model": "claude-opus-5-5", "usage": {"input_tokens": 10, "output_tokens": 5}}}
    sessions = [{"type": "system", "subtype": "init"}, turn]
    (tmp_path / ".tdd" / "conductor-108.log").write_text("".join(json.dumps(r) + "\n" for r in sessions))
    monkeypatch.chdir(tmp_path)

    out = render(metrics, capsys)

    assert re.search(r"Conductor own spending: \$\d+\.\d\d over 1 turns, in 1 sessions[^\n]*\.\n", out)
    assert re.search(r"Conductor own spending[^\n]*\n[^\n]*estimated[^\n]*output tokens[^\n]*not yet known", out)


def test_main_counts_a_still_running_conductor_session_from_its_assistant_messages_and_their_usage(tmp_path, monkeypatch, capsys, metrics):
    write_log(tmp_path, ONE_STEP)
    turn = {"type": "assistant", "message": {"model": "claude-opus-5-5", "usage": {"input_tokens": 10, "output_tokens": 500,
                                                       "cache_read_input_tokens": 120000,
                                                       "cache_creation_input_tokens": 2000}}}
    sessions = [{"type": "system", "subtype": "init"},
                {"type": "result", "total_cost_usd": 1.25, "num_turns": 40},
                {"type": "system", "subtype": "init"}, turn, turn, turn]
    (tmp_path / ".tdd" / "conductor-108.log").write_text("".join(json.dumps(r) + "\n" for r in sessions))
    monkeypatch.chdir(tmp_path)

    out = render(metrics, capsys)

    assert re.search(r"Conductor own spending: \$1\.38 over 43 turns, in 2 sessions[^\n]*\.\n", out)


def test_main_counts_a_finished_conductor_session_once_from_its_result_record_and_not_again_from_its_assistant_messages(tmp_path, monkeypatch, capsys, metrics):
    write_log(tmp_path, ONE_STEP)
    turn = {"type": "assistant", "message": {"usage": {"input_tokens": 10, "output_tokens": 500,
                                                       "cache_read_input_tokens": 120000,
                                                       "cache_creation_input_tokens": 2000}}}
    sessions = [{"type": "system", "subtype": "init"}, turn, turn, turn,
                {"type": "result", "total_cost_usd": 1.25, "num_turns": 3}]
    (tmp_path / ".tdd" / "conductor-108.log").write_text("".join(json.dumps(r) + "\n" for r in sessions))
    monkeypatch.chdir(tmp_path)

    out = render(metrics, capsys)

    assert "Conductor own spending: $1.25 over 3 turns, in 1 sessions.\n" in out


def test_main_run_from_the_issue_worktree_finds_the_conductor_stream_log_the_launcher_wrote_under_the_primary_checkout(tmp_path, monkeypatch, capsys, metrics):
    worktree = tmp_path / ".tdd" / "wt" / "108"
    worktree.mkdir(parents=True)
    write_log(worktree, ONE_STEP)
    sessions = [{"type": "result", "total_cost_usd": 1.25, "num_turns": 40}]
    (tmp_path / ".tdd" / "conductor-108.log").write_text("".join(json.dumps(r) + "\n" for r in sessions))
    monkeypatch.chdir(worktree)

    out = render(metrics, capsys)

    assert "Conductor own spending: $1.25 over 40 turns, in 1 sessions.\n" in out


def test_main_run_from_the_issue_worktree_names_the_conductor_model_the_launcher_recorded_under_the_primary_checkout(tmp_path, monkeypatch, capsys, metrics):
    worktree = tmp_path / ".tdd" / "wt" / "108"
    worktree.mkdir(parents=True)
    write_log(worktree, ONE_STEP)
    sessions = [{"type": "result", "total_cost_usd": 1.25, "num_turns": 40}]
    (tmp_path / ".tdd" / "conductor-108.log").write_text("".join(json.dumps(r) + "\n" for r in sessions))
    (tmp_path / ".tdd" / "issue-108-conductor-model").write_text("sonnet\n")
    monkeypatch.chdir(worktree)

    out = render(metrics, capsys)

    line = next(line for line in out.splitlines() if line.startswith("Conductor own spending:"))
    assert "sonnet" in line


def test_main_lists_the_conductor_dollars_and_context_size_of_each_turn_in_turn_order_across_sessions(tmp_path, monkeypatch, capsys, metrics):
    write_log(tmp_path, ONE_STEP)
    usages = [{"input_tokens": 10, "cache_read_input_tokens": 120000, "cache_creation_input_tokens": 2000},
              {"input_tokens": 5, "cache_read_input_tokens": 160000, "cache_creation_input_tokens": 0},
              {"input_tokens": 0, "cache_read_input_tokens": 200000, "cache_creation_input_tokens": 0}]
    turns = [{"type": "assistant", "message": {"model": "claude-opus-5-5", "usage": usage}} for usage in usages]
    sessions = [{"type": "system", "subtype": "init"}, turns[0], turns[1],
                {"type": "result", "total_cost_usd": 0.46, "num_turns": 2},
                {"type": "system", "subtype": "init"}, turns[2],
                {"type": "result", "total_cost_usd": 0.3, "num_turns": 1}]
    (tmp_path / ".tdd" / "conductor-108.log").write_text("".join(json.dumps(r) + "\n" for r in sessions))
    monkeypatch.chdir(tmp_path)

    out = render(metrics, capsys)

    assert "\n#### Conductor per turn\n" in out
    assert cells(out, "#### Conductor per turn", ["dollars", "context"]) == {
        "1": ["$0.23", "122010"], "2": ["$0.23", "160005"], "3": ["$0.30", "200000"]}


def test_issue_1815_a_conductor_turn_with_both_one_hour_and_five_minute_cache_writes_prices_each_at_its_own_rate(tmp_path, monkeypatch, capsys, metrics):
    write_log(tmp_path, ONE_STEP)
    usage = {"input_tokens": 0, "output_tokens": 0, "cache_read_input_tokens": 0,
             "cache_creation_input_tokens": 2000000,
             "cache_creation": {"ephemeral_1h_input_tokens": 1000000, "ephemeral_5m_input_tokens": 1000000}}
    sessions = [{"type": "system", "subtype": "init"}, {"type": "assistant", "message": {"model": "claude-opus-5-5", "usage": usage}}]
    (tmp_path / ".tdd" / "conductor-108.log").write_text("".join(json.dumps(r) + "\n" for r in sessions))
    monkeypatch.chdir(tmp_path)

    out = render(metrics, capsys)

    assert cells(out, "#### Conductor per turn", ["dollars"]) == {"1": ["$13.00"]}
    line = next(line for line in out.splitlines() if line.startswith("Conductor own spending:"))
    assert re.fullmatch(r"Conductor own spending: \$13\.00 over 1 turns, in 1 sessions\W.*estimate\W*", line, re.I)


def test_issue_1815_a_conductor_turn_is_priced_from_the_price_table(tmp_path, monkeypatch, capsys, metrics):
    write_log(tmp_path, ONE_STEP)
    for rate, dollars in {"input": 1.0, "output": 2.0, "cache_read": 3.0, "cache_write_5m": 4.0, "cache_write_1h": 5.0}.items():
        monkeypatch.setitem(importlib.import_module("prices").PRICES["claude-opus-5-5"], rate, dollars)
    usage = {"input_tokens": 1000000, "cache_read_input_tokens": 1000000,
             "cache_creation_input_tokens": 2000000,
             "cache_creation": {"ephemeral_1h_input_tokens": 1000000, "ephemeral_5m_input_tokens": 1000000}}
    sessions = [{"type": "system", "subtype": "init"}, {"type": "assistant", "message": {"model": "claude-opus-5-5", "usage": usage}}]
    (tmp_path / ".tdd" / "conductor-108.log").write_text("".join(json.dumps(r) + "\n" for r in sessions))
    monkeypatch.chdir(tmp_path)

    out = render(metrics, capsys)

    assert cells(out, "#### Conductor per turn", ["dollars"]) == {"1": ["$13.00"]}


def test_main_says_the_conductor_spend_is_missing_rather_than_zero_when_neither_a_stream_log_nor_a_conductor_usage_event_exists(tmp_path, monkeypatch, capsys, metrics):
    write_log(tmp_path, ONE_STEP)
    monkeypatch.chdir(tmp_path)

    out = render(metrics, capsys)

    assert "the conductor own spending is not in it: this log carries no usage record of the conductor own." in out
    assert "Conductor own spending:" not in out
    assert "Conductor per turn" not in out


def test_conductor_sessions_counts_a_message_repeated_across_assistant_records_once_1859(tmp_path, metrics):
    def block(message_id, cache_read):
        return {"type": "assistant", "message": {"id": message_id, "model": "claude-opus-5-5", "usage": {"cache_read_input_tokens": cache_read}}}

    records = [{"type": "system", "subtype": "init"},
               block("msg_a", 100000), block("msg_a", 100000), block("msg_a", 100000), block("msg_b", 100000)]
    (tmp_path / "conductor-108.log").write_text("".join(json.dumps(r) + "\n" for r in records))

    sessions, turn_rows = metrics.conductor_sessions("108", str(tmp_path / "events.jsonl"))

    assert [session["num_turns"] for session in sessions] == [2]
    assert [session["total_cost_usd"] for session in sessions] == pytest.approx([0.04])
    assert len(turn_rows) == 2


def test_conductor_sessions_prices_a_turn_by_the_model_its_record_names_1859(tmp_path, monkeypatch, metrics):
    monkeypatch.setitem(importlib.import_module("prices").PRICES, "sonnet",
                        {"input": 1.0, "cache_read": 1.0, "cache_write_5m": 1.0, "cache_write_1h": 1.0, "output": 3.0})
    message = {"id": "msg_a", "model": "claude-sonnet-5-5", "usage": {"input_tokens": 3000000}}
    records = [{"type": "system", "subtype": "init"}, {"type": "assistant", "message": message}]
    (tmp_path / "conductor-108.log").write_text("".join(json.dumps(r) + "\n" for r in records))

    sessions, turn_rows = metrics.conductor_sessions("108", str(tmp_path / "events.jsonl"))

    assert [session["total_cost_usd"] for session in sessions] == pytest.approx([3.00])
    assert [row[1] for row in turn_rows] == ["$3.00"]


def test_main_names_no_dollar_figure_for_a_conductor_turn_whose_model_the_price_table_lacks_1859(tmp_path, monkeypatch, capsys, metrics):
    write_log(tmp_path, ONE_STEP)
    message = {"id": "msg_a", "model": "claude-mystery-9", "usage": {"output_tokens": 1000000}}
    records = [{"type": "system", "subtype": "init"}, {"type": "assistant", "message": message}]
    (tmp_path / ".tdd" / "conductor-108.log").write_text("".join(json.dumps(r) + "\n" for r in records))
    monkeypatch.chdir(tmp_path)

    out = render(metrics, capsys)

    assert re.findall(r"Conductor own spending:[^\n]*", out) == [
        "Conductor own spending: unpriced over 1 turns, in 1 sessions (estimate)."]


def recorded_opus_5_5_conductor_log():
    fixture = Path(__file__).parent.parent.parent / "fixtures" / "conductor-log" / "conductor-opus-5-5-recorded.log"
    log = fixture.read_text()
    result = next(r for r in map(json.loads, log.splitlines()) if r.get("type") == "result")
    return log, result


def test_issue_1859_the_opus_5_5_price_entry_matches_a_recorded_conductor_result_and_its_per_turn_estimate_stays_close(tmp_path, metrics):
    log, result = recorded_opus_5_5_conductor_log()
    usage = result["usage"]
    prices = importlib.import_module("prices").PRICES["claude-opus-5-5"]

    priced = (usage["input_tokens"] * prices["input"]
              + usage["output_tokens"] * prices["output"]
              + usage["cache_read_input_tokens"] * prices["cache_read"]
              + usage["cache_creation"]["ephemeral_5m_input_tokens"] * prices["cache_write_5m"]
              + usage["cache_creation"]["ephemeral_1h_input_tokens"] * prices["cache_write_1h"]) / 1e6
    assert priced == pytest.approx(result["total_cost_usd"], rel=0.01)

    (tmp_path / "conductor-108.log").write_text("".join(
        line + "\n" for line in log.splitlines() if json.loads(line).get("type") != "result"))
    _, turn_rows = metrics.conductor_sessions("108", str(tmp_path / "events.jsonl"))
    estimate = sum(float(row[1].lstrip("$")) for row in turn_rows)
    # assistant records carry output_tokens as of the start of streaming, so per-turn output under-counts
    assert estimate == pytest.approx(result["total_cost_usd"], rel=0.25)


def test_issue_1868_a_finished_conductor_sessions_per_turn_dollars_sum_to_its_result_total_and_are_said_to_be_estimated(tmp_path, monkeypatch, capsys, metrics):
    log, result = recorded_opus_5_5_conductor_log()
    write_log(tmp_path, ONE_STEP)
    (tmp_path / ".tdd" / "conductor-108.log").write_text(log)
    monkeypatch.chdir(tmp_path)

    out = render(metrics, capsys)

    rows = cells(out, "#### Conductor per turn", ["dollars", "context"])
    assert sum(float(dollars.lstrip("$")) for dollars, _ in rows.values()) == pytest.approx(result["total_cost_usd"], abs=0.01)
    assert re.search(r"per-turn dollars[^\n]*estimated", out)


def test_issue_1868_a_conductor_session_still_open_prices_each_turn_without_its_assistant_records_output_tokens(tmp_path, monkeypatch, capsys, metrics):
    write_log(tmp_path, ONE_STEP)
    for rate, dollars in {"input": 1.0, "output": 2.0}.items():
        monkeypatch.setitem(importlib.import_module("prices").PRICES["claude-opus-5-5"], rate, dollars)
    usage = {"input_tokens": 1000000, "output_tokens": 1000000}
    sessions = [{"type": "system", "subtype": "init"}, {"type": "assistant", "message": {"model": "claude-opus-5-5", "usage": usage}}]
    (tmp_path / ".tdd" / "conductor-108.log").write_text("".join(json.dumps(r) + "\n" for r in sessions))
    monkeypatch.chdir(tmp_path)

    out = render(metrics, capsys)

    assert cells(out, "#### Conductor per turn", ["dollars"]) == {"1": ["$1.00"]}


def test_issue_2309_the_conductor_own_spending_section_prints_one_context_line_per_session_with_its_first_and_largest_turn_context(tmp_path, monkeypatch, capsys, metrics):
    write_log(tmp_path, ONE_STEP)

    def turn(context):
        return {"type": "assistant", "message": {"usage": {"input_tokens": 10, "output_tokens": 5,
                                                           "cache_read_input_tokens": context - 110,
                                                           "cache_creation_input_tokens": 100}}}
    result = {"type": "result", "total_cost_usd": 1.0, "num_turns": 3}
    sessions = [{"type": "system", "subtype": "init"}, turn(1000), turn(5000), turn(3000), result,
                {"type": "system", "subtype": "init"}, turn(2000), turn(9000), result]
    (tmp_path / ".tdd" / "conductor-108.log").write_text("".join(json.dumps(r) + "\n" for r in sessions))
    monkeypatch.chdir(tmp_path)

    out = render(metrics, capsys)

    assert [line for line in out.split("\n") if line.startswith("Conductor context:")] == [
        "Conductor context: first turn 1000 tokens, largest 5000 tokens",
        "Conductor context: first turn 2000 tokens, largest 9000 tokens"]


def test_issue_2309_a_conductor_log_with_no_assistant_turn_prints_no_context_line_and_the_report_still_exits_0(tmp_path, monkeypatch, capsys, metrics):
    write_log(tmp_path, ONE_STEP)
    records = [{"type": "system", "subtype": "init"}, {"type": "result", "total_cost_usd": 1.0, "num_turns": 0}]
    (tmp_path / ".tdd" / "conductor-108.log").write_text("".join(json.dumps(r) + "\n" for r in records))
    monkeypatch.chdir(tmp_path)

    out = render(metrics, capsys)

    assert "Conductor context:" not in out


def context_turn(context):
    return {"type": "assistant", "message": {"usage": {"input_tokens": 10, "output_tokens": 5,
                                                       "cache_read_input_tokens": context - 110,
                                                       "cache_creation_input_tokens": 100}}}


def test_issue_2309_a_trailing_conductor_session_with_no_result_record_still_gets_its_context_line(tmp_path, monkeypatch, capsys, metrics):
    write_log(tmp_path, ONE_STEP)
    sessions = [{"type": "system", "subtype": "init"}, context_turn(1000), context_turn(5000),
                {"type": "result", "total_cost_usd": 1.0, "num_turns": 2},
                {"type": "system", "subtype": "init"}, context_turn(2000), context_turn(7000), context_turn(4000)]
    (tmp_path / ".tdd" / "conductor-108.log").write_text("".join(json.dumps(r) + "\n" for r in sessions))
    monkeypatch.chdir(tmp_path)

    out = render(metrics, capsys)

    line = next(line for line in out.splitlines() if line.startswith("Conductor own spending:"))
    assert re.search(r" in 2 sessions\b.*estimate", line, re.I)
    assert [line for line in out.split("\n") if line.startswith("Conductor context:")] == [
        "Conductor context: first turn 1000 tokens, largest 5000 tokens",
        "Conductor context: first turn 2000 tokens, largest 7000 tokens"]


def test_issue_2309_the_context_line_reports_the_first_turn_even_when_a_later_turn_is_smaller(tmp_path, monkeypatch, capsys, metrics):
    write_log(tmp_path, ONE_STEP)
    sessions = [{"type": "system", "subtype": "init"}, context_turn(4000), context_turn(1000), context_turn(6000),
                {"type": "result", "total_cost_usd": 1.0, "num_turns": 3}]
    (tmp_path / ".tdd" / "conductor-108.log").write_text("".join(json.dumps(r) + "\n" for r in sessions))
    monkeypatch.chdir(tmp_path)

    out = render(metrics, capsys)

    assert [line for line in out.split("\n") if line.startswith("Conductor context:")] == [
        "Conductor context: first turn 4000 tokens, largest 6000 tokens"]


def test_issue_2322_a_step_added_record_with_no_ts_and_no_awake_among_timed_records_still_reports_the_awake_clock(tmp_path, monkeypatch, capsys, metrics):
    write_log(tmp_path, [
        {"ts": 80000, "awake": 5000, "issue": "108", "event": "step-start", "step": "s"},
        {"event": "step-added", "actor": "add-ledger-step", "step": "x"},
        {"ts": 80100, "awake": 5100, "issue": "108", "event": "step-done", "step": "s"},
        {"ts": 90217, "awake": 5217, "issue": "108", "event": "done", "pr": "https://github.com/ztrange/veri/pull/998"}])
    monkeypatch.chdir(tmp_path)

    out = render(metrics, capsys)

    assert "Seconds the machine was not running inside that span: 10000 s" in out
    assert "Every figure in this report is wall-clock" not in out


def test_issue_2499_a_log_only_conductor_spend_is_in_the_total_row_dollars(tmp_path, monkeypatch, capsys, metrics):
    write_log(tmp_path, conductor("one", 9000, "step-start")
              + leaf("one", 9010, "developer", "red", 1, 90, usage=cost(3, "0.10", (100, 200, 1000, 400)))
              + conductor("one", 9110, "step-done"))
    sessions = [{"type": "system", "subtype": "init"}, {"type": "result", "total_cost_usd": 1.25, "num_turns": 40}]
    (tmp_path / ".tdd" / "conductor-108.log").write_text("".join(json.dumps(r) + "\n" for r in sessions))
    monkeypatch.chdir(tmp_path)

    out = render(metrics, capsys)

    assert cells(out, "#### Total", ["$"]) == {"total": ["1.35"]}


def test_issue_2499_a_log_only_conductor_sentence_says_the_total_covers_it_and_the_total_row_equals_leaves_plus_the_figure(tmp_path, monkeypatch, capsys, metrics):
    write_log(tmp_path, conductor("one", 9000, "step-start")
              + leaf("one", 9010, "developer", "red", 1, 90, usage=cost(3, "0.10", (100, 200, 1000, 400)))
              + conductor("one", 9110, "step-done"))
    sessions = [{"type": "system", "subtype": "init"}, {"type": "result", "total_cost_usd": 1.25, "num_turns": 40}]
    (tmp_path / ".tdd" / "conductor-108.log").write_text("".join(json.dumps(r) + "\n" for r in sessions))
    monkeypatch.chdir(tmp_path)

    out = render(metrics, capsys)

    sentence = "Cost is every leaf of the run, and the conductor own spending.\n"
    figure = re.search(r"^Conductor own spending: \$(\d+\.\d\d) over", out, re.M).group(1)
    assert sentence in out
    assert cells(out, "#### Total", ["$"]) == {"total": ["%.2f" % (0.10 + float(figure))]}


def test_issue_2499_an_unpriced_log_only_conductor_session_is_not_claimed_by_the_total_and_the_report_says_the_total_excludes_it(tmp_path, monkeypatch, capsys, metrics):
    write_log(tmp_path, conductor("one", 9000, "step-start")
              + leaf("one", 9010, "developer", "red", 1, 90, usage=cost(3, "0.10", (100, 200, 1000, 400)))
              + conductor("one", 9110, "step-done"))
    turn = {"type": "assistant", "message": {"model": "mystery-9", "usage": {"input_tokens": 10, "output_tokens": 5}}}
    sessions = [{"type": "system", "subtype": "init"}, turn]
    (tmp_path / ".tdd" / "conductor-108.log").write_text("".join(json.dumps(r) + "\n" for r in sessions))
    monkeypatch.chdir(tmp_path)

    out = render(metrics, capsys)

    assert "Conductor own spending: unpriced" in out
    assert "Cost is every leaf of the run, and the conductor own spending.\n" not in out
    assert re.search(r"^.*total.*exclude.*conductor|^.*conductor.*exclude.*total", out, re.M | re.I)


def test_issue_2499_a_conductor_usage_event_sentence_says_the_cost_includes_its_closing_accounting_and_the_total_row_includes_its_dollars(tmp_path, monkeypatch, capsys, metrics):
    write_log(tmp_path, conductor("one", 9000, "step-start")
              + leaf("one", 9010, "developer", "red", 1, 90, usage=cost(3, "0.10", (100, 200, 1000, 400)))
              + conductor("one", 9110, "step-done")
              + [dict(conductor("", 9200, "usage")[0], **cost(12, "0.90", (800, 400, 20000, 2500)))])
    monkeypatch.chdir(tmp_path)

    out = render(metrics, capsys)

    assert ("Cost is every leaf of the run, and the conductor own closing accounting with them, "
            "which this log carries.\n") in out
    assert cells(out, "#### Total", ["$"]) == {"total": ["1.00"]}


def test_issue_2499_a_run_with_no_conductor_usage_event_and_no_conductor_log_says_its_spending_is_not_in_the_cost_and_the_total_row_is_the_leaves_dollars_only(tmp_path, monkeypatch, capsys, metrics):
    write_log(tmp_path, conductor("one", 9000, "step-start")
              + leaf("one", 9010, "developer", "red", 1, 90, usage=cost(3, "0.10", (100, 200, 1000, 400)))
              + conductor("one", 9110, "step-done"))
    monkeypatch.chdir(tmp_path)

    out = render(metrics, capsys)

    assert ("Cost is every leaf of the run, and the conductor own spending is not in it: "
            "this log carries no usage record of the conductor own.\n") in out
    assert "Conductor own spending:" not in out
    assert cells(out, "#### Total", ["$"]) == {"total": ["0.10"]}


def test_issue_2499_a_conductor_figure_from_a_session_without_a_result_record_is_marked_estimated_on_its_spending_line_and_in_the_total_rows_dollars(tmp_path, monkeypatch, capsys, metrics):
    write_log(tmp_path, conductor("one", 9000, "step-start")
              + leaf("one", 9010, "developer", "red", 1, 90, usage=cost(3, "0.10", (100, 200, 1000, 400)))
              + conductor("one", 9110, "step-done"))
    turn = {"type": "assistant", "message": {"model": "claude-opus-5-5", "usage": {"input_tokens": 1_000_000, "output_tokens": 5}}}
    sessions = [{"type": "system", "subtype": "init"}, turn]
    (tmp_path / ".tdd" / "conductor-108.log").write_text("".join(json.dumps(r) + "\n" for r in sessions))
    monkeypatch.chdir(tmp_path)

    out = render(metrics, capsys)

    line = next(line for line in out.splitlines() if line.startswith("Conductor own spending:"))
    assert re.search(r"estimate", line, re.I)
    assert cells(out, "#### Total", ["$"])["total"][0] == "4.10 (estimate)"


def test_issue_2526_a_conductor_log_with_a_priced_and_an_unpriced_session_says_the_total_includes_the_priced_one_and_leaves_out_the_unpriced_one(tmp_path, monkeypatch, capsys, metrics):
    write_log(tmp_path, conductor("one", 9000, "step-start")
              + leaf("one", 9010, "developer", "red", 1, 90, usage=cost(3, "0.10", (100, 200, 1000, 400)))
              + conductor("one", 9110, "step-done"))
    turn = {"type": "assistant", "message": {"model": "mystery-9", "usage": {"input_tokens": 10, "output_tokens": 5}}}
    sessions = [{"type": "system", "subtype": "init"},
                {"type": "result", "total_cost_usd": 1.25, "num_turns": 40},
                {"type": "system", "subtype": "init"}, turn]
    (tmp_path / ".tdd" / "conductor-108.log").write_text("".join(json.dumps(r) + "\n" for r in sessions))
    monkeypatch.chdir(tmp_path)

    out = render(metrics, capsys)

    sentence = next(line for line in out.split("\n") if line.startswith("Cost is every leaf of the run"))
    assert cells(out, "#### Total", ["$"])["total"][0].startswith("1.35")
    assert re.search(r"includ", sentence) and re.search(r"unpriced", sentence)
    assert not re.search(r"total row excludes the conductor own spending", sentence)


def test_a_step_rerouted_to_a_red_repair_with_no_revise_mark_reports_zero_revise_attempts_of_its_budget(tmp_path, monkeypatch, capsys, metrics):
    events = conductor("1", 41000, "step-start")
    events += leaf("1", 41010, "developer", "red", 1, 20) + leaf("1", 41040, "verifier", "red", 1, 10, verdict="PASS")
    events += leaf("1", 41060, "developer", "green", 1, 20)
    events += conductor("1", 41090, "reroute", phase="green", case="the case", kind="repair", budget="2")
    events += leaf("1", 41100, "developer", "red", 2, 20) + leaf("1", 41130, "verifier", "red", 2, 10, verdict="PASS")
    events += leaf("1", 41150, "developer", "green", 2, 20) + leaf("1", 41180, "verifier", "green", 2, 10, verdict="PASS")
    events += conductor("1", 41200, "step-done")
    write_log(tmp_path, events)
    monkeypatch.chdir(tmp_path)

    steps = {row["step"]: row["revise"] for row in table(render(metrics, capsys), "#### By step")}

    assert steps == {"1": "0/2"}


def test_issue_2743_a_conductor_turn_is_priced_at_the_literal_rates_of_each_model_family_the_table_holds(tmp_path, monkeypatch, capsys, metrics):
    write_log(tmp_path, ONE_STEP)
    million = 1_000_000
    old = {"model": "claude-opus-5-6",
           "usage": {"input_tokens": million, "output_tokens": million,
                     "cache_read_input_tokens": million, "cache_creation_input_tokens": million}}
    new = {"model": "claude-opus-5-5",
           "usage": {"input_tokens": million, "output_tokens": million,
                     "cache_read_input_tokens": million,
                     "cache_creation": {"ephemeral_1h_input_tokens": million, "ephemeral_5m_input_tokens": 0}}}
    sessions = [{"type": "system", "subtype": "init"},
                {"type": "assistant", "message": old}, {"type": "assistant", "message": new}]
    (tmp_path / ".tdd" / "conductor-108.log").write_text("".join(json.dumps(r) + "\n" for r in sessions))
    monkeypatch.chdir(tmp_path)

    out = render(metrics, capsys)

    # claude-opus-5-6: 4.00 + 20.00 + 0.20 + 5.00 = 29.20; claude-opus-5-5: 4.00 + 20.00 + 0.20 + 8.00 = 32.20
    assert "Conductor own spending: $61.40 over 2 turns, in 1 sessions" in out


def test_issue_2743_a_leaf_is_reported_at_the_dollars_its_usage_event_records_for_each_model_family_the_table_holds(tmp_path, monkeypatch, capsys, metrics):
    write_log(tmp_path, conductor("s", 990, "step-start")
              + leaf("s", 1000, "developer", "red", 1, 100, usage=dict(cost(3, "110.25", (1, 1, 1, 1)), model="opus"))
              + leaf("s", 1200, "developer", "green", 1, 100,
                     usage=dict(cost(3, "32.20", (1, 1, 1, 1)), model="claude-opus-5-5"))
              + conductor("s", 1340, "step-done"))
    monkeypatch.chdir(tmp_path)

    out = render(metrics, capsys)

    assert cells(out, "#### By phase", ["$"]) == {"red": ["110.25"], "green": ["32.20"]}


def test_issue_2883_the_report_names_each_file_a_suite_flake_event_recorded_and_none_when_the_log_holds_no_such_event(tmp_path, monkeypatch, capsys, metrics):
    flake = {"ts": 150, "issue": "108", "actor": "", "phase": "", "step": "", "attempt": "",
             "event": "suite-flake", "files": "tests/py/test_alpha_flaky.py,tests/py/test_beta_flaky.py"}
    monkeypatch.chdir(tmp_path)

    write_log(tmp_path, ONE_STEP + [flake])
    with_event = render(metrics, capsys)
    write_log(tmp_path, ONE_STEP)
    without = render(metrics, capsys)

    names = ["test_alpha_flaky.py", "test_beta_flaky.py"]
    assert ([name in with_event for name in names], [name in without for name in names]) == ([True, True], [False, False])


def test_the_report_prints_no_unverified_phases_line_for_a_whitespace_only_skip_verify_file_and_trims_a_padded_list(tmp_path, monkeypatch, capsys, metrics):
    write_log(tmp_path, ONE_STEP)
    monkeypatch.chdir(tmp_path)
    pin = tmp_path / ".tdd" / "issue-108-skip-verify"

    pin.write_text(" \n")
    blank = render(metrics, capsys)
    pin.write_text("  refactor \n")
    padded = render(metrics, capsys)

    assert ("Unverified phases" in blank, "⚠️ Unverified phases: refactor\n" in padded) == (False, True)


def test_the_report_counts_refactor_skips_with_reason_switched_off_apart_from_nothing_landed_skips(tmp_path, monkeypatch, capsys, metrics):
    def skip(step, reason):
        return {"event": "verify-refactor-skipped", "step": step, "reason": reason}
    write_log(tmp_path, [{"event": "step-start", "step": "1", "ts": 100}, skip("1", "switched-off"),
                         {"event": "step-done", "step": "1", "ts": 160},
                         {"event": "step-start", "step": "2", "ts": 200}, skip("2", "nothing-landed"),
                         {"event": "step-done", "step": "2", "ts": 260},
                         {"event": "step-start", "step": "3", "ts": 300}, skip("3", "switched-off"),
                         {"event": "step-done", "step": "3", "ts": 360}])
    monkeypatch.chdir(tmp_path)

    assert "Verifiers switched off: refactor 2\n" in render(metrics, capsys)


def test_the_report_counts_switched_off_pin_skips_as_pin_beside_refactor_on_one_comma_separated_line_3938(
        tmp_path, monkeypatch, capsys, metrics):
    def skip(phase, step):
        return {"event": "verify-%s-skipped" % phase, "step": step, "reason": "switched-off"}
    write_log(tmp_path, [{"event": "step-start", "step": "1", "ts": 100}, skip("pin", "1"),
                         {"event": "step-done", "step": "1", "ts": 160},
                         {"event": "step-start", "step": "2", "ts": 200}, skip("refactor", "2"),
                         {"event": "step-done", "step": "2", "ts": 260},
                         {"event": "step-start", "step": "3", "ts": 300}, skip("pin", "3"),
                         {"event": "step-done", "step": "3", "ts": 360}])
    monkeypatch.chdir(tmp_path)

    assert "Verifiers switched off: pin 2, refactor 1\n" in render(metrics, capsys)


def test_the_report_counts_switched_off_green_skips_as_green_beside_pin_and_refactor_on_one_comma_separated_line_3935(
        tmp_path, monkeypatch, capsys, metrics):
    def skip(phase, step, reason="switched-off"):
        return {"event": "verify-%s-skipped" % phase, "step": step, "reason": reason}
    write_log(tmp_path, [{"event": "step-start", "step": "1", "ts": 100}, skip("green", "1"), skip("refactor", "1"),
                         {"event": "step-done", "step": "1", "ts": 160},
                         {"event": "step-start", "step": "2", "ts": 200}, skip("green", "2"), skip("pin", "2"),
                         {"event": "step-done", "step": "2", "ts": 260},
                         {"event": "step-start", "step": "3", "ts": 300}, skip("green", "3", "other"),
                         {"event": "step-done", "step": "3", "ts": 360}])
    monkeypatch.chdir(tmp_path)

    assert "Verifiers switched off: green 2, pin 1, refactor 1\n" in render(metrics, capsys)


def test_the_report_counts_switched_off_red_skips_as_red_between_pin_and_refactor_3936(tmp_path, monkeypatch, capsys, metrics):
    def skip(phase, step):
        return {"event": "verify-%s-skipped" % phase, "step": step, "reason": "switched-off"}
    write_log(tmp_path, [{"event": "step-start", "step": "1", "ts": 100}, skip("red", "1"), skip("pin", "1"),
                         {"event": "step-done", "step": "1", "ts": 160},
                         {"event": "step-start", "step": "2", "ts": 200}, skip("red", "2"), skip("refactor", "2"),
                         {"event": "step-done", "step": "2", "ts": 260}])
    monkeypatch.chdir(tmp_path)

    assert "Verifiers switched off: pin 1, red 2, refactor 1\n" in render(metrics, capsys)


def test_the_report_counts_switched_off_diff_skips_as_diff_first_on_the_line_3937(tmp_path, monkeypatch, capsys, metrics):
    def skip(phase, step):
        return {"event": "verify-%s-skipped" % phase, "step": step, "reason": "switched-off"}
    write_log(tmp_path, [{"event": "step-start", "step": "1", "ts": 100}, skip("diff", "1"),
                         {"event": "step-done", "step": "1", "ts": 160},
                         {"event": "step-start", "step": "2", "ts": 200}, skip("green", "2"), skip("refactor", "2"),
                         {"event": "step-done", "step": "2", "ts": 260}])
    monkeypatch.chdir(tmp_path)

    assert "Verifiers switched off: diff 1, green 1, refactor 1\n" in render(metrics, capsys)


def test_the_report_counts_a_switched_off_verify_branch_skip_as_branch_on_the_line_4472(tmp_path, monkeypatch, capsys, metrics):
    def skip(phase, step):
        return {"event": "verify-%s-skipped" % phase, "step": step, "reason": "switched-off"}
    write_log(tmp_path, [{"event": "step-start", "step": "1", "ts": 100}, skip("refactor", "1"),
                         {"event": "step-done", "step": "1", "ts": 160},
                         {"event": "verify-branch-skipped", "reason": "switched-off"}])
    monkeypatch.chdir(tmp_path)

    assert "Verifiers switched off: branch 1, refactor 1\n" in render(metrics, capsys)


def transcript(path, prompt, turns):
    lines = [{"type": "user", "message": {"role": "user", "content": prompt}}]
    for number, (usage) in enumerate(turns):
        lines.append({"type": "assistant", "message": {"id": "msg_%s_%d" % (path.stem, number), "model": "claude-opus-5-5",
                                                       "usage": usage}})
    path.write_text("".join(json.dumps(line) + "\n" for line in lines))


def test_the_dev_session_is_the_transcript_whose_first_prompt_invokes_vdev_not_one_sorting_before_it(tmp_path, monkeypatch, capsys, metrics):
    write_log(tmp_path, ONE_STEP)
    transcripts = tmp_path / "transcripts"
    transcripts.mkdir()
    transcript(transcripts / "a_dev.jsonl", "fix the flaky test",
               [{"input_tokens": 1, "cache_read_input_tokens": 7, "cache_creation_input_tokens": 0, "output_tokens": 1}] * 3)
    transcript(transcripts / "z_dev.jsonl", "/vdev 3154",
               [{"input_tokens": 1, "cache_read_input_tokens": 50000, "cache_creation_input_tokens": 0, "output_tokens": 1}])
    monkeypatch.chdir(tmp_path)
    monkeypatch.setenv("VERI_SESSION_TRANSCRIPTS", str(transcripts))

    out = render(metrics, capsys)

    assert "Dev session: 1 turns, 50000 cache tokens read, $" in out


def test_the_report_names_the_dev_sessions_turns_cache_tokens_read_and_dollars(tmp_path, monkeypatch, capsys, metrics):
    write_log(tmp_path, ONE_STEP)
    transcripts = tmp_path / "transcripts"
    transcripts.mkdir()
    transcript(transcripts / "dev.jsonl", "/vdev 3154",
               [{"input_tokens": 0, "cache_read_input_tokens": 1000000, "cache_creation_input_tokens": 0, "output_tokens": 20000},
                {"input_tokens": 0, "cache_read_input_tokens": 2000000, "cache_creation_input_tokens": 0, "output_tokens": 0}])
    monkeypatch.chdir(tmp_path)
    monkeypatch.setenv("VERI_SESSION_TRANSCRIPTS", str(transcripts))

    out = render(metrics, capsys)

    assert "Dev session: 2 turns, 3000000 cache tokens read, $1.00\n" in out


def test_the_report_says_unpriced_for_a_dev_session_with_an_unnamed_models_turn_beside_a_priced_one_issue_6625(tmp_path, monkeypatch, capsys, metrics):
    write_log(tmp_path, ONE_STEP)
    transcripts = tmp_path / "transcripts"
    transcripts.mkdir()
    usage = {"input_tokens": 0, "cache_creation_input_tokens": 0, "output_tokens": 1000}
    rows = [{"type": "user", "message": {"role": "user", "content": "/vdev 6625"}},
            {"type": "assistant", "message": {"id": "msg_priced", "model": "claude-opus-5-5",
                                              "usage": dict(usage, cache_read_input_tokens=1000000)}},
            {"type": "assistant", "message": {"id": "msg_unnamed", "model": "claude-mystery-9",
                                              "usage": dict(usage, cache_read_input_tokens=2000000)}}]
    (transcripts / "dev.jsonl").write_text("".join(json.dumps(row) + "\n" for row in rows))
    monkeypatch.chdir(tmp_path)
    monkeypatch.setenv("VERI_SESSION_TRANSCRIPTS", str(transcripts))

    out = render(metrics, capsys)

    assert "Dev session: 2 turns, 3000000 cache tokens read, unpriced\n" in out, out


def test_a_sessions_assistant_turn_timestamped_before_the_issues_first_event_is_left_out_of_its_reported_turns_cache_tokens_and_dollars(tmp_path, monkeypatch, capsys, metrics):
    write_log(tmp_path, [{"event": "step-start", "step": "1", "ts": 1793966400},
                         {"event": "step-done", "step": "1", "ts": 1793966460}])
    transcripts = tmp_path / "transcripts"
    transcripts.mkdir()
    usage = {"input_tokens": 0, "cache_creation_input_tokens": 0, "output_tokens": 0}
    rows = [{"type": "user", "message": {"role": "user", "content": "/vdev 3154"}},
            {"type": "assistant", "timestamp": "2026-11-06T11:59:00.000Z",
             "message": {"id": "msg_early", "model": "claude-opus-5-5", "usage": dict(usage, cache_read_input_tokens=1000000)}},
            {"type": "assistant", "timestamp": "2026-11-06T12:01:00.000Z",
             "message": {"id": "msg_inside", "model": "claude-opus-5-5", "usage": dict(usage, cache_read_input_tokens=2000000)}}]
    (transcripts / "dev.jsonl").write_text("".join(json.dumps(row) + "\n" for row in rows))
    monkeypatch.chdir(tmp_path)
    monkeypatch.setenv("VERI_SESSION_TRANSCRIPTS", str(transcripts))

    out = render(metrics, capsys)

    assert "Dev session: 1 turns, 2000000 cache tokens read, $0.40\n" in out, out


def test_a_sessions_assistant_turn_timestamped_after_the_issues_done_event_is_left_out_of_its_reported_turns_cache_tokens_and_dollars(tmp_path, monkeypatch, capsys, metrics):
    write_log(tmp_path, [{"event": "step-start", "step": "1", "ts": 1793966400},
                         {"event": "step-done", "step": "1", "ts": 1793966460},
                         {"event": "done", "ts": 1793966520}])
    transcripts = tmp_path / "transcripts"
    transcripts.mkdir()
    usage = {"input_tokens": 0, "cache_creation_input_tokens": 0, "output_tokens": 0}
    rows = [{"type": "user", "message": {"role": "user", "content": "/vdev 3154"}},
            {"type": "assistant", "timestamp": "2026-11-06T12:01:00.000Z",
             "message": {"id": "msg_inside", "model": "claude-opus-5-5", "usage": dict(usage, cache_read_input_tokens=2000000)}},
            {"type": "assistant", "timestamp": "2026-11-06T12:05:00.000Z",
             "message": {"id": "msg_late", "model": "claude-opus-5-5", "usage": dict(usage, cache_read_input_tokens=1000000)}}]
    (transcripts / "dev.jsonl").write_text("".join(json.dumps(row) + "\n" for row in rows))
    monkeypatch.chdir(tmp_path)
    monkeypatch.setenv("VERI_SESSION_TRANSCRIPTS", str(transcripts))

    out = render(metrics, capsys)

    assert "Dev session: 1 turns, 2000000 cache tokens read, $0.40\n" in out


def test_an_assistant_message_written_as_several_records_sharing_one_message_id_counts_as_one_turn_with_its_usage_counted_once(tmp_path, monkeypatch, capsys, metrics):
    write_log(tmp_path, [{"event": "step-start", "step": "1", "ts": 1793966400},
                         {"event": "step-done", "step": "1", "ts": 1793966460}])
    transcripts = tmp_path / "transcripts"
    transcripts.mkdir()
    usage = {"input_tokens": 0, "cache_creation_input_tokens": 0, "output_tokens": 0}
    rows = [{"type": "user", "message": {"role": "user", "content": "/vdev 3154"}},
            {"type": "assistant", "timestamp": "2026-11-06T12:00:10.000Z",
             "message": {"id": "msg_split", "model": "claude-opus-5-5", "usage": dict(usage, cache_read_input_tokens=1000000)}},
            {"type": "assistant", "timestamp": "2026-11-06T12:00:11.000Z",
             "message": {"id": "msg_split", "model": "claude-opus-5-5", "usage": dict(usage, cache_read_input_tokens=1000000)}},
            {"type": "assistant", "timestamp": "2026-11-06T12:00:30.000Z",
             "message": {"id": "msg_other", "model": "claude-opus-5-5", "usage": dict(usage, cache_read_input_tokens=2000000)}}]
    (transcripts / "dev.jsonl").write_text("".join(json.dumps(row) + "\n" for row in rows))
    monkeypatch.chdir(tmp_path)
    monkeypatch.setenv("VERI_SESSION_TRANSCRIPTS", str(transcripts))

    out = render(metrics, capsys)

    assert "Dev session: 2 turns, 3000000 cache tokens read, $0.60\n" in out


def test_a_timestamped_dev_transcript_is_counted_whole_when_no_event_carries_a_ts_issue_3201(tmp_path, monkeypatch, capsys, metrics):
    write_log(tmp_path, [{"event": "step-start", "step": "1"}, {"event": "step-done", "step": "1"}])
    transcripts = tmp_path / "transcripts"
    transcripts.mkdir()
    usage = {"input_tokens": 0, "cache_creation_input_tokens": 0, "output_tokens": 0}
    rows = [{"type": "user", "message": {"role": "user", "content": "/vdev 3201"}},
            {"type": "assistant", "timestamp": "2026-11-06T12:01:00.000Z",
             "message": {"id": "msg_one", "model": "claude-opus-5-5", "usage": dict(usage, cache_read_input_tokens=2000000)}}]
    (transcripts / "dev.jsonl").write_text("".join(json.dumps(row) + "\n" for row in rows))
    monkeypatch.chdir(tmp_path)
    monkeypatch.setenv("VERI_SESSION_TRANSCRIPTS", str(transcripts))

    out = render(metrics, capsys)

    assert "Dev session: 1 turns, 2000000 cache tokens read, $" in out


def test_a_run_with_only_a_structural_pass_mark_prints_refactor_totals_with_an_issue_row_counting_that_pass(tmp_path, monkeypatch, capsys, metrics):
    write_log(tmp_path, [{"event": "step-start", "step": "1", "ts": 100},
                         {"event": "step-done", "step": "1", "ts": 160},
                         {"event": "structural-pass", "transforms": "0", "budget": "3",
                          "stopped": "nothing-structural"}])
    monkeypatch.chdir(tmp_path)

    rows = table(render(metrics, capsys), "#### Refactor totals")

    assert rows == [
        {"step": "issue", "passes": "1", "transforms": "0", "landed nothing": "1",
         "stopped": "nothing-structural 1"}]


def test_the_report_gives_the_conductor_turns_and_output_tokens_spent_composing_each_comment_family(tmp_path, monkeypatch, capsys, metrics):
    write_log(tmp_path, ONE_STEP)

    def turn(output_tokens, body=None):
        content = [{"type": "text", "text": "working"}]
        if body is not None:
            content.append({"type": "tool_use", "name": "Bash",
                            "input": {"command": "gh issue comment 108 --body '%s'" % body}})
        return {"type": "assistant", "message": {"usage": {"input_tokens": 10, "output_tokens": output_tokens},
                                                 "content": content}}

    records = [{"type": "system", "subtype": "init"},
               turn(100, "🟢 Green: step 1"),
               turn(40, "🟢 Green: step 2"),
               turn(7),
               turn(25, "🔎 verify-green: PASS"),
               turn(30, "🟢 Green: step 3 🔎 verify-green: PASS"),
               turn(60, "⛔ Bailed: stuck"),
               {"type": "result", "total_cost_usd": 1.0, "num_turns": 6}]
    (tmp_path / ".tdd" / "conductor-108.log").write_text("".join(json.dumps(r) + "\n" for r in records))
    monkeypatch.chdir(tmp_path)

    out = render(metrics, capsys)

    rows = {row["family"]: (row["turns"], row["output tokens"])
            for row in table(out, "#### Conductor comments, by family")}
    assert list(rows) == ["✅ Step done", "✅ Done", "🔴 Red", "🟢 Green", "🛠️ Refactor", "🔎 verify-green",
                          "🔎 verify-refactor", "🔎 verify-<phase> (revised)", "🗺️ Plan", "🗺️ verify-plan",
                          "▶️ Resuming", "⛔ Bailed", "⏹️ Stopped", "Total"]
    assert (rows["🟢 Green"], rows["🔎 verify-green"], rows["⛔ Bailed"], rows["✅ Done"], rows["Total"]) == (
        ("3", "170"), ("2", "55"), ("1", "60"), ("0", "0"), ("5", "255"))


def test_a_revised_verify_comment_counts_only_in_the_revised_family_and_a_verify_red_comment_in_the_red_family(tmp_path, monkeypatch, capsys, metrics):
    write_log(tmp_path, ONE_STEP)

    def turn(output_tokens, body, content_head=()):
        content = list(content_head) + [{"type": "tool_use", "name": "Bash",
                                         "input": {"command": "gh issue comment 108 --body '%s'" % body}}]
        return {"type": "assistant", "message": {"usage": {"input_tokens": 10, "output_tokens": output_tokens},
                                                 "content": content}}

    records = [{"type": "system", "subtype": "init"},
               turn(30, "🔎 verify-green (revised): PASS", content_head=["stray text block"]),
               turn(20, "🔎 verify-refactor (revised): PASS"),
               turn(11, "🔎 verify-red: PASS"),
               {"type": "result", "total_cost_usd": 1.0, "num_turns": 3}]
    (tmp_path / ".tdd" / "conductor-108.log").write_text("".join(json.dumps(r) + "\n" for r in records))
    monkeypatch.chdir(tmp_path)

    out = render(metrics, capsys)

    rows = {row["family"]: (row["turns"], row["output tokens"])
            for row in table(out, "#### Conductor comments, by family")}
    assert (rows["🔎 verify-<phase> (revised)"], rows["🔎 verify-green"], rows["🔎 verify-refactor"],
            rows["🔴 Red"]) == (("2", "50"), ("0", "0"), ("0", "0"), ("1", "11"))


def test_the_comment_family_table_prices_each_families_output_tokens_at_the_output_rate_of_the_model_of_each_turn(tmp_path, monkeypatch, capsys, metrics):
    write_log(tmp_path, ONE_STEP)

    def turn(model, output_tokens, body):
        return {"type": "assistant", "message": {"model": model, "usage": {"input_tokens": 10, "output_tokens": output_tokens},
                                                 "content": [{"type": "tool_use", "name": "Bash",
                                                              "input": {"command": "gh issue comment 108 --body '%s'" % body}}]}}

    prices = importlib.import_module("prices").PRICES
    monkeypatch.setitem(prices, "claude-dear-1", dict(prices["claude-opus-5-5"], output=75.00))
    records = [{"type": "system", "subtype": "init"},
               turn("claude-dear-1", 100000, "🟢 Green: step 1"),
               turn("claude-opus-5-5", 50000, "🟢 Green: step 2"),
               turn("claude-opus-5-5", 20000, "🔎 verify-green: PASS"),
               {"type": "result", "total_cost_usd": 1.0, "num_turns": 3}]
    (tmp_path / ".tdd" / "conductor-108.log").write_text("".join(json.dumps(r) + "\n" for r in records))
    monkeypatch.chdir(tmp_path)

    out = render(metrics, capsys)

    rows = {row["family"]: row["dollars"] for row in table(out, "#### Conductor comments, by family")}
    assert (rows["🟢 Green"], rows["🔎 verify-green"], rows["✅ Done"]) == ("$8.50", "$0.40", "$0.00")


def test_the_comment_family_table_prices_a_named_models_turn_and_leaves_a_turn_of_an_unpriced_model_out_of_the_dollars(tmp_path, monkeypatch, capsys, metrics):
    write_log(tmp_path, ONE_STEP)

    def turn(message_extra, output_tokens, body):
        return {"type": "assistant", "message": dict(message_extra, usage={"input_tokens": 10, "output_tokens": output_tokens},
                                                     content=[{"type": "tool_use", "name": "Bash",
                                                               "input": {"command": "gh issue comment 108 --body '%s'" % body}}])}

    records = [{"type": "system", "subtype": "init"},
               turn({"model": "claude-opus-5-5"}, 10000, "🟢 Green: step 1"),
               turn({"model": "mystery-model-9"}, 10000, "🔎 verify-green: PASS"),
               {"type": "result", "total_cost_usd": 1.0, "num_turns": 2}]
    (tmp_path / ".tdd" / "conductor-108.log").write_text("".join(json.dumps(r) + "\n" for r in records))
    monkeypatch.chdir(tmp_path)

    out = render(metrics, capsys)

    rows = {row["family"]: (row["turns"], row["dollars"]) for row in table(out, "#### Conductor comments, by family")}
    assert (rows["🟢 Green"], rows["🔎 verify-green"]) == (("1", "$0.20"), ("1", "$0.00"))


def test_the_comment_family_table_counts_a_message_written_as_several_records_once_with_output_tokens_split_from_the_result_total(tmp_path, monkeypatch, capsys, metrics):
    write_log(tmp_path, ONE_STEP)

    def record(message_id, body=None):
        content = [{"type": "text", "text": "working"}]
        if body is not None:
            content.append({"type": "tool_use", "name": "Bash",
                            "input": {"command": "gh issue comment 108 --body '%s'" % body}})
        return {"type": "assistant", "message": {"id": message_id, "usage": {"input_tokens": 10, "output_tokens": 1},
                                                 "content": content}}

    records = [{"type": "system", "subtype": "init"},
               record("msg_a", "🟢 Green: step 1"), record("msg_a", "🟢 Green: step 1"), record("msg_a", "🟢 Green: step 1"),
               record("msg_b"),
               record("msg_c", "🔎 verify-green: PASS"), record("msg_c", "🔎 verify-green: PASS"),
               {"type": "result", "total_cost_usd": 1.0, "num_turns": 3, "usage": {"output_tokens": 300}}]
    (tmp_path / ".tdd" / "conductor-108.log").write_text("".join(json.dumps(r) + "\n" for r in records))
    monkeypatch.chdir(tmp_path)

    out = render(metrics, capsys)

    rows = {row["family"]: (row["turns"], row["output tokens"])
            for row in table(out, "#### Conductor comments, by family")}
    assert (rows["🟢 Green"], rows["🔎 verify-green"]) == (("1", "100"), ("1", "100"))


def test_the_comment_family_table_counts_turns_of_a_transcript_with_no_result_record_with_each_turns_own_output_tokens(tmp_path, monkeypatch, capsys, metrics):
    write_log(tmp_path, ONE_STEP)

    def record(message_id, output_tokens, body):
        return {"type": "assistant", "message": {"id": message_id, "usage": {"input_tokens": 10, "output_tokens": output_tokens},
                                                 "content": [{"type": "tool_use", "name": "Bash",
                                                              "input": {"command": "gh issue comment 108 --body '%s'" % body}}]}}

    records = [{"type": "system", "subtype": "init"},
               record("msg_a", 7, "🟢 Green: step 1"),
               record("msg_b", 5, "🔎 verify-green: PASS")]
    (tmp_path / ".tdd" / "conductor-108.log").write_text("".join(json.dumps(r) + "\n" for r in records))
    monkeypatch.chdir(tmp_path)

    out = render(metrics, capsys)

    rows = {row["family"]: (row["turns"], row["output tokens"])
            for row in table(out, "#### Conductor comments, by family")}
    assert (rows["🟢 Green"], rows["🔎 verify-green"]) == (("1", "7"), ("1", "5"))


def test_the_comment_family_table_counts_a_comment_whose_tool_use_sits_only_in_a_later_record_of_its_message(tmp_path, monkeypatch, capsys, metrics):
    write_log(tmp_path, ONE_STEP)

    def record(content):
        return {"type": "assistant", "message": {"id": "msg_a", "usage": {"input_tokens": 10, "output_tokens": 1},
                                                 "content": content}}

    records = [{"type": "system", "subtype": "init"},
               record([{"type": "text", "text": "working"}]),
               record([{"type": "tool_use", "name": "Bash",
                        "input": {"command": "gh issue comment 108 --body '🟢 Green: step 1'"}}]),
               {"type": "result", "total_cost_usd": 1.0, "num_turns": 1, "usage": {"output_tokens": 100}}]
    (tmp_path / ".tdd" / "conductor-108.log").write_text("".join(json.dumps(r) + "\n" for r in records))
    monkeypatch.chdir(tmp_path)

    out = render(metrics, capsys)

    rows = {row["family"]: (row["turns"], row["output tokens"])
            for row in table(out, "#### Conductor comments, by family")}
    assert rows["🟢 Green"] == ("1", "100")


def test_the_comment_family_table_total_row_counts_a_comment_matching_two_families_once(tmp_path, monkeypatch, capsys, metrics):
    write_log(tmp_path, ONE_STEP)
    body = "🔴 Red: step 1 🔎 verify-red: PASS"
    records = [{"type": "system", "subtype": "init"},
               {"type": "assistant", "message": {"id": "msg_a", "usage": {"input_tokens": 10, "output_tokens": 1},
                                                 "content": [{"type": "tool_use", "name": "Bash",
                                                              "input": {"command": "gh issue comment 108 --body '%s'" % body}}]}},
               {"type": "result", "total_cost_usd": 1.0, "num_turns": 1, "usage": {"output_tokens": 100}}]
    (tmp_path / ".tdd" / "conductor-108.log").write_text("".join(json.dumps(r) + "\n" for r in records))
    monkeypatch.chdir(tmp_path)

    out = render(metrics, capsys)

    rows = {row["family"]: row["turns"] for row in table(out, "#### Conductor comments, by family")}
    assert rows.get("Total") == "1"


def test_issue_3288_a_later_record_of_a_message_id_after_the_result_that_flushed_its_turn_still_counts_its_comment_family(tmp_path, metrics):
    def record(content):
        return {"type": "assistant", "message": {"id": "m1", "content": content, "usage": {"output_tokens": 10}}}

    comment = [{"type": "tool_use", "name": "Bash", "input": {"command": "gh issue comment 1 --body '🟢 Green'"}}]
    records = [record([]), {"type": "result", "usage": {"output_tokens": 10}}, record(comment)]
    (tmp_path / "conductor-108.log").write_text("".join(json.dumps(r) + "\n" for r in records))

    _, turn_rows = metrics.conductor_sessions("108", str(tmp_path / "events.jsonl"))

    assert turn_rows.families["🟢 Green"][0] == 1


def test_issue_3288_a_later_record_after_the_flushing_result_counts_a_new_family_once_and_a_repeated_family_not_again(tmp_path, metrics):
    def record(command):
        content = [{"type": "tool_use", "name": "Bash", "input": {"command": command}}]
        return {"type": "assistant", "message": {"id": "m1", "content": content, "usage": {"output_tokens": 10}}}

    green = "gh issue comment 1 --body '🟢 Green'"
    red = "gh issue comment 1 --body '🔴 Red'"
    records = [record(green), {"type": "result", "usage": {"output_tokens": 10}}, record(green + "; " + red)]
    (tmp_path / "conductor-108.log").write_text("".join(json.dumps(r) + "\n" for r in records))

    _, turn_rows = metrics.conductor_sessions("108", str(tmp_path / "events.jsonl"))

    assert turn_rows.families["🔴 Red"][0] == 1
    assert turn_rows.families["🟢 Green"][0] == 1


def test_issue_3288_a_message_id_reused_in_the_next_session_counts_as_a_new_turn_while_a_duplicate_inside_an_open_turn_merges(tmp_path, metrics):
    def record(message_id, command=None):
        content = [] if command is None else [{"type": "tool_use", "name": "Bash", "input": {"command": command}}]
        return {"type": "assistant", "message": {"id": message_id, "model": "claude-opus-5-5", "content": content, "usage": {"output_tokens": 10}}}

    result = {"type": "result", "usage": {"output_tokens": 10}}
    green = "gh issue comment 1 --body '🟢 Green'"
    red = "gh issue comment 1 --body '🔴 Red'"
    records = [record("m1"), result, record("m1", green), result,
               record("m2"), record("m2", red), result]
    (tmp_path / "conductor-108.log").write_text("".join(json.dumps(r) + "\n" for r in records))

    _, turn_rows = metrics.conductor_sessions("108", str(tmp_path / "events.jsonl"))

    assert len(turn_rows) == 3
    assert [row[0] for row in turn_rows] == ["1", "2", "3"]
    assert all(row[1].startswith("$") for row in turn_rows)
    assert turn_rows.families["🟢 Green"][0] == 1
    assert turn_rows.families["🔴 Red"][0] == 1
    assert turn_rows.families["Total"][0] == 2



def test_issue_3288_a_reused_id_carrying_comment_names_opens_a_new_turn_while_a_later_name_less_record_of_a_flushed_id_is_a_duplicate(tmp_path, metrics):
    def record(command=None):
        content = [] if command is None else [{"type": "tool_use", "name": "Bash", "input": {"command": command}}]
        return {"type": "assistant", "message": {"id": "m1", "model": "claude-opus-5-5", "content": content, "usage": {"output_tokens": 10}}}

    result = {"type": "result", "usage": {"output_tokens": 10}}
    green = "gh issue comment 1 --body '🟢 Green'"
    red = "gh issue comment 1 --body '🔴 Red'"
    records = [record(green), result, record(red), result, record(), result]
    (tmp_path / "conductor-108.log").write_text("".join(json.dumps(r) + "\n" for r in records))

    _, turn_rows = metrics.conductor_sessions("108", str(tmp_path / "events.jsonl"))

    assert len(turn_rows) == 2
    assert all(row[1].startswith("$") for row in turn_rows)
    assert turn_rows.families["🟢 Green"][0] == 1
    assert turn_rows.families["🔴 Red"][0] == 1


def test_issue_3288_a_reused_id_with_the_same_comment_names_opens_a_new_turn_while_a_later_name_less_record_of_it_stays_a_duplicate(tmp_path, metrics):
    def record(command=None):
        content = [] if command is None else [{"type": "tool_use", "name": "Bash", "input": {"command": command}}]
        return {"type": "assistant", "message": {"id": "m1", "content": content, "usage": {"output_tokens": 10}}}

    result = {"type": "result", "usage": {"output_tokens": 10}}
    green = "gh issue comment 1 --body '🟢 Green'"
    records = [record(green), result, record(green), result, record(), result]
    (tmp_path / "conductor-108.log").write_text("".join(json.dumps(r) + "\n" for r in records))

    _, turn_rows = metrics.conductor_sessions("108", str(tmp_path / "events.jsonl"))

    assert len(turn_rows) == 2
    assert turn_rows.families["🟢 Green"][0] == 2


def test_issue_3288_a_reused_name_less_id_opens_a_new_turn_of_its_own_session(tmp_path, metrics):
    record = {"type": "assistant", "message": {"id": "m1", "model": "claude-opus-5-5", "content": [], "usage": {"output_tokens": 10}}}
    result = {"type": "result", "usage": {"output_tokens": 10}}
    records = [record, result, record, result]
    (tmp_path / "conductor-108.log").write_text("".join(json.dumps(r) + "\n" for r in records))

    _, turn_rows = metrics.conductor_sessions("108", str(tmp_path / "events.jsonl"))

    assert len(turn_rows) == 2
    assert all(row[1].startswith("$") for row in turn_rows)


def test_main_prints_the_adjudications_counted_per_outcome_from_the_adjudicated_events(tmp_path, monkeypatch, capsys, metrics):
    adjudicated = [{"event": "adjudicated", "step": "1", "ts": 110 + i, "cause": "ci-timeout", "outcome": outcome, "reason": "r"}
                   for i, outcome in enumerate(["retry", "retry", "bail", "unparsed"])]
    write_log(tmp_path, [ONE_STEP[0], *adjudicated, ONE_STEP[1]])
    monkeypatch.chdir(tmp_path)

    out = render(metrics, capsys)

    lines = [line for line in out.split("\n") if "djudication" in line]
    assert len(lines) == 1, out
    counts = dict(re.findall(r"(retry|bail|route|unparsed)\D{0,4}(\d+)", lines[0]))
    assert counts == {"retry": "2", "bail": "1", "route": "0", "unparsed": "1"}, lines[0]


def test_main_prints_the_adjudicate_leafs_cost_under_a_role_of_its_own_in_the_by_model_table(tmp_path, monkeypatch, capsys, metrics):
    opus = "claude-opus-5-5"
    spend = dict(cost(4, "0.75", [100, 200, 300, 400], 5000), model=opus)
    write_log(tmp_path, conductor("1", 100, "step-start")
              + leaf("1", 110, "adjudicator", "adjudicate", 1, 30, usage=spend)
              + conductor("1", 160, "step-done"))
    monkeypatch.chdir(tmp_path)

    out = render(metrics, capsys)

    rows = {(row["role"], row["model"]): row for row in table(out, "#### By model")}
    assert ("adjudicator", opus) in rows, sorted(rows)
    assert rows[("adjudicator", opus)]["$"].lstrip("$") == "0.75"


def test_rendered_answers_code_report_and_stderr_text_without_printing(tmp_path, monkeypatch, capsys, metrics):
    write_log(tmp_path, ONE_STEP)
    monkeypatch.chdir(tmp_path)

    code, out, err = metrics.rendered("108")
    refused = metrics.rendered("")
    printed = render(metrics, capsys, ["108"])

    assert (code, err) == (0, "")
    assert out == printed and out.startswith("### 📊 Metrics — issue 108\n")
    assert refused == (2, "", "usage: metrics.sh <issue-number> [--json]\n")


def named(name, events):
    return [dict(e, name=name) if e["event"] == "launch" else e for e in events]


def test_4012_revise_green_by_model_counts_each_models_leaves_and_the_first_green_verdict_of_the_step_after_each(
        tmp_path, monkeypatch, capsys, metrics):
    opus, sonnet = "claude-opus-5-5", "claude-sonnet-5-5"
    events = (conductor("1", 100, "step-start")
              + named("develop-green", leaf("1", 110, "developer", "green", 1, 10, usage=dict(model=sonnet)))
              + leaf("1", 130, "verifier", "green", 1, 10, verdict="REJECT")
              + named("revise-green", leaf("1", 150, "developer", "green", 2, 10, usage=dict(model=opus)))
              + leaf("1", 170, "verifier", "red", 9, 10, verdict="REJECT")
              + leaf("1", 190, "verifier", "green", 2, 10, verdict="PASS")
              + leaf("1", 210, "verifier", "green", 3, 10, verdict="REJECT")
              + conductor("1", 230, "step-done")
              + conductor("2", 300, "step-start")
              + named("revise-green", leaf("2", 310, "developer", "green", 1, 10, usage=dict(model=sonnet)))
              + leaf("2", 330, "verifier", "green", 1, 10, verdict="REJECT")
              + named("revise-green-2", leaf("2", 350, "developer", "green", 2, 10, usage=dict(model=sonnet)))
              + leaf("2", 370, "verifier", "green", 2, 10, verdict="PASS")
              + named("revise-green", leaf("2", 390, "developer", "green", 3, 10, usage=dict(model=opus)))
              + conductor("2", 410, "step-done"))
    write_log(tmp_path, events)
    monkeypatch.chdir(tmp_path)

    rows = table(render(metrics, capsys), "#### Revise-green, by model")

    assert rows == [{"model": opus, "leaves": "2", "PASS": "1", "REJECT": "0"},
                    {"model": sonnet, "leaves": "2", "PASS": "1", "REJECT": "1"}]


def test_4012_no_revise_green_by_model_section_when_no_revise_green_leaf_ran(tmp_path, monkeypatch, capsys, metrics):
    write_log(tmp_path, conductor("1", 100, "step-start")
              + named("develop-green", leaf("1", 110, "developer", "green", 1, 10, usage=dict(model="opus")))
              + leaf("1", 130, "verifier", "green", 1, 10, verdict="PASS")
              + conductor("1", 150, "step-done"))
    monkeypatch.chdir(tmp_path)

    assert "Revise-green" not in render(metrics, capsys)


def test_6232_the_report_wall_time_is_the_done_marks_wall_seconds_summed_over_the_launches(tmp_path, monkeypatch, capsys,
                                                                                           metrics):
    event = importlib.import_module("veri.event")
    (tmp_path / ".git").mkdir()
    write_log(tmp_path, [{"ts": ts, "awake": ts, "event": name} for ts, name in (
        (1000, "conductor-start"), (1600, "step"),
        (5000, "conductor-start"), (5500, "bail"), (6000, "comment"),
        (20000, "conductor-start"), (20010, "resume"))])
    monkeypatch.setattr(event, "awake_reading", lambda: b"20100")
    event.append_at(event.RunPlace(str(tmp_path), {"issue": "108"}), "done", ["pr=https://x/pull/1"], ts=20100)
    done = json.loads((tmp_path / ".tdd" / "events.jsonl").read_text().splitlines()[-1])
    monkeypatch.chdir(tmp_path)

    stated = re.findall(r"^Wall time for the issue: (\d+) s", render(metrics, capsys), re.MULTILINE)

    assert (done["wall_seconds"], stated) == ("1200", ["1200"])


def test_6232_the_report_seconds_the_machine_was_not_running_count_only_time_inside_launches(tmp_path, monkeypatch,
                                                                                             capsys, metrics):
    write_log(tmp_path, [{"ts": ts, "awake": awake, "issue": "108", "event": name} for ts, awake, name in (
        (1000, 1000, "conductor-start"), (1600, 1500, "step"),
        (5200, 1500, "conductor-start"), (5300, 1600, "done"))])
    monkeypatch.chdir(tmp_path)

    stated = re.findall(r"^Seconds the machine was not running inside that span: (\d+) s", render(metrics, capsys),
                        re.MULTILINE)

    assert stated == ["100"]


def test_6232_the_report_wall_time_sentence_says_it_sums_the_launches_without_the_time_between_them(tmp_path, monkeypatch,
                                                                                                   capsys, metrics):
    write_log(tmp_path, [{"ts": ts, "awake": ts, "issue": "108", "event": name}
                         for ts, name in ((1000, "conductor-start"), (1100, "done"))])
    monkeypatch.chdir(tmp_path)

    stated = [line for line in render(metrics, capsys).split("\n") if line.startswith("Wall time for the issue: ")]

    assert stated == ["Wall time for the issue: 100 s, summed over the run's launches, without the time between them."]


def test_6232_a_line_with_no_awake_reading_after_done_leaves_the_report_stating_the_done_marks_wall_seconds(
        tmp_path, monkeypatch, capsys, metrics):
    event = importlib.import_module("veri.event")
    (tmp_path / ".git").mkdir()
    write_log(tmp_path, [{"ts": 1000, "awake": 1000, "event": "conductor-start"}])
    monkeypatch.setattr(event, "awake_reading", lambda: b"3000")
    event.append_at(event.RunPlace(str(tmp_path), {"issue": "108"}), "done", ["pr=https://x/pull/1"], ts=5000)
    journal = tmp_path / ".tdd" / "events.jsonl"
    done = json.loads(journal.read_text().splitlines()[-1])
    with journal.open("a") as lines:
        lines.write(json.dumps({"ts": 5010, "issue": "108", "event": "comment"}) + "\n")
    monkeypatch.chdir(tmp_path)

    stated = re.findall(r"^Wall time for the issue: (\d+) s", render(metrics, capsys), re.MULTILINE)

    assert (done["wall_seconds"], stated) == ("2000", ["2000"])


def test_6429_the_issue_wall_counts_a_skill_repin_directly_before_a_conductor_start_with_the_launch_that_follows(
        tmp_path, monkeypatch, capsys, metrics):
    write_log(tmp_path, [{"issue": "108", "event": event, "ts": ts, "awake": awake} for event, ts, awake in (
        ("conductor-start", 1000, 50000), ("test-run", 1900, 50900), ("skill-repin", 2200, 260),
        ("conductor-start", 2204, 264), ("done", 2304, 364))])
    monkeypatch.chdir(tmp_path)

    out = render(metrics, capsys)

    assert "Wall time for the issue: 1004 s," in out


def test_6604_the_report_of_a_journal_whose_only_conductor_record_is_a_turn_line_prints_its_own_spending_as_an_estimate(
        tmp_path, monkeypatch, capsys, metrics):
    write_log(tmp_path, ONE_STEP + conductor("1", 140, "conductor-turn", session="s1", num_turns="5",
                                             total_cost_usd="3.00"))
    monkeypatch.chdir(tmp_path)

    out = render(metrics, capsys)

    assert "Conductor own spending: $3.00 over 5 turns, in 1 sessions (estimate).\n" in out
    assert "this log carries no usage record of the conductor own" not in out


def test_6644_a_run_with_no_conductor_cost_prints_one_rework_line_after_the_bail_and_switch_lines_and_before_caused_by(
        tmp_path, monkeypatch, capsys, metrics):
    def spent(step, ts, actor, attempt, dollars, **verdict):
        return leaf(step, ts, actor, "green", attempt, 10, usage=cost(1, dollars, (1, 1, 1, 1)), **verdict)

    write_log(tmp_path, spent("1", 100, "developer", 1, "0.40") + spent("1", 120, "verifier", 1, "0.10", verdict="REJECT")
              + spent("1", 140, "developer", 2, "0.20") + spent("1", 160, "verifier", 2, "0.05", verdict="PASS")
              + spent("2", 200, "developer", 1, "0.30")
              + [{"event": "bail", "cause": "stuck", "classification": "system", "ts": 1790000200},
                 {"event": "vish-takeover", "mode": "fallback", "ts": 1790000300},
                 {"event": "caused-by", "caused_by": "7", "ts": 1790000400}])
    monkeypatch.chdir(tmp_path)
    monkeypatch.delenv("VERI_LABEL", raising=False)

    lines = render(metrics, capsys).split("\n")

    at = lines.index("Lane: ready-for-agent")
    assert lines[at:at + 5] == ["Lane: ready-for-agent", "Bail: 1790000200 stuck", "Switch to vish: 1790000300 fallback",
                                "Rework: rejected=0.50 repairs=0.00 lost=0.30", "Caused by: #7"]
    assert [line for line in lines if line.startswith("Rework:")] == ["Rework: rejected=0.50 repairs=0.00 lost=0.30"]


@pytest.mark.parametrize("marks", [
    "⟦test-quality⟧ ⟦diff-checked⟧ ⟦added⟧", "⟦redundant-case⟧ ⟦diff-checked⟧ ⟦added⟧", "⟦branch-repair⟧",
    "⟦suite-repair⟧", "⟦fixture-repair⟧ ⟦added⟧"])
def test_6644_every_attempt_of_a_repair_step_passed_rejected_or_lost_is_in_repairs_and_in_no_other_key(
        tmp_path, monkeypatch, capsys, metrics, marks):
    def spent(step, ts, actor, attempt, dollars, **verdict):
        return leaf("%s %s ⟦criterion 1⟧" % (step, marks), ts, actor, "green", attempt, 10,
                    usage=cost(1, dollars, (1, 1, 1, 1)), **verdict)

    write_log(tmp_path, spent("mend", 100, "developer", 1, "0.40") + spent("mend", 120, "verifier", 1, "0.10", verdict="REJECT")
              + spent("mend", 140, "developer", 2, "0.20") + spent("mend", 160, "verifier", 2, "0.05", verdict="PASS")
              + conductor("", 180, "conductor-start") + spent("mend again", 200, "developer", 1, "0.30")
              + [{"event": "bail", "cause": "stuck", "classification": "system", "ts": 1790000200}])
    monkeypatch.chdir(tmp_path)

    lines = render(metrics, capsys).split("\n")

    assert [line for line in lines if line.startswith("Rework:")] == ["Rework: rejected=0.00 repairs=1.05 lost=0.00"]


def test_6644_a_planned_fixture_repair_step_is_no_repair_step_so_its_rejected_attempt_is_in_rejected(
        tmp_path, monkeypatch, capsys, metrics):
    def spent(ts, actor, attempt, dollars, **verdict):
        return leaf("mend ⟦fixture-repair⟧ ⟦criterion 1⟧", ts, actor, "green", attempt, 10,
                    usage=cost(1, dollars, (1, 1, 1, 1)), **verdict)

    write_log(tmp_path, spent(100, "developer", 1, "0.40") + spent(120, "verifier", 1, "0.10", verdict="REJECT")
              + spent(140, "developer", 2, "0.20") + spent(160, "verifier", 2, "0.05", verdict="PASS"))
    monkeypatch.chdir(tmp_path)

    lines = render(metrics, capsys).split("\n")

    assert [line for line in lines if line.startswith("Rework:")] == ["Rework: rejected=0.50 repairs=0.00 lost=0.00"]


@pytest.mark.parametrize("step", [
    "mend ⟦owed-refactor⟧ ⟦diff-checked⟧ ⟦added⟧ ⟦criterion 1⟧", "mend the `⟦test-quality⟧` reader ⟦criterion 1⟧"],
    ids=["owed-refactor", "quoted test-quality"])
def test_6644_an_owed_refactor_step_or_one_only_quoting_a_repair_mark_is_no_repair_step_so_its_rejected_attempt_is_in_rejected(
        tmp_path, monkeypatch, capsys, metrics, step):
    def spent(ts, actor, attempt, dollars, **verdict):
        return leaf(step, ts, actor, "green", attempt, 10, usage=cost(1, dollars, (1, 1, 1, 1)), **verdict)

    write_log(tmp_path, spent(100, "developer", 1, "0.40") + spent(120, "verifier", 1, "0.10", verdict="REJECT")
              + spent(140, "developer", 2, "0.20") + spent(160, "verifier", 2, "0.05", verdict="PASS"))
    monkeypatch.chdir(tmp_path)

    lines = render(metrics, capsys).split("\n")

    assert [line for line in lines if line.startswith("Rework:")] == ["Rework: rejected=0.50 repairs=0.00 lost=0.00"]


def test_6644_a_rejected_plan_review_and_a_rejected_branch_review_name_no_step_and_are_in_rejected(
        tmp_path, monkeypatch, capsys, metrics):
    def reviewed(ts, phase, attempt, dollars, verdict):
        return leaf("", ts, "verifier", phase, attempt, 10, usage=cost(1, dollars, (1, 1, 1, 1)), verdict=verdict)

    write_log(tmp_path, reviewed(100, "plan", 1, "0.40", "REJECT") + reviewed(120, "plan", 2, "0.05", "PASS")
              + ONE_STEP + reviewed(200, "branch", 1, "0.30", "REJECT") + reviewed(220, "branch", 2, "0.02", "PASS"))
    monkeypatch.chdir(tmp_path)

    lines = render(metrics, capsys).split("\n")

    assert [line for line in lines if line.startswith("Rework:")] == ["Rework: rejected=0.70 repairs=0.00 lost=0.00"]


def test_6644_of_two_plan_reviews_of_one_attempt_number_the_rejected_one_alone_is_in_rejected(
        tmp_path, monkeypatch, capsys, metrics):
    def reviewed(ts, dollars, verdict):
        return leaf("", ts, "verifier", "plan", 1, 10, usage=cost(1, dollars, (1, 1, 1, 1)), verdict=verdict)

    write_log(tmp_path, reviewed(100, "0.40", "REJECT") + reviewed(120, "0.05", "PASS"))
    monkeypatch.chdir(tmp_path)

    lines = render(metrics, capsys).split("\n")

    assert [line for line in lines if line.startswith("Rework:")] == ["Rework: rejected=0.40 repairs=0.00 lost=0.00"]


def test_6644_a_passed_plan_review_is_not_in_rejected_when_a_later_one_of_its_attempt_number_is_rejected(
        tmp_path, monkeypatch, capsys, metrics):
    def reviewed(ts, dollars, verdict):
        return leaf("", ts, "verifier", "plan", 1, 10, usage=cost(1, dollars, (1, 1, 1, 1)), verdict=verdict)

    write_log(tmp_path, reviewed(100, "0.40", "PASS") + reviewed(120, "0.05", "REJECT"))
    monkeypatch.chdir(tmp_path)

    lines = render(metrics, capsys).split("\n")

    assert [line for line in lines if line.startswith("Rework:")] == ["Rework: rejected=0.05 repairs=0.00 lost=0.00"]


def test_6644_a_rejected_plan_review_naming_no_step_adds_nothing_to_the_plan_row_of_rework_and_waste_by_phase(
        tmp_path, monkeypatch, capsys, metrics):
    write_log(tmp_path, leaf("", 100, "verifier", "plan", 1, 10, usage=cost(1, "0.40", (1, 1, 1, 1)), verdict="REJECT"))
    monkeypatch.chdir(tmp_path)

    rows = cells(render(metrics, capsys), "#### Rework and waste, by phase",
                 ["rework wall s", "rework $", "waste wall s", "waste $"])

    assert rows["plan"] == ["0", "0.00", "0", "0.00"]


def test_6644_leaves_that_cost_nothing_leave_the_conductor_no_share_of_rework_and_total_is_its_cost_alone(
        tmp_path, monkeypatch, capsys, metrics):
    write_log(tmp_path, leaf("1", 100, "developer", "red", 1, 10, status="137")
              + conductor("", 200, "usage", **cost(12, "3.00", (800, 400, 20000, 2500))))
    monkeypatch.chdir(tmp_path)

    out = render(metrics, capsys)

    assert [line for line in out.split("\n") if line.startswith("Rework:")] == [
        "Rework: rejected=0.00 repairs=0.00 lost=0.00 conductor=0.00 total=3.00"]
    assert cells(out, "#### Total", ["$"]) == {"total": ["3.00"]}


def test_6644_the_conductor_in_rework_is_its_cost_times_the_leaves_share_of_rejected_repairs_and_lost(
        tmp_path, monkeypatch, capsys, metrics):
    def spent(step, ts, actor, attempt, dollars, **verdict):
        return leaf(step, ts, actor, "green", attempt, 10, usage=cost(1, dollars, (1, 1, 1, 1)), **verdict)

    write_log(tmp_path, spent("1", 100, "developer", 1, "0.40") + spent("1", 120, "verifier", 1, "0.10", verdict="REJECT")
              + spent("1", 140, "developer", 2, "0.20") + spent("1", 160, "verifier", 2, "0.05", verdict="PASS")
              + spent("mend ⟦branch-repair⟧", 200, "developer", 1, "0.60")
              + spent("mend ⟦branch-repair⟧", 220, "verifier", 1, "0.15", verdict="PASS")
              + spent("2", 300, "developer", 1, "0.30")
              + [{"event": "bail", "cause": "stuck", "classification": "system", "ts": 1790000200}]
              + conductor("", 400, "usage", **cost(12, "3.60", (800, 400, 20000, 2500))))
    monkeypatch.chdir(tmp_path)

    lines = render(metrics, capsys).split("\n")

    assert [line for line in lines if line.startswith("Rework:")] == [
        "Rework: rejected=0.50 repairs=0.75 lost=0.30 conductor=3.10 total=5.40"]


def test_6644_one_unpriced_conductor_session_beside_a_priced_one_leaves_conductor_and_total_off_the_rework_line(
        tmp_path, monkeypatch, capsys, metrics):
    def spent(ts, actor, attempt, dollars, verdict=None):
        return leaf("1", ts, actor, "green", attempt, 10, usage=cost(1, dollars, (1, 1, 1, 1)), verdict=verdict)

    write_log(tmp_path, spent(100, "developer", 1, "0.40") + spent(120, "verifier", 1, "0.10", "REJECT")
              + spent(140, "developer", 2, "0.20") + spent(160, "verifier", 2, "0.05", "PASS"))
    turn = {"type": "assistant", "message": {"model": "mystery-9", "usage": {"input_tokens": 10, "output_tokens": 5}}}
    sessions = [{"type": "system", "subtype": "init"},
                {"type": "result", "total_cost_usd": 1.25, "num_turns": 40},
                {"type": "system", "subtype": "init"}, turn]
    (tmp_path / ".tdd" / "conductor-108.log").write_text("".join(json.dumps(r) + "\n" for r in sessions))
    monkeypatch.chdir(tmp_path)

    lines = render(metrics, capsys).split("\n")

    assert [line for line in lines if line.startswith("Rework:")] == ["Rework: rejected=0.50 repairs=0.00 lost=0.00"]
