"""In-process cases for veri/dispatch.py: the target under n=auto and the lane's test budget need."""
import importlib
import os
from datetime import datetime

import pytest
from dispatch_support import (
    _auto_poll,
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


@pytest.mark.parametrize("d, target, live, need", [(None, 3, ["5"], 6), ("3", 2, ["5", "6", "7", "8"], 12), (None, 0, [], 0)])
def test_4453_dispatch_writes_its_lanes_need_max_of_n_and_its_live_conductors_times_d_at_every_poll(dispatch, monkeypatch, d, target, live, need):
    if d:
        monkeypatch.setenv("VERI_CONDUCTOR_TEST_WORKERS", d)
    world = FakeWorld({"live": live, "alive": live}, {"live": live, "alive": live})

    dispatch.main(["--target", str(target)], world=world)

    assert world.budget_written == [need, need]


def test_4453_the_real_worlds_test_budget_write_is_its_lanes_entry_named_for_the_main_working_tree(dispatch, monkeypatch, tmp_path):
    import hashlib
    monkeypatch.setenv("VERI_LABEL", "ready-for-agent:mu")
    monkeypatch.setattr(dispatch.layout, "main_tree", lambda missing=None: str(tmp_path))
    monkeypatch.setattr(dispatch.budget_entries.time, "time", lambda: 1000.0)

    dispatch.World().write_test_budget(6)

    name = "mu@" + hashlib.sha256(os.path.realpath(str(tmp_path)).encode()).hexdigest()[:16]
    root = os.environ["VERI_TEST_BUDGET_DIR"]
    assert {entry: open(os.path.join(root, entry)).read() for entry in os.listdir(root)} == {name: "6\n4600\n"}


@pytest.mark.parametrize("budget, w_other, live, queue, target", [
    ((4, 3), 3, [], ["12", "13"], 1),
    ((8, 2), 2, [], ["12", "13", "14", "15"], 3),
    ((8, 2), 2, ["5"], ["12"], 2),
], ids=["t-minus-w-other-below-d-gives-1", "room-for-3-gives-3", "a-queue-of-1-caps-at-live-plus-1"])
def test_4805_under_n_auto_dispatch_sets_the_target_floor_t_minus_w_other_over_d_at_least_1_at_most_live_plus_the_queue(
        dispatch, budget, w_other, live, queue, target):
    code, found, world = _auto_poll(dispatch, {"live": live, "alive": live, "queue": queue, "budget": budget,
                                               "w_other": w_other})

    assert (code, found, world.complained) == (None, target, [])


def test_4805_under_n_auto_dispatch_launches_up_to_the_target_t_leaves_and_no_further(dispatch):
    queue = ["12", "13", "14", "15"]
    ticks = [{"live": queue[:k], "alive": queue[:k], "queue": queue[k:], "budget": (8, 2), "w_other": 2} for k in range(5)]
    world = FakeWorld(*ticks, role_state=["n=auto"])

    code = dispatch.main([], world=world)

    assert (code, world.launched) == (None, ["12", "13", "14"])


def test_4805_under_n_auto_a_restart_in_flight_holds_the_slot_the_queue_cap_leaves_so_nothing_launches(dispatch):
    tick = {"queue": ["12"], "restarting": ["7"], "worktrees": ["7"], "budget": (8, 2), "w_other": 2}

    code, target, world = _auto_poll(dispatch, tick)

    assert (code, target, world.launched) == (None, 1, [])


def test_4805_a_numeric_n_line_after_n_auto_sets_dispatchs_target_to_the_number(dispatch):
    tick = {"queue": ["12", "13", "14", "15"], "budget": (8, 2), "w_other": 2}

    code, target, world = _auto_poll(dispatch, tick, role_state=["n=auto", "n=2"])

    assert (code, target) == (None, 2)


def test_4805_an_unexpired_timed_n_wins_over_n_auto(dispatch):
    lines = ["n=auto", "timed-n 1 2026-11-07T10:00:00 5 until 2026-11-07T11:00:00"]
    tick = {"queue": ["12"], "budget": (4, 3), "w_other": 3, "clock": datetime(2026, 11, 7, 10, 30).timestamp()}

    code, target, world = _auto_poll(dispatch, tick, role_state=lines)

    assert (code, target, world.budget_written) == (None, 5, [10])


@pytest.mark.parametrize("n, need", [("auto", 10), ("3", 6)], ids=["auto-writes-c", "numeric-writes-max-n-live-times-d"])
def test_4805_with_n_auto_dispatch_writes_the_lanes_need_as_c_and_with_a_numeric_n_as_max_n_live_times_d(dispatch, n, need):
    _, _, world = _auto_poll(dispatch, {"live": ["5"], "alive": ["5"], "capacity": 10, "budget": (6, 0)},
                             role_state=["n=" + n])

    assert world.budget_written == [need]


def test_4805_the_real_worlds_w_other_is_leg_registry_other_workers_over_the_legs_directory_and_its_c_the_capacity(dispatch, monkeypatch, tmp_path):
    import leg_registry
    monkeypatch.setenv("VERI_PYTEST_LEGS", str(tmp_path / "legs"))
    monkeypatch.setattr(leg_registry, "other_workers", lambda legs: {str(tmp_path / "legs"): 7}[legs])
    with open(os.environ["VERI_TEST_CEILING_FILE"], "w") as f:
        f.write("10\n2026-11-19\n")

    assert (dispatch.World().other_workers(), dispatch.World().capacity()) == (7, 10)
