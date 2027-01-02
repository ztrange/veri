"""In-process cases for the issue body skill-edit-step.sh writes to GitHub and its copies on a corrected row."""
import json
import pathlib

import pytest
from skill_edit_reword_support import HEADER, ROW_TEXT, _launched_by_the_step


@pytest.mark.parametrize("newline", ["\n", "\r\n"], ids=["lf", "crlf"])
def test_a_pass_answer_of_verify_row_writes_the_github_body_read_again_with_only_the_row_cell_replaced_6608(
        tmp_path, monkeypatch, run_cli, fake_processes, newline):
    monkeypatch.delenv("VERI_GH_DRIVER", raising=False)
    monkeypatch.delenv("VERI_GH_JSON", raising=False)
    new_text = "The widget has round corners."
    body = newline.join(["## Problem", "", ROW_TEXT, "", "## Requirements", "", "### unit.md", "",
                         "| ID | Requirement | Why |", "|---|---|---|", "| A1 | The widget is blue. | because |",
                         "| A2 | %s |   shape   |" % ROW_TEXT])
    later = body + newline.join(["", "", "## Notes", "", "Added while the row was checked."])
    written = []

    def read(line, **kwargs):
        on_github = later if (tmp_path / ".tdd" / "verify-row.log").exists() else body
        return 0, json.dumps({"body": on_github}), ""

    def patch(line, **kwargs):
        source = next(arg for arg in processes.argvs[-1] if arg.startswith("body=@"))
        written.append(pathlib.Path(source[len("body=@"):]).read_bytes())
        return 0, "{}", ""

    processes = fake_processes.answers({"gh api repos/{owner}/{repo}/issues/7": read,
                                        "gh api -X PATCH repos/{owner}/{repo}/issues/7": patch},
                                       default=(0, "", ""))

    _launched_by_the_step(tmp_path, monkeypatch, run_cli, body,
                          {"develop-row": "ROW A2 " + new_text, "verify-row": "PASS true of the code"})

    assert written == [later.replace("| A2 | %s |" % ROW_TEXT, "| A2 | %s |" % new_text).encode()]


@pytest.mark.parametrize("old, why, sibling, other", [
    (ROW_TEXT, ROW_TEXT, "The widget is small.", "The knob is round."),
    (ROW_TEXT, "shape", ROW_TEXT, "The knob is round."),
    (ROW_TEXT, "shape", "The widget is small.", ROW_TEXT),
    (r"The widget is round \| oval.", "shape", "The widget is small.", "The knob is round."),
], ids=["why_repeats_old_text", "sibling_row_holds_old_text", "other_unit_row_holds_old_text", "escaped_pipe"])
def test_a_pass_answer_of_verify_row_changes_only_that_rows_requirement_cell_6608(
        tmp_path, monkeypatch, run_cli, fake_processes, old, why, sibling, other):
    monkeypatch.delenv("VERI_GH_DRIVER", raising=False)
    monkeypatch.delenv("VERI_GH_JSON", raising=False)
    new_text = "The widget has round corners."
    target = "| A2 | %s | %s |" % (old, why)
    body = "\n".join(["## Requirements", "", "### unit.md", "", HEADER + "| A1 | The widget is blue. | because |",
                      target, "| A3 | %s | copy |" % sibling, "", "### other.md (new)", "",
                      HEADER + "| B1 | %s | knob |" % other])
    written = []

    def patch(line, **kwargs):
        source = next(arg for arg in processes.argvs[-1] if arg.startswith("body=@"))
        written.append(pathlib.Path(source[len("body=@"):]).read_text())
        return 0, "{}", ""

    processes = fake_processes.answers(
        {"gh api repos/{owner}/{repo}/issues/7": (0, json.dumps({"body": body}), ""),
         "gh api -X PATCH repos/{owner}/{repo}/issues/7": patch}, default=(0, "", ""))

    _launched_by_the_step(tmp_path, monkeypatch, run_cli, body,
                          {"develop-row": "ROW A2 " + new_text, "verify-row": "PASS true of the code"})

    assert written == [body.replace(target, "| A2 | %s | %s |" % (new_text, why))]


