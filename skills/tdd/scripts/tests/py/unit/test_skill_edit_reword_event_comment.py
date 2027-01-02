"""In-process cases for the row-reworded event and comment of a row corrected by skill-edit-step.sh."""
import importlib
import json

import pytest
from skill_edit_reword_support import HEADER, ROW_TEXT, _launched_by_the_step


def test_a_pass_answer_of_verify_row_writes_a_row_reworded_event_with_unit_list_id_old_and_new_text_6608(
        tmp_path, monkeypatch, run_cli, fake_processes):
    monkeypatch.delenv("VERI_GH_DRIVER", raising=False)
    monkeypatch.delenv("VERI_GH_JSON", raising=False)
    monkeypatch.setenv("VERI_EVENT_STRICT", "1")
    new_text = "The widget has round corners."
    body = ("## Requirements\n\n### unit.md\n\n" + HEADER + "| A1 | The widget is blue. | because |\n"
            + "| A<next> | %s | shape |\n" % ROW_TEXT)
    fake_processes.answers({"gh api repos/{owner}/{repo}/issues/7": (0, json.dumps({"body": body}), ""),
                            "gh api -X PATCH repos/{owner}/{repo}/issues/7": (0, "{}", "")},
                           default=(0, "", ""))

    _launched_by_the_step(tmp_path, monkeypatch, run_cli, body,
                          {"develop-row": "ROW A2 " + new_text, "verify-row": "PASS true of the code"}, journal=True)

    log = tmp_path / ".tdd" / "events.jsonl"
    lines = [json.loads(line) for line in log.read_text().splitlines()] if log.exists() else []
    assert [(line.get("unit"), line.get("id"), line.get("old"), line.get("new"))
            for line in lines if line["event"] == "row-reworded"] == [("unit.md", "A2", ROW_TEXT, new_text)]


def test_a_pass_answer_of_verify_row_posts_a_row_reworded_comment_with_id_old_new_text_and_reason_6608(
        tmp_path, monkeypatch, run_cli, fake_processes):
    monkeypatch.delenv("VERI_GH_DRIVER", raising=False)
    monkeypatch.delenv("VERI_GH_JSON", raising=False)
    monkeypatch.setenv("VERI_EVENT_STRICT", "1")
    new_text = "The widget has round corners."
    reason = "the corners are what the code rounds"
    body = ("## Requirements\n\n### unit.md\n\n" + HEADER
            + "| A1 | The widget is blue. | because |\n| A2 | %s | shape |\n" % ROW_TEXT)
    fake_processes.answers({"gh api repos/{owner}/{repo}/issues/7": (0, json.dumps({"body": body}), ""),
                            "gh api -X PATCH repos/{owner}/{repo}/issues/7": (0, "{}", "")},
                           default=(0, "", ""))
    posted = []

    def comment_on_github(number, text):
        posted.append((str(number), text))
        return "https://github.test/c/1\n"

    monkeypatch.setattr(importlib.import_module("veri.comment").github, "gh_issue_comment", comment_on_github)

    _launched_by_the_step(tmp_path, monkeypatch, run_cli, body,
                          {"develop-row": "ROW A2 " + new_text, "verify-row": "PASS " + reason}, journal=True)

    log = tmp_path / ".tdd" / "events.jsonl"
    lines = [json.loads(line) for line in log.read_text().splitlines()] if log.exists() else []
    assert ([(number, [part in text for part in ("A2", ROW_TEXT, new_text, reason)]) for number, text in posted],
            [line.get("kind") for line in lines if line["event"] == "comment"]) == (
        [("7", [True, True, True, True])], ["row-reworded"])


def test_the_comment_posted_on_a_pass_starts_with_the_row_reworded_heading_line_read_as_veris_own_6608(
        tmp_path, monkeypatch, run_cli, fake_processes):
    monkeypatch.delenv("VERI_GH_DRIVER", raising=False)
    monkeypatch.delenv("VERI_GH_JSON", raising=False)
    body = ("## Requirements\n\n### unit.md\n\n" + HEADER
            + "| A1 | The widget is blue. | because |\n| A2 | %s | shape |\n" % ROW_TEXT)
    fake_processes.answers({"gh api repos/{owner}/{repo}/issues/7": (0, json.dumps({"body": body}), ""),
                            "gh api -X PATCH repos/{owner}/{repo}/issues/7": (0, "{}", "")},
                           default=(0, "", ""))
    github = importlib.import_module("veri.comment").github
    posted = []

    def comment_on_github(number, text):
        posted.append(text)
        return "https://github.test/c/1\n"

    monkeypatch.setattr(github, "gh_issue_comment", comment_on_github)

    _launched_by_the_step(tmp_path, monkeypatch, run_cli, body,
                          {"develop-row": "ROW A2 The widget has round corners.", "verify-row": "PASS true of the code"})

    assert [(text.split("\n")[0], text.startswith(github.VERI_COMMENT_PREFIXES)) for text in posted] == [
        ("### ✏️ Row reworded — A2", True)]


