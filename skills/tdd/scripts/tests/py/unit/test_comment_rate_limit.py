"""In-process cases for veri/comment.py: a comment refused by a rate limit is queued (#6248)."""
import importlib
import json
import subprocess
import sys

import pytest
from comment_support import _offline_step_done, _queue_one, _queued


@pytest.mark.parametrize("refusal", ["API rate limit exceeded", "You have exceeded a secondary rate limit"],
                         ids=["primary", "secondary"])
def test_6248_a_comment_refused_by_a_rate_limit_is_queued_with_exit_0(
        monkeypatch, run_cli, fake_processes, tmp_path, refusal):
    comment = importlib.import_module("veri.comment")
    monkeypatch.setattr(importlib.import_module("veri.github_queue"), "incident", lambda: False)
    monkeypatch.setenv("VERI_GH_REFUSAL_RETRIES", "0")
    said = "gh: %s (HTTP 403)\n" % refusal

    def refused(line, **kwargs):
        if kwargs.get("stderr") == subprocess.PIPE:
            return 1, "", said
        sys.stderr.write(said)
        return 1, "", ""

    fake_processes.answers({"gh api repos/{owner}/{repo}/issues/7/comments": refused})
    (tmp_path / ".git").mkdir()
    (tmp_path / ".tdd").mkdir()
    (tmp_path / ".tdd" / "issue-7.md").write_text("# Plan for #7\n\n- [x] second step bravo\n")

    code, out, err = run_cli(comment, ["7", "step-done"], cwd=tmp_path)

    assert code == 0, err
    [entry] = _queued(tmp_path)
    assert (entry["type"], entry["issue"], entry["kind"]) == ("comment", "7", "step-done")
    assert out == "queued %s\n" % entry["key"]
    events = [json.loads(line) for line in (tmp_path / ".tdd" / "events.jsonl").read_text().splitlines()]
    assert [(e["event"], e["kind"], e["key"]) for e in events] == [("comment-queued", "step-done", entry["key"])]
    assert not (tmp_path / ".tdd" / "github-outage").exists()
    assert said in err


def test_6248_a_comment_refused_for_another_reason_exits_2_queueing_nothing(
        monkeypatch, run_cli, fake_processes, tmp_path):
    comment = importlib.import_module("veri.comment")
    monkeypatch.setattr(importlib.import_module("veri.github_queue"), "incident", lambda: False)
    said = "gh: HTTP 403: Resource not accessible\n"

    def refused(line, **kwargs):
        if kwargs.get("stderr") == subprocess.PIPE:
            return 1, "", said
        sys.stderr.write(said)
        return 1, "", ""

    fake_processes.answers({"gh api repos/{owner}/{repo}/issues/7/comments": refused})
    (tmp_path / ".git").mkdir()
    (tmp_path / ".tdd").mkdir()
    (tmp_path / ".tdd" / "issue-7.md").write_text("# Plan for #7\n\n- [x] second step bravo\n")

    code, out, err = run_cli(comment, ["7", "step-done"], cwd=tmp_path)

    assert (code, out) == (2, ""), err
    assert _queued(tmp_path) is None
    assert not (tmp_path / ".tdd" / "events.jsonl").exists()
    assert said in err


def test_6248_a_comment_behind_a_replay_refused_by_a_rate_limit_is_queued_after_it_with_exit_0(
        monkeypatch, run_cli, fake_processes, tmp_path):
    comment = importlib.import_module("veri.comment")
    monkeypatch.setattr(importlib.import_module("veri.github_queue"), "incident", lambda: False)
    monkeypatch.setattr(importlib.import_module("github"), "issue_comments", lambda number: [])
    monkeypatch.setenv("VERI_GH_REFUSAL_RETRIES", "0")
    said = "gh: You have exceeded a secondary rate limit (HTTP 403)\n"

    def refused(line, **kwargs):
        if kwargs.get("stderr") == subprocess.PIPE:
            return 1, "", said
        sys.stderr.write(said)
        return 1, "", ""

    fake_processes.answers({"gh api repos/{owner}/{repo}/issues/7/comments": refused})
    (tmp_path / ".git").mkdir()
    (tmp_path / ".tdd").mkdir()
    (tmp_path / ".tdd" / "issue-7.md").write_text("# Plan for #7\n\n- [x] second step bravo\n")
    _queue_one(tmp_path, "a1")

    code, out, err = run_cli(comment, ["7", "step-done"], cwd=tmp_path)

    assert code == 0, err
    entries = _queued(tmp_path)
    assert [e["key"] for e in entries][0] == "a1" and len(entries) == 2
    assert (entries[1]["kind"], out) == ("step-done", "queued %s\n" % entries[1]["key"])
    assert not (tmp_path / ".tdd" / "github-outage").exists()


