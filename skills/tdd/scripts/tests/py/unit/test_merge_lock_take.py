"""take's wait loop in veri/merge_lock.py, with a release --force landing at each point of it."""
import fcntl
import os
import shutil
import signal
import socket
import threading
from types import SimpleNamespace

import pytest
from veri import merge_lock

PS = "ps -o lstart="
HOST = "lanehost"


@pytest.fixture(autouse=True)
def _host_name(monkeypatch):
    monkeypatch.setattr(socket, "gethostname", lambda: HOST)


def _take_via_main(root, monkeypatch, fake_processes, pid, sleep, poll="0"):
    """`merge_lock.main(["take", "--pid", pid])` in a repository whose git dir is <root>/.git, ps reporting "t"."""
    fake_processes.answers({PS: (0, "t\n", ""), "git rev-parse": (0, f"{root}/.git\n", "")})
    monkeypatch.chdir(root)
    monkeypatch.setenv("VERI_MERGE_LOCK_POLL", poll)
    monkeypatch.setattr(merge_lock.time, "sleep", sleep)
    return merge_lock.main(["take", "--pid", str(pid)])


def test_2361_take_waiting_on_a_held_lock_exits_0_holding_it_wherever_release_force_lands_in_its_wait_loop(
        tmp_path, monkeypatch, fake_processes):
    me = str(os.getpid())
    outcomes = {}
    for point in ("before the read", "holder removed, directory still there", "during the sleep"):
        root = tmp_path / point.replace(", ", "-").replace(" ", "-")
        lock = root / ".tdd" / "merge.lock"
        lock.mkdir(parents=True)
        (lock / "holder").write_text(f"{me} h t\n")
        state = {"landed": False, "sleeps": 0}
        real_isdir = os.path.isdir

        def isdir(path, point=point, lock=lock, state=state, real_isdir=real_isdir):
            found = real_isdir(path)
            if found and str(path) == str(lock) and not state["landed"]:
                if point == "before the read":
                    state["landed"] = True
                    shutil.rmtree(lock)
                elif point.startswith("holder removed"):
                    state["landed"] = True
                    os.unlink(lock / "holder")
            return found

        def sleep(_seconds, point=point, lock=lock, state=state):
            state["sleeps"] += 1
            assert state["sleeps"] < 5
            if point == "during the sleep" and not state["landed"]:
                state["landed"] = True
            if state["landed"] and lock.is_dir():
                shutil.rmtree(lock)

        monkeypatch.setattr(merge_lock.os.path, "isdir", isdir)
        code = _take_via_main(root, monkeypatch, fake_processes, me, sleep)
        outcomes[point] = (code, (lock / "holder").read_text().split()[0] if (lock / "holder").is_file() else None)
    assert outcomes == {point: (0, me) for point in outcomes}


def test_3027_take_with_no_lock_dir_and_a_failing_rename_polls_once_before_its_next_pass(
        tmp_path, monkeypatch, fake_processes):
    events = []

    def rename(src, dst):
        events.append("pass")
        if len(events) > 6:
            raise RuntimeError("spinning")
        raise OSError("staged dir gone")

    monkeypatch.setattr(merge_lock.os, "rename", rename)
    try:
        _take_via_main(tmp_path, monkeypatch, fake_processes, os.getpid(), lambda _s: events.append("poll"))
    except RuntimeError:
        pass
    assert events[:3] == ["pass", "poll", "pass"]


def test_3027_take_with_no_lock_dir_and_its_staged_dir_gone_exits_2_with_a_line_on_stderr(
        tmp_path, monkeypatch, capsys, fake_processes):
    polls = []

    def rename(src, dst):
        shutil.rmtree(src, ignore_errors=True)
        raise FileNotFoundError(src)

    def poll(_seconds):
        polls.append(1)
        if len(polls) > 5:
            raise RuntimeError("still trying")

    monkeypatch.setattr(merge_lock.os, "rename", rename)
    try:
        code = _take_via_main(tmp_path, monkeypatch, fake_processes, os.getpid(), poll)
    except RuntimeError:
        code = "retried"
    assert (code, bool(capsys.readouterr().err.strip())) == (2, True)