def test_no_answer_from_github_to_the_row_reworded_comment_not_queued_exits_2_with_old_and_new_text_6608(
        tmp_path, monkeypatch, run_cli, fake_processes):
    monkeypatch.delenv("VERI_GH_DRIVER", raising=False)
    monkeypatch.delenv("VERI_GH_JSON", raising=False)
    monkeypatch.setenv("VERI_EVENT_STRICT", "1")
    new_text = "The widget has round corners."
    body = ("## Requirements\n\n### unit.md\n\n" + HEADER
            + "| A1 | The widget is blue. | because |\n| A2 | %s | shape |\n" % ROW_TEXT)
    fake_processes.answers({"gh api repos/{owner}/{repo}/issues/7": (0, json.dumps({"body": body}), ""),
                            "gh api -X PATCH repos/{owner}/{repo}/issues/7": (0, "{}", "")},
                           default=(0, "", ""))
    comment = importlib.import_module("veri.comment")

    def refused(number, text):
        raise comment.github.NoAnswer("")

    monkeypatch.setattr(comment.github, "gh_issue_comment", refused)
    monkeypatch.setattr(comment.github_queue, "down", lambda top: False)
    ran = []

    _launched_by_the_step(tmp_path, monkeypatch, run_cli, body,
                          {"develop-row": "ROW A2 " + new_text, "verify-row": "PASS true of the code"}, ran,
                          journal=True)

    code, _, err = ran
    said = [(ROW_TEXT in line, new_text in line) for line in err.split("\n")
            if line.startswith("skill-edit-step.sh: no-verdict:")]
    log = tmp_path / ".tdd" / "events.jsonl"
    lines = [json.loads(line) for line in log.read_text().splitlines()] if log.exists() else []
    assert (code, said, [line["event"] for line in lines if line["event"] == "row-reworded"]) == (
        2, [(True, True)], ["row-reworded"]), err


def test_a_nonzero_return_from_posting_the_row_reworded_comment_exits_2_6608(
        tmp_path, monkeypatch, run_cli, fake_processes):
    monkeypatch.delenv("VERI_GH_DRIVER", raising=False)
    monkeypatch.delenv("VERI_GH_JSON", raising=False)
    body = ("## Requirements\n\n### unit.md\n\n" + HEADER
            + "| A1 | The widget is blue. | because |\n| A2 | %s | shape |\n" % ROW_TEXT)
    fake_processes.answers({"gh api repos/{owner}/{repo}/issues/7": (0, json.dumps({"body": body}), ""),
                            "gh api -X PATCH repos/{owner}/{repo}/issues/7": (0, "{}", "")},
                           default=(0, "", ""))
    posted = []

    def unrecorded(place, event, fields=(), ts=None):
        if event != "comment":
            return 0
        posted.append(fields[0])
        return 1

    monkeypatch.setattr(importlib.import_module("veri.github"), "gh_issue_comment",
                        lambda number, body: "https://github.com/o/r/issues/7#issuecomment-1\n")
    monkeypatch.setattr(importlib.import_module("veri.event"), "append_at", unrecorded)
    ran = []

    _launched_by_the_step(tmp_path, monkeypatch, run_cli, body,
                          {"develop-row": "ROW A2 The widget has round corners.",
                           "verify-row": "PASS true of the code"}, ran, journal=True)

    code, _, err = ran
    assert (code, posted) == (2, ["kind=row-reworded"]), err


