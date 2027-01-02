"""Unit cases for `veri.run_records`: the gh login and comments reads a cloud session keeps between pushes."""
import importlib
import json
import sys
from pathlib import Path

import pytest

from gh_login import new_process


@pytest.fixture
def run_records():
    return importlib.import_module("veri.run_records")


def test_in_a_cloud_session_two_pushes_from_a_runs_worktree_read_the_gh_login_once_6334(
        tmp_path, monkeypatch, fake_processes, run_records):
    monkeypatch.setenv("CLAUDE_CODE_REMOTE", "true")
    run = tmp_path / "main" / ".tdd" / "wt" / "7"
    (run / ".tdd").mkdir(parents=True)
    (run / ".git").write_text("gitdir: %s\n" % (tmp_path / "main" / ".git" / "worktrees" / "7"))
    (run / ".tdd" / "events.jsonl").write_text('{"issue": "7", "event": "start"}\n')
    monkeypatch.chdir(run)
    owed = [{"body": "veri-owed: move refs/heads/veri-runs/7 refs/veri/runs/7", "author_association": "NONE",
             "user": {"login": "veri-bot"}}]
    fake = fake_processes.answers({
        "git rev-parse --abbrev-ref HEAD": (0, "tdd/7-records\n", ""),
        "git rev-parse --show-toplevel": (0, "%s\n" % run, ""),
        "git hash-object": (0, "b" * 40 + "\n", ""),
        "git mktree": (0, "c" * 40 + "\n", ""),
        "git commit-tree": (0, "d" * 40 + "\n", ""),
        "git push": (0, "", ""),
        "metrics.sh 7 --json": (0, "{}\n", ""),
        "gh api repos/{owner}/{repo}/issues/7/comments": (0, json.dumps(owed), ""),
        "gh api user": (0, '{"login": "veri-bot"}', ""),
    })

    run_records.after_push()
    new_process()
    run_records.after_push()

    assert fake.calls.count("gh api user") == 1


def test_in_a_cloud_session_park_decision_after_a_push_trusts_the_kept_login_and_asks_no_more_6334(
        tmp_path, monkeypatch, fake_processes, run_cli, run_records):
    monkeypatch.setenv("CLAUDE_CODE_REMOTE", "true")
    run = tmp_path / "main" / ".tdd" / "wt" / "7"
    (run / ".tdd").mkdir(parents=True)
    (run / ".git").write_text("gitdir: %s\n" % (tmp_path / "main" / ".git" / "worktrees" / "7"))
    (run / ".tdd" / "events.jsonl").write_text('{"issue": "7", "event": "start"}\n')
    monkeypatch.chdir(run)
    park_decision = importlib.import_module("veri.park_decision")

    def mine(body):
        return {"body": body, "author_association": "NONE", "user": {"login": "veri-bot"}}

    owed = [mine("veri-owed: move refs/heads/veri-runs/7 refs/veri/runs/7")]
    answers = {
        "git rev-parse --abbrev-ref HEAD": (0, "tdd/7-records\n", ""),
        "git rev-parse --show-toplevel": (0, "%s\n" % run, ""),
        "git hash-object": (0, "b" * 40 + "\n", ""),
        "git mktree": (0, "c" * 40 + "\n", ""),
        "git commit-tree": (0, "d" * 40 + "\n", ""),
        "git push": (0, "", ""),
        "metrics.sh 7 --json": (0, "{}\n", ""),
        "gh api repos/{owner}/{repo}/issues/7/comments": (0, json.dumps(owed), ""),
        "gh api user": (0, '{"login": "veri-bot"}', ""),
    }
    pushing = fake_processes.answers(answers)
    run_records.after_push()
    reads_by_push = pushing.calls.count("gh api user")
    new_process()
    parked = [mine(park_decision.github.PARKED_HEADING + "\n\nwhich design?"), mine("Take design B.")]
    deciding = fake_processes.answers(
        {**answers, "gh api repos/{owner}/{repo}/issues/7/comments": (0, json.dumps(parked), "")})

    decided = run_cli(park_decision, ["7"])

    assert (reads_by_push, decided, deciding.calls.count("gh api user")) == (1, (0, "Take design B.\n", ""), 0)


