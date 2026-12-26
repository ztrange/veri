"""In-process cases for owed-ops.sh: replays the operations a cloud session recorded owed."""
import fnmatch
import importlib
import json


def test_no_verb_or_an_unknown_verb_prints_the_usage_line_naming_record_too_exits_2_and_calls_neither_gh_nor_git_5553(
        run_cli, fake_processes):
    fake = fake_processes.answers({})
    module = importlib.import_module("veri.owed_ops")

    results = [run_cli(module, argv) for argv in ([], ["replay"])]

    usage = "usage: owed-ops.sh drain | prune | record <issue> <operation> [<message-file>]\n"
    assert ([r[:2] + (r[2],) for r in results], fake.calls) == ([(2, "", usage)] * 2, [])


def _owed(monkeypatch, fake_processes, tmp_path, comments, push=(0, "", ""), state="CLOSED"):
    """veri.owed_ops with gh faked: issue 77, in <state> and labelled veri-owed, holds <comments> (a text is the owner's
    comment); origin answers <push>."""
    monkeypatch.chdir(tmp_path)
    module = importlib.import_module("veri.owed_ops")
    github, seen = module.github, {"listed": [], "writes": []}

    def listed(*args):
        seen["listed"].append(args)
        return json.dumps([{"number": 77, "state": state}])

    monkeypatch.setattr(github, "gh_issue_list", listed)
    monkeypatch.setattr(importlib.import_module("veri.author_trust"), "authenticated_login", lambda: "veri-bot")
    monkeypatch.setattr(github, "issue_comments", lambda number: [
        body if isinstance(body, dict) else {"body": body, "user": {"login": "owner"}, "author_association": "OWNER"}
        for body in comments] + [
        {"body": body, "user": {"login": "github-actions[bot]"}, "author_association": "NONE"}
        for kind, *_, body in seen["writes"] if kind == "comment"])
    monkeypatch.setattr(github, "gh_comment_post", lambda number, body: seen["writes"].append(("comment", number, body)))
    monkeypatch.setattr(github, "gh_issue_remove_label",
                        lambda number, label: seen["writes"].append(("unlabel", number, label)))
    seen["git"] = fake_processes.answers({
        "git remote get-url origin": (0, "https://example.invalid/r.git\n", ""),
        "git push origin --delete refs/veri/runs/77": push,
    })
    return module, seen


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

    for faked in ("issue_comments", "gh_issue_list"):
        monkeypatch.setattr(github, faked, no_answer)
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


def test_drain_replays_an_owners_owed_delete_when_gh_refuses_the_authenticated_login_read(
        run_cli, monkeypatch, fake_processes, tmp_path):
    module, seen = _owed(monkeypatch, fake_processes, tmp_path, ["veri-owed: delete refs/veri/runs/77\n"])

    def refused():
        raise module.github.NoAnswer("", "HTTP 403: Resource not accessible by integration")

    monkeypatch.setattr(importlib.import_module("veri.author_trust"), "authenticated_login", refused)

    code, out, err = run_cli(module, ["drain"])

    assert (code, "git push origin --delete refs/veri/runs/77" in seen["git"].calls, seen["writes"]) == (
        0, True, [("comment", 77, "veri-owed-done: delete refs/veri/runs/77"), ("unlabel", 77, "veri-owed")])


def test_drain_never_replays_an_owed_delete_github_actions_bot_commented(run_cli, monkeypatch, fake_processes, tmp_path):
    module, seen = _owed(monkeypatch, fake_processes, tmp_path, [
        {"body": "veri-owed: delete refs/veri/runs/77\n", "user": {"login": "github-actions[bot]"},
         "author_association": "NONE"}])
    monkeypatch.setattr(importlib.import_module("veri.author_trust"),
                        "authenticated_login", lambda: "github-actions[bot]")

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


def test_drain_replays_an_unanswered_owed_move_by_pushing_the_branch_to_the_run_ref_deleting_the_branch_and_answering(
        run_cli, monkeypatch, fake_processes, tmp_path):
    operation = "move refs/heads/veri-runs/77 refs/veri/runs/77"
    module, seen = _owed(monkeypatch, fake_processes, tmp_path, ["veri-owed: %s\n" % operation], state="OPEN")
    seen["git"] = fake_processes.answers({"git remote get-url origin": (0, "https://example.invalid/r.git\n", "")},
                                         default=(0, "", ""))

    code, out, err = run_cli(module, ["drain"])

    moved = [call for call in seen["git"].calls if call.startswith(("git fetch", "git push"))]
    assert (code, moved, seen["writes"]) == (
        0, ["git fetch -q origin +refs/heads/veri-runs/77:refs/veri/runs/77",
            "git push origin +refs/veri/runs/77:refs/veri/runs/77",
            "git push origin --delete refs/heads/veri-runs/77"],
        [("comment", 77, "veri-owed-done: %s" % operation), ("unlabel", 77, "veri-owed")])


def test_drain_counts_a_replayed_move_of_a_branch_origin_no_longer_has_as_done(
        run_cli, monkeypatch, fake_processes, tmp_path):
    operation = "move refs/heads/veri-runs/77 refs/veri/runs/77"
    module, seen = _owed(monkeypatch, fake_processes, tmp_path, ["veri-owed: %s\n" % operation], state="OPEN")
    seen["git"] = fake_processes.answers({
        "git remote get-url origin": (0, "https://example.invalid/r.git\n", ""),
        "git fetch -q origin +refs/heads/veri-runs/77:refs/veri/runs/77":
            (128, "", "fatal: couldn't find remote ref refs/heads/veri-runs/77\n"),
    })

    code, out, err = run_cli(module, ["drain"])

    assert (code, [c for c in seen["git"].calls if c.startswith("git push")], seen["writes"]) == (
        0, [], [("comment", 77, "veri-owed-done: %s" % operation), ("unlabel", 77, "veri-owed")])


def test_drain_whose_move_replay_is_refused_posts_no_answer_keeps_the_label_names_issue_and_operation_and_exits_1(
        run_cli, monkeypatch, fake_processes, tmp_path):
    operation = "move refs/heads/veri-runs/77 refs/veri/runs/77"
    module, seen = _owed(monkeypatch, fake_processes, tmp_path, ["veri-owed: %s\n" % operation], state="OPEN")
    seen["git"] = fake_processes.answers({
        "git remote get-url origin": (0, "https://example.invalid/r.git\n", ""),
        "git push origin": lambda line, **_: (0, "", "") if "--delete" in line else (
            1, "", "remote: Permission to r.git denied\n"),
    }, default=(0, "", ""))

    code, out, err = run_cli(module, ["drain"])

    assert (code, seen["writes"], "#77" in err, operation in err,
            any("--delete" in call for call in seen["git"].calls)) == (1, [], True, True, False)


def test_5494_drain_whose_move_fetch_fails_otherwise_than_a_missing_branch_pushes_nothing_and_leaves_it_owed(
        run_cli, monkeypatch, fake_processes, tmp_path):
    operation = "move refs/heads/veri-runs/77 refs/veri/runs/77"
    module, seen = _owed(monkeypatch, fake_processes, tmp_path, ["veri-owed: %s\n" % operation], state="OPEN")
    seen["git"] = fake_processes.answers({
        "git remote get-url origin": (0, "https://example.invalid/r.git\n", ""),
        "git fetch -q origin +refs/heads/veri-runs/77:refs/veri/runs/77":
            (128, "", "fatal: unable to access 'https://example.invalid/r.git/': Could not resolve host\n"),
    }, default=(0, "", ""))

    code, out, err = run_cli(module, ["drain"])

    assert (code, seen["writes"], [c for c in seen["git"].calls if c.startswith("git push")]) == (1, [], [])


def test_5494_drain_whose_move_branch_delete_is_refused_after_the_push_leaves_it_owed(
        run_cli, monkeypatch, fake_processes, tmp_path):
    operation = "move refs/heads/veri-runs/77 refs/veri/runs/77"
    module, seen = _owed(monkeypatch, fake_processes, tmp_path, ["veri-owed: %s\n" % operation], state="OPEN")
    seen["git"] = fake_processes.answers({
        "git remote get-url origin": (0, "https://example.invalid/r.git\n", ""),
        "git push origin --delete refs/heads/veri-runs/77": (1, "", "remote: Permission to r.git denied\n"),
    }, default=(0, "", ""))

    code, out, err = run_cli(module, ["drain"])

    assert (code, seen["writes"], any(call.startswith("git push origin") and "--delete" not in call
                and "refs/veri/runs/77" in call for call in seen["git"].calls),
            operation in err) == (1, [], True, True)


def test_drain_replays_an_unanswered_owed_delete_of_a_run_branch_by_deleting_it_on_origin_and_answering(
        run_cli, monkeypatch, fake_processes, tmp_path):
    operation = "delete refs/heads/veri-runs/77"
    module, seen = _owed(monkeypatch, fake_processes, tmp_path, ["veri-owed: %s\n" % operation])
    seen["git"] = fake_processes.answers({"git remote get-url origin": (0, "https://example.invalid/r.git\n", "")},
                                         default=(0, "", ""))

    code, out, err = run_cli(module, ["drain"])

    assert (code, "git push origin --delete refs/heads/veri-runs/77" in seen["git"].calls, seen["writes"]) == (
        0, True, [("comment", 77, "veri-owed-done: %s" % operation), ("unlabel", 77, "veri-owed")])


def test_drain_counts_a_replayed_delete_of_a_run_branch_origin_no_longer_has_as_done(
        run_cli, monkeypatch, fake_processes, tmp_path):
    operation = "delete refs/heads/veri-runs/77"
    module, seen = _owed(monkeypatch, fake_processes, tmp_path, ["veri-owed: %s\n" % operation])
    seen["git"] = fake_processes.answers({
        "git remote get-url origin": (0, "https://example.invalid/r.git\n", ""),
        "git push origin --delete refs/heads/veri-runs/77":
            (1, "", "error: unable to delete 'veri-runs/77': remote ref does not exist\n"),
    })

    code, out, err = run_cli(module, ["drain"])

    assert (code, seen["writes"]) == (
        0, [("comment", 77, "veri-owed-done: %s" % operation), ("unlabel", 77, "veri-owed")])