def test_3027_take_waiting_on_a_live_holder_exits_2_naming_its_own_dead_pid_on_stderr(
        tmp_path, monkeypatch, capsys, fake_processes):
    me = os.getpid()
    dead = 4242424
    monkeypatch.setattr(merge_lock, "_alive", lambda pid: pid == me)
    polls = []

    def poll(_seconds):
        polls.append(1)
        if len(polls) > 5:
            raise RuntimeError("still waiting")

    lock = tmp_path / ".tdd" / "merge.lock"
    lock.mkdir(parents=True)
    (lock / "holder").write_text(f"{me} h t\n")
    try:
        code = _take_via_main(tmp_path, monkeypatch, fake_processes, dead, poll)
    except RuntimeError:
        code = "retried"
    assert (code, str(dead) in capsys.readouterr().err) == (2, True)


def test_3027_take_whose_own_pid_dies_after_three_polls_of_a_live_holder_exits_2_leaving_the_lock(
        tmp_path, monkeypatch, capsys, fake_processes):
    me = os.getpid()
    mine = 4242424
    checks = []

    def alive(pid):
        if pid != mine:
            return True
        checks.append(1)
        return len(checks) <= 3

    polls = []

    def poll(_seconds):
        polls.append(1)
        if len(polls) > 10:
            raise RuntimeError("still waiting")

    monkeypatch.setattr(merge_lock, "_alive", alive)
    lock = tmp_path / ".tdd" / "merge.lock"
    lock.mkdir(parents=True)
    (lock / "holder").write_text(f"{me} h t\n")
    try:
        code = _take_via_main(tmp_path, monkeypatch, fake_processes, mine, poll)
    except RuntimeError:
        code = "retried"
    assert (code, str(mine) in capsys.readouterr().err, (lock / "holder").read_text()) == (2, True, f"{me} h t\n")


def test_the_poll_wait_reads_an_empty_veri_merge_lock_poll_as_empty_and_fails_not_as_the_default_30(
        tmp_path, monkeypatch, fake_processes):
    lock = tmp_path / ".tdd" / "merge.lock"
    lock.mkdir(parents=True)
    (lock / "holder").write_text(f"{os.getpid()} h t\n")

    with pytest.raises(ValueError):
        _take_via_main(tmp_path, monkeypatch, fake_processes, os.getpid(),
                       lambda seconds: pytest.fail("slept %r" % seconds), poll="")


class _StillPolling(Exception):
    pass


def test_3995_take_on_a_lock_held_past_veri_merge_lock_wait_exits_2_naming_the_holder_and_the_limit_with_the_lock_in_place(
        tmp_path, monkeypatch, capsys, fake_processes):
    me = os.getpid()
    monkeypatch.setenv("VERI_MERGE_LOCK_WAIT", "100")
    now = [1000.0]
    polls = []

    def sleep(_seconds):
        polls.append(1)
        if len(polls) > 20:
            raise _StillPolling
        now[0] += 30

    monkeypatch.setattr(merge_lock, "_clock", lambda: now[0])
    lock = tmp_path / ".tdd" / "merge.lock"
    lock.mkdir(parents=True)
    (lock / "holder").write_text(f"{me} h t\n")
    try:
        code = _take_via_main(tmp_path, monkeypatch, fake_processes, me, sleep)
    except _StillPolling:
        code = "still polling"
    err = capsys.readouterr().err
    assert (code, len(err.splitlines()), f"{me} h t" in err, "100" in err, (lock / "holder").read_text(),
            sorted(p.name for p in lock.parent.glob(".merge.lock.*"))) == (2, 1, True, True, f"{me} h t\n", [])


def test_3995_take_with_veri_merge_lock_wait_0_gives_up_at_the_first_poll_that_finds_the_lock_held(
        tmp_path, monkeypatch, capsys, fake_processes):
    me = os.getpid()
    monkeypatch.setenv("VERI_MERGE_LOCK_WAIT", "0")
    monkeypatch.setattr(merge_lock, "_clock", lambda: 1000.0)
    polls = []

    def sleep(_seconds):
        polls.append(1)
        if len(polls) > 3:
            raise _StillPolling

    lock = tmp_path / ".tdd" / "merge.lock"
    lock.mkdir(parents=True)
    (lock / "holder").write_text(f"{me} h t\n")
    try:
        code = _take_via_main(tmp_path, monkeypatch, fake_processes, me, sleep)
    except _StillPolling:
        code = "still polling"
    assert (code, polls, (lock / "holder").read_text()) == (2, [], f"{me} h t\n")


