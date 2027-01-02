"""In-process cases for veri/stack_land.py: the reads after the lock, the merge call and the settle window."""
import importlib
import json
import subprocess

import pytest
from stack_land_support import World
from veri import github_pulls, github_stack


@pytest.fixture
def stack_land():
    return importlib.import_module("veri.stack_land")


@pytest.mark.parametrize("failing, words", [
    ("stack_pulls", "open pull requests from stack-slice-3f2a9c1d0b"),
    ("pr_open", "opening the pull request from stack-slice-3f2a9c1d0b"),
    ("merged_pulls", "pull requests merged into stack"),
    ("merged_pulls not JSON", "pull requests merged into stack"),
    ("git log", "git log"),
])
def test_after_the_lock_is_taken_a_github_read_that_gets_no_answer_or_a_failed_git_read_exits_2_naming_it_the_merge_lock_freed_no_traceback(
        monkeypatch, run_cli, stack_land, failing, words):
    cut = "3f2a9c1d0b7e4a5f6c8d9e0f1a2b3c4d5e6f7a8b"
    world = World(monkeypatch, "stack", {"stack-red.sh": (3, ""), "stack-green.sh": (0, cut + "\n")}, ahead=7,
                  subjects="feat: one (#11)\n")
    git, github = importlib.import_module("veri.git"), importlib.import_module("veri.github")
    faked = git.out

    def no_answer(*args, **kwargs):
        raise github.NoAnswer("", "HTTP 502 Bad Gateway")

    def not_json(*args, **kwargs):
        raise ValueError("Expecting value: line 1 column 1 (char 0)")

    def out(*args, **kwargs):
        if args[:1] == ("log",):
            raise git.GitFailed(args, 128, "fatal: bad revision")
        return faked(*args, **kwargs)

    if failing == "git log":
        monkeypatch.setattr(git, "out", out)
    elif failing == "merged_pulls not JSON":
        monkeypatch.setattr(github_pulls, "merged_pulls", not_json)
    else:
        monkeypatch.setattr(github_pulls if failing == "merged_pulls" else github_stack, failing, no_answer)

    code, out_, err = run_cli(stack_land, ["--now"])

    assert (code, out_, words in err, "Traceback" in err, [ran[:2] for ran in world.scripts[-2:]]) == (
        2, "", True, False, [("merge-lock.sh", "take"), ("merge-lock.sh", "release")]), err


def test_an_unanswered_read_after_the_lock_is_taken_is_refused_saying_it_got_no_answer_the_lock_freed_nothing_merged(
        monkeypatch, run_cli, stack_land):
    cut = "3f2a9c1d0b7e4a5f6c8d9e0f1a2b3c4d5e6f7a8b"
    World(monkeypatch, "stack", {"stack-red.sh": (3, ""), "stack-green.sh": (0, cut + "\n")}, ahead=7)
    github = importlib.import_module("veri.github")

    def no_answer(*args, **kwargs):
        raise github.NoAnswer("", "HTTP 502 Bad Gateway")

    monkeypatch.setattr(github_stack, "pr_open", no_answer)

    code, out, err = run_cli(stack_land, ["--now"])

    assert (code, out, err) == (
        2, "", "stack-land: opening the pull request from stack-slice-3f2a9c1d0b to trunk got no answer: HTTP 502 Bad"
               " Gateway; the merge lock freed, nothing merged\n")


def test_with_origin_default_an_ancestor_of_the_cut_merges_the_slice_pull_request_with_exactly_gh_pr_merge_rebase_match_head_commit_and_no_other_flag(
        monkeypatch, run_cli, stack_land):
    cut, url = "3f2a9c1d0b7e4a5f6c8d9e0f1a2b3c4d5e6f7a8b", "https://github.com/owner/repo/pull/90"
    world = World(monkeypatch, "stack", {"stack-red.sh": (3, ""), "stack-green.sh": (0, cut + "\n")}, ahead=7,
                  opens=url)

    code, out, err = run_cli(stack_land, ["--now"], env={"VERI_GH_DRIVER": "rest"})

    rest_merge = ("gh", "api", "-X", "PUT", "repos/owner/repo/pulls/90/merge", "-f", "merge_method=rebase",
                  "-f", "sha=%s" % cut)
    assert (rest_merge in world.gh, [ran for ran in world.gh if ran[:3] == ("gh", "pr", "merge")]) == (True, []), err


