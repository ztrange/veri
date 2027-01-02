"""In-process cases for owed-ops.sh: replays the operations a cloud session recorded owed."""
import importlib

from owed_ops_support import _owed

from gh_login import answer_user


def test_no_verb_or_an_unknown_verb_prints_the_usage_line_naming_record_too_exits_2_and_calls_neither_gh_nor_git_5553(
        run_cli, fake_processes):
    fake = fake_processes.answers({})
    module = importlib.import_module("veri.owed_ops")

    results = [run_cli(module, argv) for argv in ([], ["replay"])]

    usage = "usage: owed-ops.sh drain | prune | record <issue> <operation> [<message-file>]\n"
    assert ([r[:2] + (r[2],) for r in results], fake.calls) == ([(2, "", usage)] * 2, [])


def test_drain_replays_an_unanswered_owed_delete_on_a_closed_issue_answers_it_and_removes_the_label(
        run_cli, monkeypatch, fake_processes, tmp_path):
    module, seen = _owed(monkeypatch, fake_processes, tmp_path, ["### ⛔ Bailed — green", "veri-owed: delete refs/veri/runs/77\n"])

    code, out, err = run_cli(module, ["drain"])

    assert code == 0
    assert all("--label" in args and "veri-owed" in args and "--state" in args and "all" in args
               for args in seen["listed"]) and seen["listed"]
    assert "git push origin --delete refs/veri/runs/77" in seen["git"].calls
    assert seen["writes"] == [("comment", 77, "veri-owed-done: delete refs/veri/runs/77"), ("unlabel", 77, "veri-owed")]


def test_drain_does_not_replay_an_owed_delete_a_later_done_comment_answers_and_removes_the_label(
        run_cli, monkeypatch, fake_processes, tmp_path):
    module, seen = _owed(monkeypatch, fake_processes, tmp_path, [
        "veri-owed: delete refs/veri/runs/77\n", "veri-owed-done: delete refs/veri/runs/77\n"])

    code, out, err = run_cli(module, ["drain"])

    assert (code, [c for c in seen["git"].calls if c.startswith("git push")], seen["writes"]) == (
        0, [], [("unlabel", 77, "veri-owed")])


def test_drain_replays_an_owed_delete_whose_only_done_comment_comes_before_it(
        run_cli, monkeypatch, fake_processes, tmp_path):
    module, seen = _owed(monkeypatch, fake_processes, tmp_path, [
        "veri-owed: delete refs/veri/runs/77\n", "veri-owed-done: delete refs/veri/runs/77\n",
        "veri-owed: delete refs/veri/runs/77\n"])

    code, out, err = run_cli(module, ["drain"])

    assert (code, [c for c in seen["git"].calls if c.startswith("git push")], seen["writes"]) == (
        0, ["git push origin --delete refs/veri/runs/77"],
        [("comment", 77, "veri-owed-done: delete refs/veri/runs/77"), ("unlabel", 77, "veri-owed")])


def test_drain_counts_a_replayed_delete_of_a_ref_origin_no_longer_has_as_done(run_cli, monkeypatch, fake_processes, tmp_path):
    module, seen = _owed(monkeypatch, fake_processes, tmp_path, ["veri-owed: delete refs/veri/runs/77\n"],
                         push=(1, "", "error: unable to delete 'refs/veri/runs/77': remote ref does not exist\n"))

    code, out, err = run_cli(module, ["drain"])

    assert (code, seen["writes"]) == (
        0, [("comment", 77, "veri-owed-done: delete refs/veri/runs/77"), ("unlabel", 77, "veri-owed")])


def test_drain_whose_replay_fails_posts_no_answer_keeps_the_label_names_issue_and_operation_and_exits_1(
        run_cli, monkeypatch, fake_processes, tmp_path):
    module, seen = _owed(monkeypatch, fake_processes, tmp_path, ["veri-owed: delete refs/veri/runs/77\n"],
                         push=(1, "", "remote: Permission to r.git denied\n"))

    code, out, err = run_cli(module, ["drain"])

    assert (code, seen["writes"], "#77" in err, "delete refs/veri/runs/77" in err) == (1, [], True, True)


def test_drain_exits_2_replaying_nothing_when_gh_does_not_answer_the_listing_or_a_comments_read(
        run_cli, monkeypatch, fake_processes, tmp_path):
    module, seen = _owed(monkeypatch, fake_processes, tmp_path, ["veri-owed: delete refs/veri/runs/77\n"])
    github, results = module.github, []

    def no_answer(*args):
        raise github.NoAnswer("", "HTTP 502")

    for home, faked in ((github, "issue_comments"), (module.github_issues, "gh_issue_list")):
        monkeypatch.setattr(home, faked, no_answer)
        results.append(run_cli(module, ["drain"])[0])

    assert (results, [c for c in seen["git"].calls if c.startswith("git push")], seen["writes"]) == ([2, 2], [], [])


def test_drain_in_a_cloud_session_refuses_with_one_line_exit_2_and_calls_neither_gh_nor_git(run_cli, fake_processes):
    fake = fake_processes.answers({})
    module = importlib.import_module("veri.owed_ops")

    code, out, err = run_cli(module, ["drain"], env={"CLAUDE_CODE_REMOTE": "true"})

    assert (code, len(err.splitlines()), "proxy" in err, fake.calls) == (2, 1, True, [])


def test_drain_does_not_replay_an_owed_delete_a_stranger_commented(run_cli, monkeypatch, fake_processes, tmp_path):
    module, seen = _owed(monkeypatch, fake_processes, tmp_path, [
        {"body": "veri-owed: delete refs/veri/runs/77\n", "user": {"login": "stranger"}, "author_association": "NONE"}])

    code, out, err = run_cli(module, ["drain"])

    assert (code, [c for c in seen["git"].calls if c.startswith("git push")], seen["writes"]) == (
        0, [], [("unlabel", 77, "veri-owed")])


