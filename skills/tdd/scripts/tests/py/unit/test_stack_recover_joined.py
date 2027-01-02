"""stack_recover.py: the joined commits are pushed, then the stack, and the merged runs are cleaned up."""
import importlib
import json
import os

import pytest
from stack_recover_support import BASE, TIP, URL, World


@pytest.fixture
def stack_recover():
    return importlib.import_module("veri.stack_recover")


A, B, C = "a" * 40, "b" * 40, "c" * 40  # origin/<stack>..<stack>, oldest first: A and C joined offline, B not


OA = "0" * 40  # origin/tdd/11-a as fetched; origin has no tdd/12-b


PR11, PR12 = "https://github.com/owner/repo/pull/11", "https://github.com/owner/repo/pull/12"


JOINED = {A: PR11 + " tdd/11-a\n", C: PR12 + " tdd/12-b\n"}


def joined_world(monkeypatch, tmp_path, trailers=JOINED, **kwargs):
    """A local stack three commits above origin's, A, B and C, two of them joined offline: A for tdd/11-a, on origin at
    OA, and C for tdd/12-b, which origin lacks."""
    return World(monkeypatch, tmp_path, commits=(A, B, C), trailers=trailers, branches={"tdd/11-a": OA}, **kwargs)


@pytest.mark.parametrize("case", ["pushed", "refused", "garbled"])
def test_each_joined_commit_is_pushed_to_its_branch_oldest_first_leased_on_origin_as_fetched_and_a_refused_lease_or_a_garbled_trailer_exits_1_the_stack_not_pushed(
        monkeypatch, tmp_path, run_cli, stack_recover, case):
    trailers = dict(JOINED, **{B: "not-a-url tdd/13-c\n"}) if case == "garbled" else JOINED
    pushes = {"refs/heads/tdd/11-a": (1, " ! [rejected]  a -> tdd/11-a (stale info)\n")} if case == "refused" else None
    world = joined_world(monkeypatch, tmp_path, trailers=trailers, pushes=pushes)

    code, out, err = run_cli(stack_recover, [])

    first = ("push", "--force-with-lease=tdd/11-a:" + OA, "origin", A + ":refs/heads/tdd/11-a")
    second = ("push", "--force-with-lease=tdd/12-b:", "origin", C + ":refs/heads/tdd/12-b")
    if case == "pushed":
        assert world.pushed[:2] == [first, second], err
    else:
        named = "tdd/11-a" if case == "refused" else B
        assert (code, out, err.count("\n"), named in err, world.pushed, world.scripts[-1][:2]) == (
            1, "", 1, True, [first] if case == "refused" else [], ("merge-lock.sh", "release")), err


@pytest.mark.parametrize("case, code", [("pushed", None), ("no joins", None), ("refused", 1), ("failed", 2)])
def test_then_the_stack_is_pushed_leased_on_origin_stack_as_fetched_never_forced_a_refused_lease_exit_1_another_failure_exit_2(
        monkeypatch, tmp_path, run_cli, stack_recover, case, code):
    said = {"refused": (1, " ! [rejected]  stack -> stack (stale info)\n"), "failed": (128, "fatal: the remote hung up\n")}
    world = joined_world(monkeypatch, tmp_path, trailers={} if case == "no joins" else JOINED,
                         pushes={"refs/heads/stack": said[case]} if case in said else None)

    got, out, err = run_cli(stack_recover, [])

    stack = ("push", "--force-with-lease=stack:" + BASE, "origin", TIP + ":refs/heads/stack")
    pushes = [args for args in world.pushed if "--delete" not in args]
    assert (pushes[-1], [arg for args in pushes for arg in args if arg in ("--force", "-f")]) == (stack, []), err
    if code:
        assert (got, out, err.count("\n"), "stack" in err, len(pushes)) == (code, "", 1, True, 3), err