PINNED_START = "Mon_Nov_16_10:00:00_2026"
LOCAL_START = "lun._16_nov._19:00:00_2026"


def _ps_by_environment(line, env=None, **_):
    """ps -o lstart= as it prints under LC_ALL=C TZ=UTC (pinned) and under the caller's fr_FR, Asia/Tokyo one."""
    seen = os.environ if env is None else env
    pinned = (seen.get("LC_ALL"), seen.get("TZ")) == ("C", "UTC")
    return 0, (PINNED_START if pinned else LOCAL_START).replace("_", " ") + "\n", ""


@pytest.mark.parametrize("recorded, expected", [
    (PINNED_START, (0, 1)),
    (LOCAL_START, (0, 1)),
    ("Thu_Jan__1_00:00:00_1970", (2, 0)),
], ids=["pinned-form-record", "old-local-form-record", "neither"])
def test_review_take_reads_a_live_holder_recorded_in_the_pinned_or_the_callers_local_form_as_live_and_any_other_as_stale(
        tmp_path, monkeypatch, fake_processes, recorded, expected):
    monkeypatch.setenv("TZ", "Asia/Tokyo")
    monkeypatch.setenv("LC_ALL", "fr_FR.UTF-8")
    fake_processes.answers({"ps -o lstart= -p": _ps_by_environment, "git rev-parse": (0, f"{tmp_path}/.git\n", "")})
    monkeypatch.chdir(tmp_path)
    me = os.getpid()
    lock = tmp_path / ".tdd" / "merge.lock"
    lock.mkdir(parents=True)
    (lock / "holder").write_text(f"{me} h {recorded}\n")
    waits = []

    def release_on_wait(_seconds):
        waits.append(1)
        shutil.rmtree(lock)

    monkeypatch.setattr(merge_lock, "time", SimpleNamespace(sleep=release_on_wait))

    code = merge_lock.main(["take", "--pid", str(me)])

    assert (code, len(waits)) == expected


def test_review_take_on_a_merge_lock_that_is_a_regular_file_exits_2_at_veri_merge_lock_wait_naming_what_it_found(
        tmp_path, monkeypatch, capsys, fake_processes):
    fake_processes.answers({PS: (0, "t\n", ""), "git rev-parse": (0, f"{tmp_path}/.git\n", "")})
    monkeypatch.chdir(tmp_path)
    monkeypatch.setenv("VERI_MERGE_LOCK_WAIT", "100")
    now = [1000.0]
    polls = []

    def sleep(_seconds):
        polls.append(1)
        if len(polls) > 20:
            raise _StillPolling
        now[0] += 30

    monkeypatch.setattr(merge_lock, "time", SimpleNamespace(sleep=sleep))
    monkeypatch.setattr(merge_lock, "_clock", lambda: now[0])
    lock = tmp_path / ".tdd" / "merge.lock"
    lock.parent.mkdir(parents=True)
    lock.write_text("not a directory\n")
    try:
        code = merge_lock.main(["take", "--pid", str(os.getpid())])
    except _StillPolling:
        code = "still polling"
    err = capsys.readouterr().err
    assert (code, len(err.splitlines()), str(lock) in err, "regular file" in err, lock.read_text(),
            sorted(p.name for p in lock.parent.glob(".merge.lock.*"))) == (2, 1, True, True, "not a directory\n", [])


def test_6362_take_with_pr_writes_a_holder_record_whose_last_field_is_pr_equals_it_after_the_owner_token(
        tmp_path, monkeypatch, fake_processes):
    fake_processes.answers({PS: (0, "t\n", ""), "git rev-parse": (0, f"{tmp_path}/.git\n", "")})
    monkeypatch.chdir(tmp_path)
    me = str(os.getpid())

    code = merge_lock.main(["take", "--pid", me, "--owner", "token-a", "--pr", "347"])

    record = (tmp_path / ".tdd" / "merge.lock" / "holder").read_text()
    assert (code, record) == (0, f"{me} {HOST} t token-a pr=347\n")


