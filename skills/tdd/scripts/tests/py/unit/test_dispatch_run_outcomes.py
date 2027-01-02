"""In-process cases for veri/dispatch.py: the exit line a run's last trusted comment decides."""
import importlib
import json

import pytest
from dispatch_support import (
    _OWNER,
    _StopWaiting,
    every_issue_open,  # noqa: F401
    no_open_run_prs,  # noqa: F401
    no_release_of_ready_parks,  # noqa: F401
    no_unfaked_process_listing,  # noqa: F401
    target_repo_o_r,  # noqa: F401
)

from dispatch_world import FakeWorld
from gh_login import answer_user


@pytest.fixture
def dispatch():
    return importlib.import_module("veri.dispatch")


def test_main_prints_done_with_the_pr_url_from_the_last_comment_heading_and_exits_0_when_a_live_conductor_exits(
        monkeypatch, capsys, tmp_path, dispatch):
    (tmp_path / ".tdd" / "wt" / "7").mkdir(parents=True)
    lives = [["7"], []]
    waits = []

    def wait():
        waits.append(1)
        if len(waits) == 2:
            raise _StopWaiting

    monkeypatch.setattr(dispatch.layout, "main_tree", lambda **_: str(tmp_path))
    monkeypatch.setattr(dispatch, "live_conductors", lambda: lives.pop(0) if len(lives) > 1 else lives[0], raising=False)
    monkeypatch.setattr(dispatch, "queued_merges", lambda: [], raising=False)
    monkeypatch.setattr(dispatch, "solvable_issues", lambda: ["12"], raising=False)
    monkeypatch.setattr(dispatch, "launch", lambda issue: None, raising=False)
    monkeypatch.setattr(dispatch, "last_comment",
                        lambda issue: "### ✅ Done — https://github.com/o/r/pull/9\n\nbody", raising=False)
    monkeypatch.setattr(dispatch, "wait", wait, raising=False)

    try:
        code = dispatch.main(["--target", "1"])
    except _StopWaiting:
        code = None

    assert (code, capsys.readouterr().out) == (0, "done 7 https://github.com/o/r/pull/9\n")


def test_main_prints_bail_and_exits_0_when_a_live_conductor_exits_and_its_last_comment_is_a_bail(
        monkeypatch, capsys, tmp_path, dispatch):
    (tmp_path / ".tdd" / "wt" / "7").mkdir(parents=True)
    lives = [["7"], []]
    waits = []

    def wait():
        waits.append(1)
        if len(waits) == 2:
            raise _StopWaiting

    monkeypatch.setattr(dispatch.layout, "main_tree", lambda **_: str(tmp_path))
    monkeypatch.setattr(dispatch, "live_conductors", lambda: lives.pop(0) if len(lives) > 1 else lives[0], raising=False)
    monkeypatch.setattr(dispatch, "queued_merges", lambda: [], raising=False)
    monkeypatch.setattr(dispatch, "solvable_issues", lambda: ["12"], raising=False)
    monkeypatch.setattr(dispatch, "launch", lambda issue: None, raising=False)
    monkeypatch.setattr(dispatch, "last_comment", lambda issue: "### ⛔ Bailed\n\nbody", raising=False)
    monkeypatch.setattr(dispatch, "wait", wait, raising=False)

    try:
        code = dispatch.main(["--target", "1"])
    except _StopWaiting:
        code = None

    assert (code, capsys.readouterr().out) == (0, "bail 7\n")


def test_main_prints_silent_exit_and_exits_0_when_a_live_conductor_exits_and_its_last_comment_is_neither_done_nor_bailed(
        monkeypatch, capsys, tmp_path, dispatch):
    (tmp_path / ".tdd" / "wt" / "7").mkdir(parents=True)
    lives = [["7"], []]
    waits = []

    elapsed = [1000]

    def wait():
        waits.append(1)
        elapsed[0] += 31
        if len(waits) > 6:
            raise _StopWaiting

    monkeypatch.setattr(dispatch.layout, "main_tree", lambda **_: str(tmp_path))
    monkeypatch.setattr(dispatch, "clock", lambda: elapsed[0], raising=False)
    monkeypatch.setattr(dispatch, "live_conductors", lambda: lives.pop(0) if len(lives) > 1 else lives[0], raising=False)
    monkeypatch.setattr(dispatch, "queued_merges", lambda: [], raising=False)
    monkeypatch.setattr(dispatch, "solvable_issues", lambda: ["12"], raising=False)
    monkeypatch.setattr(dispatch, "launch", lambda issue: None, raising=False)
    monkeypatch.setattr(dispatch, "last_comment", lambda issue: "### 🔧 Working on it\n\nbody", raising=False)
    monkeypatch.setattr(dispatch, "comment_bodies",
                        lambda issue: ["Earlier note.", "### 🔧 Working on it\n\nbody"], raising=False)
    monkeypatch.setattr(dispatch, "wait", wait, raising=False)

    try:
        code = dispatch.main(["--target", "1"])
    except _StopWaiting:
        code = None

    assert (code, capsys.readouterr().out) == (0, "silent-exit 7\n")


