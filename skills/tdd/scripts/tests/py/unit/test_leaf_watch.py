"""In-process cases for veri/leaf_watch.py: when a running leaf is stuck."""
import importlib
import json
import os
import types

import pytest

import pid_file


@pytest.fixture
def leaf_watch():
    return importlib.import_module("veri.leaf_watch")


def a_leaf(ended=None):
    return types.SimpleNamespace(pid=4242, poll=lambda: ended)


def stream(*records):
    return "".join(json.dumps(record) + "\n" for record in records)


def tool_use(id, name, **tool_input):
    return {"message": {"content": [{"type": "tool_use", "id": id, "name": name, "input": tool_input}]}}


def fake_clock(monkeypatch, leaf_watch, step, on_pause=lambda t: None):
    """`now` and `awake_seconds` read one clock that starts at 1000 and that each `pause` moves `step` seconds on."""
    clock, polls = {"t": 1000}, []

    def pause(poll):
        polls.append(poll)
        clock["t"] += step
        on_pause(clock["t"])

    monkeypatch.setattr(leaf_watch, "now", lambda: str(clock["t"]))
    monkeypatch.setattr(leaf_watch, "awake_seconds", lambda: clock["t"])
    monkeypatch.setattr(leaf_watch, "pause", pause)
    return polls


def waits_on(leaf_watch, marker):
    """Whether `Clocks.lock_wait`, reading <marker>, takes 100 s off a 100 s hard timeout."""
    watch = leaf_watch.Watch(False, "100", "180", "1", 0.0)
    clocks = leaf_watch.Clocks(str(marker.parent / "log"), str(marker), watch, leaf_watch.Start("1000", 1000))
    clocks.lock_wait(1100, 1100)
    return clocks.stuck_reason(1100, 1100, 4242) == ""


def test_watch_has_a_tool_idle_window_of_600_unless_given_one(leaf_watch):
    assert leaf_watch.Watch(True, "1", "2", "3", 4.0).tool_idle == "600"


def test_mtime_of_is_the_files_whole_second_mtime_and_now_for_a_file_that_is_not_there(monkeypatch, tmp_path, leaf_watch):
    log = tmp_path / "log"
    log.write_text("")
    os.utime(log, (500.7, 500.7))
    monkeypatch.setattr(leaf_watch, "now", lambda: "999")

    assert (leaf_watch.mtime_of(str(log)), leaf_watch.mtime_of(str(tmp_path / "none"))) == ("500", "999")


def test_log_growth_hands_over_only_whole_lines_past_the_offset_and_starts_again_on_a_shrunk_log(tmp_path, leaf_watch):
    log = tmp_path / "log"
    log.write_bytes(b"one\ntwo\npart")

    first = leaf_watch.log_growth(str(log), 0)
    again = leaf_watch.log_growth(str(log), first[1])
    log.write_bytes(b"new\n")
    shrunk = leaf_watch.log_growth(str(log), first[1])

    assert first == ([b"one", b"two"], 8)
    assert again == ([], 8)
    assert shrunk == ([b"new"], 4)
    assert leaf_watch.log_growth(str(tmp_path / "none"), 7) == ([], 7)


@pytest.mark.parametrize("line, expected", [
    ('{"type": "tool_progress", "heartbeat": true}', True),
    ('{"type": "tool_progress"}', False),
    ('{"type": "assistant", "heartbeat": true}', False),
    ("[1]", False),
    ("not json", False),
])
def test_heartbeat_line_is_only_a_tool_progress_record_marked_a_heartbeat(leaf_watch, line, expected):
    assert leaf_watch.heartbeat_line(line) is expected


def test_command_head_is_the_first_line_cut_at_tool_command_limit_with_an_ellipsis(leaf_watch):
    limit = leaf_watch.TOOL_COMMAND_LIMIT

    assert limit == 120
    assert leaf_watch.command_head("x" * limit) == "x" * limit
    assert leaf_watch.command_head("x" * (limit + 1) + "\nmore") == "x" * limit + "…"
    assert leaf_watch.command_head("") == ""