def test_4665_with_the_graphql_driver_and_a_gh_refusing_every_pr_merge_with_a_403_the_land_merges_over_rest_at_the_cut_and_exits_0(
        monkeypatch, run_cli, stack_land):
    cut, url = "3f2a9c1d0b7e4a5f6c8d9e0f1a2b3c4d5e6f7a8b", "https://github.com/owner/repo/pull/90"
    world = World(monkeypatch, "stack", {"stack-red.sh": (3, ""), "stack-green.sh": (0, cut + "\n")}, ahead=7,
                  opens=url)
    rest_merge = ("gh", "api", "-X", "PUT", "repos/owner/repo/pulls/90/merge", "-f", "merge_method=rebase",
                  "-f", "sha=%s" % cut)
    github = importlib.import_module("veri.github")
    read = github.gh_api

    def run_gh(*args, stderr=None):
        world.gh.append(("gh",) + args)
        refused = args[:2] == ("pr", "merge")
        return subprocess.CompletedProcess(["gh", *args], 1 if refused else 0, "",
                                           "GraphQL: HTTP 403: Resource not accessible" if refused else "")

    def gh_api(path, stderr=None):
        if path == "repos/owner/repo/pulls/90" and rest_merge not in world.gh:
            return subprocess.CompletedProcess(["gh", "api", path], 0, json.dumps({"state": "open", "merged": False}), "")
        return read(path, stderr=stderr)

    monkeypatch.setattr(github, "run_gh", run_gh)
    monkeypatch.setattr(github, "gh_api", gh_api)

    code, out, err = run_cli(stack_land, ["--now"], env={
        "VERI_GH_DRIVER": "graphql", "VERI_MERGE_SETTLE_READS": "1", "VERI_MERGE_SETTLE_SLEEP": "0"})

    assert (code, any(call[:3] == ("gh", "pr", "merge") for call in world.gh), rest_merge in world.gh) == (
        0, False, True), err


@pytest.mark.parametrize("refusal", [
    "gh: the base branch policy prohibits the merge. (HTTP 405)",
    "gh: Repository rule violations found (HTTP 405)",
])
def test_a_merge_refused_naming_the_repositorys_rules_exits_2_naming_the_pull_request_the_merge_called_once_never_retried_the_lock_freed(
        monkeypatch, run_cli, stack_land, refusal):
    cut, url = "3f2a9c1d0b7e4a5f6c8d9e0f1a2b3c4d5e6f7a8b", "https://github.com/owner/repo/pull/90"
    world = World(monkeypatch, "stack", {"stack-red.sh": (3, ""), "stack-green.sh": (0, cut + "\n")}, ahead=7,
                  opens=url)
    github = importlib.import_module("veri.github")
    monkeypatch.setattr(github, "run_gh", lambda *args, stderr=None: (
        world.gh.append(("gh",) + args) or subprocess.CompletedProcess(["gh", *args], 1, "", refusal + "\n")))
    pull, reads = "repos/owner/repo/pulls/90", []
    listing = github.gh_api

    def gh_api(path, stderr=None):
        if path == pull:
            reads.append(path)
        return listing(path, stderr=stderr)

    monkeypatch.setattr(github, "gh_api", gh_api)

    code, out, err = run_cli(stack_land, ["--now"], env={"VERI_GH_DRIVER": "graphql"})

    assert (code, out, "stack-land: the merge of %s was refused under the repository's rules (exit 1): %s; the merge lock"
            " freed, nothing retried" % (url, refusal) in err, "Traceback" in err, len(world.gh), reads,
            [ran[:2] for ran in world.scripts[-2:]]) == (
        2, "", True, False, 1, [], [("merge-lock.sh", "take"), ("merge-lock.sh", "release")]), err


