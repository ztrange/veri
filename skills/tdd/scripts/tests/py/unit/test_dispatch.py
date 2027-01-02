"""In-process cases for veri/dispatch.py, the module dispatch.sh is a shim over."""
import importlib

import pytest
from dispatch_support import (
    _StopWaiting,
    every_issue_open,  # noqa: F401
    no_open_run_prs,  # noqa: F401
    no_release_of_ready_parks,  # noqa: F401
    no_unfaked_process_listing,  # noqa: F401
    target_repo_o_r,  # noqa: F401
)

from dispatch_world import FakeWorld


@pytest.fixture
def dispatch():
    return importlib.import_module("veri.dispatch")


def test_main_with_fewer_live_conductors_than_target_launches_the_first_queued_issue_silently_and_keeps_waiting(dispatch):
    world = FakeWorld({"live": ["5"], "queue": ["12", "15"]})

    code = dispatch.main(["--target", "2"], world=world)

    assert (world.launched, world.waits, code, "".join(world.said)) == (["12"], 1, None, "")


def test_main_without_a_queued_merges_fake_fails_naming_the_unfaked_call_issue_3435(
        monkeypatch, tmp_path, dispatch):
    (tmp_path / ".tdd").mkdir()
    monkeypatch.setattr(dispatch.layout, "main_tree", lambda **_: str(tmp_path))
    monkeypatch.setattr(dispatch, "live_conductors", lambda: [], raising=False)
    monkeypatch.setattr(dispatch, "solvable_issues", lambda: [], raising=False)
    monkeypatch.setattr(dispatch, "launch", lambda issue: None, raising=False)
    monkeypatch.setattr(dispatch, "wait", lambda: (_ for _ in ()).throw(_StopWaiting), raising=False)

    with pytest.raises(AssertionError, match="unfaked queued_merges call"):
        dispatch.main(["--target", "1"])


def test_main_with_a_queued_merges_fake_runs_under_the_guard_and_reaches_the_faked_wait_issue_3435(
        monkeypatch, tmp_path, dispatch):
    (tmp_path / ".tdd").mkdir()
    waits = []

    def wait():
        waits.append(1)
        raise _StopWaiting

    monkeypatch.setattr(dispatch.layout, "main_tree", lambda **_: str(tmp_path))
    monkeypatch.setattr(dispatch, "live_conductors", lambda: ["5"], raising=False)
    monkeypatch.setattr(dispatch, "queued_merges", lambda: [], raising=False)
    monkeypatch.setattr(dispatch, "solvable_issues", lambda: [], raising=False)
    monkeypatch.setattr(dispatch, "launch", lambda issue: None, raising=False)
    monkeypatch.setattr(dispatch, "wait", wait, raising=False)

    with pytest.raises(_StopWaiting):
        dispatch.main(["--target", "1"])

    assert waits == [1]


def test_launch_runs_run_conductor_through_detach_leaf_appending_its_output_to_the_conductor_log_with_stdin_from_dev_null(
        monkeypatch, tmp_path, dispatch):
    import os
    import subprocess
    scripts = os.path.dirname(os.path.dirname(os.path.abspath(dispatch.__file__)))
    (tmp_path / ".tdd").mkdir()
    log = tmp_path / ".tdd" / "conductor-12.log"
    log.write_bytes(b"earlier\n")
    calls = []

    def popen(argv, stdin=None, stdout=None, stderr=None, **kw):
        calls.append((list(argv), stdin, stdout is stderr))
        stdout.write(b"conductor output\n")
        stdout.flush()

    monkeypatch.setattr(dispatch.layout, "main_tree", lambda **_: str(tmp_path))
    monkeypatch.setattr(dispatch.subprocess, "Popen", popen)

    dispatch.launch("12")

    assert (calls[:1], log.read_bytes()) == (
        [([os.path.join(scripts, "detach-leaf.sh"), os.path.join(scripts, "run-conductor.sh"), "12"],
          subprocess.DEVNULL, True)],
        b"earlier\nconductor output\n")


def test_launch_also_starts_restart_conductor_through_detach_leaf_appending_to_restart_log_with_stdin_from_dev_null_issue_3344(
        monkeypatch, tmp_path, dispatch):
    import os
    import subprocess
    scripts = os.path.dirname(os.path.dirname(os.path.abspath(dispatch.__file__)))
    (tmp_path / ".tdd").mkdir()
    log = tmp_path / ".tdd" / "restart-12.log"
    log.write_bytes(b"earlier\n")
    calls = []

    def popen(argv, stdin=None, stdout=None, stderr=None, **kw):
        calls.append((list(argv), stdin, stdout, stderr))
        if stdout is not None and getattr(stdout, "name", None) == str(log):
            stdout.write(b"watcher output\n")
            stdout.flush()

    monkeypatch.setattr(dispatch.layout, "main_tree", lambda **_: str(tmp_path))
    monkeypatch.setattr(dispatch.subprocess, "Popen", popen)

    dispatch.launch("12")

    want = [os.path.join(scripts, "detach-leaf.sh"), os.path.join(scripts, "restart-conductor.sh"), "12"]
    restarts = [c for c in calls if c[0] == want]
    assert ([(c[1], c[2] is c[3]) for c in restarts], log.read_bytes()) == (
        [(subprocess.DEVNULL, True)], b"earlier\nwatcher output\n")