def test_in_flight_tool_is_the_last_tool_use_with_no_result_and_its_latest_elapsed_seconds(tmp_path, leaf_watch):
    def in_flight(text):
        log = tmp_path / "log"
        log.write_text(text)
        return leaf_watch.log_in_flight_tool(str(log))

    call = tool_use("a", "Bash", command="make test\nsecond line")
    progress = {"type": "tool_progress", "parent_tool_use_id": "a", "elapsed_time_seconds": 42}
    result = {"message": {"content": [{"type": "tool_result", "tool_use_id": "a"}]}}

    assert in_flight(stream(call, progress)) == "Bash: make test (42s)"
    assert in_flight("not json\n[1]\n" + stream(tool_use("b", "Read"))) == "Read (0s)"
    assert in_flight(stream(call, progress, result)) is None
    assert in_flight("") is None


def test_log_in_flight_tool_reads_the_log_and_is_none_when_it_cannot(tmp_path, leaf_watch):
    log = tmp_path / "log"
    log.write_text(stream(tool_use("a", "Bash", command="ls")))

    assert leaf_watch.log_in_flight_tool(str(log)) == "Bash: ls (0s)"
    assert leaf_watch.log_in_flight_tool(str(tmp_path / "none")) is None


def test_pause_sleeps_the_poll_and_answers_a_bad_one_with_a_stderr_line_and_no_sleep(monkeypatch, capsys, leaf_watch):
    slept = []
    monkeypatch.setattr(leaf_watch.time, "sleep", slept.append)

    leaf_watch.pause("0.5")
    leaf_watch.pause("soon")

    assert slept == [0.5]
    assert capsys.readouterr().err == "sleep: invalid time interval 'soon'\n"


@pytest.mark.parametrize("text, alive, expected", [
    (None, True, False),
    ("", True, True),
    ("4343\nstarted\n", True, True),
    ("4343\nstarted\n", False, False),
    ("4343\nanother start\n", True, False),
    ("4343\n", True, False),
    ("0\nstarted\n", True, False),
    ("junk\nstarted\n", True, False),
], ids=["no-marker", "empty", "live", "dead", "other-start", "no-start", "pid-0", "malformed"])
def test_lock_waiting_holds_only_for_an_empty_marker_or_one_naming_a_live_waiter(
        monkeypatch, tmp_path, leaf_watch, text, alive, expected):
    marker = tmp_path / "wait"
    if text is not None:
        marker.write_text(text)

    def kill(pid, sig):
        if not alive:
            raise ProcessLookupError(pid)

    monkeypatch.setattr(leaf_watch.os, "kill", kill)
    monkeypatch.setattr(pid_file, "ps_field", lambda _field, pid: "started" if pid == 4343 else None)
    monkeypatch.setattr(pid_file, "caller_start", lambda _pid: None)

    assert waits_on(leaf_watch, marker) is expected


@pytest.mark.parametrize("waiting, expected", [
    (False, "hard timeout 100s exceeded"),
    (True, ""),
], ids=["running", "waiting-for-the-lock"])
def test_clocks_lock_wait_takes_the_wait_off_the_hard_timeout(monkeypatch, tmp_path, leaf_watch, waiting, expected):
    if waiting:
        (tmp_path / "wait").write_text("")
    watch = leaf_watch.Watch(False, "100", "180", "1", 0.0)
    clocks = leaf_watch.Clocks(str(tmp_path / "log"), str(tmp_path / "wait"), watch, leaf_watch.Start("1000", 1000))

    clocks.lock_wait(1100, 1100)

    assert clocks.stuck_reason(1100, 1100, 4242) == expected


def test_clocks_silence_window_leaves_out_a_suspension(monkeypatch, tmp_path, leaf_watch):
    monkeypatch.setattr(leaf_watch, "mtime_of", lambda _log: "1000")
    monkeypatch.setattr(leaf_watch, "tree_cpu_seconds", lambda _pid: None)
    watch = leaf_watch.Watch(True, "100000", "100", "1", 0.0)
    clocks = leaf_watch.Clocks(str(tmp_path / "log"), str(tmp_path / "wait"), watch, leaf_watch.Start("1000", 1000))

    clocks.lock_wait(1500, 1050)

    assert clocks.stuck_reason(1500, 1050, 4242) == ""
    assert clocks.stuck_reason(1551, 1101, 4242) == "no heartbeat for 101s (window 100s)"


