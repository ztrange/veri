"""In-process cases for veri/comment.py: a comment queued while GitHub is down (#4803)."""
import importlib
import json
import re

import pytest
from comment_support import _offline_step_done, _queue_one, _queued


@pytest.mark.parametrize("down", ["outage-file", "incident"])
def test_4803_a_post_getting_no_answer_while_github_is_down_is_queued_with_exit_0_and_a_queued_key_line(
        monkeypatch, run_cli, tmp_path, down):
    comment = importlib.import_module("veri.comment")
    _offline_step_done(monkeypatch, tmp_path, incident=down == "incident")
    if down == "outage-file":
        (tmp_path / ".tdd" / "github-outage").write_text("")

    code, out, err = run_cli(comment, ["7", "step-done"], cwd=tmp_path)

    assert code == 0, err
    [entry] = _queued(tmp_path)
    assert (entry["type"], entry["issue"], entry["kind"]) == ("comment", "7", "step-done")
    assert re.fullmatch(r"[0-9a-f]{16}", entry["key"])
    assert out == "queued %s\n" % entry["key"]
    assert "second step bravo" in entry["body"]


def test_4803_a_queued_body_ends_with_the_hidden_key_marker_and_its_only_event_is_comment_queued(
        monkeypatch, run_cli, tmp_path):
    comment = importlib.import_module("veri.comment")
    _offline_step_done(monkeypatch, tmp_path)
    (tmp_path / ".tdd" / "github-outage").write_text("")

    code, out, err = run_cli(comment, ["7", "step-done"], cwd=tmp_path)

    [entry] = _queued(tmp_path)
    assert entry["body"].endswith("<!-- veri-queued %s -->" % entry["key"])
    events = [json.loads(line) for line in (tmp_path / ".tdd" / "events.jsonl").read_text().splitlines()]
    assert [(e["event"], e["kind"], e["key"]) for e in events] == [("comment-queued", "step-done", entry["key"])]


def test_4803_the_queue_is_the_main_working_trees_when_the_post_runs_in_a_linked_worktree(
        monkeypatch, run_cli, tmp_path):
    comment = importlib.import_module("veri.comment")
    _offline_step_done(monkeypatch, tmp_path)
    (tmp_path / ".tdd" / "github-outage").write_text("")
    gitdir = tmp_path / ".git" / "worktrees" / "wt7"
    gitdir.mkdir(parents=True)
    (gitdir / "commondir").write_text("../..\n")
    wt = tmp_path / ".tdd" / "wt" / "7"
    (wt / ".tdd").mkdir(parents=True)
    (wt / ".git").write_text("gitdir: %s\n" % gitdir)
    (wt / ".tdd" / "issue-7.md").write_text("# Plan for #7\n\n- [x] second step bravo\n")

    code, out, err = run_cli(comment, ["7", "step-done"], cwd=wt)

    assert code == 0, err
    assert len(_queued(tmp_path)) == 1
    assert not (wt / ".tdd" / "github-queue").exists()


def test_4803_a_post_getting_no_answer_outside_an_outage_still_exits_2_and_queues_nothing(
        monkeypatch, run_cli, tmp_path):
    comment = importlib.import_module("veri.comment")
    _offline_step_done(monkeypatch, tmp_path, incident=False)

    code, out, err = run_cli(comment, ["7", "step-done"], cwd=tmp_path)

    assert (code, out) == (2, "")
    assert _queued(tmp_path) is None
    assert not (tmp_path / ".tdd" / "events.jsonl").exists()


def test_4803_a_post_behind_a_replay_that_gets_no_answer_is_queued_behind_the_others(monkeypatch, run_cli, tmp_path):
    comment = importlib.import_module("veri.comment")
    github = importlib.import_module("github")
    _offline_step_done(monkeypatch, tmp_path, incident=True)

    def no_answer(number):
        raise github.NoAnswer("")

    monkeypatch.setattr(github, "issue_comments", no_answer)
    _queue_one(tmp_path, "a1")

    code, out, err = run_cli(comment, ["7", "step-done"], cwd=tmp_path)

    assert code == 0, err
    entries = _queued(tmp_path)
    assert [e["key"] for e in entries][0] == "a1" and len(entries) == 2
    assert out == "queued %s\n" % entries[1]["key"]
    assert "a1" in err


