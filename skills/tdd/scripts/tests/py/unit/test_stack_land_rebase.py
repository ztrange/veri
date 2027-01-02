"""In-process cases for veri/stack_land.py: the slice branch rebased onto the default branch, its leased push and its CI wait."""
import importlib
import json
import re
import subprocess

import pytest
from stack_land_support import World


@pytest.fixture
def stack_land():
    return importlib.import_module("veri.stack_land")


def merge_calls(url, head):
    return [[("gh", "pr", "merge", url, "--rebase", "--match-head-commit", head)],
            [("gh", "api", "-X", "PUT", "repos/owner/repo/pulls/90/merge", "-f", "merge_method=rebase",
              "-f", "sha=%s" % head)]]


def test_a_landing_makes_no_tag_and_pushes_rebases_or_resets_nothing_of_the_stack_branch_only_the_slice_branch(
        monkeypatch, run_cli, stack_land):
    cut, url = "3f2a9c1d0b7e4a5f6c8d9e0f1a2b3c4d5e6f7a8b", "https://github.com/owner/repo/pull/90"
    world = World(monkeypatch, "stack", {"stack-red.sh": (3, ""), "stack-green.sh": (0, cut + "\n")}, ahead=7,
                  opens=url, subjects="feat: one (#11)\n", merged=[(101, "Closes #11\n")])
    git, github = importlib.import_module("veri.git"), importlib.import_module("veri.github")
    read, listing, argvs = git.out, github.gh_api, []

    def out(*args, cwd=None):
        argvs.append(("git",) + args)
        return read(*args, cwd=cwd)

    def run(*args, **kwargs):
        argvs.append(("git",) + args)
        return subprocess.CompletedProcess(["git", *args], 0, "", "")

    def gh_api(path, stderr=None):
        argvs.append(("gh", "api", path))
        return listing(path, stderr=stderr)

    monkeypatch.setattr(git, "out", out)
    monkeypatch.setattr(git, "git", run)
    monkeypatch.setattr(github, "gh_api", gh_api)

    code, out, err = run_cli(stack_land, ["--now"])

    every = argvs + [("git",) + args for args in world.network] + world.gh + [
        ran for ran in world.scripts if ran[0] != "stack-tag.sh"]
    tagged = [argv for argv in every if argv[:2] == ("gh", "release")
              or any(re.search(r"\btags?\b|refs/tags/", arg) for arg in argv)]
    writes = [argv[1:] for argv in every if argv[:1] == ("git",)
              and argv[1] in ("push", "rebase", "reset", "tag", "update-ref", "branch", "checkout", "switch")]
    assert (code, tagged, writes) == (
        0, [], [("push", "origin", "%s:refs/heads/stack-slice-%s" % (cut, cut[:10]))]), err
    assert world.gh in merge_calls(url, cut), err


def test_with_origin_default_not_an_ancestor_of_the_cut_rebases_the_slice_branch_onto_it_pushes_it_leased_on_the_cut_waits_on_ci_at_the_new_head_and_merges_that_head(
        monkeypatch, run_cli, stack_land):
    cut, url = "3f2a9c1d0b7e4a5f6c8d9e0f1a2b3c4d5e6f7a8b", "https://github.com/owner/repo/pull/90"
    rebased, slice_branch = "7c6b5a4f3e2d1c0b9a8f7e6d5c4b3a2f1e0d9c8b", "stack-slice-3f2a9c1d0b"
    world = World(monkeypatch, "stack", {"stack-red.sh": (3, ""), "stack-green.sh": (0, cut + "\n")}, ahead=7,
                  opens=url, ancestor=False, rebased=rebased)

    code, out, err = run_cli(stack_land, ["--now"])

    def at(matches):
        return [i for i, argv in enumerate(world.log) if matches(argv)]

    rebase = at(lambda argv: argv[:1] == ("git",) and "rebase" in argv and argv[-1] == "origin/trunk")
    push = at(lambda argv: argv[:2] == ("git", "push") and "--force-with-lease=%s:%s" % (slice_branch, cut) in argv
              and "%s:refs/heads/%s" % (rebased, slice_branch) in argv)
    wait = at(lambda argv: argv[:1] == ("wait-ci.sh",) and url in argv and argv[-1] == rebased)
    merge = at(lambda argv: [argv] in merge_calls(url, rebased))
    assert (code, len(rebase), len(push), len(wait), len(merge)) == (0, 1, 1, 1, 1), (world.log, err)
    assert world.gh in merge_calls(url, rebased), (world.log, err)
    assert rebase[0] < push[0] < wait[0] < merge[0], world.log


