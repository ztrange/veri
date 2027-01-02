"""dispatch_live.occupants: the run worktree's occupancy check, through a fake lsof runner (#5027). It fails closed:
anything but a clean answer from lsof is None, never "no occupants"."""
import importlib
import os
import subprocess

import pytest


class _LsofTimedOut(subprocess.TimeoutExpired):
    """The timeout lsof's runner raises; a test double, so the fast tier starts no process."""


@pytest.fixture
def dispatch_live():
    return importlib.import_module("veri.dispatch_live")


def _lsof(returncode=0, stdout="", stderr="", raises=None):
    def run(argv, **kwargs):
        if raises is not None:
            raise raises
        return subprocess.CompletedProcess(argv, returncode, stdout, stderr)
    return run


@pytest.mark.parametrize("run", [
    _lsof(1, stderr="lsof: status error on /x: No such file or directory\n"),
    _lsof(2),
    _lsof(raises=_LsofTimedOut(["lsof"], 30)),
    _lsof(raises=FileNotFoundError("lsof")),
], ids=["exit-1-with-stderr", "exit-2", "timeout", "lsof-missing"])
def test_5027_occupants_is_none_when_lsof_gives_no_clean_answer(dispatch_live, tmp_path, run):
    assert dispatch_live.occupants(str(tmp_path), run=run) is None


@pytest.mark.parametrize("name, run", [
    ("", _lsof(0, stdout="p%d\ncpython3\n" % os.getpid())),
    ("", _lsof(1)),
    ("absent", _lsof(1, stderr="lsof: status error on absent: No such file or directory\n")),
], ids=["only-dispatchs-own-pid", "exit-1-silent", "no-worktree"])
def test_5027_occupants_is_empty_when_only_dispatch_itself_or_nothing_is_inside(dispatch_live, tmp_path, name, run):
    assert dispatch_live.occupants(str(tmp_path / name), run=run) == []


def test_issue_states_retries_a_connection_reset_page_and_returns_the_states_issue_5378(monkeypatch):
    dispatch = importlib.import_module("veri.dispatch")
    world = importlib.import_module("veri.dispatch_live").World()
    pages = [
        subprocess.CompletedProcess([], 1, "", 'Get "https://api.github.com/repos/o/r/issues?state=all&per_page=100'
                                              '&page=1": read tcp 192.168.1.2:50000->140.82.112.6:443: '
                                              'read: connection reset by peer\n'),
        subprocess.CompletedProcess([], 0, '[{"number": 7, "state": "open"}, {"number": 8, "state": "closed"}]', ""),
        subprocess.CompletedProcess([], 0, "[]", ""),
    ]
    monkeypatch.setenv("VERI_GH_DRIVER", "rest")
    monkeypatch.setenv("VERI_DISPATCH_RETRY_SLEEP", "0")
    monkeypatch.setattr(dispatch, "_reads", {})
    monkeypatch.setattr(dispatch.github, "gh_api", lambda path, stderr=None: pages.pop(0))

    try:
        states = world.issue_states(["7", "8"])
    except dispatch.watch_runs.QueueUnreadable as failure:
        states = str(failure)

    assert states == {"7": "OPEN", "8": "CLOSED"}


def test_last_activity_counts_a_fresh_test_run_log_past_a_stale_journal_issue_5384(monkeypatch, tmp_path):
    dispatch = importlib.import_module("veri.dispatch")
    world = importlib.import_module("veri.dispatch_live").World()
    journal = tmp_path / ".tdd" / "events.jsonl"
    leg_log = tmp_path / ".tdd" / "test-runs" / "20261208T100000-changed-4242.log"
    leg_log.parent.mkdir(parents=True)
    journal.write_text("{}\n")
    leg_log.write_text("collecting\n")
    stall = int(dispatch.tunables.get("VERI_DISPATCH_STALL"))
    fresh = 2_000_000_000
    os.utime(journal, (fresh - stall - 60, fresh - stall - 60))
    os.utime(leg_log, (fresh - 5, fresh - 5))
    monkeypatch.setattr(dispatch, "run_dir", lambda issue: str(tmp_path))

    assert world.last_activity("5384") == fresh - 5