def test_record_posts_the_owed_line_ensures_the_label_exists_adds_it_to_the_issue_and_exits_0(
        run_cli, monkeypatch, fake_processes, tmp_path):
    monkeypatch.chdir(tmp_path)
    module = importlib.import_module("veri.owed_ops")
    github, seen = module.github, []
    monkeypatch.setattr(github, "gh_comment_post", lambda number, body: seen.append(("comment", number, body)))
    monkeypatch.setattr(github, "issue_comments", lambda number: [])
    monkeypatch.setattr(github, "gh_label_ensure", lambda label: seen.append(("ensure", label)))
    monkeypatch.setattr(github, "gh_issue_add_label", lambda number, label: seen.append(("label", number, label)))

    code, out, err = run_cli(module, ["record", "77", "tag v1.2 " + "a" * 40])

    comments = [entry for entry in seen if entry[0] == "comment"]
    assert (code, [(c[1], c[2].split("\n")[0]) for c in comments],
            list(dict.fromkeys(entry for entry in seen if entry[0] != "comment"))) == (
        0, [(77, "veri-owed: tag v1.2 " + "a" * 40)], [("ensure", "veri-owed"), ("label", 77, "veri-owed")])


def test_record_with_a_message_file_posts_its_text_on_the_lines_after_the_owed_line(
        run_cli, monkeypatch, tmp_path):
    monkeypatch.chdir(tmp_path)
    module = importlib.import_module("veri.owed_ops")
    github, posted = module.github, []
    monkeypatch.setattr(github, "gh_comment_post", lambda number, body: posted.append((number, body)))
    monkeypatch.setattr(github, "issue_comments", lambda number: [])
    monkeypatch.setattr(github, "gh_label_ensure", lambda label: None)
    monkeypatch.setattr(github, "gh_issue_add_label", lambda number, label: None)
    message = tmp_path / "message.txt"
    message.write_text("Release v1.2\n\nfixes the thing\n")
    operation = "tag v1.2 " + "a" * 40

    code, out, err = run_cli(module, ["record", "77", operation, str(message)])

    assert (code, [(n, b.split("\n", 1)[0], b.split("\n", 1)[1:]) for n, b in posted]) == (
        0, [(77, "veri-owed: " + operation, ["Release v1.2\n\nfixes the thing\n"])])


def test_record_with_a_malformed_operation_exits_2_naming_it_on_stderr_and_makes_no_gh_call(
        run_cli, monkeypatch, tmp_path):
    monkeypatch.chdir(tmp_path)
    module = importlib.import_module("veri.owed_ops")
    github, calls = module.github, []
    for name in ("gh_comment_post", "gh_label_ensure", "gh_issue_add_label"):
        monkeypatch.setattr(github, name, lambda *args, _name=name: calls.append(_name))
    sha = "a" * 40
    malformed = ["rename v1.2 " + sha, "tag v1.2", "tag v1.2 %s extra" % sha, "delete refs/veri/runs/77x",
                 "delete refs/heads/main extra", "delete"]

    results = [run_cli(module, ["record", "77", operation]) for operation in malformed]

    assert ([(code, out, operation in err) for (code, out, err), operation in zip(results, malformed, strict=True)], calls) == (
        [(2, "", True)] * len(malformed), [])


def test_record_exits_2_with_one_stderr_line_when_gh_gives_no_answer_to_the_comment_post_or_the_label_write(
        run_cli, monkeypatch, tmp_path):
    monkeypatch.chdir(tmp_path)
    module = importlib.import_module("veri.owed_ops")
    github, results = module.github, []

    def no_answer(*args):
        raise github.NoAnswer("", "HTTP 502")

    monkeypatch.setattr(github, "gh_comment_post", lambda number, body: None)
    monkeypatch.setattr(github, "issue_comments", lambda number: [])
    monkeypatch.setattr(github, "gh_label_ensure", lambda label: None)
    monkeypatch.setattr(github, "gh_issue_add_label", lambda number, label: None)
    for faked in ("gh_comment_post", "gh_issue_add_label"):
        with monkeypatch.context() as patch:
            patch.setattr(github, faked, no_answer)
            code, out, err = run_cli(module, ["record", "77", "tag v1.2 " + "a" * 40])
            results.append((code, out, len(err.strip().splitlines())))

    assert results == [(2, "", 1), (2, "", 1)]


def test_drain_replays_an_unanswered_owed_tag_as_an_annotated_tag_with_the_comments_message_pushes_it_answers_it_and_removes_the_label(
        run_cli, monkeypatch, fake_processes, tmp_path):
    sha = "a" * 40
    module, seen = _owed(monkeypatch, fake_processes, tmp_path, ["veri-owed: tag v1.2 %s\nRelease v1.2\n\nfixes the thing\n" % sha])
    tagged = []

    def tag(line, **kwargs):
        argv = fake.argvs[-1]
        if "-m" in argv:
            message = argv[argv.index("-m") + 1]
        elif "-F" in argv and argv[argv.index("-F") + 1] != "-":
            message = open(argv[argv.index("-F") + 1]).read()
        else:
            message = kwargs.get("input") or ""
        tagged.append((argv[argv.index("tag") + 1:], message.strip()))
        return (0, "", "")

    fake = fake_processes.answers({
        "git remote get-url origin": (0, "https://example.invalid/r.git\n", ""),
        "git ls-remote": (0, "", ""),
        "git tag": tag,
        "git push origin": (0, "", ""),
    })

    code, out, err = run_cli(module, ["drain"])

    pushes = [call for call in fake.calls if call.startswith("git push")]
    assert (code, [(args[-2:], message) for args, message in tagged],
            [call.endswith(" refs/tags/v1.2") for call in pushes], seen["writes"]) == (
        0, [(["v1.2", sha], "Release v1.2\n\nfixes the thing")], [True],
        [("comment", 77, "veri-owed-done: tag v1.2 %s" % sha), ("unlabel", 77, "veri-owed")])


def test_drain_counts_an_owed_tag_origin_already_holds_on_the_same_sha_as_done_pushing_nothing(
        run_cli, monkeypatch, fake_processes, tmp_path):
    sha = "a" * 40
    module, seen = _owed(monkeypatch, fake_processes, tmp_path, ["veri-owed: tag v1.2 %s\nRelease v1.2\n" % sha])
    fake = fake_processes.answers({
        "git remote get-url origin": (0, "https://example.invalid/r.git\n", ""),
        "git ls-remote origin refs/tags/v1.2 refs/tags/v1.2^{}": (
            0, "%s\trefs/tags/v1.2\n%s\trefs/tags/v1.2^{}\n" % ("b" * 40, sha), ""),
        "git tag": (0, "", ""),
        "git push origin": (0, "", ""),
    })

    code, out, err = run_cli(module, ["drain"])

    pushes = [call for call in fake.calls if call.startswith("git push")]
    assert (code, pushes, seen["writes"]) == (
        0, [], [("comment", 77, "veri-owed-done: tag v1.2 %s" % sha), ("unlabel", 77, "veri-owed")])


def test_drain_treats_an_owed_tag_origin_holds_on_another_sha_as_a_failed_replay_naming_issue_and_operation(
        run_cli, monkeypatch, fake_processes, tmp_path):
    sha = "a" * 40
    module, seen = _owed(monkeypatch, fake_processes, tmp_path, ["veri-owed: tag nightly %s\nRelease nightly\n" % sha])
    fake = fake_processes.answers({
        "git remote get-url origin": (0, "https://example.invalid/r.git\n", ""),
        "git ls-remote": (0, "%s\trefs/tags/nightly\n%s\trefs/tags/nightly^{}\n" % ("c" * 40, "b" * 40), ""),
        "git tag": (0, "", ""),
        "git push origin": (0, "", ""),
    })

    code, out, err = run_cli(module, ["drain"])

    pushes = [call for call in fake.calls if call.startswith("git push")]
    assert (code, pushes, seen["writes"], "#77" in err, "tag nightly %s" % sha in err) == (1, [], [], True, True)


def test_drain_counts_an_owed_lightweight_tag_origin_already_holds_on_the_same_sha_as_done_pushing_nothing(
        run_cli, monkeypatch, fake_processes, tmp_path):
    sha = "a" * 40
    module, seen = _owed(monkeypatch, fake_processes, tmp_path, ["veri-owed: tag v1.2 %s\nRelease v1.2\n" % sha])
    fake = fake_processes.answers({
        "git remote get-url origin": (0, "https://example.invalid/r.git\n", ""),
        "git ls-remote": (0, "%s\trefs/tags/v1.2\n" % sha, ""),
        "git tag": (0, "", ""),
        "git push origin": (0, "", ""),
    })

    code, out, err = run_cli(module, ["drain"])

    pushes = [call for call in fake.calls if call.startswith("git push")]
    assert (code, pushes, seen["writes"]) == (
        0, [], [("comment", 77, "veri-owed-done: tag v1.2 %s" % sha), ("unlabel", 77, "veri-owed")])


def _owed_tag(monkeypatch, fake_processes, tmp_path, answers):
    """_owed over one owed tag v1.2 on a...a, with git answering <answers> over a remote that holds no such tag."""
    module, seen = _owed(monkeypatch, fake_processes, tmp_path, ["veri-owed: tag v1.2 %s\nRelease v1.2\n" % ("a" * 40)])
    fake = fake_processes.answers({
        "git remote get-url origin": (0, "https://example.invalid/r.git\n", ""),
        "git ls-remote": (0, "", ""),
        "git tag": (0, "", ""),
        "git push origin": (0, "", ""),
        **answers,
    })
    return module, seen, fake


def test_drain_whose_tag_push_origin_refuses_posts_no_answer_keeps_the_label_and_exits_1(
        run_cli, monkeypatch, fake_processes, tmp_path):
    module, seen, fake = _owed_tag(monkeypatch, fake_processes, tmp_path, {
        "git push origin": (1, "", "remote: Permission to r.git denied\n")})

    code, out, err = run_cli(module, ["drain"])

    assert (code, seen["writes"], "#77" in err, "tag v1.2 " + "a" * 40 in err) == (1, [], True, True)