def test_6362_take_with_pr_and_worktree_on_a_dead_holders_lock_naming_another_pr_exits_2_with_the_stale_lock_line_and_leaves_it(
        tmp_path, monkeypatch, capsys, fake_processes):
    fake_processes.answers({PS: (0, "t\n", ""), "git rev-parse": (0, f"{tmp_path}/.git\n", "")})
    monkeypatch.chdir(tmp_path)
    me = os.getpid()
    monkeypatch.setattr(merge_lock, "_alive", lambda pid: pid == me)
    lock = tmp_path / ".tdd" / "merge.lock"
    lock.mkdir(parents=True)
    left = f"4242424 {HOST} t pr=34\n"
    (lock / "holder").write_text(left)
    (tmp_path / ".git").mkdir()

    code = merge_lock.main(["take", "--pid", str(me), "--pr", "3", "--worktree", str(tmp_path)])

    err = capsys.readouterr().err
    assert (code, len(err.splitlines()), err.startswith(f"stale lock: {left.strip()};"), sorted(os.listdir(lock)),
            (lock / "holder").read_text()) == (2, 1, True, ["holder"], left), "PR 3 must leave the lock of PR 34"


def test_6362_take_with_pr_and_worktree_on_a_dead_holders_lock_naming_no_pr_exits_2_with_the_stale_lock_line_and_leaves_it(
        tmp_path, monkeypatch, capsys, fake_processes):
    fake_processes.answers({PS: (0, "t\n", ""), "git rev-parse": (0, f"{tmp_path}/.git\n", "")})
    monkeypatch.chdir(tmp_path)
    me = os.getpid()
    monkeypatch.setattr(merge_lock, "_alive", lambda pid: pid == me)
    lock = tmp_path / ".tdd" / "merge.lock"
    lock.mkdir(parents=True)
    left = f"4242424 {HOST} t\n"
    (lock / "holder").write_text(left)
    (tmp_path / ".git").mkdir()

    code = merge_lock.main(["take", "--pid", str(me), "--pr", "347", "--worktree", str(tmp_path)])

    err = capsys.readouterr().err
    assert (code, len(err.splitlines()), err.startswith(f"stale lock: {left.strip()};"), sorted(os.listdir(lock)),
            (lock / "holder").read_text()) == (2, 1, True, ["holder"], left)


def test_6362_take_with_pr_and_worktree_on_a_dead_holders_lock_naming_this_pr_and_another_host_exits_2_with_the_stale_lock_line_and_leaves_it(
        tmp_path, monkeypatch, capsys, fake_processes):
    fake_processes.answers({PS: (0, "t\n", ""), "git rev-parse": (0, f"{tmp_path}/.git\n", "")})
    monkeypatch.chdir(tmp_path)
    me = os.getpid()
    monkeypatch.setattr(merge_lock, "_alive", lambda pid: pid == me)
    lock = tmp_path / ".tdd" / "merge.lock"
    lock.mkdir(parents=True)
    left = f"4242424 {HOST}-other t pr=347\n"
    (lock / "holder").write_text(left)
    (tmp_path / ".git").mkdir()

    code = merge_lock.main(["take", "--pid", str(me), "--pr", "347", "--worktree", str(tmp_path)])

    err = capsys.readouterr().err
    assert (code, len(err.splitlines()), err.startswith(f"stale lock: {left.strip()};"), sorted(os.listdir(lock)),
            (lock / "holder").read_text()) == (2, 1, True, ["holder"], left)


def test_6362_take_with_pr_and_worktree_on_a_lock_naming_this_pr_and_host_whose_live_pids_start_time_cannot_be_read_exits_2_with_the_stale_lock_line_and_leaves_it(
        tmp_path, monkeypatch, capsys, fake_processes):
    me = os.getpid()
    fake_processes.answers({PS: lambda line, **_: (0, "" if line.endswith(" 4242424") else "t\n", ""),
                            "git rev-parse": (0, f"{tmp_path}/.git\n", "")})
    monkeypatch.chdir(tmp_path)
    monkeypatch.setattr(merge_lock, "_alive", lambda pid: pid in (me, 4242424))
    lock = tmp_path / ".tdd" / "merge.lock"
    lock.mkdir(parents=True)
    left = f"4242424 {HOST} t pr=347\n"
    (lock / "holder").write_text(left)
    (tmp_path / ".git").mkdir()

    code = merge_lock.main(["take", "--pid", str(me), "--pr", "347", "--worktree", str(tmp_path)])

    err = capsys.readouterr().err
    assert (code, len(err.splitlines()), err.startswith(f"stale lock: {left.strip()};"), sorted(os.listdir(lock)),
            (lock / "holder").read_text()) == (2, 1, True, ["holder"], left)


