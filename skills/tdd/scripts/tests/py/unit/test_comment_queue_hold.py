"""In-process cases for veri/comment.py: saved comments landed in threes and the queue hold (#6342)."""
import importlib
import json

import pytest
from comment_support import _offline_step_done, _queue_one, _queued


def test_6342_a_step_done_that_finds_three_saved_comments_lands_them_then_posts_its_own(
        monkeypatch, run_cli, tmp_path):
    comment = importlib.import_module("veri.comment")
    github = importlib.import_module("github")
    _offline_step_done(monkeypatch, tmp_path)
    posted = []
    monkeypatch.setattr(github, "gh_issue_comment", lambda number, body: posted.append(body) or "https://x/1")
    monkeypatch.setattr(github, "issue_comments", lambda number: [])
    keys = ["a1", "b2", "c3"]
    for key in keys:
        _queue_one(tmp_path, key)

    code, out, err = run_cli(comment, ["7", "step-done"], cwd=tmp_path)

    assert (code, out) == (0, ""), err
    assert posted[:-1] == ["earlier\n\n<!-- veri-queued %s -->" % key for key in keys]
    assert posted[-1].startswith("### ✅ Step done\n\nsecond step bravo\n")
    assert _queued(tmp_path) is None


def test_6342_a_step_done_that_finds_five_saved_comments_lands_the_three_oldest_and_queues_its_own_behind_the_rest(
        monkeypatch, run_cli, tmp_path):
    comment = importlib.import_module("veri.comment")
    github = importlib.import_module("github")
    _offline_step_done(monkeypatch, tmp_path)
    posted = []
    monkeypatch.setattr(github, "gh_issue_comment", lambda number, body: posted.append(body) or "https://x/1")
    monkeypatch.setattr(github, "issue_comments", lambda number: [])
    keys = ["a1", "b2", "c3", "d4", "e5"]
    for key in keys:
        _queue_one(tmp_path, key)

    code, out, err = run_cli(comment, ["7", "step-done"], cwd=tmp_path)

    assert code == 0, err
    assert posted == ["earlier\n\n<!-- veri-queued %s -->" % key for key in keys[:3]]
    entries = _queued(tmp_path)
    assert [e["key"] for e in entries[:-1]] == ["d4", "e5"]
    assert (entries[-1]["kind"], out) == ("step-done", "queued %s\n" % entries[-1]["key"])
    assert entries[-1]["body"].startswith("### ✅ Step done\n\nsecond step bravo\n")


def test_6342_a_step_done_sent_as_two_comments_lands_only_the_three_oldest_saved_ones_and_queues_both_behind_the_rest(
        monkeypatch, run_cli, tmp_path):
    comment = importlib.import_module("veri.comment")
    github = importlib.import_module("github")
    _offline_step_done(monkeypatch, tmp_path)
    posted = []
    monkeypatch.setattr(github, "gh_issue_comment", lambda number, body: posted.append(body) or "https://x/1")
    monkeypatch.setattr(github, "issue_comments", lambda number: [])
    keys = ["a1", "b2", "c3", "d4", "e5"]
    for key in keys:
        _queue_one(tmp_path, key)
    filler = "z" * 40_000
    (tmp_path / ".tdd" / "held-comments.jsonl").write_text("".join(
        json.dumps({"kind": kind, "body": f"held {kind} {filler}\n"}) + "\n" for kind in ("green", "red")))

    code, out, err = run_cli(comment, ["7", "step-done"], cwd=tmp_path)

    assert code == 0, err
    assert posted == ["earlier\n\n<!-- veri-queued %s -->" % key for key in keys[:3]]
    entries = _queued(tmp_path)
    assert [e["key"] for e in entries[:-2]] == ["d4", "e5"]
    assert [e["kind"] for e in entries[-2:]] == ["green", "step-done"]
    assert entries[-2]["body"].startswith("held green ")
    assert entries[-1]["body"].startswith("### ✅ Step done\n\nsecond step bravo\n")
    assert out == "".join("queued %s\n" % e["key"] for e in entries[-2:])


