"""In-process cases for veri/dispatch.py: a lowering of T on record, its lines and what it does to n."""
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


LOWERING = (1700000600, 6, 4, "tests/a.py::test_x,tests/b.py::test_y")


def test_4527_a_poll_finding_a_lowering_on_record_prints_the_t_lowered_line_keeps_watching_and_records_its_time(dispatch):
    world = FakeWorld({"lowering": LOWERING, "queue": ["15"]}, notified=["logged 0", "queue 1"])

    code = dispatch.main(["--target", "2"], world=world)

    assert (code, world.launched, world.waits, "".join(world.said), world.notified_lines) == (
        None, ["15"], 1, "t-lowered 6 4 tests/a.py::test_x,tests/b.py::test_y\n", ["logged 0", "queue 1 0", "t-lowered 1700000600"])


def test_4454_a_restarted_dispatch_never_prints_a_lowering_it_already_reported(dispatch):
    first = FakeWorld({"lowering": LOWERING})
    dispatch.main(["--target", "2"], world=first)
    restarted = FakeWorld({"lowering": LOWERING}, {"lowering": LOWERING}, notified=first.notified_lines)

    code = dispatch.main(["--target", "2"], world=restarted)

    assert (code, restarted.waits, "".join(restarted.said)) == (None, 2, "")


def test_4454_a_lowering_newer_than_the_last_reported_is_printed(dispatch):
    world = FakeWorld({"lowering": (1700001300, 4, 2, "tests/c.py::test_z,tests/a.py::test_x")},
                      notified=["logged 0", "t-lowered 1700000600"])

    code = dispatch.main(["--target", "2"], world=world)

    assert (code, "".join(world.said), world.notified_lines) == (
        None, "t-lowered 4 2 tests/c.py::test_z,tests/a.py::test_x\n", ["logged 0", "queue 0", "t-lowered 1700001300"])


def test_4527_over_further_polls_of_an_unchanged_world_the_queueing_stretched_and_t_lowered_lines_each_appear_once(dispatch):
    world = FakeWorld(*[{"live": ["7"], "waiters": waiters, "stretches": {"7": [("fast", "9", "3")]}, "lowering": LOWERING}
                        for waiters in (1, 2, 3, 3, 3, 3)])

    code = dispatch.main(["--target", "1"], world=world)

    assert (code, world.waits, world.said) == (None, 6, [
        "stretched 7 fast 9s, idle 3s\n", "t-lowered 6 4 tests/a.py::test_x,tests/b.py::test_y\n",
        "queueing 3 waiting for T=8, 0 workers in use: a lower N would shorten the wait\n"])


@pytest.mark.parametrize("held, expected", [
    ("4\n1700000600\n6\ntests/a.py::test_x,tests/b.py::test_y\n", (1700000600, 6, 4, "tests/a.py::test_x,tests/b.py::test_y")),
    ("4\n1700000600\n", None), ("", None), (None, None)], ids=["whole", "no-old-or-cases", "empty", "absent"])
def test_4454_the_real_worlds_lowering_is_the_load_files_time_old_t_new_t_and_cases_or_none(dispatch, held, expected):
    if held is not None:
        with open(os.environ["VERI_TEST_LOAD_FILE"], "w") as f:
            f.write(held)

    assert dispatch.World().lowering() == expected


FLOOR_LOWERING = (1700000600, 2, 2, "tests/a.py::test_x,tests/b.py::test_y")


def test_4806_a_lowering_from_t_2_lowers_a_numeric_n_of_3_to_2_records_a_veri_load_message_and_prints_n_lowered(dispatch):
    world = FakeWorld({"lowering": FLOOR_LOWERING, "live": ["7"], "alive": ["7"]}, role_state=["n=3"])

    code = dispatch.main([], world=world)

    written = world.role_state_written[-1] if world.role_state_written else []
    message = [line for line in written if line.startswith("message ")]
    assert (code, "".join(world.said), written[:2], len(message)) == (
        None, "t-lowered 2 2 tests/a.py::test_x,tests/b.py::test_y\n"
              "n-lowered 3 2 tests/a.py::test_x,tests/b.py::test_y\n", ["n=3", "n=2"], 1)
    assert all(word in message[0] for word in ("veri (load)", " 3 ", " 2 ", "tests/a.py::test_x,tests/b.py::test_y"))