def test_with_origin_default_an_ancestor_of_the_cut_rebases_nothing_pushes_nothing_leased_waits_on_no_ci_and_merges_the_cut(
        monkeypatch, run_cli, stack_land):
    cut, url = "3f2a9c1d0b7e4a5f6c8d9e0f1a2b3c4d5e6f7a8b", "https://github.com/owner/repo/pull/90"
    world = World(monkeypatch, "stack", {"stack-red.sh": (3, ""), "stack-green.sh": (0, cut + "\n")}, ahead=7,
                  opens=url, ancestor=True, rebased="7c6b5a4f3e2d1c0b9a8f7e6d5c4b3a2f1e0d9c8b")

    code, out, err = run_cli(stack_land, ["--now"])

    rebased = [argv for argv in world.log if argv[:1] == ("git",) and ("rebase" in argv or "worktree" in argv)]
    leased = [argv for argv in world.log if argv[:2] == ("git", "push") and any(
        arg.startswith("--force") or arg.startswith("+") for arg in argv)]
    waited = [argv for argv in world.log if argv[:1] == ("wait-ci.sh",)]
    assert (code, rebased, leased, waited) == (0, [], [], []), (world.log, err)
    assert world.gh in merge_calls(url, cut), (world.log, err)


def test_a_rebase_conflict_exits_1_naming_it_nothing_merged_the_rebase_aborted_its_worktree_removed_the_lock_freed_the_slice_branch_and_its_pull_request_kept(
        monkeypatch, run_cli, stack_land):
    cut, url = "3f2a9c1d0b7e4a5f6c8d9e0f1a2b3c4d5e6f7a8b", "https://github.com/owner/repo/pull/90"
    slice_branch = "stack-slice-3f2a9c1d0b"
    world = World(monkeypatch, "stack", {"stack-red.sh": (3, ""), "stack-green.sh": (0, cut + "\n")}, ahead=7,
                  opens=url, ancestor=False, rebase_conflict=True)

    code, out, err = run_cli(stack_land, ["--now"])

    rebase = [i for i, argv in enumerate(world.log) if argv[:1] == ("git",) and argv[-2:] == ("rebase", "origin/trunk")]
    after = world.log[rebase[0] + 1:] if rebase else []
    tree = world.log[rebase[0]][2] if rebase else None
    pushes = [argv for argv in world.network if argv[:1] == ("push",)]
    assert (code, out, "conflict" in err.lower(), slice_branch in err, url in err, "Traceback" in err) == (
        1, "", True, True, True, False), (world.log, err)
    assert (world.gh, pushes, ("git", "-C", tree, "rebase", "--abort") in after,
            ("git", "worktree", "remove", "--force", tree) in after, [ran[:2] for ran in world.scripts[-2:]]) == (
        [], [("push", "origin", "%s:refs/heads/%s" % (cut, slice_branch))], True, True,
        [("merge-lock.sh", "take"), ("merge-lock.sh", "release")]), (world.log, err)


def test_a_red_ci_answer_from_wait_ci_sh_on_the_rebased_head_exits_1_naming_it_nothing_merged_the_lock_freed_the_slice_branch_and_its_pull_request_kept(
        monkeypatch, run_cli, stack_land):
    cut, url = "3f2a9c1d0b7e4a5f6c8d9e0f1a2b3c4d5e6f7a8b", "https://github.com/owner/repo/pull/90"
    rebased, slice_branch = "7c6b5a4f3e2d1c0b9a8f7e6d5c4b3a2f1e0d9c8b", "stack-slice-3f2a9c1d0b"
    world = World(monkeypatch, "stack", {"stack-red.sh": (3, ""), "stack-green.sh": (0, cut + "\n"),
                                         "wait-ci.sh": (1, "")}, ahead=7, opens=url, ancestor=False, rebased=rebased)

    code, out, err = run_cli(stack_land, ["--now"])

    pushes = [argv for argv in world.network if argv[:1] == ("push",)]
    assert (code, out, "ci" in err.lower(), rebased in err, slice_branch in err, url in err, "Traceback" in err) == (
        1, "", True, True, True, True, False), (world.log, err)
    assert (world.gh, pushes, [ran[:2] for ran in world.scripts[-2:]]) == (
        [], [("push", "origin", "%s:refs/heads/%s" % (cut, slice_branch)),
             ("push", "--force-with-lease=%s:%s" % (slice_branch, cut), "origin",
              "%s:refs/heads/%s" % (rebased, slice_branch))],
        [("wait-ci.sh", url), ("merge-lock.sh", "release")]), (world.log, err)


