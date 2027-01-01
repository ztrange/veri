"""In-process cases for veri/comment.py, the module comment.sh is a shim over."""
import importlib
import json
import os
import re
import subprocess
import sys

import pytest

from conftest import SCRIPTS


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


def test_no_argument_prints_the_usage_line_on_stderr_and_exits_2(run_cli):
    comment = importlib.import_module("veri.comment")

    code, out, err = run_cli(comment, [])

    assert (code, out) == (2, "")
    assert err.count("\n") == 1 and err.endswith("\n")
    assert err.startswith("usage: comment.sh <issue> <kind>")
    assert "--note-file" in err
    shim = (SCRIPTS / "comment.sh").read_text()
    assert shim.startswith("#!/bin/sh\n")
    usage_lines = [line for line in shim.splitlines() if line.startswith("# usage: comment.sh <issue> <kind>")]
    assert len(usage_lines) == 1
    assert "--note-file" in usage_lines[0]
    assert "test-change <file>::<case>..." in err and "test-change <file>::<case>..." in usage_lines[0]


def test_step_done_posts_the_heading_naming_the_last_done_step_and_appends_a_comment_event_with_the_url(
        monkeypatch, run_cli, tmp_path):
    comment = importlib.import_module("veri.comment")
    url = "https://github.com/o/r/issues/7#issuecomment-99"
    posted = []
    monkeypatch.setattr(importlib.import_module("github"), "gh_issue_comment",
                        lambda number, body: posted.append((str(number), body)) or url)
    (tmp_path / ".git").mkdir()
    (tmp_path / ".tdd").mkdir()
    (tmp_path / ".tdd" / "issue-7.md").write_text(
        "# Plan for #7\n\n- [x] first step alpha\n- [x] second step bravo\n- [ ] third step charlie\n")

    code, out, err = run_cli(comment, ["7", "step-done"], cwd=tmp_path)

    assert code == 0
    assert len(posted) == 1
    number, body = posted[0]
    assert number == "7"
    assert body.splitlines()[0] == "### ✅ Step done"
    assert "second step bravo" in body
    events = [json.loads(line) for line in (tmp_path / ".tdd" / "events.jsonl").read_text().splitlines()]
    assert [(e["event"], e["kind"], e["url"]) for e in events] == [("comment", "step-done", url)]


def test_step_done_note_file_text_is_appended_under_the_rendered_comment(monkeypatch, run_cli, tmp_path):
    comment = importlib.import_module("veri.comment")
    posted = []
    monkeypatch.setattr(importlib.import_module("github"), "gh_issue_comment",
                        lambda number, body: posted.append(body) or "https://github.com/o/r/issues/7#issuecomment-1")
    (tmp_path / ".git").mkdir()
    (tmp_path / ".tdd").mkdir()
    (tmp_path / ".tdd" / "issue-7.md").write_text("# Plan for #7\n\n- [x] second step bravo\n")
    note = tmp_path / "note.txt"
    note.write_text("the operator note zulu\n")

    code, out, err = run_cli(comment, ["7", "step-done", "--note-file", str(note)], cwd=tmp_path)

    assert code == 0
    assert len(posted) == 1
    body = posted[0]
    assert body.splitlines()[0] == "### ✅ Step done"
    assert body.rstrip("\n").endswith("the operator note zulu")
    assert body.index("second step bravo") < body.index("the operator note zulu")


def test_an_argument_after_kind_that_is_not_note_file_exits_2_with_usage_posting_and_journaling_nothing(
        monkeypatch, run_cli, tmp_path):
    comment = importlib.import_module("veri.comment")
    posted = []
    monkeypatch.setattr(importlib.import_module("github"), "gh_issue_comment",
                        lambda number, body: posted.append(body) or "https://github.com/o/r/issues/7#issuecomment-1")
    (tmp_path / ".git").mkdir()
    (tmp_path / ".tdd").mkdir()
    (tmp_path / ".tdd" / "issue-7.md").write_text("# Plan for #7\n\n- [x] second step bravo\n")

    code, out, err = run_cli(comment, ["7", "step-done", "--bogus"], cwd=tmp_path)

    assert code == 2
    assert is_usage(err)
    assert posted == []
    assert not (tmp_path / ".tdd" / "events.jsonl").exists()


def test_note_file_without_exactly_one_path_exits_2_with_usage_posting_and_journaling_nothing(
        monkeypatch, run_cli, tmp_path):
    comment = importlib.import_module("veri.comment")
    posted = []
    monkeypatch.setattr(importlib.import_module("github"), "gh_issue_comment",
                        lambda number, body: posted.append(body) or "https://github.com/o/r/issues/7#issuecomment-1")
    (tmp_path / ".git").mkdir()
    (tmp_path / ".tdd").mkdir()
    (tmp_path / ".tdd" / "issue-7.md").write_text("# Plan for #7\n\n- [x] second step bravo\n")
    (tmp_path / "note.txt").write_text("the operator note zulu\n")

    for extra in (["--note-file"], ["--note-file", "note.txt", "extra"]):
        code, out, err = run_cli(comment, ["7", "step-done", *extra], cwd=tmp_path)

        assert code == 2 and is_usage(err), extra
    assert posted == []
    assert not (tmp_path / ".tdd" / "events.jsonl").exists()


def test_four_arguments_whose_third_is_not_note_file_exit_2_with_usage_posting_and_journaling_nothing(
        monkeypatch, run_cli, tmp_path):
    comment = importlib.import_module("veri.comment")
    posted = []
    monkeypatch.setattr(importlib.import_module("github"), "gh_issue_comment",
                        lambda number, body: posted.append(body) or "https://github.com/o/r/issues/7#issuecomment-1")
    (tmp_path / ".git").mkdir()
    (tmp_path / ".tdd").mkdir()
    (tmp_path / ".tdd" / "issue-7.md").write_text("# Plan for #7\n\n- [x] second step bravo\n")
    (tmp_path / "x").write_text("the operator note zulu\n")

    code, out, err = run_cli(comment, ["7", "step-done", "--bogus", "x"], cwd=tmp_path)

    assert (code, out) == (2, "") and is_usage(err)
    assert posted == []
    assert not (tmp_path / ".tdd" / "events.jsonl").exists()


def test_step_done_exits_2_with_one_stderr_line_and_journals_nothing_when_github_gives_no_answer(
        monkeypatch, run_cli, tmp_path):
    comment = importlib.import_module("veri.comment")
    github = importlib.import_module("github")

    def no_answer(number, body):
        raise github.NoAnswer("")

    monkeypatch.setattr(github, "gh_issue_comment", no_answer)
    monkeypatch.setattr(importlib.import_module("veri.github_queue"), "incident", lambda: False)
    (tmp_path / ".git").mkdir()
    (tmp_path / ".tdd").mkdir()
    (tmp_path / ".tdd" / "issue-7.md").write_text("# Plan for #7\n\n- [x] second step bravo\n")

    code, out, err = run_cli(comment, ["7", "step-done"], cwd=tmp_path)

    assert code == 2
    assert out == ""
    assert len(err.splitlines()) == 1
    assert not (tmp_path / ".tdd" / "events.jsonl").exists()


def test_step_done_heading_line_is_byte_for_byte_the_hand_composed_one_and_matches_its_metrics_family(
        monkeypatch, run_cli, tmp_path):
    comment = importlib.import_module("veri.comment")
    metrics = importlib.import_module("metrics")
    posted = []
    monkeypatch.setattr(importlib.import_module("github"), "gh_issue_comment",
                        lambda number, body: posted.append(body) or "https://github.com/o/r/issues/7#issuecomment-1")
    (tmp_path / ".git").mkdir()
    (tmp_path / ".tdd").mkdir()
    (tmp_path / ".tdd" / "issue-7.md").write_text("# Plan for #7\n\n- [x] second step bravo\n")

    code, out, err = run_cli(comment, ["7", "step-done"], cwd=tmp_path)

    assert code == 0
    heading = posted[0].splitlines()[0].encode()
    assert heading == b"### \xe2\x9c\x85 Step done"
    pattern = dict(metrics.COMMENT_FAMILIES)["\u2705 Step done"]
    assert re.search(pattern, heading.decode())


def test_an_issue_with_no_kind_exits_2_with_usage_posting_and_journaling_nothing(monkeypatch, run_cli, tmp_path):
    comment = importlib.import_module("veri.comment")
    posted = []
    monkeypatch.setattr(importlib.import_module("github"), "gh_issue_comment",
                        lambda number, body: posted.append(body) or "https://github.com/o/r/issues/7#issuecomment-1")
    (tmp_path / ".git").mkdir()
    (tmp_path / ".tdd").mkdir()
    (tmp_path / ".tdd" / "issue-7.md").write_text("# Plan for #7\n\n- [x] second step bravo\n")

    code, out, err = run_cli(comment, ["7"], cwd=tmp_path)

    assert (code, out) == (2, "") and is_usage(err)
    assert posted == []
    assert not (tmp_path / ".tdd" / "events.jsonl").exists()


def test_the_comment_event_url_is_the_posted_html_url_with_its_trailing_newline_stripped(
        monkeypatch, run_cli, tmp_path):
    comment = importlib.import_module("veri.comment")
    url = "https://github.com/o/r/issues/7#issuecomment-99"
    monkeypatch.setattr(importlib.import_module("github"), "gh_issue_comment",
                        lambda number, body: url + "\n")
    (tmp_path / ".git").mkdir()
    (tmp_path / ".tdd").mkdir()
    (tmp_path / ".tdd" / "issue-7.md").write_text("# Plan for #7\n\n- [x] second step bravo\n")

    code, out, err = run_cli(comment, ["7", "step-done"], cwd=tmp_path)

    assert code == 0
    events = [json.loads(line) for line in (tmp_path / ".tdd" / "events.jsonl").read_text().splitlines()]
    assert [e["url"] for e in events] == [url]


def test_step_done_note_file_text_follows_the_rendered_comment_after_a_blank_line(monkeypatch, run_cli, tmp_path):
    comment = importlib.import_module("veri.comment")
    posted = []
    monkeypatch.setattr(importlib.import_module("github"), "gh_issue_comment",
                        lambda number, body: posted.append(body) or "https://github.com/o/r/issues/7#issuecomment-1")
    (tmp_path / ".git").mkdir()
    (tmp_path / ".tdd").mkdir()
    (tmp_path / ".tdd" / "issue-7.md").write_text("# Plan for #7\n\n- [x] second step bravo\n")
    note = tmp_path / "note.txt"
    note.write_text("the operator note zulu\n")

    code, out, err = run_cli(comment, ["7", "step-done", "--note-file", str(note)], cwd=tmp_path)

    assert code == 0
    assert "second step bravo\n\nthe operator note zulu" in posted[0]


def test_an_unknown_kind_exits_2_with_usage_posting_and_journaling_nothing(monkeypatch, run_cli, tmp_path):
    comment = importlib.import_module("veri.comment")
    posted = []
    monkeypatch.setattr(importlib.import_module("github"), "gh_issue_comment",
                        lambda number, body: posted.append(body) or "https://github.com/o/r/issues/7#issuecomment-1")
    (tmp_path / ".git").mkdir()
    (tmp_path / ".tdd").mkdir()
    (tmp_path / ".tdd" / "issue-7.md").write_text("# Plan for #7\n\n- [x] second step bravo\n")

    code, out, err = run_cli(comment, ["7", "bogus-kind"], cwd=tmp_path)

    assert (code, out) == (2, "") and is_usage(err)
    assert posted == []
    assert not (tmp_path / ".tdd" / "events.jsonl").exists()


def test_done_posts_the_done_heading_with_the_pr_url_then_the_metrics_file_verbatim_and_appends_a_comment_event(
        monkeypatch, run_cli, tmp_path):
    comment = importlib.import_module("veri.comment")
    url = "https://github.com/o/r/issues/7#issuecomment-5"
    pr = "https://github.com/o/r/pull/12"
    posted = []
    monkeypatch.setattr(importlib.import_module("github"), "gh_issue_comment",
                        lambda number, body: posted.append((str(number), body)) or url)
    (tmp_path / ".git").mkdir()
    (tmp_path / ".tdd").mkdir()
    (tmp_path / ".tdd" / "events.jsonl").write_text(json.dumps({"event": "done", "pr": pr}) + "\n")
    metrics = "### 📊 Metrics\n\n| phase | cost |\n|---|---|\n| red | $0.10 |\n"
    (tmp_path / ".tdd" / "issue-7-metrics.md").write_text(metrics)

    code, out, err = run_cli(comment, ["7", "done"], cwd=tmp_path)

    assert code == 0
    assert posted == [("7", f"### ✅ Done — {pr}\n\n{metrics}")]
    events = [json.loads(line) for line in (tmp_path / ".tdd" / "events.jsonl").read_text().splitlines()]
    assert [(e["event"], e.get("kind"), e.get("url")) for e in events[1:]] == [("comment", "done", url)]


def test_done_posts_the_failed_render_line_with_the_exit_code_metrics_returns_when_the_metrics_file_is_absent(
        monkeypatch, run_cli, tmp_path):
    comment = importlib.import_module("veri.comment")
    url = "https://github.com/o/r/issues/7#issuecomment-6"
    pr = "https://github.com/o/r/pull/12"
    posted = []
    monkeypatch.setattr(importlib.import_module("github"), "gh_issue_comment",
                        lambda number, body: posted.append((str(number), body)) or url)
    monkeypatch.setattr(importlib.import_module("metrics"), "rendered", lambda issue: (3, "", ""))
    (tmp_path / ".git").mkdir()
    (tmp_path / ".tdd").mkdir()
    (tmp_path / ".tdd" / "events.jsonl").write_text(json.dumps({"event": "done", "pr": pr}) + "\n")

    code, out, err = run_cli(comment, ["7", "done"], cwd=tmp_path)

    assert code == 0
    assert len(posted) == 1
    assert posted[0][0] == "7"
    assert posted[0][1].startswith(f"### ✅ Done — {pr}\n\n")
    assert "metrics could not be rendered: metrics.sh exited 3" in posted[0][1]


def test_done_posts_the_failed_render_line_in_place_of_a_metrics_file_whose_first_line_is_not_the_metrics_heading(
        monkeypatch, run_cli, tmp_path):
    comment = importlib.import_module("veri.comment")
    url = "https://github.com/o/r/issues/7#issuecomment-6"
    pr = "https://github.com/o/r/pull/12"
    posted = []
    monkeypatch.setattr(importlib.import_module("github"), "gh_issue_comment",
                        lambda number, body: posted.append((str(number), body)) or url)
    monkeypatch.setattr(importlib.import_module("metrics"), "rendered", lambda issue: (3, "", ""))
    (tmp_path / ".git").mkdir()
    (tmp_path / ".tdd").mkdir()
    (tmp_path / ".tdd" / "events.jsonl").write_text(json.dumps({"event": "done", "pr": pr}) + "\n")
    (tmp_path / ".tdd" / "issue-7-metrics.md").write_text("garbled render\n| a | b |\n")

    code, out, err = run_cli(comment, ["7", "done"], cwd=tmp_path)

    assert code == 0
    assert posted == [("7", f"### ✅ Done — {pr}\n\nmetrics could not be rendered: metrics.sh exited 3")]


