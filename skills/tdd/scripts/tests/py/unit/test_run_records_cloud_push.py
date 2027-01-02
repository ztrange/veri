"""Unit cases for `veri.run_records`: the push to the veri-runs branch and the move it records as owed."""
import importlib

import pytest


@pytest.fixture
def run_records():
    return importlib.import_module("veri.run_records")


def test_in_a_cloud_session_the_records_commit_is_pushed_to_the_veri_runs_branch_and_not_to_the_veri_ref(
        tmp_path, monkeypatch, fake_processes, run_records):
    monkeypatch.setenv("CLAUDE_CODE_REMOTE", "true")
    (tmp_path / ".tdd").mkdir()
    (tmp_path / ".tdd" / "events.jsonl").write_text('{"issue": "7", "event": "start"}\n')
    monkeypatch.chdir(tmp_path)
    github = importlib.import_module("veri.github")
    writes_made = []
    monkeypatch.setattr(github, "gh_comment_post", lambda number, body: writes_made.append(("comment", number, body.split("\n")[0])))
    monkeypatch.setattr(github, "issue_comments", lambda number, **kwargs: [])
    monkeypatch.setattr(github, "gh_label_ensure", lambda label: writes_made.append(("ensure", label)))
    monkeypatch.setattr(github, "gh_issue_add_label", lambda number, label: writes_made.append(("label", number, label)))
    fake = fake_processes.answers({
        "git rev-parse --abbrev-ref HEAD": (0, "tdd/7-records\n", ""),
        "git hash-object": (0, "b" * 40 + "\n", ""),
        "git mktree": (0, "c" * 40 + "\n", ""),
        "git commit-tree": (0, "d" * 40 + "\n", ""),
        "git push": (0, "", ""),
        "metrics.sh 7 --json": (0, "{}\n", ""),
    })

    run_records.after_push()

    pushes = [argv for argv, kwargs in fake.seen if argv[1:2] == ["push"]]
    assert [argv[-1] for argv in pushes] == ["d" * 40 + ":refs/heads/veri-runs/7"]
    assert all("--force" in argv for argv in pushes)
    assert ("comment", "7", "veri-owed: move refs/heads/veri-runs/7 refs/veri/runs/7") in writes_made
    assert ("label", "7", "veri-owed") in writes_made


def test_outside_a_cloud_session_a_landed_push_records_no_veri_owed_comment_and_adds_no_label(
        tmp_path, monkeypatch, fake_processes, run_records):
    monkeypatch.delenv("CLAUDE_CODE_REMOTE", raising=False)
    (tmp_path / ".tdd").mkdir()
    (tmp_path / ".tdd" / "events.jsonl").write_text('{"issue": "7", "event": "start"}\n')
    monkeypatch.chdir(tmp_path)
    github = importlib.import_module("veri.github")
    writes_made = []
    monkeypatch.setattr(github, "gh_comment_post", lambda number, body: writes_made.append(("comment", number, body.split("\n")[0])))
    monkeypatch.setattr(github, "gh_label_ensure", lambda label: writes_made.append(("ensure", label)))
    monkeypatch.setattr(github, "gh_issue_add_label", lambda number, label: writes_made.append(("label", number, label)))
    fake = fake_processes.answers({
        "git rev-parse --abbrev-ref HEAD": (0, "tdd/7-records\n", ""),
        "git hash-object": (0, "b" * 40 + "\n", ""),
        "git mktree": (0, "c" * 40 + "\n", ""),
        "git commit-tree": (0, "d" * 40 + "\n", ""),
        "git push": (0, "", ""),
        "metrics.sh 7 --json": (0, "{}\n", ""),
    })

    run_records.after_push()

    pushed = [argv[-1] for argv, kwargs in fake.seen if argv[1:2] == ["push"]]
    assert (len(pushed), writes_made) == (1, [])


def test_outside_a_cloud_session_a_landed_push_that_fell_back_to_the_veri_runs_branch_records_the_move_owed_6135(
        tmp_path, monkeypatch, fake_processes, run_records):
    monkeypatch.delenv("CLAUDE_CODE_REMOTE", raising=False)
    (tmp_path / ".tdd").mkdir()
    (tmp_path / ".tdd" / "events.jsonl").write_text('{"issue": "7", "event": "start"}\n')
    monkeypatch.chdir(tmp_path)
    github = importlib.import_module("veri.github")
    writes_made = []
    monkeypatch.setattr(github, "gh_comment_post", lambda number, body: writes_made.append(("comment", number, body.split("\n")[0])))
    monkeypatch.setattr(github, "issue_comments", lambda number, **kwargs: [])
    monkeypatch.setattr(github, "gh_issue_add_label", lambda number, label: writes_made.append(("label", number, label)))
    fake_processes.answers({
        "git rev-parse --abbrev-ref HEAD": (0, "tdd/7-records\n", ""),
        "git hash-object": (0, "b" * 40 + "\n", ""),
        "git mktree": (0, "c" * 40 + "\n", ""),
        "git commit-tree": (0, "d" * 40 + "\n", ""),
        "git push": lambda line, **kwargs: (1, "", "remote: denied\n") if line.endswith(":refs/veri/runs/7") else (0, "", ""),
        "metrics.sh 7 --json": (0, "{}\n", ""),
    })

    run_records.after_push()

    assert writes_made == [("comment", "7", "veri-owed: move refs/heads/veri-runs/7 refs/veri/runs/7"),
                           ("label", "7", "veri-owed")]