def test_6362_take_with_pr_and_worktree_on_a_dead_holders_lock_naming_this_pr_and_host_while_a_rebase_is_stopped_exits_2_with_the_stale_lock_line_and_leaves_it(
        tmp_path, monkeypatch, capsys, fake_processes):
    def git(line, **_):
        words = line.split()
        named = [words[i + 1] for i, word in enumerate(words) if word == "--git-path"]
        return 0, "".join(f"{tmp_path}/.git/{name}\n" for name in named) or f"{tmp_path}/.git\n", ""

    fake_processes.answers({PS: (0, "t\n", ""), "git": git})
    monkeypatch.chdir(tmp_path)
    me = os.getpid()
    monkeypatch.setattr(merge_lock, "_alive", lambda pid: pid == me)
    lock = tmp_path / ".tdd" / "merge.lock"
    lock.mkdir(parents=True)
    left = f"4242424 {HOST} t pr=347\n"
    (lock / "holder").write_text(left)
    (tmp_path / ".git" / "rebase-merge").mkdir(parents=True)

    code = merge_lock.main(["take", "--pid", str(me), "--pr", "347", "--worktree", str(tmp_path)])

    err = capsys.readouterr().err
    assert (code, len(err.splitlines()), err.startswith(f"stale lock: {left.strip()};"), sorted(os.listdir(lock)),
            (lock / "holder").read_text()) == (2, 1, True, ["holder"], left)


def test_6362_take_with_pr_and_no_worktree_on_a_dead_holders_lock_naming_this_pr_and_host_exits_2_with_the_stale_lock_line_and_leaves_it(
        tmp_path, monkeypatch, capsys, fake_processes):
    fake_processes.answers({PS: (0, "t\n", ""), "git rev-parse": (0, f"{tmp_path}/.git\n", "")})
    monkeypatch.chdir(tmp_path)
    me = os.getpid()
    monkeypatch.setattr(merge_lock, "_alive", lambda pid: pid == me)
    lock = tmp_path / ".tdd" / "merge.lock"
    lock.mkdir(parents=True)
    left = f"4242424 {HOST} t pr=347\n"
    (lock / "holder").write_text(left)
    (tmp_path / ".git").mkdir()

    code = merge_lock.main(["take", "--pid", str(me), "--pr", "347"])

    err = capsys.readouterr().err
    assert (code, len(err.splitlines()), err.startswith(f"stale lock: {left.strip()};"), sorted(os.listdir(lock)),
            (lock / "holder").read_text()) == (2, 1, True, ["holder"], left)


def test_6362_take_with_pr_and_worktree_on_a_living_holders_lock_naming_this_pr_and_host_waits_and_at_veri_merge_lock_wait_exits_2_leaving_it(
        tmp_path, monkeypatch, capsys, fake_processes):
    me = os.getpid()
    monkeypatch.setenv("VERI_MERGE_LOCK_WAIT", "100")
    monkeypatch.setattr(merge_lock, "_alive", lambda pid: pid in (me, 4242424))
    now = [1000.0]
    polls = []

    def sleep(_seconds):
        polls.append(1)
        if len(polls) > 20:
            raise _StillPolling
        now[0] += 30

    monkeypatch.setattr(merge_lock, "_clock", lambda: now[0])
    lock = tmp_path / ".tdd" / "merge.lock"
    lock.mkdir(parents=True)
    left = f"4242424 {HOST} t pr=347\n"
    (lock / "holder").write_text(left)
    (tmp_path / ".git").mkdir()

    fake_processes.answers({PS: (0, "t\n", ""), "git rev-parse": (0, f"{tmp_path}/.git\n", "")})
    monkeypatch.chdir(tmp_path)
    monkeypatch.setattr(merge_lock.time, "sleep", sleep)
    try:
        code = merge_lock.main(["take", "--pid", str(me), "--pr", "347", "--worktree", str(tmp_path)])
    except _StillPolling:
        code = "still polling"

    err = capsys.readouterr().err
    assert (code, bool(polls), len(err.splitlines()),
            err.startswith(f"merge-lock.sh: lock still held by {left.strip()} after VERI_MERGE_LOCK_WAIT=100 seconds"),
            sorted(os.listdir(lock)), (lock / "holder").read_text()) == (2, True, 1, True, ["holder"], left)