def test_in_a_cloud_session_a_second_push_reads_unchanged_comments_on_the_first_reads_etag_and_posts_no_move_6334(
        tmp_path, monkeypatch, fake_processes, run_records):
    monkeypatch.setenv("CLAUDE_CODE_REMOTE", "true")
    run = tmp_path / "main" / ".tdd" / "wt" / "7"
    (run / ".tdd").mkdir(parents=True)
    (run / ".git").write_text("gitdir: %s\n" % (tmp_path / "main" / ".git" / "worktrees" / "7"))
    (run / ".tdd" / "events.jsonl").write_text('{"issue": "7", "event": "start"}\n')
    monkeypatch.chdir(run)
    posted = []

    def record_posts(github):
        monkeypatch.setattr(github, "gh_comment_post", lambda number, body: posted.append(body.split("\n")[0]))
        monkeypatch.setattr(github, "gh_issue_add_label", lambda number, label: None)

    record_posts(importlib.import_module("veri.github"))
    body = json.dumps([{"body": "veri-owed: move refs/heads/veri-runs/7 refs/veri/runs/7",
                        "author_association": "OWNER", "user": {"login": "owner"}}])

    def gh(line, **kwargs):
        if " -i " not in line:
            return 0, body, ""
        if 'If-None-Match: W/"c1"' in line:
            return 1, 'HTTP/2.0 304 Not Modified\nEtag: W/"c1"\n\n', "gh: HTTP 304\n"
        return 0, 'HTTP/2.0 200 OK\nEtag: W/"c1"\n\n' + body, ""

    fake = fake_processes.answers({
        "git rev-parse --abbrev-ref HEAD": (0, "tdd/7-records\n", ""),
        "git rev-parse --show-toplevel": (0, "%s\n" % run, ""),
        "git hash-object": (0, "b" * 40 + "\n", ""),
        "git mktree": (0, "c" * 40 + "\n", ""),
        "git commit-tree": (0, "d" * 40 + "\n", ""),
        "git push": (0, "", ""),
        "metrics.sh 7 --json": (0, "{}\n", ""),
        "gh api user": (0, '{"login": "owner"}', ""),
        "gh api -i ": gh,
    }, default=gh)

    run_records.after_push()
    veri = Path(run_records.__file__).parent
    for name, module in list(sys.modules.items()):
        if name == "veri" or Path(getattr(module, "__file__", None) or "").parent == veri:
            monkeypatch.delitem(sys.modules, name)
    next_process = importlib.import_module("veri.run_records")
    assert next_process.github is not run_records.github
    record_posts(next_process.github)
    first_push = len(fake.calls)
    next_process.after_push()

    second_reads = [call for call in fake.calls[first_push:] if "issues/7/comments" in call]
    assert (['If-None-Match: W/"c1"' in call for call in second_reads], posted,
            (run / ".tdd" / "issue-7-comments-read").exists()) == ([True], [], True)


