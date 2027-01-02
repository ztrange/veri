"""In-process cases for the record of a corrected issue row: its event, comment and units list."""
import importlib
import types

import pytest
from skill_edit_reword_support import HEADER, ROW_TEXT


def test_record_appends_one_row_reworded_event_with_unit_id_old_and_new_text_and_returns_none_6665(
        tmp_path, monkeypatch, fake_processes):
    monkeypatch.chdir(tmp_path)
    monkeypatch.delenv("VERI_GH_DRIVER", raising=False)
    monkeypatch.delenv("VERI_GH_JSON", raising=False)
    new_text = "The widget has round corners."
    (tmp_path / "REQUIREMENTS.md").write_text("## unit.md\n\n" + HEADER + "| A2 | %s | shape |\n" % ROW_TEXT)
    fake_processes.answers({}, default=(0, "", ""))
    monkeypatch.setattr(importlib.import_module("veri.github"), "gh_issue_comment",
                        lambda number, text: "https://github.test/c/1\n")
    events = []
    monkeypatch.setattr(importlib.import_module("veri.event"), "append_at",
                        lambda place, event, fields=(), ts=None: events.append((event, list(fields))) or 0)
    request = importlib.import_module("veri.skill_edit_tracing").TraceRequest("unit.md", [("A2", ROW_TEXT)], [])
    correction = types.SimpleNamespace(row_id="A2", old=ROW_TEXT, new=new_text, why="true of the code")

    returned = importlib.import_module("veri.row_rewording").record(request, "7", correction, lambda: None)

    assert (returned, [fields for event, fields in events if event == "row-reworded"]) == (
        None, [["unit=unit.md", "id=A2", "old=" + ROW_TEXT, "new=" + new_text]])


def test_record_of_a_write_that_gets_no_answer_raises_it_and_appends_no_row_reworded_event_6665(
        tmp_path, monkeypatch, fake_processes):
    monkeypatch.chdir(tmp_path)
    fake_processes.answers({}, default=(0, "", ""))
    github = importlib.import_module("veri.github")
    monkeypatch.setattr(github, "gh_issue_comment", lambda number, text: "https://github.test/c/1\n")
    events = []
    monkeypatch.setattr(importlib.import_module("veri.event"), "append_at",
                        lambda place, event, fields=(), ts=None: events.append(event) or 0)
    request = importlib.import_module("veri.skill_edit_tracing").TraceRequest("unit.md", [("A2", ROW_TEXT)], [])
    correction = types.SimpleNamespace(row_id="A2", old=ROW_TEXT, new="The widget has round corners.",
                                       why="true of the code")

    def write():
        raise github.NoAnswer("")

    with pytest.raises(github.NoAnswer):
        importlib.import_module("veri.row_rewording").record(request, "7", correction, write)

    assert "row-reworded" not in events


def test_record_posts_one_row_reworded_comment_with_row_id_old_new_and_reason_to_the_issue_6665(
        tmp_path, monkeypatch, fake_processes):
    monkeypatch.chdir(tmp_path)
    monkeypatch.delenv("VERI_GH_DRIVER", raising=False)
    monkeypatch.delenv("VERI_GH_JSON", raising=False)
    new_text = "The widget has round corners."
    (tmp_path / "REQUIREMENTS.md").write_text("## unit.md\n\n" + HEADER + "| A2 | %s | shape |\n" % ROW_TEXT)
    fake_processes.answers({}, default=(0, "", ""))
    github = importlib.import_module("veri.github")
    posted = []
    monkeypatch.setattr(github, "gh_issue_comment",
                        lambda number, text: posted.append((number, text)) or "https://github.test/c/1\n")
    events = []
    monkeypatch.setattr(importlib.import_module("veri.event"), "append_at",
                        lambda place, event, fields=(), ts=None: events.append((event, list(fields))) or 0)
    request = importlib.import_module("veri.skill_edit_tracing").TraceRequest("unit.md", [("A2", ROW_TEXT)], [])
    correction = types.SimpleNamespace(row_id="A2", old=ROW_TEXT, new=new_text, why="true of the code")

    importlib.import_module("veri.row_rewording").record(request, "7", correction, lambda: None)

    text = "### ✏️ Row reworded — A2\n\nOld: %s\n\nNew: %s\n\ntrue of the code\n" % (ROW_TEXT, new_text)
    assert (posted, [fields[0] for event, fields in events if event == "comment"]) == (
        [("7", github.published(text))], ["kind=row-reworded"])


def test_record_returns_2_with_one_no_verdict_line_naming_old_and_new_when_posting_answers_non_zero_6665(
        tmp_path, monkeypatch, capsys, fake_processes):
    monkeypatch.chdir(tmp_path)
    monkeypatch.delenv("VERI_GH_DRIVER", raising=False)
    monkeypatch.delenv("VERI_GH_JSON", raising=False)
    new_text = "The widget has round corners."
    (tmp_path / "REQUIREMENTS.md").write_text("## unit.md\n\n" + HEADER + "| A2 | %s | shape |\n" % ROW_TEXT)
    fake_processes.answers({}, default=(0, "", ""))
    monkeypatch.setattr(importlib.import_module("veri.github"), "gh_issue_comment",
                        lambda number, text: "https://github.test/c/1\n")
    monkeypatch.setattr(importlib.import_module("veri.event"), "append_at",
                        lambda place, event, fields=(), ts=None: 1 if event == "comment" else 0)
    request = importlib.import_module("veri.skill_edit_tracing").TraceRequest("unit.md", [("A2", ROW_TEXT)], [])
    correction = types.SimpleNamespace(row_id="A2", old=ROW_TEXT, new=new_text, why="true of the code")

    returned = importlib.import_module("veri.row_rewording").record(request, "7", correction, lambda: None)

    line = ("skill-edit-step.sh: no-verdict: the row-reworded comment was not confirmed on GitHub or queued; "
            "old: %s new: %s" % (ROW_TEXT, new_text))
    assert (returned, capsys.readouterr().err.splitlines()) == (2, [line])


