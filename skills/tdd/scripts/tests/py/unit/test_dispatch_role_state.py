"""In-process cases for veri/dispatch.py: n, timed-n and override lines read from the role-dev state file."""
import importlib
from datetime import datetime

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


def test_main_with_no_target_and_an_unreadable_role_dev_state_exits_2_naming_the_file_and_launches_nothing(
        run_cli, dispatch, monkeypatch, tmp_path):
    (tmp_path / ".tdd" / "role-dev.state").mkdir(parents=True)
    launches = []
    monkeypatch.setattr(dispatch.layout, "main_tree", lambda **_: str(tmp_path))
    monkeypatch.setattr(dispatch, "launch", launches.append)
    code, out, err = run_cli(dispatch, [])
    assert (code, out, launches) == (2, "", [])
    assert str(tmp_path / ".tdd" / "role-dev.state") in err


def test_main_with_max_and_no_target_and_an_unreadable_role_dev_state_exits_2_naming_the_file_and_launches_nothing(
        run_cli, dispatch, monkeypatch, tmp_path):
    (tmp_path / ".tdd" / "role-dev.state").mkdir(parents=True)
    launches = []
    monkeypatch.setattr(dispatch.layout, "main_tree", lambda **_: str(tmp_path))
    monkeypatch.setattr(dispatch, "launch", launches.append)
    code, out, err = run_cli(dispatch, ["--max", "100"])
    assert (code, out, launches) == (2, "", [])
    assert str(tmp_path / ".tdd" / "role-dev.state") in err


def test_main_with_no_target_exits_2_on_no_n_line_when_the_role_dev_state_file_vanishes_after_the_readability_check_issue_3708(
        run_cli, dispatch, monkeypatch, tmp_path):
    (tmp_path / ".tdd").mkdir()
    (tmp_path / ".tdd" / "role-dev.state").write_text("n=1\n")
    launches = []
    monkeypatch.setattr(dispatch.layout, "main_tree", lambda **_: str(tmp_path))
    monkeypatch.setattr(dispatch.role_state, "read_lines", lambda role, lane=None: None)
    monkeypatch.setattr(dispatch, "live_conductors", lambda: [], raising=False)
    monkeypatch.setattr(dispatch, "queued_merges", lambda: [], raising=False)
    monkeypatch.setattr(dispatch, "solvable_issues", lambda: [], raising=False)
    monkeypatch.setattr(dispatch, "launch", launches.append)
    code, out, err = run_cli(dispatch, [])
    assert (code, out, launches) == (2, "", [])
    assert "no n= line" in err


def test_main_with_max_and_no_target_takes_n_from_the_role_dev_state_last_n_line_re_read_each_poll(dispatch):
    one = {"live": ["5"], "queue": ["12", "15"], "role_state": ["n=1"]}
    two = {"live": ["5"], "queue": ["12", "15"], "role_state": ["n=1", "n=2"]}
    full = {"live": ["5", "12"], "queue": ["15"], "role_state": ["n=1", "n=2"]}
    world = FakeWorld(one, two, full, full, full)

    code = dispatch.main(["--max", "100"], world=world)

    assert (code, world.launched) == (3, ["12"])


def test_main_with_max_and_no_target_launches_the_issue_a_role_dev_state_override_names_before_the_first_solvable_issue(dispatch):
    state = ["n=2", "override dev-1 2026-11-07T10:00:00 take #15 first"]
    full = {"live": ["5", "15"], "queue": ["12"], "role_state": state}
    world = FakeWorld({"live": ["5"], "queue": ["12", "15"], "role_state": state}, full, full)

    code = dispatch.main(["--max", "100"], world=world)

    assert (code, world.launched) == (3, ["15"])


@pytest.mark.parametrize("argv", [["--target", "1", "--max", "100"], ["--max", "100", "--target", "1"]], ids=["target-first", "max-first"])
def test_main_with_target_and_max_takes_n_from_target_not_from_the_role_dev_state_n_line(dispatch, argv):
    before = {"live": [], "queue": ["12", "15"], "role_state": ["n=3"]}
    after = {"live": ["12"], "queue": ["15"], "role_state": ["n=3"]}
    world = FakeWorld(before, after, after, after)

    code = dispatch.main(argv, world=world)

    assert (code, world.launched) == (3, ["12"])