def test_done_leaves_the_journal_with_its_one_done_event_plus_the_one_comment_event(monkeypatch, run_cli, tmp_path):
    comment = importlib.import_module("veri.comment")
    url = "https://github.com/o/r/issues/7#issuecomment-8"
    pr = "https://github.com/o/r/pull/12"
    monkeypatch.setattr(importlib.import_module("github"), "gh_issue_comment", lambda number, body: url)
    (tmp_path / ".git").mkdir()
    (tmp_path / ".tdd").mkdir()
    done = json.dumps({"event": "done", "pr": pr})
    (tmp_path / ".tdd" / "events.jsonl").write_text(done + "\n")
    (tmp_path / ".tdd" / "issue-7-metrics.md").write_text("### 📊 Metrics\n\n| phase | cost |\n|---|---|\n")

    code, out, err = run_cli(comment, ["7", "done"], cwd=tmp_path)

    assert code == 0
    events = [json.loads(line) for line in (tmp_path / ".tdd" / "events.jsonl").read_text().splitlines()]
    assert [e["event"] for e in events] == ["done", "comment"]
    assert events[0] == json.loads(done)


def test_done_carries_the_unverified_phases_line_when_skip_verify_is_non_empty_though_the_metrics_block_lacks_it(
        monkeypatch, run_cli, tmp_path):
    comment = importlib.import_module("veri.comment")
    url = "https://github.com/o/r/issues/7#issuecomment-5"
    pr = "https://github.com/o/r/pull/12"
    posted = []
    monkeypatch.setattr(importlib.import_module("github"), "gh_issue_comment",
                        lambda number, body: posted.append((str(number), body)) or url)
    (tmp_path / ".git").mkdir()
    (tmp_path / ".tdd").mkdir()
    (tmp_path / ".tdd" / "events.jsonl").write_text(json.dumps({"event": "done", "pr": pr}) + "\n")
    (tmp_path / ".tdd" / "issue-7-metrics.md").write_text("### 📊 Metrics\n\n| phase | cost |\n|---|---|\n| red | $0.10 |\n")
    (tmp_path / ".tdd" / "issue-7-skip-verify").write_text("refactor\n")

    code, out, err = run_cli(comment, ["7", "done"], cwd=tmp_path)

    assert code == 0
    assert "⚠️ Unverified phases: refactor" in posted[0][1].splitlines()


def test_done_lets_an_unreadable_skip_verify_pin_raise_instead_of_reading_it_as_unpinned(
        monkeypatch, tmp_path):
    comment = importlib.import_module("veri.comment")
    monkeypatch.setattr(importlib.import_module("github"), "gh_issue_comment",
                        lambda number, body: "https://github.com/o/r/issues/7#issuecomment-5")
    (tmp_path / ".git").mkdir()
    (tmp_path / ".tdd" / "issue-7-skip-verify").mkdir(parents=True)
    (tmp_path / ".tdd" / "events.jsonl").write_text(
        json.dumps({"event": "done", "pr": "https://github.com/o/r/pull/12"}) + "\n")
    (tmp_path / ".tdd" / "issue-7-metrics.md").write_text("### 📊 Metrics\n\n| phase | cost |\n|---|---|\n")
    monkeypatch.chdir(tmp_path)

    with pytest.raises(IsADirectoryError):
        comment.main(["7", "done"])


def test_the_posted_done_comment_passes_the_conductors_done_check_and_matches_the_done_metrics_family(
        monkeypatch, run_cli, tmp_path):
    comment = importlib.import_module("veri.comment")
    issue_thread = importlib.import_module("issue_thread")
    metrics = importlib.import_module("metrics")
    pr = "https://github.com/o/r/pull/12"
    posted = []
    monkeypatch.setattr(importlib.import_module("github"), "gh_issue_comment",
                        lambda number, body: posted.append(body) or "https://github.com/o/r/issues/7#issuecomment-5")
    (tmp_path / ".git").mkdir()
    (tmp_path / ".tdd").mkdir()
    (tmp_path / ".tdd" / "events.jsonl").write_text(json.dumps({"event": "done", "pr": pr}) + "\n")
    (tmp_path / ".tdd" / "issue-7-metrics.md").write_text("### 📊 Metrics\n\n| phase | cost |\n|---|---|\n| red | $0.10 |\n")

    code, out, err = run_cli(comment, ["7", "done"], cwd=tmp_path)

    assert code == 0
    thread = [{"author_association": "OWNER", "user": {"login": "veri-operator"}, "body": posted[0],
               "created_at": "2026-11-08T00:00:00Z"}]
    monkeypatch.setattr(issue_thread, "last_resume", lambda issue: 0)
    monkeypatch.setattr(issue_thread.github, "gh_json_page", lambda jq, path: json.dumps(thread))
    assert issue_thread.verdict_posted("7") is True
    pattern = dict(metrics.COMMENT_FAMILIES)["✅ Done"]
    assert re.search(pattern, posted[0])


def test_done_still_posts_the_pr_url_when_the_journal_holds_a_torn_line_before_the_done_event(
        monkeypatch, run_cli, tmp_path):
    comment = importlib.import_module("veri.comment")
    url = "https://github.com/o/r/issues/7#issuecomment-9"
    pr = "https://github.com/o/r/pull/12"
    posted = []
    monkeypatch.setattr(importlib.import_module("github"), "gh_issue_comment",
                        lambda number, body: posted.append((str(number), body)) or url)
    (tmp_path / ".git").mkdir()
    (tmp_path / ".tdd").mkdir()
    (tmp_path / ".tdd" / "events.jsonl").write_text(
        '{"event": "sta\n\n' + json.dumps({"event": "done", "pr": pr}) + "\n")
    metrics = "### 📊 Metrics\n\n| phase | cost |\n|---|---|\n"
    (tmp_path / ".tdd" / "issue-7-metrics.md").write_text(metrics)

    code, out, err = run_cli(comment, ["7", "done"], cwd=tmp_path)

    assert code == 0
    assert posted == [("7", f"### ✅ Done — {pr}\n\n{metrics}")]


def _done_setup(monkeypatch, tmp_path, events):
    posted = []
    monkeypatch.setattr(importlib.import_module("github"), "gh_issue_comment",
                        lambda number, body: posted.append((str(number), body)) or "https://github.com/o/r/issues/7#issuecomment-9")
    (tmp_path / ".git").mkdir()
    (tmp_path / ".tdd").mkdir()
    (tmp_path / ".tdd" / "events.jsonl").write_text("".join(json.dumps(e) + "\n" for e in events))
    return posted


def test_done_carries_the_block_metrics_renders_when_the_committed_file_is_absent_and_the_render_succeeds(
        monkeypatch, run_cli, tmp_path):
    comment = importlib.import_module("veri.comment")
    pr = "https://github.com/o/r/pull/12"
    posted = _done_setup(monkeypatch, tmp_path, [{"event": "done", "pr": pr}])
    block = "### 📊 Metrics\n\n| phase | cost |\n|---|---|\n| red | $0.10 |\n"

    monkeypatch.setattr(importlib.import_module("metrics"), "rendered", lambda issue: (0, block, ""))

    code, out, err = run_cli(comment, ["7", "done"], cwd=tmp_path)

    assert code == 0
    assert posted == [("7", f"### ✅ Done — {pr}\n\n{block}")]
    assert "Metrics" not in out


def test_done_exits_2_with_one_stderr_line_posting_and_journaling_nothing_when_the_journal_has_no_done_event(
        monkeypatch, run_cli, tmp_path):
    comment = importlib.import_module("veri.comment")
    posted = _done_setup(monkeypatch, tmp_path, [{"event": "start"}])
    (tmp_path / ".tdd" / "issue-7-metrics.md").write_text("### 📊 Metrics\n")

    code, out, err = run_cli(comment, ["7", "done"], cwd=tmp_path)

    assert code == 2
    assert len(err.splitlines()) == 1
    assert posted == []
    assert "comment" not in (tmp_path / ".tdd" / "events.jsonl").read_text()


def test_done_5236_exits_2_posting_nothing_when_the_journal_holds_only_a_parked_vish_handback(
        monkeypatch, run_cli, tmp_path):
    comment = importlib.import_module("veri.comment")
    parked = {"event": "vish-handback", "outcome": "parked", "pr": "https://github.com/o/r/pull/12"}
    posted = _done_setup(monkeypatch, tmp_path, [parked])
    (tmp_path / ".tdd" / "issue-7-metrics.md").write_text("### 📊 Metrics\n")

    code, out, err = run_cli(comment, ["7", "done"], cwd=tmp_path)

    assert code == 2
    assert posted == []
    assert "comment" not in (tmp_path / ".tdd" / "events.jsonl").read_text()


def test_done_adds_the_stop_arrived_line_when_a_stop_request_is_pending_and_none_otherwise(
        monkeypatch, run_cli, tmp_path):
    comment = importlib.import_module("veri.comment")
    pr = "https://github.com/o/r/pull/12"
    posted = _done_setup(monkeypatch, tmp_path, [{"event": "done", "pr": pr}])
    (tmp_path / ".tdd" / "issue-7-metrics.md").write_text("### 📊 Metrics\n")

    run_cli(comment, ["7", "done"], cwd=tmp_path)
    (tmp_path / ".tdd" / "stop").write_text("at-leaf\n")
    run_cli(comment, ["7", "done"], cwd=tmp_path)

    assert "stop" not in posted[0][1].lower()
    assert "A stop arrived after the last step, so the run finished rather than pausing." in posted[1][1].splitlines()


def test_red_posts_the_red_heading_with_the_test_failure_and_matched_prediction_and_appends_a_comment_event(
        monkeypatch, run_cli, tmp_path):
    comment = importlib.import_module("veri.comment")
    url = "https://github.com/o/r/issues/7#issuecomment-55"
    posted = []
    monkeypatch.setattr(importlib.import_module("github"), "gh_issue_comment",
                        lambda number, body: posted.append((str(number), body)) or url)
    (tmp_path / ".git").mkdir()
    (tmp_path / ".tdd").mkdir()
    (tmp_path / ".tdd" / "develop-red.out").write_text(
        "I wrote the case.\n"
        "TEST_PATH: tests/py/unit/test_widget.py\n"
        "TARGET_TEST: test_widget_spins_clockwise\n"
        "AGAINST_UNMODIFIED: FAILS\n"
        "FAIL_OUTPUT: assert 'ccw' == 'cw'\n"
        "PREDICTED_FAILURE: assert spin == 'cw' fires with 'ccw'\n"
        "PREDICTION: MATCHED\n")

    code, out, err = run_cli(comment, ["7", "red"], cwd=tmp_path)

    assert code == 0
    body = rendered_text(tmp_path, posted)
    assert body.splitlines()[0] == "### 🔴 Red"
    for carried in ("tests/py/unit/test_widget.py", "test_widget_spins_clockwise",
                    "assert 'ccw' == 'cw'", "assert spin == 'cw' fires with 'ccw'",
                    "prediction matched"):
        assert carried in body, carried
    assert_posted_or_held(tmp_path, "red", url)


def test_red_posts_prediction_diverged_with_the_prediction_note_in_place_of_prediction_matched(
        monkeypatch, run_cli, tmp_path):
    comment = importlib.import_module("veri.comment")
    posted = []
    monkeypatch.setattr(importlib.import_module("github"), "gh_issue_comment",
                        lambda number, body: posted.append(body) or "https://github.com/o/r/issues/7#issuecomment-56")
    (tmp_path / ".git").mkdir()
    (tmp_path / ".tdd").mkdir()
    (tmp_path / ".tdd" / "develop-red.out").write_text(
        "TEST_PATH: tests/py/unit/test_widget.py\n"
        "TARGET_TEST: test_widget_spins_clockwise\n"
        "AGAINST_UNMODIFIED: FAILS\n"
        "FAIL_OUTPUT: KeyError: 'spin'\n"
        "PREDICTED_FAILURE: assert spin == 'cw' fires with 'ccw'\n"
        "PREDICTION: DIVERGED\n"
        "PREDICTION_NOTE: the fixture lacked a spin key so a KeyError fired first\n")

    code, out, err = run_cli(comment, ["7", "red"], cwd=tmp_path)

    assert code == 0
    body = rendered_text(tmp_path, posted)
    assert "prediction diverged" in body.splitlines()
    assert "prediction matched" not in body
    assert "the fixture lacked a spin key so a KeyError fired first" in body
    assert body.index("prediction diverged") < body.index("the fixture lacked a spin key")


def test_red_reads_the_prediction_by_its_first_word_with_trailing_punctuation_stripped(
        monkeypatch, run_cli, tmp_path):
    comment = importlib.import_module("veri.comment")
    posted = []
    monkeypatch.setattr(importlib.import_module("github"), "gh_issue_comment",
                        lambda number, body: posted.append(body) or "https://github.com/o/r/issues/7#issuecomment-57")
    (tmp_path / ".git").mkdir()
    (tmp_path / ".tdd").mkdir()
    for prediction, diverged in (("DIVERGED.", True), ("DIVERGED, wrong key", True), ("MATCHED", False)):
        (tmp_path / ".tdd" / "develop-red.out").write_text(
            "TEST_PATH: tests/py/unit/test_widget.py\n"
            "TARGET_TEST: test_widget_spins_clockwise\n"
            "AGAINST_UNMODIFIED: FAILS\n"
            "FAIL_OUTPUT: KeyError: 'spin'\n"
            "PREDICTED_FAILURE: assert spin == 'cw' fires with 'ccw'\n"
            f"PREDICTION: {prediction}\n"
            "PREDICTION_NOTE: a KeyError fired first\n")

        posted.clear()

        code, out, err = run_cli(comment, ["7", "red"], cwd=tmp_path)

        body = rendered_text(tmp_path, posted)
        assert code == 0, prediction
        if diverged:
            assert "prediction diverged" in body.splitlines(), prediction
            assert "prediction matched" not in body, prediction
            assert "a KeyError fired first" in body, prediction
        else:
            assert "prediction matched" in body.splitlines(), prediction
            assert "prediction diverged" not in body, prediction


def test_red_note_file_text_follows_the_rendered_red_comment_after_a_blank_line(monkeypatch, run_cli, tmp_path):
    comment = importlib.import_module("veri.comment")
    posted = []
    monkeypatch.setattr(importlib.import_module("github"), "gh_issue_comment",
                        lambda number, body: posted.append(body) or "https://github.com/o/r/issues/7#issuecomment-57")
    (tmp_path / ".git").mkdir()
    (tmp_path / ".tdd").mkdir()
    (tmp_path / ".tdd" / "develop-red.out").write_text(
        "TEST_PATH: tests/py/unit/test_widget.py\n"
        "TARGET_TEST: test_widget_spins_clockwise\n"
        "AGAINST_UNMODIFIED: FAILS\n"
        "FAIL_OUTPUT: assert 'ccw' == 'cw'\n"
        "PREDICTED_FAILURE: assert spin == 'cw' fires with 'ccw'\n"
        "PREDICTION: MATCHED\n")
    note = tmp_path / "note.txt"
    note.write_text("the conductor note yankee\n")

    code, out, err = run_cli(comment, ["7", "red", "--note-file", str(note)], cwd=tmp_path)

    assert code == 0
    body = rendered_text(tmp_path, posted)
    assert body.splitlines()[0] == "### 🔴 Red"
    assert "prediction matched\n\nthe conductor note yankee" in body


