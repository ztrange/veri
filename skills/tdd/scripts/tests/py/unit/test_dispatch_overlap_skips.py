"""In-process cases for veri/dispatch.py: an issue overlapping an open run draft PR is skipped, and the queue blocked line."""
import importlib
import json

import pytest
from dispatch_support import (
    _REAL,
    _overlap_case,
    _serve_pulls,
    _StopWaiting,
    every_issue_open,  # noqa: F401
    no_open_run_prs,  # noqa: F401
    no_release_of_ready_parks,  # noqa: F401
    no_unfaked_process_listing,  # noqa: F401
    target_repo_o_r,  # noqa: F401
)
from veri import github_issues, github_pulls

from dispatch_world import FakeWorld

_OVERLAP = ("skills/tdd/scripts/veri/dispatch.py", "https://github.com/o/r/pull/90")


@pytest.fixture
def dispatch():
    return importlib.import_module("veri.dispatch")


def test_main_skips_a_solvable_issue_naming_a_path_an_open_run_draft_pr_changes_and_launches_the_next_without_overlap_issue_3478(
        dispatch):
    world = FakeWorld({"queue": ["12", "15"], "overlaps": {"12": _OVERLAP}})

    dispatch.main(["--target", "1"], world=world)

    assert world.launched == ["15"]


def test_main_launches_an_issue_skipped_for_overlap_at_a_later_pass_once_no_open_run_draft_pr_changes_its_paths_issue_3478(
        dispatch):
    world = FakeWorld({"queue": ["12", "15"], "overlaps": {"12": _OVERLAP}}, {"queue": ["12"]})

    dispatch.main(["--target", "2"], world=world)

    assert world.launched_at_wait == [["15"], ["15", "12"]]


def test_main_launches_nothing_and_keeps_waiting_never_reporting_queue_empty_when_every_solvable_issue_overlaps_issue_3478(
        dispatch):
    tick = {"queue": ["12", "15"], "overlaps": {"12": _OVERLAP, "15": ("skills/tdd/SCRIPTS.md", _OVERLAP[1])}}
    world = FakeWorld(tick, tick, notified=["queue-blocked https://github.com/o/r/pull/90"])

    dispatch.main(["--target", "1"], world=world)

    assert (world.launched, world.waits, "queue-empty" in "".join(world.said)) == ([], 2, False)


def test_main_prints_a_skip_line_once_per_issue_pr_and_path_for_the_life_of_the_process_not_on_every_pass_issue_3478(
        dispatch):
    tick = {"queue": ["12"], "overlaps": {"12": _OVERLAP}}
    world = FakeWorld(tick, tick, tick, notified=["queue-blocked https://github.com/o/r/pull/90"])

    dispatch.main(["--target", "1"], world=world)

    assert "".join(world.said) == "skip 12 skills/tdd/scripts/veri/dispatch.py https://github.com/o/r/pull/90\n"


def test_main_while_every_solvable_issue_overlaps_reads_each_issue_body_once_each_pr_diff_once_per_head_sha_and_the_pr_list_once_per_poll_window_issue_3478(
        monkeypatch, tmp_path, dispatch):
    times = [0, 10, 70, 80, 140]
    listed, diffed, viewed = [], [], []
    _, waits = _overlap_case(
        monkeypatch, tmp_path, dispatch, lambda: ["12", "15"], {}, _REAL["run_pr_paths"], waits_before_stop=len(times),
        notified=["queue-blocked https://github.com/o/r/pull/90"])
    monkeypatch.setattr(dispatch, "issue_paths", _REAL["issue_paths"])
    monkeypatch.setattr(dispatch, "clock", lambda: times[len(waits)])

    def open_prs(fields, **extra):
        listed.append(1)
        return [{"number": 90, "url": "https://github.com/o/r/pull/90", "isCrossRepository": False, "isDraft": True,
                 "headRefName": "tdd/80-other", "headRefOid": "bbb" if times[len(waits)] >= 140 else "aaa"}]

    def diff(number):
        diffed.append(number)
        return ["skills/tdd/scripts/veri/dispatch.py", "skills/tdd/scripts/veri/dispatch_reads.py"]

    def view(issue, field):
        viewed.append(issue)
        return {"12": "Touches `skills/tdd/scripts/veri/dispatch.py`.", "15": "Edits `skills/tdd/scripts/veri/dispatch_reads.py`.",
                "80": "Runs other work.\n"}[issue]

    _serve_pulls(monkeypatch, dispatch, open_prs)
    monkeypatch.setattr(github_pulls, "gh_pr_diff_names", diff)
    monkeypatch.setattr(dispatch.github, "gh_issue_view", view)

    with pytest.raises(_StopWaiting):
        dispatch.main(["--target", "1"])

    assert (len(listed), diffed, viewed.count("12"), viewed.count("15")) == (3, [90, 90], 1, 1)