@pytest.mark.parametrize("ended", ["pid-dead", "pid-alive-under-another-start-time"])
def test_6362_take_with_pr_and_worktree_takes_over_this_prs_lock_once_its_process_has_ended_and_no_rebase_is_stopped_as_read_after_the_wait(
        tmp_path, monkeypatch, capsys, fake_processes, ended):
    me = os.getpid()
    holder = {"alive": True, "start": "t"}

    def ps(line, **_):
        return 0, (holder["start"] if line.endswith(" 4242424") else "t") + "\n", ""

    def git(line, **_):
        words = line.split()
        named = [words[i + 1] for i, word in enumerate(words) if word == "--git-path"]
        return 0, "".join(f"{tmp_path}/.git/{name}\n" for name in named) or f"{tmp_path}/.git\n", ""

    fake_processes.answers({PS: ps, "git": git})
    monkeypatch.chdir(tmp_path)
    monkeypatch.setenv("VERI_MERGE_LOCK_POLL", "0")
    monkeypatch.setattr(merge_lock, "_alive", lambda pid: pid == me or (pid == 4242424 and holder["alive"]))
    lock = tmp_path / ".tdd" / "merge.lock"
    lock.mkdir(parents=True)
    left = f"4242424 {HOST} t pr=347\n"
    (lock / "holder").write_text(left)
    stopped = tmp_path / ".git" / "rebase-merge"
    stopped.mkdir(parents=True)
    polls = []

    def sleep(_seconds):
        polls.append(1)
        if len(polls) > 5:
            raise _StillPolling
        if ended == "pid-dead":
            holder["alive"] = False
        else:
            holder["start"] = "u"
        if stopped.is_dir():
            stopped.rmdir()

    monkeypatch.setattr(merge_lock.time, "sleep", sleep)

    code = merge_lock.main(["take", "--pid", str(me), "--pr", "347", "--worktree", str(tmp_path)])

    err = capsys.readouterr().err
    assert (code, len(err.splitlines()), left.strip() in err, sorted(os.listdir(lock)), (lock / "holder").read_text(),
            sorted(p.name for p in lock.parent.glob(".merge.lock.*"))) == (
        0, 1, True, ["holder"], f"{me} {HOST} t pr=347\n", [])


def test_6362_take_with_pr_and_worktree_on_a_lock_naming_this_pr_and_host_but_no_start_time_whose_pid_is_alive_with_a_readable_one_exits_2_with_the_stale_lock_line_and_leaves_it(
        tmp_path, monkeypatch, capsys, fake_processes):
    def git(line, **_):
        words = line.split()
        named = [words[i + 1] for i, word in enumerate(words) if word == "--git-path"]
        return 0, "".join(f"{tmp_path}/.git/{name}\n" for name in named) or f"{tmp_path}/.git\n", ""

    fake_processes.answers({PS: (0, "t\n", ""), "git": git})
    monkeypatch.chdir(tmp_path)
    me = os.getpid()
    monkeypatch.setattr(merge_lock, "_alive", lambda pid: pid in (me, 4242424))
    lock = tmp_path / ".tdd" / "merge.lock"
    lock.mkdir(parents=True)
    left = f"4242424 {HOST}  pr=347\n"
    (lock / "holder").write_text(left)
    (tmp_path / ".git").mkdir()

    code = merge_lock.main(["take", "--pid", str(me), "--pr", "347", "--worktree", str(tmp_path)])

    err = capsys.readouterr().err
    assert (code, len(err.splitlines()), err.startswith(f"stale lock: {left.strip()};"), sorted(os.listdir(lock)),
            (lock / "holder").read_text()) == (2, 1, True, ["holder"], left)