def test_drain_whose_tag_ls_remote_fails_tags_and_pushes_nothing_posts_no_answer_and_exits_1(
        run_cli, monkeypatch, fake_processes, tmp_path):
    module, seen, fake = _owed_tag(monkeypatch, fake_processes, tmp_path, {
        "git ls-remote": (128, "", "fatal: unable to access: Could not resolve host\n")})

    code, out, err = run_cli(module, ["drain"])

    assert (code, seen["writes"], [c for c in fake.calls if c.startswith(("git tag", "git push"))]) == (1, [], [])


def test_drain_never_pushes_a_local_tag_of_the_owed_name_on_another_commit_and_leaves_it_owed(
        run_cli, monkeypatch, fake_processes, tmp_path):
    module, seen, fake = _owed_tag(monkeypatch, fake_processes, tmp_path, {
        "git tag": (128, "", "fatal: tag 'v1.2' already exists\n"),
        "git rev-parse": (0, "b" * 40 + "\n", "")})

    code, out, err = run_cli(module, ["drain"])

    assert (code, seen["writes"], [c for c in fake.calls if c.startswith("git push")]) == (1, [], [])


def test_drain_pushes_a_local_tag_of_the_owed_name_already_on_the_owed_commit_and_answers_it(
        run_cli, monkeypatch, fake_processes, tmp_path):
    module, seen, fake = _owed_tag(monkeypatch, fake_processes, tmp_path, {
        "git tag": (128, "", "fatal: tag 'v1.2' already exists\n"),
        "git rev-parse": (0, "a" * 40 + "\n", "")})

    code, out, err = run_cli(module, ["drain"])

    assert (code, [c for c in fake.calls if c.startswith("git push")], seen["writes"]) == (
        0, ["git push origin refs/tags/v1.2"],
        [("comment", 77, "veri-owed-done: tag v1.2 %s" % ("a" * 40)), ("unlabel", 77, "veri-owed")])


def test_drain_replays_an_unanswered_owed_branch_delete_by_deleting_it_on_origin_and_answers_it(
        run_cli, monkeypatch, fake_processes, tmp_path):
    module, seen = _owed(monkeypatch, fake_processes, tmp_path, ["veri-owed: delete refs/heads/tdd/77-x\n"])
    fake = fake_processes.answers({
        "git remote get-url origin": (0, "https://example.invalid/r.git\n", ""),
        "git push origin --delete refs/heads/tdd/77-x": (0, "", ""),
    })

    code, out, err = run_cli(module, ["drain"])

    pushes = [call for call in fake.calls if call.startswith("git push")]
    assert (code, pushes, seen["writes"]) == (
        0, ["git push origin --delete refs/heads/tdd/77-x"],
        [("comment", 77, "veri-owed-done: delete refs/heads/tdd/77-x"), ("unlabel", 77, "veri-owed")])


def test_drain_counts_an_owed_branch_delete_of_a_branch_origin_no_longer_has_as_done(
        run_cli, monkeypatch, fake_processes, tmp_path):
    module, seen = _owed(monkeypatch, fake_processes, tmp_path, ["veri-owed: delete refs/heads/tdd/77-x\n"])
    fake_processes.answers({
        "git remote get-url origin": (0, "https://example.invalid/r.git\n", ""),
        "git push origin --delete refs/heads/tdd/77-x": (
            1, "", "error: unable to delete 'tdd/77-x': remote ref does not exist\n"),
    })

    code, out, err = run_cli(module, ["drain"])

    assert (code, seen["writes"]) == (
        0, [("comment", 77, "veri-owed-done: delete refs/heads/tdd/77-x"), ("unlabel", 77, "veri-owed")])


def test_drain_whose_owed_branch_delete_origin_refuses_posts_no_answer_keeps_the_label_and_exits_1(
        run_cli, monkeypatch, fake_processes, tmp_path):
    module, seen = _owed(monkeypatch, fake_processes, tmp_path, ["veri-owed: delete refs/heads/tdd/77-x\n"])
    fake_processes.answers({
        "git remote get-url origin": (0, "https://example.invalid/r.git\n", ""),
        "git push origin --delete refs/heads/tdd/77-x": (1, "", "remote: Permission to r.git denied\n"),
    })

    code, out, err = run_cli(module, ["drain"])

    assert (code, seen["writes"], "#77" in err, "delete refs/heads/tdd/77-x" in err) == (1, [], True, True)


def test_record_given_the_operation_as_separate_unquoted_words_records_it_as_one_operation(
        run_cli, monkeypatch, tmp_path):
    monkeypatch.chdir(tmp_path)
    module = importlib.import_module("veri.owed_ops")
    github, posted = module.github, []
    monkeypatch.setattr(github, "gh_comment_post", lambda number, body: posted.append((number, body)))
    monkeypatch.setattr(github, "issue_comments", lambda number: [])
    monkeypatch.setattr(github, "gh_label_ensure", lambda label: None)
    monkeypatch.setattr(github, "gh_issue_add_label", lambda number, label: None)
    message = tmp_path / "message.txt"
    message.write_text("Release v1.2\n")
    sha = "a" * 40

    results = [run_cli(module, argv) for argv in (
        ["record", "77", "delete", "refs/heads/feature-x"],
        ["record", "77", "tag", "v1.2", sha, str(message)])]

    assert ([code for code, out, err in results], [(n, b) for n, b in posted]) == (
        [0, 0], [(77, "veri-owed: delete refs/heads/feature-x\n"),
                 (77, "veri-owed: tag v1.2 %s\nRelease v1.2\n" % sha)])


def test_prune_deletes_in_one_push_every_run_and_attempt_ref_of_a_closed_issue_prints_each_and_exits_0(
        run_cli, monkeypatch, fake_processes, tmp_path):
    monkeypatch.chdir(tmp_path)
    module = importlib.import_module("veri.owed_ops")
    refs = ["refs/veri/attempts/12/a", "refs/veri/runs/11", "refs/veri/runs/12"]
    listing = "".join("%040d\t%s\n" % (n, ref) for n, ref in enumerate(refs))
    monkeypatch.setattr(module.github, "gh_issue_view", lambda number, field: "CLOSED")
    fake = fake_processes.answers({
        "git remote get-url origin": (0, "https://example.invalid/r.git\n", ""),
        "git ls-remote origin": (0, listing, ""),
        "git push origin --delete": (0, "", ""),
    })

    code, out, err = run_cli(module, ["prune"])

    pushes = [call for call in fake.calls if call.startswith("git push")]
    assert (code, sorted(out.splitlines()), len(pushes), sorted(pushes[0].split()[4:]) if pushes else None) == (
        0, sorted("pruned " + ref for ref in refs), 1, refs)


def test_prune_deletes_a_closed_issues_run_branch_in_the_same_push_as_its_run_and_attempt_refs_6230(
        run_cli, monkeypatch, fake_processes, tmp_path):
    monkeypatch.chdir(tmp_path)
    module = importlib.import_module("veri.owed_ops")
    refs = ["refs/heads/veri-runs/12", "refs/veri/attempts/12/a", "refs/veri/runs/12"]
    listing = "".join("%040d\t%s\n" % (n, ref) for n, ref in enumerate(refs))
    monkeypatch.setattr(module.github, "gh_issue_view", lambda number, field: "CLOSED")
    fake = fake_processes.answers({
        "git remote get-url origin": (0, "https://example.invalid/r.git\n", ""),
        "git ls-remote origin": (0, listing, ""),
        "git push origin --delete": (0, "", ""),
    })

    code, out, err = run_cli(module, ["prune"])

    pushes = [call for call in fake.calls if call.startswith("git push")]
    assert (code, sorted(out.splitlines()), len(pushes), sorted(pushes[0].split()[4:]) if pushes else None) == (
        0, sorted("pruned " + ref for ref in refs), 1, refs)


def test_prune_keeps_every_ref_of_an_open_issue_out_of_the_push_and_the_output_while_pruning_a_closed_issues_refs(
        run_cli, monkeypatch, fake_processes, tmp_path):
    monkeypatch.chdir(tmp_path)
    module = importlib.import_module("veri.owed_ops")
    closed = ["refs/veri/attempts/12/a", "refs/veri/runs/12"]
    kept = ["refs/veri/attempts/13/a", "refs/veri/runs/13"]
    listing = "".join("%040d\t%s\n" % (n, ref) for n, ref in enumerate(closed + kept))
    monkeypatch.setattr(module.github, "gh_issue_view",
                        lambda number, field: "OPEN" if str(number) == "13" else "CLOSED")
    fake = fake_processes.answers({
        "git remote get-url origin": (0, "https://example.invalid/r.git\n", ""),
        "git ls-remote origin": (0, listing, ""),
        "git push origin --delete": (0, "", ""),
    })

    code, out, err = run_cli(module, ["prune"])

    pushes = [call for call in fake.calls if call.startswith("git push")]
    assert (code, sorted(out.splitlines()), len(pushes), sorted(pushes[0].split()[4:]) if pushes else None) == (
        0, sorted("pruned " + ref for ref in closed), 1, sorted(closed))


def test_prune_with_only_open_issues_refs_makes_no_push_prints_nothing_and_exits_3(
        run_cli, monkeypatch, fake_processes, tmp_path):
    monkeypatch.chdir(tmp_path)
    module = importlib.import_module("veri.owed_ops")
    refs = ["refs/veri/attempts/13/a", "refs/veri/runs/13"]
    listing = "".join("%040d\t%s\n" % (n, ref) for n, ref in enumerate(refs))
    monkeypatch.setattr(module.github, "gh_issue_view", lambda number, field: "OPEN")
    fake = fake_processes.answers({
        "git remote get-url origin": (0, "https://example.invalid/r.git\n", ""),
        "git ls-remote origin": (0, listing, ""),
        "git push origin --delete": (0, "", ""),
    })

    code, out, err = run_cli(module, ["prune"])

    pushes = [call for call in fake.calls if call.startswith("git push")]
    assert (code, out, pushes) == (3, "", [])


