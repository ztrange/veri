"""In-process cases for two UNTRACED issue rows corrected in one skill-edit-step.sh step."""
import importlib
import json
import pathlib

from skill_edit_reword_support import HEADER, ROW_TEXT, _launched_by_the_step


def test_each_issue_body_write_of_two_corrected_rows_holds_the_new_text_so_far_and_the_old_later_text_6608(
        tmp_path, monkeypatch, run_cli, fake_processes):
    monkeypatch.delenv("VERI_GH_DRIVER", raising=False)
    monkeypatch.delenv("VERI_GH_JSON", raising=False)
    second_text = "The widget is light."
    new_texts = ("The widget has round corners.", "The widget weighs a gram.")
    body = ("## Requirements\n\n### unit.md\n\n" + HEADER + "| A1 | The widget is blue. | because |\n"
            + "| A2 | %s | shape |\n| A3 | %s | mass |\n" % (ROW_TEXT, second_text))
    written = []

    def patch(line, **kwargs):
        source = next(arg for arg in processes.argvs[-1] if arg.startswith("body=@"))
        written.append(pathlib.Path(source[len("body=@"):]).read_text())
        return 0, "{}", ""

    processes = fake_processes.answers(
        {"gh api repos/{owner}/{repo}/issues/7":
             lambda line, **kw: (0, json.dumps({"body": written[-1] if written else body}), ""),
         "gh api -X PATCH repos/{owner}/{repo}/issues/7": patch}, default=(0, "", ""))

    _launched_by_the_step(tmp_path, monkeypatch, run_cli, body,
                          {"develop-row": ["ROW A2 " + new_texts[0], "ROW A3 " + new_texts[1]],
                           "verify-row": "PASS true of the code"}, untraced="A2 A3")

    first = body.replace(ROW_TEXT, new_texts[0])
    assert written == [first, first.replace(second_text, new_texts[1])]


def test_two_untraced_rows_where_only_the_first_can_be_corrected_exit_1_and_change_nothing_6608(
        tmp_path, monkeypatch, run_cli, fake_processes):
    monkeypatch.delenv("VERI_GH_DRIVER", raising=False)
    monkeypatch.delenv("VERI_GH_JSON", raising=False)
    second_text = "The widget is light."
    body = ("## Requirements\n\n### unit.md\n\n" + HEADER + "| A1 | The widget is blue. | because |\n"
            + "| A2 | %s | shape |\n| A3 | %s | mass |\n" % (ROW_TEXT, second_text))
    spec = tmp_path / ".tdd" / "issue-7-spec.md"
    spec.parent.mkdir()
    spec.write_text(body)
    written, posted, events, ran = [], [], [], []

    def patch(line, **kwargs):
        written.append(line)
        return 0, "{}", ""

    def comment_on_github(number, text):
        posted.append(text)
        return "https://github.test/c/1\n"

    fake_processes.answers({"gh api repos/{owner}/{repo}/issues/7": (0, json.dumps({"body": body}), ""),
                            "gh api -X PATCH repos/{owner}/{repo}/issues/7": patch}, default=(0, "", ""))
    monkeypatch.setattr(importlib.import_module("veri.comment").github, "gh_issue_comment", comment_on_github)

    _launched_by_the_step(tmp_path, monkeypatch, run_cli, body,
                          {"develop-row": ["ROW A2 The widget has round corners.",
                                           "CANNOT A3 no true text keeps the ask"],
                           "verify-row": "PASS true of the code"}, ran, events=events, untraced="A2 A3")

    code, _, err = ran
    copies = [(tmp_path / "issue-7-body").read_text(), spec.read_text(), (tmp_path / "REQUIREMENTS.md").read_text()]
    assert (code, written, posted, [name for name, _ in events if name == "row-reworded"], copies) == (
        1, [], [], [], [body, body, "## unit.md\n\n" + HEADER + "| A1 | The widget is blue. | because |\n"]), err


