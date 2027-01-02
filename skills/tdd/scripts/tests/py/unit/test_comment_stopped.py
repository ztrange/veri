"""In-process cases for veri/comment.py: the `stopped` comment."""
import importlib
import json
import os
import re

from comment_support import _done_setup


def test_stopped_posts_the_heading_metrics_at_line_and_note_from_the_last_stop_event_and_appends_a_comment_event(
        monkeypatch, run_cli, tmp_path):
    comment = importlib.import_module("veri.comment")
    url = "https://github.com/o/r/issues/7#issuecomment-77"
    posted = _done_setup(monkeypatch, tmp_path, [
        {"event": "stop", "mode": "graceful", "at": "step-1"},
        {"event": "stop", "mode": "immediate", "at": "verify-red"}])
    monkeypatch.setattr(importlib.import_module("github"), "gh_issue_comment",
                        lambda number, body: posted.append((str(number), body)) or url)
    block = "### 📊 Metrics\n\n| phase | cost |\n|---|---|\n| red | $0.10 |\n"

    monkeypatch.setattr(importlib.import_module("metrics"), "rendered", lambda issue: (0, block, ""))
    note = tmp_path / "note.txt"
    note.write_text("dropped work zulu\n")

    code, out, err = run_cli(comment, ["7", "stopped", "--note-file", str(note)], cwd=tmp_path)

    assert code == 0
    assert len(posted) == 1
    number, body = posted[0]
    assert number == "7"
    assert body.splitlines()[0] == "### ⏹️ Stopped — immediate"
    assert block in body
    assert "at=verify-red" in body.splitlines()
    assert "dropped work zulu" in body
    events = [json.loads(line) for line in (tmp_path / ".tdd" / "events.jsonl").read_text().splitlines()]
    assert [(e["event"], e.get("kind"), e.get("url")) for e in events[2:]] == [("comment", "stopped", url)]


def test_stopped_5399_exits_2_naming_the_missing_stop_event_and_posts_nothing_even_when_restart_pending_names_a_live_pid(
        monkeypatch, run_cli, tmp_path):
    comment = importlib.import_module("veri.comment")
    posted = []
    monkeypatch.setattr(importlib.import_module("github"), "gh_issue_comment",
                        lambda number, body: posted.append((str(number), body)) or "https://x/1")
    (tmp_path / ".git").mkdir()
    (tmp_path / ".tdd").mkdir()
    journal = json.dumps({"event": "start"}) + "\n"
    (tmp_path / ".tdd" / "events.jsonl").write_text(journal)
    (tmp_path / ".tdd" / "restart-pending").write_text("%d\n" % os.getpid())

    code, out, err = run_cli(comment, ["7", "stopped"], cwd=tmp_path)

    assert code == 2
    assert "no stop event" in err
    assert posted == []
    assert (tmp_path / ".tdd" / "events.jsonl").read_text() == journal


def test_stopped_carries_the_branch_the_worktree_path_and_the_resume_command(monkeypatch, run_cli, tmp_path):
    comment = importlib.import_module("veri.comment")
    posted = _done_setup(monkeypatch, tmp_path, [{"event": "stop", "mode": "graceful", "at": "step-1"}])
    monkeypatch.setattr(importlib.import_module("github"), "gh_issue_comment",
                        lambda number, body: posted.append((str(number), body)) or "https://x/1")
    monkeypatch.setattr(importlib.import_module("metrics"), "rendered", lambda issue: (0, "", ""))
    (tmp_path / ".git" / "HEAD").write_text("ref: refs/heads/tdd/7-the-branch\n")
    note = tmp_path / "note.txt"
    note.write_text("dropped\n")

    code, out, err = run_cli(comment, ["7", "stopped", "--note-file", str(note)], cwd=tmp_path)

    assert code == 0, err
    body = posted[0][1]
    assert "tdd/7-the-branch" in body
    lines = body.splitlines()
    assert "worktree=<repo>" in lines
    assert str(tmp_path) not in body and str(tmp_path.resolve()) not in body
    assert any(line.endswith("/run-conductor.sh 7") for line in lines)


def test_stopped_resume_line_keeps_run_conductor_name_and_no_account_when_scripts_dir_is_outside_home_4661(
        monkeypatch, run_cli, tmp_path):
    comment = importlib.import_module("veri.comment")
    posted = _done_setup(monkeypatch, tmp_path, [{"event": "stop", "mode": "graceful", "at": "step-1"}])
    monkeypatch.setattr(importlib.import_module("github"), "gh_issue_comment",
                        lambda number, body: posted.append((str(number), body)) or "https://x/1")
    monkeypatch.setattr(importlib.import_module("metrics"), "rendered", lambda issue: (0, "", ""))
    monkeypatch.setattr(comment.paths, "resolved_scripts_of", lambda file: "/home/user/veri/skills/tdd/scripts")
    monkeypatch.setenv("HOME", "/root")

    code, out, err = run_cli(comment, ["7", "stopped"], cwd=tmp_path)

    assert code == 0, err
    last = posted[0][1].splitlines()[-1]
    assert last.endswith("/run-conductor.sh 7")
    assert "user" not in last and "/home/user" not in last