def test_launch_raises_and_starts_no_restart_conductor_when_the_run_conductor_launch_fails_issue_3344(
        monkeypatch, tmp_path, dispatch):
    (tmp_path / ".tdd").mkdir()
    scripts_called = []

    def popen(argv, **kw):
        scripts_called.append(argv[1].rsplit("/", 1)[-1])
        raise OSError("exec failed")

    monkeypatch.setattr(dispatch.layout, "main_tree", lambda **_: str(tmp_path))
    monkeypatch.setattr(dispatch.subprocess, "Popen", popen)

    with pytest.raises(OSError):
        dispatch.launch("12")

    assert scripts_called == ["run-conductor.sh"]


def test_main_with_target_or_more_live_conductors_launches_nothing_and_signals_no_process_while_it_keeps_waiting(
        monkeypatch, capsys, dispatch, tmp_path):
    import os
    launches = []
    waits = []
    signals = []
    monkeypatch.setattr(dispatch.layout, "main_tree", lambda **_: str(tmp_path))  # the queueing rule's state file (#4455)

    def wait():
        waits.append(1)
        raise _StopWaiting

    monkeypatch.setattr(dispatch, "live_conductors", lambda: ["5", "7"], raising=False)
    monkeypatch.setattr(dispatch, "queued_merges", lambda: [], raising=False)
    monkeypatch.setattr(dispatch, "solvable_issues", lambda: ["12", "15"], raising=False)
    monkeypatch.setattr(dispatch, "launch", launches.append, raising=False)
    monkeypatch.setattr(dispatch, "wait", wait, raising=False)
    monkeypatch.setattr(os, "kill", lambda pid, sig: signals.append((pid, sig)))

    try:
        code = dispatch.main(["--target", "2"])
    except _StopWaiting:
        code = None

    assert (launches, signals, waits, code, capsys.readouterr().out) == ([], [], [1], None, "")


def test_main_launches_the_next_issue_only_once_the_previous_launch_has_its_ledger_under_the_main_working_tree(dispatch):
    world = FakeWorld({"live": ["5"], "queue": ["12", "15", "18", "19"], "no_ledger": ["12"]},
                      {"live": ["5"], "queue": ["15", "18", "19"], "no_ledger": ["12"]},
                      {"live": ["5"], "queue": ["15", "18", "19"]})

    dispatch.main(["--target", "3"], world=world)

    assert world.launched_at_wait == [["12"], ["12"], ["12", "15"]]


def test_main_appends_one_launched_line_with_the_local_iso_time_to_dispatch_log_under_the_main_working_tree_per_launch(
        monkeypatch, tmp_path, dispatch):
    (tmp_path / ".tdd").mkdir()
    waits = []
    launched = []

    def wait():
        waits.append(1)
        if len(waits) == 2:
            raise _StopWaiting

    monkeypatch.setattr(dispatch.layout, "main_tree", lambda **_: str(tmp_path))
    monkeypatch.setattr(dispatch, "now", lambda: "2026-11-07T10:30:00", raising=False)
    monkeypatch.setattr(dispatch, "live_conductors", lambda: [], raising=False)
    monkeypatch.setattr(dispatch, "queued_merges", lambda: [], raising=False)
    monkeypatch.setattr(dispatch, "solvable_issues", lambda: [i for i in ["12", "15"] if i not in launched], raising=False)
    monkeypatch.setattr(dispatch, "launch", lambda issue: launched.append(issue) or (tmp_path / ".tdd" / "wt" / issue / ".tdd").mkdir(parents=True)
                        or (tmp_path / ".tdd" / "wt" / issue / ".tdd" / f"issue-{issue}.md").write_text("x"),
                        raising=False)
    monkeypatch.setattr(dispatch, "wait", wait, raising=False)

    with pytest.raises(_StopWaiting):
        dispatch.main(["--target", "2"])

    assert (tmp_path / ".tdd" / "dispatch.log").read_text() == (
        "launched 12 2026-11-07T10:30:00\nlaunched 15 2026-11-07T10:30:00\n")


