"""In-process cases for veri/dispatch.py: each line is in a block-buffered redirected stdout in time."""
import importlib
import sys

import pytest
from dispatch_support import (
    _overlap_case,
    _StopWaiting,
    every_issue_open,  # noqa: F401
    no_open_run_prs,  # noqa: F401
    no_release_of_ready_parks,  # noqa: F401
    no_unfaked_process_listing,  # noqa: F401
    target_repo_o_r,  # noqa: F401
)


@pytest.fixture
def dispatch():
    return importlib.import_module("veri.dispatch")


def test_main_has_the_skip_line_in_a_block_buffered_redirected_stdout_file_when_its_next_wait_begins_issue_3613(
        monkeypatch, tmp_path, dispatch):
    _overlap_case(
        monkeypatch, tmp_path, dispatch, lambda: ["12"],
        {"12": ["skills/tdd/scripts/veri/dispatch.py"]},
        lambda: {"https://github.com/o/r/pull/90": ["skills/tdd/scripts/veri/dispatch.py"]},
        notified=["queue-blocked https://github.com/o/r/pull/90"])
    monkeypatch.setattr(dispatch.github, "gh_issue_view", lambda issue, field: "Other work.\n")
    out = tmp_path / "dispatch.out"
    seen_at_wait = []

    def wait():
        seen_at_wait.append(out.read_text())
        raise _StopWaiting

    monkeypatch.setattr(dispatch, "wait", wait, raising=False)
    with open(out, "w", buffering=8192) as redirected:
        monkeypatch.setattr(sys, "stdout", redirected)
        with pytest.raises(_StopWaiting):
            dispatch.main(["--target", "1"])

    assert seen_at_wait == ["skip 12 skills/tdd/scripts/veri/dispatch.py https://github.com/o/r/pull/90\n"]


def test_main_has_the_merge_failed_line_in_a_block_buffered_redirected_stdout_file_when_main_returns_issue_3613(
        monkeypatch, tmp_path, dispatch):
    (tmp_path / ".tdd").mkdir()
    url = "https://github.com/o/r/pull/9"
    listings = [[url], []]
    out = tmp_path / "dispatch.out"

    def wait():
        pass

    monkeypatch.setattr(dispatch.layout, "main_tree", lambda **_: str(tmp_path))
    monkeypatch.setattr(dispatch, "live_conductors", lambda: ["5"], raising=False)
    monkeypatch.setattr(dispatch, "queued_merges",
                        lambda: listings.pop(0) if len(listings) > 1 else listings[0], raising=False)
    monkeypatch.setattr(dispatch, "pr_state", lambda pr_url: "CLOSED", raising=False)
    monkeypatch.setattr(dispatch, "solvable_issues", lambda: ["12"], raising=False)
    monkeypatch.setattr(dispatch, "launch", lambda issue: None, raising=False)
    monkeypatch.setattr(dispatch, "wait", wait, raising=False)
    with open(out, "w", buffering=8192) as redirected:
        monkeypatch.setattr(sys, "stdout", redirected)
        code = dispatch.main(["--target", "1"])
        in_file_on_return = out.read_text()

    assert (code, in_file_on_return) == (0, f"merge-failed {url}\n")


def test_main_has_the_exit_line_in_a_block_buffered_redirected_stdout_file_when_main_returns_issue_3613(
        monkeypatch, tmp_path, dispatch):
    (tmp_path / ".tdd" / "wt" / "7").mkdir(parents=True)
    lives = [["7"], []]
    out = tmp_path / "dispatch.out"

    def wait():
        pass

    monkeypatch.setattr(dispatch.layout, "main_tree", lambda **_: str(tmp_path))
    monkeypatch.setattr(dispatch, "live_conductors", lambda: lives.pop(0) if len(lives) > 1 else lives[0], raising=False)
    monkeypatch.setattr(dispatch, "queued_merges", lambda: [], raising=False)
    monkeypatch.setattr(dispatch, "solvable_issues", lambda: ["12"], raising=False)
    monkeypatch.setattr(dispatch, "launch", lambda issue: None, raising=False)
    monkeypatch.setattr(dispatch, "last_comment",
                        lambda issue: "### ✅ Done — https://github.com/o/r/pull/9\n\nbody", raising=False)
    monkeypatch.setattr(dispatch, "wait", wait, raising=False)
    with open(out, "w", buffering=8192) as redirected:
        monkeypatch.setattr(sys, "stdout", redirected)
        code = dispatch.main(["--target", "1"])
        in_file_on_return = out.read_text()

    assert (code, in_file_on_return) == (0, "done 7 https://github.com/o/r/pull/9\n")


def test_main_has_the_stalled_line_in_a_block_buffered_redirected_stdout_file_when_main_returns_issue_3613(
        monkeypatch, tmp_path, dispatch):
    import os
    events = tmp_path / ".tdd" / "wt" / "7" / ".tdd" / "events.jsonl"
    events.parent.mkdir(parents=True)
    events.write_text('{"event": "leaf-start"}\n')
    os.utime(events, (1000, 1000))
    ticks = [1000, 1003]
    out = tmp_path / "dispatch.out"

    def wait():
        pass

    monkeypatch.setenv("VERI_DISPATCH_STALL", "2")
    monkeypatch.setattr(dispatch.layout, "main_tree", lambda **_: str(tmp_path))
    monkeypatch.setattr(dispatch, "clock", lambda: ticks.pop(0) if len(ticks) > 1 else ticks[0], raising=False)
    monkeypatch.setattr(dispatch, "live_conductors", lambda: ["7"], raising=False)
    monkeypatch.setattr(dispatch, "queued_merges", lambda: [], raising=False)
    monkeypatch.setattr(dispatch, "solvable_issues", lambda: ["12"], raising=False)
    monkeypatch.setattr(dispatch, "launch", lambda issue: None, raising=False)
    monkeypatch.setattr(dispatch, "wait", wait, raising=False)
    with open(out, "w", buffering=8192) as redirected:
        monkeypatch.setattr(sys, "stdout", redirected)
        code = dispatch.main(["--target", "1"])
        in_file_on_return = out.read_text()

    assert (code, in_file_on_return) == (0, "stalled 7\n")


def test_main_has_the_queue_empty_line_in_a_block_buffered_redirected_stdout_file_when_main_returns_issue_3613(
        monkeypatch, tmp_path, dispatch):
    (tmp_path / ".tdd").mkdir()
    out = tmp_path / "dispatch.out"

    def solvable():
        raise dispatch.watch_runs.QueueUnreadable("")

    def wait():
        pass

    monkeypatch.setattr(dispatch.layout, "main_tree", lambda **_: str(tmp_path))
    monkeypatch.setattr(dispatch, "live_conductors", lambda: [], raising=False)
    monkeypatch.setattr(dispatch, "queued_merges", lambda: [], raising=False)
    monkeypatch.setattr(dispatch, "solvable_issues", solvable, raising=False)
    monkeypatch.setattr(dispatch, "launch", lambda issue: None, raising=False)
    monkeypatch.setattr(dispatch, "wait", wait, raising=False)
    with open(out, "w", buffering=8192) as redirected:
        monkeypatch.setattr(sys, "stdout", redirected)
        code = dispatch.main(["--target", "1"])
        in_file_on_return = out.read_text()

    assert (code, in_file_on_return) == (3, "queue-empty\n")
