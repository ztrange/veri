"""In-process cases for veri/dispatch.py: queued merges, which ones count and what their end reports."""
import importlib

import pytest
from dispatch_support import (
    _OWNER,
    _StopWaiting,
    every_issue_open,  # noqa: F401
    no_open_run_prs,  # noqa: F401
    no_release_of_ready_parks,  # noqa: F401
    no_unfaked_process_listing,  # noqa: F401
)

from dispatch_world import FakeWorld


@pytest.fixture
def dispatch():
    return importlib.import_module("veri.dispatch")


@pytest.fixture(autouse=True)
def target_repo_o_r(monkeypatch, dispatch):
    """The dispatch's target repo is o/r, the owner/repo every case's PR urls name unless it says otherwise (#3877).
    Returns the real target_repo, for the case that pins where it reads the repo."""
    real = dispatch.target_repo
    monkeypatch.setattr(dispatch, "target_repo", lambda: "o/r")
    return real


def test_main_prints_merge_failed_with_the_pr_url_and_exits_0_when_a_running_queued_merge_ends_with_the_pr_not_merged(
        dispatch):
    url = "https://github.com/o/r/pull/9"
    world = FakeWorld({"live": ["5"], "queue": ["12"], "merges": [url], "merge_states": {url: "CLOSED"}},
                      {"live": ["5"], "queue": ["12"], "merges": [], "merge_states": {url: "CLOSED"}})

    code = dispatch.main(["--target", "1"], world=world)

    assert (code, "".join(world.said)) == (0, f"merge-failed {url}\n")


def test_main_prints_nothing_while_a_queued_merge_is_still_listed_on_the_next_pass_even_though_the_pr_is_not_merged(
        dispatch):
    url = "https://github.com/o/r/pull/9"
    tick = {"live": ["5"], "queue": ["12"], "merges": [url], "merge_states": {url: "CLOSED"}}
    world = FakeWorld(tick, tick)

    code = dispatch.main(["--target", "1"], world=world)

    assert (code, world.said, world.waits) == (None, [], 2)


def test_main_prints_nothing_and_takes_the_slot_decision_again_when_a_running_queued_merge_ends_with_the_pr_merged(
        dispatch):
    url = "https://github.com/o/r/pull/9"
    world = FakeWorld({"live": ["5"], "queue": ["12", "15"], "merges": [url], "no_ledger": ["12"]},
                      {"live": ["5"], "queue": ["15"], "merges": []})

    code = dispatch.main(["--target", "2"], world=world)

    assert (code, "".join(world.said), world.launched, world.waits) == (None, "", ["12", "15"], 2)


def test_pr_state_reads_a_merged_pull_request_as_merged_and_last_comment_ignores_a_trailing_empty_page(
        monkeypatch, dispatch):
    import json
    import types

    monkeypatch.setattr(
        dispatch.github, "gh_api",
        lambda path, *a, **kw: types.SimpleNamespace(stdout=json.dumps({"merged": True, "state": "closed"})),
        raising=False)
    monkeypatch.setattr(
        dispatch.github, "gh_rest_list",
        lambda path, *a, **kw: json.dumps([{**_OWNER, "body": "first"}, {**_OWNER, "body": "last"}]) + json.dumps([]),
        raising=False)

    assert (dispatch.pr_state("https://github.com/o/r/pull/7"), dispatch.last_comment("12")) == ("MERGED", "last")


def test_main_does_not_raise_or_exit_2_and_keeps_looping_when_a_vanished_queued_merge_url_answers_a_404_body_with_no_merged_key_issue_3356(
        monkeypatch, capsys, tmp_path, dispatch):
    import json
    import types

    (tmp_path / ".tdd").mkdir()
    url = "https://github.com/o/r/pull/9"
    listings = [[url], []]
    waits = []

    def wait():
        waits.append(1)
        if len(waits) == 3:
            raise _StopWaiting

    monkeypatch.setattr(dispatch.layout, "main_tree", lambda **_: str(tmp_path))
    monkeypatch.setattr(dispatch, "live_conductors", lambda: ["5"], raising=False)
    monkeypatch.setattr(dispatch, "queued_merges",
                        lambda: listings.pop(0) if len(listings) > 1 else listings[0], raising=False)
    monkeypatch.setattr(
        dispatch.github, "gh_api",
        lambda path, *a, **kw: types.SimpleNamespace(stdout=json.dumps({"message": "Not Found"})),
        raising=False)
    monkeypatch.setattr(dispatch, "solvable_issues", lambda: ["12"], raising=False)
    monkeypatch.setattr(dispatch, "launch", lambda issue: None, raising=False)
    monkeypatch.setattr(dispatch, "wait", wait, raising=False)

    with pytest.raises(_StopWaiting):
        dispatch.main(["--target", "1"])

    captured = capsys.readouterr()
    lines = (captured.out + captured.err).splitlines()
    assert (len(waits), len(lines) <= 1, all(url in line for line in lines)) == (3, True, True)