def test_4665_a_rest_merge_answering_409_head_not_the_sha_sent_exits_1_naming_the_pull_request_and_the_head_mismatch_the_merge_called_once_no_settle_read_the_lock_freed(
        monkeypatch, run_cli, stack_land):
    cut, url = "3f2a9c1d0b7e4a5f6c8d9e0f1a2b3c4d5e6f7a8b", "https://github.com/owner/repo/pull/90"
    world = World(monkeypatch, "stack", {"stack-red.sh": (3, ""), "stack-green.sh": (0, cut + "\n")}, ahead=7,
                  opens=url)
    github = importlib.import_module("veri.github")
    said = "gh: Head branch was modified. Review and try the merge again. (HTTP 409)"
    monkeypatch.setattr(github, "run_gh", lambda *args, stderr=None: (
        world.gh.append(("gh",) + args) or subprocess.CompletedProcess(["gh", *args], 1, "", said + "\n")))
    pull, reads = "repos/owner/repo/pulls/90", []
    listing = github.gh_api

    def gh_api(path, stderr=None):
        if path == pull:
            reads.append(path)
            return subprocess.CompletedProcess(["gh", "api", path], 0, json.dumps({"state": "open", "merged": False}), "")
        return listing(path, stderr=stderr)

    monkeypatch.setattr(github, "gh_api", gh_api)

    code, out, err = run_cli(stack_land, ["--now"], env={
        "VERI_GH_DRIVER": "graphql", "VERI_MERGE_SETTLE_READS": "1", "VERI_MERGE_SETTLE_SLEEP": "0"})

    assert (code, out, url in err and "head" in err.lower(), len(world.gh), reads,
            [ran[:2] for ran in world.scripts[-2:]]) == (
        1, "", True, 1, [], [("merge-lock.sh", "take"), ("merge-lock.sh", "release")]), err


def test_a_merge_call_that_errors_without_naming_the_rules_then_a_read_of_the_pull_request_answering_merged_within_the_settle_window_is_success_the_merge_called_once(
        monkeypatch, run_cli, stack_land):
    cut, url = "3f2a9c1d0b7e4a5f6c8d9e0f1a2b3c4d5e6f7a8b", "https://github.com/owner/repo/pull/90"
    world = World(monkeypatch, "stack", {"stack-red.sh": (3, ""), "stack-green.sh": (0, cut + "\n")}, ahead=7,
                  opens=url)
    github = importlib.import_module("veri.github")
    monkeypatch.setattr(github, "run_gh", lambda *args, stderr=None: (
        world.gh.append(("gh",) + args) or subprocess.CompletedProcess(["gh", *args], 1, "", "HTTP 502: Bad Gateway\n")))
    pull, answers, reads = "repos/owner/repo/pulls/90", [{"state": "open", "merged": False},
                                                          {"state": "closed", "merged": True}], []
    listing = github.gh_api

    def gh_api(path, stderr=None):
        if path != pull:
            return listing(path, stderr=stderr)
        reads.append(path)
        return subprocess.CompletedProcess(["gh", "api", path], 0, json.dumps(answers[len(reads) - 1]), "")

    monkeypatch.setattr(github, "gh_api", gh_api)
    monkeypatch.setattr(importlib.import_module("veri.merge_common").time, "sleep", lambda seconds: None)

    code, out, err = run_cli(stack_land, ["--now"], env={"VERI_MERGE_SETTLE_READS": "3"})

    assert (code, len(world.gh), reads, [ran[:2] for ran in [ran for ran in world.scripts if ran[0] == "merge-lock.sh"][-2:]]) == (
        0, 1, [pull, pull], [("merge-lock.sh", "take"), ("merge-lock.sh", "release")]), err


