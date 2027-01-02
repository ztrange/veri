"""In-process cases for veri/metrics.py: the planned and done step counts and the outcome line."""
import importlib
import json
import os

import pytest
from metrics_support import (
    ONE_STEP,
    conductor,
    no_records_on_origin,  # noqa: F401
    render,
    write_log,
)

from conftest import fake_pid_file_ps


@pytest.fixture
def metrics():
    return importlib.import_module("veri.metrics")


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