def test_the_posted_red_and_verify_red_headings_match_the_red_metrics_family_as_hand_composed_ones_do(
        monkeypatch, run_cli, tmp_path):
    comment = importlib.import_module("veri.comment")
    metrics = importlib.import_module("metrics")
    posted = []
    monkeypatch.setattr(importlib.import_module("github"), "gh_issue_comment",
                        lambda number, body: posted.append(body) or "https://github.com/o/r/issues/7#issuecomment-59")
    (tmp_path / ".git").mkdir()
    (tmp_path / ".tdd").mkdir()
    (tmp_path / ".tdd" / "develop-red.out").write_text(
        "TEST_PATH: tests/py/unit/test_widget.py\n"
        "TARGET_TEST: test_widget_spins_clockwise\n"
        "AGAINST_UNMODIFIED: FAILS\n"
        "FAIL_OUTPUT: assert 'ccw' == 'cw'\n"
        "PREDICTED_FAILURE: assert spin == 'cw' fires with 'ccw'\n"
        "PREDICTION: MATCHED\n")
    (tmp_path / ".tdd" / "verdict-red.exit").write_text("0\n")
    (tmp_path / ".tdd" / "verify-red.reason").write_text("the case fails for the criterion\n")

    bodies = []
    assert run_cli(comment, ["7", "red"], cwd=tmp_path)[0] == 0
    bodies.append(rendered_text(tmp_path, posted))
    posted.clear()
    assert run_cli(comment, ["7", "verify-red"], cwd=tmp_path)[0] == 0
    bodies.append(rendered_text(tmp_path, posted))
    posted.clear()

    pattern = dict(metrics.COMMENT_FAMILIES)["🔴 Red"]
    families = [[name for name, rx in metrics.COMMENT_FAMILIES if re.search(rx, body.splitlines()[0])]
                for body in bodies]
    assert families == [["🔴 Red"], ["🔴 Red"]]
    assert [body.splitlines()[0] for body in bodies] == ["### 🔴 Red", "### 🔎 verify-red — PASS"]
    assert pattern


def test_red_exits_2_naming_the_missing_develop_red_report_posting_and_journaling_nothing(
        monkeypatch, run_cli, tmp_path):
    comment = importlib.import_module("veri.comment")
    posted = []
    monkeypatch.setattr(importlib.import_module("github"), "gh_issue_comment",
                        lambda number, body: posted.append((str(number), body)) or "https://example/c/1")
    (tmp_path / ".git").mkdir()
    (tmp_path / ".tdd").mkdir()

    code, out, err = run_cli(comment, ["7", "red"], cwd=tmp_path)

    assert code == 2
    assert out == ""
    assert len(err.splitlines()) == 1
    assert ".tdd/develop-red.out" in err
    assert posted == []
    assert not (tmp_path / ".tdd" / "events.jsonl").exists()


def test_red_exits_2_naming_test_path_when_the_report_has_no_test_path_line_posting_and_journaling_nothing(
        monkeypatch, run_cli, tmp_path):
    comment = importlib.import_module("veri.comment")
    posted = []
    monkeypatch.setattr(importlib.import_module("github"), "gh_issue_comment",
                        lambda number, body: posted.append((str(number), body)) or "https://example/c/1")
    (tmp_path / ".git").mkdir()
    (tmp_path / ".tdd").mkdir()
    (tmp_path / ".tdd" / "develop-red.out").write_text(
        "TARGET_TEST: test_widget_spins_clockwise\n"
        "AGAINST_UNMODIFIED: FAILS\n"
        "FAIL_OUTPUT: assert 'ccw' == 'cw'\n"
        "PREDICTED_FAILURE: assert spin == 'cw' fires with 'ccw'\n"
        "PREDICTION: MATCHED\n")

    code, out, err = run_cli(comment, ["7", "red"], cwd=tmp_path)

    assert code == 2
    assert out == ""
    assert len(err.splitlines()) == 1
    assert "TEST_PATH:" in err
    assert posted == []
    assert not (tmp_path / ".tdd" / "events.jsonl").exists()


def test_red_exits_2_naming_prediction_note_when_diverged_without_a_note_line_posting_and_journaling_nothing(
        monkeypatch, run_cli, tmp_path):
    comment = importlib.import_module("veri.comment")
    posted = []
    monkeypatch.setattr(importlib.import_module("github"), "gh_issue_comment",
                        lambda number, body: posted.append((str(number), body)) or "https://example/c/1")
    (tmp_path / ".git").mkdir()
    (tmp_path / ".tdd").mkdir()
    (tmp_path / ".tdd" / "develop-red.out").write_text(
        "TEST_PATH: tests/py/unit/test_widget.py\n"
        "TARGET_TEST: test_widget_spins_clockwise\n"
        "AGAINST_UNMODIFIED: FAILS\n"
        "FAIL_OUTPUT: KeyError: 'spin'\n"
        "PREDICTED_FAILURE: assert spin == 'cw' fires with 'ccw'\n"
        "PREDICTION: DIVERGED\n")

    code, out, err = run_cli(comment, ["7", "red"], cwd=tmp_path)

    assert code == 2
    assert out == ""
    assert len(err.splitlines()) == 1
    assert "PREDICTION_NOTE:" in err
    assert posted == []
    assert not (tmp_path / ".tdd" / "events.jsonl").exists()


def test_red_exits_2_naming_the_missing_line_when_the_report_lacks_target_test_fail_output_or_predicted_failure(
        monkeypatch, run_cli, tmp_path):
    comment = importlib.import_module("veri.comment")
    posted = []
    monkeypatch.setattr(importlib.import_module("github"), "gh_issue_comment",
                        lambda number, body: posted.append((str(number), body)) or "https://example/c/1")
    (tmp_path / ".git").mkdir()
    (tmp_path / ".tdd").mkdir()
    lines = {
        "TARGET_TEST": "TARGET_TEST: test_widget_spins_clockwise\n",
        "FAIL_OUTPUT": "FAIL_OUTPUT: assert 'ccw' == 'cw'\n",
        "PREDICTED_FAILURE": "PREDICTED_FAILURE: assert spin == 'cw' fires with 'ccw'\n",
    }
    for missing in lines:
        report = "TEST_PATH: tests/py/unit/test_widget.py\n" + "".join(
            text for key, text in lines.items() if key != missing) + "PREDICTION: MATCHED\n"
        (tmp_path / ".tdd" / "develop-red.out").write_text(report)

        code, out, err = run_cli(comment, ["7", "red"], cwd=tmp_path)

        assert code == 2, missing
        assert out == "", missing
        assert len(err.splitlines()) == 1, missing
        assert f"{missing}:" in err, missing
        assert posted == [], missing
        assert not (tmp_path / ".tdd" / "events.jsonl").exists(), missing


def test_the_red_metrics_family_pattern_matches_the_emoji_heading_text_each_red_and_verify_red_comment_posts(
        monkeypatch, run_cli, tmp_path):
    comment = importlib.import_module("veri.comment")
    metrics = importlib.import_module("metrics")
    posted = []
    monkeypatch.setattr(importlib.import_module("github"), "gh_issue_comment",
                        lambda number, body: posted.append(body) or "https://github.com/o/r/issues/7#issuecomment-60")
    (tmp_path / ".git").mkdir()
    (tmp_path / ".tdd").mkdir()
    (tmp_path / ".tdd" / "develop-red.out").write_text(
        "TEST_PATH: tests/py/unit/test_widget.py\n"
        "TARGET_TEST: test_widget_spins_clockwise\n"
        "AGAINST_UNMODIFIED: FAILS\n"
        "FAIL_OUTPUT: assert 'ccw' == 'cw'\n"
        "PREDICTED_FAILURE: assert spin == 'cw' fires with 'ccw'\n"
        "PREDICTION: MATCHED\n")
    (tmp_path / ".tdd" / "verdict-red.exit").write_text("0\n")
    (tmp_path / ".tdd" / "verify-red.reason").write_text("the case fails for the criterion\n")

    bodies = []
    assert run_cli(comment, ["7", "red"], cwd=tmp_path)[0] == 0
    bodies.append(rendered_text(tmp_path, posted))
    posted.clear()
    assert run_cli(comment, ["7", "verify-red"], cwd=tmp_path)[0] == 0
    bodies.append(rendered_text(tmp_path, posted))
    posted.clear()

    pattern = dict(metrics.COMMENT_FAMILIES)["🔴 Red"]
    headings = [body.splitlines()[0] for body in bodies]
    assert headings == ["### 🔴 Red", "### 🔎 verify-red — PASS"]
    matched = [re.search(pattern, heading).group(0) for heading in headings]
    assert matched == ["🔴 Red", "🔎 verify-red"]
    assert all(heading.startswith("### " + text) for heading, text in zip(headings, matched, strict=True))
    assert not re.search(pattern, "### Red")
    assert not re.search(pattern, "### verify-red — PASS")


def test_red_with_an_unknown_flag_or_a_note_file_lacking_its_path_exits_2_with_usage_posting_nothing_unlike_the_valid_call(
        monkeypatch, run_cli, tmp_path):
    comment = importlib.import_module("veri.comment")
    posted = []
    monkeypatch.setattr(importlib.import_module("github"), "gh_issue_comment",
                        lambda number, body: posted.append(body) or "https://github.com/o/r/issues/7#issuecomment-58")
    (tmp_path / ".git").mkdir()
    (tmp_path / ".tdd").mkdir()
    (tmp_path / ".tdd" / "develop-red.out").write_text(
        "TEST_PATH: tests/py/unit/test_widget.py\n"
        "TARGET_TEST: test_widget_spins_clockwise\n"
        "AGAINST_UNMODIFIED: FAILS\n"
        "FAIL_OUTPUT: assert 'ccw' == 'cw'\n"
        "PREDICTED_FAILURE: assert spin == 'cw' fires with 'ccw'\n"
        "PREDICTION: MATCHED\n")
    note = tmp_path / "note.txt"
    note.write_text("the conductor note yankee\n")

    code, out, err = run_cli(comment, ["7", "red", "--note-file", str(note)], cwd=tmp_path)

    assert code == 0
    assert rendered_text(tmp_path, posted).splitlines()[0] == "### 🔴 Red"
    posted.clear()
    events = (tmp_path / ".tdd" / "events.jsonl").read_text()

    for bad in (["--bogus", str(note)], ["--note-file"]):
        code, out, err = run_cli(comment, ["7", "red", *bad], cwd=tmp_path)

        assert code == 2 and is_usage(err), bad
    assert posted == []
    assert (tmp_path / ".tdd" / "events.jsonl").read_text() == events


def test_green_posts_the_green_heading_with_the_implementation_and_suite_output_and_appends_a_comment_event(
        monkeypatch, run_cli, tmp_path):
    comment = importlib.import_module("veri.comment")
    url = "https://github.com/o/r/issues/7#issuecomment-77"
    posted = []
    monkeypatch.setattr(importlib.import_module("github"), "gh_issue_comment",
                        lambda number, body: posted.append((str(number), body)) or url)
    (tmp_path / ".git").mkdir()
    (tmp_path / ".tdd").mkdir()
    (tmp_path / ".tdd" / "develop-green.out").write_text(
        "I made it spin.\n"
        "IMPL_PATH: src/widget.py, src/spin.py\n"
        "SUITE: GREEN 42 passed in 1.3s\n")

    code, out, err = run_cli(comment, ["7", "green"], cwd=tmp_path)

    assert code == 0
    body = rendered_text(tmp_path, posted)
    assert body.splitlines()[0] == "### 🟢 Green"
    for carried in ("src/widget.py, src/spin.py", "GREEN 42 passed in 1.3s"):
        assert carried in body, carried
    assert_posted_or_held(tmp_path, "green", url)


def test_green_exits_2_naming_the_missing_develop_green_report_posting_and_journaling_nothing(
        monkeypatch, run_cli, tmp_path):
    comment = importlib.import_module("veri.comment")
    posted = []
    monkeypatch.setattr(importlib.import_module("github"), "gh_issue_comment",
                        lambda number, body: posted.append((str(number), body)) or "https://example/c/1")
    (tmp_path / ".git").mkdir()
    (tmp_path / ".tdd").mkdir()

    code, out, err = run_cli(comment, ["7", "green"], cwd=tmp_path)

    assert code == 2
    assert out == ""
    assert len(err.splitlines()) == 1
    assert ".tdd/develop-green.out" in err
    assert posted == []
    assert not (tmp_path / ".tdd" / "events.jsonl").exists()


def test_green_exits_2_naming_the_missing_line_when_the_report_lacks_impl_path_or_suite_posting_and_journaling_nothing(
        monkeypatch, run_cli, tmp_path):
    comment = importlib.import_module("veri.comment")
    posted = []
    monkeypatch.setattr(importlib.import_module("github"), "gh_issue_comment",
                        lambda number, body: posted.append((str(number), body)) or "https://example/c/1")
    (tmp_path / ".git").mkdir()
    (tmp_path / ".tdd").mkdir()
    lines = {
        "IMPL_PATH": "IMPL_PATH: src/widget.py\n",
        "SUITE": "SUITE: GREEN 42 passed in 1.3s\n",
    }
    for missing in lines:
        (tmp_path / ".tdd" / "develop-green.out").write_text(
            "I made it spin.\n" + "".join(text for key, text in lines.items() if key != missing))

        code, out, err = run_cli(comment, ["7", "green"], cwd=tmp_path)

        assert code == 2, missing
        assert out == "", missing
        assert len(err.splitlines()) == 1, missing
        assert f"{missing}:" in err, missing
        assert ".tdd/develop-green.out" in err, missing
        assert posted == [], missing
        assert not (tmp_path / ".tdd" / "events.jsonl").exists(), missing


def test_green_note_file_text_follows_the_rendered_green_comment_after_a_blank_line(monkeypatch, run_cli, tmp_path):
    comment = importlib.import_module("veri.comment")
    posted = []
    monkeypatch.setattr(importlib.import_module("github"), "gh_issue_comment",
                        lambda number, body: posted.append(body) or "https://example/c/1")
    (tmp_path / ".git").mkdir()
    (tmp_path / ".tdd").mkdir()
    (tmp_path / ".tdd" / "develop-green.out").write_text(
        "IMPL_PATH: src/widget.py\nSUITE: GREEN 42 passed in 1.3s\n")
    note = tmp_path / "note.txt"
    note.write_text("the conductor note xray\n")

    code, out, err = run_cli(comment, ["7", "green", "--note-file", str(note)], cwd=tmp_path)

    assert code == 0
    body = rendered_text(tmp_path, posted)
    assert body.startswith("### 🟢 Green")
    assert "GREEN 42 passed in 1.3s\n\nthe conductor note xray" in body


def test_refactor_posts_the_refactor_heading_with_each_transform_in_order_and_appends_a_comment_event(
        monkeypatch, run_cli, tmp_path):
    comment = importlib.import_module("veri.comment")
    url = "https://github.com/o/r/issues/7#issuecomment-88"
    posted = []
    monkeypatch.setattr(importlib.import_module("github"), "gh_issue_comment",
                        lambda number, body: posted.append((str(number), body)) or url)
    (tmp_path / ".git").mkdir()
    (tmp_path / ".tdd").mkdir()
    (tmp_path / ".tdd" / "develop-refactor.out").write_text(
        "Tidied up.\n"
        "RESULT: extracted spin_once from Widget.spin\n"
        "RESULT: renamed tmp to angle in spin.py\n")

    code, out, err = run_cli(comment, ["7", "refactor"], cwd=tmp_path)

    assert code == 0
    body = rendered_text(tmp_path, posted)
    assert body.splitlines()[0] == "### 🛠️ Refactor"
    first = "extracted spin_once from Widget.spin"
    second = "renamed tmp to angle in spin.py"
    assert first in body and second in body
    assert body.index(first) < body.index(second)
    assert_posted_or_held(tmp_path, "refactor", url)