@pytest.mark.parametrize("argv, event, heading", [
    (["done"], {"event": "done", "pr": "https://github.com/o/r/pull/9"}, "### ✅ Done"),
    (["bailed", "--note-file", "note.txt"],
     {"event": "bail", "phase": "verify-green", "classification": "process"}, "### ⛔ Bailed"),
    (["stopped"], {"event": "stop", "mode": "graceful", "at": "develop-red"}, "### ⏹️ Stopped"),
], ids=["done", "bailed", "stopped"])
def test_6342_a_comment_that_ends_a_run_lands_all_of_five_saved_comments_then_posts_its_own(
        monkeypatch, run_cli, tmp_path, argv, event, heading):
    comment = importlib.import_module("veri.comment")
    github = importlib.import_module("github")
    _offline_step_done(monkeypatch, tmp_path)
    posted = []
    monkeypatch.setattr(github, "gh_issue_comment", lambda number, body: posted.append(body) or "https://x/1")
    monkeypatch.setattr(github, "issue_comments", lambda number: [])
    monkeypatch.setattr(comment.metrics_module, "rendered", lambda issue: (0, "### 📊 Metrics\n", ""))
    (tmp_path / ".tdd" / "events.jsonl").write_text(json.dumps(event) + "\n")
    (tmp_path / "note.txt").write_text("the bail question zulu\n")
    keys = ["a1", "b2", "c3", "d4", "e5"]
    for key in keys:
        _queue_one(tmp_path, key)

    code, out, err = run_cli(comment, ["7", *argv], cwd=tmp_path)

    assert (code, out) == (0, ""), err
    assert posted[:-1] == ["earlier\n\n<!-- veri-queued %s -->" % key for key in keys]
    assert posted[-1].startswith(heading)
    assert _queued(tmp_path) is None


@pytest.mark.parametrize("saved", [False, True], ids=["comment", "replayed-entry"])
def test_6342_no_answer_that_is_not_a_rate_limit_while_github_is_down_leaves_no_queue_hold(
        monkeypatch, run_cli, tmp_path, saved):
    comment = importlib.import_module("veri.comment")
    github = importlib.import_module("github")
    _offline_step_done(monkeypatch, tmp_path, incident=True)
    refused = []

    def bad_gateway(number, body):
        refused.append(body.split("\n")[0])
        raise github.NoAnswer("", "gh: HTTP 502: Bad Gateway")

    monkeypatch.setattr(github, "gh_issue_comment", bad_gateway)
    monkeypatch.setattr(github, "issue_comments", lambda number: [])
    if saved:
        _queue_one(tmp_path, "a1")

    code, out, err = run_cli(comment, ["7", "step-done"], cwd=tmp_path)

    assert code == 0, err
    assert refused == ["earlier" if saved else "### ✅ Step done"]
    assert len(_queued(tmp_path)) == 1 + saved
    assert not (tmp_path / ".tdd" / "github-queue-hold").exists()


def test_6342_a_comment_refused_by_a_rate_limit_in_a_linked_worktree_holds_the_main_tree_for_2_to_10_minutes(
        monkeypatch, run_cli, tmp_path):
    comment = importlib.import_module("veri.comment")
    github = importlib.import_module("github")
    queue = importlib.import_module("veri.github_queue")
    _offline_step_done(monkeypatch, tmp_path)

    def rate_limited(number, body):
        raise github.NoAnswer("", "gh: You have exceeded a secondary rate limit (HTTP 403)")

    monkeypatch.setattr(github, "gh_issue_comment", rate_limited)
    monkeypatch.setattr(queue, "now", lambda: 1000000.75, raising=False)
    monkeypatch.setattr(queue, "uniform", lambda low, high: low + (high - low) / 4)
    gitdir = tmp_path / ".git" / "worktrees" / "wt7"
    gitdir.mkdir(parents=True)
    (gitdir / "commondir").write_text("../..\n")
    wt = tmp_path / ".tdd" / "wt" / "7"
    (wt / ".tdd").mkdir(parents=True)
    (wt / ".git").write_text("gitdir: %s\n" % gitdir)
    (wt / ".tdd" / "issue-7.md").write_text("# Plan for #7\n\n- [x] second step bravo\n")

    code, out, err = run_cli(comment, ["7", "step-done"], cwd=wt)

    assert code == 0, err
    hold = tmp_path / ".tdd" / "github-queue-hold"
    assert hold.exists()
    assert hold.read_text().strip() in ("1000240", "1000241")
    assert not (wt / ".tdd" / "github-queue-hold").exists()


