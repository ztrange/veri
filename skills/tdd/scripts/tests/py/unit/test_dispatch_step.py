"""dispatch.step: one poll's decision from an explicit dispatch.State and a FakeWorld, asserted without any loop."""
import importlib

import pytest

from dispatch_world import FakeWorld


@pytest.fixture
def dispatch():
    return importlib.import_module("veri.dispatch")


def test_a_seen_run_gone_from_the_live_conductors_with_a_done_comment_says_done_and_ends_with_0(dispatch):
    state = dispatch.State(target=1)
    state.seen = ["7"]
    world = FakeWorld({"closing": {"7": "done 7 https://github.com/o/r/pull/9"}})

    state, code = dispatch.step(state, world)

    assert (code, world.said, world.launched) == (0, ["done 7 https://github.com/o/r/pull/9\n"], [])


def test_a_free_slot_launches_the_first_solvable_issue_and_remembers_it_as_the_previous_launch(dispatch):
    world = FakeWorld({"live": ["5"], "queue": ["12", "15"]})

    state, code = dispatch.step(dispatch.State(target=2), world)

    assert (code, world.launched, state.previous, state.seen, world.said, world.waits) == (
        None, ["12"], "12", ["5"], [], 0)


def test_a_free_slot_launches_nothing_while_the_previous_launch_has_no_ledger(dispatch):
    state = dispatch.State(target=3)
    state.previous = "12"
    world = FakeWorld({"live": ["5"], "queue": ["15"], "no_ledger": ["12"]})

    state, code = dispatch.step(state, world)

    assert (code, world.launched, state.previous) == (None, [], "12")


def test_a_silent_exit_younger_than_30_seconds_is_held_as_pending_and_its_first_absence_time_kept(dispatch):
    state = dispatch.State(target=1)
    state.seen = ["7"]
    world = FakeWorld({"clock": 1000})

    state, code = dispatch.step(state, world)

    assert (code, world.said, state.pending, state.missing, state.seen) == (None, [], ["7"], {"7": 1000}, ["7"])


def test_a_seen_run_with_no_worktree_and_no_conductor_process_is_marked_absent_without_a_grace_wait(dispatch):
    state = dispatch.State(target=0)
    state.seen = ["7"]
    world = FakeWorld({"no_worktree": ["7"]})

    state, code = dispatch.step(state, world)

    assert (code, state.absent, world.waits, world.complained) == (None, ["7"], 0, [])


def test_a_rate_limited_queue_read_pauses_launching_until_the_reset_the_world_reports(dispatch):
    limited = importlib.import_module("veri.watch_runs").QueueUnreadable("gh: API rate limit exceeded for user\n")
    world = FakeWorld({"queue": limited, "reset": 5000})

    state, code = dispatch.step(dispatch.State(target=1), world)

    assert (code, state.resume_at, world.launched, world.said, world.complained) == (None, 5000, [], [], [])


def test_3990_a_rate_limited_queue_read_whose_reset_cannot_be_read_pauses_the_queue_for_one_overlap_poll_then_launches(
        dispatch, monkeypatch):
    monkeypatch.setenv("VERI_DISPATCH_OVERLAP_POLL", "300")
    limited = importlib.import_module("veri.watch_runs").QueueUnreadable("gh: API rate limit exceeded for user\n")
    world = FakeWorld({"queue": limited, "reset": None, "clock": 1000},
                      {"queue": ["12"], "clock": 1299},
                      {"queue": ["12"], "clock": 1300})
    state, codes = dispatch.State(target=1), []
    for _ in range(3):
        state, code = dispatch.step(state, world)
        codes.append(code)
        world.wait()

    assert (codes, len(world.complained), "reset" in "".join(world.complained),
            [tick for key, tick in world.reads if key == "queue"], world.launched) == (
        [None, None, None], 1, True, [0, 2], ["12"])


