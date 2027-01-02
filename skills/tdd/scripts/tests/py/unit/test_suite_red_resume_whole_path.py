"""In-process cases for the insert verb of veri/suite_red_resume.py naming a listed unit only as a whole path."""
import importlib
import json

import pytest


def test_insert_names_the_listed_unit_the_red_line_names_as_a_whole_path_not_one_inside_a_longer_path_5244(run_cli, tmp_path, monkeypatch):
    module = importlib.import_module("veri.suite_red_resume")
    units = ["README.md", "skills/tdd/scripts/tests/py/README.md"]
    for name in ("requirements", "veri.requirements"):
        required = importlib.import_module(name)
        monkeypatch.setattr(required, "lists", lambda path="REQUIREMENTS.md": [path])
        monkeypatch.setattr(required, "listed_units", lambda path: units)
    (tmp_path / "events.jsonl").write_text(json.dumps({"event": "bail", "cause": "suite-red"}) + "\n")
    ledger = tmp_path / "issue-7.md"
    ledger.write_text("# Plan for #7\n\n- [x] a ⟦criterion 1⟧\n")
    branch = tmp_path / "branch-red"
    branch.write_text("skills/tdd/scripts/tests/py/README.md — prose-owed: owes a grade\n")

    code, _, _ = run_cli(module, ["insert", str(ledger), str(branch)])

    steps = [line for line in ledger.read_text().split("\n") if line.startswith("- [ ]")]
    assert code == 0 and len(steps) == 1
    assert steps[0].startswith("- [ ] fix the full-suite failure by editing `skills/tdd/scripts/tests/py/README.md`: ")


def test_insert_still_names_the_root_readme_when_the_red_line_names_it_while_a_longer_listed_path_ends_in_it_5244(run_cli, tmp_path, monkeypatch):
    module = importlib.import_module("veri.suite_red_resume")
    units = ["README.md", "skills/tdd/scripts/tests/py/README.md"]
    for name in ("requirements", "veri.requirements"):
        required = importlib.import_module(name)
        monkeypatch.setattr(required, "lists", lambda path="REQUIREMENTS.md": [path])
        monkeypatch.setattr(required, "listed_units", lambda path: units)
    (tmp_path / "events.jsonl").write_text(json.dumps({"event": "bail", "cause": "suite-red"}) + "\n")
    ledger = tmp_path / "issue-7.md"
    ledger.write_text("# Plan for #7\n\n- [x] a ⟦criterion 1⟧\n")
    branch = tmp_path / "branch-red"
    branch.write_text("README.md — prose-owed: owes a grade\n")

    code, _, _ = run_cli(module, ["insert", str(ledger), str(branch)])

    steps = [line for line in ledger.read_text().split("\n") if line.startswith("- [ ]")]
    assert code == 0 and len(steps) == 1
    assert steps[0].startswith("- [ ] fix the full-suite failure by editing `README.md`: ")


def test_insert_adds_the_root_readme_step_when_the_pending_skill_edit_step_names_only_a_longer_path_ending_in_it_5244(run_cli, tmp_path, monkeypatch):
    module = importlib.import_module("veri.suite_red_resume")
    units = ["README.md", "skills/tdd/scripts/tests/py/README.md"]
    for name in ("requirements", "veri.requirements"):
        required = importlib.import_module(name)
        monkeypatch.setattr(required, "lists", lambda path="REQUIREMENTS.md": [path])
        monkeypatch.setattr(required, "listed_units", lambda path: units)
    (tmp_path / "events.jsonl").write_text(json.dumps({"event": "bail", "cause": "suite-red"}) + "\n")
    ledger = tmp_path / "issue-7.md"
    pending = "- [ ] fix the full-suite failure by editing `skills/tdd/scripts/tests/py/README.md`: x ⟦skill-edit⟧"
    ledger.write_text(f"# Plan for #7\n\n- [x] a ⟦criterion 1⟧\n{pending}\n")
    branch = tmp_path / "branch-red"
    branch.write_text("README.md — prose-owed: owes a grade\n")

    code, _, _ = run_cli(module, ["insert", str(ledger), str(branch)])

    steps = [line for line in ledger.read_text().split("\n") if line.startswith("- [ ]")]
    assert code == 0 and len(steps) == 2
    assert steps[0].startswith("- [ ] fix the full-suite failure by editing `README.md`: ") and steps[1] == pending