def test_6362_of_two_takes_for_one_pr_on_its_leftover_lock_the_second_run_between_the_firsts_read_and_replace_one_exits_0_and_one_exits_2_at_the_wait(
        tmp_path, monkeypatch, capsys, fake_processes):
    first, second, ended = os.getpid(), 5555555, 4242424
    lock = tmp_path / ".tdd" / "merge.lock"
    lock.mkdir(parents=True)
    (lock / "holder").write_text(f"{ended} {HOST} t pr=347\n")
    (tmp_path / ".git").mkdir()
    codes = {}
    raced = []
    second_blocked_or_done = threading.Event()
    real_flock, real_replace = fcntl.flock, os.replace
    now = [1000.0]
    polls = []

    def sleep(_seconds):
        polls.append(1)
        if len(polls) > 20:
            raise _StillPolling
        now[0] += 30

    def take(pid):
        try:
            codes[pid] = merge_lock.main(["take", "--pid", str(pid), "--pr", "347", "--worktree", str(tmp_path)])
        except _StillPolling:
            codes[pid] = "still polling"

    def git(line, **_):
        words = line.split()
        named = [words[i + 1] for i, word in enumerate(words) if word == "--git-path"]
        return 0, "".join(f"{tmp_path}/.git/{name}\n" for name in named) or f"{tmp_path}/.git\n", ""

    def run_second():
        try:
            take(second)
        finally:
            second_blocked_or_done.set()

    other = threading.Thread(target=run_second, daemon=True)

    def flock(fd, operation):
        if threading.current_thread() is other:
            try:
                return real_flock(fd, operation | fcntl.LOCK_NB)
            except BlockingIOError:
                second_blocked_or_done.set()
        return real_flock(fd, operation)

    def replace(src, dst):
        if str(dst) == str(lock / "holder") and not raced:
            raced.append(1)
            other.start()
            second_blocked_or_done.wait()
        real_replace(src, dst)

    def hung(*_):
        raise TimeoutError("a take blocked")

    fake_processes.answers({PS: (0, "t\n", ""), "git": git})
    monkeypatch.chdir(tmp_path)
    monkeypatch.setenv("VERI_MERGE_LOCK_WAIT", "100")
    monkeypatch.setattr(merge_lock, "_alive", lambda pid: pid in (first, second))
    monkeypatch.setattr(merge_lock, "_clock", lambda: now[0])
    monkeypatch.setattr(merge_lock, "time", SimpleNamespace(sleep=sleep))
    monkeypatch.setattr(merge_lock.fcntl, "flock", flock)
    monkeypatch.setattr(merge_lock.os, "replace", replace)
    previous = signal.signal(signal.SIGALRM, hung)
    signal.alarm(5)
    try:
        take(first)
        other.join()
    finally:
        signal.alarm(0)
        signal.signal(signal.SIGALRM, previous)

    winners = [f"{pid} {HOST} t pr=347\n" for pid, code in codes.items() if code == 0]
    assert (sorted(codes.values(), key=str), [(lock / "holder").read_text()],
            "after VERI_MERGE_LOCK_WAIT=100 seconds" in capsys.readouterr().err, sorted(os.listdir(lock)),
            sorted(p.name for p in lock.parent.glob(".merge.lock.*"))) == ([0, 2], winners, True, ["holder"], [])


def test_6362_take_with_pr_and_worktree_on_a_dead_holders_lock_naming_this_pr_and_host_when_git_cannot_answer_in_the_worktree_exits_2_with_the_stale_lock_line_and_leaves_it(
        tmp_path, monkeypatch, capsys, fake_processes):
    def git(line, **_):
        if " -C " in line:
            return 128, "", "fatal: not a git repository\n"
        if line == "git worktree list --porcelain":
            return 0, f"worktree {tmp_path}\n", ""
        return 0, f"{tmp_path}/.git\n", ""

    fake_processes.answers({PS: (0, "t\n", ""), "git": git})
    monkeypatch.chdir(tmp_path)
    me = os.getpid()
    monkeypatch.setattr(merge_lock, "_alive", lambda pid: pid == me)
    lock = tmp_path / ".tdd" / "merge.lock"
    lock.mkdir(parents=True)
    left = f"4242424 {HOST} t pr=347\n"
    (lock / "holder").write_text(left)

    code = merge_lock.main(["take", "--pid", str(me), "--pr", "347", "--worktree", str(tmp_path / "no-worktree")])

    err = capsys.readouterr().err
    assert (code, len(err.splitlines()), err.startswith(f"stale lock: {left.strip()};"), sorted(os.listdir(lock)),
            (lock / "holder").read_text()) == (2, 1, True, ["holder"], left)


