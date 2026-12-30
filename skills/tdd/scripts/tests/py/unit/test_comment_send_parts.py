"""send_parts: a comment posted to its issue and journaled."""
import importlib
import json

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