def test_stopped_carries_the_failed_render_line_in_place_of_the_metrics_block_and_still_posts_the_rest(
        monkeypatch, run_cli, tmp_path):
    comment = importlib.import_module("veri.comment")
    posted = _done_setup(monkeypatch, tmp_path, [{"event": "stop", "mode": "graceful", "at": "step-1"}])
    monkeypatch.setattr(importlib.import_module("github"), "gh_issue_comment",
                        lambda number, body: posted.append((str(number), body)) or "https://x/1")
    monkeypatch.setattr(importlib.import_module("metrics"), "rendered", lambda issue: (4, "", ""))
    note = tmp_path / "note.txt"
    note.write_text("dropped yankee\n")

    code, out, err = run_cli(comment, ["7", "stopped", "--note-file", str(note)], cwd=tmp_path)

    assert code == 0, err
    assert len(posted) == 1
    body = posted[0][1]
    assert body.splitlines()[0] == "### ⏹️ Stopped — graceful"
    assert "metrics could not be rendered: metrics.sh exited 4" in body.splitlines()
    assert "### 📊 Metrics" not in body
    assert "at=step-1" in body.splitlines()
    assert "dropped yankee" in body


def test_stopped_carries_the_push_rejected_line_when_a_push_rejected_event_precedes_the_stop(
        monkeypatch, run_cli, tmp_path):
    comment = importlib.import_module("veri.comment")
    posted = _done_setup(monkeypatch, tmp_path, [
        {"event": "push-rejected", "remote_sha": "abc1234def"},
        {"event": "stop", "mode": "graceful", "at": "step-1"},
    ])
    monkeypatch.setattr(importlib.import_module("github"), "gh_issue_comment",
                        lambda number, body: posted.append((str(number), body)) or "https://x/1")
    monkeypatch.setattr(importlib.import_module("metrics"), "rendered", lambda issue: (0, "", ""))
    note = tmp_path / "note.txt"
    note.write_text("dropped\n")

    code, out, err = run_cli(comment, ["7", "stopped", "--note-file", str(note)], cwd=tmp_path)

    assert code == 0, err
    assert "push=rejected sha=abc1234def" in posted[0][1].splitlines()


def test_stopped_posts_the_operator_stop_comment_with_the_resume_command_when_restart_pending_names_a_dead_pid(
        monkeypatch, run_cli, tmp_path):
    comment = importlib.import_module("veri.comment")
    posted = _done_setup(monkeypatch, tmp_path, [{"event": "stop", "mode": "graceful", "at": "step-1"}])
    monkeypatch.setattr(importlib.import_module("github"), "gh_issue_comment",
                        lambda number, body: posted.append((str(number), body)) or "https://x/1")
    monkeypatch.setattr(importlib.import_module("metrics"), "rendered", lambda issue: (0, "", ""))
    (tmp_path / ".tdd" / "restart-pending").write_text("2147483646\n")
    note = tmp_path / "note.txt"
    note.write_text("dropped\n")

    code, out, err = run_cli(comment, ["7", "stopped", "--note-file", str(note)], cwd=tmp_path)

    assert code == 0, err
    body = posted[0][1]
    assert body.splitlines()[0] == "### ⏹️ Stopped — graceful"
    assert any(line.endswith("/run-conductor.sh 7") for line in body.splitlines())
    assert "context growth" not in body


def test_stopped_posts_the_operator_stop_comment_with_the_resume_command_when_restart_pending_holds_garbage_or_nothing(
        monkeypatch, run_cli, tmp_path):
    comment = importlib.import_module("veri.comment")
    posted = _done_setup(monkeypatch, tmp_path, [{"event": "stop", "mode": "graceful", "at": "step-1"}])
    monkeypatch.setattr(importlib.import_module("github"), "gh_issue_comment",
                        lambda number, body: posted.append((str(number), body)) or "https://x/1")
    monkeypatch.setattr(importlib.import_module("metrics"), "rendered", lambda issue: (0, "", ""))
    note = tmp_path / "note.txt"
    note.write_text("dropped\n")

    for content in ("not-a-pid\n", ""):
        (tmp_path / ".tdd" / "restart-pending").write_text(content)
        code, out, err = run_cli(comment, ["7", "stopped", "--note-file", str(note)], cwd=tmp_path)
        assert code == 0, err

    assert len(posted) == 2
    for _, body in posted:
        assert body.splitlines()[0] == "### ⏹️ Stopped — graceful"
        assert any(line.endswith("/run-conductor.sh 7") for line in body.splitlines())
        assert "context growth" not in body