def test_main_prints_nothing_and_keeps_looping_when_a_vanished_queued_merge_url_answers_a_200_body_merged_true_through_gh_api_issue_3356(
        monkeypatch, capsys, tmp_path, dispatch):
    import json
    import types

    (tmp_path / ".tdd").mkdir()
    url = "https://github.com/o/r/pull/9"
    listings = [[url], []]
    waits = []

    def wait():
        waits.append(1)
        if len(waits) == 3:
            raise _StopWaiting

    monkeypatch.setattr(dispatch.layout, "main_tree", lambda **_: str(tmp_path))
    monkeypatch.setattr(dispatch, "live_conductors", lambda: ["5"], raising=False)
    monkeypatch.setattr(dispatch, "queued_merges",
                        lambda: listings.pop(0) if len(listings) > 1 else listings[0], raising=False)
    monkeypatch.setattr(
        dispatch.github, "gh_api",
        lambda path, *a, **kw: types.SimpleNamespace(stdout=json.dumps({"merged": True, "state": "closed"})),
        raising=False)
    monkeypatch.setattr(dispatch, "solvable_issues", lambda: ["12"], raising=False)
    monkeypatch.setattr(dispatch, "launch", lambda issue: None, raising=False)
    monkeypatch.setattr(dispatch, "wait", wait, raising=False)

    with pytest.raises(_StopWaiting):
        dispatch.main(["--target", "1"])

    captured = capsys.readouterr()
    assert (captured.out, captured.err, len(waits)) == ("", "", 3)


def test_main_prints_merge_failed_and_exits_0_when_a_vanished_queued_merge_url_answers_a_200_body_closed_not_merged_through_gh_api_issue_3356(
        monkeypatch, capsys, tmp_path, dispatch):
    import json
    import types

    (tmp_path / ".tdd").mkdir()
    url = "https://github.com/o/r/pull/9"
    listings = [[url], []]
    waits = []

    def wait():
        waits.append(1)
        if len(waits) == 3:
            raise _StopWaiting

    monkeypatch.setattr(dispatch.layout, "main_tree", lambda **_: str(tmp_path))
    monkeypatch.setattr(dispatch, "live_conductors", lambda: ["5"], raising=False)
    monkeypatch.setattr(dispatch, "queued_merges",
                        lambda: listings.pop(0) if len(listings) > 1 else listings[0], raising=False)
    monkeypatch.setattr(
        dispatch.github, "gh_api",
        lambda path, *a, **kw: types.SimpleNamespace(stdout=json.dumps({"merged": False, "state": "closed"})),
        raising=False)
    monkeypatch.setattr(dispatch, "solvable_issues", lambda: ["12"], raising=False)
    monkeypatch.setattr(dispatch, "launch", lambda issue: None, raising=False)
    monkeypatch.setattr(dispatch, "wait", wait, raising=False)

    try:
        code = dispatch.main(["--target", "1"])
    except _StopWaiting:
        code = None

    assert (code, capsys.readouterr().out) == (0, f"merge-failed {url}\n")


def test_queued_merges_omits_a_queued_merge_sh_whose_script_path_is_outside_this_clone_issue_3364(
        monkeypatch, dispatch):
    import subprocess

    listing = "sh /private/tmp/x/queued-merge.sh https://github.com/o/r/pull/7\n"

    def ps(argv, **kw):
        return subprocess.CompletedProcess(argv, 0, stdout=listing, stderr="")

    monkeypatch.setattr(dispatch.subprocess, "run", ps)

    assert dispatch.queued_merges() == []


