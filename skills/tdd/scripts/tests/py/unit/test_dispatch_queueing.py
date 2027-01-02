"""In-process cases for veri/dispatch.py's queueing and test-stretch lines and the settings it refuses."""
import importlib
import os

import pytest

from dispatch_world import FakeWorld


@pytest.fixture
def dispatch():
    return importlib.import_module("veri.dispatch")


def test_4527_a_queue_growing_over_the_last_3_polls_prints_the_queueing_line_after_that_polls_launch_and_keeps_watching(dispatch):
    world = FakeWorld({"waiters": 1}, {"waiters": 2}, {"waiters": 3, "queue": ["15"], "budget": (8, 6)})

    code = dispatch.main(["--target", "2"], world=world)

    assert (code, world.launched, world.waits, "".join(world.said)) == (
        None, ["15"], 3, "queueing 3 waiting for T=8, 6 workers in use: a lower N would shorten the wait\n")


def test_4527_a_queueing_line_then_a_runs_done_exit_at_a_later_poll_ends_on_the_done_line_after_it_and_exits_0(dispatch):
    world = FakeWorld({"live": ["7"], "waiters": 1}, {"live": ["7"], "waiters": 2}, {"live": ["7"], "waiters": 3},
                      {"live": [], "closing": {"7": "done 7 https://github.com/o/r/pull/9"}}, {})

    code = dispatch.main(["--target", "1"], world=world)

    assert (code, "".join(world.said)) == (
        0, "queueing 3 waiting for T=8, 0 workers in use: a lower N would shorten the wait\n"
           "done 7 https://github.com/o/r/pull/9\n")


def test_4527_a_queueing_line_then_an_empty_queue_at_a_later_poll_ends_on_queue_empty_after_it_and_exits_3(dispatch):
    world = FakeWorld({"waiters": 1}, {"waiters": 2}, {"waiters": 3},
                      {"queue": dispatch.watch_runs.QueueUnreadable("")}, {})

    code = dispatch.main(["--target", "2"], world=world)

    assert (code, "".join(world.said)) == (
        3, "queueing 3 waiting for T=8, 0 workers in use: a lower N would shorten the wait\nqueue-empty\n")


@pytest.mark.parametrize("counts", [(2, 2, 2), (3, 2, 1), (0, 1, 2), (2, 0, 3)], ids=["flat", "shrinking", "a-zero-first", "a-zero-between"])
def test_4455_a_queue_that_is_not_above_0_at_each_of_the_last_3_polls_or_not_grown_from_the_oldest_prints_nothing(dispatch, counts):
    world = FakeWorld(*[{"waiters": k} for k in counts])

    code = dispatch.main(["--target", "2"], world=world)

    assert (code, world.waits, "".join(world.said)) == (None, 3, "")


def test_4455_veri_queue_polls_2_prints_the_queueing_line_once_the_last_2_polls_counts_grow(dispatch, monkeypatch):
    monkeypatch.setenv("VERI_QUEUE_POLLS", "2")
    world = FakeWorld({"waiters": 1}, {"waiters": 2}, {})

    code = dispatch.main(["--target", "2"], world=world)

    assert (code, world.waits, "".join(world.said)) == (
        None, 3, "queueing 2 waiting for T=8, 0 workers in use: a lower N would shorten the wait\n")


@pytest.mark.parametrize("value", ["1", "0", "two", "-3"])
def test_4455_a_veri_queue_polls_not_a_whole_number_of_at_least_2_exits_2_naming_it_before_any_poll(dispatch, monkeypatch, value):
    monkeypatch.setenv("VERI_QUEUE_POLLS", value)
    world = FakeWorld({"waiters": 1, "queue": ["12"]})

    code = dispatch.main(["--target", "2"], world=world)

    assert (code, world.launched, world.reads, "VERI_QUEUE_POLLS" in "".join(world.complained)) == (2, [], [], True)


