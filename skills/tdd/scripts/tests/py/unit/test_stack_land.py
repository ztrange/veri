"""In-process cases for veri/stack_land.py, the module stack-land.sh is a shim over (PRD 034.4a): the stack branch
stack-branch.sh names (stack_branch.named) and the sibling scripts it runs (stack_fix.script) are injected in-process,
so no case starts a process."""
import importlib
import os
import re
import subprocess

import pytest
from stack_land_support import World
from veri import github_pulls, github_stack


@pytest.fixture
def stack_land():
    return importlib.import_module("veri.stack_land")


LINE = "CLAUDE.md: the line 'veri: stack branch:' names no branch"


@pytest.mark.parametrize("named, said", [
    (None, "stack-branch.sh exits 3: the repository's CLAUDE.md names no stack branch"),
    ("refused", "stack-branch.sh exits 2: " + LINE),
])
def test_exits_2_naming_stack_branch_sh_exit_and_its_stderr_line_when_it_does_not_exit_0_running_nothing_after_it(
        monkeypatch, run_cli, stack_land, named, said):
    refused = importlib.import_module("veri.stack_branch").Refused(LINE) if named == "refused" else named
    world = World(monkeypatch, refused)

    code, out, err = run_cli(stack_land, [])

    assert (code, out, err.count("\n"), said in err, world.scripts) == (2, "", 1, True, []), err


def test_a_red_stack_exits_1_naming_the_red_commit_and_its_runs_url_running_nothing_after_stack_red_sh(
        monkeypatch, run_cli, stack_land):
    red, url = "3f2a9c1d0b7e4a5f6c8d9e0f1a2b3c4d5e6f7a8b", "https://github.com/owner/repo/actions/runs/4242"
    world = World(monkeypatch, "stack", {"stack-red.sh": (0, "%s %s failure\n" % (red, url))})

    code, out, err = run_cli(stack_land, [])

    assert (code, out, red in err, url in err, world.scripts) == (1, "", True, True, [("stack-red.sh",)]), err


def test_stack_red_sh_exiting_2_exits_2_running_nothing_after_it(monkeypatch, run_cli, stack_land):
    world = World(monkeypatch, "stack", {"stack-red.sh": (2, "")})

    code, out, err = run_cli(stack_land, [])

    assert (code, out, world.scripts) == (2, "", [("stack-red.sh",)]), err


def test_on_stack_red_sh_exit_3_stack_green_sh_exiting_3_exits_3_nothing_to_land_running_nothing_after_it(
        monkeypatch, run_cli, stack_land):
    world = World(monkeypatch, "stack", {"stack-red.sh": (3, ""), "stack-green.sh": (3, "")})

    code, out, err = run_cli(stack_land, [])

    assert (code, out, world.scripts) == (3, "", [("stack-red.sh",), ("stack-green.sh",)]), err


def test_on_stack_red_sh_exit_3_stack_green_sh_exiting_2_exits_2_running_nothing_after_it(
        monkeypatch, run_cli, stack_land):
    world = World(monkeypatch, "stack", {"stack-red.sh": (3, ""), "stack-green.sh": (2, "")})

    code, out, err = run_cli(stack_land, [])

    assert (code, out, world.scripts) == (2, "", [("stack-red.sh",), ("stack-green.sh",)]), err


def test_stack_green_sh_exiting_2_is_refused_naming_no_answer_on_the_tested_cut(monkeypatch, run_cli, stack_land):
    World(monkeypatch, "stack", {"stack-red.sh": (3, ""), "stack-green.sh": (2, "")})

    code, out, err = run_cli(stack_land, [])

    refusal = "stack-land: stack-green.sh exits 2: no answer on the stack's tested cut; nothing cut or merged"
    assert (code, out, refusal in err) == (2, "", True), err


@pytest.mark.parametrize("value", ["0", "-3", "ten", "2.5"])
def test_a_veri_slice_commits_that_is_not_a_whole_number_of_1_or_more_exits_2_naming_it_before_any_lock_or_write(
        monkeypatch, run_cli, stack_land, value):
    cut = "3f2a9c1d0b7e4a5f6c8d9e0f1a2b3c4d5e6f7a8b"
    world = World(monkeypatch, "stack", {"stack-red.sh": (3, ""), "stack-green.sh": (0, cut + "\n")})

    code, out, err = run_cli(stack_land, ["--now"], env={"VERI_SLICE_COMMITS": value})

    past_the_reads = [ran for ran in world.scripts if ran[0] not in ("stack-red.sh", "stack-green.sh")]
    assert (code, out, "VERI_SLICE_COMMITS" in err, value in err, past_the_reads) == (2, "", True, True, []), err