def test_insert_pins_the_stale_graded_unit_a_grade_suite_red_names_as_a_whole_path_not_one_it_ends_in_5244(run_cli, tmp_path, monkeypatch):
    module = importlib.import_module("veri.suite_red_resume")
    units = ["README.md", "skills/tdd/scripts/tests/py/README.md"]
    for name in ("prose_owed", "veri.prose_owed"):
        monkeypatch.setattr(importlib.import_module(name), "owed_listed", lambda path="REQUIREMENTS.md": ([("REQUIREMENTS.md", u) for u in units], []))
    (tmp_path / "events.jsonl").write_text(json.dumps({"event": "bail", "cause": "suite-red"}) + "\n")
    ledger = tmp_path / "issue-7.md"
    ledger.write_text("# Plan for #7\n\n- [x] a ⟦criterion 1⟧\n")
    branch = tmp_path / "branch-red"
    branch.write_text("test_prd_015_prose_signed.py — FAIL skills/tdd/scripts/tests/py/README.md synopsis\n")

    code, _, _ = run_cli(module, ["insert", str(ledger), str(branch)])

    steps = [line for line in ledger.read_text().split("\n") if line.startswith("- [ ]")]
    assert code == 0 and len(steps) == 1
    assert steps[0].startswith("- [ ] fix the full-suite failure by editing `skills/tdd/scripts/tests/py/README.md`: ")


def test_insert_leaves_the_ledger_when_the_red_and_the_pending_skill_edit_step_name_only_a_longer_path_ending_in_a_listed_unit_5244(run_cli, tmp_path, monkeypatch):
    module = importlib.import_module("veri.suite_red_resume")
    units = ["README.md", "skills/tdd/scripts/tests/py/README.md"]
    for name in ("requirements", "veri.requirements"):
        required = importlib.import_module(name)
        monkeypatch.setattr(required, "lists", lambda path="REQUIREMENTS.md": [path])
        monkeypatch.setattr(required, "listed_units", lambda path: units)
    (tmp_path / "events.jsonl").write_text(json.dumps({"event": "bail", "cause": "suite-red"}) + "\n")
    ledger = tmp_path / "issue-7.md"
    text = "# Plan for #7\n\n- [x] a ⟦criterion 1⟧\n- [ ] fix the full-suite failure by editing `skills/tdd/scripts/tests/py/README.md`: x ⟦skill-edit⟧\n"
    ledger.write_text(text)
    branch = tmp_path / "branch-red"
    branch.write_text("skills/tdd/scripts/tests/py/README.md — prose-owed: owes a grade\n")

    code, _, _ = run_cli(module, ["insert", str(ledger), str(branch)])

    assert code == 0 and ledger.read_text() == text


def test_insert_exit_2_names_only_the_separated_skill_edit_step_naming_the_unit_as_a_whole_path_5244(run_cli, tmp_path, monkeypatch):
    module = importlib.import_module("veri.suite_red_resume")
    units = ["README.md", "skills/tdd/scripts/tests/py/README.md"]
    for name in ("requirements", "veri.requirements"):
        required = importlib.import_module(name)
        monkeypatch.setattr(required, "lists", lambda path="REQUIREMENTS.md": [path])
        monkeypatch.setattr(required, "listed_units", lambda path: units)
    (tmp_path / "events.jsonl").write_text(json.dumps({"event": "bail", "cause": "suite-red"}) + "\n")
    ledger = tmp_path / "issue-7.md"
    text = ("# Plan for #7\n\n- [x] a ⟦criterion 1⟧\n- [ ] b ⟦criterion 2⟧\n- [ ] ⟦skill-edit⟧ sign `README.md`\n"
            "- [ ] ⟦skill-edit⟧ sign `skills/tdd/scripts/tests/py/README.md`\n")
    ledger.write_text(text)
    branch = tmp_path / "branch-red"
    branch.write_text("README.md — prose-owed: owes a grade\n")

    code, _, err = run_cli(module, ["insert", str(ledger), str(branch)])

    assert code == 2 and ledger.read_text() == text
    assert "sign `README.md`" in err and "tests/py/README.md" not in err


