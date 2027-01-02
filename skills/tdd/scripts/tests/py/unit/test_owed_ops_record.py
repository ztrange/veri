"""In-process cases for owed-ops.sh's record: posts an owed line on an issue and labels it."""
import importlib

from gh_login import answer_user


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


def test_record_5637_for_an_operation_the_issue_holds_undrained_from_a_trusted_author_posts_no_second_comment_still_labels_and_exits_0(
        run_cli, monkeypatch, fake_processes, tmp_path):
    monkeypatch.chdir(tmp_path)
    module = importlib.import_module("veri.owed_ops")
    github, seen = module.github, []
    kept = [{"body": "veri-owed: delete refs/heads/tdd/7-x\n", "user": {"login": "owner"},
             "author_association": "OWNER"}]
    answer_user(monkeypatch)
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
    answer_user(monkeypatch)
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
    answer_user(monkeypatch)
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
    answer_user(monkeypatch)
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
    answer_user(monkeypatch)
    monkeypatch.setattr(github, "issue_comments", lambda number: kept)
    monkeypatch.setattr(github, "gh_comment_post", lambda number, body: seen.append(("comment", number, body)))
    monkeypatch.setattr(github, "gh_label_ensure", lambda label: seen.append(("ensure", label)))
    monkeypatch.setattr(github, "gh_issue_add_label", lambda number, label: seen.append(("label", number, label)))

    code, out, err = run_cli(module, ["record", "7", "delete refs/heads/tdd/7-x"])

    posted = [s for s in seen if s[0] == "comment"]
    assert (code, [(p[1], p[2].split("\n")[0]) for p in posted]) == (0, [(7, "veri-owed: delete refs/heads/tdd/7-x")])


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