def test_main_prints_queue_empty_and_exits_3_when_solvable_issues_exits_3_and_no_conductor_is_live(
        monkeypatch, capsys, tmp_path, dispatch):
    (tmp_path / ".tdd").mkdir()
    launches = []

    def solvable():
        raise dispatch.watch_runs.QueueUnreadable("")

    def wait():
        raise _StopWaiting

    monkeypatch.setattr(dispatch.layout, "main_tree", lambda **_: str(tmp_path))
    monkeypatch.setattr(dispatch, "live_conductors", lambda: [], raising=False)
    monkeypatch.setattr(dispatch, "queued_merges", lambda: [], raising=False)
    monkeypatch.setattr(dispatch, "solvable_issues", solvable, raising=False)
    monkeypatch.setattr(dispatch, "launch", launches.append, raising=False)
    monkeypatch.setattr(dispatch, "wait", wait, raising=False)

    try:
        code = dispatch.main(["--target", "1"])
    except _StopWaiting:
        code = None

    assert (code, capsys.readouterr().out, launches) == (3, "queue-empty\n", [])


def test_main_prints_nothing_and_keeps_waiting_when_solvable_issues_exits_3_while_a_conductor_is_live(
        monkeypatch, capsys, tmp_path, dispatch):
    (tmp_path / ".tdd").mkdir()
    launches = []

    def solvable():
        raise dispatch.watch_runs.QueueUnreadable("")

    waits = []

    def wait():
        waits.append(1)
        raise _StopWaiting

    monkeypatch.setattr(dispatch.layout, "main_tree", lambda **_: str(tmp_path))
    monkeypatch.setattr(dispatch, "live_conductors", lambda: ["5"], raising=False)
    monkeypatch.setattr(dispatch, "queued_merges", lambda: [], raising=False)
    monkeypatch.setattr(dispatch, "solvable_issues", solvable, raising=False)
    monkeypatch.setattr(dispatch, "launch", launches.append, raising=False)
    monkeypatch.setattr(dispatch, "wait", wait, raising=False)

    try:
        code = dispatch.main(["--target", "2"])
    except _StopWaiting:
        code = None

    assert (code, capsys.readouterr().out, launches, waits) == (None, "", [], [1])


def test_4605_launched_runs_reads_the_issues_of_dispatch_log_skipping_a_blank_and_a_malformed_line(dispatch, monkeypatch, tmp_path):
    (tmp_path / ".tdd").mkdir()
    (tmp_path / ".tdd" / "dispatch.log").write_text(
        "launched 7 2026-11-21T21:29:06\n\nlaunched\ngarbage 8 x\nlaunched x9 2026-11-21T21:30:00\nlaunched 12 2026-11-21T21:58:07\n")
    monkeypatch.setattr(dispatch.layout, "main_tree", lambda **_: str(tmp_path))

    assert dispatch.World().launched_runs() == ["7", "12"]


def test_4605_launched_runs_is_empty_when_dispatch_log_is_absent(dispatch, monkeypatch, tmp_path):
    monkeypatch.setattr(dispatch.layout, "main_tree", lambda **_: str(tmp_path))

    assert dispatch.World().launched_runs() == []


def test_4605_launched_runs_is_empty_when_no_main_working_tree_can_be_named_even_beside_a_relative_dispatch_log(dispatch, monkeypatch, tmp_path):
    (tmp_path / ".tdd").mkdir()
    (tmp_path / ".tdd" / "dispatch.log").write_text("launched 7 2026-11-21T21:29:06\n")
    monkeypatch.chdir(tmp_path)
    monkeypatch.setattr(dispatch.layout, "main_tree", lambda **_: "")

    assert dispatch.World().launched_runs() == []


def test_4605_launched_runs_is_empty_when_dispatch_log_is_not_utf_8(dispatch, monkeypatch, tmp_path):
    (tmp_path / ".tdd").mkdir()
    (tmp_path / ".tdd" / "dispatch.log").write_bytes(b"launched 7 \xff\xfe\n")
    monkeypatch.setattr(dispatch.layout, "main_tree", lambda **_: str(tmp_path))

    assert dispatch.World().launched_runs() == []


def test_run_worktrees_leaves_out_a_regular_file_issue_4658(monkeypatch, tmp_path):
    dispatch_live = importlib.import_module("veri.dispatch_live")
    (tmp_path / ".tdd" / "wt" / "4001").mkdir(parents=True)
    (tmp_path / ".tdd" / "wt" / "note.txt").write_text("stray\n")
    monkeypatch.setattr(dispatch_live.layout, "main_tree", lambda **_: str(tmp_path))

    assert dispatch_live.World().run_worktrees() == ["4001"]


def test_run_worktrees_leaves_out_a_directory_whose_name_is_not_an_issue_number_issue_5246(monkeypatch, tmp_path):
    dispatch_live = importlib.import_module("veri.dispatch_live")
    (tmp_path / ".tdd" / "wt" / "4001").mkdir(parents=True)
    (tmp_path / ".tdd" / "wt" / "rv5239").mkdir(parents=True)
    monkeypatch.setattr(dispatch_live.layout, "main_tree", lambda **_: str(tmp_path))

    assert dispatch_live.World().run_worktrees() == ["4001"]