def test_a_pass_on_a_row_the_captured_spec_does_not_hold_as_read_still_records_event_comment_and_list_change_6608(
        tmp_path, monkeypatch, run_cli, fake_processes):
    monkeypatch.delenv("VERI_GH_DRIVER", raising=False)
    monkeypatch.delenv("VERI_GH_JSON", raising=False)
    monkeypatch.setenv("VERI_EVENT_STRICT", "1")
    new_text = "The widget has round corners."
    body = ("## Requirements\n\n### unit.md\n\n" + HEADER
            + "| A1 | The widget is blue. | because |\n| A2 | %s | shape |\n" % ROW_TEXT)
    captured = body.replace(ROW_TEXT, "The widget is oval.")
    spec = tmp_path / ".tdd" / "issue-7-spec.md"
    spec.parent.mkdir()
    spec.write_text(captured)
    fake_processes.answers({"gh api repos/{owner}/{repo}/issues/7": (0, json.dumps({"body": body}), ""),
                            "gh api -X PATCH repos/{owner}/{repo}/issues/7": (0, "{}", "")},
                           default=(0, "", ""))
    posted, ran = [], []

    def comment_on_github(number, text):
        posted.append(str(number))
        return "https://github.test/c/1\n"

    monkeypatch.setattr(importlib.import_module("veri.comment").github, "gh_issue_comment", comment_on_github)

    _launched_by_the_step(tmp_path, monkeypatch, run_cli, body,
                          {"develop-row": "ROW A2 " + new_text, "verify-row": "PASS true of the code"}, ran,
                          journal=True)

    log = tmp_path / ".tdd" / "events.jsonl"
    lines = [json.loads(line) for line in log.read_text().splitlines()] if log.exists() else []
    assert ([line["event"] for line in lines if line["event"] == "row-reworded"], posted,
            "| A2 | %s | shape |" % new_text in (tmp_path / "REQUIREMENTS.md").read_text(),
            spec.read_text()) == (["row-reworded"], ["7"], True, captured), ran


def test_the_row_reworded_event_carries_issue_phase_step_and_actor_from_the_environment_6608(
        tmp_path, monkeypatch, run_cli, fake_processes):
    monkeypatch.delenv("VERI_GH_DRIVER", raising=False)
    monkeypatch.delenv("VERI_GH_JSON", raising=False)
    monkeypatch.setenv("VERI_ISSUE", "7")
    monkeypatch.setenv("VERI_PHASE", "green")
    monkeypatch.setenv("VERI_STEP", "3")
    monkeypatch.setenv("VERI_ACTOR", "developer")
    body = ("## Requirements\n\n### unit.md\n\n" + HEADER
            + "| A1 | The widget is blue. | because |\n| A2 | %s | shape |\n" % ROW_TEXT)
    fake_processes.answers({"gh api repos/{owner}/{repo}/issues/7": (0, json.dumps({"body": body}), ""),
                            "gh api -X PATCH repos/{owner}/{repo}/issues/7": (0, "{}", "")},
                           default=(0, "", ""))
    monkeypatch.setattr(importlib.import_module("veri.comment").github, "gh_issue_comment",
                        lambda number, text: "https://github.test/c/1\n")

    _launched_by_the_step(tmp_path, monkeypatch, run_cli, body,
                          {"develop-row": "ROW A2 The widget has round corners.", "verify-row": "PASS true of the code"},
                          journal=True)

    log = tmp_path / ".tdd" / "events.jsonl"
    lines = [json.loads(line) for line in log.read_text().splitlines()] if log.exists() else []
    assert [(line.get("issue"), line.get("phase"), line.get("step"), line.get("actor"))
            for line in lines if line["event"] == "row-reworded"] == [("7", "green", "3", "developer")]


@pytest.mark.parametrize("leaf", ["develop-row", "verify-row"])
def test_the_relaunch_event_of_a_row_leaf_with_no_answer_carries_issue_phase_step_and_actor_from_the_environment_6608(
        tmp_path, monkeypatch, run_cli, leaf):
    monkeypatch.setenv("VERI_HOME", str(tmp_path / "home"))
    monkeypatch.setenv("VERI_ISSUE", "7")
    monkeypatch.setenv("VERI_PHASE", "green")
    monkeypatch.setenv("VERI_STEP", "3")
    monkeypatch.setenv("VERI_ACTOR", "developer")
    monkeypatch.setenv("VERI_NO_VERDICT_RETRIES", "1")
    (tmp_path / ".git").mkdir()
    answers = {"develop-row": "ROW A2 The widget has round corners.",
               "verify-row": "REJECT the new text is not true of the code"}
    answers[leaf] = ["The row reads fine to me.", answers[leaf]]
    body = ("## Requirements\n\n### unit.md\n\n" + HEADER
            + "| A1 | The widget is blue. | because |\n| A2 | %s | shape |\n" % ROW_TEXT)

    _launched_by_the_step(tmp_path, monkeypatch, run_cli, body, answers, journal=True)

    log = tmp_path / ".tdd" / "events.jsonl"
    lines = [json.loads(line) for line in log.read_text().splitlines()] if log.exists() else []
    assert [(line.get("issue"), line.get("phase"), line.get("step"), line.get("actor"))
            for line in lines if line["event"] == "relaunch"] == [("7", "green", "3", "developer")]