def test_prune_keeps_the_run_branch_of_an_open_issue_making_no_push_printing_nothing_and_exiting_3_6230(
        run_cli, monkeypatch, fake_processes, tmp_path):
    monkeypatch.chdir(tmp_path)
    module = importlib.import_module("veri.owed_ops")
    listing = "%040d\trefs/heads/veri-runs/13\n" % 1
    monkeypatch.setattr(module.github, "gh_issue_view", lambda number, field: "OPEN")
    fake = fake_processes.answers({
        "git remote get-url origin": (0, "https://example.invalid/r.git\n", ""),
        "git ls-remote origin": (0, listing, ""),
        "git push origin --delete": (0, "", ""),
    })

    code, out, err = run_cli(module, ["prune"])

    pushes = [call for call in fake.calls if call.startswith("git push")]
    assert (code, out, pushes) == (3, "", [])


def test_prune_keeps_the_run_branch_of_an_issue_whose_state_gh_does_not_answer_names_it_and_exits_2_6230(
        run_cli, monkeypatch, fake_processes, tmp_path):
    monkeypatch.chdir(tmp_path)
    module = importlib.import_module("veri.owed_ops")
    listing = "%040d\trefs/heads/veri-runs/13\n" % 1

    def view(number, field):
        raise module.github.NoAnswer("", "HTTP 502")

    monkeypatch.setattr(module.github, "gh_issue_view", view)
    fake = fake_processes.answers({
        "git remote get-url origin": (0, "https://example.invalid/r.git\n", ""),
        "git ls-remote origin": (0, listing, ""),
        "git push origin --delete": (0, "", ""),
    })

    code, out, err = run_cli(module, ["prune"])

    pushes = [call for call in fake.calls if call.startswith("git push")]
    assert (code, out, pushes, "#13" in err) == (2, "", [], True)


def test_prune_never_deletes_a_branch_that_only_resembles_a_run_branch_nor_reads_its_issues_state_6230(
        run_cli, monkeypatch, fake_processes, tmp_path):
    monkeypatch.chdir(tmp_path)
    module = importlib.import_module("veri.owed_ops")
    refs = ["refs/heads/tdd/12-x", "refs/heads/veri-runs/12-notes"]
    listing = "".join("%040d\t%s\n" % (n, ref) for n, ref in enumerate(refs))
    reads = []

    def spy(number, field):
        reads.append(str(number))
        return "CLOSED"

    monkeypatch.setattr(module.github, "gh_issue_view", spy)
    fake = fake_processes.answers({
        "git remote get-url origin": (0, "https://example.invalid/r.git\n", ""),
        "git ls-remote origin": (0, listing, ""),
        "git push origin --delete": (0, "", ""),
    })

    code, out, err = run_cli(module, ["prune"])

    pushes = [call for call in fake.calls if call.startswith("git push")]
    assert (code, out, reads, pushes) == (3, "", [], [])


def test_prune_reads_the_state_of_an_issue_named_by_several_refs_exactly_once(
        run_cli, monkeypatch, fake_processes, tmp_path):
    monkeypatch.chdir(tmp_path)
    module = importlib.import_module("veri.owed_ops")
    refs = ["refs/veri/attempts/12/a", "refs/veri/attempts/12/b", "refs/veri/runs/12"]
    listing = "".join("%040d\t%s\n" % (n, ref) for n, ref in enumerate(refs))
    reads = []

    def spy(number, field):
        reads.append(str(number))
        return "CLOSED"

    monkeypatch.setattr(module.github, "gh_issue_view", spy)
    fake_processes.answers({
        "git remote get-url origin": (0, "https://example.invalid/r.git\n", ""),
        "git ls-remote origin": (0, listing, ""),
        "git push origin --delete": (0, "", ""),
    })

    code, out, err = run_cli(module, ["prune"])

    assert (code, reads) == (0, ["12"])


def test_prune_keeps_the_refs_of_an_issue_whose_state_gh_does_not_answer_names_it_prunes_the_rest_and_exits_2(
        run_cli, monkeypatch, fake_processes, tmp_path):
    monkeypatch.chdir(tmp_path)
    module = importlib.import_module("veri.owed_ops")
    closed = ["refs/veri/attempts/12/a", "refs/veri/runs/12"]
    unread = ["refs/veri/attempts/13/a", "refs/veri/runs/13"]
    listing = "".join("%040d\t%s\n" % (n, ref) for n, ref in enumerate(closed + unread))

    def view(number, field):
        if str(number) == "13":
            raise module.github.NoAnswer("", "HTTP 502")
        return "CLOSED"

    monkeypatch.setattr(module.github, "gh_issue_view", view)
    fake = fake_processes.answers({
        "git remote get-url origin": (0, "https://example.invalid/r.git\n", ""),
        "git ls-remote origin": (0, listing, ""),
        "git push origin --delete": (0, "", ""),
    })

    code, out, err = run_cli(module, ["prune"])

    pushes = [call for call in fake.calls if call.startswith("git push")]
    assert (code, sorted(out.splitlines()), len(pushes), sorted(pushes[0].split()[4:]) if pushes else None,
            len(err.strip().splitlines()), "13" in err) == (
        2, sorted("pruned " + ref for ref in closed), 1, sorted(closed), 1, True)


def test_prune_whose_one_delete_push_origin_refuses_writes_one_stderr_line_prints_no_pruned_line_and_exits_2(
        run_cli, monkeypatch, fake_processes, tmp_path):
    monkeypatch.chdir(tmp_path)
    module = importlib.import_module("veri.owed_ops")
    refs = ["refs/veri/attempts/12/a", "refs/veri/runs/12"]
    listing = "".join("%040d\t%s\n" % (n, ref) for n, ref in enumerate(refs))
    monkeypatch.setattr(module.github, "gh_issue_view", lambda number, field: "CLOSED")
    fake_processes.answers({
        "git remote get-url origin": (0, "https://example.invalid/r.git\n", ""),
        "git ls-remote origin": (0, listing, ""),
        "git push origin --delete": (1, "", "remote: Permission to r.git denied\n"),
    })

    code, out, err = run_cli(module, ["prune"])

    assert (code, out, len(err.strip().splitlines()), "delete" in err) == (2, "", 1, True)


def test_prune_in_a_cloud_session_calls_neither_git_nor_gh_deletes_nothing_names_the_workflow_and_exits_2(
        run_cli, monkeypatch, fake_processes):
    module = importlib.import_module("veri.owed_ops")
    reads = []
    monkeypatch.setattr(module.github, "gh_issue_view", lambda number, field: reads.append(number) or "CLOSED")
    fake = fake_processes.answers({})

    code, out, err = run_cli(module, ["prune"], env={"CLAUDE_CODE_REMOTE": "true"})

    assert (code, out, len(err.strip().splitlines()), ".github/workflows/owed-ops.yml" in err, fake.calls, reads) \
        == (2, "", 1, True, [], [])


def test_prune_ignores_refs_outside_runs_and_attempts_never_reading_their_state_or_deleting_them(
        run_cli, monkeypatch, fake_processes, tmp_path):
    monkeypatch.chdir(tmp_path)
    module = importlib.import_module("veri.owed_ops")
    ours = ["refs/veri/runs/12"]
    others = ["refs/heads/main", "refs/tags/v1.0", "refs/pull/5/head"]
    listing = "".join("%040d\t%s\n" % (n, ref) for n, ref in enumerate(others + ours))
    reads = []

    def spy(number, field):
        reads.append(str(number))
        return "CLOSED"

    monkeypatch.setattr(module.github, "gh_issue_view", spy)
    fake = fake_processes.answers({
        "git remote get-url origin": (0, "https://example.invalid/r.git\n", ""),
        "git ls-remote origin": (0, listing, ""),
        "git push origin --delete": (0, "", ""),
    })

    code, out, err = run_cli(module, ["prune"])

    pushes = [call for call in fake.calls if call.startswith("git push")]
    assert (code, out.splitlines(), reads, [p.split()[4:] for p in pushes]) == (
        0, ["pruned refs/veri/runs/12"], ["12"], [ours])


def test_prune_whose_ls_remote_of_origin_fails_writes_one_stderr_line_pushes_and_reads_nothing_and_exits_2(
        run_cli, monkeypatch, fake_processes, tmp_path):
    monkeypatch.chdir(tmp_path)
    module = importlib.import_module("veri.owed_ops")
    reads = []
    monkeypatch.setattr(module.github, "gh_issue_view", lambda number, field: reads.append(number) or "CLOSED")
    fake = fake_processes.answers({
        "git remote get-url origin": (0, "https://example.invalid/r.git\n", ""),
        "git ls-remote origin": (128, "", "fatal: unable to access origin\n"),
        "git push origin --delete": (0, "", ""),
    })

    code, out, err = run_cli(module, ["prune"])

    pushes = [call for call in fake.calls if call.startswith("git push")]
    assert (code, out, len(err.strip().splitlines()), pushes, reads) == (2, "", 1, [], [])


def test_prune_whose_every_issue_state_is_unreadable_pushes_nothing_writes_one_stderr_line_per_issue_and_exits_2(
        run_cli, monkeypatch, fake_processes, tmp_path):
    monkeypatch.chdir(tmp_path)
    module = importlib.import_module("veri.owed_ops")
    refs = ["refs/veri/attempts/12/a", "refs/veri/runs/12", "refs/veri/runs/13"]
    listing = "".join("%040d\t%s\n" % (n, ref) for n, ref in enumerate(refs))

    def view(number, field):
        raise module.github.NoAnswer("", "HTTP 502")

    monkeypatch.setattr(module.github, "gh_issue_view", view)
    fake = fake_processes.answers({
        "git remote get-url origin": (0, "https://example.invalid/r.git\n", ""),
        "git ls-remote origin": (0, listing, ""),
        "git push origin --delete": (0, "", ""),
    })

    code, out, err = run_cli(module, ["prune"])

    pushes = [call for call in fake.calls if call.startswith("git push")]
    assert (code, out, pushes, len(err.strip().splitlines())) == (2, "", [], 2)