def test_queued_merges_returns_the_pr_url_of_a_queued_merge_sh_reached_through_a_symlink_to_this_clones_scripts_issue_3364(
        monkeypatch, dispatch, tmp_path):
    import os
    import subprocess

    url = "https://github.com/o/r/pull/7"
    link = tmp_path / "skills-link"
    os.symlink(dispatch.paths.scripts_of(dispatch.__file__), link)
    listing = f"sh {link}/queued-merge.sh {url}\n"

    def ps(argv, **kw):
        return subprocess.CompletedProcess(argv, 0, stdout=listing, stderr="")

    monkeypatch.setattr(dispatch.subprocess, "run", ps)

    assert dispatch.queued_merges() == [url]


def test_queued_merges_still_returns_a_pre_exec_queued_merge_sh_beside_a_post_exec_queued_merge_py_issue_3403(
        monkeypatch, dispatch):
    import subprocess

    pre = "https://github.com/o/r/pull/7"
    post = "https://github.com/o/r/pull/8"
    mine = dispatch.paths.scripts_of(dispatch.__file__)
    listing = (f"sh {mine}/queued-merge.sh {pre} /wt branch -\n"
               f"/usr/bin/python3 {mine}/veri/queued_merge.py {post} /wt2 branch -\n")

    def ps(argv, **kw):
        return subprocess.CompletedProcess(argv, 0, stdout=listing, stderr="")

    monkeypatch.setattr(dispatch.subprocess, "run", ps)

    assert dispatch.queued_merges() == [pre, post]


def test_queued_merges_ignores_an_editor_or_grep_naming_queued_merge_py_as_a_later_argument_issue_3403(
        monkeypatch, dispatch):
    import subprocess

    mine = dispatch.paths.scripts_of(dispatch.__file__)
    listing = (f"vim {mine}/veri/queued_merge.py https://github.com/o/r/pull/7\n"
               f"grep -n {mine}/veri/queued_merge.py https://github.com/o/r/pull/8\n")

    def ps(argv, **kw):
        return subprocess.CompletedProcess(argv, 0, stdout=listing, stderr="")

    monkeypatch.setattr(dispatch.subprocess, "run", ps)

    assert dispatch.queued_merges() == []


def test_queued_merges_ignores_a_python_process_running_queued_merge_py_from_another_clones_path_beside_this_clones_issue_3403(
        monkeypatch, dispatch):
    import subprocess

    mine_url = "https://github.com/o/r/pull/7"
    foreign_url = "https://github.com/o/r/pull/8"
    mine = dispatch.paths.scripts_of(dispatch.__file__)
    listing = (f"/usr/bin/python3 {mine}/veri/queued_merge.py {mine_url} /wt branch -\n"
               f"/usr/bin/python3 /private/tmp/x/veri/queued_merge.py {foreign_url} /wt2 branch -\n")

    def ps(argv, **kw):
        return subprocess.CompletedProcess(argv, 0, stdout=listing, stderr="")

    monkeypatch.setattr(dispatch.subprocess, "run", ps)

    assert dispatch.queued_merges() == [mine_url]


def test_queued_merges_omits_this_clones_queued_merge_sh_running_for_a_pr_of_another_repo_issue_3877(
        monkeypatch, dispatch):
    import subprocess

    target_url = "https://github.com/o/r/pull/7"
    other_url = "https://github.com/other/s/pull/9"
    mine = dispatch.paths.scripts_of(dispatch.__file__)
    listing = (f"sh {mine}/queued-merge.sh {target_url} /wt branch -\n"
               f"sh {mine}/queued-merge.sh {other_url} /wt2 branch -\n")

    def ps(argv, **kw):
        return subprocess.CompletedProcess(argv, 0, stdout=listing, stderr="")

    monkeypatch.setattr(dispatch.subprocess, "run", ps)

    assert dispatch.queued_merges() == [target_url]


def test_queued_merges_omits_this_clones_post_exec_queued_merge_py_running_for_a_pr_of_another_repo_issue_3877(
        monkeypatch, dispatch):
    import subprocess

    target_url = "https://github.com/o/r/pull/7"
    other_url = "https://github.com/other/s/pull/9"
    mine = dispatch.paths.scripts_of(dispatch.__file__)
    listing = (f"/usr/bin/python3 {mine}/veri/queued_merge.py {other_url} /wt2 branch -\n"
               f"/usr/bin/python3 {mine}/veri/queued_merge.py {target_url} /wt branch -\n")

    def ps(argv, **kw):
        return subprocess.CompletedProcess(argv, 0, stdout=listing, stderr="")

    monkeypatch.setattr(dispatch.subprocess, "run", ps)

    assert dispatch.queued_merges() == [target_url]