@pytest.mark.parametrize("red, units, named", [
    ("skills/tdd/SKILL.md#Inputs — prose-owed: owes a grade", ["skills/tdd/SKILL.md", "skills/tdd/SKILL.md#Inputs"], "skills/tdd/SKILL.md#Inputs"),
    ("skills/tdd/SKILL.md#Inputs — prose-owed: owes a grade", ["skills/tdd/SKILL.md#Inputs", "skills/tdd/SKILL.md"], "skills/tdd/SKILL.md#Inputs"),
    ("README.md.orig — prose-owed: owes a grade", ["README.md"], None),
    ("x.README.md — prose-owed: owes a grade", ["README.md"], None),
])
def test_insert_names_the_longest_listed_unit_the_red_line_names_as_a_whole_path_on_both_sides_5244(run_cli, tmp_path, monkeypatch, red, units, named):
    module = importlib.import_module("veri.suite_red_resume")
    for name in ("requirements", "veri.requirements"):
        required = importlib.import_module(name)
        monkeypatch.setattr(required, "lists", lambda path="REQUIREMENTS.md": [path])
        monkeypatch.setattr(required, "listed_units", lambda path: units)
    (tmp_path / "events.jsonl").write_text(json.dumps({"event": "bail", "cause": "suite-red"}) + "\n")
    ledger = tmp_path / "issue-7.md"
    ledger.write_text("# Plan for #7\n\n- [x] a ⟦criterion 1⟧\n")
    branch = tmp_path / "branch-red"
    branch.write_text(red + "\n")

    code, _, _ = run_cli(module, ["insert", str(ledger), str(branch)])

    steps = [line for line in ledger.read_text().split("\n") if line.startswith("- [ ]")]
    assert code == 0 and len(steps) == 1
    want = f"- [ ] fix the full-suite failure by editing `{named}`: " if named else "- [ ] fix the full-suite failure: "
    assert steps[0].startswith(want)


def test_insert_pins_no_owed_unit_that_a_grade_suite_red_names_only_inside_a_longer_path_5244(run_cli, tmp_path, monkeypatch):
    module = importlib.import_module("veri.suite_red_resume")
    for name in ("prose_owed", "veri.prose_owed"):
        monkeypatch.setattr(importlib.import_module(name), "owed_listed", lambda path="REQUIREMENTS.md": ([("REQUIREMENTS.md", "README.md")], []))
    (tmp_path / "events.jsonl").write_text(json.dumps({"event": "bail", "cause": "suite-red"}) + "\n")
    ledger = tmp_path / "issue-7.md"
    ledger.write_text("# Plan for #7\n\n- [x] a ⟦criterion 1⟧\n")
    branch = tmp_path / "branch-red"
    branch.write_text("test_prd_015_prose_signed.py — FAIL skills/tdd/scripts/tests/py/README.md synopsis\n")

    code, _, _ = run_cli(module, ["insert", str(ledger), str(branch)])

    steps = [line for line in ledger.read_text().split("\n") if line.startswith("- [ ]")]
    assert code == 0 and len(steps) == 1
    assert steps[0].startswith("- [ ] fix the full-suite failure: ") and " ⟦suite-repair⟧" in steps[0]