def test_every_heading_comment_sh_posts_for_bailed_and_stopped_falls_in_the_metrics_family_of_the_hand_composed_heading_and_the_bailed_one_reads_as_bail(
        monkeypatch, run_cli, tmp_path):
    comment = importlib.import_module("veri.comment")
    metrics = importlib.import_module("metrics")
    dispatch = importlib.import_module("dispatch")
    posted = _done_setup(monkeypatch, tmp_path, [
        {"event": "bail", "phase": "verify-green", "classification": "process"},
        {"event": "stop", "mode": "graceful", "at": "step-1"}])
    monkeypatch.setattr(metrics, "rendered", lambda issue: (0, "", ""))
    (tmp_path / ".git" / "HEAD").write_text("ref: refs/heads/tdd/7-the-branch\n")
    note = tmp_path / "note.txt"
    note.write_text("the bail question zulu\n")
    for argv in (["bailed", "--note-file", str(note)], ["stopped", "--note-file", str(note)]):
        code, _, err = run_cli(comment, ["7", *argv], cwd=tmp_path)
        assert code == 0, err
    events = tmp_path / ".tdd" / "events.jsonl"
    events.write_text(events.read_text() + json.dumps(
        {"event": "bail", "phase": "plan", "classification": "system"}) + "\n")
    assert run_cli(comment, ["7", "bailed", "--note-file", str(note)], cwd=tmp_path)[0] == 0

    headings = [body.splitlines()[0] for _, body in posted]
    hand = [
        "### ⛔ Bailed — verify-green (process failure)",
        "### ⏹️ Stopped — graceful",
        "### ⛔ Bailed — plan (system failure)",
    ]
    families = dict(metrics.COMMENT_FAMILIES)
    for heading, hand_heading, family in zip(headings, hand, ["⛔ Bailed", "⏹️ Stopped", "⛔ Bailed"], strict=True):
        assert re.search(families[family], heading)
        assert re.search(families[family], hand_heading)

    for heading, hand_heading in ((headings[0], hand[0]), (headings[2], hand[2])):
        for text in (heading, hand_heading):
            monkeypatch.setattr(dispatch.github, "gh_rest_list",
                                lambda path, *a, text=text, **kw: json.dumps([{"author_association": "OWNER", "user": {"login": "veri-operator"}, "body": text + "\n\nnote\n"}]),
                                raising=False)
            assert dispatch.exit_line("7") == "bail 7"


def test_a_bare_stopped_posts_the_noted_comment_body_without_the_note(monkeypatch, run_cli, tmp_path):
    comment = importlib.import_module("veri.comment")
    posted = _done_setup(monkeypatch, tmp_path, [{"event": "stop", "mode": "graceful", "at": "step-1"}])
    monkeypatch.setattr(importlib.import_module("github"), "gh_issue_comment",
                        lambda number, body: posted.append((str(number), body)) or "https://x/1")
    monkeypatch.setattr(importlib.import_module("metrics"), "rendered", lambda issue: (0, "", ""))
    note = tmp_path / "note.txt"
    note.write_text("dropped xray\n")

    bare_code, _, bare_err = run_cli(comment, ["7", "stopped"], cwd=tmp_path)
    noted_code, _, noted_err = run_cli(comment, ["7", "stopped", "--note-file", str(note)], cwd=tmp_path)

    assert (bare_code, noted_code) == (0, 0), (bare_err, noted_err)
    assert len(posted) == 2
    bare, noted = posted[0][1], posted[1][1]
    assert bare.splitlines()[0] == "### ⏹️ Stopped — graceful"
    assert noted == bare + "\ndropped xray\n"


def test_stopped_relays_the_renderers_stderr_line_and_posts_the_failed_render_line_or_the_metrics_block(
        monkeypatch, run_cli, tmp_path):
    comment = importlib.import_module("veri.comment")
    posted = _done_setup(monkeypatch, tmp_path, [{"event": "stop", "mode": "graceful", "at": "step-1"}])
    monkeypatch.setattr(importlib.import_module("github"), "gh_issue_comment",
                        lambda number, body: posted.append((str(number), body)) or "https://x/1")
    metrics = importlib.import_module("metrics")

    monkeypatch.setattr(metrics, "rendered", lambda issue: (2, "", "usage: metrics.sh <issue-number> [--json]\n"))
    code, out, err = run_cli(comment, ["7", "stopped"], cwd=tmp_path)
    assert code == 0, err
    assert "usage: metrics.sh <issue-number> [--json]\n" in err
    assert "metrics could not be rendered: metrics.sh exited 2" in posted[-1][1].splitlines()

    monkeypatch.setattr(metrics, "rendered", lambda issue: (0, "### 📊 Metrics\n", ""))
    code, out, err = run_cli(comment, ["7", "stopped"], cwd=tmp_path)
    assert code == 0, err
    assert err == ""
    assert "### 📊 Metrics" in posted[-1][1]