def test_refactor_comment_carries_each_transform_value_without_the_result_label(
        monkeypatch, run_cli, tmp_path):
    comment = importlib.import_module("veri.comment")
    posted = []
    monkeypatch.setattr(importlib.import_module("github"), "gh_issue_comment",
                        lambda number, body: posted.append((str(number), body)) or "https://github.com/o/r/issues/7#issuecomment-89")
    (tmp_path / ".git").mkdir()
    (tmp_path / ".tdd").mkdir()
    (tmp_path / ".tdd" / "develop-refactor.out").write_text(
        "Tidied up.\n"
        "RESULT: extracted spin_once from Widget.spin\n"
        "RESULT: renamed tmp to angle in spin.py\n")

    code, out, err = run_cli(comment, ["7", "refactor"], cwd=tmp_path)

    assert code == 0
    body = rendered_text(tmp_path, posted)
    assert "extracted spin_once from Widget.spin" in body
    assert "renamed tmp to angle in spin.py" in body
    assert "RESULT:" not in body


def test_refactor_comment_carries_the_transforms_and_leaves_out_the_leafs_other_lines(
        monkeypatch, run_cli, tmp_path):
    comment = importlib.import_module("veri.comment")
    posted = []
    monkeypatch.setattr(importlib.import_module("github"), "gh_issue_comment",
                        lambda number, body: posted.append((str(number), body)) or "https://github.com/o/r/issues/7#issuecomment-90")
    (tmp_path / ".git").mkdir()
    (tmp_path / ".tdd").mkdir()
    (tmp_path / ".tdd" / "develop-refactor.out").write_text(
        "Tidied up.\n"
        "RESULT: extracted spin_once from Widget.spin\n"
        "All suites green afterwards.\n")

    code, out, err = run_cli(comment, ["7", "refactor"], cwd=tmp_path)

    assert code == 0
    body = rendered_text(tmp_path, posted)
    assert "extracted spin_once from Widget.spin" in body
    assert "Tidied up." not in body
    assert "All suites green afterwards." not in body


def test_refactor_comment_says_no_refactor_warranted_when_the_leaf_reports_nothing_left_to_tidy(
        monkeypatch, run_cli, tmp_path):
    comment = importlib.import_module("veri.comment")
    posted = []
    monkeypatch.setattr(importlib.import_module("github"), "gh_issue_comment",
                        lambda number, body: posted.append((str(number), body)) or "https://github.com/o/r/issues/7#issuecomment-91")
    (tmp_path / ".git").mkdir()
    (tmp_path / ".tdd").mkdir()
    (tmp_path / ".tdd" / "develop-refactor.out").write_text(
        "Looked it over.\n"
        "RESULT: nothing left to tidy\n")

    code, out, err = run_cli(comment, ["7", "refactor"], cwd=tmp_path)

    assert code == 0
    body = rendered_text(tmp_path, posted)
    assert body.splitlines()[0] == "### 🛠️ Refactor"
    assert "no refactor warranted" in body.splitlines()


def test_refactor_comment_flags_each_overfit_flags_line_and_none_of_another_class_or_none(
        monkeypatch, run_cli, tmp_path):
    comment = importlib.import_module("veri.comment")
    posted = []
    monkeypatch.setattr(importlib.import_module("github"), "gh_issue_comment",
                        lambda number, body: posted.append((str(number), body)) or "https://github.com/o/r/issues/7#issuecomment-92")
    (tmp_path / ".git").mkdir()
    (tmp_path / ".tdd").mkdir()
    (tmp_path / ".tdd" / "develop-refactor.out").write_text(
        "RESULT: renamed tmp to angle in spin.py\n"
        "CANDIDATES: none\n"
        "FLAGS: overfit: spin returns 4 for any input; add a case spinning 5\n"
        "FLAGS: overfit: clamp hardcodes 0; add a case clamping -3\n"
        "FLAGS: beyond-spec: spin also logs\n"
        "FLAGS: none\n")

    code, out, err = run_cli(comment, ["7", "refactor"], cwd=tmp_path)

    assert code == 0
    lines = rendered_text(tmp_path, posted).splitlines()
    flagged = [line for line in lines if line.startswith("triangulation flagged: ")]
    assert flagged == [
        "triangulation flagged: overfit: spin returns 4 for any input; add a case spinning 5",
        "triangulation flagged: overfit: clamp hardcodes 0; add a case clamping -3",
    ]


def test_refactor_comment_flags_an_overfit_flags_line_in_the_pipe_report_format(
        monkeypatch, run_cli, tmp_path):
    comment = importlib.import_module("veri.comment")
    posted = []
    monkeypatch.setattr(importlib.import_module("github"), "gh_issue_comment",
                        lambda number, body: posted.append((str(number), body)) or "https://github.com/o/r/issues/7#issuecomment-93")
    (tmp_path / ".git").mkdir()
    (tmp_path / ".tdd").mkdir()
    (tmp_path / ".tdd" / "develop-refactor.out").write_text(
        "RESULT: renamed tmp to angle in spin.py\n"
        "FLAGS: overfit | spin.py:12 | test_spin_returns_four\n")

    code, out, err = run_cli(comment, ["7", "refactor"], cwd=tmp_path)

    assert code == 0
    lines = rendered_text(tmp_path, posted).splitlines()
    assert "triangulation flagged: overfit | spin.py:12 | test_spin_returns_four" in lines


def test_refactor_exits_2_naming_the_missing_develop_refactor_report_posting_and_journaling_nothing(
        monkeypatch, run_cli, tmp_path):
    comment = importlib.import_module("veri.comment")
    posted = []
    monkeypatch.setattr(importlib.import_module("github"), "gh_issue_comment",
                        lambda number, body: posted.append((str(number), body)) or "https://example/c/1")
    (tmp_path / ".git").mkdir()
    (tmp_path / ".tdd").mkdir()

    code, out, err = run_cli(comment, ["7", "refactor"], cwd=tmp_path)

    assert code == 2
    assert out == ""
    assert len(err.splitlines()) == 1
    assert ".tdd/develop-refactor.out" in err
    assert posted == []
    assert not (tmp_path / ".tdd" / "events.jsonl").exists()


def test_refactor_note_file_text_follows_the_rendered_refactor_comment_after_a_blank_line(
        monkeypatch, run_cli, tmp_path):
    comment = importlib.import_module("veri.comment")
    posted = []
    monkeypatch.setattr(importlib.import_module("github"), "gh_issue_comment",
                        lambda number, body: posted.append(body) or "https://example/c/1")
    (tmp_path / ".git").mkdir()
    (tmp_path / ".tdd").mkdir()
    (tmp_path / ".tdd" / "develop-refactor.out").write_text("RESULT: renamed tmp to angle in spin.py\n")
    note = tmp_path / "note.txt"
    note.write_text("the conductor note whiskey\n")

    code, out, err = run_cli(comment, ["7", "refactor", "--note-file", str(note)], cwd=tmp_path)

    assert code == 0
    body = rendered_text(tmp_path, posted)
    assert body.startswith("### 🛠️ Refactor")
    assert "renamed tmp to angle in spin.py\n\nthe conductor note whiskey" in body


def test_verify_revised_posts_the_revised_pass_heading_then_the_reason_and_appends_a_comment_event(
        monkeypatch, run_cli, tmp_path):
    comment = importlib.import_module("veri.comment")
    url = "https://github.com/o/r/issues/7#issuecomment-95"
    posted = []
    monkeypatch.setattr(importlib.import_module("github"), "gh_issue_comment",
                        lambda number, body: posted.append((str(number), body)) or url)
    (tmp_path / ".git").mkdir()
    (tmp_path / ".tdd").mkdir()
    (tmp_path / ".tdd" / "verify-green.reason").write_text("the revised implementation now meets the spec\n")

    code, out, err = run_cli(comment, ["7", "verify-revised", "green"], cwd=tmp_path)

    assert code == 0
    assert len(posted) == 1
    number, body = posted[0]
    assert number == "7"
    assert body.splitlines()[0] == "### 🔎 verify-green (revised) — PASS"
    assert "the revised implementation now meets the spec" in body.splitlines()[1:]
    events = [json.loads(line) for line in (tmp_path / ".tdd" / "events.jsonl").read_text().splitlines()]
    assert [(e["event"], e["kind"], e["url"]) for e in events] == [("comment", "verify-revised", url)]


def test_verify_revised_pin_posts_skipped_switched_off_when_the_pin_verdict_file_reads_skipped_3938(
        monkeypatch, run_cli, tmp_path):
    comment = importlib.import_module("veri.comment")
    posted = []
    monkeypatch.setattr(importlib.import_module("github"), "gh_issue_comment",
                        lambda number, body: posted.append(body) or "https://github.com/o/r/issues/7#issuecomment-99")
    (tmp_path / ".git").mkdir()
    (tmp_path / ".tdd").mkdir()
    (tmp_path / ".tdd" / "verdict-pin.exit").write_text("skipped\n")

    code, out, err = run_cli(comment, ["7", "verify-revised", "pin"], cwd=tmp_path)

    assert code == 0
    assert [body.splitlines()[0] for body in posted] == ["### 🔎 verify-pin (revised) — SKIPPED (switched off)"]


@pytest.mark.parametrize("argv, phase", [(["verify-refactor"], "refactor"), (["verify-revised", "pin"], "pin")])
def test_a_switched_off_skip_posts_no_stale_reason_left_in_the_reason_file_3933(monkeypatch, run_cli, tmp_path, argv, phase):
    comment = importlib.import_module("veri.comment")
    posted = []
    monkeypatch.setattr(importlib.import_module("github"), "gh_issue_comment",
                        lambda number, body: posted.append(body) or "https://github.com/o/r/issues/7#issuecomment-100")
    (tmp_path / ".git").mkdir()
    (tmp_path / ".tdd").mkdir()
    (tmp_path / ".tdd" / f"verdict-{phase}.exit").write_text("skipped\n")
    (tmp_path / ".tdd" / f"verify-{phase}.reason").write_text("a stale reason from another step\n")

    code, out, err = run_cli(comment, ["7", *argv], cwd=tmp_path)

    assert code == 0
    body = rendered_text(tmp_path, posted)
    assert "SKIPPED (switched off)" in body and "a stale reason from another step" not in body


@pytest.mark.parametrize("argv, heading", [
    (["verify-green"], "### 🔎 verify-green — SKIPPED (switched off)"),
    (["verify-revised", "green"], "### 🔎 verify-green (revised) — SKIPPED (switched off)"),
])
def test_a_switched_off_green_posts_skipped_never_pass_and_no_stale_reason_3935(monkeypatch, run_cli, tmp_path, argv, heading):
    comment = importlib.import_module("veri.comment")
    posted = []
    monkeypatch.setattr(importlib.import_module("github"), "gh_issue_comment",
                        lambda number, body: posted.append(body) or "https://github.com/o/r/issues/7#issuecomment-101")
    (tmp_path / ".git").mkdir()
    (tmp_path / ".tdd").mkdir()
    (tmp_path / ".tdd" / "verdict-green.exit").write_text("skipped\n")
    (tmp_path / ".tdd" / "verify-green.reason").write_text("a stale reason from another step\n")

    code, out, err = run_cli(comment, ["7", *argv], cwd=tmp_path)

    body = rendered_text(tmp_path, posted)
    assert (code, body.splitlines()[:1], "stale" in body) == (0, [heading], False)


@pytest.mark.parametrize("argv, heading", [
    (["verify-red"], "### 🔎 verify-red — SKIPPED (switched off)"),
    (["verify-revised", "red"], "### 🔎 verify-red (revised) — SKIPPED (switched off)"),
])
def test_a_switched_off_red_posts_skipped_never_pass_and_no_stale_reason_3936(monkeypatch, run_cli, tmp_path, argv, heading):
    comment = importlib.import_module("veri.comment")
    posted = []
    monkeypatch.setattr(importlib.import_module("github"), "gh_issue_comment",
                        lambda number, body: posted.append(body) or "https://github.com/o/r/issues/7#issuecomment-102")
    (tmp_path / ".git").mkdir()
    (tmp_path / ".tdd").mkdir()
    (tmp_path / ".tdd" / "verdict-red.exit").write_text("skipped\n")
    (tmp_path / ".tdd" / "verify-red.reason").write_text("a stale reason from another step\n")

    code, out, err = run_cli(comment, ["7", *argv], cwd=tmp_path)

    body = rendered_text(tmp_path, posted)
    assert (code, body.splitlines()[:1], "stale" in body) == (0, [heading], False)


def test_verify_refactor_skipped_posts_the_skipped_heading_without_reading_the_verdict_or_reason_and_appends_a_comment_event(
        monkeypatch, run_cli, tmp_path):
    comment = importlib.import_module("veri.comment")
    url = "https://github.com/o/r/issues/7#issuecomment-96"
    posted = []
    monkeypatch.setattr(importlib.import_module("github"), "gh_issue_comment",
                        lambda number, body: posted.append((str(number), body)) or url)
    (tmp_path / ".git").mkdir()
    (tmp_path / ".tdd").mkdir()
    (tmp_path / ".tdd" / "verdict-refactor.exit").write_text("1\n")
    (tmp_path / ".tdd" / "verify-refactor.reason").write_text("a stale reason from an earlier step\n")

    code, out, err = run_cli(comment, ["7", "verify-refactor", "--skipped"], cwd=tmp_path)

    assert code == 0
    body = rendered_text(tmp_path, posted)
    assert body.splitlines()[0] == "### 🔎 verify-refactor — SKIPPED (nothing landed)"
    assert "a stale reason from an earlier step" not in body
    assert_posted_or_held(tmp_path, "verify-refactor", url)


def test_comment_sh_posts_every_heading_of_the_green_refactor_and_revised_kinds_with_exit_0(
        monkeypatch, run_cli, tmp_path):
    comment = importlib.import_module("veri.comment")
    posted = []
    monkeypatch.setattr(importlib.import_module("github"), "gh_issue_comment",
                        lambda number, body: posted.append(body) or "https://github.com/o/r/issues/7#issuecomment-97")
    (tmp_path / ".git").mkdir()
    tdd = tmp_path / ".tdd"
    tdd.mkdir()
    (tdd / "develop-green.out").write_text("IMPL_PATH: src/widget.py\nSUITE: GREEN 42 passed\n")
    (tdd / "develop-refactor.out").write_text("RESULT: extracted spin_once\n")
    (tdd / "verify-green.reason").write_text("fine\n")
    (tdd / "verify-refactor.reason").write_text("fine\n")
    calls = [(["green"], None), (["verify-green"], "0"), (["verify-green"], "1"),
             (["refactor"], None), (["verify-refactor"], "0"), (["verify-refactor"], "1"),
             (["verify-refactor", "--skipped"], None), (["verify-revised", "green"], None)]
    bodies = []
    for argv, verdict in calls:
        posted.clear()
        (tdd / "held-comments.jsonl").unlink(missing_ok=True)
        for phase in ("green", "refactor"):
            (tdd / f"verdict-{phase}.exit").write_text((verdict or "0") + "\n")
        assert run_cli(comment, ["7", *argv], cwd=tmp_path)[0] == 0
        assert posted or verdict != "1", argv
        bodies.append(rendered_text(tmp_path, posted))
    assert bodies == [
        "### 🟢 Green\n\nImplementation: src/widget.py\n\nSuite: GREEN 42 passed\n",
        "### 🔎 verify-green — PASS\n\nfine\n",
        "### 🔎 verify-green — REJECT\n\nfine\n",
        bodies[3],
        "### 🔎 verify-refactor — PASS\n\nfine\n",
        "### 🔎 verify-refactor — REJECT\n\nfine\n",
        "### 🔎 verify-refactor — SKIPPED (nothing landed)",
        "### 🔎 verify-green (revised) — PASS\n\nfine\n",
    ]
    assert bodies[3].startswith("### 🛠️ Refactor\n\n")
    assert "extracted spin_once" in bodies[3]


