"""veri/metrics_fold.py called directly: a run's journal read into a `Fold`."""
import importlib
import json

import pytest
from test_metrics_page import build_rich_root


@pytest.fixture
def metrics_fold():
    return importlib.import_module("veri.metrics_fold")


def journal(tmp_path, *marks):
    path = tmp_path / "events.jsonl"
    path.write_text("".join(json.dumps(mark) + "\n" for mark in marks))
    return str(path)


def test_fold_reads_the_journal_the_ledger_and_the_transcripts_into_a_fold(tmp_path, monkeypatch, metrics_fold):
    transcripts = build_rich_root(tmp_path)
    monkeypatch.chdir(tmp_path)
    monkeypatch.setenv("VERI_SESSION_TRANSCRIPTS", str(transcripts))

    folded = metrics_fold.fold(metrics_fold.Journal("108", ".tdd/events.jsonl", ".tdd/issue-108.md"))

    assert isinstance(folded, metrics_fold.Fold)
    assert (folded.issue, folded.cause, folded.steps_done, folded.planned) == ("108", "done", 4, 4)
    assert (folded.phases["red"]["attempts"], folded.pinned) == (7, "refactor,green")
    assert [(label, turns, cache) for label, turns, cache, _ in folded.operator_sessions] == [("Dev", 2, 250000)]


def test_fold_of_a_journal_alone_has_ended_only_when_a_mark_ends_it_and_knows_no_ledger(tmp_path, metrics_fold):
    path = journal(tmp_path, {"ts": 10, "event": "step-start", "step": "one"})

    folded = metrics_fold.fold(metrics_fold.Journal("7", path, None, run=None))

    assert (folded.ended, folded.cause, folded.ending, folded.issue_wall) == (None, None, None, None)
    assert (folded.planned, folded.steps_done, folded.pinned, folded.sessions) == (None, None, "", [])
    assert folded.conductor_by_phase is None


def test_fold_reads_a_standing_cut_as_done_only_when_asked_to(tmp_path, metrics_fold):
    path = journal(tmp_path, {"ts": 10, "event": "metrics-cut"})
    (tmp_path / "run" / ".tdd").mkdir(parents=True)
    (tmp_path / "run" / ".tdd" / "events.jsonl").write_text("")

    kept = metrics_fold.fold(metrics_fold.Journal("7", path, None, run=str(tmp_path / "run")))
    cut = metrics_fold.fold(metrics_fold.Journal("7", path, None, run=str(tmp_path / "run")), cut=True)

    assert kept.ending is None
    assert (cut.ended, cut.cause) == (True, "done")


def test_pin_roots_of_a_directory_that_is_no_worktree_is_that_directory_alone(tmp_path, metrics_fold):
    assert metrics_fold.pin_roots(str(tmp_path)) == (str(tmp_path),)


def test_session_spend_prices_the_first_transcript_opened_by_the_command_and_is_none_without_one(tmp_path,
                                                                                                 metrics_fold):
    usage = {"input_tokens": 1000000, "cache_read_input_tokens": 500, "cache_creation_input_tokens": 0,
             "output_tokens": 0}
    rows = [{"type": "user", "message": {"role": "user", "content": "/vdev 3154"}},
            {"type": "assistant", "timestamp": "2026-11-07T12:00:00.000Z",
             "message": {"id": "msg_1", "model": "claude-opus-5-5", "usage": usage}}]
    message = {**rows[1]["message"], "usage": {**usage, "cache_read_input_tokens": 900}}
    later = [rows[0], {**rows[1], "message": message}]
    for name, transcript in (("xyz", later), ("abc", rows)):
        (tmp_path / f"{name}.jsonl").write_text("".join(json.dumps(row) + "\n" for row in transcript))

    assert metrics_fold.session_spend(str(tmp_path), "/vdev", None) == (1, 500, pytest.approx(4.0001))
    assert metrics_fold.session_spend(str(tmp_path), "/vplan", None) is None


