"""In-process cases for veri/comment.py: the `done` comment."""
import importlib
import json
import re

import pytest
from comment_support import _done_setup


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