def test_4605_a_run_launched_per_dispatch_log_that_ended_done_before_a_fresh_call_says_done_before_any_launch(dispatch):
    world = FakeWorld({"queue": ["12"], "closing": {"7": "done 7 https://github.com/o/r/pull/9"}},
                      logged=["7"], notified=["logged 0"])

    state, code = dispatch.step(dispatch.State(target=1), world)

    assert (code, world.said, world.launched) == (0, ["done 7 https://github.com/o/r/pull/9\n"], [])


def test_4605_a_run_launched_per_dispatch_log_that_ended_with_a_bail_before_a_fresh_call_says_bail_before_any_launch(dispatch):
    world = FakeWorld({"queue": ["12"], "closing": {"7": "bail 7"}}, logged=["7"], notified=["logged 0"])

    state, code = dispatch.step(dispatch.State(target=1), world)

    assert (code, world.said, world.launched) == (0, ["bail 7\n"], [])


def test_4605_a_run_launched_per_dispatch_log_that_ended_silent_before_a_fresh_call_says_silent_exit_after_the_hold_before_any_launch(dispatch):
    world = FakeWorld({"queue": ["12"], "clock": 1000}, {"queue": ["12"], "clock": 1030}, logged=["7"],
                      notified=["logged 0"])

    state, held = dispatch.step(dispatch.State(target=1), world)
    world.wait()
    state, code = dispatch.step(state, world)

    assert (held, code, world.said, world.launched) == (None, 0, ["silent-exit 7\n"], [])


def test_4605_a_logged_run_that_ended_silent_with_activity_older_than_the_stall_window_says_silent_exit_never_stalled(dispatch):
    world = FakeWorld({"queue": ["12"], "activity": {"7": 0}, "clock": 7200},
                      {"queue": ["12"], "activity": {"7": 0}, "clock": 7230}, logged=["7"], notified=["logged 0"])

    state, held = dispatch.step(dispatch.State(target=1), world)
    world.wait()
    state, code = dispatch.step(state, world)

    assert (held, code, world.said, world.launched) == (None, 0, ["silent-exit 7\n"], [])


def test_4605_a_logged_run_this_call_saw_live_that_then_loses_its_worktree_is_reported_vanished(dispatch):
    world = FakeWorld({"live": ["7"]}, {"no_worktree": ["7"]}, logged=["7"], notified=["logged 0"])

    state, watching = dispatch.step(dispatch.State(target=0), world)
    world.wait()
    state, absent = dispatch.step(state, world)
    state, code = dispatch.step(state, world)

    assert (watching, absent, code, world.complained) == (
        None, None, 2, ["run 7 vanished: no worktree left behind\n"])


def test_4605_two_fresh_calls_over_the_same_ended_run_launched_per_dispatch_log_say_its_done_line_once(dispatch):
    world = FakeWorld({"queue": ["12"], "closing": {"7": "done 7 https://github.com/o/r/pull/9"}},
                      logged=["7"], notified=["logged 0"])

    dispatch.step(dispatch.State(target=1), world)
    dispatch.step(dispatch.State(target=1), world)

    assert world.said == ["done 7 https://github.com/o/r/pull/9\n"]


def test_4605_a_logged_run_with_no_worktree_is_never_reported_vanished(dispatch):
    world = FakeWorld({"queue": ["12"], "no_worktree": ["7"]}, logged=["7"], notified=["logged 0"])

    state, first = dispatch.step(dispatch.State(target=0), world)
    state, second = dispatch.step(state, world)
    state, third = dispatch.step(state, world)

    assert (first, second, third, world.complained, world.said) == (None, None, None, [], [])


def test_4605_the_first_call_with_no_mark_records_dispatch_logs_length_and_reports_no_run_logged_before_it(dispatch):
    world = FakeWorld({"queue": ["12"], "closing": {"7": "done 7 https://github.com/o/r/pull/9"}},
                      logged=["7", "7"], notified=["stretched 5 unit"])

    state, code = dispatch.step(dispatch.State(target=0), world)

    assert (code, world.said, world.notified_lines[:2]) == (None, [], ["stretched 5 unit", "logged 2"])


