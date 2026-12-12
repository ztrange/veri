"""dispatch_exits and dispatch_advice guards the move out of dispatch.py carried untested, driven on a FakeWorld."""
import importlib

import pytest

from dispatch_world import FakeWorld

FLOOR_LOWERING = (1700000600, 2, 2, "tests/a.py::test_x,tests/b.py::test_y")


@pytest.fixture
def dispatch():
    return importlib.import_module("veri.dispatch")


@pytest.fixture
def exits():
    return importlib.import_module("veri.dispatch_exits")


@pytest.fixture
def advice(dispatch):
    return importlib.import_module("veri.dispatch_advice")


def test_an_exited_line_whose_launch_count_is_not_a_number_never_reports_the_exit_and_never_raises(exits):
    world = FakeWorld({}, logged=["7"], notified=["exited 7 x"])

    assert exits.reported("7", world) is False


def test_a_line_that_is_not_an_exited_line_never_reports_an_exit_even_when_it_names_the_issue_and_a_count(exits):
    world = FakeWorld({}, logged=[], notified=["queue 7 1"])

    assert exits.reported("7", world) is False


def test_a_seen_run_with_no_worktree_and_no_conductor_leaves_the_pending_list_without_the_issue(exits):
    state = importlib.import_module("veri.dispatch").State(target=1)
    state.seen = ["7"]
    state.logged = []
    state.pending = ["7", "8"]
    world = FakeWorld({"no_worktree": ["7"]})

    code = exits.exits(state, world, [])

    assert (code, state.pending, state.absent) == (None, ["8"], ["7"])


def test_a_run_launched_twice_in_the_log_is_read_back_once(exits):
    world = FakeWorld({}, logged=["7", "7", "8"], notified=["logged 0"])

    assert exits.logged_runs(world) == ["7", "8"]


def test_a_closing_line_records_the_conductor_identity_read_from_the_world_when_the_state_has_none(dispatch, exits):
    state = dispatch.State(target=1)
    state.seen = ["7"]
    state.logged = []
    world = FakeWorld({"closing": {"7": "bail 7"}, "conductors": {"7": "42@100"}}, logged=["7"], notified=["logged 0"])

    code = exits.exits(state, world, [])

    assert (code, world.said, world.notified_lines) == (0, ["bail 7\n"], ["logged 0", "exited 7 1 42@100"])


def test_a_lowering_from_t_2_under_n_auto_prints_t_lowered_only_and_never_writes_the_role_state(dispatch, advice):
    state = dispatch.State(target=3, follows_role_state=True)
    state.auto = True
    world = FakeWorld({"lowering": FLOOR_LOWERING}, role_state=["n=3"])

    advice.lowered(state, world)

    assert (world.said, world.role_state_written) == (["t-lowered 2 2 tests/a.py::test_x,tests/b.py::test_y\n"], [])


def test_the_n_lowered_message_reads_in_full_naming_both_ns_the_cases_and_the_floor_of_t(dispatch, advice):
    state = dispatch.State(target=3, follows_role_state=True)
    world = FakeWorld({"lowering": FLOOR_LOWERING}, role_state=["n=3"])

    advice.lowered(state, world)

    message = [line for line in world.role_state_written[-1] if line.startswith("message ")]
    assert len(message) == 1 and message[0].endswith(
        "veri (load) lowered N from 3 to 2 after tests/a.py::test_x,tests/b.py::test_y timed out with T at its floor of 2")


def test_5463_queueing_is_printed_once_per_queue_not_again_when_it_grows_after_a_flat_spell(dispatch):
    world = FakeWorld({"waiters": 1}, {"waiters": 2}, {"waiters": 3}, {"waiters": 3}, {"waiters": 3}, {"waiters": 3},
                      {"waiters": 4}, {"waiters": 5})

    dispatch.main(["--target", "2"], world=world)

    assert "".join(world.said).count("queueing") == 1


def test_5463_a_notified_queue_line_holding_a_non_number_word_ignores_that_word(dispatch):
    world = FakeWorld({"waiters": 3}, notified=["queue x 1 2"])

    code = dispatch.main(["--target", "2"], world=world)

    assert (code, "".join(world.said), world.notified_lines) == (
        None, "queueing 3 waiting for T=8, 0 workers in use: a lower N would shorten the wait\n",
        ["logged 0", "queue 1 2 3", "queue-notified"])


def test_5463_queueing_compares_the_newest_count_with_the_oldest_not_with_the_one_before(dispatch):
    world = FakeWorld({"waiters": 1}, {"waiters": 3}, {"waiters": 2})

    dispatch.main(["--target", "2"], world=world)

    assert world.said == ["queueing 2 waiting for T=8, 0 workers in use: a lower N would shorten the wait\n"]


def test_5463_one_waiter_keeps_the_notified_mark_so_a_restarted_dispatch_does_not_print_queueing_again(dispatch):
    first = FakeWorld({"waiters": 1}, {"waiters": 2}, {"waiters": 3})
    dispatch.main(["--target", "2"], world=first)
    restarted = FakeWorld({"waiters": 1}, {"waiters": 2}, {"waiters": 3}, notified=first.notified_lines)

    dispatch.main(["--target", "2"], world=restarted)

    assert (len(first.said), restarted.said) == (1, [])


def test_5463_queueing_reads_only_the_last_veri_queue_polls_counts(dispatch, monkeypatch):
    monkeypatch.setenv("VERI_QUEUE_POLLS", "2")
    world = FakeWorld({"waiters": 3}, {"waiters": 1}, {"waiters": 2})

    dispatch.main(["--target", "2"], world=world)

    assert world.said == ["queueing 2 waiting for T=8, 0 workers in use: a lower N would shorten the wait\n"]


def test_5463_the_queue_counts_are_read_from_the_queue_line_even_after_the_queue_notified_mark(dispatch):
    world = FakeWorld({"waiters": 3}, notified=["queue-notified", "queue 1 2"])

    dispatch.main(["--target", "2"], world=world)

    assert (world.said, world.notified_lines) == ([], ["logged 0", "queue 1 2 3", "queue-notified"])