def _prune_through_rest(monkeypatch, fake_processes, tmp_path, states):
    """veri.owed_ops with only the gh and git processes faked, VERI_GH_DRIVER=rest: origin lists a run ref for each
    issue of <states> (number → the REST issue's "state"), and each issue's REST read answers that state."""
    monkeypatch.chdir(tmp_path)
    monkeypatch.setenv("VERI_GH_DRIVER", "rest")
    monkeypatch.delenv("VERI_GH_JSON", raising=False)
    module = importlib.import_module("veri.owed_ops")
    listing = "".join("%040d\trefs/veri/runs/%s\n" % (n, number) for n, number in enumerate(states))
    table = {
        "git remote get-url origin": (0, "https://example.invalid/r.git\n", ""),
        "git ls-remote origin": (0, listing, ""),
        "git push origin --delete": (0, "", ""),
    }
    for number, state in states.items():
        table["gh api repos/{owner}/{repo}/issues/%s" % number] = (
            0, json.dumps({"number": int(number), "state": state, "title": "t", "body": "b", "labels": []}) + "\n", "")
    return module, fake_processes.answers(table)


def test_prune_reads_a_closed_issues_state_through_the_rest_adapter_and_deletes_its_refs_issue_5537(
        run_cli, monkeypatch, fake_processes, tmp_path):
    module, fake = _prune_through_rest(monkeypatch, fake_processes, tmp_path, {"12": "closed", "13": "open"})

    code, out, err = run_cli(module, ["prune"])

    pushes = [call for call in fake.calls if call.startswith("git push")]
    assert (code, out, err, pushes) == (
        0, "pruned refs/veri/runs/12\n", "", ["git push origin --delete refs/veri/runs/12"])


def test_prune_keeps_the_refs_of_an_issue_whose_state_is_empty_or_unexpected_and_exits_3_issue_5537(
        run_cli, monkeypatch, fake_processes, tmp_path):
    module, fake = _prune_through_rest(monkeypatch, fake_processes, tmp_path, {"14": "", "15": "unknown"})

    code, out, err = run_cli(module, ["prune"])

    pushes = [call for call in fake.calls if call.startswith("git push")]
    assert (code, out, pushes) == (3, "", [])


def test_drain_5553_replays_nothing_for_an_owed_tag_a_trusted_done_answer_follows_and_removes_the_label(
        run_cli, monkeypatch, fake_processes, tmp_path):
    sha = "a" * 40
    module, seen = _owed(monkeypatch, fake_processes, tmp_path, [
        "veri-owed: tag v1.2 %s\nRelease v1.2\n" % sha, "veri-owed-done: tag v1.2 %s" % sha])
    fake = fake_processes.answers({
        "git remote get-url origin": (0, "https://example.invalid/r.git\n", ""),
        "git ls-remote": (0, "", ""),
        "git tag": (0, "", ""),
        "git push origin": (0, "", ""),
    })

    code, out, err = run_cli(module, ["drain"])

    replayed = [call for call in fake.calls if call.startswith(("git ls-remote", "git tag", "git push"))]
    assert (code, replayed, seen["writes"]) == (0, [], [("unlabel", 77, "veri-owed")])


def test_drain_5571_replays_an_owed_tag_whose_done_answer_an_untrusted_non_bot_author_posted(
        run_cli, monkeypatch, fake_processes, tmp_path):
    sha = "a" * 40
    module, seen = _owed(monkeypatch, fake_processes, tmp_path, [
        "veri-owed: tag v1.2 %s\nRelease v1.2\n" % sha,
        {"body": "veri-owed-done: tag v1.2 %s" % sha, "user": {"login": "stranger"}, "author_association": "NONE"}])
    fake = fake_processes.answers({
        "git remote get-url origin": (0, "https://example.invalid/r.git\n", ""),
        "git ls-remote": (0, "", ""),
        "git tag": (0, "", ""),
        "git push origin": (0, "", ""),
    })

    code, out, err = run_cli(module, ["drain"])

    pushes = [call for call in fake.calls if call.startswith("git push")]
    assert (code, [call.endswith(" refs/tags/v1.2") for call in pushes], seen["writes"]) == (
        0, [True], [("comment", 77, "veri-owed-done: tag v1.2 %s" % sha), ("unlabel", 77, "veri-owed")])


def test_drain_5553_replays_an_owed_tag_line_with_no_message_lines_with_the_issues_title_and_number_and_answers_it(
        run_cli, monkeypatch, fake_processes, tmp_path):
    sha = "a" * 40
    footer = "---\n_Generated by [Claude Code](https://claude.ai/code)_"
    module, seen = _owed(monkeypatch, fake_processes, tmp_path, [
        "veri-owed: tag v1.2 %s" % sha,
        "veri-owed: tag v1.3 %s\n\n\n" % sha,
        "veri-owed: tag v1.4 %s\n\n\n%s" % (sha, footer)])
    monkeypatch.setattr(module.github, "gh_issue_view",
                        lambda number, field: {(77, "title"): "Release tags carry a description\n"}[int(number), field])
    fake = fake_processes.answers({
        "git remote get-url origin": (0, "https://example.invalid/r.git\n", ""),
        "git ls-remote": (0, "", ""),
        "git tag": (0, "", ""),
        "git push origin": (0, "", ""),
    })

    code, out, err = run_cli(module, ["drain"])

    tagged = [argv[-4:] for argv in fake.argvs if "tag" in argv[:2]]
    message = "Release tags carry a description (#77)"
    assert (code, tagged, seen["writes"]) == (
        0, [["-m", message, name, sha] for name in ("v1.2", "v1.3", "v1.4")],
        [("comment", 77, "veri-owed-done: tag %s %s" % (name, sha)) for name in ("v1.2", "v1.3", "v1.4")]
        + [("unlabel", 77, "veri-owed")])


def test_drain_6229_replays_an_owed_tag_whose_description_is_followed_by_the_generated_footer_with_the_description_alone(
        run_cli, monkeypatch, fake_processes, tmp_path):
    comment = ("veri-owed: tag v1.2 %s\nRelease v1.2\n\nfixes the thing\n\n\n---\n"
               "_Generated by [Claude Code](https://claude.ai/code)_" % ("a" * 40))
    module, seen = _owed(monkeypatch, fake_processes, tmp_path, [comment])
    fake = fake_processes.answers({
        "git remote get-url origin": (0, "https://example.invalid/r.git\n", ""),
        "git ls-remote": (0, "", ""),
        "git tag": (0, "", ""),
        "git push origin": (0, "", ""),
    })

    code, out, err = run_cli(module, ["drain"])

    messages = [argv[argv.index("-m") + 1].strip() for argv in fake.argvs if "tag" in argv[:2]]
    assert (code, messages) == (0, ["Release v1.2\n\nfixes the thing"])


def test_drain_6229_leaves_out_a_generated_footer_followed_by_a_trailing_blank_line_or_whitespace(
        run_cli, monkeypatch, fake_processes, tmp_path):
    sha = "a" * 40
    footer = "---\n_Generated by [Claude Code](https://claude.ai/code)_"
    module, seen = _owed(monkeypatch, fake_processes, tmp_path, [
        "veri-owed: tag v1.2 %s\n\n\n%s\n\n" % (sha, footer),
        "veri-owed: tag v1.3 %s\nRelease v1.3\n\n%s  \n \t\n" % (sha, footer)])
    monkeypatch.setattr(module.github, "gh_issue_view",
                        lambda number, field: {(77, "title"): "Release tags carry a description\n"}[int(number), field])
    fake = fake_processes.answers({
        "git remote get-url origin": (0, "https://example.invalid/r.git\n", ""),
        "git ls-remote": (0, "", ""),
        "git tag": (0, "", ""),
        "git push origin": (0, "", ""),
    })

    code, out, err = run_cli(module, ["drain"])

    messages = [argv[argv.index("-m") + 1].strip() for argv in fake.argvs if "tag" in argv[:2]]
    assert (code, messages) == (0, ["Release tags carry a description (#77)", "Release v1.3"])


def test_drain_6229_leaves_owed_and_names_a_tag_needing_the_issues_title_github_gives_no_answer_for_and_exits_1(
        run_cli, monkeypatch, fake_processes, tmp_path):
    sha = "a" * 40
    module, seen = _owed(monkeypatch, fake_processes, tmp_path, ["veri-owed: tag v1.2 %s" % sha])

    def no_answer(number, field):
        raise module.github.NoAnswer("", "HTTP 502")

    monkeypatch.setattr(module.github, "gh_issue_view", no_answer)
    fake = fake_processes.answers({
        "git remote get-url origin": (0, "https://example.invalid/r.git\n", ""),
        "git ls-remote": (0, "", ""),
        "git tag": (0, "", ""),
        "git push origin": (0, "", ""),
    })

    code, out, err = run_cli(module, ["drain"])

    made = [call for call in fake.calls if call.startswith(("git tag", "git push"))]
    assert (code, made, seen["writes"], "#77" in err, "tag v1.2 %s" % sha in err) == (1, [], [], True, True)


def test_record_5553_with_a_non_numeric_issue_prints_the_usage_line_exits_2_with_no_traceback_and_no_gh_call(
        run_cli, monkeypatch, tmp_path):
    monkeypatch.chdir(tmp_path)
    module = importlib.import_module("veri.owed_ops")
    github, calls = module.github, []
    for name in ("gh_comment_post", "gh_label_ensure", "gh_issue_add_label"):
        monkeypatch.setattr(github, name, lambda *args, _name=name: calls.append(_name))

    code, out, err = run_cli(module, ["record", "abc", "delete refs/heads/x"])

    assert (code, out, err.splitlines()[:1] and err.splitlines()[0].startswith("usage: owed-ops.sh"),
            "Traceback" in err, calls) == (2, "", True, False, [])


def test_record_5571_with_an_issue_of_non_ascii_digits_prints_the_usage_line_exits_2_with_no_traceback_and_no_gh_call(
        run_cli, monkeypatch, tmp_path):
    monkeypatch.chdir(tmp_path)
    module = importlib.import_module("veri.owed_ops")
    github, calls = module.github, []
    for name in ("gh_comment_post", "gh_label_ensure", "gh_issue_add_label"):
        monkeypatch.setattr(github, name, lambda *args, _name=name: calls.append(_name))

    results = [run_cli(module, ["record", issue, "delete refs/heads/x"]) for issue in ("\u00b2", "\u0663")]

    assert [(code, out, err.startswith("usage: owed-ops.sh"), "Traceback" in err) for code, out, err in results] + [
        calls] == [(2, "", True, False)] * 2 + [[]]