@pytest.mark.parametrize("was, now", [
    ("| A2 |", "| A9 |"),
    (ROW_TEXT, "The widget is oval."),
    ("| shape |", "| outline |"),
    ("| A2 | %s | shape |\n" % ROW_TEXT, ""),
    ("| A2 | %s | shape |\n" % ROW_TEXT,
     "\n### other.md\n\n" + HEADER + "| A2 | %s | shape |\n" % ROW_TEXT),
], ids=["id_edited", "requirement_edited", "why_edited", "row_gone", "row_under_another_heading"])
def test_a_pass_answer_of_verify_row_on_a_row_github_no_longer_holds_writes_nothing_and_exits_1_6608(
        tmp_path, monkeypatch, run_cli, fake_processes, was, now):
    monkeypatch.delenv("VERI_GH_DRIVER", raising=False)
    monkeypatch.delenv("VERI_GH_JSON", raising=False)
    body = ("## Requirements\n\n### unit.md\n\n" + HEADER
            + "| A1 | The widget is blue. | because |\n| A2 | %s | shape |\n" % ROW_TEXT)
    written, ran = [], []

    def patch(line, **kwargs):
        written.append(line)
        return 0, "{}", ""

    fake_processes.answers(
        {"gh api repos/{owner}/{repo}/issues/7": (0, json.dumps({"body": body.replace(was, now)}), ""),
         "gh api -X PATCH repos/{owner}/{repo}/issues/7": patch}, default=(0, "", ""))

    _launched_by_the_step(tmp_path, monkeypatch, run_cli, body,
                          {"develop-row": "ROW A2 The widget has round corners.",
                           "verify-row": "PASS true of the code"}, ran)

    code, _, err = ran
    said = any(line.startswith("skill-edit-step.sh: row-untraced:") and "GitHub" in line
               for line in err.split("\n"))
    assert (code, len(written), said) == (1, 0, True), err


@pytest.mark.parametrize("failing", ["read", "write"])
def test_no_answer_from_github_to_the_body_read_or_write_exits_2_with_a_no_verdict_line_and_keeps_the_copies_6608(
        tmp_path, monkeypatch, run_cli, fake_processes, failing):
    monkeypatch.delenv("VERI_GH_DRIVER", raising=False)
    monkeypatch.delenv("VERI_GH_JSON", raising=False)
    body = ("## Requirements\n\n### unit.md\n\n" + HEADER
            + "| A1 | The widget is blue. | because |\n| A2 | %s | shape |\n" % ROW_TEXT)
    spec = tmp_path / ".tdd" / "issue-7-spec.md"
    spec.parent.mkdir()
    spec.write_text(body)
    no_answer = (1, "", "gh: Bad Gateway (HTTP 502)\n")
    answered = {"read": (0, json.dumps({"body": body}), ""), "write": (0, "{}", ""), failing: no_answer}
    fake_processes.answers({"gh api repos/{owner}/{repo}/issues/7": answered["read"],
                            "gh api -X PATCH repos/{owner}/{repo}/issues/7": answered["write"]},
                           default=(0, "", ""))
    ran = []

    _launched_by_the_step(tmp_path, monkeypatch, run_cli, body,
                          {"develop-row": "ROW A2 The widget has round corners.",
                           "verify-row": "PASS true of the code"}, ran)

    code, _, err = ran
    said = any(line.startswith("skill-edit-step.sh: no-verdict:") for line in err.split("\n"))
    assert (code, said, (tmp_path / "issue-7-body").read_text(), spec.read_text()) == (2, True, body, body), err