@pytest.mark.parametrize("rc, ended, expected", [
    ("0\n", None, ("success", "", "0")),
    ("3\n", None, ("failure", "", "3")),
    (None, 0, ("killed-external", "killed-external", "0")),
    (None, None, None),
], ids=["success", "failure", "killed-external", "running"])
def test_how_it_ended_answers_from_the_exit_code_file_then_from_the_leaf(
        monkeypatch, tmp_path, leaf_watch, rc, ended, expected):
    class StillRunning(Exception):
        pass

    def first_pause(_t):
        raise StillRunning

    fake_clock(monkeypatch, leaf_watch, 1, first_pause)
    monkeypatch.setattr(leaf_watch, "descendant_starts", lambda _pid: {})
    rcfile = tmp_path / "rc"
    if rc is not None:
        rcfile.write_text(rc)

    watch = leaf_watch.Watch(False, "100", "180", "1", 0.0)
    launch = types.SimpleNamespace(name="exp-leaf", log=str(tmp_path / "log"), rcfile=str(rcfile), watch=watch)
    holder = types.SimpleNamespace(leaf=a_leaf(ended), seen={})
    clocks = leaf_watch.Clocks(launch.log, str(tmp_path / "wait"), watch, leaf_watch.Start("1000", 1000))

    try:
        answer = leaf_watch.watch_leaf(holder, launch, clocks, 0)
    except StillRunning:
        answer = None

    assert answer == expected


@pytest.mark.parametrize("records, expected", [
    ([], "why"),
    ([tool_use("a", "Bash", command="ls")], "why; in-flight tool call Bash: ls (0s)"),
], ids=["no-call", "call-in-flight"])
def test_kill_stuck_kills_the_tree_with_the_kill_poll_and_names_the_call_in_flight(
        monkeypatch, tmp_path, leaf_watch, records, expected):
    log, leaf, kills = tmp_path / "log", a_leaf(), []
    log.write_text(stream(*records))
    monkeypatch.setattr(leaf_watch, "kill_tree", lambda *args: kills.append(args))
    launch = types.SimpleNamespace(log=str(log), watch=leaf_watch.Watch(False, "100", "180", "1", 2.5))

    assert leaf_watch.kill_stuck(launch, leaf, "why") == expected
    assert kills == [(leaf, 2.5)]


def watched(monkeypatch, tmp_path, leaf_watch, timeout):
    """`watch_leaf` over a leaf that writes exit code 0 at 1090 s, 30 s per poll: its answer, the pids seen, the polls
    and the kills."""
    rcfile = tmp_path / "rc"
    polls = fake_clock(monkeypatch, leaf_watch, 30, lambda t: rcfile.write_text("0\n") if t >= 1090 else None)
    kills = []
    monkeypatch.setattr(leaf_watch, "kill_tree", lambda _leaf, kill_poll: kills.append(kill_poll))
    monkeypatch.setattr(leaf_watch, "descendant_starts", lambda pid: {pid + 1: "started"})
    watch = leaf_watch.Watch(False, timeout, "180", "7", 2.5)
    launch = types.SimpleNamespace(name="exp-leaf", log=str(tmp_path / "log"), rcfile=str(rcfile), watch=watch)
    holder = types.SimpleNamespace(leaf=a_leaf(), seen={})
    clocks = leaf_watch.Clocks(launch.log, str(tmp_path / "wait"), watch, leaf_watch.Start("1000", 1000))

    answer = leaf_watch.watch_leaf(holder, launch, clocks, 0)

    return answer, holder.seen, polls, kills


def test_watch_leaf_polls_until_the_leaf_ends_noting_what_it_started(monkeypatch, tmp_path, leaf_watch):
    answer, seen, polls, kills = watched(monkeypatch, tmp_path, leaf_watch, "1000")

    assert answer == ("success", "", "0")
    assert (seen, polls, kills) == ({4243: "started"}, ["7"] * 3, [])


def test_watch_leaf_kills_a_stuck_leaf_and_answers_killed_stuck_with_the_reason(monkeypatch, tmp_path, leaf_watch):
    answer, _seen, polls, kills = watched(monkeypatch, tmp_path, leaf_watch, "60")

    assert answer == ("killed-stuck", "hard timeout 60s exceeded", "0")
    assert (polls, kills) == (["7"] * 2, [2.5])


def test_clocks_stuck_reason_leaves_a_very_deeply_nested_line_after_one_with_text_unparsed(
        monkeypatch, tmp_path, leaf_watch):
    monkeypatch.setattr(leaf_watch, "tree_cpu_seconds", lambda _pid: 0)
    log = tmp_path / "log"
    log.write_text("text\n" + "[" * 100_000 + "\n")
    watch = leaf_watch.Watch(True, "1000", "180", "1", 0.0)
    clocks = leaf_watch.Clocks(str(log), str(tmp_path / "wait"), watch, leaf_watch.Start("1000", 1000))

    assert clocks.stuck_reason(1000, 1000, 4242) == ""