def test_record_5553_with_a_message_file_that_does_not_exist_prints_the_usage_line_exits_2_with_no_traceback_and_no_gh_call(
        run_cli, monkeypatch, tmp_path):
    monkeypatch.chdir(tmp_path)
    module = importlib.import_module("veri.owed_ops")
    github, calls = module.github, []
    for name in ("gh_comment_post", "gh_label_ensure", "gh_issue_add_label"):
        monkeypatch.setattr(github, name, lambda *args, _name=name: calls.append(_name))

    code, out, err = run_cli(module, ["record", "77", "delete refs/heads/x", str(tmp_path / "missing.txt")])

    assert (code, out, err.splitlines()[:1] and err.splitlines()[0].startswith("usage: owed-ops.sh"),
            "Traceback" in err, calls) == (2, "", True, False, [])


def test_record_5553_whose_owed_comment_posts_but_whose_label_call_gets_no_answer_says_recorded_unlabelled_on_one_line_and_exits_2(
        run_cli, monkeypatch, tmp_path):
    monkeypatch.chdir(tmp_path)
    module = importlib.import_module("veri.owed_ops")
    github, posted = module.github, []

    def no_answer(*args):
        raise github.NoAnswer("", "HTTP 502")

    monkeypatch.setattr(github, "gh_comment_post", lambda number, body: posted.append(number))
    monkeypatch.setattr(github, "issue_comments", lambda number: [])
    monkeypatch.setattr(github, "gh_label_ensure", lambda label: None)
    monkeypatch.setattr(github, "gh_issue_add_label", no_answer)

    code, out, err = run_cli(module, ["record", "77", "delete refs/heads/x"])

    lines = err.strip().splitlines()
    assert (code, out, posted, len(lines), "Traceback" in err,
            "#77" in err and "recorded" in err and "unlabelled" in err) == (2, "", [77], 1, False, True)


def test_drain_5558_replays_nothing_for_an_owed_run_branch_delete_the_bot_answered_and_removes_the_label(
        run_cli, monkeypatch, fake_processes, tmp_path):
    operation = "delete refs/heads/veri-runs/77"
    module, seen = _owed(monkeypatch, fake_processes, tmp_path, [
        "veri-owed: %s\n" % operation,
        {"body": "veri-owed-done: %s" % operation, "user": {"login": "github-actions[bot]"},
         "author_association": "NONE"}])
    fake = fake_processes.answers({"git remote get-url origin": (0, "https://example.invalid/r.git\n", "")},
                                  default=(0, "", ""))

    code, out, err = run_cli(module, ["drain"])

    pushes = [call for call in fake.calls if call.startswith("git push")]
    assert (code, pushes, seen["writes"]) == (0, [], [("unlabel", 77, "veri-owed")])


def test_drain_5558_replays_nothing_for_an_owed_run_branch_delete_an_owner_answered_and_removes_the_label(
        run_cli, monkeypatch, fake_processes, tmp_path):
    operation = "delete refs/heads/veri-runs/77"
    module, seen = _owed(monkeypatch, fake_processes, tmp_path, [
        "veri-owed: %s\n" % operation, "veri-owed-done: %s" % operation])
    fake = fake_processes.answers({"git remote get-url origin": (0, "https://example.invalid/r.git\n", "")},
                                  default=(0, "", ""))

    code, out, err = run_cli(module, ["drain"])

    pushes = [call for call in fake.calls if call.startswith("git push")]
    assert (code, pushes, seen["writes"]) == (0, [], [("unlabel", 77, "veri-owed")])


def test_drain_5558_replays_an_owed_run_branch_delete_whose_done_answer_an_untrusted_non_bot_author_posted(
        run_cli, monkeypatch, fake_processes, tmp_path):
    operation = "delete refs/heads/veri-runs/77"
    module, seen = _owed(monkeypatch, fake_processes, tmp_path, [
        "veri-owed: %s\n" % operation,
        {"body": "veri-owed-done: %s" % operation, "user": {"login": "stranger"}, "author_association": "NONE"}])
    fake = fake_processes.answers({"git remote get-url origin": (0, "https://example.invalid/r.git\n", "")},
                                  default=(0, "", ""))

    code, out, err = run_cli(module, ["drain"])

    assert (code, "git push origin --delete refs/heads/veri-runs/77" in fake.calls, seen["writes"]) == (
        0, True, [("comment", 77, "veri-owed-done: %s" % operation), ("unlabel", 77, "veri-owed")])


def test_drain_5558_replays_nothing_for_an_owed_move_the_bot_answered_and_removes_the_label(
        run_cli, monkeypatch, fake_processes, tmp_path):
    operation = "move refs/heads/veri-runs/77 refs/veri/runs/77"
    module, seen = _owed(monkeypatch, fake_processes, tmp_path, [
        "veri-owed: %s\n" % operation,
        {"body": "veri-owed-done: %s" % operation, "user": {"login": "github-actions[bot]"},
         "author_association": "NONE"}], state="OPEN")
    fake = fake_processes.answers({"git remote get-url origin": (0, "https://example.invalid/r.git\n", "")},
                                  default=(0, "", ""))

    code, out, err = run_cli(module, ["drain"])

    pushes = [call for call in fake.calls if call.startswith("git push")]
    assert (code, pushes, seen["writes"]) == (0, [], [("unlabel", 77, "veri-owed")])


def test_drain_5558_replays_an_owed_move_whose_done_answer_an_untrusted_non_bot_author_posted(
        run_cli, monkeypatch, fake_processes, tmp_path):
    operation = "move refs/heads/veri-runs/77 refs/veri/runs/77"
    module, seen = _owed(monkeypatch, fake_processes, tmp_path, [
        "veri-owed: %s\n" % operation,
        {"body": "veri-owed-done: %s" % operation, "user": {"login": "stranger"}, "author_association": "NONE"}],
        state="OPEN")
    fake = fake_processes.answers({"git remote get-url origin": (0, "https://example.invalid/r.git\n", "")},
                                  default=(0, "", ""))

    code, out, err = run_cli(module, ["drain"])

    pushes = [call for call in fake.calls if call.startswith("git push")]
    assert (code, any("refs/veri/runs/77" in c and "--delete" not in c for c in pushes), seen["writes"]) == (
        0, True, [("comment", 77, "veri-owed-done: %s" % operation), ("unlabel", 77, "veri-owed")])


def test_drain_5558_replays_nothing_for_an_owed_move_an_owner_answered_and_removes_the_label(
        run_cli, monkeypatch, fake_processes, tmp_path):
    operation = "move refs/heads/veri-runs/77 refs/veri/runs/77"
    module, seen = _owed(monkeypatch, fake_processes, tmp_path, [
        "veri-owed: %s\n" % operation, "veri-owed-done: %s" % operation], state="OPEN")
    fake = fake_processes.answers({"git remote get-url origin": (0, "https://example.invalid/r.git\n", "")},
                                  default=(0, "", ""))

    code, out, err = run_cli(module, ["drain"])

    pushes = [call for call in fake.calls if call.startswith("git push")]
    assert (code, pushes, seen["writes"]) == (0, [], [("unlabel", 77, "veri-owed")])


def test_drain_5591_replays_an_owed_move_on_a_closed_issue_whose_run_ref_origin_holds_by_deleting_only_the_branch(
        run_cli, monkeypatch, fake_processes, tmp_path):
    operation = "move refs/heads/veri-runs/77 refs/veri/runs/77"
    module, seen = _owed(monkeypatch, fake_processes, tmp_path, ["veri-owed: %s\n" % operation], state="CLOSED")
    seen["git"] = fake_processes.answers({
        "git remote get-url origin": (0, "https://example.invalid/r.git\n", ""),
        "git ls-remote --exit-code origin refs/veri/runs/77": (2, "", ""),
    }, default=(0, "", ""))

    code, out, err = run_cli(module, ["drain"])

    calls = seen["git"].calls
    assert (code,
            [c for c in calls if c.startswith("git fetch")],
            [c for c in calls if c.startswith("git push") and "--delete" not in c],
            any(c.startswith("git push") and "--delete" in c and "veri-runs/77" in c for c in calls),
            seen["writes"]) == (
        0, [], [], True, [("comment", 77, "veri-owed-done: %s" % operation), ("unlabel", 77, "veri-owed")])


def test_record_5637_for_an_operation_the_issue_holds_undrained_from_a_trusted_author_posts_no_second_comment_still_labels_and_exits_0(
        run_cli, monkeypatch, fake_processes, tmp_path):
    monkeypatch.chdir(tmp_path)
    module = importlib.import_module("veri.owed_ops")
    github, seen = module.github, []
    kept = [{"body": "veri-owed: delete refs/heads/tdd/7-x\n", "user": {"login": "owner"},
             "author_association": "OWNER"}]
    monkeypatch.setattr(importlib.import_module("veri.author_trust"), "authenticated_login", lambda: "veri-bot")
    monkeypatch.setattr(github, "issue_comments", lambda number: kept)
    monkeypatch.setattr(github, "gh_comment_post", lambda number, body: seen.append(("comment", number, body)))
    monkeypatch.setattr(github, "gh_label_ensure", lambda label: seen.append(("ensure", label)))
    monkeypatch.setattr(github, "gh_issue_add_label", lambda number, label: seen.append(("label", number, label)))

    code, out, err = run_cli(module, ["record", "7", "delete refs/heads/tdd/7-x"])

    assert (code, seen) == (0, [("ensure", "veri-owed"), ("label", 7, "veri-owed")])


def test_record_5637_for_a_different_operation_than_the_one_the_issue_holds_undrained_posts_its_own_owed_comment_and_exits_0(
        run_cli, monkeypatch, fake_processes, tmp_path):
    monkeypatch.chdir(tmp_path)
    module = importlib.import_module("veri.owed_ops")
    github, seen = module.github, []
    kept = [{"body": "veri-owed: delete refs/heads/tdd/7-x\n", "user": {"login": "owner"},
             "author_association": "OWNER"}]
    monkeypatch.setattr(importlib.import_module("veri.author_trust"), "authenticated_login", lambda: "veri-bot")
    monkeypatch.setattr(github, "issue_comments", lambda number: kept)
    monkeypatch.setattr(github, "gh_comment_post", lambda number, body: seen.append(("comment", number, body)))
    monkeypatch.setattr(github, "gh_label_ensure", lambda label: seen.append(("ensure", label)))
    monkeypatch.setattr(github, "gh_issue_add_label", lambda number, label: seen.append(("label", number, label)))

    code, out, err = run_cli(module, ["record", "7", "delete refs/heads/tdd/7-y"])

    posted = [s for s in seen if s[0] == "comment"]
    assert (code, [(p[1], p[2].split("\n")[0]) for p in posted]) == (0, [(7, "veri-owed: delete refs/heads/tdd/7-y")])