def test_4806_with_n_1_a_lowering_from_t_2_writes_no_n_line_and_prints_no_n_lowered(dispatch):
    world = FakeWorld({"lowering": FLOOR_LOWERING, "live": ["7"], "alive": ["7"]}, role_state=["n=1"])

    code = dispatch.main([], world=world)

    assert (code, "".join(world.said), world.role_state_written) == (
        None, "t-lowered 2 2 tests/a.py::test_x,tests/b.py::test_y\n", [])


def test_4806_a_lowering_from_t_above_2_prints_t_lowered_and_leaves_n_unchanged(dispatch):
    world = FakeWorld({"lowering": LOWERING, "live": ["7"], "alive": ["7"]}, role_state=["n=3"])

    code = dispatch.main([], world=world)

    assert (code, "".join(world.said), world.role_state_written) == (
        None, "t-lowered 6 4 tests/a.py::test_x,tests/b.py::test_y\n", [])


def test_4806_the_same_lowering_record_seen_on_a_second_poll_lowers_nothing_more(dispatch):
    tick = {"lowering": FLOOR_LOWERING, "live": ["7"], "alive": ["7"]}
    world = FakeWorld(tick, tick, tick, role_state=["n=3"])

    code = dispatch.main([], world=world)

    assert (code, world.waits, [lines[-2] for lines in world.role_state_written], "".join(world.said).count("n-lowered")) == (
        None, 3, ["n=2"], 1)


def test_4806_a_lowering_over_an_unexpired_timed_n_of_4_records_n_3_and_expires_it_so_the_next_target_is_3(dispatch):
    timed = "timed-n 1 2026-11-27T10:00:00 4 until 2099-01-01T00:00:00"
    world = FakeWorld({"lowering": FLOOR_LOWERING, "live": ["7"], "alive": ["7"]}, role_state=["n=2", timed])

    state, _ = dispatch.step(dispatch.State(0, follows_role_state=True), world)
    world.wait()
    state, code = dispatch.step(state, world)

    written = world.role_state_written[-1]
    assert (code, state.target, timed in written, written[:2]) == (None, 3, False, ["n=2", "n=3"])


def test_4806_a_lowering_deletes_every_unexpired_timed_n_so_an_earlier_one_below_the_new_n_never_takes_over(dispatch):
    low = "timed-n 1 2026-11-27T10:00:00 1 until 2099-01-01T00:00:00"
    high = "timed-n 2 2026-11-27T10:05:00 4 until 2099-01-01T00:00:00"
    world = FakeWorld({"lowering": FLOOR_LOWERING, "live": ["7"], "alive": ["7"]}, role_state=["n=5", low, high])

    state, _ = dispatch.step(dispatch.State(0, follows_role_state=True), world)
    world.wait()
    state, code = dispatch.step(state, world)

    written = world.role_state_written[-1]
    assert (code, state.target, low in written, high in written, written[:2]) == (None, 3, False, False, ["n=5", "n=3"])


def test_4806_a_lowering_keeps_an_already_expired_timed_n_line(dispatch):
    gone = "timed-n 1 2026-11-27T10:00:00 6 until 2000-01-01T00:00:00"
    world = FakeWorld({"lowering": FLOOR_LOWERING, "live": ["7"], "alive": ["7"],
                       "clock": datetime(2026, 11, 27, 12).timestamp()}, role_state=["n=3", gone])

    state, code = dispatch.step(dispatch.State(0, follows_role_state=True), world)

    assert (code, world.role_state_written[-1][:3]) == (None, ["n=3", gone, "n=2"])


def test_4806_a_lowering_keeps_a_timed_n_line_whose_expiry_is_exactly_now(dispatch):
    edge = "timed-n 1 2026-11-27T10:00:00 6 until 2026-11-27T12:00:00"
    world = FakeWorld({"lowering": FLOOR_LOWERING, "live": ["7"], "alive": ["7"],
                       "clock": datetime(2026, 11, 27, 12).timestamp()}, role_state=["n=3", edge])

    state, code = dispatch.step(dispatch.State(0, follows_role_state=True), world)

    assert (code, world.role_state_written[-1][:3]) == (None, ["n=3", edge, "n=2"])