def test_4803_a_post_behind_a_replay_that_gets_no_answer_while_github_is_down_is_queued_without_posting(
        monkeypatch, run_cli, tmp_path):
    comment = importlib.import_module("veri.comment")
    github = importlib.import_module("github")
    _offline_step_done(monkeypatch, tmp_path, incident=True)
    posted = []
    monkeypatch.setattr(github, "gh_issue_comment", lambda number, body: posted.append(body) or "https://x/1")

    def no_answer(number):
        raise github.NoAnswer("")

    monkeypatch.setattr(github, "issue_comments", no_answer)
    _queue_one(tmp_path, "a1")

    code, out, err = run_cli(comment, ["7", "step-done"], cwd=tmp_path)

    assert (code, posted) == (0, []), err
    entries = _queued(tmp_path)
    assert [e["key"] for e in entries][0] == "a1" and len(entries) == 2
    assert out == "queued %s\n" % entries[1]["key"]


def test_4803_a_post_behind_a_replay_that_gets_no_answer_while_github_is_up_exits_2_posting_and_queueing_nothing(
        monkeypatch, run_cli, tmp_path):
    comment = importlib.import_module("veri.comment")
    github = importlib.import_module("github")
    _offline_step_done(monkeypatch, tmp_path, incident=False)
    posted = []
    monkeypatch.setattr(github, "gh_issue_comment", lambda number, body: posted.append(body) or "https://x/1")

    def no_answer(number):
        raise github.NoAnswer("")

    monkeypatch.setattr(github, "issue_comments", no_answer)
    _queue_one(tmp_path, "a1")

    code, out, err = run_cli(comment, ["7", "step-done"], cwd=tmp_path)

    assert (code, out, posted) == (2, "", [])
    assert [e["key"] for e in _queued(tmp_path)] == ["a1"]
    assert not (tmp_path / ".tdd" / "events.jsonl").exists()


def test_4803_a_post_behind_an_unreadable_queue_entry_exits_2_posting_and_queueing_nothing(
        monkeypatch, run_cli, tmp_path):
    comment = importlib.import_module("veri.comment")
    github = importlib.import_module("github")
    _offline_step_done(monkeypatch, tmp_path, incident=True)
    posted = []
    monkeypatch.setattr(github, "gh_issue_comment", lambda number, body: posted.append(body) or "https://x/1")
    (tmp_path / ".tdd" / "github-queue").write_text("not json\n")

    code, out, err = run_cli(comment, ["7", "step-done"], cwd=tmp_path)

    assert (code, out, posted) == (2, "", [])
    assert "unreadable entry" in err
    assert (tmp_path / ".tdd" / "github-queue").read_text() == "not json\n"


def test_4803_a_post_in_a_linked_worktree_whose_gitdir_is_unreadable_exits_2_queueing_nothing_without_a_traceback(
        monkeypatch, run_cli, tmp_path):
    comment = importlib.import_module("veri.comment")
    _offline_step_done(monkeypatch, tmp_path, incident=True)
    (tmp_path / ".tdd" / "github-outage").write_text("")
    wt = tmp_path / ".tdd" / "wt" / "7"
    (wt / ".tdd").mkdir(parents=True)
    (wt / ".git").write_text("gitdir: %s\n" % (tmp_path / "gone"))
    (wt / ".tdd" / "issue-7.md").write_text("# Plan for #7\n\n- [x] second step bravo\n")

    code, out, err = run_cli(comment, ["7", "step-done"], cwd=wt)

    assert (code, out) == (2, "")
    assert "Traceback" not in err and "TypeError" not in err
    assert _queued(tmp_path) is None and not (wt / ".tdd" / "github-queue").exists()


def test_queue_returns_the_exit_code_of_the_comment_queued_event_write_when_it_fails(monkeypatch, tmp_path):
    comment = importlib.import_module("veri.comment")
    monkeypatch.setattr(comment.github_queue, "queue_comment", lambda top, comment: "k1")
    written = []
    monkeypatch.setattr(comment.event, "append_at", lambda place, name, fields: written.append((name, fields)) or 2)

    code = comment.queue(str(tmp_path), comment.github_queue.QueuedComment("7", "step-done", "### ✅ Step done\n"))

    assert code == 2
    assert written == [("comment-queued", ["kind=step-done", "key=k1"])]
