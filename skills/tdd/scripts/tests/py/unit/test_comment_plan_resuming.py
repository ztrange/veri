"""In-process cases for veri/comment.py: the `plan` and `resuming` comments."""
import importlib
import json
import re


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