def test_main_prints_silent_exit_and_exits_0_when_a_live_conductor_exits_and_its_issue_has_no_comments_issue_3418(
        monkeypatch, capsys, tmp_path, dispatch):
    (tmp_path / ".tdd" / "wt" / "7").mkdir(parents=True)
    lives = [["7"], []]
    waits = []

    elapsed = [1000]

    def wait():
        waits.append(1)
        elapsed[0] += 31
        if len(waits) > 6:
            raise _StopWaiting

    monkeypatch.setattr(dispatch.layout, "main_tree", lambda **_: str(tmp_path))
    monkeypatch.setattr(dispatch, "clock", lambda: elapsed[0], raising=False)
    monkeypatch.setattr(dispatch, "live_conductors", lambda: lives.pop(0) if len(lives) > 1 else lives[0], raising=False)
    monkeypatch.setattr(dispatch, "queued_merges", lambda: [], raising=False)
    monkeypatch.setattr(dispatch, "solvable_issues", lambda: ["12"], raising=False)
    monkeypatch.setattr(dispatch, "launch", lambda issue: None, raising=False)
    monkeypatch.setattr(dispatch.github, "gh_rest_list", lambda path, *a, **kw: "[]", raising=False)
    monkeypatch.setattr(dispatch, "wait", wait, raising=False)

    try:
        code = dispatch.main(["--target", "1"])
    except _StopWaiting:
        code = None
    except IndexError:
        code = "IndexError"

    assert (code, capsys.readouterr().out) == (0, "silent-exit 7\n")


def test_last_comment_returns_the_body_of_the_issues_last_comment_read_through_the_github_port_without_starting_a_gh_process(
        monkeypatch, dispatch):
    import json

    paths = []

    def gh_rest_list(path, *args):
        paths.append(path)
        return json.dumps([{**_OWNER, "body": "### 🔧 first"}, {**_OWNER, "body": "### ✅ Done https://x/pull/9"}])

    def no_process(*args, **kw):
        raise AssertionError("dispatch started a process of its own: %r" % (args,))

    monkeypatch.setattr(dispatch.github, "gh_rest_list", gh_rest_list, raising=False)
    monkeypatch.setattr(dispatch.subprocess, "run", no_process)

    assert dispatch.last_comment("12").strip() == "### ✅ Done https://x/pull/9"
    assert paths == ["repos/{owner}/{repo}/issues/12/comments?per_page=100"]


def test_exit_line_returns_bail_when_the_skill_drift_note_follows_the_bailed_comment_issue_3593(monkeypatch, dispatch):
    import json

    comments = [
        {**_OWNER, "body": "### ⛔ Bailed — green (process failure)\n\nbody"},
        {**_OWNER, "body": "Skill drift for the bail above:\n\n#### Skill drift since the pinned commit\n"},
    ]
    monkeypatch.setattr(dispatch.github, "gh_rest_list", lambda path, *args: json.dumps(comments), raising=False)

    assert dispatch.exit_line("3589") == "bail 3589"


def test_exit_line_returns_done_when_a_plain_follow_up_note_follows_the_done_comment_issue_3593(monkeypatch, dispatch):
    bodies = [
        "### ✅ Done — https://github.com/o/r/pull/77\n\nbody",
        "Thanks, follow-up note.",
    ]
    monkeypatch.setattr(dispatch, "comment_bodies", lambda issue: bodies, raising=False)
    monkeypatch.setattr(dispatch, "last_comment", lambda issue: bodies[-1], raising=False)

    assert dispatch.exit_line("3589") == "done 3589 https://github.com/o/r/pull/77"


def test_exit_line_returns_done_when_the_newest_done_comment_follows_an_older_bailed_comment_issue_3612(
    monkeypatch, dispatch
):
    bodies = [
        "### ⛔ Bailed — green (process failure)\n\nbody",
        "### ✅ Done — https://github.com/o/r/pull/77\n\nbody",
    ]
    monkeypatch.setattr(dispatch, "comment_bodies", lambda issue: bodies, raising=False)
    monkeypatch.setattr(dispatch, "last_comment", lambda issue: bodies[-1], raising=False)

    assert dispatch.exit_line("3589") == "done 3589 https://github.com/o/r/pull/77"