def test_6342_a_step_done_while_the_queue_hold_is_in_the_future_calls_github_not_at_all_and_queues_behind_the_saved(
        monkeypatch, run_cli, tmp_path):
    comment = importlib.import_module("veri.comment")
    github = importlib.import_module("github")
    queue = importlib.import_module("veri.github_queue")
    _offline_step_done(monkeypatch, tmp_path)
    calls = []
    monkeypatch.setattr(github, "gh_issue_comment",
                        lambda number, body: calls.append("post " + body.split("\n")[0]) or "https://x/1")
    monkeypatch.setattr(github, "issue_comments", lambda number: calls.append("read %s" % number) or [])
    monkeypatch.setattr(queue, "now", lambda: 1000000.0)
    (tmp_path / ".tdd" / "github-queue-hold").write_text("1000300\n")
    _queue_one(tmp_path, "a1")
    gitdir = tmp_path / ".git" / "worktrees" / "wt7"
    gitdir.mkdir(parents=True)
    (gitdir / "commondir").write_text("../..\n")
    wt = tmp_path / ".tdd" / "wt" / "7"
    (wt / ".tdd").mkdir(parents=True)
    (wt / ".git").write_text("gitdir: %s\n" % gitdir)
    (wt / ".tdd" / "issue-7.md").write_text("# Plan for #7\n\n- [x] second step bravo\n")

    code, out, err = run_cli(comment, ["7", "step-done"], cwd=wt)

    assert code == 0, err
    assert calls == []
    entries = _queued(tmp_path)
    assert [e["key"] for e in entries][0] == "a1" and len(entries) == 2
    assert (entries[1]["kind"], out) == ("step-done", "queued %s\n" % entries[1]["key"])
    events = [json.loads(line) for line in (wt / ".tdd" / "events.jsonl").read_text().splitlines()]
    assert [(e["event"], e["kind"], e["key"]) for e in events] == [("comment-queued", "step-done", entries[1]["key"])]


@pytest.mark.parametrize("hold_text", ["999999\n", "soon\n", "", "1000300.5\n", "inf\n", None],
                         ids=["past", "not-a-number", "empty", "fraction", "inf", "directory"])
def test_6342_a_step_done_while_the_queue_hold_is_past_or_unreadable_posts_its_comment(
        monkeypatch, run_cli, tmp_path, hold_text):
    comment = importlib.import_module("veri.comment")
    github = importlib.import_module("github")
    queue = importlib.import_module("veri.github_queue")
    _offline_step_done(monkeypatch, tmp_path)
    posted = []
    monkeypatch.setattr(github, "gh_issue_comment",
                        lambda number, body: posted.append(body.split("\n")[0]) or "https://x/1")
    monkeypatch.setattr(queue, "now", lambda: 1000000.0)
    hold = tmp_path / ".tdd" / "github-queue-hold"
    if hold_text is None:
        hold.mkdir()
    else:
        hold.write_text(hold_text)

    code, out, err = run_cli(comment, ["7", "step-done"], cwd=tmp_path)

    assert (code, out) == (0, ""), err
    assert posted == ["### ✅ Step done"]
    assert _queued(tmp_path) is None


def test_6342_plan_while_the_queue_hold_lasts_calls_github_not_at_all_and_queues_the_test_command(
        monkeypatch, run_cli, tmp_path):
    comment = importlib.import_module("veri.comment")
    github = importlib.import_module("github")
    queue = importlib.import_module("veri.github_queue")
    _offline_step_done(monkeypatch, tmp_path)
    calls = []
    issue_body = "## Problem\n\nbody of the issue\n\nTest command: bin/detected-fast -q\n"
    monkeypatch.setattr(github, "gh_issue_view", lambda number, field: calls.append("view %s" % number) or issue_body)
    monkeypatch.setattr(github, "gh_issue_comment",
                        lambda number, body: calls.append("post %s" % number) or "https://x/1")
    monkeypatch.setattr(queue, "now", lambda: 1000000.0)
    (tmp_path / ".tdd" / "github-queue-hold").write_text("1000300\n")
    (tmp_path / ".tdd" / "issue-7-spec.md").write_text(issue_body)
    (tmp_path / "CLAUDE.md").write_text("# notes\n\nveri: fast tests: `bin/detected-fast -q`\n")

    code, out, err = run_cli(comment, ["7", "plan"], cwd=tmp_path)

    assert code == 0, err
    assert calls == []
    [entry] = _queued(tmp_path)
    assert (entry["kind"], out) == ("plan", "queued %s\n" % entry["key"])
    assert "Test command: bin/detected-fast -q" in entry["body"].split("\n")