def test_record_puts_the_new_text_in_the_corrected_rows_requirement_cell_of_the_units_list_and_no_other_line_6665(
        tmp_path, monkeypatch, fake_processes):
    monkeypatch.chdir(tmp_path)
    monkeypatch.delenv("VERI_GH_DRIVER", raising=False)
    monkeypatch.delenv("VERI_GH_JSON", raising=False)
    new_text = "The widget has round corners."
    listed = ("# Requirements\n\n## parts/unit.md\n\n" + HEADER + "| A1 | The widget is blue. | because |\n"
              + "| A2 | %s | shape |\n| A3 | The widget is small. | size |\n\n" % ROW_TEXT
              + "## parts/other.md\n\n" + HEADER + "| A2 | %s | shape |\n" % ROW_TEXT)
    (tmp_path / "parts").mkdir()
    (tmp_path / "parts" / "REQUIREMENTS.md").write_text(listed)
    fake_processes.answers({}, default=(0, "", ""))
    monkeypatch.setattr(importlib.import_module("veri.github"), "gh_issue_comment",
                        lambda number, text: "https://github.test/c/1\n")
    monkeypatch.setattr(importlib.import_module("veri.event"), "append_at",
                        lambda place, event, fields=(), ts=None: 0)
    request = importlib.import_module("veri.skill_edit_tracing").TraceRequest(
        "parts/unit.md", [("A2", ROW_TEXT)], [])
    correction = types.SimpleNamespace(row_id="A2", old=ROW_TEXT, new=new_text, why="true of the code")

    importlib.import_module("veri.row_rewording").record(request, "7", correction, lambda: None)

    assert (tmp_path / "parts" / "REQUIREMENTS.md").read_text() == listed.replace(
        "| A2 | %s |" % ROW_TEXT, "| A2 | %s |" % new_text, 1)


def test_record_returns_2_with_one_no_verdict_line_naming_old_and_new_when_posting_raises_no_answer_6665(
        tmp_path, monkeypatch, capsys, fake_processes):
    monkeypatch.chdir(tmp_path)
    monkeypatch.delenv("VERI_GH_DRIVER", raising=False)
    monkeypatch.delenv("VERI_GH_JSON", raising=False)
    new_text = "The widget has round corners."
    (tmp_path / "REQUIREMENTS.md").write_text("## unit.md\n\n" + HEADER + "| A2 | %s | shape |\n" % ROW_TEXT)
    fake_processes.answers({}, default=(0, "", ""))
    github = importlib.import_module("veri.github")

    def post(number, text):
        raise github.NoAnswer("")

    monkeypatch.setattr(github, "gh_issue_comment", post)
    monkeypatch.setattr(importlib.import_module("veri.github_queue"), "down", lambda top: False)
    monkeypatch.setattr(importlib.import_module("veri.event"), "append_at",
                        lambda place, event, fields=(), ts=None: 0)
    request = importlib.import_module("veri.skill_edit_tracing").TraceRequest("unit.md", [("A2", ROW_TEXT)], [])
    correction = types.SimpleNamespace(row_id="A2", old=ROW_TEXT, new=new_text, why="true of the code")

    returned = importlib.import_module("veri.row_rewording").record(request, "7", correction, lambda: None)

    line = ("skill-edit-step.sh: no-verdict: the row-reworded comment was not confirmed on GitHub or queued; "
            "old: %s new: %s" % (ROW_TEXT, new_text))
    assert (returned, capsys.readouterr().err.splitlines()) == (2, [line])


def test_record_puts_the_row_id_and_new_text_pair_at_the_corrected_pairs_place_in_the_same_rows_list_6665(
        tmp_path, monkeypatch, fake_processes):
    monkeypatch.chdir(tmp_path)
    monkeypatch.delenv("VERI_GH_DRIVER", raising=False)
    monkeypatch.delenv("VERI_GH_JSON", raising=False)
    new_text = "The widget has round corners."
    (tmp_path / "REQUIREMENTS.md").write_text("## unit.md\n\n" + HEADER + "| A2 | %s | shape |\n" % ROW_TEXT)
    fake_processes.answers({}, default=(0, "", ""))
    monkeypatch.setattr(importlib.import_module("veri.github"), "gh_issue_comment",
                        lambda number, text: "https://github.test/c/1\n")
    monkeypatch.setattr(importlib.import_module("veri.event"), "append_at",
                        lambda place, event, fields=(), ts=None: 0)
    rows = [("A1", "The widget is blue."), ("A2", ROW_TEXT), ("A3", "The widget is small.")]
    request = importlib.import_module("veri.skill_edit_tracing").TraceRequest("unit.md", rows, [])
    correction = types.SimpleNamespace(row_id="A2", old=ROW_TEXT, new=new_text, why="true of the code")

    importlib.import_module("veri.row_rewording").record(request, "7", correction, lambda: None)

    assert (request.rows is rows, rows) == (
        True, [("A1", "The widget is blue."), ("A2", new_text), ("A3", "The widget is small.")])