def test_a_joined_pull_request_not_reading_merged_over_the_settle_window_exits_2_naming_it_and_its_last_state_the_stack_left_as_pushed(
        monkeypatch, tmp_path, run_cli, stack_recover):
    world = joined_world(monkeypatch, tmp_path, pulls={12: {"state": "open", "merged": False}})

    code, out, err = run_cli(stack_recover, [], env={"VERI_MERGE_SETTLE_READS": "2", "VERI_MERGE_SETTLE_SLEEP": "0"})

    reads = [call for call in world.log if call[0] == "gh"]
    assert (code, out, err.count("\n"), PR12 in err, "'open'" in err, reads) == (
        2, "", 1, True, True, [("gh", "repos/owner/repo/pulls/11"), ("gh", "repos/owner/repo/pulls/12"),
                               ("gh", "repos/owner/repo/pulls/12")]), err
    assert ([args for args in world.pushed if "--delete" in args], world.pushed[-1][-1], world.scripts[-1][:2]) == (
        [], TIP + ":refs/heads/stack", ("merge-lock.sh", "release")), err


def deletes(n, branch, sha):
    """The two deletes a joined run's cleanup pushes: its branch, leased on the commit pushed to it, and its records."""
    return [("git", "push", "--force-with-lease=%s:%s" % (branch, sha), "origin", "--delete", branch),
            ("git", "push", "origin", "--delete", "refs/veri/runs/%d" % n)]


def test_once_every_joined_pull_request_reads_merged_frees_the_lock_deletes_each_runs_branch_and_records_runs_stack_pr_sh_and_prints_the_tip_and_its_url(
        monkeypatch, tmp_path, run_cli, stack_recover):
    world = joined_world(monkeypatch, tmp_path)

    code, out, err = run_cli(stack_recover, [])

    release = ("merge-lock.sh", "release", "--pid", str(os.getpid()))
    tail = [call for call in world.log[world.log.index(release):] if not any("veri-runs/" in arg for arg in call)]
    assert (code, out, tail) == (
        0, "%s %s\n" % (TIP, URL), [release] + deletes(11, "tdd/11-a", A) + deletes(12, "tdd/12-b", C) + [
            ("stack-pr.sh",)]), err


def test_once_every_joined_pull_request_reads_merged_deletes_each_runs_origin_branch_veri_runs_n_too(
        monkeypatch, tmp_path, run_cli, stack_recover):
    world = joined_world(monkeypatch, tmp_path)

    code, out, err = run_cli(stack_recover, [])

    removed = sorted(args[-1] for args in world.pushed if "--delete" in args and "veri-runs/" in args[-1])
    assert (code, removed) == (0, ["refs/heads/veri-runs/11", "refs/heads/veri-runs/12"]), err


def test_5494_a_cloud_cleanups_refused_delete_of_branch_veri_runs_n_records_it_owed_on_issue_n_with_the_label(
        monkeypatch, tmp_path, run_cli, stack_recover):
    monkeypatch.setenv("CLAUDE_CODE_REMOTE", "true")
    writes = []
    github = importlib.import_module("veri.github")
    monkeypatch.setattr(github, "gh_comment_post", lambda number, body: writes.append(("comment", str(number), body.split("\n")[0])))
    monkeypatch.setattr(github, "issue_comments", lambda number: [])
    monkeypatch.setattr(github, "gh_issue_add_label", lambda number, label: writes.append(("label", str(number), label)))
    monkeypatch.setattr(github, "gh_label_ensure", lambda label: None)
    refused = (1, "remote: Write access not permitted through this proxy\n")
    joined_world(monkeypatch, tmp_path, pushes={"refs/heads/veri-runs/11": refused})

    run_cli(stack_recover, [])

    assert writes == [("comment", "11", "veri-owed: delete refs/heads/veri-runs/11"), ("label", "11", "veri-owed")]