def test_main_with_no_target_applies_the_n_a_wait_changed_in_role_dev_state_at_the_second_slot_decision(dispatch):
    world = FakeWorld({"live": ["5"], "queue": ["12"], "role_state": ["n=1"]},
                      {"live": ["5"], "queue": ["12"], "role_state": ["n=1", "n=2"]})

    dispatch.main([], world=world)

    assert (world.launched, world.waits) == (["12"], 2)


def test_main_with_no_target_applies_the_n_of_a_role_dev_state_timed_n_change_whose_expiry_has_not_passed(dispatch):
    lines = ["n=1", "timed-n dev-1 2026-11-07T10:00:00 2 until 2026-11-07T11:00:00"]
    world = FakeWorld({"live": ["5"], "queue": ["12"], "role_state": lines,
                       "clock": datetime(2026, 11, 7, 10, 30).timestamp()})

    dispatch.main([], world=world)

    assert world.launched == ["12"]


def test_main_with_no_target_keeps_the_n_line_in_force_once_a_role_dev_state_timed_n_change_has_expired(dispatch):
    lines = ["n=1", "timed-n dev-1 2026-11-07T10:00:00 2 until 2026-11-07T11:00:00"]

    def decide(at):
        world = FakeWorld({"live": ["5"], "queue": ["12"], "role_state": lines, "clock": at.timestamp()})
        dispatch.main([], world=world)
        return world.launched

    assert (decide(datetime(2026, 11, 7, 10, 30)), decide(datetime(2026, 11, 7, 11, 30))) == (["12"], [])


def test_main_with_no_target_does_not_apply_an_expired_role_dev_state_timed_n_change_lowering_the_n_line(dispatch):
    lines = ["n=2", "timed-n dev-1 2026-11-07T10:00:00 1 until 2026-11-07T11:00:00"]
    world = FakeWorld({"live": ["5"], "queue": ["12"], "role_state": lines,
                       "clock": datetime(2026, 11, 7, 11, 30).timestamp()})

    dispatch.main([], world=world)

    assert world.launched == ["12"]


def test_main_with_no_target_launches_the_issue_a_role_dev_state_override_names_before_the_first_solvable_issue(dispatch):
    world = FakeWorld({"queue": ["12", "15"], "role_state": ["n=1", "override dev-1 2026-11-07T10:00:00 take #15 first"]})

    dispatch.main([], world=world)

    assert world.launched == ["15"]


def test_main_with_no_target_ignores_a_role_dev_state_override_naming_an_issue_not_among_the_solvable_ones_and_launches_the_next_override_issue(
        dispatch):
    world = FakeWorld({"queue": ["12", "15"],
                       "role_state": ["n=1",
                                      "override dev-1 2026-11-07T10:00:00 take #99 first",
                                      "override dev-2 2026-11-07T10:01:00 take #15 first"]})

    dispatch.main([], world=world)

    assert world.launched == ["15"]


def _fake_one_pass(monkeypatch, dispatch, tmp_path, state, solvable, launches):
    (tmp_path / ".tdd").mkdir()
    (tmp_path / ".tdd" / "role-dev.state").write_text(state)

    def wait():
        raise _StopWaiting

    monkeypatch.setattr(dispatch.layout, "main_tree", lambda **_: str(tmp_path))
    monkeypatch.setattr(dispatch, "now", lambda: "2026-11-07T10:30:00", raising=False)
    monkeypatch.setattr(dispatch, "live_conductors", lambda: [], raising=False)
    monkeypatch.setattr(dispatch, "queued_merges", lambda: [], raising=False)
    monkeypatch.setattr(dispatch, "solvable_issues", lambda: solvable, raising=False)
    monkeypatch.setattr(dispatch, "launch", launches.append, raising=False)
    monkeypatch.setattr(dispatch, "wait", wait, raising=False)


def test_main_with_no_target_and_an_override_line_of_fewer_than_4_fields_exits_2_naming_the_line_and_launches_nothing(
        dispatch):
    world = FakeWorld({"queue": ["12"]}, role_state=["n=1", "override dev-1 2026-11-07T10:00:00"])

    code = dispatch.main([], world=world)

    assert (code, world.said, world.launched) == (2, [], [])
    assert "override dev-1 2026-11-07T10:00:00" in "".join(world.complained)