def test_queued_merges_still_returns_a_target_repo_pr_whose_url_spells_owner_and_repo_in_another_case_issue_3877(
        monkeypatch, dispatch):
    import subprocess

    url = "https://github.com/O/R/pull/7"
    mine = dispatch.paths.scripts_of(dispatch.__file__)
    listing = f"sh {mine}/queued-merge.sh {url} /wt branch -\n"

    def ps(argv, **kw):
        return subprocess.CompletedProcess(argv, 0, stdout=listing, stderr="")

    monkeypatch.setattr(dispatch.subprocess, "run", ps)

    assert dispatch.queued_merges() == [url]


def test_queued_merges_takes_the_target_repo_from_the_origin_remote_issue_3877(monkeypatch, dispatch, target_repo_o_r, tmp_path):
    import subprocess

    monkeypatch.setattr(dispatch, "target_repo", target_repo_o_r)
    monkeypatch.chdir(tmp_path)  # git, though faked, may not be aimed at the repository the tests live in
    target_url = "https://github.com/acme/widgets/pull/7"
    other_url = "https://github.com/o/r/pull/9"
    mine = dispatch.paths.scripts_of(dispatch.__file__)
    listing = (f"sh {mine}/queued-merge.sh {target_url} /wt branch -\n"
               f"sh {mine}/queued-merge.sh {other_url} /wt2 branch -\n")

    def run(argv, **kw):
        if list(argv) == ["git", "remote", "get-url", "origin"]:
            return subprocess.CompletedProcess(argv, 0, stdout="git@github.com:acme/widgets.git\n", stderr="")
        if list(argv) == ["ps", "-axo", "args="]:
            return subprocess.CompletedProcess(argv, 0, stdout=listing, stderr="")
        raise AssertionError(f"unexpected process {argv}")

    monkeypatch.setattr(dispatch.subprocess, "run", run)

    assert dispatch.queued_merges() == [target_url]


def test_queued_merges_counts_every_queued_merge_when_the_origin_remote_cannot_be_read_issue_3877(
        monkeypatch, dispatch, target_repo_o_r, tmp_path):
    import subprocess

    monkeypatch.setattr(dispatch, "target_repo", target_repo_o_r)
    monkeypatch.chdir(tmp_path)
    first = "https://github.com/acme/widgets/pull/7"
    second = "https://github.com/o/r/pull/9"
    mine = dispatch.paths.scripts_of(dispatch.__file__)
    listing = (f"sh {mine}/queued-merge.sh {first} /wt branch -\n"
               f"sh {mine}/queued-merge.sh {second} /wt2 branch -\n")

    def run(argv, **kw):
        if list(argv) == ["git", "remote", "get-url", "origin"]:
            return subprocess.CompletedProcess(argv, 2, stdout="", stderr="fatal: No such remote 'origin'")
        if list(argv) == ["ps", "-axo", "args="]:
            return subprocess.CompletedProcess(argv, 0, stdout=listing, stderr="")
        raise AssertionError(f"unexpected process {argv}")

    monkeypatch.setattr(dispatch.subprocess, "run", run)

    assert dispatch.queued_merges() == [first, second]


@pytest.mark.parametrize("repo", ["o/r", ""])
def test_queued_merges_reports_a_skip_suite_line_by_its_pr_url_and_counts_no_local_green_line_issue_4409(
        monkeypatch, dispatch, repo):
    import subprocess

    scripts = dispatch.paths.scripts_of(dispatch.__file__)
    url = "https://github.com/o/r/pull/7"
    listing = (f"sh {scripts}/queued-merge.sh --skip-suite claude-opus-5-5 https://github.com/o/r/issues/1 {url} /w"
               f" tdd/7-x -\n"
               f"sh {scripts}/queued-merge.sh --local-green\n"
               f"sh {scripts}/queued-merge.sh --local-green extra words\n")

    def ps(argv, **kw):
        return subprocess.CompletedProcess(argv, 0, stdout=listing, stderr="")

    monkeypatch.setattr(dispatch.subprocess, "run", ps)
    monkeypatch.setattr(dispatch, "target_repo", lambda: repo)

    assert dispatch.queued_merges() == [url]