@pytest.mark.parametrize("cpu", [None, 0], ids=["absent", "changed"])
def test_clocks_stuck_reason_parses_a_very_deeply_nested_new_line_though_the_cpu_reading_is_absent_or_changed(
        monkeypatch, tmp_path, leaf_watch, cpu):
    monkeypatch.setattr(leaf_watch, "tree_cpu_seconds", lambda _pid: cpu)
    log = tmp_path / "log"
    log.write_text("[" * 100_000 + "\n")
    watch = leaf_watch.Watch(True, "1000", "180", "1", 0.0)
    clocks = leaf_watch.Clocks(str(log), str(tmp_path / "wait"), watch, leaf_watch.Start("1000", 1000))

    with pytest.raises(RecursionError):
        clocks.stuck_reason(1000, 1000, 4242)


@pytest.mark.parametrize("new_lines", [
    "\ntext\n",
    '{"type": "tool_progress", "heartbeat": true}\ntext\n',
], ids=["after-a-blank-line", "after-a-heartbeat"])
def test_clocks_stuck_reason_counts_new_text_as_activity_only_on_the_turn_that_first_reads_it(
        monkeypatch, tmp_path, leaf_watch, new_lines):
    monkeypatch.setattr(leaf_watch, "tree_cpu_seconds", lambda _pid: 0)
    log = tmp_path / "log"
    log.write_text("")
    watch = leaf_watch.Watch(True, "100000", "100000", "1", 0.0)
    clocks = leaf_watch.Clocks(str(log), str(tmp_path / "wait"), watch, leaf_watch.Start("1000", 1000))
    clocks.stuck_reason(1000, 1000, 4242)
    log.write_text(new_lines)

    assert clocks.stuck_reason(1600, 1600, 4242) == ""
    assert clocks.stuck_reason(2200, 2200, 4242) == "no descendant CPU for 600s (VERI_TOOL_IDLE window 600s)"


def test_clocks_given_a_start_counts_the_hard_timeout_from_its_awake_second(tmp_path, leaf_watch):
    watch = leaf_watch.Watch(False, "100", "180", "1", 0.0)
    clocks = leaf_watch.Clocks(str(tmp_path / "log"), str(tmp_path / "wait"), watch, leaf_watch.Start("5000", 200))

    assert clocks.a0 == 200
    assert clocks.stuck_reason(5099, 299, 4242) == ""
    assert clocks.stuck_reason(5100, 300, 4242) == "hard timeout 100s exceeded"


@pytest.mark.parametrize("woken, last_quiet", [
    (None, 5100),
    ((5500, 250), 5550),
], ids=["no-suspension", "after-a-suspension"])
def test_clocks_given_a_start_counts_log_silence_from_its_wall_second_leaving_out_a_suspension(
        monkeypatch, tmp_path, leaf_watch, woken, last_quiet):
    monkeypatch.setattr(leaf_watch, "mtime_of", lambda _log: "1000")
    monkeypatch.setattr(leaf_watch, "tree_cpu_seconds", lambda _pid: None)
    watch = leaf_watch.Watch(True, "100000", "100", "1", 0.0)
    clocks = leaf_watch.Clocks(str(tmp_path / "log"), str(tmp_path / "wait"), watch, leaf_watch.Start("5000", 200))
    if woken:
        clocks.lock_wait(*woken)

    assert clocks.stuck_reason(last_quiet, 250, 4242) == ""
    assert clocks.stuck_reason(last_quiet + 1, 251, 4242) == "no heartbeat for 101s (window 100s)"