def test_in_a_cloud_session_a_done_comment_posted_after_the_last_read_is_seen_and_the_move_asked_again_6334(
        tmp_path, monkeypatch, fake_processes, run_records):
    monkeypatch.setenv("CLAUDE_CODE_REMOTE", "true")
    run = tmp_path / "main" / ".tdd" / "wt" / "7"
    (run / ".tdd").mkdir(parents=True)
    (run / ".git").write_text("gitdir: %s\n" % (tmp_path / "main" / ".git" / "worktrees" / "7"))
    (run / ".tdd" / "events.jsonl").write_text('{"issue": "7", "event": "start"}\n')
    monkeypatch.chdir(run)
    posted = []

    def record_posts(github):
        monkeypatch.setattr(github, "gh_comment_post", lambda number, body: posted.append(body.split("\n")[0]))
        monkeypatch.setattr(github, "gh_issue_add_label", lambda number, label: None)

    record_posts(importlib.import_module("veri.github"))
    move = "move refs/heads/veri-runs/7 refs/veri/runs/7"

    def owner(body):
        return {"body": body, "author_association": "OWNER", "user": {"login": "owner"}}

    served = {"tag": 'W/"c1"', "comments": [owner("veri-owed: " + move)]}

    def gh(line, **kwargs):
        body = json.dumps(served["comments"])
        if " -i " not in line:
            return 0, body, ""
        if "If-None-Match: " + served["tag"] in line:
            return 1, "HTTP/2.0 304 Not Modified\nEtag: %s\n\n" % served["tag"], "gh: HTTP 304\n"
        return 0, "HTTP/2.0 200 OK\nEtag: %s\n\n%s" % (served["tag"], body), ""

    fake = fake_processes.answers({
        "git rev-parse --abbrev-ref HEAD": (0, "tdd/7-records\n", ""),
        "git rev-parse --show-toplevel": (0, "%s\n" % run, ""),
        "git hash-object": (0, "b" * 40 + "\n", ""),
        "git mktree": (0, "c" * 40 + "\n", ""),
        "git commit-tree": (0, "d" * 40 + "\n", ""),
        "git push": (0, "", ""),
        "metrics.sh 7 --json": (0, "{}\n", ""),
        "gh api user": (0, '{"login": "owner"}', ""),
        "gh api -i ": gh,
    }, default=gh)

    run_records.after_push()
    served.update(tag='W/"c2"', comments=served["comments"] + [owner("veri-owed-done: " + move)])
    veri = Path(run_records.__file__).parent
    for name, module in list(sys.modules.items()):
        if name == "veri" or Path(getattr(module, "__file__", None) or "").parent == veri:
            monkeypatch.delitem(sys.modules, name)
    next_process = importlib.import_module("veri.run_records")
    assert next_process.github is not run_records.github
    record_posts(next_process.github)
    first_push = len(fake.calls)
    next_process.after_push()

    second_reads = [call for call in fake.calls[first_push:] if "issues/7/comments" in call]
    assert (['If-None-Match: W/"c1"' in call for call in second_reads], posted) == ([True], ["veri-owed: " + move])


def test_in_a_cloud_session_a_comments_read_answered_200_replaces_the_kept_answer_for_the_push_after_it_6334(
        tmp_path, monkeypatch, fake_processes, run_records):
    monkeypatch.setenv("CLAUDE_CODE_REMOTE", "true")
    run = tmp_path / "main" / ".tdd" / "wt" / "7"
    (run / ".tdd").mkdir(parents=True)
    (run / ".git").write_text("gitdir: %s\n" % (tmp_path / "main" / ".git" / "worktrees" / "7"))
    (run / ".tdd" / "events.jsonl").write_text('{"issue": "7", "event": "start"}\n')
    monkeypatch.chdir(run)
    posted = []

    def record_posts(github):
        monkeypatch.setattr(github, "gh_comment_post", lambda number, body: posted.append(body.split("\n")[0]))
        monkeypatch.setattr(github, "gh_issue_add_label", lambda number, label: None)

    def new_process(previous):
        veri = Path(previous.__file__).parent
        for name, module in list(sys.modules.items()):
            if name == "veri" or Path(getattr(module, "__file__", None) or "").parent == veri:
                monkeypatch.delitem(sys.modules, name)
        following = importlib.import_module("veri.run_records")
        assert following.github is not previous.github
        record_posts(following.github)
        return following

    record_posts(importlib.import_module("veri.github"))
    move = "move refs/heads/veri-runs/7 refs/veri/runs/7"

    def owner(body):
        return {"body": body, "author_association": "OWNER", "user": {"login": "owner"}}

    served = {"tag": 'W/"c1"', "comments": [owner("veri-owed: " + move)]}

    def gh(line, **kwargs):
        body = json.dumps(served["comments"])
        if " -i " not in line:
            return 0, body, ""
        if "If-None-Match: " + served["tag"] in line:
            return 1, "HTTP/2.0 304 Not Modified\nEtag: %s\n\n" % served["tag"], "gh: HTTP 304\n"
        return 0, "HTTP/2.0 200 OK\nEtag: %s\n\n%s" % (served["tag"], body), ""

    fake = fake_processes.answers({
        "git rev-parse --abbrev-ref HEAD": (0, "tdd/7-records\n", ""),
        "git rev-parse --show-toplevel": (0, "%s\n" % run, ""),
        "git hash-object": (0, "b" * 40 + "\n", ""),
        "git mktree": (0, "c" * 40 + "\n", ""),
        "git commit-tree": (0, "d" * 40 + "\n", ""),
        "git push": (0, "", ""),
        "metrics.sh 7 --json": (0, "{}\n", ""),
        "gh api user": (0, '{"login": "owner"}', ""),
        "gh api -i ": gh,
    }, default=gh)

    run_records.after_push()
    served.update(tag='W/"c2"', comments=served["comments"] + [owner("veri-owed-done: " + move)])
    second_process = new_process(run_records)
    second_process.after_push()
    third_process = new_process(second_process)
    posted.clear()
    first_push = len(fake.calls)
    third_process.after_push()

    third_reads = [call for call in fake.calls[first_push:] if "issues/7/comments" in call]
    assert (['If-None-Match: W/"c2"' in call for call in third_reads], posted) == ([True], ["veri-owed: " + move])


