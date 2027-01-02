"""In-process cases for veri/stack_land.py: the slice branch pushed at the cut and the slice pull request opened or reused."""
import importlib
import json
import subprocess

import pytest
from stack_land_support import World
from veri import github_pulls, github_stack


@pytest.fixture
def stack_land():
    return importlib.import_module("veri.stack_land")


def test_after_the_fetch_creates_the_slice_branch_named_after_the_first_10_characters_of_the_cut_at_the_cut_on_origin(
        monkeypatch, run_cli, stack_land):
    cut = "3f2a9c1d0b7e4a5f6c8d9e0f1a2b3c4d5e6f7a8b"
    World(monkeypatch, "stack", {"stack-red.sh": (3, ""), "stack-green.sh": (0, cut + "\n")}, ahead=7)
    git, calls = importlib.import_module("veri.git"), []

    def network(*args, **kwargs):
        calls.append(args)
        return subprocess.CompletedProcess(["git", *args], 0, "", "")

    monkeypatch.setattr(git, "network", network)

    code, out, err = run_cli(stack_land, ["--now"])

    pushes = [args for args in calls if args[:1] == ("push",)]
    assert [("origin" in args, cut + ":refs/heads/stack-slice-3f2a9c1d0b" in args) for args in pushes] == [
        (True, True)], (calls, err)
    assert calls.index(pushes[0]) > calls.index(("fetch", "--prune", "origin")), calls


def test_a_branch_of_the_slice_name_already_on_origin_at_another_commit_exits_2_naming_it_nothing_pushed_the_lock_freed(
        monkeypatch, run_cli, stack_land):
    cut, other = "3f2a9c1d0b7e4a5f6c8d9e0f1a2b3c4d5e6f7a8b", "9e8d7c6b5a4f3e2d1c0b9a8f7e6d5c4b3a2f1e0d"
    world = World(monkeypatch, "stack", {"stack-red.sh": (3, ""), "stack-green.sh": (0, cut + "\n")}, ahead=7,
                  heads={"stack-slice-3f2a9c1d0b": other})

    code, out, err = run_cli(stack_land, ["--now"])

    pushes = [args for args in world.network if args[:1] == ("push",)]
    assert (code, out, "stack-slice-3f2a9c1d0b" in err, other in err, pushes,
            [ran[:2] for ran in world.scripts[-2:]]) == (
        2, "", True, True, [], [("merge-lock.sh", "take"), ("merge-lock.sh", "release")]), err


def test_a_failed_ls_remote_of_the_slice_branch_exits_2_naming_the_read_nothing_pushed_the_lock_freed(
        monkeypatch, run_cli, stack_land):
    cut = "3f2a9c1d0b7e4a5f6c8d9e0f1a2b3c4d5e6f7a8b"
    world = World(monkeypatch, "stack", {"stack-red.sh": (3, ""), "stack-green.sh": (0, cut + "\n")}, ahead=7)
    git = importlib.import_module("veri.git")
    faked = git.network

    def network(*args, **kwargs):
        if args[:1] == ("ls-remote",):
            world.network.append(args)
            return subprocess.CompletedProcess(["git", *args], 128, "", "fatal: unable to access origin\n")
        return faked(*args, **kwargs)

    monkeypatch.setattr(git, "network", network)

    code, out, err = run_cli(stack_land, ["--now"])

    pushes = [args for args in world.network if args[:1] == ("push",)]
    assert (code, out, "ls-remote" in err, pushes, [ran[:2] for ran in world.scripts[-2:]]) == (
        2, "", True, [], [("merge-lock.sh", "take"), ("merge-lock.sh", "release")]), err


def test_a_branch_of_the_slice_name_already_on_origin_at_the_cut_itself_is_kept_and_stack_land_goes_on_not_a_refusal(
        monkeypatch, run_cli, stack_land):
    cut = "3f2a9c1d0b7e4a5f6c8d9e0f1a2b3c4d5e6f7a8b"
    world = World(monkeypatch, "stack", {"stack-red.sh": (3, ""), "stack-green.sh": (0, cut + "\n")}, ahead=7,
                  heads={"stack-slice-3f2a9c1d0b": cut})

    code, out, err = run_cli(stack_land, ["--now"])

    merge = ("gh", "api", "-X", "PUT", "repos/owner/repo/pulls/90/merge", "-f", "merge_method=rebase",
             "-f", "sha=" + cut)
    assert (code, world.opened, world.gh, [ran[:2] for ran in world.scripts if ran[0] == "merge-lock.sh"]) == (
        0, [("stack-slice-3f2a9c1d0b", "trunk")], [merge], [("merge-lock.sh", "take"), ("merge-lock.sh", "release")]), err