def test_main_waits_for_the_reset_and_reads_the_exit_comments_again_when_the_read_in_exit_line_is_rate_limited_with_a_403_issue_3747(
        monkeypatch, tmp_path, run_cli, dispatch):
    import json

    (tmp_path / ".tdd" / "wt" / "7").mkdir(parents=True)
    now = [1000]
    reset = 1025
    reads = []
    lives = [["7"], []]
    waits = []

    def gh_rest_list(path, *args):
        reads.append(now[0])
        if len(reads) == 1:
            raise dispatch.github.NoAnswer("", "gh: API rate limit exceeded for user ID 1. (HTTP 403)\n")
        return json.dumps([{**_OWNER, "body": "### ✅ Done — https://github.com/o/r/pull/9\n\nbody"}])

    def wait():
        waits.append(1)
        now[0] += 10
        if len(waits) > 20:
            raise _StopWaiting

    monkeypatch.setattr(dispatch.layout, "main_tree", lambda **_: str(tmp_path))
    monkeypatch.setattr(dispatch, "clock", lambda: now[0])
    monkeypatch.setattr(dispatch.time, "time", lambda: now[0])
    monkeypatch.setattr(dispatch.time, "sleep", lambda seconds: now.__setitem__(0, now[0] + seconds))
    monkeypatch.setattr(dispatch.github, "rate_limit_reset", lambda run=None: reset)
    monkeypatch.setattr(dispatch.github, "gh_rest_list", gh_rest_list)
    monkeypatch.setattr(dispatch, "live_conductors", lambda: lives.pop(0) if len(lives) > 1 else lives[0], raising=False)
    monkeypatch.setattr(dispatch, "queued_merges", lambda: [], raising=False)
    monkeypatch.setattr(dispatch, "solvable_issues", lambda: [], raising=False)
    monkeypatch.setattr(dispatch, "launch", lambda issue: None, raising=False)
    monkeypatch.setattr(dispatch, "wait", wait, raising=False)

    code, out, err = run_cli(dispatch, ["--target", "1"])

    assert (code, out, len(reads), reads[-1] >= reset, "NoAnswer" in err) == (
        0, "done 7 https://github.com/o/r/pull/9\n", 2, True, False)


def test_exit_line_raises_no_answer_after_one_read_and_waits_for_no_reset_when_the_comments_read_is_refused_without_a_rate_limit_issue_3747(
        monkeypatch, dispatch):
    reads = []
    sleeps = []

    def gh_rest_list(path, *args):
        reads.append(path)
        raise dispatch.github.NoAnswer("", "gh: Resource not accessible by integration (HTTP 403)\n")

    monkeypatch.setattr(dispatch.github, "gh_rest_list", gh_rest_list)
    monkeypatch.setattr(dispatch.github, "rate_limit_reset", lambda run=None: 10 ** 12)
    monkeypatch.setattr(dispatch.time, "sleep", lambda seconds: sleeps.append(seconds))

    with pytest.raises(dispatch.github.NoAnswer):
        dispatch.exit_line("7")

    assert (len(reads), sleeps) == (1, [])


def _authored(association, body, login="someone"):
    return {"author_association": association, "user": {"login": login}, "body": body}


def test_exit_line_skips_an_untrusted_done_comment_after_a_trusted_bailed_one_and_prints_bail_issue_3969(
        monkeypatch, dispatch):
    comments = [
        _authored("OWNER", "### ⛔ Bailed — green (process failure)\n\nbody", login="veri-operator"),
        _authored("NONE", "### ✅ Done — https://github.com/o/r/pull/666"),
    ]
    answer_user(monkeypatch, "veri-operator")
    monkeypatch.setattr(dispatch.github, "gh_rest_list", lambda path, *args: json.dumps(comments), raising=False)

    assert dispatch.exit_line("3969") == "bail 3969"


@pytest.mark.parametrize("outcome", ["### ✅ Done — https://github.com/o/r/pull/666", "### ⛔ Bailed — green"])
def test_exit_line_prints_silent_exit_when_the_only_outcome_comment_is_untrusted_issue_3969(monkeypatch, dispatch, outcome):
    comments = [
        _authored("OWNER", "### 🔧 Working on it\n\nbody", login="veri-operator"),
        _authored("MEMBER", outcome),
        _authored("NONE", "a stranger's note"),
    ]
    answer_user(monkeypatch, "veri-operator")
    monkeypatch.setattr(dispatch.github, "gh_rest_list", lambda path, *args: json.dumps(comments), raising=False)

    assert dispatch.exit_line("3969") == "silent-exit 3969"