def test_a_failed_leased_push_of_the_rebased_slice_branch_exits_2_naming_it_nothing_merged_the_lock_freed_the_slice_branch_and_its_pull_request_kept(
        monkeypatch, run_cli, stack_land):
    cut, url = "3f2a9c1d0b7e4a5f6c8d9e0f1a2b3c4d5e6f7a8b", "https://github.com/owner/repo/pull/90"
    rebased, slice_branch = "7c6b5a4f3e2d1c0b9a8f7e6d5c4b3a2f1e0d9c8b", "stack-slice-3f2a9c1d0b"
    world = World(monkeypatch, "stack", {"stack-red.sh": (3, ""), "stack-green.sh": (0, cut + "\n")}, ahead=7,
                  opens=url, ancestor=False, rebased=rebased)
    git = importlib.import_module("veri.git")
    faked = git.network

    def network(*args, **kwargs):
        if args[:1] == ("push",) and args[1].startswith("--force-with-lease="):
            world.network.append(args)
            world.log.append(("git",) + args)
            return subprocess.CompletedProcess(["git", *args], 1, "", "! [rejected] (stale info)\n")
        return faked(*args, **kwargs)

    monkeypatch.setattr(git, "network", network)

    code, out, err = run_cli(stack_land, ["--now"])

    assert (code, out, "stale info" in err, slice_branch in err, url in err, "Traceback" in err) == (
        2, "", True, True, True, False), (world.log, err)
    assert (world.gh, [ran for ran in world.scripts if ran[0] == "wait-ci.sh"],
            [ran[:2] for ran in world.scripts[-2:]]) == (
        [], [], [("merge-lock.sh", "take"), ("merge-lock.sh", "release")]), (world.log, err)


def test_a_wait_ci_sh_exit_2_on_the_rebased_head_exits_2_naming_it_nothing_merged_the_lock_freed_the_slice_branch_and_its_pull_request_kept(
        monkeypatch, run_cli, stack_land):
    cut, url = "3f2a9c1d0b7e4a5f6c8d9e0f1a2b3c4d5e6f7a8b", "https://github.com/owner/repo/pull/90"
    rebased, slice_branch = "7c6b5a4f3e2d1c0b9a8f7e6d5c4b3a2f1e0d9c8b", "stack-slice-3f2a9c1d0b"
    world = World(monkeypatch, "stack", {"stack-red.sh": (3, ""), "stack-green.sh": (0, cut + "\n"),
                                         "wait-ci.sh": (2, "")}, ahead=7, opens=url, ancestor=False, rebased=rebased)

    code, out, err = run_cli(stack_land, ["--now"])

    pushes = [argv for argv in world.network if argv[:1] == ("push",)]
    assert (code, out, "wait-ci.sh exits 2" in err, rebased in err, slice_branch in err, url in err,
            "Traceback" in err) == (2, "", True, True, True, True, False), (world.log, err)
    assert (world.gh, pushes, [ran[:2] for ran in world.scripts[-2:]]) == (
        [], [("push", "origin", "%s:refs/heads/%s" % (cut, slice_branch)),
             ("push", "--force-with-lease=%s:%s" % (slice_branch, cut), "origin",
              "%s:refs/heads/%s" % (rebased, slice_branch))],
        [("wait-ci.sh", url), ("merge-lock.sh", "release")]), (world.log, err)


def test_a_git_failure_in_the_rebase_worktree_that_is_not_a_conflict_exits_2_nothing_merged_the_lock_freed(
        monkeypatch, run_cli, stack_land):
    cut, url = "3f2a9c1d0b7e4a5f6c8d9e0f1a2b3c4d5e6f7a8b", "https://github.com/owner/repo/pull/90"
    world = World(monkeypatch, "stack", {"stack-red.sh": (3, ""), "stack-green.sh": (0, cut + "\n")}, ahead=7,
                  opens=url, ancestor=False, rebased="7c6b5a4f3e2d1c0b9a8f7e6d5c4b3a2f1e0d9c8b")
    git = importlib.import_module("veri.git")
    faked = git.out

    def out(*args, cwd=None):
        if args[:2] == ("worktree", "add"):
            raise git.GitFailed(args, 128, "fatal: No space left on device\n")
        return faked(*args, cwd=cwd)

    monkeypatch.setattr(git, "out", out)

    code, out_, err = run_cli(stack_land, ["--now"])

    assert (code, out_, "worktree" in err, "Traceback" in err, world.gh, [ran[:2] for ran in world.scripts[-2:]]) == (
        2, "", True, False, [], [("merge-lock.sh", "take"), ("merge-lock.sh", "release")]), err