def test_conductor_turns_fall_under_the_innermost_window_holding_them_else_between_or_untimed(metrics_fold):
    marks = [{"ts": 0, "event": "stage-start", "stage": "baseline"},
             {"ts": 10, "event": "launch", "name": "develop-red-2"},
             {"ts": 20, "event": "exit", "name": "develop-red-2"},
             {"ts": 30, "event": "stage-end", "stage": "baseline"}]

    assert metrics_fold.leaf_and_stage_windows(marks) == [(10, 20, "develop-red"), (0, 30, "baseline")]
    by_phase = metrics_fold.conductor_by_phase(marks, [(15, 1, 0.5), (25, 2, None), (40, 3, 0.25), (None, 4, 1.0)])

    assert by_phase == {"develop-red": {"turns": 1, "output_tokens": 1, "cost_usd": 0.5},
                        "baseline": {"turns": 1, "output_tokens": 2, "cost_usd": None},
                        "between": {"turns": 1, "output_tokens": 3, "cost_usd": 0.25},
                        "untimed": {"turns": 1, "output_tokens": 4, "cost_usd": 1.0}}


def test_refactor_totals_are_a_row_per_step_then_the_issue_and_nothing_without_a_pass_or_mark(metrics_fold):
    passes = [{"step": "one", "mark": {"transforms": "0", "stopped": "candidates-done"}}]

    assert metrics_fold.refactor_totals([], None, False) == []
    assert metrics_fold.refactor_totals(passes, {"transforms": "2", "stopped": "budget-spent"}, True) == [
        ("one", 1, 0, 1, [("candidates-done", 1)]),
        ("issue", 2, 2, 1, [("budget-spent", 1), ("candidates-done", 1)])]


def test_a_revise_green_leaf_counts_the_first_green_verdict_of_its_step_after_it(metrics_fold):
    marks = [{"event": "launch", "name": "revise-green-1", "step": "one", "phase": "green"},
             {"event": "verdict", "phase": "green", "step": "one", "verdict": "REJECT"},
             {"event": "verdict", "phase": "green", "step": "one", "verdict": "PASS"}]

    assert metrics_fold.journal_fields(marks, {})["revise_green"] == {
        "not recorded": {"leaves": 1, "PASS": 0, "REJECT": 1}}


def test_fold_takes_a_journal_and_reads_its_issue_path_and_ledger(tmp_path, monkeypatch, metrics_fold):
    transcripts = build_rich_root(tmp_path)
    monkeypatch.chdir(tmp_path)
    monkeypatch.setenv("VERI_SESSION_TRANSCRIPTS", str(transcripts))

    folded = metrics_fold.fold(metrics_fold.Journal("108", ".tdd/events.jsonl", ".tdd/issue-108.md"))

    assert (folded.issue, folded.cause, folded.steps_done, folded.planned) == ("108", "done", 4, 4)
    assert (folded.phases["red"]["attempts"], folded.pinned) == (7, "refactor,green")


def test_a_journal_reads_the_run_beside_its_path_unless_its_run_says_otherwise(tmp_path, metrics_fold):
    (tmp_path / ".tdd").mkdir()
    path = journal(tmp_path / ".tdd", {"ts": 10, "event": "step-start", "step": "one"})

    beside = metrics_fold.fold(metrics_fold.Journal("7", path, None))
    alone = metrics_fold.fold(metrics_fold.Journal("7", path, None, run=None))

    assert metrics_fold.Journal("7", path, None).run is metrics_fold.BESIDE
    assert (beside.ended, alone.ended) == (True, None)


def test_fold_of_a_journal_object_reads_a_standing_cut_as_done_only_when_asked_to(tmp_path, metrics_fold):
    (tmp_path / "run" / ".tdd").mkdir(parents=True)
    (tmp_path / "run" / ".tdd" / "events.jsonl").write_text("")
    read = metrics_fold.Journal("7", journal(tmp_path, {"ts": 10, "event": "metrics-cut"}), None,
                                run=str(tmp_path / "run"))

    kept = metrics_fold.fold(read)
    cut = metrics_fold.fold(read, cut=True)

    assert kept.ending is None
    assert (cut.ended, cut.cause) == (True, "done")