def test_6362_take_with_pr_and_worktree_on_a_dead_holders_lock_naming_this_pr_and_host_when_only_the_rebase_merge_query_fails_exits_2_with_the_stale_lock_line_and_leaves_it(
        tmp_path, monkeypatch, capsys, fake_processes):
    def git(line, **_):
        if line.endswith("--git-path rebase-merge"):
            return 128, "", "fatal: no answer\n"
        if line.endswith("--git-path rebase-apply"):
            return 0, f"{tmp_path}/.git/rebase-apply\n", ""
        return 0, f"{tmp_path}/.git\n", ""

    fake_processes.answers({PS: (0, "t\n", ""), "git": git})
    monkeypatch.chdir(tmp_path)
    me = os.getpid()
    monkeypatch.setattr(merge_lock, "_alive", lambda pid: pid == me)
    lock = tmp_path / ".tdd" / "merge.lock"
    lock.mkdir(parents=True)
    left = f"4242424 {HOST} t pr=347\n"
    (lock / "holder").write_text(left)
    (tmp_path / ".git").mkdir()

    code = merge_lock.main(["take", "--pid", str(me), "--pr", "347", "--worktree", str(tmp_path)])

    err = capsys.readouterr().err
    assert (code, len(err.splitlines()), err.startswith(f"stale lock: {left.strip()};"), sorted(os.listdir(lock)),
            (lock / "holder").read_text()) == (2, 1, True, ["holder"], left)


def test_6362_take_with_pr_and_worktree_about_to_take_over_this_prs_lock_when_release_force_removes_the_lock_dir_takes_the_free_lock_and_exits_0(
        tmp_path, monkeypatch, fake_processes):
    me = os.getpid()
    lock = tmp_path / ".tdd" / "merge.lock"
    lock.mkdir(parents=True)
    (lock / "holder").write_text(f"4242424 {HOST} t pr=347\n")
    (tmp_path / ".git").mkdir()
    removed = []
    polls = []

    def sleep(_seconds):
        polls.append(1)
        if len(polls) > 5:
            raise _StillPolling

    def git(line, **_):
        words = line.split()
        named = [words[i + 1] for i, word in enumerate(words) if word == "--git-path"]
        if named and not removed:
            removed.append(1)
            shutil.rmtree(lock)
        return 0, "".join(f"{tmp_path}/.git/{name}\n" for name in named) or f"{tmp_path}/.git\n", ""

    fake_processes.answers({PS: (0, "t\n", ""), "git": git})
    monkeypatch.chdir(tmp_path)
    monkeypatch.setattr(merge_lock, "_alive", lambda pid: pid == me)
    monkeypatch.setattr(merge_lock, "time", SimpleNamespace(sleep=sleep))

    try:
        code = merge_lock.main(["take", "--pid", str(me), "--pr", "347", "--worktree", str(tmp_path)])
    except OSError as error:
        code = type(error).__name__

    record = lock / "holder"
    assert (removed, code, record.read_text() if record.is_file() else None,
            sorted(p.name for p in lock.parent.glob(".merge.lock.*"))) == (
        [1], 0, f"{me} {HOST} t pr=347\n", [])


def test_6362_take_with_pr_and_worktree_does_not_take_over_a_living_holders_lock_naming_this_pr_and_host_when_its_first_start_time_read_fails_and_a_later_one_matches_the_record(
        tmp_path, monkeypatch, fake_processes):
    me = os.getpid()
    holder_reads = []

    def ps(line, env=None, **_):
        if line.endswith(" 4242424"):
            holder_reads.append(1)
            if len(holder_reads) == 1:
                return 1, "", ""
        return _ps_by_environment(line, env=env)

    def git(line, **_):
        words = line.split()
        named = [words[i + 1] for i, word in enumerate(words) if word == "--git-path"]
        return 0, "".join(f"{tmp_path}/.git/{name}\n" for name in named) or f"{tmp_path}/.git\n", ""

    fake_processes.answers({PS: ps, "git": git})
    monkeypatch.chdir(tmp_path)
    monkeypatch.setenv("TZ", "Asia/Tokyo")
    monkeypatch.setenv("LC_ALL", "fr_FR.UTF-8")
    monkeypatch.setenv("VERI_MERGE_LOCK_WAIT", "0")
    monkeypatch.setattr(merge_lock, "_alive", lambda pid: pid in (me, 4242424))
    monkeypatch.setattr(merge_lock, "time", SimpleNamespace(sleep=lambda _seconds: pytest.fail("polled past the wait")))
    lock = tmp_path / ".tdd" / "merge.lock"
    lock.mkdir(parents=True)
    left = f"4242424 {HOST} {PINNED_START} pr=347\n"
    (lock / "holder").write_text(left)
    (tmp_path / ".git").mkdir()

    code = merge_lock.main(["take", "--pid", str(me), "--pr", "347", "--worktree", str(tmp_path)])

    assert (code, (lock / "holder").read_text(), sorted(os.listdir(lock))) == (2, left, ["holder"])