def test_5463_an_empty_veri_queue_polls_falls_back_to_its_default_of_3_polls(dispatch, monkeypatch):
    monkeypatch.setenv("VERI_QUEUE_POLLS", "")
    world = FakeWorld({"waiters": 1}, {"waiters": 2}, {"waiters": 3}, {})

    code = dispatch.main(["--target", "2"], world=world)

    assert (code, world.complained, world.waits, "".join(world.said)) == (
        None, [], 4, "queueing 3 waiting for T=8, 0 workers in use: a lower N would shorten the wait\n")


@pytest.mark.parametrize("name", ["VERI_DISPATCH_RETRY_SLEEP", "VERI_DISPATCH_TRANSIENT_BOUND"])
def test_5463_a_set_but_empty_retry_sleep_or_transient_bound_exits_2_naming_it_before_any_poll(dispatch, monkeypatch, name):
    monkeypatch.setenv(name, "")
    world = FakeWorld({"queue": ["12"]})

    code = dispatch.main(["--target", "1"], world=world)

    assert (code, world.said, world.complained, world.reads, world.launched) == (
        2, [], [f"dispatch.sh: {name} must be a whole number of seconds\n"], [], [])


@pytest.mark.parametrize("name, value, must_be", [
    ("VERI_QUEUE_POLLS", "1", "a whole number of at least 2"),
    ("VERI_CONDUCTOR_TEST_WORKERS", "0", "a whole number of at least 1")])
def test_5463_a_refused_queue_polls_or_test_workers_names_what_it_must_be(dispatch, monkeypatch, name, value, must_be):
    monkeypatch.setenv(name, value)
    world = FakeWorld({"queue": ["12"]})

    code = dispatch.main(["--target", "1"], world=world)

    assert (code, world.complained, world.launched) == (2, [f"dispatch.sh: {name} must be {must_be}\n"], [])


def test_5463_a_retry_sleep_of_non_ascii_digits_is_accepted_and_the_target_is_used(dispatch, monkeypatch):
    monkeypatch.setenv("VERI_DISPATCH_RETRY_SLEEP", "\u0663")
    world = FakeWorld({"queue": ["12"]})

    code = dispatch.main(["--target", "1"], world=world)

    assert (code, world.complained, world.launched) == (None, [], ["12"])


def test_5463_an_unreadable_role_state_stops_dispatch_at_once_on_its_one_stderr_line(dispatch):
    world = FakeWorld({"queue": ["12"]}, unreadable=True)

    code = dispatch.main([], world=world)

    assert (code, world.said, world.complained, world.reads, world.waits, world.launched) == (
        2, [], ["dispatch.sh: cannot read /main/.tdd/role-dev.state\n"], [], 0, [])


def test_5463_an_empty_release_parks_interval_falls_back_to_its_default_of_300_seconds(dispatch, monkeypatch):
    monkeypatch.setenv("VERI_RELEASE_PARKS_INTERVAL", "")
    world = FakeWorld({"clock": 1000}, {"clock": 1299}, {"clock": 1300})

    code = dispatch.main(["--target", "0"], world=world)

    assert (code, world.complained, len(world.parks_released)) == (None, [], 2)


def test_5463_a_release_parks_interval_of_non_ascii_digits_exits_2_naming_it_before_any_poll(dispatch, monkeypatch):
    monkeypatch.setenv("VERI_RELEASE_PARKS_INTERVAL", "\u0663\u0660\u0660")
    world = FakeWorld({"queue": ["12"]})

    code = dispatch.main(["--target", "1"], world=world)

    assert (code, world.said, world.complained, world.reads, world.launched) == (
        2, [], ["dispatch.sh: VERI_RELEASE_PARKS_INTERVAL must be a whole number of seconds\n"], [], [])