def test_record_5637_for_an_operation_the_issue_holds_only_from_an_untrusted_author_posts_its_owed_comment_and_exits_0(
        run_cli, monkeypatch, fake_processes, tmp_path):
    monkeypatch.chdir(tmp_path)
    module = importlib.import_module("veri.owed_ops")
    github, seen = module.github, []
    kept = [{"body": "veri-owed: delete refs/heads/tdd/7-x\n", "user": {"login": "stranger"},
             "author_association": "NONE"}]
    monkeypatch.setattr(importlib.import_module("veri.author_trust"), "authenticated_login", lambda: "veri-bot")
    monkeypatch.setattr(github, "issue_comments", lambda number: kept)
    monkeypatch.setattr(github, "gh_comment_post", lambda number, body: seen.append(("comment", number, body)))
    monkeypatch.setattr(github, "gh_label_ensure", lambda label: seen.append(("ensure", label)))
    monkeypatch.setattr(github, "gh_issue_add_label", lambda number, label: seen.append(("label", number, label)))

    code, out, err = run_cli(module, ["record", "7", "delete refs/heads/tdd/7-x"])

    posted = [s for s in seen if s[0] == "comment"]
    assert (code, [(p[1], p[2].split("\n")[0]) for p in posted]) == (0, [(7, "veri-owed: delete refs/heads/tdd/7-x")])


def test_record_5637_for_an_operation_whose_earlier_owed_line_a_later_trusted_done_answered_posts_a_new_owed_comment_and_exits_0(
        run_cli, monkeypatch, fake_processes, tmp_path):
    monkeypatch.chdir(tmp_path)
    module = importlib.import_module("veri.owed_ops")
    github, seen = module.github, []
    kept = [{"body": "veri-owed: delete refs/heads/tdd/7-x\n", "user": {"login": "owner"},
             "author_association": "OWNER"},
            {"body": "veri-owed-done: delete refs/heads/tdd/7-x", "user": {"login": "owner"},
             "author_association": "OWNER"}]
    monkeypatch.setattr(importlib.import_module("veri.author_trust"), "authenticated_login", lambda: "veri-bot")
    monkeypatch.setattr(github, "issue_comments", lambda number: kept)
    monkeypatch.setattr(github, "gh_comment_post", lambda number, body: seen.append(("comment", number, body)))
    monkeypatch.setattr(github, "gh_label_ensure", lambda label: seen.append(("ensure", label)))
    monkeypatch.setattr(github, "gh_issue_add_label", lambda number, label: seen.append(("label", number, label)))

    code, out, err = run_cli(module, ["record", "7", "delete refs/heads/tdd/7-x"])

    posted = [s for s in seen if s[0] == "comment"]
    assert (code, [(p[1], p[2].split("\n")[0]) for p in posted]) == (0, [(7, "veri-owed: delete refs/heads/tdd/7-x")])


def test_record_5637_for_an_operation_whose_earlier_owed_line_the_drain_workflow_bot_answered_posts_a_new_owed_comment(
        run_cli, monkeypatch, fake_processes, tmp_path):
    monkeypatch.chdir(tmp_path)
    module = importlib.import_module("veri.owed_ops")
    github, seen = module.github, []
    kept = [{"body": "veri-owed: delete refs/heads/tdd/7-x\n", "user": {"login": "owner"},
             "author_association": "OWNER"},
            {"body": "veri-owed-done: delete refs/heads/tdd/7-x", "user": {"login": "github-actions[bot]"},
             "author_association": "NONE"}]
    monkeypatch.setattr(importlib.import_module("veri.author_trust"), "authenticated_login", lambda: "veri-bot")
    monkeypatch.setattr(github, "issue_comments", lambda number: kept)
    monkeypatch.setattr(github, "gh_comment_post", lambda number, body: seen.append(("comment", number, body)))
    monkeypatch.setattr(github, "gh_label_ensure", lambda label: seen.append(("ensure", label)))
    monkeypatch.setattr(github, "gh_issue_add_label", lambda number, label: seen.append(("label", number, label)))

    code, out, err = run_cli(module, ["record", "7", "delete refs/heads/tdd/7-x"])

    posted = [s for s in seen if s[0] == "comment"]
    assert (code, [(p[1], p[2].split("\n")[0]) for p in posted]) == (0, [(7, "veri-owed: delete refs/heads/tdd/7-x")])


def test_prune_deletes_in_its_delete_push_every_session_ref_and_branch_older_than_14_days_when_the_days_are_unset(
        run_cli, monkeypatch, fake_processes, tmp_path):
    import time
    monkeypatch.chdir(tmp_path)
    monkeypatch.delenv("VERI_SESSION_RECORD_DAYS", raising=False)
    module = importlib.import_module("veri.owed_ops")
    now = int(time.time())
    held = {"refs/veri/sessions/old": now - 15 * 86400, "refs/heads/veri-sessions/old": now - 20 * 86400,
            "refs/veri/sessions/new": now - 86400, "refs/heads/veri-sessions/new": now - 3600}
    shas = {"%040d" % n: ref for n, ref in enumerate(held)}
    listing = "".join("%s\t%s\n" % (sha, ref) for sha, ref in shas.items())

    def age(line, **kwargs):
        sha = next((s for s in shas if s in line), None)
        return (0, "%d\n" % held[shas[sha]], "") if sha else (0, "", "")

    fake = fake_processes.answers({
        "git remote get-url origin": (0, "https://example.invalid/r.git\n", ""),
        "git ls-remote origin": (0, listing, ""),
        "git fetch": (0, "", ""),
        "git log": age,
        "git show": age,
        "git cat-file": age,
        "git push origin --delete": (0, "", ""),
    })
    old = ["refs/heads/veri-sessions/old", "refs/veri/sessions/old"]

    code, out, err = run_cli(module, ["prune"])

    pushes = [call for call in fake.calls if call.startswith("git push")]
    assert (code, sorted(out.splitlines()), len(pushes), sorted(pushes[0].split()[4:]) if pushes else None) == (
        0, sorted("pruned " + ref for ref in old), 1, old)


def test_prune_with_session_record_days_set_to_3_deletes_a_session_ref_whose_commit_is_5_days_old(
        run_cli, monkeypatch, fake_processes, tmp_path):
    import time
    monkeypatch.chdir(tmp_path)
    monkeypatch.setenv("VERI_SESSION_RECORD_DAYS", "3")
    module = importlib.import_module("veri.owed_ops")
    sha = "%040d" % 1
    born = int(time.time()) - 5 * 86400

    def age(line, **kwargs):
        return (0, "%d\n" % born, "") if sha in line else (0, "", "")

    fake = fake_processes.answers({
        "git remote get-url origin": (0, "https://example.invalid/r.git\n", ""),
        "git ls-remote origin": (0, "%s\trefs/veri/sessions/mid\n" % sha, ""),
        "git fetch": (0, "", ""),
        "git log": age,
        "git show": age,
        "git cat-file": age,
        "git push origin --delete": (0, "", ""),
    })

    code, out, err = run_cli(module, ["prune"])

    pushes = [call for call in fake.calls if call.startswith("git push")]
    assert (code, out.splitlines(), len(pushes)) == (0, ["pruned refs/veri/sessions/mid"], 1)


def test_prune_with_session_record_days_not_a_whole_number_prunes_run_refs_only_and_names_the_value_in_one_line(
        run_cli, monkeypatch, fake_processes, tmp_path):
    monkeypatch.chdir(tmp_path)
    monkeypatch.setenv("VERI_SESSION_RECORD_DAYS", "a-fortnight")
    module = importlib.import_module("veri.owed_ops")
    monkeypatch.setattr(module.github, "gh_issue_view", lambda number, field: "CLOSED")
    listing = "%040d\trefs/veri/runs/12\n%040d\trefs/veri/sessions/old\n%040d\trefs/heads/veri-sessions/old\n" % (1, 2, 3)
    fake = fake_processes.answers({
        "git remote get-url origin": (0, "https://example.invalid/r.git\n", ""),
        "git ls-remote origin": (0, listing, ""),
        "git fetch": (0, "", ""),
        "git log": (0, "0\n", ""),
        "git push origin --delete": (0, "", ""),
    })

    code, out, err = run_cli(module, ["prune"])

    pushes = [call for call in fake.calls if call.startswith("git push")]
    assert (code, out, pushes, len(err.splitlines()), "a-fortnight" in err) == (
        0, "pruned refs/veri/runs/12\n", ["git push origin --delete refs/veri/runs/12"], 1, True)


def test_prune_whose_fetch_of_the_session_refs_fails_exits_2_with_one_stderr_line(
        run_cli, monkeypatch, fake_processes, tmp_path):
    monkeypatch.chdir(tmp_path)
    monkeypatch.delenv("VERI_SESSION_RECORD_DAYS", raising=False)
    module = importlib.import_module("veri.owed_ops")
    fake = fake_processes.answers({
        "git remote get-url origin": (0, "https://example.invalid/r.git\n", ""),
        "git ls-remote origin": (0, "%040d\trefs/veri/sessions/old\n" % 1, ""),
        "git fetch": (128, "", "fatal: unable to access origin\n"),
        "git log": (128, "", "fatal: bad object\n"),
    })

    code, out, err = run_cli(module, ["prune"])

    pushes = [call for call in fake.calls if call.startswith("git push")]
    assert (code, out, pushes, len(err.splitlines())) == (2, "", [], 1)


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