def test_5600_a_cloud_cleanups_delete_of_branch_veri_runs_n_answered_remote_ref_does_not_exist_records_nothing_owed(
        monkeypatch, tmp_path, run_cli, stack_recover):
    monkeypatch.setenv("CLAUDE_CODE_REMOTE", "true")
    writes = []
    github = importlib.import_module("veri.github")
    monkeypatch.setattr(github, "gh_comment_post", lambda number, body: writes.append(("comment", str(number), body.split("\n")[0])))
    monkeypatch.setattr(github, "issue_comments", lambda number: [])
    monkeypatch.setattr(github, "gh_issue_add_label", lambda number, label: writes.append(("label", str(number), label)))
    monkeypatch.setattr(github, "gh_label_ensure", lambda label: None)
    gone = (1, "error: unable to delete 'refs/heads/veri-runs/11': remote ref does not exist\n")
    joined_world(monkeypatch, tmp_path, pushes={"refs/heads/veri-runs/11": gone})

    run_cli(stack_recover, [])

    assert writes == []


def test_5494_outside_a_cloud_session_a_refused_delete_of_branch_veri_runs_n_records_no_veri_owed_comment_or_label(
        monkeypatch, tmp_path, run_cli, stack_recover):
    monkeypatch.delenv("CLAUDE_CODE_REMOTE", raising=False)
    writes = []
    github = importlib.import_module("veri.github")
    monkeypatch.setattr(github, "gh_comment_post", lambda number, body: writes.append(("comment", str(number), body.split("\n")[0])))
    monkeypatch.setattr(github, "gh_issue_add_label", lambda number, label: writes.append(("label", str(number), label)))
    monkeypatch.setattr(github, "gh_label_ensure", lambda label: None)
    refused = (1, "remote: Write access not permitted through this proxy\n")
    joined_world(monkeypatch, tmp_path, pushes={"refs/heads/veri-runs/11": refused})

    run_cli(stack_recover, [])

    assert writes == []


@pytest.mark.parametrize("exit", [2, 3])
def test_stack_pr_sh_exiting_2_or_3_exits_2_naming_it_printing_nothing_the_pushes_and_deletes_kept(
        monkeypatch, tmp_path, run_cli, stack_recover, exit):
    world = joined_world(monkeypatch, tmp_path, answers={"stack-pr.sh": (exit, "")})

    code, out, err = run_cli(stack_recover, [])

    removed = [("git",) + args for args in world.pushed if "--delete" in args and not any("veri-runs/" in a for a in args)]
    assert (code, out, err.count("\n"), "stack-pr.sh exits %d" % exit in err, removed) == (
        2, "", 1, True, deletes(11, "tdd/11-a", A) + deletes(12, "tdd/12-b", C)), err


GONE = "error: unable to delete '%s': remote ref does not exist\n"


@pytest.mark.parametrize("pushes, code, named", [
    ({"tdd/11-a": (1, "error: failed to push some refs\n")}, 2, "tdd/11-a"),
    ({"refs/veri/runs/12": (128, "fatal: the remote end hung up\n")}, 2, "refs/veri/runs/12"),
    ({"tdd/11-a": (1, GONE % "tdd/11-a"), "refs/veri/runs/12": (1, GONE % "refs/veri/runs/12")}, 0, None),
], ids=["branch", "records", "already-gone"])
def test_a_failed_delete_exits_2_naming_it_printing_nothing_and_still_runs_stack_pr_sh_while_a_ref_already_gone_is_deleted(
        monkeypatch, tmp_path, run_cli, stack_recover, pushes, code, named):
    world = joined_world(monkeypatch, tmp_path, pushes=pushes)

    got, out, err = run_cli(stack_recover, [])

    assert (got, out, world.scripts[-1]) == (code, "" if code else "%s %s\n" % (TIP, URL), ("stack-pr.sh",)), err
    if named:
        assert [line for line in err.splitlines() if named in line] != [], err


@pytest.mark.parametrize("trailer", ["https://example.test/pull/11 tdd/11-a", PR11 + " tdd/11-a extra", PR11,
                                     PR11 + " tdd/11-a\n" + PR12 + " tdd/12-b"])
def test_a_trailer_whose_url_is_no_repositorys_pull_request_or_that_is_not_two_words_exits_1_naming_the_commit_nothing_pushed(
        monkeypatch, tmp_path, run_cli, stack_recover, trailer):
    world = joined_world(monkeypatch, tmp_path, trailers=dict(JOINED, **{A: trailer + "\n"}))

    code, out, err = run_cli(stack_recover, [])

    assert (code, out, err.count("\n"), A in err, world.pushed) == (1, "", 1, True, []), err