def test_in_a_cloud_session_a_second_landed_push_of_the_run_records_no_second_move_owed_comment(
        tmp_path, monkeypatch, fake_processes, run_records):
    monkeypatch.setenv("CLAUDE_CODE_REMOTE", "true")
    (tmp_path / ".tdd").mkdir()
    (tmp_path / ".tdd" / "events.jsonl").write_text('{"issue": "7", "event": "start"}\n')
    monkeypatch.chdir(tmp_path)
    github = importlib.import_module("veri.github")
    writes_made = []
    posted = []

    def post(number, body):
        writes_made.append(("comment", number, body.split("\n")[0]))
        posted.append({"body": body, "author_association": "OWNER", "user": {"login": "owner"}})

    monkeypatch.setattr(github, "gh_comment_post", post)
    monkeypatch.setattr(github, "issue_comments", lambda number, **kwargs: list(posted))
    monkeypatch.setattr(github, "gh_label_ensure", lambda label: writes_made.append(("ensure", label)))
    monkeypatch.setattr(github, "gh_issue_add_label", lambda number, label: writes_made.append(("label", number, label)))
    fake_processes.answers({
        "git rev-parse --abbrev-ref HEAD": (0, "tdd/7-records\n", ""),
        "git hash-object": (0, "b" * 40 + "\n", ""),
        "git mktree": (0, "c" * 40 + "\n", ""),
        "git commit-tree": (0, "d" * 40 + "\n", ""),
        "git push": (0, "", ""),
        "metrics.sh 7 --json": (0, "{}\n", ""),
    })

    run_records.after_push()
    run_records.after_push()

    owed = [w for w in writes_made if w[0] == "comment"]
    assert owed == [("comment", "7", "veri-owed: move refs/heads/veri-runs/7 refs/veri/runs/7")]


def test_in_a_cloud_session_a_landed_push_with_a_move_owed_line_unanswered_on_the_issue_records_no_new_move_5601(
        tmp_path, monkeypatch, fake_processes, run_records):
    monkeypatch.setenv("CLAUDE_CODE_REMOTE", "true")
    (tmp_path / ".tdd").mkdir()
    (tmp_path / ".tdd" / "events.jsonl").write_text('{"issue": "7", "event": "start"}\n')
    monkeypatch.chdir(tmp_path)
    github = importlib.import_module("veri.github")
    writes_made = []
    move = "move refs/heads/veri-runs/7 refs/veri/runs/7"
    comments = [{"body": "veri-owed: " + move, "author_association": "OWNER", "user": {"login": "owner"}}]
    monkeypatch.setattr(github, "gh_comment_post", lambda number, body: writes_made.append(("comment", number, body.split("\n")[0])))
    monkeypatch.setattr(github, "issue_comments", lambda number, **kwargs: list(comments))
    monkeypatch.setattr(github, "gh_label_ensure", lambda label: writes_made.append(("ensure", label)))
    monkeypatch.setattr(github, "gh_issue_add_label", lambda number, label: writes_made.append(("label", number, label)))
    fake_processes.answers({
        "git rev-parse --abbrev-ref HEAD": (0, "tdd/7-records\n", ""),
        "git hash-object": (0, "b" * 40 + "\n", ""),
        "git mktree": (0, "c" * 40 + "\n", ""),
        "git commit-tree": (0, "d" * 40 + "\n", ""),
        "git push": (0, "", ""),
        "metrics.sh 7 --json": (0, "{}\n", ""),
    })

    run_records.after_push()

    assert [w for w in writes_made if w[0] in ("comment", "label")] == []