def test_4455_a_restarted_dispatch_continues_the_waiter_counts_dispatch_notified_holds_and_keeps_its_other_lines(dispatch):
    quiet = FakeWorld({"waiters": 1}, {"waiters": 1}, notified=["t-lowered 1700000000", "logged 0"])
    dispatch.main(["--target", "2"], world=quiet)
    restarted = FakeWorld({"waiters": 3}, notified=quiet.notified_lines)

    code = dispatch.main(["--target", "2"], world=restarted)

    assert (quiet.notified_lines, code, "".join(restarted.said)) == (
        ["t-lowered 1700000000", "logged 0", "queue 1 1"], None,
        "queueing 3 waiting for T=8, 0 workers in use: a lower N would shorten the wait\n")


def test_4455_the_real_world_keeps_dispatch_notified_in_the_main_working_trees_tdd_and_reads_back_what_it_recorded(dispatch, monkeypatch, tmp_path):
    (tmp_path / ".tdd").mkdir()
    monkeypatch.setattr(dispatch.layout, "main_tree", lambda **_: str(tmp_path))
    world = dispatch.World()

    before = world.notified()
    world.record_notified(["t-lowered 1700000000", "queue 2 3"])

    assert (before, (tmp_path / ".tdd" / "dispatch-notified").read_text(), world.notified()) == (
        [], "t-lowered 1700000000\nqueue 2 3\n", ["t-lowered 1700000000", "queue 2 3"])


def test_4455_the_real_world_with_no_main_working_tree_neither_reads_nor_writes_a_tdd_dispatch_notified_under_the_current_directory(dispatch, monkeypatch, tmp_path):
    (tmp_path / ".tdd").mkdir()
    relative = tmp_path / ".tdd" / "dispatch-notified"
    relative.write_text("queue 5 6\n")
    monkeypatch.chdir(tmp_path)
    monkeypatch.setattr(dispatch.layout, "main_tree", lambda **_: "")
    world = dispatch.World()

    world.record_notified(["queue 2 3"])

    assert (world.notified(), relative.read_text()) == ([], "queue 5 6\n")


def test_4455_once_printed_the_queueing_line_is_not_printed_again_by_a_restarted_dispatch_until_a_poll_counts_no_waiter(dispatch):
    first = FakeWorld({"waiters": 1}, {"waiters": 2}, {"waiters": 3})
    dispatch.main(["--target", "2"], world=first)
    growing = FakeWorld({"waiters": 4}, {"waiters": 5}, notified=first.notified_lines)
    dispatch.main(["--target", "2"], world=growing)
    drained = FakeWorld({"waiters": 0}, {"waiters": 1}, {"waiters": 2}, {"waiters": 3}, {}, notified=growing.notified_lines)

    code = dispatch.main(["--target", "2"], world=drained)

    assert (len(first.said), growing.said, code, drained.waits, len(drained.said)) == (1, [], None, 5, 1)


def test_4455_the_real_world_counts_only_waiter_entries_alive_under_their_start_time_never_core_wait_events_or_wait_markers(dispatch, monkeypatch, tmp_path, fake_processes):
    started = {os.getpid(): "Wed Nov 18 08:00:00 2026", os.getppid(): "Wed Nov 18 07:00:00 2026"}
    fake_processes.answers({"ps -o lstart= -p %d" % pid: (0, text + "\n", "") for pid, text in started.items()}, default=(1, "", ""), exact=True)
    waiters = tmp_path / "waiters"
    waiters.mkdir()
    (waiters / str(os.getppid())).write_text("2\nWed Nov 18 07:00:00 2026\n")
    (waiters / str(os.getpid())).write_text("2\nMon Jan  5 00:00:00 2015\n")
    (waiters / "99999999").write_text("2\nWed Nov 18 07:00:00 2026\n")
    legs = tmp_path / "legs"
    legs.mkdir()
    (tmp_path / "legs-full.lock.wait-1").write_text("%d\nWed Nov 18 08:00:00 2026\n" % os.getpid())
    (tmp_path / ".tdd").mkdir()
    (tmp_path / ".tdd" / "events.jsonl").write_text('{"event": "core-wait", "seconds": "0"}\n' * 5)
    monkeypatch.chdir(tmp_path)
    monkeypatch.setenv("VERI_PYTEST_WAITERS", str(waiters))
    monkeypatch.setenv("VERI_PYTEST_LEGS", str(legs))

    assert (dispatch.World().waiting(), sorted(os.listdir(waiters))) == (1, [str(os.getppid())])