def watched_from_holder(monkeypatch, tmp_path, leaf_watch, leaf, *, timeout="1000", ends_at=None, alive_every=0, step=30):
    """The four-argument `watch_leaf` over `holder.leaf`, exit code 0 written at <ends_at> s: its answer, or None if it
    is still running at 2000 s, and what it did."""
    class StillRunning(Exception):
        pass

    rcfile = tmp_path / "rc"
    did = types.SimpleNamespace(seen={}, scans=[], kills=[], events=[])

    def on_pause(t):
        if t >= 2000:
            raise StillRunning
        if ends_at is not None and t >= ends_at:
            rcfile.write_text("0\n")

    did.polls = fake_clock(monkeypatch, leaf_watch, step, on_pause)
    monkeypatch.setattr(leaf_watch, "kill_tree", lambda *args: did.kills.append(args))
    monkeypatch.setattr(leaf_watch, "descendant_starts",
                        lambda pid: did.scans.append(pid) or {pid + len(did.scans): "started"})
    monkeypatch.setattr(leaf_watch.event, "mark_at", lambda _place, *mark: did.events.append(mark))
    watch = leaf_watch.Watch(False, timeout, "180", "7", 2.5)
    launch = types.SimpleNamespace(name="exp-leaf", log=str(tmp_path / "log"), rcfile=str(rcfile), watch=watch)
    holder = types.SimpleNamespace(leaf=leaf, seen=did.seen)
    clocks = leaf_watch.Clocks(launch.log, str(tmp_path / "wait"), watch, leaf_watch.Start("1000", 1000))
    try:
        answer = leaf_watch.watch_leaf(holder, launch, clocks, alive_every)
    except StillRunning:
        answer = None
    return answer, did


@pytest.mark.parametrize("rc, ended, expected", [
    ("0\n", None, ("success", "", "0")),
    ("3\n", None, ("failure", "", "3")),
    (None, 0, ("killed-external", "killed-external", "0")),
    (None, None, None),
], ids=["success", "failure", "killed-external", "running"])
def test_watch_leaf_answers_how_the_holders_leaf_ended(monkeypatch, tmp_path, leaf_watch, rc, ended, expected):
    if rc is not None:
        (tmp_path / "rc").write_text(rc)

    answer, _did = watched_from_holder(monkeypatch, tmp_path, leaf_watch, a_leaf(ended))

    assert answer == expected


def test_watch_leaf_scans_the_descendants_of_the_holders_leaf_each_turn(monkeypatch, tmp_path, leaf_watch):
    answer, did = watched_from_holder(monkeypatch, tmp_path, leaf_watch, a_leaf(), ends_at=1090)

    assert answer == ("success", "", "0")
    assert (did.scans, did.polls, did.kills, did.events) == ([4242] * 3, ["7"] * 3, [], [])
    assert did.seen == {4243: "started", 4244: "started", 4245: "started"}


def test_watch_leaf_scans_the_descendants_only_once_in_one_awake_second(monkeypatch, tmp_path, leaf_watch):
    polls = []

    def pause_without_time(poll):
        polls.append(poll)
        if len(polls) == 3:
            (tmp_path / "rc").write_text("0\n")

    scans = []
    monkeypatch.setattr(leaf_watch, "now", lambda: "1000")
    monkeypatch.setattr(leaf_watch, "awake_seconds", lambda: 1000)
    monkeypatch.setattr(leaf_watch, "pause", pause_without_time)
    monkeypatch.setattr(leaf_watch, "descendant_starts", lambda pid: scans.append(pid) or {})
    watch = leaf_watch.Watch(False, "100", "180", "7", 2.5)
    launch = types.SimpleNamespace(name="exp-leaf", log=str(tmp_path / "log"), rcfile=str(tmp_path / "rc"), watch=watch)
    holder = types.SimpleNamespace(leaf=a_leaf(), seen={})
    clocks = leaf_watch.Clocks(launch.log, str(tmp_path / "wait"), watch, leaf_watch.Start("1000", 1000))

    assert leaf_watch.watch_leaf(holder, launch, clocks, 0) == ("success", "", "0")
    assert (len(polls), scans) == (3, [4242])


def test_watch_leaf_kills_the_holders_stuck_leaf_and_names_the_call_in_flight(monkeypatch, tmp_path, leaf_watch):
    (tmp_path / "log").write_text(stream(tool_use("a", "Bash", command="ls")))
    leaf = a_leaf()

    answer, did = watched_from_holder(monkeypatch, tmp_path, leaf_watch, leaf, timeout="60")

    assert answer == ("killed-stuck", "hard timeout 60s exceeded; in-flight tool call Bash: ls (0s)", "0")
    assert (did.polls, did.kills) == (["7"] * 2, [(leaf, 2.5)])


def test_watch_leaf_marks_run_alive_once_per_interval_counted_from_the_start(monkeypatch, tmp_path, leaf_watch):
    _answer, did = watched_from_holder(monkeypatch, tmp_path, leaf_watch, a_leaf(), ends_at=1180, alive_every=60)

    assert did.events == [("run-alive", ("name=exp-leaf",))] * 2