def test_plan_posts_the_plan_heading_listing_every_ledger_step_and_the_detected_test_command_and_appends_a_comment_event(
        monkeypatch, run_cli, tmp_path):
    comment = importlib.import_module("veri.comment")
    github = importlib.import_module("github")
    url = "https://github.com/o/r/issues/7#issuecomment-42"
    posted = []
    monkeypatch.setattr(github, "gh_issue_comment", lambda number, body: posted.append((str(number), body)) or url)
    monkeypatch.setattr(github, "gh_issue_view", lambda number, field: "## Problem\n\nbody of the issue\n")
    (tmp_path / ".git").mkdir()
    (tmp_path / ".tdd").mkdir()
    (tmp_path / ".tdd" / "issue-7.md").write_text(
        "# Plan for #7\n\n- [x] first step alpha\n- [ ] second step bravo\n- [ ] third step charlie\n")
    (tmp_path / "CLAUDE.md").write_text("# notes\n\nveri: fast tests: `bin/detected-fast -q`\n")

    code, out, err = run_cli(comment, ["7", "plan"], cwd=tmp_path, env={"VERI_TEST_CMD": "bin/from-the-environment"})

    assert code == 0
    assert len(posted) == 1
    number, body = posted[0]
    assert number == "7"
    assert body.splitlines()[0] == "### 🗺️ Plan"
    assert body.index("first step alpha") < body.index("second step bravo") < body.index("third step charlie")
    assert "bin/detected-fast -q" in body
    assert "bin/from-the-environment" not in body
    events = [json.loads(line) for line in (tmp_path / ".tdd" / "events.jsonl").read_text().splitlines()]
    assert [(e["event"], e["kind"], e["url"]) for e in events] == [("comment", "plan", url)]


def test_plan_names_the_test_command_as_plain_text_on_its_own_test_command_line(monkeypatch, run_cli, tmp_path):
    comment = importlib.import_module("veri.comment")
    github = importlib.import_module("github")
    posted = []
    monkeypatch.setattr(github, "gh_issue_comment", lambda number, body: posted.append(body) or "https://x/7#c-1")
    monkeypatch.setattr(github, "gh_issue_view", lambda number, field: "## Problem\n\nbody of the issue\n")
    (tmp_path / ".git").mkdir()
    (tmp_path / ".tdd").mkdir()
    (tmp_path / ".tdd" / "issue-7.md").write_text("# Plan for #7\n\n- [ ] only step\n")
    (tmp_path / "CLAUDE.md").write_text("# notes\n\nveri: fast tests: `bin/detected-fast -q`\n")

    code, out, err = run_cli(comment, ["7", "plan"], cwd=tmp_path)

    assert code == 0, err
    assert [line for line in posted[0].split("\n") if line.startswith("Test command:")] == ["Test command: bin/detected-fast -q"]


def test_plan_with_no_fast_tier_command_found_exits_2_naming_it_on_one_stderr_line_and_posts_nothing(
        monkeypatch, run_cli, tmp_path):
    comment = importlib.import_module("veri.comment")
    github = importlib.import_module("github")
    posted = []
    monkeypatch.setattr(github, "gh_issue_comment", lambda number, body: posted.append(body) or "https://x/7#c-1")
    monkeypatch.setattr(github, "gh_issue_view", lambda number, field: "## Problem\n\nbody of the issue\n")
    (tmp_path / ".git").mkdir()
    (tmp_path / ".tdd").mkdir()
    (tmp_path / ".tdd" / "issue-7.md").write_text("# Plan for #7\n\n- [ ] only step\n")

    code, out, err = run_cli(comment, ["7", "plan"], cwd=tmp_path)

    assert code == 2
    assert err.splitlines() == ["comment.sh: no fast-tier command found"]
    assert posted == []
    assert not (tmp_path / ".tdd" / "events.jsonl").exists()


def test_verify_plan_pass_posts_the_pass_heading_then_the_reason_and_appends_a_comment_event(
        monkeypatch, run_cli, tmp_path):
    comment = importlib.import_module("veri.comment")
    url = "https://github.com/o/r/issues/7#issuecomment-77"
    posted = []
    monkeypatch.setattr(importlib.import_module("github"), "gh_issue_comment",
                        lambda number, body: posted.append((str(number), body)) or url)
    (tmp_path / ".git").mkdir()
    (tmp_path / ".tdd").mkdir()
    (tmp_path / ".tdd" / "verdict-plan.exit").write_text("0\n")
    (tmp_path / ".tdd" / "verify-plan.reason").write_text("every step fits one cycle except step four, which is tight\n")

    code, out, err = run_cli(comment, ["7", "verify-plan"], cwd=tmp_path)

    assert code == 0, err
    assert len(posted) == 1
    number, body = posted[0]
    assert number == "7"
    assert body.splitlines()[0] == "### 🗺️ verify-plan — PASS"
    assert "every step fits one cycle except step four, which is tight" in body.splitlines()[1:]
    events = [json.loads(line) for line in (tmp_path / ".tdd" / "events.jsonl").read_text().splitlines()]
    assert [(e["event"], e["kind"], e["url"]) for e in events] == [("comment", "verify-plan", url)]


def test_verify_plan_reject_posts_the_reject_heading_then_the_reason(monkeypatch, run_cli, tmp_path):
    comment = importlib.import_module("veri.comment")
    url = "https://github.com/o/r/issues/7#issuecomment-78"
    posted = []
    monkeypatch.setattr(importlib.import_module("github"), "gh_issue_comment",
                        lambda number, body: posted.append((str(number), body)) or url)
    (tmp_path / ".git").mkdir()
    (tmp_path / ".tdd").mkdir()
    (tmp_path / ".tdd" / "verdict-plan.exit").write_text("1\n")
    (tmp_path / ".tdd" / "verify-plan.reason").write_text("step three bundles two behaviours\n")

    code, out, err = run_cli(comment, ["7", "verify-plan"], cwd=tmp_path)

    assert code == 0, err
    assert len(posted) == 1
    body = posted[0][1]
    assert body.splitlines()[0] == "### 🗺️ verify-plan — REJECT"
    assert "step three bundles two behaviours" in body.splitlines()[1:]


def test_resuming_posts_the_resuming_heading_naming_the_next_unchecked_step_and_appends_a_comment_event(
        monkeypatch, run_cli, tmp_path):
    comment = importlib.import_module("veri.comment")
    url = "https://github.com/o/r/issues/7#issuecomment-91"
    posted = []
    monkeypatch.setattr(importlib.import_module("github"), "gh_issue_comment",
                        lambda number, body: posted.append((str(number), body)) or url)
    (tmp_path / ".git").mkdir()
    (tmp_path / ".tdd").mkdir()
    (tmp_path / ".tdd" / "issue-7.md").write_text(
        "# Plan for #7\n\n- [x] first step alpha\n- [ ] second step bravo\n- [ ] third step charlie\n")

    code, out, err = run_cli(comment, ["7", "resuming"], cwd=tmp_path)

    assert code == 0, err
    assert len(posted) == 1
    number, body = posted[0]
    assert number == "7"
    assert body.splitlines()[0] == "### ▶️ Resuming"
    assert "second step bravo" in body
    assert "first step alpha" not in body
    assert "third step charlie" not in body
    events = [json.loads(line) for line in (tmp_path / ".tdd" / "events.jsonl").read_text().splitlines()]
    assert [(e["event"], e["kind"], e["url"]) for e in events] == [("comment", "resuming", url)]


def test_resuming_note_file_text_follows_the_rendered_resuming_comment_after_a_blank_line(
        monkeypatch, run_cli, tmp_path):
    comment = importlib.import_module("veri.comment")
    posted = []
    monkeypatch.setattr(importlib.import_module("github"), "gh_issue_comment",
                        lambda number, body: posted.append(body) or "https://github.com/o/r/issues/7#issuecomment-92")
    (tmp_path / ".git").mkdir()
    (tmp_path / ".tdd").mkdir()
    (tmp_path / ".tdd" / "issue-7.md").write_text("# Plan for #7\n\n- [x] first step alpha\n- [ ] second step bravo\n")
    note = tmp_path / "note.txt"
    note.write_text("stray paths discarded: scratch/zulu.txt\n")

    code, out, err = run_cli(comment, ["7", "resuming", "--note-file", str(note)], cwd=tmp_path)

    assert code == 0, err
    assert len(posted) == 1
    assert "second step bravo" in posted[0]
    assert posted[0].rstrip("\n").endswith("\n\nstray paths discarded: scratch/zulu.txt")


def test_resuming_with_no_unchecked_step_posts_the_heading_then_the_note_file_text_and_no_step_line(
        monkeypatch, run_cli, tmp_path):
    comment = importlib.import_module("veri.comment")
    posted = []
    monkeypatch.setattr(importlib.import_module("github"), "gh_issue_comment",
                        lambda number, body: posted.append(body) or "https://github.com/o/r/issues/7#issuecomment-93")
    (tmp_path / ".git").mkdir()
    (tmp_path / ".tdd").mkdir()
    (tmp_path / ".tdd" / "issue-7.md").write_text("# Plan for #7\n\n- [x] first step alpha\n- [x] second step bravo\n")
    note = tmp_path / "note.txt"
    note.write_text("stray paths discarded: scratch/zulu.txt\n")

    code, out, err = run_cli(comment, ["7", "resuming", "--note-file", str(note)], cwd=tmp_path)

    assert code == 0, err
    assert posted == ["### ▶️ Resuming\n\nstray paths discarded: scratch/zulu.txt\n"]


def test_every_heading_comment_sh_posts_for_plan_verify_plan_and_resuming_falls_in_the_metrics_family_of_the_hand_composed_heading(
        monkeypatch, run_cli, tmp_path):
    comment = importlib.import_module("veri.comment")
    metrics = importlib.import_module("metrics")
    github = importlib.import_module("github")
    posted = []
    monkeypatch.setattr(github, "gh_issue_comment",
                        lambda number, body: posted.append(body) or "https://github.com/o/r/issues/7#issuecomment-99")
    monkeypatch.setattr(github, "gh_issue_view", lambda number, field: "## Problem\n\nbody of the issue\n")
    (tmp_path / ".git").mkdir()
    tdd = tmp_path / ".tdd"
    tdd.mkdir()
    (tdd / "issue-7.md").write_text("# Plan for #7\n\n- [x] first step alpha\n- [ ] second step bravo\n")
    (tmp_path / "CLAUDE.md").write_text("# notes\n\nveri: fast tests: `bin/detected-fast -q`\n")
    (tdd / "verify-plan.reason").write_text("fine\n")
    calls = [(["plan"], None), (["verify-plan"], "0"), (["verify-plan"], "1"), (["resuming"], None)]
    for argv, verdict in calls:
        (tdd / "verdict-plan.exit").write_text((verdict or "0") + "\n")
        assert run_cli(comment, ["7", *argv], cwd=tmp_path)[0] == 0

    headings = [body.splitlines()[0] for body in posted]
    hand = [
        "### 🗺️ Plan",
        "### 🗺️ verify-plan — PASS",
        "### 🗺️ verify-plan — REJECT",
        "### ▶️ Resuming",
    ]
    families = dict(metrics.COMMENT_FAMILIES)
    for heading, hand_heading, family in zip(headings, hand, ["🗺️ Plan", "🗺️ verify-plan", "🗺️ verify-plan", "▶️ Resuming"], strict=True):
        assert re.search(families[family], heading)
        assert re.search(families[family], hand_heading)


def test_bailed_posts_the_heading_from_the_last_bail_event_then_the_note_and_appends_a_comment_event(
        monkeypatch, run_cli, tmp_path):
    comment = importlib.import_module("veri.comment")
    url = "https://github.com/o/r/issues/7#issuecomment-55"
    posted = []
    monkeypatch.setattr(importlib.import_module("github"), "gh_issue_comment",
                        lambda number, body: posted.append((str(number), body)) or url)
    (tmp_path / ".git").mkdir()
    (tmp_path / ".tdd").mkdir()
    (tmp_path / ".tdd" / "events.jsonl").write_text(
        json.dumps({"event": "bail", "phase": "plan", "classification": "system"}) + "\n"
        + json.dumps({"event": "bail", "phase": "verify-green", "classification": "process"}) + "\n")
    note = tmp_path / "note.txt"
    note.write_text("the bail question zulu\n")

    code, out, err = run_cli(comment, ["7", "bailed", "--note-file", str(note)], cwd=tmp_path)

    assert code == 0
    assert posted == [("7", "### ⛔ Bailed — verify-green (process failure)\n\nthe bail question zulu\n")]
    events = [json.loads(line) for line in (tmp_path / ".tdd" / "events.jsonl").read_text().splitlines()]
    assert [(e["event"], e.get("kind"), e.get("url")) for e in events[2:]] == [("comment", "bailed", url)]


@pytest.mark.parametrize("cause, reason", [
    ("no-seam", "parse_all() never reaches parse(): see /Users/someone/src/parse.py:12 and /home/someone/x.py"),
    ("uncovered", "no test went red mutating /private/var/folders/ab/cd/T/tmp1/src/route.py or /tmp/x/route.py"),
])
def test_bailed_publishes_a_leafs_reason_with_no_absolute_local_path_4106(monkeypatch, run_cli, tmp_path, cause, reason):
    comment = importlib.import_module("veri.comment")
    posted = []
    monkeypatch.setattr(importlib.import_module("github"), "gh_issue_comment",
                        lambda number, body: posted.append(body) or "https://github.com/o/r/issues/7#issuecomment-56")
    monkeypatch.setenv("HOME", "/Users/someone-else")
    (tmp_path / ".git").mkdir()
    (tmp_path / ".tdd").mkdir()
    (tmp_path / ".tdd" / "events.jsonl").write_text(
        json.dumps({"event": "bail", "cause": cause, "phase": "develop-seam", "classification": "process"}) + "\n")
    note = tmp_path / "note.txt"
    note.write_text(f"Bailed `{cause}`: {reason}\nand {os.path.expanduser('~')}/notes.md\n")

    code, _, _ = run_cli(comment, ["7", "bailed", "--note-file", str(note)], cwd=tmp_path)

    body = posted[0] if posted else ""
    assert (code, [p for p in ("/Users/", "/home/", "/private/", "/var/folders/", "/tmp/") if p in body]) == (0, [])
    assert f"Bailed `{cause}`" in body and "~/notes.md" in body


_LEAKY = "zulu leak: see /Users/someone/x.py and /tmp/y\n"
_LEDGER = "# Plan for #7\n\n- [x] first step alpha\n- [ ] second step bravo\n"
_NOTED = {
    "red": {"develop-red.out": "TEST_PATH: t.py\nTARGET_TEST: test_a\nFAIL_OUTPUT: boom\nPREDICTED_FAILURE: boom\n"},
    "green": {"develop-green.out": "IMPL_PATH: a.py\nSUITE: GREEN 1 passed\n"},
    "refactor": {"develop-refactor.out": "RESULT: nothing left to tidy\n"},
    "resuming": {"issue-7.md": _LEDGER},
    "stopped": {"events.jsonl": json.dumps({"event": "stop", "mode": "graceful", "at": "step-1"}) + "\n"},
    "step-done": {"issue-7.md": _LEDGER},
}