def test_a_failed_merge_lock_sh_take_exits_2_with_nothing_fetched_pushed_or_opened(monkeypatch, run_cli, stack_land):
    cut = "3f2a9c1d0b7e4a5f6c8d9e0f1a2b3c4d5e6f7a8b"
    world = World(monkeypatch, "stack", {"stack-red.sh": (3, ""), "stack-green.sh": (0, cut + "\n"),
                                         "merge-lock.sh": (2, "")}, ahead=7)
    writes = []
    git, github = importlib.import_module("veri.git"), importlib.import_module("veri.github")
    for module, name in [(git, "git"), (git, "network"), (github, "run_gh"), (github_stack, "pr_open"),
                         (github_pulls, "gh_pr_create")]:
        monkeypatch.setattr(module, name, lambda *args, _name=name, **kwargs: writes.append((_name,) + args))

    code, out, err = run_cli(stack_land, ["--now"])

    assert (code, out, "merge-lock.sh" in err, writes, world.scripts[-1][:2]) == (
        2, "", True, [], ("merge-lock.sh", "take")), err


def test_after_the_lock_is_taken_a_failed_fetch_exits_2_and_frees_the_merge_lock(monkeypatch, run_cli, stack_land):
    cut = "3f2a9c1d0b7e4a5f6c8d9e0f1a2b3c4d5e6f7a8b"
    world = World(monkeypatch, "stack", {"stack-red.sh": (3, ""), "stack-green.sh": (0, cut + "\n")}, ahead=7)
    git = importlib.import_module("veri.git")

    def network(*args, **kwargs):
        if "fetch" in args:
            return subprocess.CompletedProcess(["git", *args], 128, "", "fatal: unable to access origin\n")
        raise AssertionError("network call after the failed fetch: %r" % (args,))

    monkeypatch.setattr(git, "network", network)

    code, out, err = run_cli(stack_land, ["--now"])

    assert (code, out, "fetch" in err, [ran[:2] for ran in world.scripts[-2:]]) == (
        2, "", True, [("merge-lock.sh", "take"), ("merge-lock.sh", "release")]), err


def test_a_failed_git_fetch_is_refused_naming_git_fetch_origin_failed_nothing_read_or_pushed_after_it_the_lock_freed(
        monkeypatch, run_cli, stack_land):
    cut = "3f2a9c1d0b7e4a5f6c8d9e0f1a2b3c4d5e6f7a8b"
    world = World(monkeypatch, "stack", {"stack-red.sh": (3, ""), "stack-green.sh": (0, cut + "\n")}, ahead=7)
    git = importlib.import_module("veri.git")
    faked = git.network

    def network(*args, **kwargs):
        if args[:1] == ("fetch",):
            world.network.append(args)
            return subprocess.CompletedProcess(["git", *args], 128, "", "fatal: unable to access origin\n")
        return faked(*args, **kwargs)

    monkeypatch.setattr(git, "network", network)

    code, out, err = run_cli(stack_land, ["--now"])

    refusal = ("stack-land: git fetch origin failed (exit 128): fatal: unable to access origin; the merge lock freed,"
               " nothing pushed or opened")
    assert (code, out, refusal in err, world.network, [ran[:2] for ran in world.scripts[-2:]]) == (
        2, "", True, [("fetch", "--prune", "origin")], [("merge-lock.sh", "take"), ("merge-lock.sh", "release")]), err


NAMED = re.compile(r"ztrange|mario|ferreira|github\.com/\w|#[0-9]+|[\"'/](main|master)\b|[\"']stack[\"']"
                   r"|ready-for-agent|refactor-owed|author-read|[\"'](priority|bug|legacy|refactor)[\"']|gates",
                   re.IGNORECASE)


def test_stack_land_merge_common_and_the_shim_name_no_repository_issue_branch_label_or_person(stack_land):
    module = importlib.import_module("veri.merge_common")
    shim = os.path.join(os.path.dirname(os.path.dirname(stack_land.__file__)), "stack-land.sh")
    named = []
    for path in (stack_land.__file__, module.__file__, shim):
        with open(path, encoding="utf-8") as f:
            named += ["%s:%d: %s" % (os.path.basename(path), n, line) for n, line in enumerate(f, 1)
                      if NAMED.search(line)]

    assert named == []


def test_while_the_outage_file_exists_it_exits_3_in_one_stderr_line_before_any_read_and_before_the_lock(
        tmp_path, monkeypatch, run_cli, stack_land):
    (tmp_path / ".git").mkdir()
    (tmp_path / ".tdd").mkdir()
    (tmp_path / ".tdd" / "github-outage").write_text("")
    world = World(monkeypatch, AssertionError("stack-branch.sh was read"))

    code, out, err = run_cli(stack_land, [], cwd=tmp_path)

    assert (code, out, err.count("\n"), world.log, world.scripts) == (3, "", 1, [], []), err
    assert "outage" in err and err.startswith("stack-land: "), err


def test_when_the_outage_check_raises_oserror_it_exits_2_saying_the_main_working_tree_cannot_be_read(
        tmp_path, monkeypatch, run_cli, stack_land):
    (tmp_path / ".git").write_text("gitdir: gone\n")
    world = World(monkeypatch, AssertionError("stack-branch.sh was read"))

    code, out, err = run_cli(stack_land, [], cwd=tmp_path)

    assert (code, out, err.count("\n"), world.log, world.scripts) == (2, "", 1, [], []), err
    assert "the main working tree cannot be read" in err and err.startswith("stack-land: "), err