def test_6342_bailed_pr_while_the_queue_hold_lasts_calls_github_not_at_all_and_queues_the_branch_as_head(
        monkeypatch, run_cli, tmp_path):
    import types
    comment = importlib.import_module("veri.comment")
    github = importlib.import_module("github")
    queue = importlib.import_module("veri.github_queue")
    _offline_step_done(monkeypatch, tmp_path)
    calls = []

    def gh_api(path, stderr=None):
        calls.append("api " + path)
        return types.SimpleNamespace(returncode=0, stdout=json.dumps([{"number": 12}]), stderr="")

    monkeypatch.setattr(github, "gh_api", gh_api)
    monkeypatch.setattr(github, "gh_issue_comment",
                        lambda number, body: calls.append("post %s" % number) or "https://x/1")
    monkeypatch.setattr(github, "issue_comments", lambda number: calls.append("read %s" % number) or [])
    monkeypatch.setattr(queue, "now", lambda: 1000000.0)
    (tmp_path / ".tdd" / "github-queue-hold").write_text("1000300\n")
    (tmp_path / ".git" / "HEAD").write_text("ref: refs/heads/tdd/7-the-branch\n")
    (tmp_path / ".tdd" / "events.jsonl").write_text(
        json.dumps({"event": "bail", "phase": "verify-green", "classification": "process"}) + "\n")
    note = tmp_path / "note.txt"
    note.write_text("the bail question\n")

    code, out, err = run_cli(comment, ["7", "bailed", "--pr", "--note-file", str(note)], cwd=tmp_path)

    assert code == 0, err
    assert calls == []
    [entry] = _queued(tmp_path)
    assert (entry["kind"], entry.get("head"), out) == ("bailed", "tdd/7-the-branch", "queued %s\n" % entry["key"])
    events = [json.loads(line) for line in (tmp_path / ".tdd" / "events.jsonl").read_text().splitlines()]
    assert [(e["event"], e.get("kind"), e.get("key")) for e in events[1:]] == [
        ("comment-queued", "bailed", entry["key"])]


def test_6342_bailed_pr_on_a_detached_head_while_the_queue_hold_lasts_exits_2_queueing_nothing(
        monkeypatch, run_cli, tmp_path):
    comment = importlib.import_module("veri.comment")
    github = importlib.import_module("github")
    queue = importlib.import_module("veri.github_queue")
    _offline_step_done(monkeypatch, tmp_path)
    calls = []
    monkeypatch.setattr(github, "gh_api", lambda path, stderr=None: calls.append("api " + path))
    monkeypatch.setattr(github, "gh_issue_comment", lambda number, body: calls.append("post %s" % number))
    monkeypatch.setattr(github, "issue_comments", lambda number: calls.append("read %s" % number) or [])
    monkeypatch.setattr(queue, "now", lambda: 1000000.0)
    (tmp_path / ".tdd" / "github-queue-hold").write_text("1000300\n")
    (tmp_path / ".git" / "HEAD").write_text("4486feaa51" * 4 + "\n")
    (tmp_path / ".tdd" / "events.jsonl").write_text(
        json.dumps({"event": "bail", "phase": "verify-green", "classification": "process"}) + "\n")
    note = tmp_path / "note.txt"
    note.write_text("the bail question\n")

    code, out, err = run_cli(comment, ["7", "bailed", "--pr", "--note-file", str(note)], cwd=tmp_path)

    assert code == 2, (out, err)
    assert err.count("\n") == 1 and "branch" in err
    assert (out, calls, _queued(tmp_path)) == ("", [], None)