@pytest.mark.parametrize("argv, files", [
    *[([kind, "--note-file"], files) for kind, files in _NOTED.items()],
    *[([f"verify-{phase}"], {f"verdict-{phase}.exit": "0\n", f"verify-{phase}.reason": _LEAKY})
      for phase in ("red", "green", "refactor")],
    (["verify-revised", "green"], {"verify-green.reason": _LEAKY}),
], ids=lambda value: value[0] if isinstance(value, list) else "files")
def test_every_comment_verb_publishes_its_note_or_reason_with_no_absolute_local_path_4270(
        monkeypatch, run_cli, tmp_path, argv, files):
    comment = importlib.import_module("veri.comment")
    posted = []
    monkeypatch.setattr(importlib.import_module("github"), "gh_issue_comment",
                        lambda number, body: posted.append(body) or "https://github.com/o/r/issues/7#issuecomment-60")
    monkeypatch.setattr(importlib.import_module("metrics"), "rendered", lambda issue: (0, "", ""))
    monkeypatch.setenv("HOME", "/Users/someone-else")
    (tmp_path / ".git").mkdir()
    (tmp_path / ".tdd").mkdir()
    for name, text in files.items():
        (tmp_path / ".tdd" / name).write_text(text)
    note = tmp_path / "note.txt"
    note.write_text(_LEAKY)
    if argv[-1] == "--note-file":
        argv = argv + [str(note)]

    code, _, err = run_cli(comment, ["7", *argv], cwd=tmp_path)

    body = rendered_text(tmp_path, posted)
    assert (code, [p for p in ("/Users/someone", "/tmp/y") if p in body]) == (0, []), err
    assert "zulu leak" in body


def test_bailed_exits_2_naming_the_missing_bail_event_and_posts_nothing_when_the_journal_has_none(
        monkeypatch, run_cli, tmp_path):
    comment = importlib.import_module("veri.comment")
    posted = []
    monkeypatch.setattr(importlib.import_module("github"), "gh_issue_comment",
                        lambda number, body: posted.append((str(number), body)) or "https://x/1")
    (tmp_path / ".git").mkdir()
    (tmp_path / ".tdd").mkdir()
    (tmp_path / ".tdd" / "events.jsonl").write_text(json.dumps({"event": "start"}) + "\n")
    note = tmp_path / "note.txt"
    note.write_text("the bail question\n")

    code, out, err = run_cli(comment, ["7", "bailed", "--note-file", str(note)], cwd=tmp_path)

    assert code == 2
    assert "bail" in err
    assert posted == []


def test_bailed_pr_posts_the_bailed_comment_on_the_pr_found_by_the_current_branch_and_appends_a_comment_event(
        monkeypatch, run_cli, tmp_path):
    import types
    comment = importlib.import_module("veri.comment")
    github = importlib.import_module("github")
    url = "https://github.com/o/r/pull/12#issuecomment-77"
    looked_up, posted = [], []

    def gh_api(path, stderr=None):
        looked_up.append(path)
        pulls = [{"number": 12, "html_url": "https://github.com/o/r/pull/12"},
                 {"number": 13, "html_url": "https://github.com/o/r/pull/13"}]
        return types.SimpleNamespace(returncode=0, stdout=json.dumps(pulls), stderr="")

    monkeypatch.setattr(github, "gh_api", gh_api)
    monkeypatch.setattr(github, "gh_issue_comment",
                        lambda number, body: posted.append((str(number), body)) or url)
    (tmp_path / ".git").mkdir()
    (tmp_path / ".git" / "HEAD").write_text("ref: refs/heads/tdd/7-the-branch\n")
    (tmp_path / ".tdd").mkdir()
    (tmp_path / ".tdd" / "events.jsonl").write_text(
        json.dumps({"event": "bail", "phase": "verify-green", "classification": "process"}) + "\n")
    note = tmp_path / "note.txt"
    note.write_text("the bail question zulu\n")

    code, out, err = run_cli(comment, ["7", "bailed", "--pr", "--note-file", str(note)], cwd=tmp_path)

    assert code == 0
    assert looked_up == ["repos/{owner}/{repo}/pulls?head={owner}:tdd/7-the-branch"]
    assert posted == [("12", "### ⛔ Bailed — verify-green (process failure)\n\nthe bail question zulu\n")]
    events = [json.loads(line) for line in (tmp_path / ".tdd" / "events.jsonl").read_text().splitlines()]
    assert [(e["event"], e.get("kind"), e.get("url")) for e in events[1:]] == [("comment", "bailed", url)]


def test_3650_bailed_pr_from_a_linked_worktree_posts_on_the_pr_of_the_worktrees_branch(
        monkeypatch, run_cli, tmp_path):
    import types
    comment = importlib.import_module("veri.comment")
    github = importlib.import_module("github")
    looked_up, posted = [], []

    def gh_api(path, stderr=None):
        looked_up.append(path)
        return types.SimpleNamespace(returncode=0, stdout=json.dumps([{"number": 12}]), stderr="")

    monkeypatch.setattr(github, "gh_api", gh_api)
    monkeypatch.setattr(github, "gh_issue_comment",
                        lambda number, body: posted.append((str(number), body)) or "https://x/1")
    admin = tmp_path / "main" / ".git" / "worktrees" / "wt"
    admin.mkdir(parents=True)
    (admin / "HEAD").write_text("ref: refs/heads/tdd/7-the-branch\n")
    wt = tmp_path / "wt"
    (wt / ".tdd").mkdir(parents=True)
    (wt / ".git").write_text(f"gitdir: {admin}\n")
    (wt / ".tdd" / "events.jsonl").write_text(
        json.dumps({"event": "bail", "phase": "verify-green", "classification": "process"}) + "\n")
    note = tmp_path / "note.txt"
    note.write_text("the bail question\n")

    code, out, err = run_cli(comment, ["7", "bailed", "--pr", "--note-file", str(note)], cwd=wt)

    assert code == 0
    assert looked_up == ["repos/{owner}/{repo}/pulls?head={owner}:tdd/7-the-branch"]
    assert [number for number, _ in posted] == ["12"]


def test_bailed_pr_exits_2_naming_the_branch_and_posts_nothing_when_no_pr_has_it_as_head(
        monkeypatch, run_cli, tmp_path):
    import types
    comment = importlib.import_module("veri.comment")
    github = importlib.import_module("github")
    posted = []
    monkeypatch.setattr(github, "gh_api",
                        lambda path, stderr=None: types.SimpleNamespace(returncode=0, stdout="[]", stderr=""))
    monkeypatch.setattr(github, "gh_issue_comment",
                        lambda number, body: posted.append((str(number), body)) or "https://x/1")
    (tmp_path / ".git").mkdir()
    (tmp_path / ".git" / "HEAD").write_text("ref: refs/heads/tdd/7-the-branch\n")
    (tmp_path / ".tdd").mkdir()
    (tmp_path / ".tdd" / "events.jsonl").write_text(
        json.dumps({"event": "bail", "phase": "verify-green", "classification": "process"}) + "\n")
    note = tmp_path / "note.txt"
    note.write_text("the bail question\n")

    code, out, err = run_cli(comment, ["7", "bailed", "--pr", "--note-file", str(note)], cwd=tmp_path)

    assert code == 2
    assert "tdd/7-the-branch" in err
    assert posted == []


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


def test_the_usage_of_a_bad_call_names_bailed_stopped_and_the_pr_flag(run_cli):
    comment = importlib.import_module("veri.comment")

    code, out, err = run_cli(comment, [])

    assert (code, out) == (2, "")
    assert all(word in err for word in ("bailed", "stopped", "--pr", "--note-file"))


def test_done_bailed_and_stopped_in_a_run_with_no_journal_exit_2_naming_the_missing_event_and_post_nothing(
        monkeypatch, run_cli, tmp_path):
    comment = importlib.import_module("veri.comment")
    posted = []
    monkeypatch.setattr(importlib.import_module("github"), "gh_issue_comment",
                        lambda number, body: posted.append(body) or "https://github.com/o/r/issues/7#issuecomment-9")
    (tmp_path / ".git").mkdir()
    (tmp_path / ".tdd").mkdir()
    note = tmp_path / "note.md"
    note.write_text("n\n")

    answers = [run_cli(comment, argv, cwd=tmp_path)
               for argv in (["7", "done"], ["7", "bailed", "--note-file", str(note)], ["7", "stopped"])]

    assert ([(code, out) for code, out, _ in answers], [err for _, _, err in answers], posted) == (
        [(2, ""), (2, ""), (2, "")],
        ["comment.sh: no done event in .tdd/events.jsonl, so there is no pr-url to post\n",
         "comment.sh: no bail event in .tdd/events.jsonl\n",
         "comment.sh: no stop event in .tdd/events.jsonl\n"],
        [])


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


def test_revise_posts_the_attempt_heading_over_revise_budget_then_the_reason_verbatim_and_a_revise_comment_event_4433(
        monkeypatch, run_cli, tmp_path):
    """PRD 038.9 criterion 1: REVISE.md sub-step 2's `### ♻️ Revise <phase> — attempt <k>/<REVISE_BUDGET>` comment."""
    comment = importlib.import_module("veri.comment")
    url = "https://github.com/o/r/issues/7#issuecomment-96"
    posted = []
    monkeypatch.setattr(importlib.import_module("github"), "gh_issue_comment",
                        lambda number, body: posted.append((str(number), body)) or url)
    monkeypatch.setenv("REVISE_BUDGET", "3")
    (tmp_path / ".git").mkdir()
    (tmp_path / ".tdd").mkdir()
    reason = "VERDICT: REJECT\n  the green edits a frozen test\n\ttab kept\n"
    (tmp_path / ".tdd" / "verify-green.reason").write_text(reason)

    code, out, err = run_cli(comment, ["7", "revise", "green", "2"], cwd=tmp_path)

    assert (code, [number for number, _ in posted]) == (0, ["7"])
    assert posted[0][1] == "### ♻️ Revise green — attempt 2/3\n\n" + reason
    events = [json.loads(line) for line in (tmp_path / ".tdd" / "events.jsonl").read_text().splitlines()]
    assert [(e["event"], e["kind"], e["url"]) for e in events] == [("comment", "revise", url)]


def pin_fixture(monkeypatch, tmp_path, ledger):
    posted = []
    monkeypatch.setattr(importlib.import_module("github"), "gh_issue_comment",
                        lambda number, body: posted.append((str(number), body))
                        or "https://github.com/o/r/issues/7#issuecomment-5")
    (tmp_path / ".git").mkdir()
    (tmp_path / ".tdd").mkdir()
    (tmp_path / ".tdd" / "issue-7.md").write_text(ledger)
    (tmp_path / ".tdd" / "verify-pin.reason").write_text("the criterion already holds on the before-state kilo\n")
    return posted


def test_pin_posts_already_satisfied_naming_the_last_done_step_with_the_verify_pin_reason(
        monkeypatch, run_cli, tmp_path):
    comment = importlib.import_module("veri.comment")
    posted = pin_fixture(monkeypatch, tmp_path, "# Plan for #7\n\n- [x] first step alpha\n- [x] pinned step lima\n"
                         "- [ ] third step charlie\n")
    (tmp_path / ".tdd" / "verdict-pin.exit").write_text("0\n")

    code, out, err = run_cli(comment, ["7", "pin"], cwd=tmp_path)

    assert (code, err) == (0, "")
    assert [(n, b.splitlines()[0]) for n, b in posted] == [("7", "### 📌 Already satisfied — pinned step lima")]
    assert "the criterion already holds on the before-state kilo" in posted[0][1]
    events = [json.loads(line) for line in (tmp_path / ".tdd" / "events.jsonl").read_text().splitlines()]
    assert [(e["event"], e["kind"]) for e in events] == [("comment", "pin")]


def test_pin_with_verify_pin_switched_off_carries_the_skipped_line_where_the_reason_would_be(
        monkeypatch, run_cli, tmp_path):
    comment = importlib.import_module("veri.comment")
    posted = pin_fixture(monkeypatch, tmp_path, "# Plan for #7\n\n- [x] pinned step lima\n")
    (tmp_path / ".tdd" / "verdict-pin.exit").write_text("skipped\n")

    code, out, err = run_cli(comment, ["7", "pin"], cwd=tmp_path)

    assert code == 0
    assert posted[0][1].splitlines()[0] == "### 📌 Already satisfied — pinned step lima"
    assert "verify-pin — SKIPPED (switched off)" in posted[0][1]
    assert "before-state kilo" not in posted[0][1]


def test_pin_says_the_test_passed_before_the_run_too_when_the_record_holds_answer_1_for_the_pinned_step(
        monkeypatch, run_cli, tmp_path):
    comment = importlib.import_module("veri.comment")
    posted = pin_fixture(monkeypatch, tmp_path, "# Plan for #7\n\n- [x] first step alpha\n- [x] pinned step lima\n")
    (tmp_path / ".tdd" / "verdict-pin.exit").write_text("0\n")
    (tmp_path / ".tdd" / "fails-at-base.record").write_text("pinned step lima\ntests/test_oscar.py::test_papa\n1\n")

    code, out, err = run_cli(comment, ["7", "pin"], cwd=tmp_path)

    assert (code, err) == (0, "")
    assert "passed before the run too" in posted[0][1]
    assert "the criterion already holds on the before-state kilo" in posted[0][1]


def test_pin_says_the_check_gave_no_result_when_the_record_holds_answer_2_for_the_pinned_step(
        monkeypatch, run_cli, tmp_path):
    comment = importlib.import_module("veri.comment")
    posted = pin_fixture(monkeypatch, tmp_path, "# Plan for #7\n\n- [x] first step alpha\n- [x] pinned step lima\n")
    (tmp_path / ".tdd" / "verdict-pin.exit").write_text("0\n")
    (tmp_path / ".tdd" / "fails-at-base.record").write_text("pinned step lima\ntests/test_oscar.py::test_papa\n2\n")

    code, out, err = run_cli(comment, ["7", "pin"], cwd=tmp_path)

    assert (code, err) == (0, "")
    assert "gave no result" in posted[0][1]
    assert "the criterion already holds on the before-state kilo" in posted[0][1]


def test_pin_adds_neither_sentence_when_the_record_holds_answer_0_or_answers_for_another_step(
        monkeypatch, run_cli, tmp_path):
    comment = importlib.import_module("veri.comment")
    posted = pin_fixture(monkeypatch, tmp_path, "# Plan for #7\n\n- [x] first step alpha\n- [x] pinned step lima\n")
    (tmp_path / ".tdd" / "verdict-pin.exit").write_text("0\n")

    for step, answer in (("pinned step lima", 0), ("first step alpha", 1), ("first step alpha", 2)):
        (tmp_path / ".tdd" / "fails-at-base.record").write_text(f"{step}\ntests/test_oscar.py::test_papa\n{answer}\n")
        code, out, err = run_cli(comment, ["7", "pin"], cwd=tmp_path)
        assert (code, err) == (0, "")

    assert [body for _, body in posted] == [
        "### 📌 Already satisfied — pinned step lima\n\nthe criterion already holds on the before-state kilo\n"] * 3


def test_pin_puts_the_check_answer_sentence_ahead_of_the_verify_pin_reason(monkeypatch, run_cli, tmp_path):
    comment = importlib.import_module("veri.comment")
    posted = pin_fixture(monkeypatch, tmp_path, "# Plan for #7\n\n- [x] pinned step lima\n")
    (tmp_path / ".tdd" / "verdict-pin.exit").write_text("0\n")

    for answer in (1, 2):
        (tmp_path / ".tdd" / "fails-at-base.record").write_text(f"pinned step lima\ntests/test_oscar.py::test_papa\n{answer}\n")
        code, out, err = run_cli(comment, ["7", "pin"], cwd=tmp_path)
        assert (code, err) == (0, "")

    for (_, body), sentence in zip(posted, ("passed before the run too", "gave no result"), strict=True):
        assert body.index(sentence) < body.index("the criterion already holds on the before-state kilo")


