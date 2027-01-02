"""Helpers the split files of test_comment.py share."""
import importlib
import json


def is_usage(err):
    return (err.count("\n") == 1 and err.endswith("\n")
            and err.startswith("usage: comment.sh <issue> <kind>") and "--note-file" in err)


def rendered_text(tmp_path, posted):
    """The text of the posted comment, or of the last held one when nothing was posted; "" when neither."""
    if posted:
        assert len(posted) == 1
        if isinstance(posted[0], str):
            return posted[0]
        number, body = posted[0]
        assert number == "7"
        return body
    held = tmp_path / ".tdd" / "held-comments.jsonl"
    return json.loads(held.read_text().splitlines()[-1])["body"] if held.exists() else ""


def assert_posted_or_held(tmp_path, kind, url):
    events = [json.loads(line) for line in (tmp_path / ".tdd" / "events.jsonl").read_text().splitlines()]
    assert [(e["event"], e["kind"], e.get("url")) for e in events] in (
        [("comment", kind, url)], [("comment-held", kind, None)])


def _done_setup(monkeypatch, tmp_path, events):
    posted = []
    monkeypatch.setattr(importlib.import_module("github"), "gh_issue_comment",
                        lambda number, body: posted.append((str(number), body)) or "https://github.com/o/r/issues/7#issuecomment-9")
    (tmp_path / ".git").mkdir()
    (tmp_path / ".tdd").mkdir()
    (tmp_path / ".tdd" / "events.jsonl").write_text("".join(json.dumps(e) + "\n" for e in events))
    return posted


def _queued(tmp_path):
    """The `.tdd/github-queue` entries as dicts, in file order; None when there is no queue."""
    path = tmp_path / ".tdd" / "github-queue"
    return [json.loads(line) for line in path.read_text().splitlines()] if path.exists() else None


def _offline_step_done(monkeypatch, tmp_path, incident=False):
    """A step-done post whose comment gets no answer; the status read answers <incident>."""
    github = importlib.import_module("github")
    queue = importlib.import_module("veri.github_queue")

    def no_answer(number, body):
        raise github.NoAnswer("")

    monkeypatch.setattr(github, "gh_issue_comment", no_answer)
    monkeypatch.setattr(queue, "incident", lambda: incident)
    monkeypatch.setattr(queue, "sleep", lambda seconds: None, raising=False)
    (tmp_path / ".git").mkdir()
    (tmp_path / ".tdd").mkdir()
    (tmp_path / ".tdd" / "issue-7.md").write_text("# Plan for #7\n\n- [x] second step bravo\n")


def _queue_one(tmp_path, key):
    with open(tmp_path / ".tdd" / "github-queue", "a") as f:
        f.write(json.dumps({"type": "comment", "issue": "7", "kind": "red",
                            "body": "earlier\n\n<!-- veri-queued %s -->" % key, "key": key}) + "\n")