@pytest.mark.parametrize("rows, target, named", [
    (["| A<next> | The widget is small. | size |", "| A<next> | %s | shape |" % ROW_TEXT], 1, "A3"),
    (["| A1<reword> | %s | shape |" % ROW_TEXT], 0, "A1"),
], ids=["next", "reword"])
def test_a_pass_answer_of_verify_row_replaces_a_next_or_reword_row_and_keeps_its_id_cell_6608(
        tmp_path, monkeypatch, run_cli, fake_processes, rows, target, named):
    monkeypatch.delenv("VERI_GH_DRIVER", raising=False)
    monkeypatch.delenv("VERI_GH_JSON", raising=False)
    new_text = "The widget has round corners."
    body = "## Requirements\n\n### unit.md\n\n" + HEADER + "\n".join(rows) + "\n"
    written = []

    def patch(line, **kwargs):
        source = next(arg for arg in processes.argvs[-1] if arg.startswith("body=@"))
        written.append(pathlib.Path(source[len("body=@"):]).read_text())
        return 0, "{}", ""

    processes = fake_processes.answers(
        {"gh api repos/{owner}/{repo}/issues/7": (0, json.dumps({"body": body}), ""),
         "gh api -X PATCH repos/{owner}/{repo}/issues/7": patch}, default=(0, "", ""))

    _launched_by_the_step(tmp_path, monkeypatch, run_cli, body,
                          {"develop-row": "ROW %s %s" % (named, new_text), "verify-row": "PASS true of the code"},
                          untraced=named)

    assert written == [body.replace(rows[target], rows[target].replace(ROW_TEXT, new_text))]


def test_a_pass_on_the_second_of_two_rows_with_the_same_requirement_text_replaces_the_row_with_the_untraced_id_6608(
        tmp_path, monkeypatch, run_cli, fake_processes):
    monkeypatch.delenv("VERI_GH_DRIVER", raising=False)
    monkeypatch.delenv("VERI_GH_JSON", raising=False)
    new_text = "The widget has round corners."
    target = "| A2 | %s | shape |" % ROW_TEXT
    body = ("## Requirements\n\n### unit.md\n\n" + HEADER + "| A1 | The widget is blue. | because |\n"
            + "| A3 | %s | copy |\n" % ROW_TEXT + target + "\n")
    written = []

    def patch(line, **kwargs):
        source = next(arg for arg in processes.argvs[-1] if arg.startswith("body=@"))
        written.append(pathlib.Path(source[len("body=@"):]).read_text())
        return 0, "{}", ""

    processes = fake_processes.answers(
        {"gh api repos/{owner}/{repo}/issues/7": (0, json.dumps({"body": body}), ""),
         "gh api -X PATCH repos/{owner}/{repo}/issues/7": patch}, default=(0, "", ""))

    _launched_by_the_step(tmp_path, monkeypatch, run_cli, body,
                          {"develop-row": "ROW A2 " + new_text, "verify-row": "PASS true of the code"})

    assert written == [body.replace(target, "| A2 | %s | shape |" % new_text)]


def test_a_pass_answer_of_verify_row_writes_a_pipe_of_the_new_text_escaped_6608(
        tmp_path, monkeypatch, run_cli, fake_processes):
    monkeypatch.delenv("VERI_GH_DRIVER", raising=False)
    monkeypatch.delenv("VERI_GH_JSON", raising=False)
    target = "| A2 | %s | shape |" % ROW_TEXT
    body = "## Requirements\n\n### unit.md\n\n" + HEADER + "| A1 | The widget is blue. | because |\n" + target + "\n"
    written = []

    def patch(line, **kwargs):
        source = next(arg for arg in processes.argvs[-1] if arg.startswith("body=@"))
        written.append(pathlib.Path(source[len("body=@"):]).read_text())
        return 0, "{}", ""

    processes = fake_processes.answers(
        {"gh api repos/{owner}/{repo}/issues/7": (0, json.dumps({"body": body}), ""),
         "gh api -X PATCH repos/{owner}/{repo}/issues/7": patch}, default=(0, "", ""))

    _launched_by_the_step(tmp_path, monkeypatch, run_cli, body,
                          {"develop-row": "ROW A2 The widget is round | oval.", "verify-row": "PASS true of the code"})

    assert written == [body.replace(target, r"| A2 | The widget is round \| oval. | shape |")]