def test_4605_only_runs_logged_after_the_mark_are_watched(dispatch):
    world = FakeWorld({"closing": {"7": "done 7 https://github.com/o/r/pull/9", "8": "bail 8"}},
                      logged=["7", "8"], notified=["logged 1"])

    state, code = dispatch.step(dispatch.State(target=0), world)

    assert (code, world.said) == (0, ["bail 8\n"])


def test_4605_bail_then_a_dispatch_relaunch_then_bail_again_between_calls_says_bail_twice(dispatch):
    world = FakeWorld({"queue": ["7"], "closing": {"7": "bail 7"}}, logged=["7"], notified=["logged 0"])

    dispatch.step(dispatch.State(target=1), world)
    dispatch.step(dispatch.State(target=1), world)
    dispatch.step(dispatch.State(target=0), world)

    assert (world.launched, world.said) == (["7"], ["bail 7\n", "bail 7\n"])


def test_4605_bail_then_a_resume_this_call_sees_live_then_bail_again_says_bail_twice(dispatch):
    world = FakeWorld({"closing": {"7": "bail 7"}}, {"live": ["7"], "conductors": {"7": "4242@Fri_Dec_4_10:00:00_2026"}},
                      {"closing": {"7": "bail 7"}}, logged=["7"], notified=["logged 0"])

    dispatch.step(dispatch.State(target=0), world)
    world.wait()
    state, watching = dispatch.step(dispatch.State(target=0), world)
    world.wait()
    state, code = dispatch.step(state, world)

    assert (watching, code, world.said) == (None, 0, ["bail 7\n", "bail 7\n"])


def test_4605_a_logged_run_already_reported_exited_is_never_called_stalled_and_the_call_launches(dispatch):
    world = FakeWorld({"queue": ["12"], "activity": {"7": 0}, "clock": 7200}, logged=["7"],
                      notified=["logged 0", "exited 7 1"])

    state, code = dispatch.step(dispatch.State(target=1), world)

    assert (code, world.said, world.launched) == (None, [], ["12"])


def test_4605_another_issues_exited_line_never_silences_a_logged_runs_exit(dispatch):
    world = FakeWorld({"closing": {"7": "bail 7"}}, logged=["7"], notified=["logged 0", "exited 8 1"])

    state, code = dispatch.step(dispatch.State(target=0), world)

    assert (code, world.said) == (0, ["bail 7\n"])


def test_4605_a_malformed_logged_line_is_no_mark_and_the_call_records_one(dispatch):
    world = FakeWorld({}, logged=["7"], notified=["logged x"])

    state, code = dispatch.step(dispatch.State(target=0), world)

    assert (code, world.said, world.notified_lines[:2]) == (None, [], ["logged x", "logged 1"])


def test_4838_an_empty_queue_with_a_just_ended_pending_run_keeps_watching_until_that_runs_exit_line(dispatch):
    unreadable = importlib.import_module("veri.watch_runs").QueueUnreadable("")
    world = FakeWorld({"queue": unreadable, "clock": 1000}, {"queue": unreadable, "clock": 1030})
    state = dispatch.State(target=2)
    state.seen = ["7"]

    state, held = dispatch.step(state, world)
    world.wait()
    state, code = dispatch.step(state, world)

    assert (held, code, world.said) == (None, 0, ["silent-exit 7\n"])


def test_4838_a_blocked_queue_with_a_pending_run_and_a_free_slot_prints_no_queue_blocked_before_that_runs_exit_line(
        dispatch):
    blocked = {"queue": ["12"], "overlaps": {"12": ("skills/tdd/scripts/veri/dispatch.py", "https://github.com/o/r/pull/90")}}
    world = FakeWorld({**blocked, "clock": 1000}, {**blocked, "clock": 1030})
    state = dispatch.State(target=2)
    state.seen = ["7"]

    state, held = dispatch.step(state, world)
    world.wait()
    state, code = dispatch.step(state, world)

    closing = [line for line in world.said if not line.startswith("skip ")]
    assert (held, code, closing) == (None, 0, ["silent-exit 7\n"])