def test_4455_the_real_worlds_test_budget_is_the_legs_t_and_the_workers_live_registered_legs_hold_never_a_waiters(dispatch, monkeypatch, tmp_path, fake_processes):
    fake_processes.answers({"ps -o lstart= -p %d" % os.getppid(): (0, "Wed Nov 18 07:00:00 2026\n", "")}, default=(1, "", ""), exact=True)
    legs, waiters = tmp_path / "legs", tmp_path / "waiters"
    legs.mkdir()
    waiters.mkdir()
    (legs / str(os.getppid())).write_text("6\nWed Nov 18 07:00:00 2026\n")
    (waiters / str(os.getppid())).write_text("2\nWed Nov 18 07:00:00 2026\n")
    (tmp_path / "ceiling").write_text("8\n2026-11-19\n")
    monkeypatch.setenv("VERI_PYTEST_LEGS", str(legs))
    monkeypatch.setenv("VERI_PYTEST_WAITERS", str(waiters))
    monkeypatch.setenv("VERI_TEST_CEILING_FILE", str(tmp_path / "ceiling"))

    assert dispatch.World().test_budget() == (8, 6)


def test_4527_a_live_runs_test_stretch_event_prints_the_stretched_line_after_that_polls_launch_and_keeps_watching(dispatch):
    world = FakeWorld({"live": ["7"], "queue": ["15"], "stretches": {"7": [("fast", "9", "3")]}},
                      notified=["logged 0", "queue 0"])

    code = dispatch.main(["--target", "2"], world=world)

    assert (code, world.launched, world.waits, "".join(world.said), world.notified_lines) == (
        None, ["15"], 1, "stretched 7 fast 9s, idle 3s\n", ["logged 0", "queue 0 0", "stretched 7 fast"])


def test_4456_a_run_and_tier_already_reported_prints_nothing_while_its_other_tier_and_another_run_each_print_once(dispatch):
    stretches = {"7": [("fast", "9", "3"), ("fast", "12", "3"), ("all", "30", "10")], "8": [("fast", "8", "3")]}
    notified, results = ["stretched 7 fast"], []
    for _ in range(3):
        world = FakeWorld({"live": ["7", "8"], "stretches": stretches}, notified=notified)
        results.append((dispatch.main(["--target", "2"], world=world), "".join(world.said)))
        notified = world.notified_lines

    assert results == [(None, "stretched 7 all 30s, idle 10s\n"), (None, "stretched 8 fast 8s, idle 3s\n"), (None, "")]


def test_4456_a_run_that_is_not_live_is_never_asked_for_its_stretches(dispatch):
    world = FakeWorld({"live": ["7"], "stretches": {"8": [("fast", "9", "3")]}})

    code = dispatch.main(["--target", "2"], world=world)

    assert (code, "".join(world.said), [key for key in world.reads if key[0] == "stretches"]) == (
        None, "", [("stretches", 0)])


def test_4456_the_real_world_reads_a_runs_test_stretch_events_from_its_worktrees_journal_skipping_unreadable_lines(dispatch, monkeypatch, tmp_path):
    monkeypatch.setattr(dispatch.layout, "main_tree", lambda **_: str(tmp_path))
    journal = dispatch.event_log.path(dispatch.run_dir("7"))
    os.makedirs(os.path.dirname(journal))
    with open(journal, "w") as f:
        f.write('{"event": "test-run", "tier": "fast"}\nnot json\n'
                '{"event": "test-stretch", "tier": "all", "seconds": "30", "idle": "10"}\n')

    assert (dispatch.World().stretches("7"), dispatch.World().stretches("8")) == ([("all", "30", "10")], [])
