"""Characterization pins of `skill_edit_reword.correct`: what each correction writes, records and returns."""
import collections
import importlib
import json
import pathlib

import pytest

Correction = collections.namedtuple("Correction", "row_id old new why")

HEADER = "| ID | Requirement | Why |\n|---|---|---|\n"
FIRST = Correction("A2", "The widget is round.", "The widget has round corners.", "the corners are rounded")
SECOND = Correction("A3", "The widget is small.", "The widget fits a hand.", "its size is a hand's")
UNSET = {"actor": "", "attempt": "", "skill_commit": ""}
CONTEXT = dict(UNSET, issue="7", phase="develop", step="2")
BAD_GATEWAY = (1, "", "gh: Bad Gateway (HTTP 502)\n")
LISTED = ("## unit.md\n\n" + HEADER + "| A1 | The widget is blue. | because |\n"
          + "| A2 | The widget is round. | shape |\n| A3 | The widget is small. | size |\n")


def _body(second, third, tail):
    return ("## Requirements\n\n### unit.md\n\n" + HEADER + "| A1 | The widget is blue. | because |\n"
            + "| A2 | %s | shape |\n| A3 | %s | size |\n\n## Notes\n\n%s\n" % (second, third, tail))


def _event(correction):
    return dict(CONTEXT, event="row-reworded", unit="unit.md", id=correction.row_id, old=correction.old,
                new=correction.new)


def _comment(correction):
    return "### ✏️ Row reworded — %s\n\nOld: %s\n\nNew: %s\n\n%s\n" % (
        correction.row_id, correction.old, correction.new, correction.why)


COMMENTED = dict(UNSET, issue="", phase="", step="", event="comment", kind="row-reworded",
                 url="https://github.test/c/1\n")


def _corrected(tmp_path, monkeypatch, capfd, fake_processes, corrections, write=(0, "{}", ""),
               comment=(0, "https://github.test/c/1\n", ""), comment_record=None):
    monkeypatch.chdir(tmp_path)
    for name in ("VERI_GH_DRIVER", "VERI_GH_JSON", "VERI_ACTOR", "VERI_ATTEMPT", "VERI_SKILL_COMMIT"):
        monkeypatch.delenv(name, raising=False)
    for name, value in (("VERI_ISSUE", "7"), ("VERI_STEP", "2"), ("VERI_PHASE", "develop"),
                        ("VERI_EVENT_STRICT", "1")):
        monkeypatch.setenv(name, value)
    event = importlib.import_module("veri.event")
    monkeypatch.setattr(importlib.import_module("veri.github_queue"), "down", lambda top: False)
    if comment_record is not None:
        append_at = event.append_at
        monkeypatch.setattr(event, "append_at", lambda place, name, *rest:
                            comment_record if name == "comment" else append_at(place, name, *rest))
    (tmp_path / "REQUIREMENTS.md").write_text(LISTED)
    local = _body(FIRST.old, SECOND.old, "local")
    (tmp_path / "issue-7-body").write_text(local)
    spec = tmp_path / ".tdd" / "issue-7-spec.md"
    spec.parent.mkdir()
    spec.write_text(_body(FIRST.old, SECOND.old, "captured"))
    tracing = importlib.import_module("veri.skill_edit_tracing")
    rows = tracing.IssueRows([("A1", "The widget is blue."), ("A2", FIRST.old), ("A3", SECOND.old)], "issue-7-body")
    bodies, comments = [], []

    def events():
        log = tmp_path / ".tdd" / "events.jsonl"
        records = [json.loads(line) for line in log.read_text().splitlines()] if log.exists() else []
        return [{key: value for key, value in record.items() if key not in ("ts", "awake")} for record in records]

    def patch(line, **kwargs):
        source = next(arg for arg in processes.argvs[-1] if arg.startswith("body=@"))
        bodies.append((pathlib.Path(source[len("body=@"):]).read_text(), len(events())))
        return write.pop(0) if isinstance(write, list) else write

    def post(line, **kwargs):
        text = next(arg for arg in processes.argvs[-1] if arg.startswith("body="))[len("body="):]
        comments.append((text, [record["event"] for record in events()]))
        return comment

    processes = fake_processes.answers(
        {"gh api repos/{owner}/{repo}/issues/7": (0, json.dumps({"body": _body(FIRST.old, SECOND.old, "github")}), ""),
         "gh api -X PATCH repos/{owner}/{repo}/issues/7": patch,
         "gh api repos/{owner}/{repo}/issues/7/comments": post}, default=(0, "", ""))
    capfd.readouterr()

    code = importlib.import_module("veri.skill_edit_reword").correct(
        tracing.TraceRequest("unit.md", rows, []), corrections)

    return {"code": code, "stderr": capfd.readouterr().err.splitlines(), "bodies": bodies, "comments": comments,
            "events": events(), "list": (tmp_path / "REQUIREMENTS.md").read_text(), "rows": list(rows),
            "issue": (tmp_path / "issue-7-body").read_text(), "spec": spec.read_text()}


