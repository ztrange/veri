"""In-process cases for veri/refactor_candidates.py: a leftover row of an idea already applied or step-failed."""
import importlib

import pytest
from veri import github_issues


@pytest.fixture
def github():
    return importlib.import_module("veri.github")


@pytest.mark.parametrize("kind,filed_as", [
    ("not-done | no-progress | ", "- no-progress | "),
    ("- out-of-bounds | ", "- out-of-bounds | "),
], ids=["not-done", "out-of-bounds"])
def test_6235_a_leftover_row_of_an_idea_recorded_applied_in_other_words_is_not_filed_and_another_is(
        kind, filed_as, tmp_path, monkeypatch, github, fake_processes, run_cli):
    bodies = []
    fake_processes.answers({"git": lambda line, **kwargs: (0, "src/a.py\0src/b.py\0src/c.py\0src/e.py\0", "")})
    monkeypatch.setattr(github_issues, "gh_issue_list", lambda *args: "[]")
    monkeypatch.setattr(github, "gh_issue_create", lambda title, body: bodies.append(body) or "https://x/issues/77\n")
    monkeypatch.setattr(github, "gh_issue_add_label", lambda number, label: None)
    other = "Duplicated Code: `src/c.py` and `src/e.py` — `read_fields` is written twice"
    owed = tmp_path / "owed.md"
    owed.write_text(
        "applied | abc1234 | Duplicated Code: `src/a.py` and `src/b.py` — `parse_header` is written twice"
        "\trefactor: extract parse_header\n"
        + kind + "Duplicated Code: `a.py` and `b.py` — both hold `parse_header`\n"
        + kind + other + "\n")
    refactor_candidates = importlib.import_module("veri.refactor_candidates")

    code, _, err = run_cli(refactor_candidates, ["42", str(owed)], cwd=tmp_path)

    assert (code, [line for body in bodies for line in body.split("\n") if line.startswith("- ")]) == (
        0, [filed_as + other]), err


def test_6235_a_leftover_row_of_an_idea_recorded_step_failed_is_not_filed_and_the_step_failed_row_is(
        tmp_path, monkeypatch, github, fake_processes, run_cli):
    bodies = []
    fake_processes.answers({"git": lambda line, **kwargs: (0, "src/a.py\0src/b.py\0src/c.py\0src/e.py\0", "")})
    monkeypatch.setattr(github_issues, "gh_issue_list", lambda *args: "[]")
    monkeypatch.setattr(github, "gh_issue_create", lambda title, body: bodies.append(body) or "https://x/issues/77\n")
    monkeypatch.setattr(github, "gh_issue_add_label", lambda number, label: None)
    failed = "Duplicated Code: `src/a.py` and `src/b.py` — `parse_header` is written twice"
    other = "Duplicated Code: `src/c.py` and `src/e.py` — `read_fields` is written twice"
    owed = tmp_path / "owed.md"
    owed.write_text(
        "not-done | no-progress | Duplicated Code: `src/a.py` and `src/b.py` — both hold `parse_header`\n"
        "not-done | step-failed | " + failed + "\n"
        "- out-of-bounds | Duplicated Code: `src/b.py` and `src/a.py` — merge the two `parse_header`\n"
        "- out-of-bounds | " + other + "\n")
    refactor_candidates = importlib.import_module("veri.refactor_candidates")

    code, _, err = run_cli(refactor_candidates, ["42", str(owed)], cwd=tmp_path)

    assert (code, [line for body in bodies for line in body.split("\n") if line.startswith("- ")]) == (
        0, ["- step-failed | " + failed, "- out-of-bounds | " + other]), err


def test_6235_when_every_row_is_an_applied_idea_the_runs_own_issue_body_becomes_one_line_saying_so(
        tmp_path, monkeypatch, github, fake_processes, run_cli):
    import json
    listed = [{"number": 5, "title": "Refactor candidates left by #42", "url": "https://x/issues/5",
               "body": "## src\n- no-progress | Duplicated Code: `a.py` and `b.py` — both hold `parse_header`\n"}]
    edited = []
    fake_processes.answers({"git": lambda line, **kwargs: (0, "src/a.py\0src/b.py\0", "")})
    monkeypatch.setattr(github_issues, "gh_issue_list", lambda *args: json.dumps(listed))

    def edit(number, body_file):
        with open(body_file) as handle:
            edited.append((str(number), [line for line in handle.read().split("\n") if line.strip()]))

    monkeypatch.setattr(github, "gh_issue_edit", edit)
    owed = tmp_path / "owed.md"
    owed.write_text(
        "applied | abc1234 | Duplicated Code: `src/a.py` and `src/b.py` — `parse_header` is written twice"
        "\trefactor: extract parse_header\n"
        "not-done | no-progress | Duplicated Code: `a.py` and `b.py` — both hold `parse_header`\n")
    refactor_candidates = importlib.import_module("veri.refactor_candidates")

    code, _, err = run_cli(refactor_candidates, ["42", str(owed)], cwd=tmp_path)

    assert (code, [(number, len(lines)) for number, lines in edited]) == (3, [("5", 1)]), err
    line = edited[0][1][0]
    assert "applied" in line and "listed in" not in line and not line.startswith("- ")