def test_a_failed_push_of_the_slice_branch_exits_2_naming_the_branch_nothing_opened_or_merged_the_lock_freed(
        monkeypatch, run_cli, stack_land):
    cut = "3f2a9c1d0b7e4a5f6c8d9e0f1a2b3c4d5e6f7a8b"
    world = World(monkeypatch, "stack", {"stack-red.sh": (3, ""), "stack-green.sh": (0, cut + "\n")}, ahead=7)
    git, github = importlib.import_module("veri.git"), importlib.import_module("veri.github")
    faked, writes = git.network, []

    def network(*args, **kwargs):
        if args[:1] == ("push",):
            world.network.append(args)
            return subprocess.CompletedProcess(["git", *args], 1, "", "error: failed to push some refs\n")
        return faked(*args, **kwargs)

    monkeypatch.setattr(git, "network", network)
    for module, name in ((github, "run_gh"), (github_stack, "pr_open"), (github_pulls, "gh_pr_create")):
        monkeypatch.setattr(module, name, lambda *args, _name=name, **kwargs: writes.append((_name,) + args))

    code, out, err = run_cli(stack_land, ["--now"])

    assert (code, out, "stack-slice-3f2a9c1d0b" in err, writes, [ran[:2] for ran in world.scripts[-2:]]) == (
        2, "", True, [], [("merge-lock.sh", "take"), ("merge-lock.sh", "release")]), err


def test_opens_a_ready_not_draft_pull_request_from_the_slice_branch_to_the_default_branch_when_none_is_open_for_that_head(
        monkeypatch, run_cli, stack_land):
    cut = "3f2a9c1d0b7e4a5f6c8d9e0f1a2b3c4d5e6f7a8b"
    world = World(monkeypatch, "stack", {"stack-red.sh": (3, ""), "stack-green.sh": (0, cut + "\n")}, ahead=7)

    code, out, err = run_cli(stack_land, ["--now"])

    assert world.opened == [("stack-slice-3f2a9c1d0b", "trunk")], err


def test_the_slice_pull_request_is_opened_with_the_title_land_stack_at_the_first_10_characters_of_the_cut(
        monkeypatch, run_cli, stack_land):
    cut = "3f2a9c1d0b7e4a5f6c8d9e0f1a2b3c4d5e6f7a8b"
    World(monkeypatch, "stack", {"stack-red.sh": (3, ""), "stack-green.sh": (0, cut + "\n")}, ahead=7)
    titles = []

    def pr_open(head, base, title, body):
        titles.append(title)
        return "https://github.com/owner/repo/pull/90"

    monkeypatch.setattr(github_stack, "pr_open", pr_open)

    code, out, err = run_cli(stack_land, ["--now"])

    assert titles == ["Land stack at 3f2a9c1d0b"], err


def test_when_a_pull_request_of_the_slice_branchs_head_is_already_open_reuses_it_and_opens_none(
        monkeypatch, run_cli, stack_land):
    cut, url = "3f2a9c1d0b7e4a5f6c8d9e0f1a2b3c4d5e6f7a8b", "https://github.com/owner/repo/pull/88"
    repo = {"full_name": "owner/repo"}
    already = {"number": 88, "html_url": url, "state": "open", "draft": False, "title": "Land stack at 3f2a9c1d0b",
               "head": {"ref": "stack-slice-3f2a9c1d0b", "label": "owner:stack-slice-3f2a9c1d0b", "repo": repo,
                        "sha": cut},
               "base": {"ref": "trunk", "repo": repo}}
    world = World(monkeypatch, "stack", {"stack-red.sh": (3, ""), "stack-green.sh": (0, cut + "\n")}, ahead=7,
                  onto=[already])

    code, out, err = run_cli(stack_land, ["--now"])

    merge = ("gh", "api", "-X", "PUT", "repos/owner/repo/pulls/88/merge", "-f", "merge_method=rebase", "-f", "sha=" + cut)
    assert (code, world.opened, world.gh) == (0, [], [merge]), err


def test_an_open_pull_request_of_the_slice_branchs_head_reading_cross_repository_is_not_reused_and_a_new_one_is_opened(
        monkeypatch, run_cli, stack_land):
    cut = "3f2a9c1d0b7e4a5f6c8d9e0f1a2b3c4d5e6f7a8b"
    world = World(monkeypatch, "stack", {"stack-red.sh": (3, ""), "stack-green.sh": (0, cut + "\n")}, ahead=7)
    github = importlib.import_module("veri.github")
    forks = github.pulls_in(json.dumps([{"number": 88, "html_url": "https://github.com/owner/repo/pull/88", "state": "OPEN",
                                         "isCrossRepository": True}]))
    monkeypatch.setattr(github_stack, "stack_pulls", lambda head, base: forks)

    code, out, err = run_cli(stack_land, ["--now"])

    merge = ("gh", "api", "-X", "PUT", "repos/owner/repo/pulls/90/merge", "-f", "merge_method=rebase", "-f", "sha=" + cut)
    assert (code, world.opened, world.gh) == (0, [("stack-slice-3f2a9c1d0b", "trunk")], [merge]), err