def test_a_pass_answer_of_verify_row_replaces_only_the_row_cell_in_the_issue_body_file_6608(
        tmp_path, monkeypatch, run_cli, fake_processes):
    monkeypatch.delenv("VERI_GH_DRIVER", raising=False)
    monkeypatch.delenv("VERI_GH_JSON", raising=False)
    new_text = "The widget has round corners."
    body = "\r\n".join(["## Problem", "", ROW_TEXT, "", "## Requirements", "", "### unit.md", "",
                        "| ID | Requirement | Why |", "|---|---|---|", "| A1 | The widget is blue. | because |",
                        "| A2 | %s |   shape   |" % ROW_TEXT, ""])
    on_github = body + "\r\n## Notes\r\n\r\nOnly on GitHub.\r\n"
    fake_processes.answers({"gh api repos/{owner}/{repo}/issues/7": (0, json.dumps({"body": on_github}), ""),
                            "gh api -X PATCH repos/{owner}/{repo}/issues/7": (0, "{}", "")},
                           default=(0, "", ""))

    _launched_by_the_step(tmp_path, monkeypatch, run_cli, body,
                          {"develop-row": "ROW A2 " + new_text, "verify-row": "PASS true of the code"})

    assert (tmp_path / "issue-7-body").read_bytes() == body.replace(
        "| A2 | %s |" % ROW_TEXT, "| A2 | %s |" % new_text).encode()


def test_a_pass_answer_of_verify_row_replaces_only_the_row_cell_in_the_captured_spec_6608(
        tmp_path, monkeypatch, run_cli, fake_processes):
    monkeypatch.delenv("VERI_GH_DRIVER", raising=False)
    monkeypatch.delenv("VERI_GH_JSON", raising=False)
    new_text = "The widget has round corners."
    body = "\r\n".join(["## Problem", "", ROW_TEXT, "", "## Requirements", "", "### unit.md", "",
                        "| ID | Requirement | Why |", "|---|---|---|", "| A1 | The widget is blue. | because |",
                        "| A2 | %s |   shape   |" % ROW_TEXT])
    captured = body + "\n\n## Bug\n\n- What happened\n"
    spec = tmp_path / ".tdd" / "issue-7-spec.md"
    spec.parent.mkdir()
    spec.write_bytes(captured.encode())
    fake_processes.answers({"gh api repos/{owner}/{repo}/issues/7": (0, json.dumps({"body": body}), ""),
                            "gh api -X PATCH repos/{owner}/{repo}/issues/7": (0, "{}", "")},
                           default=(0, "", ""))

    _launched_by_the_step(tmp_path, monkeypatch, run_cli, body,
                          {"develop-row": "ROW A2 " + new_text, "verify-row": "PASS true of the code"})

    assert spec.read_bytes() == captured.replace("| A2 | %s |" % ROW_TEXT, "| A2 | %s |" % new_text).encode()


def test_a_pass_on_a_row_under_a_new_unit_heading_replaces_that_row_on_github_6608(
        tmp_path, monkeypatch, run_cli, fake_processes):
    monkeypatch.delenv("VERI_GH_DRIVER", raising=False)
    monkeypatch.delenv("VERI_GH_JSON", raising=False)
    new_text = "The widget has round corners."
    body = ("## Requirements\n\n### unit.md (new)\n\n" + HEADER
            + "| A1 | The widget is blue. | because |\n| A2 | %s | shape |\n" % ROW_TEXT)
    written = []

    def patch(line, **kwargs):
        source = next(arg for arg in processes.argvs[-1] if arg.startswith("body=@"))
        written.append(pathlib.Path(source[len("body=@"):]).read_text())
        return 0, "{}", ""

    processes = fake_processes.answers(
        {"gh api repos/{owner}/{repo}/issues/7": (0, json.dumps({"body": body}), ""),
         "gh api -X PATCH repos/{owner}/{repo}/issues/7": patch}, default=(0, "", ""))

    _launched_by_the_step(tmp_path, monkeypatch, run_cli, body,
                          {"develop-row": "ROW A2 " + new_text, "verify-row": "PASS true of the code"})

    assert written == [body.replace(ROW_TEXT, new_text)]