def test_main_prints_no_second_skip_line_for_the_same_overlap_seen_again_after_the_poll_hold_expires_issue_3478(
        dispatch):
    held = {"queue": ["12"], "overlaps": {"12": _OVERLAP}}
    world = FakeWorld({**held, "clock": 0}, {**held, "clock": 70}, {**held, "clock": 140}, notified=["queue-blocked https://github.com/o/r/pull/90"])

    dispatch.main(["--target", "1"], world=world)

    assert ([index for key, index in world.reads if key == "queue"], "".join(world.said)) == (
        [0, 1, 2], "skip 12 skills/tdd/scripts/veri/dispatch.py https://github.com/o/r/pull/90\n")


def test_main_launches_an_issue_naming_a_path_only_a_parked_run_draft_pr_changes_while_a_non_parked_draft_pr_still_skips_issue_3545(
        monkeypatch, capsys, tmp_path, dispatch):
    parked, other = "https://github.com/o/r/pull/90", "https://github.com/o/r/pull/91"
    launches, _ = _overlap_case(
        monkeypatch, tmp_path, dispatch, lambda: ["15", "12"],
        {"12": ["skills/tdd/SCRIPTS.md"], "15": ["skills/tdd/scripts/veri/status.py"]},
        _REAL["run_pr_paths"])
    _serve_pulls(monkeypatch, dispatch, lambda fields, **extra: [
        {"number": 90, "url": parked, "isCrossRepository": False, "isDraft": True, "headRefName": "tdd/80-parked", "headRefOid": "a1",
         "labels": [{"name": "parked"}]},
        {"number": 91, "url": other, "isCrossRepository": False, "isDraft": True, "headRefName": "tdd/81-live", "headRefOid": "b2",
         "labels": []}])
    diffs = {90: ["skills/tdd/SCRIPTS.md"], 91: ["skills/tdd/scripts/veri/status.py"]}
    monkeypatch.setattr(github_pulls, "gh_pr_diff_names", lambda number: diffs[number])
    monkeypatch.setattr(dispatch.github, "gh_issue_view", lambda issue, field: "Live work.\n")

    with pytest.raises(_StopWaiting):
        dispatch.main(["--target", "1"])

    assert (launches, capsys.readouterr().out) == (["12"], f"skip 15 skills/tdd/scripts/veri/status.py {other}\n")


def test_main_launches_an_issue_naming_a_path_only_an_unlabelled_run_draft_pr_changes_when_that_prs_issue_is_labelled_parked_issue_4641(
        monkeypatch, capsys, tmp_path, dispatch):
    launches, _ = _overlap_case(
        monkeypatch, tmp_path, dispatch, lambda: ["12"], {"12": ["skills/tdd/SCRIPTS.md"]}, _REAL["run_pr_paths"])
    monkeypatch.setattr(dispatch, "parked_issues", _REAL["parked_issues"], raising=False)
    _serve_pulls(monkeypatch, dispatch, lambda fields, **extra: [
        {"number": 90, "url": "https://github.com/o/r/pull/90", "isCrossRepository": False, "isDraft": True,
         "headRefName": "tdd/80-parked", "headRefOid": "a1", "labels": []}])
    monkeypatch.setattr(github_pulls, "gh_pr_diff_names", lambda number: ["skills/tdd/SCRIPTS.md"])
    monkeypatch.setattr(github_issues, "gh_issue_list",
                        lambda *args, **kwargs: json.dumps([{"number": 80}] if "parked" in args else []))

    with pytest.raises(_StopWaiting):
        dispatch.main(["--target", "1"])

    assert (launches, capsys.readouterr().out) == (["12"], "")


def test_main_still_skips_an_issue_naming_a_path_an_unlabelled_run_draft_pr_changes_when_another_issue_is_parked_issue_4641(
        monkeypatch, capsys, tmp_path, dispatch):
    url = "https://github.com/o/r/pull/90"
    launches, _ = _overlap_case(
        monkeypatch, tmp_path, dispatch, lambda: ["12"], {"12": ["skills/tdd/scripts/veri/dispatch_reads.py"]}, _REAL["run_pr_paths"])
    monkeypatch.setattr(dispatch, "parked_issues", _REAL["parked_issues"], raising=False)
    _serve_pulls(monkeypatch, dispatch, lambda fields, **extra: [
        {"number": 90, "url": url, "isCrossRepository": False, "isDraft": True,
         "headRefName": "tdd/80-live", "headRefOid": "a1", "labels": []}])
    monkeypatch.setattr(github_pulls, "gh_pr_diff_names", lambda number: ["skills/tdd/scripts/veri/dispatch_reads.py"])
    monkeypatch.setattr(dispatch.github, "gh_issue_view", lambda issue, field: "Live work.\n")
    monkeypatch.setattr(github_issues, "gh_issue_list",
                        lambda *args, **kwargs: json.dumps([{"number": 81}] if "parked" in args else []))

    code = dispatch.main(["--target", "1"])

    assert (code, launches, capsys.readouterr().out) == (
        0, [], f"skip 12 skills/tdd/scripts/veri/dispatch_reads.py {url}\nqueue-blocked {url}\n")