def test_after_a_merge_call_that_exits_non_zero_the_settle_window_waits_before_its_first_read_of_the_pull_request(
        monkeypatch, run_cli, stack_land):
    cut, url = "3f2a9c1d0b7e4a5f6c8d9e0f1a2b3c4d5e6f7a8b", "https://github.com/owner/repo/pull/90"
    world = World(monkeypatch, "stack", {"stack-red.sh": (3, ""), "stack-green.sh": (0, cut + "\n")}, ahead=7,
                  opens=url)
    github = importlib.import_module("veri.github")
    monkeypatch.setattr(github, "run_gh", lambda *args, stderr=None: (
        world.gh.append(("gh",) + args) or subprocess.CompletedProcess(["gh", *args], 1, "", "HTTP 502: Bad Gateway\n")))
    pull, waited_and_read = "repos/owner/repo/pulls/90", []
    listing = github.gh_api

    def gh_api(path, stderr=None):
        if path == pull:
            waited_and_read.append("read")
        return listing(path, stderr=stderr)

    monkeypatch.setattr(github, "gh_api", gh_api)
    monkeypatch.setattr(importlib.import_module("veri.merge_common").time, "sleep",
                        lambda seconds: waited_and_read.append(("wait", seconds)))

    code, out, err = run_cli(stack_land, ["--now"], env={
        "VERI_GH_DRIVER": "rest", "VERI_MERGE_SETTLE_READS": "3", "VERI_MERGE_SETTLE_SLEEP": "7"})

    assert (code, waited_and_read) == (0, [("wait", 7), "read"]), err


def test_after_a_merge_call_that_exits_0_the_settle_window_reads_the_pull_request_first_with_no_wait_before_it(
        monkeypatch, run_cli, stack_land):
    cut, url = "3f2a9c1d0b7e4a5f6c8d9e0f1a2b3c4d5e6f7a8b", "https://github.com/owner/repo/pull/90"
    World(monkeypatch, "stack", {"stack-red.sh": (3, ""), "stack-green.sh": (0, cut + "\n")}, ahead=7, opens=url)
    github = importlib.import_module("veri.github")
    pull, waited_and_read = "repos/owner/repo/pulls/90", []
    listing = github.gh_api

    def gh_api(path, stderr=None):
        if path == pull:
            waited_and_read.append("read")
        return listing(path, stderr=stderr)

    monkeypatch.setattr(github, "gh_api", gh_api)
    monkeypatch.setattr(importlib.import_module("veri.merge_common").time, "sleep",
                        lambda seconds: waited_and_read.append(("wait", seconds)))

    code, out, err = run_cli(stack_land, ["--now"], env={
        "VERI_GH_DRIVER": "rest", "VERI_MERGE_SETTLE_READS": "3", "VERI_MERGE_SETTLE_SLEEP": "7"})

    assert (code, waited_and_read) == (0, ["read"]), err


def test_a_pull_request_not_reading_merged_by_the_end_of_the_settle_window_exits_2_naming_the_last_state_read_the_merge_called_once_the_lock_freed(
        monkeypatch, run_cli, stack_land):
    cut, url = "3f2a9c1d0b7e4a5f6c8d9e0f1a2b3c4d5e6f7a8b", "https://github.com/owner/repo/pull/90"
    world = World(monkeypatch, "stack", {"stack-red.sh": (3, ""), "stack-green.sh": (0, cut + "\n")}, ahead=7,
                  opens=url)
    github = importlib.import_module("veri.github")
    monkeypatch.setattr(github, "run_gh", lambda *args, stderr=None: (
        world.gh.append(("gh",) + args) or subprocess.CompletedProcess(["gh", *args], 1, "", "HTTP 502: Bad Gateway\n")))
    pull, answers, reads = "repos/owner/repo/pulls/90", [{"state": "open", "merged": False},
                                                          {"state": "closed", "merged": False}], []
    listing = github.gh_api

    def gh_api(path, stderr=None):
        if path != pull:
            return listing(path, stderr=stderr)
        reads.append(path)
        return subprocess.CompletedProcess(["gh", "api", path], 0, json.dumps(answers[len(reads) - 1]), "")

    monkeypatch.setattr(github, "gh_api", gh_api)
    monkeypatch.setattr(importlib.import_module("veri.merge_common").time, "sleep", lambda seconds: None)

    code, out, err = run_cli(stack_land, ["--now"], env={"VERI_MERGE_SETTLE_READS": "2"})

    assert (code, out, url in err, "'closed'" in err, "'open'" in err, "Traceback" in err, len(world.gh), reads,
            [ran[:2] for ran in world.scripts[-2:]]) == (
        2, "", True, True, False, False, 1, [pull, pull], [("merge-lock.sh", "take"), ("merge-lock.sh", "release")]), err


@pytest.mark.parametrize("name, value", [("VERI_MERGE_SETTLE_READS", "0"), ("VERI_MERGE_SETTLE_READS", "ten"),
                                         ("VERI_MERGE_SETTLE_SLEEP", "-1"), ("VERI_MERGE_SETTLE_SLEEP", "soon")])