@pytest.mark.parametrize("found, write", [
    ([], "gh api repos/{owner}/{repo}/issues -f "),
    ([{"number": 72, "title": "Refactor candidates left by #7"}],
     "gh api -X PATCH repos/{owner}/{repo}/issues/72 "),
], ids=["create", "edit"])
def test_6345_a_comment_behind_a_queued_issue_refused_by_a_secondary_rate_limit_is_queued_after_it_with_exit_0(
        monkeypatch, run_cli, fake_processes, tmp_path, found, write):
    comment = importlib.import_module("veri.comment")
    monkeypatch.setattr(importlib.import_module("veri.github_queue"), "incident", lambda: False)
    monkeypatch.setattr(importlib.import_module("github_issues"), "gh_issue_list", lambda *args: json.dumps(found))
    monkeypatch.setenv("VERI_GH_REFUSAL_RETRIES", "0")
    said = "gh: You have exceeded a secondary rate limit (HTTP 403)\n"

    def refused(line, **kwargs):
        if kwargs.get("stderr") == subprocess.PIPE:
            return 1, "", said
        sys.stderr.write(said)
        return 1, "", ""

    fake_processes.answers({write: refused})
    (tmp_path / ".git").mkdir()
    (tmp_path / ".tdd").mkdir()
    (tmp_path / ".tdd" / "issue-7.md").write_text("# Plan for #7\n\n- [x] second step bravo\n")
    (tmp_path / ".tdd" / "github-queue").write_text(json.dumps(
        {"type": "issue", "title": "Refactor candidates left by #7", "body": "## skills\n- one row\n",
         "labels": ["refactor", "refactor-owed"], "key": "i1"}) + "\n")

    code, out, err = run_cli(comment, ["7", "step-done"], cwd=tmp_path)

    assert code == 0, err
    entries = _queued(tmp_path)
    assert [e["type"] for e in entries] == ["issue", "comment"] and entries[0]["key"] == "i1"
    assert (entries[1]["kind"], out) == ("step-done", "queued %s\n" % entries[1]["key"])
    assert said in err


def test_6248_a_posted_comment_whose_gh_answer_carries_empty_bytes_stderr_exits_0_and_journals_its_url(
        monkeypatch, run_cli, fake_processes, tmp_path):
    comment = importlib.import_module("veri.comment")
    url = "https://github.com/o/r/issues/7#issuecomment-99"

    class BytesInTextMode(bytes):
        def decode(self, *_):
            return self

    fake_processes.answers({"gh api repos/{owner}/{repo}/issues/7/comments": (0, url + "\n", BytesInTextMode())})
    (tmp_path / ".git").mkdir()
    (tmp_path / ".tdd").mkdir()
    (tmp_path / ".tdd" / "issue-7.md").write_text("# Plan for #7\n\n- [x] second step bravo\n")

    code, _, err = run_cli(comment, ["7", "step-done"], cwd=tmp_path)

    assert code == 0, err
    events = [json.loads(line) for line in (tmp_path / ".tdd" / "events.jsonl").read_text().splitlines()]
    assert [(e["event"], e["url"]) for e in events] == [("comment", url)]


def test_6283_bailed_pr_refused_by_a_rate_limit_is_queued_under_the_pull_requests_number(
        monkeypatch, run_cli, tmp_path):
    import types
    comment = importlib.import_module("veri.comment")
    github = importlib.import_module("github")
    _offline_step_done(monkeypatch, tmp_path)

    def rate_limited(number, body):
        raise github.NoAnswer("", "API rate limit exceeded")

    monkeypatch.setattr(github, "gh_api", lambda path, stderr=None: types.SimpleNamespace(
        returncode=0, stdout=json.dumps([{"number": 12}]), stderr=""))
    monkeypatch.setattr(github, "gh_issue_comment", rate_limited)
    (tmp_path / ".git" / "HEAD").write_text("ref: refs/heads/tdd/7-the-branch\n")
    (tmp_path / ".tdd" / "events.jsonl").write_text(
        json.dumps({"event": "bail", "phase": "verify-green", "classification": "process"}) + "\n")
    note = tmp_path / "note.txt"
    note.write_text("the bail question\n")

    code, out, err = run_cli(comment, ["7", "bailed", "--pr", "--note-file", str(note)], cwd=tmp_path)

    assert code == 0, err
    [entry] = _queued(tmp_path)
    assert entry["issue"] == "12"