def test_a_joined_branch_naming_no_run_has_its_branch_deleted_and_no_records_ref(
        monkeypatch, tmp_path, run_cli, stack_recover):
    world = World(monkeypatch, tmp_path, commits=(A,), trailers={A: PR11 + " feature-a\n"})

    code, out, err = run_cli(stack_recover, [])

    assert (code, [args for args in world.pushed if "--delete" in args]) == (
        0, [("push", "--force-with-lease=feature-a:" + A, "origin", "--delete", "feature-a")]), err


def test_a_failed_read_of_the_joined_range_exits_2_naming_it_nothing_pushed_the_lock_freed(
        monkeypatch, tmp_path, run_cli, stack_recover):
    world = joined_world(monkeypatch, tmp_path, log_fails=True)

    code, out, err = run_cli(stack_recover, [])

    assert (code, out, err.count("\n"), "origin/stack..stack" in err and "nothing pushed" in err, world.pushed,
            world.scripts[-1][:2]) == (2, "", 1, True, [], ("merge-lock.sh", "release")), err


@pytest.mark.parametrize("interrupt", [KeyboardInterrupt, SystemExit])
def test_an_interrupt_after_the_merge_lock_was_taken_frees_the_lock_before_it_ends_the_recovery(
        monkeypatch, tmp_path, stack_recover, interrupt):
    world = joined_world(monkeypatch, tmp_path)

    def interrupted(*args, cwd=None):
        raise interrupt()

    monkeypatch.setattr(importlib.import_module("veri.git"), "network", interrupted)

    with pytest.raises(interrupt):
        stack_recover.main([])

    assert [ran[:2] for ran in world.scripts] == [("merge-lock.sh", "take"), ("merge-lock.sh", "release")]


def test_a_pull_request_read_answering_no_json_or_no_json_object_is_read_again_within_the_settle_window(
        monkeypatch, tmp_path, run_cli, stack_recover):
    world = joined_world(monkeypatch, tmp_path, pulls={11: ["not json", "[1]", json.dumps({"merged": True})]})

    code, out, err = run_cli(stack_recover, [], env={"VERI_MERGE_SETTLE_READS": "3", "VERI_MERGE_SETTLE_SLEEP": "0"})

    reads = [call[1].rsplit("/", 1)[1] for call in world.log if call[0] == "gh"]
    assert (code, out, reads) == (0, "%s %s\n" % (TIP, URL), ["11", "11", "11", "12"]), err


def test_an_issue_join_whose_branch_exists_locally_pushes_its_commit_to_it_then_the_stack_reads_no_pull_request_and_exits_0_printing_the_tip(
        monkeypatch, tmp_path, run_cli, stack_recover):
    world = World(monkeypatch, tmp_path, commits=(A,), trailers={A: "issue#11 tdd/11-a\n"},
                  refs={"refs/heads/stack": TIP, "refs/remotes/origin/stack": BASE, "refs/heads/tdd/11-a": A})

    code, out, err = run_cli(stack_recover, [])

    written = [args[-1] for args in world.pushed if "--delete" not in args]
    reads = [call for call in world.log if call[0] == "gh"]
    assert (code, out.split()[:1], written, reads) == (
        0, [TIP], [A + ":refs/heads/tdd/11-a", TIP + ":refs/heads/stack"], []), err


def test_an_issue_join_whose_branch_does_not_exist_locally_pushes_nothing_to_it_still_pushes_the_stack_and_exits_0(
        monkeypatch, tmp_path, run_cli, stack_recover):
    world = World(monkeypatch, tmp_path, commits=(A,), trailers={A: "issue#11 tdd/11-a\n"})

    code, out, err = run_cli(stack_recover, [])

    written = [args[-1] for args in world.pushed if "--delete" not in args]
    assert (code, written) == (0, [TIP + ":refs/heads/stack"]), err