def test_4838_a_blocked_queue_whose_pending_run_takes_the_last_slot_prints_no_queue_blocked_before_that_runs_exit_line(
        dispatch):
    blocked = {"queue": ["12"], "overlaps": {"12": ("skills/tdd/scripts/veri/dispatch.py", "https://github.com/o/r/pull/90")}}
    world = FakeWorld({**blocked, "clock": 1000}, {**blocked, "clock": 1030})
    state = dispatch.State(target=1)
    state.seen = ["7"]

    state, held = dispatch.step(state, world)
    first = [line for line in world.said if not line.startswith("skip ")]
    world.wait()
    state, code = dispatch.step(state, world)

    closing = [line for line in world.said if not line.startswith("skip ")]
    assert (held, first, code, closing) == (None, [], 0, ["silent-exit 7\n"])


def test_4838_an_empty_queue_with_a_restarting_pending_run_prints_no_queue_empty_and_keeps_watching(dispatch):
    unreadable = importlib.import_module("veri.watch_runs").QueueUnreadable("")
    world = FakeWorld({"queue": unreadable, "restarting": ["7"]})
    state = dispatch.State(target=2)
    state.seen = ["7"]

    state, code = dispatch.step(state, world)

    assert (code, world.said, state.pending) == (None, [], ["7"])


@pytest.mark.parametrize("restarting, expected", [
    (["7"], (None, [])),
    ([], (3, ["queue-empty\n"])),
], ids=["a-restarting-run-keeps-watching", "no-restarting-run-is-queue-empty"])
def test_4964_an_empty_queue_with_a_restarting_run_not_yet_seen_prints_no_queue_empty_and_keeps_watching(
        dispatch, restarting, expected):
    unreadable = importlib.import_module("veri.watch_runs").QueueUnreadable("")
    world = FakeWorld({"queue": unreadable, "worktrees": ["7"], "restarting": restarting})
    state = dispatch.State(target=2)

    state, code = dispatch.step(state, world)

    assert (code, world.said) == expected


def test_5448_a_transient_queue_read_failing_once_is_read_again_after_a_bounded_pause_and_launches(dispatch, monkeypatch):
    failures = [importlib.import_module("veri.watch_runs").QueueUnreadable("read: connection reset by peer\n")]
    slept, read_at = [], []
    monkeypatch.setattr(dispatch.time, "sleep", slept.append)

    class FailingOnce(FakeWorld):
        def solvable(self):
            read_at.append(self.clock() + sum(slept))
            if failures:
                raise failures.pop()
            return super().solvable()

    world = FailingOnce(*[{"queue": ["12"]} for _ in range(6)])
    state, codes = dispatch.State(target=1), []
    while not world.launched and len(codes) < 6:
        state, code = dispatch.step(state, world)
        codes.append(code)
        if code is not None:
            break
        world.wait()

    assert (set(codes), world.launched, len(read_at)) == ({None}, ["12"], 2)
    assert 0 < read_at[1] - read_at[0] <= 300


def test_5448_a_refused_queue_read_ends_the_watch_with_exit_2_at_once(dispatch):
    refused = importlib.import_module("veri.watch_runs").QueueUnreadable("HTTP 404: Not Found\n")
    world = FakeWorld({"queue": refused})

    state, code = dispatch.step(dispatch.State(target=1), world)

    queue_reads = [key for key, _ in world.reads if key == "queue"]
    assert (code, world.complained, len(queue_reads), world.launched) == (2, ["HTTP 404: Not Found\n"], 1, [])


def test_5448_a_transient_queue_read_failing_past_VERI_DISPATCH_TRANSIENT_BOUND_ends_the_watch_with_exit_2(
        dispatch, monkeypatch):
    monkeypatch.setenv("VERI_DISPATCH_TRANSIENT_BOUND", "150")
    line = "read: connection reset by peer\n"
    unreadable = importlib.import_module("veri.watch_runs").QueueUnreadable(line)
    world = FakeWorld(*[{"queue": unreadable} for _ in range(10)])
    state, codes = dispatch.State(target=1), []
    for _ in range(10):
        state, code = dispatch.step(state, world)
        codes.append(code)
        if code is not None:
            break
        world.wait()

    assert (codes, world.complained, world.launched) == ([None, None, None, 2], [line], [])


