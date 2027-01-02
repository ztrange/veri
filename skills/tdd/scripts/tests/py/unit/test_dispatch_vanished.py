"""In-process cases for veri/dispatch.py: a run with no worktree is vanished only after its grace wait."""
import importlib

import pytest
from dispatch_support import (
    _tick,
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


def test_main_does_not_exit_2_vanished_and_keeps_watching_when_the_worktree_and_conductor_are_back_after_the_grace_wait_issue_3635(
        dispatch):
    world = FakeWorld(_tick(["7"]), _tick([]), _tick([]), _tick(["7"], gone=False), _tick(["7"], gone=False),
                      _tick(["7"], gone=False))

    code = dispatch.main(["--target", "1"], world=world)

    assert (code, world.said, world.complained) == (None, [], [])


@pytest.mark.parametrize("ticks, expected", [
    ([_tick(["7"]), _tick([]), _tick([]), _tick([], gone=False), _tick([], gone=False)],
     (0, ["done 7 https://github.com/o/r/pull/9\n"], [])),
    ([_tick(["7"]), _tick([]), _tick([]), _tick(["7"])],
     (2, [], ["run 7 vanished: no worktree left behind\n"])),
    ([_tick(["7"]), _tick([]), _tick([]), _tick([], gone=False), _tick([]), _tick([]), _tick([], gone=False)],
     (None, [], [])),
], ids=["worktree-back-conductor-gone", "conductor-live-worktree-absent", "recovered-then-gone-again"])
def test_main_exits_2_vanished_after_the_grace_wait_only_while_the_worktree_stays_absent_and_regrants_grace_after_recovery_issue_3635(
        dispatch, ticks, expected):
    world = FakeWorld(*ticks)

    code = dispatch.main(["--target", "1"], world=world)

    assert (code, world.said, world.complained) == expected


def test_main_does_not_exit_2_vanished_and_keeps_watching_across_polls_while_the_run_conductor_process_is_alive_in_preflight_with_no_worktree_issue_3693(
        dispatch):
    world = FakeWorld(_tick(["7"]), *(_tick([], alive=["7"]) for _ in range(7)))

    code = dispatch.main(["--target", "1"], world=world)

    assert (code, world.said, world.complained) == (None, [], [])


def test_main_launches_nothing_at_target_1_while_a_seen_run_is_in_preflight_with_its_conductor_process_alive_and_no_worktree_issue_3693(
        dispatch):
    world = FakeWorld(_tick(["7"]), *(_tick([], alive=["7"]) for _ in range(3)))

    dispatch.main(["--target", "1"], world=world)

    assert world.launched == []


def test_main_counts_a_preflight_run_as_one_held_slot_across_five_polls_so_every_poll_still_launches_at_target_3_issue_3693(
        dispatch):
    queue = ["12", "15", "18", "21", "24", "27"]
    world = FakeWorld({**_tick(["7"]), "queue": queue},
                      *({**_tick([], alive=["7"]), "queue": queue[polls:]} for polls in range(1, 5)))

    dispatch.main(["--target", "3"], world=world)

    assert world.launched == ["12", "15", "18", "21", "24"]


def test_main_still_exits_2_vanished_across_consecutive_polls_when_no_worktree_exists_and_no_run_conductor_process_is_alive_issue_3693(
        dispatch):
    world = FakeWorld(_tick(["7"]), *(_tick([]) for _ in range(7)))

    code = dispatch.main(["--target", "1"], world=world)

    assert (code, world.said, world.complained) == (2, [], ["run 7 vanished: no worktree left behind\n"])


def test_main_still_exits_2_vanished_across_consecutive_polls_when_no_worktree_exists_and_only_another_issues_conductor_process_is_alive_issue_3693(
        dispatch):
    world = FakeWorld(_tick(["7"]), *(_tick([], alive=["9"]) for _ in range(7)))

    code = dispatch.main(["--target", "1"], world=world)

    assert (code, world.said, world.complained) == (2, [], ["run 7 vanished: no worktree left behind\n"])


def test_main_exits_2_vanished_only_after_two_fresh_absent_polls_when_the_run_conductor_process_was_alive_in_preflight_between_absences_issue_3693(
        dispatch):
    world = FakeWorld(_tick(["7"]), _tick([]), _tick([], alive=["7"]), _tick([]), _tick([]), _tick([]))

    code = dispatch.main(["--target", "1"], world=world)

    polls = [read for read in world.reads if read[0] == "live"]
    assert (code, len(polls), world.said, world.complained) == (
        2, 5, [], ["run 7 vanished: no worktree left behind\n"])


def test_main_does_not_exit_or_report_vanished_when_a_run_with_no_worktree_is_absent_once_live_again_then_absent_once_more_issue_3345(
        dispatch):
    world = FakeWorld(_tick(["7"]), _tick([]), _tick(["7"]), _tick([]))

    code = dispatch.main(["--target", "1"], world=world)

    assert (code, world.said, world.complained) == (None, [], [])