def test_drain_does_not_replay_a_trusted_owed_line_whose_run_is_not_all_digits(
        run_cli, monkeypatch, fake_processes, tmp_path):
    module, seen = _owed(monkeypatch, fake_processes, tmp_path, [
        "veri-owed: delete refs/veri/runs/77x\n", "veri-owed: delete refs/veri/runs/../../heads/main\n"])

    code, out, err = run_cli(module, ["drain"])

    assert (code, [c for c in seen["git"].calls if c.startswith("git push")], seen["writes"]) == (
        0, [], [("unlabel", 77, "veri-owed")])


def test_drain_replays_an_owners_owed_delete_when_gh_refuses_the_gh_users_login_read(
        run_cli, monkeypatch, fake_processes, tmp_path):
    module, seen = _owed(monkeypatch, fake_processes, tmp_path, ["veri-owed: delete refs/veri/runs/77\n"])
    answer_user(monkeypatch, returncode=1, stderr="HTTP 403: Resource not accessible by integration")

    code, out, err = run_cli(module, ["drain"])

    assert (code, "git push origin --delete refs/veri/runs/77" in seen["git"].calls, seen["writes"]) == (
        0, True, [("comment", 77, "veri-owed-done: delete refs/veri/runs/77"), ("unlabel", 77, "veri-owed")])


def test_drain_never_replays_an_owed_delete_github_actions_bot_commented(run_cli, monkeypatch, fake_processes, tmp_path):
    module, seen = _owed(monkeypatch, fake_processes, tmp_path, [
        {"body": "veri-owed: delete refs/veri/runs/77\n", "user": {"login": "github-actions[bot]"},
         "author_association": "NONE"}])
    answer_user(monkeypatch, "github-actions[bot]")

    code, out, err = run_cli(module, ["drain"])

    assert (code, [c for c in seen["git"].calls if c.startswith("git push")], seen["writes"]) == (
        0, [], [("unlabel", 77, "veri-owed")])


def test_drain_does_not_replay_an_earlier_owed_delete_github_actions_bot_answered_with_a_done_comment(
        run_cli, monkeypatch, fake_processes, tmp_path):
    module, seen = _owed(monkeypatch, fake_processes, tmp_path, [
        "veri-owed: delete refs/veri/runs/76\n",
        {"body": "veri-owed-done: delete refs/veri/runs/76\n", "user": {"login": "github-actions[bot]"},
         "author_association": "NONE"},
        "veri-owed: delete refs/veri/runs/77\n"])

    code, out, err = run_cli(module, ["drain"])

    assert (code, [c for c in seen["git"].calls if c.startswith("git push")], seen["writes"]) == (
        0, ["git push origin --delete refs/veri/runs/77"],
        [("comment", 77, "veri-owed-done: delete refs/veri/runs/77"), ("unlabel", 77, "veri-owed")])


def test_drain_replays_an_owed_delete_whose_done_comment_an_untrusted_non_bot_author_posted(
        run_cli, monkeypatch, fake_processes, tmp_path):
    module, seen = _owed(monkeypatch, fake_processes, tmp_path, [
        "veri-owed: delete refs/veri/runs/77\n",
        {"body": "veri-owed-done: delete refs/veri/runs/77\n", "user": {"login": "stranger"},
         "author_association": "NONE"}])

    code, out, err = run_cli(module, ["drain"])

    assert (code, [c for c in seen["git"].calls if c.startswith("git push")], seen["writes"]) == (
        0, ["git push origin --delete refs/veri/runs/77"],
        [("comment", 77, "veri-owed-done: delete refs/veri/runs/77"), ("unlabel", 77, "veri-owed")])


def test_drain_leaves_the_label_on_an_issue_given_an_owed_line_while_the_label_is_being_removed_6013(
        run_cli, monkeypatch, fake_processes, tmp_path):
    comments, labels = ["veri-owed: delete refs/veri/runs/77\n"], {"veri-owed"}
    module, seen = _owed(monkeypatch, fake_processes, tmp_path, comments)

    def removed(number, label):
        comments.append("veri-owed: tag v0.1926 %s\n" % ("a" * 40))
        labels.discard(label)

    monkeypatch.setattr(module.github, "gh_issue_remove_label", removed)
    monkeypatch.setattr(module.github, "gh_issue_add_label", lambda number, label: labels.add(label))
    monkeypatch.setattr(module.github, "gh_label_ensure", lambda label: None)

    run_cli(module, ["drain"])

    assert labels == {"veri-owed"}


def test_drain_whose_second_comments_read_gets_no_answer_leaves_the_label_on_the_issue_and_exits_2_6013(
        run_cli, monkeypatch, fake_processes, tmp_path):
    module, seen = _owed(monkeypatch, fake_processes, tmp_path, ["veri-owed: delete refs/veri/runs/77\n"])
    github, labels, reads = module.github, {"veri-owed"}, []
    answered = github.issue_comments

    def first_read_only(number):
        reads.append(number)
        if len(reads) > 1:
            raise github.NoAnswer("", "HTTP 502")
        return answered(number)

    monkeypatch.setattr(github, "issue_comments", first_read_only)
    monkeypatch.setattr(github, "gh_issue_remove_label", lambda number, label: labels.discard(label))
    monkeypatch.setattr(github, "gh_issue_add_label", lambda number, label: labels.add(label))

    code, out, err = run_cli(module, ["drain"])

    assert (code, labels) == (2, {"veri-owed"})
