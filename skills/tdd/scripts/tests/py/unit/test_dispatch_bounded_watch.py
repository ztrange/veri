"""In-process cases for veri/dispatch.py: a watch bounded by --max."""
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


def test_main_with_max_exits_3_printing_nothing_once_that_many_seconds_pass_with_no_closing_line_and_launches_and_signals_nothing(
        dispatch):
    steady = {"live": ["5"], "queue": ["12"]}
    world = FakeWorld(steady, steady, steady, steady, steady)

    code = dispatch.main(["--target", "1", "--max", "100"], world=world)

    assert (code, "".join(world.said), "".join(world.complained), world.launched) == (3, "", "", [])


def test_main_with_max_ends_with_a_closing_line_reached_before_the_deadline_and_its_exit_code_not_the_bounded_exit_3(
        dispatch):
    world = FakeWorld(_tick(["7"], gone=False), _tick([], gone=False), _tick([], gone=False))

    code = dispatch.main(["--target", "1", "--max", "1000"], world=world)

    assert (code, "".join(world.said)) == (0, "done 7 https://github.com/o/r/pull/9\n")


def test_main_with_max_reports_in_a_later_call_the_closing_line_of_a_run_the_earlier_call_launched_that_ended_in_between(
        dispatch):
    earlier = FakeWorld({"queue": ["7"]}, *({"live": ["7"], "queue": []} for _ in range(3)))
    assert dispatch.main(["--target", "1", "--max", "100"], world=earlier) == 3

    later = FakeWorld(_tick([], gone=False), notified=earlier.notified_lines, logged=earlier.logged)
    code = dispatch.main(["--target", "1", "--max", "100"], world=later)

    assert (earlier.launched, code, "".join(later.said)) == (["7"], 0, "done 7 https://github.com/o/r/pull/9\n")


def test_main_with_max_reports_stalled_in_the_call_where_the_silence_summed_across_consecutive_max_calls_reaches_the_window(
        monkeypatch, dispatch):
    monkeypatch.setenv("VERI_DISPATCH_STALL", "100")
    run = {"live": ["7"], "queue": ["12"], "activity": {"7": 1000}}
    first = FakeWorld({**run, "clock": 1000}, {**run, "clock": 1030}, {**run, "clock": 1060}, {**run, "clock": 1060},
                      logged=("7",), notified=("logged 0",))
    assert dispatch.main(["--target", "1", "--max", "60"], world=first) == 3

    second = FakeWorld({**run, "clock": 1060}, {**run, "clock": 1100}, {**run, "clock": 1120},
                       {**run, "clock": 1120}, notified=first.notified_lines, logged=first.logged)
    code = dispatch.main(["--target", "1", "--max", "60"], world=second)

    assert (code, "".join(first.said), "".join(second.said)) == (0, "", "stalled 7\n")


def test_main_with_max_prints_no_stalled_line_while_the_silence_summed_across_consecutive_max_calls_is_under_the_window(
        monkeypatch, dispatch):
    monkeypatch.setenv("VERI_DISPATCH_STALL", "100")
    run = {"live": ["7"], "queue": ["12"], "activity": {"7": 1000}}
    first = FakeWorld({**run, "clock": 1000}, {**run, "clock": 1030}, {**run, "clock": 1060}, {**run, "clock": 1060},
                      logged=("7",), notified=("logged 0",))
    assert dispatch.main(["--target", "1", "--max", "60"], world=first) == 3

    second = FakeWorld({**run, "clock": 1060}, {**run, "clock": 1070}, {**run, "clock": 1080},
                       {**run, "clock": 1080}, notified=first.notified_lines, logged=first.logged)
    code = dispatch.main(["--target", "1", "--max", "20"], world=second)

    assert (code, "".join(first.said), "".join(second.said)) == (3, "", "")


def test_main_with_max_after_a_call_that_ended_on_stalled_counts_the_silence_from_its_own_start_and_prints_no_second_stalled_line(
        monkeypatch, dispatch):
    monkeypatch.setenv("VERI_DISPATCH_STALL", "100")
    run = {"live": ["7"], "queue": ["12"], "activity": {"7": 1000}}
    first = FakeWorld({**run, "clock": 1000}, {**run, "clock": 1030}, {**run, "clock": 1060}, {**run, "clock": 1060},
                      logged=("7",), notified=("logged 0",))
    assert dispatch.main(["--target", "1", "--max", "60"], world=first) == 3
    second = FakeWorld({**run, "clock": 1060}, {**run, "clock": 1100}, {**run, "clock": 1120},
                       {**run, "clock": 1120}, notified=first.notified_lines, logged=first.logged)
    assert dispatch.main(["--target", "1", "--max", "60"], world=second) == 0

    third = FakeWorld({**run, "clock": 1120}, {**run, "clock": 1130}, {**run, "clock": 1140},
                      {**run, "clock": 1140}, notified=second.notified_lines, logged=second.logged)
    code = dispatch.main(["--target", "1", "--max", "20"], world=third)

    assert (code, "".join(third.said)) == (3, "")
