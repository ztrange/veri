"""In-process cases for veri/metrics.py: the lane, GitHub calls, bail, switch, health, flake and skip lines of the report."""
import importlib
import json

import pytest
from metrics_support import (
    ONE_STEP,
    no_records_on_origin,  # noqa: F401
    render,
    write_log,
)


@pytest.fixture
def metrics():
    return importlib.import_module("veri.metrics")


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