def test_retire_posts_the_retirement_naming_the_last_retired_step_with_the_verify_pin_reason(
        monkeypatch, run_cli, tmp_path):
    comment = importlib.import_module("veri.comment")
    posted = pin_fixture(monkeypatch, tmp_path, "# Plan for #7\n\n- [x] first step alpha\n"
                         "- [x] retired step mike ⟂ retired already holds\n- [x] later step november\n")

    code, out, err = run_cli(comment, ["7", "retire"], cwd=tmp_path)

    assert (code, err) == (0, "")
    assert [(n, b.splitlines()[0]) for n, b in posted] == [
        ("7", "### 🪦 Retired — retired step mike ⟂ retired already holds")]
    assert "the criterion already holds on the before-state kilo" in posted[0][1]
    events = [json.loads(line) for line in (tmp_path / ".tdd" / "events.jsonl").read_text().splitlines()]
    assert [(e["event"], e["kind"]) for e in events] == [("comment", "retire")]


def test_6739_retire_names_the_discarded_test_and_says_it_passed_at_once_and_was_discarded(
        monkeypatch, run_cli, tmp_path):
    comment = importlib.import_module("veri.comment")
    posted = pin_fixture(monkeypatch, tmp_path, "# Plan for #7\n\n- [x] retired step mike ⟂ retired already holds\n")
    (tmp_path / ".tdd" / "issue-7-discarded").write_text(
        "retired step mike\ntests/test_oscar.py::test_papa\n1\n")

    code, out, err = run_cli(comment, ["7", "retire"], cwd=tmp_path)

    assert (code, err) == (0, "")
    body = posted[0][1]
    assert "tests/test_oscar.py::test_papa" in body
    assert "passed at once" in body and "discarded" in body


@pytest.mark.parametrize(("answer", "said"), [
    (1, "was there before the run"),
    (0, "was written by this run"),
    (2, "could not be told"),
])
def test_6739_retire_says_where_the_code_of_the_discarded_test_came_from_by_the_recorded_answer(
        monkeypatch, run_cli, tmp_path, answer, said):
    comment = importlib.import_module("veri.comment")
    posted = pin_fixture(monkeypatch, tmp_path, "# Plan for #7\n\n- [x] retired step mike ⟂ retired already holds\n")
    (tmp_path / ".tdd" / "issue-7-discarded").write_text(
        f"retired step mike\ntests/test_oscar.py::test_papa\n{answer}\n")

    code, out, err = run_cli(comment, ["7", "retire"], cwd=tmp_path)

    assert (code, err) == (0, "")
    origins = ("was there before the run", "was written by this run", "could not be told")
    assert [origin for origin in origins if origin in posted[0][1]] == [said]


def test_6739_retire_names_no_discarded_test_when_the_discard_record_is_another_steps(
        monkeypatch, run_cli, tmp_path):
    comment = importlib.import_module("veri.comment")
    posted = pin_fixture(monkeypatch, tmp_path, "# Plan for #7\n\n- [x] retired step mike ⟂ retired already holds\n"
                         "- [x] holding step november ⟂ retired already holds\n")
    (tmp_path / ".tdd" / "issue-7-discarded").write_text(
        "retired step mike\ntests/test_oscar.py::test_papa\n1\n")

    code, out, err = run_cli(comment, ["7", "retire"], cwd=tmp_path)

    assert (code, err) == (0, "")
    body = posted[0][1]
    assert "tests/test_oscar.py::test_papa" not in body and "discarded" not in body


def test_6739_retire_with_verify_pin_switched_off_carries_the_skipped_line_where_the_reason_would_be(
        monkeypatch, run_cli, tmp_path):
    comment = importlib.import_module("veri.comment")
    posted = pin_fixture(monkeypatch, tmp_path, "# Plan for #7\n\n- [x] retired step mike ⟂ retired already holds\n")
    (tmp_path / ".tdd" / "verdict-pin.exit").write_text("skipped\n")

    code, out, err = run_cli(comment, ["7", "retire"], cwd=tmp_path)

    assert (code, err) == (0, "")
    assert posted[0][1].splitlines()[:3] == [
        "### 🪦 Retired — retired step mike ⟂ retired already holds", "", "verify-pin — SKIPPED (switched off)"]
    assert "before-state kilo" not in posted[0][1]


def test_retire_with_no_retired_step_in_the_ledger_exits_2_posting_and_journaling_nothing(
        monkeypatch, run_cli, tmp_path):
    comment = importlib.import_module("veri.comment")
    posted = pin_fixture(monkeypatch, tmp_path, "# Plan for #7\n\n- [x] first step alpha\n- [ ] second step bravo\n")

    code, out, err = run_cli(comment, ["7", "retire"], cwd=tmp_path)

    assert code == 2
    assert err.count("\n") == 1 and "retired" in err
    assert posted == []
    assert not (tmp_path / ".tdd" / "events.jsonl").exists()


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


def _queue_one(tmp_path, key):
    with open(tmp_path / ".tdd" / "github-queue", "a") as f:
        f.write(json.dumps({"type": "comment", "issue": "7", "kind": "red",
                            "body": "earlier\n\n<!-- veri-queued %s -->" % key, "key": key}) + "\n")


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


def test_step_done_exits_with_the_code_of_the_comment_event_write_when_it_fails(monkeypatch, run_cli, tmp_path):
    comment = importlib.import_module("veri.comment")
    monkeypatch.setattr(importlib.import_module("github"), "gh_issue_comment",
                        lambda number, body: "https://github.com/o/r/issues/7#issuecomment-1")
    written = []
    monkeypatch.setattr(comment.event, "append_at", lambda place, name, fields: written.append((name, fields)) or 2)
    (tmp_path / ".git").mkdir()
    (tmp_path / ".tdd").mkdir()
    (tmp_path / ".tdd" / "issue-7.md").write_text("# Plan for #7\n\n- [x] second step bravo\n")

    code, out, err = run_cli(comment, ["7", "step-done"], cwd=tmp_path)

    assert code == 2
    assert written == [("comment", ["kind=step-done", "url=https://github.com/o/r/issues/7#issuecomment-1"])]


def test_queue_returns_the_exit_code_of_the_comment_queued_event_write_when_it_fails(monkeypatch, tmp_path):
    comment = importlib.import_module("veri.comment")
    monkeypatch.setattr(comment.github_queue, "queue_comment", lambda top, comment: "k1")
    written = []
    monkeypatch.setattr(comment.event, "append_at", lambda place, name, fields: written.append((name, fields)) or 2)

    code = comment.queue(str(tmp_path), comment.github_queue.QueuedComment("7", "step-done", "### ✅ Step done\n"))

    assert code == 2
    assert written == [("comment-queued", ["kind=step-done", "key=k1"])]


def test_done_5236_posts_the_done_heading_with_the_pr_url_when_the_journal_holds_only_a_pr_ready_vish_handback(
        monkeypatch, run_cli, tmp_path):
    comment = importlib.import_module("veri.comment")
    pr = "https://github.com/o/r/pull/12"
    handback = {"event": "vish-handback", "outcome": "pr-ready", "pr": pr}
    posted = _done_setup(monkeypatch, tmp_path, [{"event": "bail", "phase": "red"}, handback])
    (tmp_path / ".tdd" / "issue-7-metrics.md").write_text("### 📊 Metrics\n")

    code, out, err = run_cli(comment, ["7", "done"], cwd=tmp_path)

    assert code == 0
    assert [body.splitlines()[0] for _, body in posted] == [f"### ✅ Done — {pr}"]


PR_A = "https://github.com/o/r/pull/12"
PR_B = "https://github.com/o/r/pull/13"
HAND_BACK = {"event": "vish-handback", "outcome": "pr-ready", "pr": PR_A}
BAIL = {"event": "bail", "phase": "red"}


def _done_with(monkeypatch, run_cli, tmp_path, events):
    comment = importlib.import_module("veri.comment")
    posted = _done_setup(monkeypatch, tmp_path, events)
    (tmp_path / ".tdd" / "issue-7-metrics.md").write_text("### 📊 Metrics\n")
    code, out, err = run_cli(comment, ["7", "done"], cwd=tmp_path)
    return code, err, posted


@pytest.mark.parametrize("later", [
    {"event": "bail", "phase": "red"},
    {"event": "vish-handback", "outcome": "parked"},
    {"event": "vish-handback", "outcome": "released"},
    {"event": "resume"},
    {"event": "step-added"},
], ids=["bail", "parked", "released", "resume", "step-added"])
def test_done_5236_exits_2_posting_nothing_when_a_later_event_superseded_the_pr_ready_vish_handback(
        monkeypatch, run_cli, tmp_path, later):
    code, err, posted = _done_with(monkeypatch, run_cli, tmp_path, [BAIL, HAND_BACK, later])

    assert (code, posted) == (2, [])


def test_done_5236_ignores_a_pr_ready_outcome_on_an_event_that_is_not_a_vish_handback(
        monkeypatch, run_cli, tmp_path):
    code, err, posted = _done_with(monkeypatch, run_cli, tmp_path,
                                   [{"event": "bail", "outcome": "pr-ready", "pr": PR_A}])

    assert (code, posted) == (2, [])


def test_done_5236_posts_the_url_of_the_last_of_two_pr_ready_vish_handbacks(monkeypatch, run_cli, tmp_path):
    code, err, posted = _done_with(monkeypatch, run_cli, tmp_path, [BAIL, HAND_BACK, dict(HAND_BACK, pr=PR_B)])

    assert code == 0
    assert [body.splitlines()[0] for _, body in posted] == [f"### ✅ Done — {PR_B}"]


def test_done_5236_exits_2_naming_the_missing_pr_key_when_the_pr_ready_vish_handback_has_none(
        monkeypatch, run_cli, tmp_path):
    code, err, posted = _done_with(monkeypatch, run_cli, tmp_path,
                                   [BAIL, {"event": "vish-handback", "outcome": "pr-ready"}])

    assert (code, posted) == (2, [])
    assert err.splitlines() == ["comment.sh: the vish-handback event has no pr key, so there is no pr-url to post"]


@pytest.mark.parametrize("before", [
    [{"event": "stop", "mode": "now"}],
    [{"event": "preflight-refused", "check": "baseline"}],
    [],
], ids=["stop", "preflight-refused", "no-prior-end"])
def test_done_5236_exits_2_posting_nothing_when_the_pr_ready_vish_handback_follows_an_end_that_is_not_a_bail(
        monkeypatch, run_cli, tmp_path, before):
    code, err, posted = _done_with(monkeypatch, run_cli, tmp_path, [*before, HAND_BACK])

    assert (code, posted) == (2, [])
    assert "bail" in err


def test_done_5236_posts_the_done_events_url_when_a_standing_pr_ready_vish_handback_names_another(
        monkeypatch, run_cli, tmp_path):
    code, err, posted = _done_with(monkeypatch, run_cli, tmp_path,
                                   [{"event": "done", "pr": PR_B}, BAIL, HAND_BACK])

    assert code == 0
    assert [body.splitlines()[0] for _, body in posted] == [f"### ✅ Done — {PR_B}"]


def test_done_5404_posts_the_pr_ready_vish_handback_of_a_run_that_added_a_step_after_its_bail_and_reads_stale(
        monkeypatch, run_cli, tmp_path):
    added = {"event": "step-added", "anchor": "first step", "added": "1"}

    code, err, posted = _done_with(monkeypatch, run_cli, tmp_path, [BAIL, added, HAND_BACK])

    assert code == 0
    assert [body.splitlines()[0] for _, body in posted] == [f"### ✅ Done — {PR_A}"]


@pytest.mark.parametrize("end", [{"event": "stop", "mode": "pause"}, {"event": "preflight-refused"}],
                         ids=["stopped", "refused"])
def test_done_5404_still_exits_2_posting_nothing_when_the_run_before_the_pr_ready_vish_handback_was_stopped_or_refused(
        monkeypatch, run_cli, tmp_path, end):
    code, err, posted = _done_with(monkeypatch, run_cli, tmp_path, [end, HAND_BACK])

    assert (code, posted) == (2, [])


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
    monkeypatch.setattr(importlib.import_module("github"), "gh_issue_list", lambda *args: json.dumps(found))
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


@pytest.mark.parametrize("argv, own", [
    (["step-done"], "### ✅ Step done\n\nsecond step bravo\n"),
    (["verify-red"], "### 🔎 verify-red — REJECT\n\nthe reject reason zulu\n"),
    (["bailed", "--note-file", "note.txt"], "### ⛔ Bailed — verify-green (process failure)\n\nthe bail question zulu\n"),
], ids=["step-done", "verify-red-reject", "bailed"])
def test_6257_a_posted_comment_begins_with_its_own_text_followed_by_every_held_body_in_held_order(
        monkeypatch, run_cli, tmp_path, argv, own):
    comment = importlib.import_module("veri.comment")
    posted = []
    monkeypatch.setattr(importlib.import_module("github"), "gh_issue_comment",
                        lambda number, body: posted.append(body) or "https://github.com/o/r/issues/7#issuecomment-1")
    (tmp_path / ".git").mkdir()
    (tmp_path / ".tdd").mkdir()
    (tmp_path / ".tdd" / "issue-7.md").write_text("# Plan for #7\n\n- [x] second step bravo\n")
    (tmp_path / ".tdd" / "verdict-red.exit").write_text("1\n")
    (tmp_path / ".tdd" / "verify-red.reason").write_text("the reject reason zulu\n")
    (tmp_path / ".tdd" / "events.jsonl").write_text(
        json.dumps({"event": "bail", "phase": "verify-green", "classification": "process"}) + "\n")
    (tmp_path / "note.txt").write_text("the bail question zulu\n")
    held = ["### 🟢 Green\n\nheld first yankee\n", "### 🔴 Red\n\nheld second alpha\n"]
    (tmp_path / ".tdd" / "held-comments.jsonl").write_text(
        "".join(json.dumps({"kind": kind, "body": body}) + "\n" for kind, body in zip(("green", "red"), held, strict=True)))

    code, out, err = run_cli(comment, ["7", *argv], cwd=tmp_path)

    assert code == 0, err
    assert len(posted) == 1
    assert posted[0].startswith(own)
    after_own = posted[0][len(own):]
    assert [after_own.count(body) for body in held] == [1, 1]
    assert after_own.index(held[0]) < after_own.index(held[1])


def test_6257_held_bodies_github_accepted_leave_the_held_file_and_the_next_comment_carries_none_of_them(
        monkeypatch, run_cli, tmp_path):
    comment = importlib.import_module("veri.comment")
    posted = []
    monkeypatch.setattr(importlib.import_module("github"), "gh_issue_comment",
                        lambda number, body: posted.append(body) or "https://github.com/o/r/issues/7#issuecomment-1")
    (tmp_path / ".git").mkdir()
    (tmp_path / ".tdd").mkdir()
    (tmp_path / ".tdd" / "issue-7.md").write_text("# Plan for #7\n\n- [x] second step bravo\n")
    held_file = tmp_path / ".tdd" / "held-comments.jsonl"
    held_file.write_text(json.dumps({"kind": "green", "body": "### 🟢 Green\n\nheld first yankee\n"}) + "\n")

    first_code, _, first_err = run_cli(comment, ["7", "step-done"], cwd=tmp_path)
    left = held_file.read_text() if held_file.exists() else ""
    second_code, _, second_err = run_cli(comment, ["7", "step-done"], cwd=tmp_path)

    assert (first_code, second_code) == (0, 0), first_err + second_err
    assert "held first yankee" in posted[0]
    assert left == ""
    assert "held first yankee" not in posted[1]


