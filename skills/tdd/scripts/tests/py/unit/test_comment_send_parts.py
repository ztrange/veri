"""send_parts: a comment posted to its issue and journaled."""
import importlib
import json
import pathlib

import pytest

URL = "https://x/1\n"


def test_a_comment_is_posted_to_its_issue_and_journaled_with_the_url_as_github_answered_it(monkeypatch, tmp_path):
    comment_post = importlib.import_module("veri.comment_post")
    github = importlib.import_module("github")
    (tmp_path / ".git").mkdir()
    monkeypatch.chdir(tmp_path)
    posted = []
    monkeypatch.setattr(github, "gh_issue_comment", lambda number, body: posted.append((number, body)) or URL)

    code = comment_post.send_parts(comment_post.Comment("7", "red", "the body\n"))

    assert code == 0
    assert posted == [("7", "the body\n")]
    events = [json.loads(line) for line in (tmp_path / ".tdd" / "events.jsonl").read_text().splitlines()]
    assert [(e["event"], e["kind"], e["url"]) for e in events] == [("comment", "red", URL)]


def test_the_url_of_a_step_done_comment_is_journaled_without_its_trailing_newline(monkeypatch, tmp_path):
    comment_post = importlib.import_module("veri.comment_post")
    github = importlib.import_module("github")
    (tmp_path / ".git").mkdir()
    monkeypatch.chdir(tmp_path)
    monkeypatch.setattr(github, "gh_issue_comment", lambda number, body: URL)

    code = comment_post.send_parts(comment_post.Comment("7", "step-done", "the body\n"))

    assert code == 0
    events = [json.loads(line) for line in (tmp_path / ".tdd" / "events.jsonl").read_text().splitlines()]
    assert [(e["event"], e["kind"], e["url"]) for e in events] == [("comment", "step-done", "https://x/1")]


def test_of_five_saved_entries_three_are_landed_and_the_comment_is_queued_behind_the_other_two(monkeypatch, tmp_path):
    comment_post = importlib.import_module("veri.comment_post")
    github = importlib.import_module("github")
    queue = comment_post.github_queue
    (tmp_path / ".git").mkdir()
    monkeypatch.chdir(tmp_path)
    posted = []
    monkeypatch.setattr(github, "gh_issue_comment", lambda number, body: posted.append(body) or URL)
    monkeypatch.setattr(github, "issue_comments", lambda number: [])
    monkeypatch.setattr(queue, "sleep", lambda seconds: None)
    for n in range(1, 6):
        queue.queue_comment(str(tmp_path), queue.QueuedComment("7", "red", "saved %d\n" % n))

    code = comment_post.send_parts(comment_post.Comment("7", "red", "the body\n"))

    assert code == 0
    assert [body.splitlines()[0] for body in posted] == ["saved 1", "saved 2", "saved 3"]
    left = [json.loads(line)["body"].splitlines()[0] for line in queue.entries_of(str(tmp_path))]
    assert left == ["saved 4", "saved 5", "the body"]


@pytest.mark.parametrize("kind", ["done", "bailed", "stopped"])
def test_a_comment_that_ends_a_run_is_posted_after_all_five_saved_entries_are_landed(kind, monkeypatch, tmp_path):
    comment_post = importlib.import_module("veri.comment_post")
    github = importlib.import_module("github")
    queue = comment_post.github_queue
    (tmp_path / ".git").mkdir()
    monkeypatch.chdir(tmp_path)
    posted = []
    monkeypatch.setattr(github, "gh_issue_comment", lambda number, body: posted.append(body) or URL)
    monkeypatch.setattr(github, "issue_comments", lambda number: [])
    monkeypatch.setattr(queue, "sleep", lambda seconds: None)
    for n in range(1, 6):
        queue.queue_comment(str(tmp_path), queue.QueuedComment("7", "red", "saved %d\n" % n))

    code = comment_post.send_parts(comment_post.Comment("7", kind, "the body\n"))

    assert code == 0
    assert [body.splitlines()[0] for body in posted] == ["saved 1", "saved 2", "saved 3", "saved 4", "saved 5", "the body"]
    assert not queue.entries_of(str(tmp_path))


def test_the_held_texts_are_posted_in_the_comment_after_its_own_text_and_the_held_file_is_left(monkeypatch, tmp_path):
    comment_post = importlib.import_module("veri.comment_post")
    github = importlib.import_module("github")
    held_comments = importlib.import_module("held_comments")
    (tmp_path / ".git").mkdir()
    monkeypatch.chdir(tmp_path)
    posted = []
    monkeypatch.setattr(github, "gh_issue_comment", lambda number, body: posted.append((number, body)) or URL)
    held = pathlib.Path(held_comments.held_file())
    held.parent.mkdir(exist_ok=True)
    held_comments.keep_held(str(held), [("green", "first held\n"), ("refactor", "second held\n")])

    code = comment_post.send_parts(comment_post.Comment("7", "red", "the body\n"))

    assert code == 0
    assert posted == [("7", "the body\n\nfirst held\n\nsecond held\n")]
    assert not held.exists()


def test_the_held_file_is_left_by_a_send_with_no_answer_and_removed_by_one_github_accepts(monkeypatch, tmp_path):
    comment_post = importlib.import_module("veri.comment_post")
    github = importlib.import_module("github")
    held_comments = importlib.import_module("held_comments")
    (tmp_path / ".git").mkdir()
    monkeypatch.chdir(tmp_path)
    monkeypatch.setattr(comment_post.github_queue, "down", lambda top: False)
    held = pathlib.Path(held_comments.held_file())
    held.parent.mkdir(exist_ok=True)
    held_comments.keep_held(str(held), [("green", "held\n")])
    before = held.read_text()

    def no_answer(number, body):
        raise github.NoAnswer("")

    monkeypatch.setattr(github, "gh_issue_comment", no_answer)
    with pytest.raises(github.NoAnswer):
        comment_post.send_parts(comment_post.Comment("7", "red", "the body\n"))
    assert held.read_text() == before

    monkeypatch.setattr(github, "gh_issue_comment", lambda number, body: URL)
    code = comment_post.send_parts(comment_post.Comment("7", "red", "the body\n"))

    assert code == 0
    assert not held.exists()


def test_a_comment_sent_to_a_target_is_posted_there_alone_and_the_held_file_is_left_for_the_issue(monkeypatch, tmp_path):
    comment_post = importlib.import_module("veri.comment_post")
    github = importlib.import_module("github")
    held_comments = importlib.import_module("held_comments")
    (tmp_path / ".git").mkdir()
    monkeypatch.chdir(tmp_path)
    posted = []
    monkeypatch.setattr(github, "gh_issue_comment", lambda number, body: posted.append((number, body)) or URL)
    held = pathlib.Path(held_comments.held_file())
    held.parent.mkdir(exist_ok=True)
    held_comments.keep_held(str(held), [("green", "held\n")])
    before = held.read_text()

    code = comment_post.send_parts(comment_post.Comment("7", "red", "the body\n"), target="9")

    assert code == 0
    assert posted == [("9", "the body\n")]
    assert held.exists() and held.read_text() == before
