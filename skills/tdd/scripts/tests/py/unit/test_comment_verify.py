"""In-process cases for veri/comment.py: the verify, `revise` and `test-change` comments."""
import importlib
import json

import pytest
from comment_support import assert_posted_or_held, rendered_text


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