def test_4806_under_n_auto_with_an_unexpired_timed_n_of_3_a_lowering_from_t_2_keeps_the_lanes_auto(dispatch):
    timed = "timed-n 1 2026-11-27T10:00:00 3 until 2099-01-01T00:00:00"
    world = FakeWorld({"lowering": FLOOR_LOWERING, "live": ["7"], "alive": ["7"]}, role_state=["n=auto", timed])

    state, code = dispatch.step(dispatch.State(0, follows_role_state=True), world)

    assert (code, world.role_state_written, [line for line in world.said if line.startswith("n-lowered")]) == (
        None, [], [])


def test_4806_a_role_state_gone_malformed_at_lowering_time_records_and_prints_nothing(dispatch):
    world = FakeWorld({"lowering": FLOOR_LOWERING, "live": ["7"], "alive": ["7"]}, role_state=["n=3"])
    reads = []

    def role_state():
        reads.append(1)
        return ["n=3"] if len(reads) == 1 else ["n=3", "timed-n 1 2026-11-27T10:00:00 oops"]
    world.role_state = role_state

    state, code = dispatch.step(dispatch.State(0, follows_role_state=True), world)

    recorded = [line for line in world.notified_lines if line.startswith(dispatch.LOWERED_LINE)]
    assert (len(reads) > 1, world.said, recorded, world.role_state_written) == (True, [], [], [])


def test_4806_after_the_lowering_with_live_3_and_n_2_dispatch_launches_nothing_until_live_is_below_2(dispatch):
    three = {"live": ["7", "8", "9"], "alive": ["7", "8", "9"], "queue": ["12"], "lowering": FLOOR_LOWERING}
    two = {**three, "live": ["7", "8"], "alive": ["7", "8"], "no_worktree": ["9"], "closing": {"9": "done 9 https://github.com/o/r/pull/9"}}
    first = FakeWorld(three, three, role_state=["n=3"])
    dispatch.main([], world=first)
    second = FakeWorld(two, two, role_state=first.role_state_lines, notified=first.notified_lines)
    dispatch.main([], world=second)
    third = FakeWorld({**three, "live": ["7"], "alive": ["7"]}, role_state=first.role_state_lines,
                      notified=second.notified_lines)
    dispatch.main([], world=third)

    assert (first.launched, first.waits, second.launched, third.launched) == ([], 2, [], ["12"])


def test_4806_under_n_auto_a_lowering_from_t_2_changes_no_role_state(dispatch):
    tick = {"lowering": FLOOR_LOWERING, "live": ["5"], "alive": ["5"], "queue": ["12"], "budget": (8, 2), "w_other": 2}

    code, target, world = _auto_poll(dispatch, tick)

    assert (code, target, world.role_state_written, [line for line in world.said if line.startswith("n-lowered")]) == (
        None, 2, [], [])


def test_4806_under_target_a_lowering_from_t_2_changes_no_role_state(dispatch):
    world = FakeWorld({"lowering": FLOOR_LOWERING, "live": ["7"], "alive": ["7"]}, role_state=["n=3"])

    code = dispatch.main(["--target", "3"], world=world)

    assert (code, "".join(world.said), world.role_state_written) == (
        None, "t-lowered 2 2 tests/a.py::test_x,tests/b.py::test_y\n", [])


def test_4806_the_real_world_writes_the_lanes_role_state_file_whole(dispatch, monkeypatch, tmp_path):
    monkeypatch.setattr(dispatch.layout, "main_tree", lambda **_: str(tmp_path))
    monkeypatch.setenv("VERI_LABEL", "ready-for-agent:mu")

    (tmp_path / ".tdd").mkdir()
    (tmp_path / ".tdd" / "role-dev-mu.state").write_text("n=9\n")

    dispatch.World().write_role_state(["n=3", "n=2"])

    assert ((tmp_path / ".tdd" / "role-dev-mu.state").read_text(), dispatch.World().role_state()) == (
        "n=3\nn=2\n", ["n=3", "n=2"])