def test_in_a_cloud_session_a_landed_push_with_the_only_move_owed_line_answered_and_the_marker_present_records_a_new_move_5601(
        tmp_path, monkeypatch, fake_processes, run_records):
    monkeypatch.setenv("CLAUDE_CODE_REMOTE", "true")
    (tmp_path / ".tdd").mkdir()
    (tmp_path / ".tdd" / "events.jsonl").write_text('{"issue": "7", "event": "start"}\n')
    (tmp_path / ".tdd" / "issue-7-move-owed").write_text("")
    monkeypatch.chdir(tmp_path)
    github = importlib.import_module("veri.github")
    writes_made = []
    move = "move refs/heads/veri-runs/7 refs/veri/runs/7"
    comments = [{"body": "veri-owed: " + move, "author_association": "OWNER", "user": {"login": "owner"}},
                {"body": "veri-owed-done: " + move, "author_association": "OWNER", "user": {"login": "owner"}}]
    monkeypatch.setattr(github, "gh_comment_post", lambda number, body: writes_made.append(("comment", number, body.split("\n")[0])))
    monkeypatch.setattr(github, "issue_comments", lambda number, **kwargs: list(comments))
    monkeypatch.setattr(github, "gh_label_ensure", lambda label: writes_made.append(("ensure", label)))
    monkeypatch.setattr(github, "gh_issue_add_label", lambda number, label: writes_made.append(("label", number, label)))
    fake_processes.answers({
        "git rev-parse --abbrev-ref HEAD": (0, "tdd/7-records\n", ""),
        "git hash-object": (0, "b" * 40 + "\n", ""),
        "git mktree": (0, "c" * 40 + "\n", ""),
        "git commit-tree": (0, "d" * 40 + "\n", ""),
        "git push": (0, "", ""),
        "metrics.sh 7 --json": (0, "{}\n", ""),
    })

    run_records.after_push()

    assert ("comment", "7", "veri-owed: " + move) in writes_made
    assert ("label", "7", "veri-owed") in writes_made


def test_in_a_cloud_session_a_landed_push_with_a_done_line_only_before_the_move_owed_line_records_no_new_move_5601(
        tmp_path, monkeypatch, fake_processes, run_records):
    monkeypatch.setenv("CLAUDE_CODE_REMOTE", "true")
    (tmp_path / ".tdd").mkdir()
    (tmp_path / ".tdd" / "events.jsonl").write_text('{"issue": "7", "event": "start"}\n')
    monkeypatch.chdir(tmp_path)
    github = importlib.import_module("veri.github")
    writes_made = []
    move = "move refs/heads/veri-runs/7 refs/veri/runs/7"
    comments = [{"body": "veri-owed-done: " + move, "author_association": "OWNER", "user": {"login": "owner"}},
                {"body": "veri-owed: " + move, "author_association": "OWNER", "user": {"login": "owner"}}]
    monkeypatch.setattr(github, "gh_comment_post", lambda number, body: writes_made.append(("comment", number, body.split("\n")[0])))
    monkeypatch.setattr(github, "issue_comments", lambda number, **kwargs: list(comments))
    monkeypatch.setattr(github, "gh_label_ensure", lambda label: writes_made.append(("ensure", label)))
    monkeypatch.setattr(github, "gh_issue_add_label", lambda number, label: writes_made.append(("label", number, label)))
    fake_processes.answers({
        "git rev-parse --abbrev-ref HEAD": (0, "tdd/7-records\n", ""),
        "git hash-object": (0, "b" * 40 + "\n", ""),
        "git mktree": (0, "c" * 40 + "\n", ""),
        "git commit-tree": (0, "d" * 40 + "\n", ""),
        "git push": (0, "", ""),
        "metrics.sh 7 --json": (0, "{}\n", ""),
    })

    run_records.after_push()

    assert [w for w in writes_made if w[0] in ("comment", "label")] == []


def test_in_a_cloud_session_a_refused_push_of_the_records_commit_is_one_stderr_line_naming_the_veri_runs_branch(
        tmp_path, monkeypatch, capsys, fake_processes, run_records):
    monkeypatch.setenv("CLAUDE_CODE_REMOTE", "true")
    (tmp_path / ".tdd").mkdir()
    (tmp_path / ".tdd" / "events.jsonl").write_text('{"issue": "7", "event": "start"}\n')
    monkeypatch.chdir(tmp_path)
    fake_processes.answers({
        "git rev-parse --abbrev-ref HEAD": (0, "tdd/7-records\n", ""),
        "git hash-object": (0, "b" * 40 + "\n", ""),
        "git mktree": (0, "c" * 40 + "\n", ""),
        "git commit-tree": (0, "d" * 40 + "\n", ""),
        "git push": (1, "", "remote: denied\n"),
        "metrics.sh 7 --json": (0, "{}\n", ""),
    })

    run_records.after_push()

    err = capsys.readouterr().err.splitlines()
    assert (len(err), "refs/heads/veri-runs/7" in "".join(err)) == (1, True)