def test_6257_a_comment_neither_accepted_nor_queued_exits_2_leaving_the_held_file_as_it_was(
        monkeypatch, run_cli, tmp_path):
    comment = importlib.import_module("veri.comment")
    github = importlib.import_module("github")

    def no_answer(number, body):
        raise github.NoAnswer("")

    monkeypatch.setattr(github, "gh_issue_comment", no_answer)
    monkeypatch.setattr(importlib.import_module("veri.github_queue"), "incident", lambda: False)
    (tmp_path / ".git").mkdir()
    (tmp_path / ".tdd").mkdir()
    (tmp_path / ".tdd" / "issue-7.md").write_text("# Plan for #7\n\n- [x] second step bravo\n")
    held_file = tmp_path / ".tdd" / "held-comments.jsonl"
    held = json.dumps({"kind": "green", "body": "### 🟢 Green\n\nheld first yankee\n"}) + "\n"
    held_file.write_text(held)

    code, out, err = run_cli(comment, ["7", "step-done"], cwd=tmp_path)

    assert (code, out) == (2, ""), err
    assert _queued(tmp_path) is None
    assert held_file.read_text() == held


@pytest.mark.parametrize("refused_call", ["gh_issue_comment", "issue_comments"], ids=["own-post", "replay-ahead"])
def test_6257_a_queued_comment_takes_the_held_bodies_with_it_and_empties_the_held_file(
        monkeypatch, run_cli, tmp_path, refused_call):
    comment = importlib.import_module("veri.comment")
    github = importlib.import_module("github")
    _offline_step_done(monkeypatch, tmp_path)

    def rate_limited(*_):
        raise github.NoAnswer("", "API rate limit exceeded")

    monkeypatch.setattr(github, refused_call, rate_limited)
    if refused_call == "issue_comments":
        _queue_one(tmp_path, "a1")
    held = ["### 🟢 Green\n\nheld first yankee\n", "### 🔴 Red\n\nheld second alpha\n"]
    held_file = tmp_path / ".tdd" / "held-comments.jsonl"
    held_file.write_text(
        "".join(json.dumps({"kind": kind, "body": body}) + "\n" for kind, body in zip(("green", "red"), held, strict=True)))

    code, out, err = run_cli(comment, ["7", "step-done"], cwd=tmp_path)

    assert code == 0, err
    body = _queued(tmp_path)[-1]["body"]
    assert body.startswith("### ✅ Step done\n\nsecond step bravo\n")
    assert 0 <= body.find(held[0]) < body.find(held[1])
    assert (held_file.read_text() if held_file.exists() else "") == ""


def test_6257_bailed_pr_posts_its_own_text_alone_and_leaves_the_held_file_for_the_issue(
        monkeypatch, run_cli, tmp_path):
    import types
    comment = importlib.import_module("veri.comment")
    github = importlib.import_module("github")
    posted = []
    monkeypatch.setattr(github, "gh_api", lambda path, stderr=None: types.SimpleNamespace(
        returncode=0, stdout=json.dumps([{"number": 12}]), stderr=""))
    monkeypatch.setattr(github, "gh_issue_comment",
                        lambda number, body: posted.append((str(number), body)) or "https://x/1")
    (tmp_path / ".git").mkdir()
    (tmp_path / ".git" / "HEAD").write_text("ref: refs/heads/tdd/7-the-branch\n")
    (tmp_path / ".tdd").mkdir()
    (tmp_path / ".tdd" / "events.jsonl").write_text(
        json.dumps({"event": "bail", "phase": "verify-green", "classification": "process"}) + "\n")
    note = tmp_path / "note.txt"
    note.write_text("the bail question zulu\n")
    held_file = tmp_path / ".tdd" / "held-comments.jsonl"
    held = json.dumps({"kind": "green", "body": "### 🟢 Green\n\nheld first yankee\n"}) + "\n"
    held_file.write_text(held)

    code, out, err = run_cli(comment, ["7", "bailed", "--pr", "--note-file", str(note)], cwd=tmp_path)

    assert code == 0, err
    assert posted == [("12", "### ⛔ Bailed — verify-green (process failure)\n\nthe bail question zulu\n")]
    assert (held_file.read_text() if held_file.exists() else "") == held


def test_6257_a_comment_too_long_for_github_is_cut_between_sections_and_its_own_text_is_posted_last(
        monkeypatch, run_cli, tmp_path):
    comment = importlib.import_module("veri.comment")
    posted = []
    monkeypatch.setattr(importlib.import_module("github"), "gh_issue_comment",
                        lambda number, body: posted.append(body) or "https://github.com/o/r/issues/7#issuecomment-1")
    (tmp_path / ".git").mkdir()
    (tmp_path / ".tdd").mkdir()
    (tmp_path / ".tdd" / "issue-7.md").write_text("# Plan for #7\n\n- [x] second step bravo\n")
    filler = "z" * 32_680
    (tmp_path / "note.txt").write_text(f"own {filler}\n")
    headings = {"green": "### 🟢 Green", "red": "### 🔴 Red", "refactor": "### 🛠️ Refactor"}
    held = {kind: f"{heading}\n\n{kind} {filler}\n" for kind, heading in headings.items()}
    held_file = tmp_path / ".tdd" / "held-comments.jsonl"
    held_file.write_text("".join(json.dumps({"kind": kind, "body": body}) + "\n" for kind, body in held.items()))

    code, out, err = run_cli(comment, ["7", "step-done", "--note-file", "note.txt"], cwd=tmp_path)

    assert code == 0, err
    assert [body.strip("\n").split("\n")[0] for body in posted] == [*headings.values(), "### ✅ Step done"]
    own = f"### ✅ Step done\n\nsecond step bravo\n\nown {filler}\n"
    assert [body.strip("\n") for body in posted] == [section.strip("\n") for section in (*held.values(), own)]
    events = [json.loads(line) for line in (tmp_path / ".tdd" / "events.jsonl").read_text().splitlines()]
    assert [(e["event"], e["kind"]) for e in events] == [("comment", kind) for kind in (*headings, "step-done")]


def test_6257_a_later_comment_getting_no_answer_leaves_held_only_the_texts_no_accepted_comment_carried(
        monkeypatch, run_cli, tmp_path):
    comment = importlib.import_module("veri.comment")
    github = importlib.import_module("github")
    posted = []

    def accepts_only_the_first(number, body):
        if posted:
            raise github.NoAnswer("")
        posted.append(body)
        return "https://github.com/o/r/issues/7#issuecomment-1"

    monkeypatch.setattr(github, "gh_issue_comment", accepts_only_the_first)
    monkeypatch.setattr(importlib.import_module("veri.github_queue"), "incident", lambda: False)
    (tmp_path / ".git").mkdir()
    (tmp_path / ".tdd").mkdir()
    (tmp_path / ".tdd" / "issue-7.md").write_text("# Plan for #7\n\n- [x] second step bravo\n")
    filler = "z" * 40_000
    held = [{"kind": kind, "body": f"held {kind} {filler}\n"} for kind in ("green", "red", "refactor")]
    held_file = tmp_path / ".tdd" / "held-comments.jsonl"
    held_file.write_text("".join(json.dumps(section) + "\n" for section in held))

    code, out, err = run_cli(comment, ["7", "step-done"], cwd=tmp_path)

    assert (code, out) == (2, ""), err
    assert [body.split()[:2] for body in posted] == [["held", "green"]]
    assert [json.loads(line) for line in held_file.read_text().splitlines()] == held[1:]


def test_6257_one_held_text_too_long_for_github_goes_out_in_consecutive_pieces_each_within_the_limit(
        monkeypatch, run_cli, tmp_path):
    comment = importlib.import_module("veri.comment")
    posted = []
    monkeypatch.setattr(importlib.import_module("github"), "gh_issue_comment",
                        lambda number, body: posted.append(body) or "https://github.com/o/r/issues/7#issuecomment-1")
    (tmp_path / ".git").mkdir()
    (tmp_path / ".tdd").mkdir()
    (tmp_path / ".tdd" / "issue-7.md").write_text("# Plan for #7\n\n- [x] second step bravo\n")
    held = "### 🟢 Green\n\n" + "".join(f"suite output line {n:05d}\n" for n in range(5_500))
    held_file = tmp_path / ".tdd" / "held-comments.jsonl"
    held_file.write_text(json.dumps({"kind": "green", "body": held}) + "\n")

    code, out, err = run_cli(comment, ["7", "step-done"], cwd=tmp_path)

    assert code == 0, err
    assert max(len(body) for body in posted) <= 65_536
    own = "### ✅ Step done\n\nsecond step bravo\n"
    assert posted[-1].startswith(own)
    assert "".join([*posted[:-1], posted[-1].removeprefix(own).removeprefix("\n")]) == held
    assert not held_file.exists() or held_file.read_text() == ""


@pytest.mark.parametrize("kind, report, rendered", [
    ("red", "TEST_PATH: t.py\nTARGET_TEST: test_spin\nFAIL_OUTPUT: boom\nPREDICTED_FAILURE: bang\n",
     "### 🔴 Red\n\nTest: t.py :: test_spin\n\nFailing output: boom\n\nPREDICTED_FAILURE: bang\n\n"
     "prediction matched\n"),
    ("green", "IMPL_PATH: spin.py\nSUITE: GREEN\n", "### 🟢 Green\n\nImplementation: spin.py\n\nSuite: GREEN\n"),
    ("refactor", "RESULT: nothing left to tidy\n", "### 🛠️ Refactor\n\nno refactor warranted\n"),
], ids=["red", "green", "refactor"])
def test_6257_a_red_green_or_refactor_text_is_held_and_journaled_instead_of_posted(
        monkeypatch, run_cli, tmp_path, kind, report, rendered):
    comment = importlib.import_module("veri.comment")
    posted = []
    monkeypatch.setattr(importlib.import_module("github"), "gh_issue_comment",
                        lambda number, body: posted.append(body) or "https://github.com/o/r/issues/7#issuecomment-1")
    (tmp_path / ".git").mkdir()
    (tmp_path / ".tdd").mkdir()
    (tmp_path / ".tdd" / f"develop-{kind}.out").write_text(report)
    (tmp_path / "note.txt").write_text("see /home/elsewhere/run-conductor.sh\n")
    held_file = tmp_path / ".tdd" / "held-comments.jsonl"
    earlier = {"kind": "verify-red", "body": "held before\n"}
    held_file.write_text(json.dumps(earlier) + "\n")

    code, out, err = run_cli(comment, ["7", kind, "--note-file", "note.txt"], cwd=tmp_path)

    assert code == 0, err
    assert posted == []
    assert [json.loads(line) for line in held_file.read_text().splitlines()] == [
        earlier, {"kind": kind, "body": f"{rendered}\nsee <path>/run-conductor.sh\n"}]
    events = [json.loads(line) for line in (tmp_path / ".tdd" / "events.jsonl").read_text().splitlines()]
    assert [(e["event"], e["kind"]) for e in events] == [("comment-held", kind)]


@pytest.mark.parametrize("argv, verdict, rendered", [
    (["verify-red"], "0", "### 🔎 verify-red — PASS\n\nfine\n"),
    (["verify-red"], "skipped", "### 🔎 verify-red — SKIPPED (switched off)\n\n"),
    (["verify-green"], "0", "### 🔎 verify-green — PASS\n\nfine\n"),
    (["verify-green"], "skipped", "### 🔎 verify-green — SKIPPED (switched off)\n\n"),
    (["verify-refactor"], "0", "### 🔎 verify-refactor — PASS\n\nfine\n"),
    (["verify-refactor"], "skipped", "### 🔎 verify-refactor — SKIPPED (switched off)\n\n"),
    (["verify-refactor", "--skipped"], "0", "### 🔎 verify-refactor — SKIPPED (nothing landed)"),
], ids=["red-pass", "red-skipped", "green-pass", "green-skipped", "refactor-pass", "refactor-skipped",
        "refactor-nothing-landed"])
def test_6257_a_pass_or_skipped_verify_text_is_held_and_journaled_instead_of_posted(
        monkeypatch, run_cli, tmp_path, argv, verdict, rendered):
    comment = importlib.import_module("veri.comment")
    posted = []
    monkeypatch.setattr(importlib.import_module("github"), "gh_issue_comment",
                        lambda number, body: posted.append(body) or "https://github.com/o/r/issues/7#issuecomment-1")
    (tmp_path / ".git").mkdir()
    (tmp_path / ".tdd").mkdir()
    phase = argv[0].removeprefix("verify-")
    (tmp_path / ".tdd" / f"verdict-{phase}.exit").write_text(verdict + "\n")
    (tmp_path / ".tdd" / f"verify-{phase}.reason").write_text("fine\n")
    held_file = tmp_path / ".tdd" / "held-comments.jsonl"
    earlier = {"kind": "red", "body": "held before\n"}
    held_file.write_text(json.dumps(earlier) + "\n")

    code, out, err = run_cli(comment, ["7", *argv], cwd=tmp_path)

    assert code == 0, err
    assert posted == []
    assert [json.loads(line) for line in held_file.read_text().splitlines()] == [
        earlier, {"kind": argv[0], "body": rendered}]
    events = [json.loads(line) for line in (tmp_path / ".tdd" / "events.jsonl").read_text().splitlines()]
    assert [(e["event"], e["kind"]) for e in events] == [("comment-held", argv[0])]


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


def test_test_change_posts_one_comment_naming_each_case_with_the_verifiers_reason_and_journals_its_kind(
        monkeypatch, run_cli, tmp_path):
    comment = importlib.import_module("veri.comment")
    event_table = importlib.import_module("veri.event_table")
    url = "https://github.com/o/r/issues/7#issuecomment-6483"
    posted = []
    monkeypatch.setattr(importlib.import_module("github"), "gh_issue_comment",
                        lambda number, body: posted.append((str(number), body)) or url)
    (tmp_path / ".git").mkdir()
    (tmp_path / ".tdd").mkdir()
    (tmp_path / ".tdd" / "verify-test-change.reason").write_text("the lost check is still made by test_charlie\n")
    ids = ["tests/test_a.py::test_alpha", "tests/test_b.py::test_bravo"]

    code, out, err = run_cli(comment, ["7", "test-change", *ids], cwd=tmp_path)

    assert (code, err) == (0, "")
    assert len(posted) == 1
    number, body = posted[0]
    assert number == "7"
    assert [case for case in ids if case not in body] == []
    assert "the lost check is still made by test_charlie" in body
    events = [json.loads(line) for line in (tmp_path / ".tdd" / "events.jsonl").read_text().splitlines()]
    assert [(e["event"], e["kind"], e["url"]) for e in events] == [("comment", "test-change", url)]
    assert [event_table.valid(name, "kind", "test-change") for name in ("comment", "comment-queued")] == [True, True]


@pytest.mark.parametrize("kind", ["verify-plan", "pin", "retire", "plan"])
def test_a_kind_that_takes_the_issue_alone_refuses_any_further_argument_with_the_usage_line_and_exit_2_6483(
        run_cli, tmp_path, kind):
    code, out, err = run_cli(importlib.import_module("veri.comment"), ["12", kind, "extra"], cwd=str(tmp_path))

    assert (code, out) == (2, "") and is_usage(err)