def test_record_labels_the_issue_before_the_owed_comment_and_again_after_it_6016(
        run_cli, monkeypatch, tmp_path):
    monkeypatch.chdir(tmp_path)
    module = importlib.import_module("veri.owed_ops")
    github, seen = module.github, []
    monkeypatch.setattr(github, "issue_comments", lambda number: [])
    monkeypatch.setattr(github, "gh_comment_post", lambda number, body: seen.append(("comment", number)))
    monkeypatch.setattr(github, "gh_label_ensure", lambda label: seen.append(("ensure", label)))
    monkeypatch.setattr(github, "gh_issue_add_label", lambda number, label: seen.append(("label", number, label)))

    code, out, err = run_cli(module, ["record", "77", "tag v1.2 " + "a" * 40])

    assert (code, seen[0], [entry for entry in seen if entry[0] != "ensure"]) == (
        0, ("ensure", "veri-owed"),
        [("label", 77, "veri-owed"), ("comment", 77), ("label", 77, "veri-owed")])


def test_record_from_a_linked_worktree_writes_only_the_owed_tags_line_to_the_main_trees_owed_tags_file_6016(
        run_cli, monkeypatch, tmp_path):
    main_tree, linked = tmp_path / "main", tmp_path / "linked"
    gitdir = main_tree / ".git" / "worktrees" / "7"
    gitdir.mkdir(parents=True)
    (gitdir / "commondir").write_text("../..\n")
    linked.mkdir()
    (linked / ".git").write_text("gitdir: %s\n" % gitdir)
    monkeypatch.chdir(linked)
    module = importlib.import_module("veri.owed_ops")
    github = module.github
    monkeypatch.setattr(github, "issue_comments", lambda number: [])
    monkeypatch.setattr(github, "gh_comment_post", lambda number, body: None)
    monkeypatch.setattr(github, "gh_label_ensure", lambda label: None)
    monkeypatch.setattr(github, "gh_issue_add_label", lambda number, label: None)
    sha = "a" * 40

    codes = [run_cli(module, ["record", "77", operation])[0]
             for operation in ("delete refs/heads/feature-x", "tag v1.2 " + sha)]

    owed = main_tree / ".tdd" / "owed-tags"
    assert (codes, owed.read_text() if owed.exists() else None) == ([0, 0], "77 v1.2 %s\n" % sha)


def _tag_origin(fake_processes, held):
    """git faked over an origin holding the tags <held>, {name: (commit, message)}, and a clone holding none; answers
    ls-remote, fetch, and `git tag` creating or listing, and push, which moves a held tag only when forced and drops
    one when told to delete. Returns origin's tags."""
    origin, local = dict(held), {}

    def ls_remote(line, **kwargs):
        args = fake.argvs[-1][2:]
        patterns = [arg for arg in args[args.index("origin") + 1:] if not arg.startswith("-")]
        listed = []
        for name, (commit, _) in origin.items():
            refs = [("e" * 40, "refs/tags/" + name)]
            if "--refs" not in args:
                refs.append((commit, "refs/tags/%s^{}" % name))
            listed += ["%s\t%s\n" % (sha, ref) for sha, ref in refs
                       if not patterns or any(fnmatch.fnmatch(ref, p) or fnmatch.fnmatch(ref, "*/" + p)
                                              for p in patterns)]
        return 0, "".join(listed), ""

    def tag(line, **kwargs):
        args = fake.argvs[-1][2:]
        if "-m" in args:
            at = args.index("-m")
            message, (name, commit) = args[at + 1], [a for a in args[:at] + args[at + 2:] if not a.startswith("-")]
            if name in local and not {"-f", "--force"} & set(args):
                return 128, "", "fatal: tag '%s' already exists\n" % name
            local[name] = (commit, message)
            return 0, "", ""
        points = [a.partition("=")[2] or args[args.index(a) + 1] for a in args if a.startswith("--points-at")]
        return 0, "".join(name + "\n" for name, (commit, _) in local.items() if not points or commit == points[0]), ""

    def fetch(line, **kwargs):
        local.update(origin)
        return 0, "", ""

    def push(line, **kwargs):
        args = fake.argvs[-1][2:]
        flags = [arg for arg in args if arg.startswith("-")]
        code = 0
        for refspec in [arg for arg in args if arg not in flags][1:]:
            source, _, target = refspec.lstrip("+").replace("refs/tags/", "").partition(":")
            name = target or source
            if not source or {"-d", "--delete"} & set(flags):
                origin.pop(name, None)
            elif name in origin and not (refspec.startswith("+") or "-f" in flags
                                         or any(flag.startswith("--force") for flag in flags)):
                code = 1
            else:
                origin[name] = local.get(source, (source, ""))
        return code, "", " ! [rejected] (already exists)\n" if code else ""

    fake = fake_processes.answers({
        "git remote get-url origin": (0, "https://example.invalid/r.git\n", ""),
        "git ls-remote": ls_remote,
        "git fetch": fetch,
        "git tag": tag,
        "git push": push,
    })
    return origin


def test_drain_6506_replays_an_owed_tag_whose_name_is_taken_under_the_next_free_name_and_names_it_in_the_answer(
        run_cli, monkeypatch, fake_processes, tmp_path):
    sha = "a" * 40
    module, seen = _owed(monkeypatch, fake_processes, tmp_path,
                         ["veri-owed: tag v9.1 %s\nRelease v9.1\n\nfixes the thing\n" % sha])
    held = {"v9.1": ("b" * 40, "other"), "v9.9": ("c" * 40, "nine"), "v9.10": ("d" * 40, "ten"),
            "nightly": (sha, "nightly")}
    origin = _tag_origin(fake_processes, held)

    code, out, err = run_cli(module, ["drain"])

    tags = {name: (commit, message.strip()) for name, (commit, message) in origin.items()}
    answers = [body.partition("\n") for kind, *_, body in seen["writes"] if kind == "comment"]
    assert (tags, [(first, "v9.11" in rest) for first, _, rest in answers]) == (
        {**held, "v9.11": (sha, "Release v9.1\n\nfixes the thing")}, [("veri-owed-done: tag v9.1 %s" % sha, True)])


def test_drain_6506_pushes_no_tag_for_a_taken_name_when_origin_already_holds_another_version_tag_on_the_commit(
        run_cli, monkeypatch, fake_processes, tmp_path):
    sha = "a" * 40
    module, seen = _owed(monkeypatch, fake_processes, tmp_path,
                         ["veri-owed: tag v9.1 %s\nRelease v9.1\n" % sha])
    held = {"v9.1": ("b" * 40, "other"), "v9.9": (sha, "Release v9.1"), "v9.10": ("d" * 40, "ten")}
    origin = _tag_origin(fake_processes, held)

    code, out, err = run_cli(module, ["drain"])

    answers = [body.partition("\n") for kind, *_, body in seen["writes"] if kind == "comment"]
    assert (origin, [(first, "v9.9" in rest) for first, _, rest in answers]) == (
        held, [("veri-owed-done: tag v9.1 %s" % sha, True)])


def test_drain_6506_whose_push_of_the_next_free_name_fails_posts_no_answer_and_leaves_the_tag_owed(
        run_cli, monkeypatch, fake_processes, tmp_path):
    sha = "a" * 40
    module, seen = _owed(monkeypatch, fake_processes, tmp_path, ["veri-owed: tag v9.1 %s\nRelease v9.1\n" % sha])
    fake = fake_processes.answers({
        "git remote get-url origin": (0, "https://example.invalid/r.git\n", ""),
        "git ls-remote": (0, "%s\trefs/tags/v9.1\n" % ("b" * 40), ""),
        "git tag": (0, "", ""),
        "git push origin": (1, "", "remote: Permission to r.git denied\n"),
    })

    code, out, err = run_cli(module, ["drain"])

    assert (code, [c for c in fake.calls if c.startswith("git push")], seen["writes"]) == (
        1, ["git push origin refs/tags/v9.2"], [])


def test_drain_6506_does_not_count_a_v_tag_not_of_the_version_form_on_the_commit_as_the_replacement(
        run_cli, monkeypatch, fake_processes, tmp_path):
    sha = "a" * 40
    module, seen = _owed(monkeypatch, fake_processes, tmp_path,
                         ["veri-owed: tag v9.1 %s\nRelease v9.1\n" % sha])
    held = {"v9.1": ("b" * 40, "other"), "v9.5-rc1": (sha, "candidate")}
    origin = _tag_origin(fake_processes, held)

    code, out, err = run_cli(module, ["drain"])

    tags = {name: commit for name, (commit, _) in origin.items()}
    answers = [body.partition("\n") for kind, *_, body in seen["writes"] if kind == "comment"]
    assert (tags, [(first, "v9.2" in rest) for first, _, rest in answers]) == (
        {"v9.1": "b" * 40, "v9.5-rc1": sha, "v9.2": sha}, [("veri-owed-done: tag v9.1 %s" % sha, True)])


def test_drain_6506_whose_listing_of_version_tags_fails_pushes_nothing_posts_no_answer_and_leaves_the_tag_owed(
        run_cli, monkeypatch, fake_processes, tmp_path):
    module, seen = _owed(monkeypatch, fake_processes, tmp_path, ["veri-owed: tag v9.1 %s\nRelease v9.1\n" % ("a" * 40)])
    fake = fake_processes.answers({
        "git remote get-url origin": (0, "https://example.invalid/r.git\n", ""),
        "git ls-remote origin refs/tags/v9.1 refs/tags/v9.1^{}": (0, "%s\trefs/tags/v9.1\n" % ("b" * 40), ""),
        "git ls-remote origin refs/tags/v*": (128, "", "fatal: unable to access: Could not resolve host\n"),
        "git tag": (0, "", ""),
        "git push origin": (0, "", ""),
    })

    code, out, err = run_cli(module, ["drain"])

    assert (code, [c for c in fake.calls if c.startswith(("git tag", "git push"))], seen["writes"]) == (1, [], [])


def test_drain_6506_gives_no_version_tag_to_a_taken_name_not_of_the_version_form_though_origin_holds_version_tags(
        run_cli, monkeypatch, fake_processes, tmp_path):
    sha = "a" * 40
    module, seen = _owed(monkeypatch, fake_processes, tmp_path,
                         ["veri-owed: tag nightly %s\nRelease nightly\n" % sha])
    held = {"nightly": ("b" * 40, "other"), "v9.1": ("c" * 40, "one"), "v9.2": (sha, "two")}
    origin = _tag_origin(fake_processes, held)

    code, out, err = run_cli(module, ["drain"])

    assert (code, origin, seen["writes"]) == (1, held, [])