def test_in_a_cloud_session_a_kept_comments_read_cut_short_is_read_again_plainly_and_kept_for_the_push_after_6334(
        tmp_path, monkeypatch, fake_processes, run_records):
    monkeypatch.setenv("CLAUDE_CODE_REMOTE", "true")
    run = tmp_path / "main" / ".tdd" / "wt" / "7"
    (run / ".tdd").mkdir(parents=True)
    (run / ".git").write_text("gitdir: %s\n" % (tmp_path / "main" / ".git" / "worktrees" / "7"))
    (run / ".tdd" / "events.jsonl").write_text('{"issue": "7", "event": "start"}\n')
    monkeypatch.chdir(run)
    github = importlib.import_module("veri.github")
    monkeypatch.setattr(github, "_TAGGED", {})
    posted = []
    monkeypatch.setattr(github, "gh_comment_post", lambda number, body: posted.append(body.split("\n")[0]))
    monkeypatch.setattr(github, "gh_issue_add_label", lambda number, label: None)
    body = json.dumps([{"body": "veri-owed: move refs/heads/veri-runs/7 refs/veri/runs/7",
                        "author_association": "OWNER", "user": {"login": "owner"}}])

    def gh(line, **kwargs):
        if " -i " not in line:
            return 0, body, ""
        if 'If-None-Match: W/"c1"' in line:
            return 1, 'HTTP/2.0 304 Not Modified\nEtag: W/"c1"\n\n', "gh: HTTP 304\n"
        return 0, 'HTTP/2.0 200 OK\nEtag: W/"c1"\n\n' + body, ""

    fake = fake_processes.answers({
        "git rev-parse --abbrev-ref HEAD": (0, "tdd/7-records\n", ""),
        "git rev-parse --show-toplevel": (0, "%s\n" % run, ""),
        "git hash-object": (0, "b" * 40 + "\n", ""),
        "git mktree": (0, "c" * 40 + "\n", ""),
        "git commit-tree": (0, "d" * 40 + "\n", ""),
        "git push": (0, "", ""),
        "metrics.sh 7 --json": (0, "{}\n", ""),
        "gh api user": (0, '{"login": "owner"}', ""),
        "gh api -i ": gh,
    }, default=gh)

    run_records.after_push()
    record = run / ".tdd" / "issue-7-comments-read"
    kept = record.read_text()
    record.write_text(kept[:len(kept) // 2])
    github._TAGGED.clear()
    first_push = len(fake.calls)
    run_records.after_push()
    github._TAGGED.clear()
    second_push = len(fake.calls)
    run_records.after_push()

    second_reads = [call for call in fake.calls[first_push:second_push] if "issues/7/comments" in call]
    third_reads = [call for call in fake.calls[second_push:] if "issues/7/comments" in call]
    assert (["If-None-Match" in call for call in second_reads],
            ['If-None-Match: W/"c1"' in call for call in third_reads], posted) == ([False], [True], [])