def test_two_passed_rows_with_the_second_gone_from_github_exit_1_and_change_nothing_6608(
        tmp_path, monkeypatch, run_cli, fake_processes):
    monkeypatch.delenv("VERI_GH_DRIVER", raising=False)
    monkeypatch.delenv("VERI_GH_JSON", raising=False)
    second_text = "The widget is light."
    body = ("## Requirements\n\n### unit.md\n\n" + HEADER + "| A1 | The widget is blue. | because |\n"
            + "| A2 | %s | shape |\n| A3 | %s | mass |\n" % (ROW_TEXT, second_text))
    spec = tmp_path / ".tdd" / "issue-7-spec.md"
    spec.parent.mkdir()
    spec.write_text(body)
    edited = body.replace(second_text, "The widget is heavy.")
    written, posted, events, ran = [], [], [], []

    def patch(line, **kwargs):
        source = next(arg for arg in processes.argvs[-1] if arg.startswith("body=@"))
        written.append(pathlib.Path(source[len("body=@"):]).read_text())
        return 0, "{}", ""

    def comment_on_github(number, text):
        posted.append(text)
        return "https://github.test/c/1\n"

    processes = fake_processes.answers(
        {"gh api repos/{owner}/{repo}/issues/7":
             lambda line, **kw: (0, json.dumps({"body": written[-1] if written else edited}), ""),
         "gh api -X PATCH repos/{owner}/{repo}/issues/7": patch}, default=(0, "", ""))
    monkeypatch.setattr(importlib.import_module("veri.comment").github, "gh_issue_comment", comment_on_github)

    _launched_by_the_step(tmp_path, monkeypatch, run_cli, body,
                          {"develop-row": ["ROW A2 The widget has round corners.",
                                           "ROW A3 The widget weighs a gram."],
                           "verify-row": "PASS true of the code"}, ran, events=events, untraced="A2 A3")

    code, _, err = ran
    said = any(line.startswith("skill-edit-step.sh: row-untraced:") for line in err.split("\n"))
    copies = [(tmp_path / "issue-7-body").read_text(), spec.read_text(), (tmp_path / "REQUIREMENTS.md").read_text()]
    assert (code, said, written, posted, [name for name, _ in events if name == "row-reworded"], copies) == (
        1, True, [], [], [], [body, body, "## unit.md\n\n" + HEADER + "| A1 | The widget is blue. | because |\n"]), err


def test_two_passed_rows_each_reach_the_body_file_spec_and_list_with_their_own_event_and_comment_6608(
        tmp_path, monkeypatch, run_cli, fake_processes):
    monkeypatch.delenv("VERI_GH_DRIVER", raising=False)
    monkeypatch.delenv("VERI_GH_JSON", raising=False)
    monkeypatch.setenv("VERI_EVENT_STRICT", "1")
    second_text = "The widget is light."
    new_texts = ("The widget has round corners.", "The widget weighs a gram.")
    body = ("## Requirements\n\n### unit.md\n\n" + HEADER + "| A1 | The widget is blue. | because |\n"
            + "| A2 | %s | shape |\n| A3 | %s | mass |\n" % (ROW_TEXT, second_text))
    spec = tmp_path / ".tdd" / "issue-7-spec.md"
    spec.parent.mkdir()
    spec.write_text(body)
    on_github, posted = [body], []

    def patch(line, **kwargs):
        source = next(arg for arg in processes.argvs[-1] if arg.startswith("body=@"))
        on_github.append(pathlib.Path(source[len("body=@"):]).read_text())
        return 0, "{}", ""

    def comment_on_github(number, text):
        posted.append(text)
        return "https://github.test/c/1\n"

    processes = fake_processes.answers(
        {"gh api repos/{owner}/{repo}/issues/7": lambda line, **kw: (0, json.dumps({"body": on_github[-1]}), ""),
         "gh api -X PATCH repos/{owner}/{repo}/issues/7": patch}, default=(0, "", ""))
    monkeypatch.setattr(importlib.import_module("veri.comment").github, "gh_issue_comment", comment_on_github)

    _launched_by_the_step(tmp_path, monkeypatch, run_cli, body,
                          {"develop-row": ["ROW A2 " + new_texts[0], "ROW A3 " + new_texts[1]],
                           "verify-row": "PASS true of the code"}, untraced="A2 A3", journal=True)

    corrected = body.replace(ROW_TEXT, new_texts[0]).replace(second_text, new_texts[1])
    listed = (tmp_path / "REQUIREMENTS.md").read_text()
    log = tmp_path / ".tdd" / "events.jsonl"
    lines = [json.loads(line) for line in log.read_text().splitlines()] if log.exists() else []
    events = [(line.get("id"), line.get("old"), line.get("new")) for line in lines if line["event"] == "row-reworded"]
    rows = (("A2", ROW_TEXT, new_texts[0]), ("A3", second_text, new_texts[1]))
    assert ((tmp_path / "issue-7-body").read_text(), spec.read_text(),
            ["| %s | %s |" % (row_id, new) in listed for row_id, _, new in rows],
            events,
            [[row_id for row_id, old, new in rows if all(part in text for part in (row_id, old, new))]
             for text in posted]) == (corrected, corrected, [True, True], list(rows), [["A2"], ["A3"]])