def test_an_unusable_settle_window_tunable_exits_2_naming_it_before_any_script_runs(
        monkeypatch, run_cli, stack_land, name, value):
    cut = "3f2a9c1d0b7e4a5f6c8d9e0f1a2b3c4d5e6f7a8b"
    world = World(monkeypatch, "stack", {"stack-red.sh": (3, ""), "stack-green.sh": (0, cut + "\n")}, ahead=7)

    code, out, err = run_cli(stack_land, ["--now"], env={name: value})

    assert (code, out, name in err, value in err, world.scripts) == (2, "", True, True, []), err


@pytest.mark.parametrize("answers, code", [((None, {"state": "closed", "merged": True}), 0), ((None, None), 2)])
def test_a_read_of_the_pull_request_with_no_answer_in_the_settle_window_is_read_again_and_a_window_ending_unanswered_exits_2_the_lock_freed(
        monkeypatch, run_cli, stack_land, answers, code):
    cut, url = "3f2a9c1d0b7e4a5f6c8d9e0f1a2b3c4d5e6f7a8b", "https://github.com/owner/repo/pull/90"
    world = World(monkeypatch, "stack", {"stack-red.sh": (3, ""), "stack-green.sh": (0, cut + "\n")}, ahead=7,
                  opens=url)
    github = importlib.import_module("veri.github")
    monkeypatch.setattr(github, "run_gh", lambda *args, stderr=None: (
        world.gh.append(("gh",) + args) or subprocess.CompletedProcess(["gh", *args], 1, "", "HTTP 502: Bad Gateway\n")))
    pull, reads = "repos/owner/repo/pulls/90", []
    listing = github.gh_api

    def gh_api(path, stderr=None):
        if path != pull:
            return listing(path, stderr=stderr)
        reads.append(path)
        answer = answers[len(reads) - 1]
        if answer is None:
            raise github.NoAnswer("", "HTTP 502 Bad Gateway")
        return subprocess.CompletedProcess(["gh", "api", path], 0, json.dumps(answer), "")

    monkeypatch.setattr(github, "gh_api", gh_api)
    monkeypatch.setattr(importlib.import_module("veri.merge_common").time, "sleep", lambda seconds: None)

    exit_code, out, err = run_cli(stack_land, ["--now"], env={"VERI_MERGE_SETTLE_READS": "2"})

    assert (exit_code, "Traceback" in err, len(world.gh), reads, [ran[:2] for ran in [ran for ran in world.scripts if ran[0] == "merge-lock.sh"][-2:]]) == (
        code, False, 1, [pull, pull], [("merge-lock.sh", "take"), ("merge-lock.sh", "release")]), err


def test_6313_the_merge_call_stack_land_makes_is_noted_once_through_the_real_run_gh(
        monkeypatch, run_cli, stack_land, tmp_path, fake_processes):
    cut, url = "3f2a9c1d0b7e4a5f6c8d9e0f1a2b3c4d5e6f7a8b", "https://github.com/owner/repo/pull/90"
    github = importlib.import_module("veri.github")
    run_gh = github.run_gh
    World(monkeypatch, "stack", {"stack-red.sh": (3, ""), "stack-green.sh": (0, cut + "\n")}, ahead=7, opens=url)
    monkeypatch.setattr(github, "run_gh", run_gh)
    monkeypatch.setattr(github_stack, "stack_pulls", lambda head, base: [])
    gh = fake_processes.answers({"gh api -X PUT": (0, "", "")})

    code, _, err = run_cli(stack_land, ["--now"])
    ran = gh.argvs

    noted = [json.loads(line) for file in (tmp_path / "gh-calls").glob("*") for line in file.read_text().splitlines()]
    merges = [(call["method"], call["path"], call["exit"]) for call in noted if call["path"].endswith("/merge")]
    assert (merges, [argv[:5] for argv in ran], code) == (
        [("PUT", "repos/{owner}/{repo}/pulls/{n}/merge", 0)],
        [["gh", "api", "-X", "PUT", "repos/owner/repo/pulls/90/merge"]], 0), err