def test_5411_with_veri_ci_ceiling_1800_the_ci_wait_on_the_rebased_slice_head_on_a_ci_that_takes_1080_s_answers_green_and_merges_that_head(
        monkeypatch, run_cli, stack_land, fake_processes, tmp_path):
    import contextlib
    import io
    wait_ci, github = importlib.import_module("veri.wait_ci"), importlib.import_module("veri.github")
    ci_wait_bound = importlib.import_module("veri.ci_wait_bound")
    holders = {"gh_api": wait_ci, "run_gh": ci_wait_bound}
    originals = {name: getattr(github, name) for name in ("gh_api", "run_gh")}
    monkeypatch.setenv("VERI_CI_CEILING", "1800")
    monkeypatch.setenv("VERI_POLL", "0")
    cut, url = "3f2a9c1d0b7e4a5f6c8d9e0f1a2b3c4d5e6f7a8b", "https://github.com/owner/repo/pull/90"
    rebased = "7c6b5a4f3e2d1c0b9a8f7e6d5c4b3a2f1e0d9c8b"
    (tmp_path / ".tdd").mkdir()  # where wait-ci.sh keeps the deadline its first call records
    (tmp_path / ".github" / "workflows").mkdir(parents=True)
    (tmp_path / ".github" / "workflows" / "ci.yml").write_text("name: CI\non: [pull_request]\njobs: {}\n")
    commits = "gh api repos/owner/repo/commits/" + rebased
    runs = "[]"  # fewer than 5 runs: wait-ci.sh's fallback bound, the 540 s cut #5411 reported
    clock, waits = [], []

    def during_wait(line, **_):
        line = line.replace("per_page=100&", "").replace("&per_page=100", "")
        if line == "gh api repos/owner/repo/pulls/90":
            return 0, json.dumps({"number": 90, "state": "open", "draft": False, "head": {"sha": rebased}}), ""
        if line == "date +%s":
            clock.append(60 * len(clock))
            return 0, "%d\n" % clock[-1], ""
        if line.startswith("sleep "):
            return 0, "", ""
        if line.startswith("gh run list "):
            return 0, runs, ""
        if line == commits + "/status":
            return 0, json.dumps({"state": "pending", "sha": rebased, "total_count": 0, "statuses": []}), ""
        if line == commits + "/check-runs?page=1":
            status = ("completed", "success") if clock and clock[-1] - clock[0] >= 1080 else ("in_progress", None)
            listed = [{"name": name, "head_sha": rebased, "status": status[0], "conclusion": status[1]}
                      for name in ("test", "e2e", "integration")]
            return 0, json.dumps({"total_count": 3, "check_runs": listed}), ""
        if line == commits + "/check-runs?page=2":
            return 0, json.dumps({"total_count": 3, "check_runs": []}), ""
        return 1, "", "unexpected: %s\n" % line

    fake_processes(during_wait)
    world = World(monkeypatch, "stack", {"stack-red.sh": (3, ""), "stack-green.sh": (0, cut + "\n")}, ahead=7,
                  opens=url, ancestor=False, rebased=rebased)
    stack_fix = importlib.import_module("veri.stack_fix")
    faked = stack_fix.script

    def script(name, *args, **kwargs):
        if name != "wait-ci.sh":
            return faked(name, *args, **kwargs)
        waits.append(args)
        world.log.append((name,) + args)
        out = io.StringIO()
        with monkeypatch.context() as real:
            for attr, value in originals.items():
                real.setattr(github, attr, value)
                real.setattr(holders[attr], attr, value)
            real.chdir(tmp_path)
            with contextlib.redirect_stdout(out), contextlib.redirect_stderr(io.StringIO()):
                code = wait_ci.main(list(args))
        return code, out.getvalue()

    monkeypatch.setattr(stack_fix, "script", script)

    code, out, err = run_cli(stack_land, ["--now"])

    assert (code, waits, clock[-1] - clock[0] >= 1080) == (0, [(url, "540", "", rebased)] * 2, True), (world.log, err)
    assert world.gh in merge_calls(url, rebased), (world.log, err)