def test_exit_line_reads_every_page_so_the_newest_trusted_outcome_on_page_2_decides_the_line_issue_3969(
        monkeypatch, dispatch):
    import subprocess
    pages = {
        1: [_authored("OWNER", "### ⛔ Bailed — green", login="veri-operator")]
           + [_authored("NONE", "a stranger's note %d" % n) for n in range(99)],
        2: [_authored("COLLABORATOR", "### ✅ Done — https://github.com/o/r/pull/77\n\nbody"),
            _authored("NONE", "### ⛔ Bailed — forged")],
        3: [],
    }
    read = []

    def gh_api(path, stderr=None):
        page = int(path.rsplit("page=", 1)[1])
        assert page in pages, "read past the last page: %s" % path
        read.append(page)
        return subprocess.CompletedProcess(["gh", "api", path], 0, json.dumps(pages[page]), "")

    monkeypatch.setattr(dispatch.github, "gh_api", gh_api)
    answer_user(monkeypatch, "veri-operator")

    assert dispatch.exit_line("3969") == "done 3969 https://github.com/o/r/pull/77"
    assert sorted(set(read) - {3}) == [1, 2]


def test_5090_a_run_seen_live_whose_exit_is_already_recorded_and_not_relaunched_reports_nothing_when_it_leaves_live(
        dispatch):
    world = FakeWorld({"live": ["7"], "conductors": {"7": "4242@Fri_Dec_4_10:00:00_2026"}},
                      {"closing": {"7": "done 7 https://github.com/o/r/pull/9"}},
                      notified=["logged 0", "exited 7 0 4242@Fri_Dec_4_10:00:00_2026"])

    state, watching = dispatch.step(dispatch.State(target=0), world)
    world.wait()
    state, code = dispatch.step(state, world)

    assert (watching, code, world.said, [line for line in world.notified_lines if line.startswith("exited ")]) == (
        None, None, [], ["exited 7 0 4242@Fri_Dec_4_10:00:00_2026"])


def test_5090_a_run_seen_live_whose_recorded_exit_is_followed_by_a_launch_reports_its_next_exit_once(dispatch):
    world = FakeWorld({"live": ["7"]}, {"closing": {"7": "done 7 https://github.com/o/r/pull/9"}},
                      notified=["logged 0", "exited 7 0"], logged=["7"])

    state, watching = dispatch.step(dispatch.State(target=0), world)
    world.wait()
    state, code = dispatch.step(state, world)
    _, rearmed = dispatch.step(dispatch.State(target=0), world)

    assert (watching, code, rearmed, world.said,
            [line for line in world.notified_lines if line.startswith("exited ")]) == (
        None, 0, None, ["done 7 https://github.com/o/r/pull/9\n"], ["exited 7 1"])


def test_5090_a_run_seen_live_under_a_new_conductor_after_its_recorded_exit_reports_its_next_exit_with_no_launch_logged(
        dispatch):
    world = FakeWorld({"live": ["7"], "conductors": {"7": "5151@Fri_Dec_4_11:00:00_2026"}},
                      {"closing": {"7": "bail 7"}},
                      notified=["logged 0", "exited 7 0 4242@Fri_Dec_4_10:00:00_2026"])

    state, watching = dispatch.step(dispatch.State(target=0), world)
    world.wait()
    state, code = dispatch.step(state, world)

    assert (watching, code, world.said, [line for line in world.notified_lines if line.startswith("exited ")]) == (
        None, 0, ["bail 7\n"], ["exited 7 0 5151@Fri_Dec_4_11:00:00_2026"])


def test_5090_the_real_world_names_a_conductor_by_its_pid_files_pid_and_start_time(dispatch, monkeypatch, tmp_path):
    monkeypatch.setattr(dispatch.layout, "main_tree", lambda **_: str(tmp_path))
    run = tmp_path / ".tdd" / "wt" / "7" / ".tdd"
    run.mkdir(parents=True)

    (run / "conductor.pid").write_text("4242\nFri Dec  4 10:00:00 2026\n")
    both = dispatch.World().conductor_identity("7")
    (run / "conductor.pid").write_text("4242\n")
    one_line = dispatch.World().conductor_identity("7")
    (run / "conductor.pid").unlink()

    assert (both, one_line, dispatch.World().conductor_identity("7")) == (
        "4242@Fri_Dec_4_10:00:00_2026", "4242@", None)