def _untouched(**seen):
    return dict({"comments": [], "events": [], "list": LISTED,
                 "rows": [("A1", "The widget is blue."), ("A2", FIRST.old), ("A3", SECOND.old)],
                 "issue": _body(FIRST.old, SECOND.old, "local"), "spec": _body(FIRST.old, SECOND.old, "captured")},
                **seen)


@pytest.mark.parametrize("comment_record", [None, 0], ids=["recorded", "record_faked"])
def test_two_corrections_that_succeed_are_each_written_recorded_commented_and_listed(
        tmp_path, monkeypatch, capfd, fake_processes, comment_record):
    seen = _corrected(tmp_path, monkeypatch, capfd, fake_processes, [FIRST, SECOND], comment_record=comment_record)

    commented = [COMMENTED] if comment_record is None else []
    first = [_event(FIRST), *commented]
    assert seen == {
        "code": None,
        "stderr": [],
        "bodies": [(_body(FIRST.new, SECOND.old, "github"), 0),
                   (_body(FIRST.new, SECOND.new, "github"), len(first))],
        "comments": [(_comment(FIRST), ["row-reworded"]),
                     (_comment(SECOND), [record["event"] for record in first] + ["row-reworded"])],
        "events": [*first, _event(SECOND), *commented],
        "list": LISTED.replace(FIRST.old, FIRST.new).replace(SECOND.old, SECOND.new),
        "rows": [("A1", "The widget is blue."), ("A2", FIRST.new), ("A3", SECOND.new)],
        "issue": _body(FIRST.new, SECOND.new, "local"),
        "spec": _body(FIRST.new, SECOND.new, "captured"),
    }


def test_an_issue_write_with_no_answer_returns_2_and_leaves_no_event_comment_or_row_change(
        tmp_path, monkeypatch, capfd, fake_processes):
    seen = _corrected(tmp_path, monkeypatch, capfd, fake_processes, [FIRST, SECOND], write=BAD_GATEWAY)

    assert seen == _untouched(
        code=2,
        stderr=["gh: Bad Gateway (HTTP 502)",
                "skill-edit-step.sh: no-verdict: GitHub gave no answer for the issue body"],
        bodies=[(_body(FIRST.new, SECOND.old, "github"), 0)])


def test_a_second_issue_write_with_no_answer_keeps_the_first_correction_and_returns_2(
        tmp_path, monkeypatch, capfd, fake_processes):
    seen = _corrected(tmp_path, monkeypatch, capfd, fake_processes, [FIRST, SECOND],
                      write=[(0, "{}", ""), BAD_GATEWAY])

    assert seen == {
        "code": 2,
        "stderr": ["gh: Bad Gateway (HTTP 502)",
                   "skill-edit-step.sh: no-verdict: GitHub gave no answer for the issue body"],
        "bodies": [(_body(FIRST.new, SECOND.old, "github"), 0), (_body(FIRST.new, SECOND.new, "github"), 2)],
        "comments": [(_comment(FIRST), ["row-reworded"])],
        "events": [_event(FIRST), COMMENTED],
        "list": LISTED.replace(FIRST.old, FIRST.new),
        "rows": [("A1", "The widget is blue."), ("A2", FIRST.new), ("A3", SECOND.old)],
        "issue": _body(FIRST.new, SECOND.old, "local"),
        "spec": _body(FIRST.new, SECOND.old, "captured"),
    }


@pytest.mark.parametrize("comment, comment_record, said", [
    (BAD_GATEWAY, None, ["gh: Bad Gateway (HTTP 502)"]),
    ((0, "https://github.test/c/1\n", ""), 1, []),
], ids=["no_answer", "non_zero_code"])
def test_a_comment_not_confirmed_returns_2_after_the_write_and_event_and_leaves_the_list_and_rows(
        tmp_path, monkeypatch, capfd, fake_processes, comment, comment_record, said):
    seen = _corrected(tmp_path, monkeypatch, capfd, fake_processes, [FIRST, SECOND], comment=comment,
                      comment_record=comment_record)

    assert seen == _untouched(
        code=2,
        stderr=[*said, "skill-edit-step.sh: no-verdict: the row-reworded comment was not confirmed on GitHub or "
                "queued; old: %s new: %s" % (FIRST.old, FIRST.new)],
        bodies=[(_body(FIRST.new, SECOND.old, "github"), 0)],
        comments=[(_comment(FIRST), ["row-reworded"])],
        events=[_event(FIRST)],
        issue=_body(FIRST.new, SECOND.old, "local"),
        spec=_body(FIRST.new, SECOND.old, "captured"))