def test_stalled_prints_no_stalled_line_for_a_stale_journal_beside_a_fresh_test_run_log_issue_5384(
        monkeypatch, tmp_path):
    from dispatch_world import FakeWorld
    dispatch = importlib.import_module("veri.dispatch")
    live = importlib.import_module("veri.dispatch_live").World()
    journal = tmp_path / ".tdd" / "events.jsonl"
    leg_log = tmp_path / ".tdd" / "test-runs" / "20261208T100000-changed-4242.log"
    leg_log.parent.mkdir(parents=True)
    journal.write_text("{}\n")
    leg_log.write_text("collecting\n")
    stall = int(dispatch.tunables.get("VERI_DISPATCH_STALL"))
    now = 2_000_000_000
    os.utime(journal, (now - stall - 60, now - stall - 60))
    os.utime(leg_log, (now - 5, now - 5))
    monkeypatch.setattr(dispatch, "run_dir", lambda issue: str(tmp_path))

    class JournalWorld(FakeWorld):
        def last_activity(self, issue):
            return live.last_activity(issue)

    world = JournalWorld({"live": ["5384"], "clock": now - stall}, {"live": ["5384"], "clock": now})

    code = dispatch.main(["--target", "1"], world=world)

    assert (code, "".join(world.said)) == (None, "")


def test_stalled_prints_stalled_for_a_stale_journal_beside_a_stale_test_run_log_issue_5384(
        monkeypatch, tmp_path):
    from dispatch_world import FakeWorld
    dispatch = importlib.import_module("veri.dispatch")
    live = importlib.import_module("veri.dispatch_live").World()
    journal = tmp_path / ".tdd" / "events.jsonl"
    leg_log = tmp_path / ".tdd" / "test-runs" / "20261208T100000-changed-4242.log"
    leg_log.parent.mkdir(parents=True)
    journal.write_text("{}\n")
    leg_log.write_text("collecting\n")
    stall = int(dispatch.tunables.get("VERI_DISPATCH_STALL"))
    now = 2_000_000_000
    os.utime(journal, (now - stall - 60, now - stall - 60))
    os.utime(leg_log, (now - stall - 5, now - stall - 5))
    monkeypatch.setattr(dispatch, "run_dir", lambda issue: str(tmp_path))

    class JournalWorld(FakeWorld):
        def last_activity(self, issue):
            return live.last_activity(issue)

    world = JournalWorld({"live": ["5384"], "clock": now - stall}, {"live": ["5384"], "clock": now})

    code = dispatch.main(["--target", "1"], world=world)

    assert (code, "".join(world.said)) == (0, "stalled 5384\n")



def test_5407_occupants_is_not_free_when_lsof_exits_1_naming_a_holder_that_is_not_the_vm(dispatch_live, tmp_path):
    assert dispatch_live.occupants(str(tmp_path), run=_lsof(1, stdout="p4242\ncnode\n")) == ["4242 node"]


def test_5407_occupants_is_empty_when_the_only_holder_is_the_virtualization_framework_vm(dispatch_live, tmp_path):
    vm = _lsof(1, stdout="p90286\nccom.apple.Virtualization.VirtualMachine\n")
    assert dispatch_live.occupants(str(tmp_path), run=vm) == []


def test_5407_occupants_is_empty_when_lsof_truncates_the_vm_holders_command_name(dispatch_live, tmp_path):
    vm = _lsof(1, stdout="p90286\nccom.apple.Virtualization.Virtua\n")
    assert dispatch_live.occupants(str(tmp_path), run=vm) == []


@pytest.mark.parametrize("command", ["com.apple.WebKit", "com.apple.Virtualization.VirtualMachine.helper"],
                         ids=["another-com-apple-process", "the-vm-name-with-a-suffix"])
def test_5407_occupants_is_not_free_when_the_holder_is_named_like_but_not_as_the_vm(dispatch_live, tmp_path, command):
    near = _lsof(1, stdout="p4242\nc%s\n" % command)
    assert dispatch_live.occupants(str(tmp_path), run=near) == ["4242 " + command]


def test_occupants_reads_an_empty_directory_as_free_when_lsof_only_warns_about_another_file_system_6835(
        dispatch_live, tmp_path):
    def run(argv, **kwargs):
        warning = "" if "-w" in argv else "lsof: WARNING: can't stat() fuse file system /mnt/user-data/uploads\n"
        return subprocess.CompletedProcess(argv, 1, "", warning)

    assert dispatch_live.occupants(str(tmp_path), run=run) == []