def test_prioritize_moves_an_issue_two_override_lines_name_to_the_front_once(dispatch):
    lines = ["n=2", "override dev-1 2026-11-07T10:00:00 take #15 first", "override dev-2 2026-11-07T10:01:00 take #12 next",
             "override dev-3 2026-11-07T10:02:00 take #15 again"]
    assert dispatch.prioritize(["20", "12", "15"], lines) == ["12", "15", "20"]


def test_main_with_no_target_and_a_role_dev_state_file_that_exists_but_is_unreadable_exits_2_naming_the_file_and_launches_nothing(
        run_cli, dispatch, monkeypatch, tmp_path):
    (tmp_path / ".tdd").mkdir()
    (tmp_path / ".tdd" / "role-dev.state").write_text("n=1\n")
    launches = []
    monkeypatch.setattr(dispatch.layout, "main_tree", lambda **_: str(tmp_path))
    monkeypatch.setattr(dispatch.os, "access", lambda path, mode: False)
    monkeypatch.setattr(dispatch, "launch", launches.append)
    code, out, err = run_cli(dispatch, [])
    assert (code, out, launches) == (2, "", [])
    assert str(tmp_path / ".tdd" / "role-dev.state") in err


def test_main_with_no_target_and_a_role_dev_state_file_with_no_n_line_exits_2_naming_the_file_and_launches_nothing(
        dispatch):
    world = FakeWorld({"queue": ["12"]}, role_state=["override dev-1 2026-11-07T10:00:00 take #12 first"],
                      role_state_file="/main/.tdd/role-dev.state")

    code = dispatch.main([], world=world)

    err = "".join(world.complained)
    assert (code, world.said, world.launched) == (2, [], [])
    assert "no n= line" in err
    assert "/main/.tdd/role-dev.state" in err


def test_main_with_no_target_and_a_malformed_timed_n_line_exits_2_naming_the_line_and_launches_nothing(dispatch):
    world = FakeWorld({"queue": ["12"]}, role_state=["n=1", "timed-n dev-1 2026-11-07T10:00:00"])

    code = dispatch.main([], world=world)

    err = "".join(world.complained)
    assert (code, world.said, world.launched) == (2, [], [])
    assert "malformed timed-n line" in err
    assert "timed-n dev-1 2026-11-07T10:00:00" in err


def test_main_with_no_target_under_a_lane_label_reads_that_lanes_role_dev_state_not_the_unlaned_file(
        run_cli, monkeypatch, tmp_path, dispatch):
    launches = []
    _fake_one_pass(monkeypatch, dispatch, tmp_path, "n=0\n", ["12", "15"], launches)
    (tmp_path / ".tdd" / "role-dev-mu.state").write_text("n=1\noverride dev-1 2026-11-07T10:00:00 take #15 first\n")
    monkeypatch.setenv("VERI_LABEL", "ready-for-agent:mu")
    code, out, err = run_cli(dispatch, [])
    assert launches == ["15"]


def test_main_with_no_target_under_a_lane_label_and_no_state_file_for_that_lane_exits_2_naming_the_lane_file(
        run_cli, monkeypatch, tmp_path, dispatch):
    launches = []
    _fake_one_pass(monkeypatch, dispatch, tmp_path, "n=1\n", ["12"], launches)
    monkeypatch.setenv("VERI_LABEL", "ready-for-agent:mu")
    code, out, err = run_cli(dispatch, [])
    assert (code, out, launches) == (2, "", [])
    assert str(tmp_path / ".tdd" / "role-dev-mu.state") in err


def test_main_with_no_target_and_a_non_numeric_n_line_exits_2_naming_the_line_and_launches_nothing(dispatch):
    world = FakeWorld({"queue": ["12"]}, role_state=["n=two"])

    code = dispatch.main([], world=world)

    assert (code, world.said, world.launched) == (2, [], [])
    assert "malformed n line: n=two" in "".join(world.complained)


def test_issue_4465_main_with_no_target_reads_a_role_dev_state_file_holding_a_resetter_line_ignoring_it(
        dispatch, monkeypatch, tmp_path):
    (tmp_path / ".tdd").mkdir()
    (tmp_path / ".tdd" / "role-dev.state").write_text("n=1\nresetter=sess-old\n")
    monkeypatch.setattr(dispatch.role_state.run_dir, "main_tree", lambda **_: str(tmp_path))

    class FileWorld(FakeWorld):
        def role_state(self):
            return dispatch.World.role_state(self)

    world = FileWorld({"queue": ["12"]})

    dispatch.main([], world=world)

    assert (world.launched, world.complained) == (["12"], [])