def test_5448_a_transient_failure_that_recovered_does_not_count_toward_a_later_transient_failures_bound(
        dispatch, monkeypatch):
    monkeypatch.setenv("VERI_DISPATCH_TRANSIENT_BOUND", "150")
    unreadable = importlib.import_module("veri.watch_runs").QueueUnreadable("read: connection reset by peer\n")
    world = FakeWorld({"queue": unreadable, "clock": 0},
                      {"queue": [], "clock": 60},
                      {"queue": unreadable, "clock": 600},
                      {"queue": ["12"], "clock": 660})
    state, codes = dispatch.State(target=1), []
    for _ in range(4):
        state, code = dispatch.step(state, world)
        codes.append(code)
        if code is not None:
            break
        world.wait()

    assert (codes, world.complained, world.launched) == ([None, None, None, None], [], ["12"])


def test_5448_a_rate_limit_pause_does_not_count_toward_a_later_transient_failures_bound(dispatch, monkeypatch):
    monkeypatch.setenv("VERI_DISPATCH_TRANSIENT_BOUND", "150")
    queue_unreadable = importlib.import_module("veri.watch_runs").QueueUnreadable
    world = FakeWorld({"queue": queue_unreadable("gh: API rate limit exceeded for user\n"), "reset": 600, "clock": 0},
                      {"queue": queue_unreadable("read: connection reset by peer\n"), "clock": 600},
                      {"queue": ["12"], "clock": 660})
    state, codes = dispatch.State(target=1), []
    for _ in range(3):
        state, code = dispatch.step(state, world)
        codes.append(code)
        if code is not None:
            break
        world.wait()

    queue_reads = [tick for key, tick in world.reads if key == "queue"]
    assert (codes, world.complained, queue_reads, world.launched) == ([None, None, None], [], [0, 1, 2], ["12"])


def test_5448_an_empty_queue_answer_between_two_runs_of_transient_failures_restarts_the_bound(dispatch, monkeypatch):
    monkeypatch.setenv("VERI_DISPATCH_TRANSIENT_BOUND", "150")
    queue_unreadable = importlib.import_module("veri.watch_runs").QueueUnreadable
    transient = {"live": ["5"], "queue": queue_unreadable("read: connection reset by peer\n")}
    empty = {"live": ["5"], "queue": queue_unreadable("")}
    world = FakeWorld(transient, transient, transient, empty, transient, transient, transient,
                      {"live": ["5"], "queue": ["12"]})
    state, codes = dispatch.State(target=2), []
    for _ in range(8):
        state, code = dispatch.step(state, world)
        codes.append(code)
        if code is not None:
            break
        world.wait()

    assert (codes, world.complained, world.launched) == ([None] * 8, [], ["12"])


def test_5448_a_transient_failure_after_a_stretch_of_polls_that_read_no_queue_longer_than_the_bound_is_read_again(
        dispatch, monkeypatch):
    monkeypatch.setenv("VERI_DISPATCH_TRANSIENT_BOUND", "150")
    unreadable = importlib.import_module("veri.watch_runs").QueueUnreadable("read: connection reset by peer\n")
    free = {"live": ["5"], "queue": unreadable, "clock": 0}
    full = {"live": ["5", "6"], "clock": 400}
    world = FakeWorld(free, full, {"live": ["5", "6"], "queue": unreadable, "clock": 410},
                      {"live": ["5", "6"], "queue": ["12"], "clock": 420})
    state, codes = dispatch.State(target=2), []
    for poll in range(4):
        state.target = 2 if poll < 2 else 3
        state, code = dispatch.step(state, world)
        codes.append(code)
        if code is not None:
            break
        world.wait()

    assert (codes, world.complained, world.launched) == ([None] * 4, [], ["12"])