def test_main_prints_one_queue_blocked_line_naming_each_blocking_pr_when_every_solvable_issue_overlaps_and_no_run_is_live_issue_4641(
        dispatch):
    first, second = "https://github.com/o/r/pull/91", "https://github.com/o/r/pull/90"
    world = FakeWorld({"queue": ["12", "15"], "overlaps": {"12": ("a.py", first), "15": ("b.py", second)}})

    code = dispatch.main(["--target", "1"], world=world)

    assert (code, world.launched, "".join(world.said)) == (
        0, [], f"skip 12 a.py {first}\nskip 15 b.py {second}\nqueue-blocked {second} {first}\n")


def test_a_new_queue_blocked_line_ends_the_watch_with_exit_0_and_a_recorded_set_keeps_it_watching_issue_4641(dispatch):
    # vdev reads dispatch's lines only when a closing line ends the watch; with no run live nothing else would end it.
    url = "https://github.com/o/r/pull/90"
    blocked = {"queue": ["12"], "overlaps": {"12": ("a.py", url)}}
    first = FakeWorld(blocked, blocked)
    first_code = dispatch.main(["--target", "1"], world=first)
    restarted = FakeWorld(blocked, blocked, notified=first.notified_lines)

    restarted_code = dispatch.main(["--target", "1"], world=restarted)

    assert (first_code, first.waits, "".join(first.said), restarted_code, restarted.waits, "".join(restarted.said)) == (
        0, 0, f"skip 12 a.py {url}\nqueue-blocked {url}\n", None, 2, f"skip 12 a.py {url}\n")


def test_a_restarted_dispatch_prints_no_queue_blocked_line_for_the_set_dispatch_notified_records_and_keeps_its_other_lines_issue_4641(
        dispatch):
    url = "https://github.com/o/r/pull/90"
    blocked = {"queue": ["12"], "overlaps": {"12": ("a.py", url)}}
    first = FakeWorld(blocked, notified=["t-lowered 1700000000"])
    dispatch.main(["--target", "1"], world=first)
    restarted = FakeWorld(blocked, notified=first.notified_lines)

    dispatch.main(["--target", "1"], world=restarted)

    assert ("".join(first.said), "".join(restarted.said), "t-lowered 1700000000" in restarted.notified_lines) == (
        f"skip 12 a.py {url}\nqueue-blocked {url}\n", f"skip 12 a.py {url}\n", True)


def test_main_prints_no_queue_blocked_line_while_a_conductor_is_live_and_every_solvable_issue_overlaps_its_draft_pr_issue_4641(
        dispatch):
    url = "https://github.com/o/r/pull/90"
    world = FakeWorld({"live": ["80"], "queue": ["12"], "overlaps": {"12": ("a.py", url)}})

    code = dispatch.main(["--target", "2"], world=world)

    assert (code, world.launched, "".join(world.said),
            [line for line in world.notified_lines if line.startswith("queue-blocked ")]) == (
        None, [], f"skip 12 a.py {url}\n", [])


def test_a_queue_blocked_set_seen_again_after_another_set_prints_again_and_the_file_keeps_one_queue_blocked_line_issue_4641(
        dispatch):
    first, second = "https://github.com/o/r/pull/90", "https://github.com/o/r/pull/91"
    notified, said = [], []
    for url in (first, second, first):
        world = FakeWorld({"queue": ["12"], "overlaps": {"12": ("a.py", url)}}, notified=notified)
        dispatch.main(["--target", "1"], world=world)
        notified = world.notified_lines
        said += [text for text in world.said if text.startswith("queue-blocked ")]

    assert (said, [line for line in notified if line.startswith("queue-blocked ")]) == (
        [f"queue-blocked {first}\n", f"queue-blocked {second}\n", f"queue-blocked {first}\n"],
        [f"queue-blocked {first}"])


def test_the_overlap_guard_asks_its_one_open_pr_list_read_for_the_labels_field_the_parked_check_reads_issue_3545(
        monkeypatch, dispatch):
    asked = []

    def open_prs(fields, **extra):
        asked.append(fields.split(","))
        return []

    _serve_pulls(monkeypatch, dispatch, open_prs)
    monkeypatch.setattr(dispatch, "_reads", {})

    _REAL["run_pr_paths"]()

    assert len(asked) == 1 and "labels" in asked[0]


def test_main_reads_an_empty_queue_once_per_overlap_poll_interval_with_a_free_slot_and_one_live_conductor_issue_3748(
        monkeypatch, dispatch):
    monkeypatch.delenv("VERI_DISPATCH_OVERLAP_POLL", raising=False)
    world = FakeWorld(*({"live": ["5"], "queue": [], "clock": 1000 + 10 * poll} for poll in range(7)))

    dispatch.main(["--target", "2"], world=world)

    assert [1000 + 10 * index for key, index in world.reads if key == "queue"] == [1000, 1060]
