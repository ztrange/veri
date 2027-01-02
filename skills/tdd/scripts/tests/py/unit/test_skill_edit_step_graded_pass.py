"""In-process cases for veri/skill_edit_step.py: a step on a unit the grader already passes."""
import importlib
import subprocess

import pytest
from skill_edit_step_support import make_skill_edit


@pytest.fixture
def skill_edit(tmp_path, monkeypatch):
    return make_skill_edit(tmp_path, monkeypatch)


def test_a_list_already_passing_the_grader_launches_no_author_commits_the_list_and_graded_and_exits_3_1959(tmp_path, skill_edit, run_cli):
    case = skill_edit(grade=(0, ""))

    code, out, err = run_cli(case.step, [str(tmp_path / "issue.md"), "unit.md"])

    launched, commands = case.launched, case.commands
    commits = [c for c in commands if c[:2] == ["git", "commit"]]
    assert launched == [], launched
    assert len(commits) == 1 and "REQUIREMENTS.md" in commits[0], commands
    assert any(p.endswith("GRADED") or "GRADED" in p for p in commits[0]), commits
    assert code == 3, (code, out, err)


def test_an_added_step_on_a_unit_graded_pass_before_any_author_ran_exits_2_naming_the_step_launching_and_committing_nothing_2063(tmp_path, skill_edit, run_cli):
    case = skill_edit(grade=(0, ""))
    skill_edit_step = case.step
    grade_prose = importlib.import_module("veri.grade_prose")
    importlib.import_module("veri.graded_file").record_graded("unit.md", grade_prose.signature("REQUIREMENTS.md", "unit.md"), "g1")
    graded_before = (tmp_path / "GRADED").read_text()
    step = "map each grade to the mode stop-run.sh accepts"

    code, out, err = run_cli(skill_edit_step, ["--added", step, str(tmp_path / "issue.md"), "unit.md"])
    usage = run_cli(skill_edit_step, [])[2]

    launched, events, commands = case.launched, case.events, case.commands
    commits = [c for c in commands if c[:2] in (["git", "add"], ["git", "commit"])]
    assert (code, step in err, launched, events, commits, (tmp_path / "GRADED").read_text(), "--added" in usage) \
        == (2, True, [], [], [], graded_before, True), (code, err, launched, events, commits, usage)


def test_an_added_step_stating_a_row_new_to_the_list_on_a_unit_graded_pass_launches_no_author_commits_the_row_and_graded_and_exits_3_2513(tmp_path, skill_edit, run_cli):
    prose = "The widget is painted a deep blue and round.\n"
    case = skill_edit(
        unit=prose,
        issue="## Problem\n\nText.\n\n## Requirements\n\n### unit.md\n\n"
        "| ID | Requirement | Why |\n|---|---|---|\n"
        "| A1 | The widget is blue. | because |\n| A2 | The widget is round. | shape |\n",
        grade=(0, ""))

    code, out, err = run_cli(case.step, ["--added", "add the round row", str(tmp_path / "issue.md"), "unit.md"])

    launched, commands = case.launched, case.commands
    commits = [c for c in commands if c[:2] == ["git", "commit"]]
    assert launched == [], launched
    assert (tmp_path / "unit.md").read_text() == prose
    assert "A2" in (tmp_path / "REQUIREMENTS.md").read_text()
    assert len(commits) == 1 and "REQUIREMENTS.md" in commits[0] and any("GRADED" in p for p in commits[0]), commands
    assert code == 3, (code, out, err)


def test_an_added_step_whose_issue_rewords_a_listed_row_on_a_unit_graded_pass_launches_no_author_rewrites_the_row_regrades_commits_and_exits_3_2997(tmp_path, skill_edit, run_cli):
    prose = "The widget is painted a deep blue.\n"
    case = skill_edit(
        unit=prose,
        listing="## unit.md\n\n| ID | Requirement | Why |\n|---|---|---|\n| A1 | The widget is red. | because |\n",
        issue="## Problem\n\nText.\n\n## Requirements\n\n### unit.md\n\n"
        "| ID | Requirement | Why |\n|---|---|---|\n| A1<reword> | The widget is blue. | because |\n",
        grade=(0, ""))

    code, out, err = run_cli(case.step, ["--added", "reword A1", str(tmp_path / "issue.md"), "unit.md"])

    launched, graded, commands = case.launched, case.graded, case.commands
    commits = [c for c in commands if c[:2] == ["git", "commit"]]
    listed = (tmp_path / "REQUIREMENTS.md").read_text()
    assert launched == [], launched
    assert "The widget is blue." in listed and "The widget is red." not in listed, listed
    assert len(graded) == 1, graded
    assert (tmp_path / "unit.md").read_text() == prose
    assert len(commits) == 1 and "REQUIREMENTS.md" in commits[0] and any("GRADED" in p for p in commits[0]), commands
    assert code == 3, (code, out, err)


def test_an_added_step_whose_issue_rewords_a_listed_row_on_a_unit_graded_pass_appends_a_skill_edit_no_author_event_naming_the_unit_2997(tmp_path, skill_edit, run_cli):
    case = skill_edit(
        listing="## unit.md\n\n| ID | Requirement | Why |\n|---|---|---|\n| A1 | The widget is red. | because |\n",
        issue="## Problem\n\nText.\n\n## Requirements\n\n### unit.md\n\n"
        "| ID | Requirement | Why |\n|---|---|---|\n| A1<reword> | The widget is blue. | because |\n",
        grade=(0, ""))

    code, out, err = run_cli(case.step, ["--added", "reword A1", str(tmp_path / "issue.md"), "unit.md"])

    events = case.events
    named = [a for a in events if "skill-edit-no-author" in a]
    assert len(named) == 1 and "unit=unit.md" in named[0][2], (code, out, err, events)


def test_an_added_step_whose_reworded_row_the_prose_does_not_meet_launches_the_author_with_the_reworded_text_not_the_old_2997(tmp_path, monkeypatch, skill_edit, run_cli, fake_processes):
    prompts = []

    def launch(name, prompt, *args, env=None):
        prompts.append(open(prompt).read())
        return subprocess.CompletedProcess([name], 0, b"", None)

    def run(line, **kw):
        return 0, "abc1234\n", ""

    skill_edit_step = skill_edit(
        unit="The widget is painted a deep green.\n",
        listing="## unit.md\n\n| ID | Requirement | Why |\n|---|---|---|\n| A1 | The widget is red. | because |\n",
        issue="## Problem\n\nText.\n\n## Requirements\n\n### unit.md\n\n"
        "| ID | Requirement | Why |\n|---|---|---|\n| A1<reword> | The widget is blue. | because |\n",
        grade=[(1, "A1: FAIL - not blue\n"), (0, "")], author=None, run=None,
        guard=lambda unit, base, pins: []).step
    leaf = importlib.import_module("veri.leaf")
    monkeypatch.setattr(importlib.import_module("veri.grader_leaf"), "modern_python_dir", lambda: "")
    fake_processes.answers({"": run})
    monkeypatch.setattr(leaf, "launch", launch)

    code, out, err = run_cli(skill_edit_step, ["--added", "reword A1", str(tmp_path / "issue.md"), "unit.md"])

    assert len(prompts) == 1, (code, out, err, prompts)
    assert "The widget is blue." in prompts[0] and "The widget is red." not in prompts[0], prompts[0]


def test_an_added_step_stating_only_rows_the_list_already_carries_on_a_unit_graded_pass_exits_2_naming_the_step_leaving_list_unit_and_graded_unmodified_2583(tmp_path, skill_edit, run_cli):
    prose = "The widget is painted a deep blue.\n"
    listing = "## unit.md\n\n| ID | Requirement | Why |\n|---|---|---|\n| A1 | The widget is blue. | because |\n"
    case = skill_edit(
        unit=prose, listing=listing,
        issue="## Problem\n\nText.\n\n## Requirements\n\n### unit.md\n\n"
        "| ID | Requirement | Why |\n|---|---|---|\n| A1 | The widget is blue. | because |\n",
        grade=(0, ""))
    grade_prose = importlib.import_module("veri.grade_prose")
    importlib.import_module("veri.graded_file").record_graded("unit.md", grade_prose.signature("REQUIREMENTS.md", "unit.md"), "g1")
    graded_before = (tmp_path / "GRADED").read_text()
    step = "restate the blue row"

    code, out, err = run_cli(case.step, ["--added", step, str(tmp_path / "issue.md"), "unit.md"])

    launched, commands = case.launched, case.commands
    commits = [c for c in commands if c[:2] in (["git", "add"], ["git", "commit"])]
    assert (code, step in err, launched, commits, (tmp_path / "GRADED").read_text()) == (2, True, [], [], graded_before), \
        (code, err, launched, commits)
    assert (tmp_path / "REQUIREMENTS.md").read_text() == listing
    assert (tmp_path / "unit.md").read_text() == prose


def test_an_added_step_on_a_unit_graded_pass_exits_2_naming_the_step_leaving_the_list_unchanged_when_every_issue_row_equals_its_listed_row_2997(tmp_path, skill_edit, run_cli):
    prose = "The widget is painted a deep blue and round.\n"
    rows = "| A1 | The widget is blue. | because |\n| A2 | The widget is round. | because |\n"
    listing = "## unit.md\n\n| ID | Requirement | Why |\n|---|---|---|\n" + rows
    case = skill_edit(
        unit=prose, listing=listing,
        issue="## Problem\n\nText.\n\n## Requirements\n\n### unit.md\n\n| ID | Requirement | Why |\n|---|---|---|\n" + rows,
        grade=(0, ""))
    grade_prose = importlib.import_module("veri.grade_prose")
    importlib.import_module("veri.graded_file").record_graded("unit.md", grade_prose.signature("REQUIREMENTS.md", "unit.md"), "g1")
    graded_before = (tmp_path / "GRADED").read_text()

    code, out, err = run_cli(case.step, ["--added", "restate both rows", str(tmp_path / "issue.md"), "unit.md"])

    launched, commands = case.launched, case.commands
    commits = [c for c in commands if c[:2] in (["git", "add"], ["git", "commit"])]
    assert code == 2 and "graded PASS before any author ran" in err, (code, out, err)
    assert launched == [] and commits == [], (launched, commits)
    assert (tmp_path / "REQUIREMENTS.md").read_text() == listing
    assert (tmp_path / "GRADED").read_text() == graded_before


def test_an_added_step_on_a_unit_graded_pass_with_a_current_graded_line_and_no_new_row_exits_2_naming_the_step_leaving_requirements_unit_and_graded_unmodified_3310(tmp_path, skill_edit, run_cli):
    prose = "The widget is painted a deep blue.\n"
    listing = "## unit.md\n\n| ID | Requirement | Why |\n|---|---|---|\n| A1 | The widget is blue. | because |\n"
    case = skill_edit(unit=prose, listing=listing, grade=(0, ""))
    grade_prose = importlib.import_module("veri.grade_prose")
    importlib.import_module("veri.graded_file").record_graded("unit.md", grade_prose.signature("REQUIREMENTS.md", "unit.md"), "g1")
    graded_before = (tmp_path / "GRADED").read_text()
    step = "sign the blue unit"

    code, out, err = run_cli(case.step, ["--added", step, str(tmp_path / "issue.md"), "unit.md"])

    launched, commands = case.launched, case.commands
    commits = [c for c in commands if c[:2] in (["git", "add"], ["git", "commit"])]
    assert (code, step in err, launched, commits) == (2, True, [], []), (code, err, launched, commits)
    assert (tmp_path / "REQUIREMENTS.md").read_text() == listing
    assert (tmp_path / "unit.md").read_text() == prose
    assert (tmp_path / "GRADED").read_text() == graded_before


def test_an_added_step_on_a_unit_whose_grade_fails_first_runs_its_author_attempt_commits_the_list_graded_and_unit_and_exits_0_2063(tmp_path, skill_edit, run_cli):
    case = skill_edit(grade=[(1, "A1: FAIL - no\n"), (0, "")], guard=lambda unit, base, pins: [])

    code, out, err = run_cli(case.step, ["--added", "map each grade to a mode", str(tmp_path / "issue.md"), "unit.md"])

    launched, commands = case.launched, case.commands
    commits = [c for c in commands if c[:2] == ["git", "commit"]]
    assert len(launched) == 1 and code == 0, (code, err, launched)
    assert len(commits) == 1 and all(any(n in p for p in commits[0]) for n in ("REQUIREMENTS.md", "GRADED", "unit.md")), commands


def test_an_added_step_on_a_unit_no_requirements_list_claims_exits_2_naming_the_step_launching_and_committing_nothing_2236(tmp_path, skill_edit, run_cli):
    case = skill_edit(listing=None, grade=(0, ""))
    step = "map each grade to the mode stop-run.sh accepts"

    code, out, err = run_cli(case.step, ["--added", step, str(tmp_path / "issue.md"), "unit.md"])

    launched, commands = case.launched, case.commands
    commits = [c for c in commands if c[:2] in (["git", "add"], ["git", "commit"])]
    assert (code, step in err, launched, commits) == (2, True, [], []), (code, err, launched, commits)


def test_an_added_step_on_a_unit_graded_pass_with_no_graded_line_and_no_new_row_commits_the_signature_launches_no_author_and_exits_3_3310(tmp_path, skill_edit, run_cli):
    grade_prose = importlib.import_module("veri.grade_prose")

    def grade(path, unit):
        importlib.import_module("veri.graded_file").record_graded(unit, grade_prose.signature(path, unit), "g1")
        return 0, ""

    case = skill_edit(grade=grade)
    skill_edit_step, launched, commands = case.step, case.launched, case.commands

    code, out, err = run_cli(skill_edit_step, ["--added", "sign the blue unit", str(tmp_path / "issue.md"), "unit.md"])

    adds = [c[2:] for c in commands if c[:2] == ["git", "add"]]
    commits = [c for c in commands if c[:2] == ["git", "commit"]]
    assert (code, launched) == (3, []), (code, err, launched)
    assert len(commits) == 1 and len(adds) == 1 and "GRADED" in adds[0] and "unit.md" in (tmp_path / "GRADED").read_text(), (adds, commits)


def test_an_added_step_on_a_unit_graded_pass_with_a_stale_graded_line_and_no_new_row_refreshes_the_signature_launches_no_author_and_exits_3_3310(tmp_path, skill_edit, run_cli):
    grade_prose = importlib.import_module("veri.grade_prose")

    def grade(path, unit):
        importlib.import_module("veri.graded_file").record_graded(unit, grade_prose.signature(path, unit), "g2")
        return 0, ""

    case = skill_edit(unit="The widget is painted blue.\n", grade=grade)
    skill_edit_step, launched, commands = case.step, case.launched, case.commands
    importlib.import_module("veri.graded_file").record_graded("unit.md", grade_prose.signature("REQUIREMENTS.md", "unit.md"), "g1")
    (tmp_path / "unit.md").write_text("The widget is painted a deep blue.\n")
    stale = (tmp_path / "GRADED").read_text()

    code, out, err = run_cli(skill_edit_step, ["--added", "refresh the blue unit", str(tmp_path / "issue.md"), "unit.md"])

    adds = [c[2:] for c in commands if c[:2] == ["git", "add"]]
    commits = [c for c in commands if c[:2] == ["git", "commit"]]
    assert (code, launched) == (3, []), (code, err, launched)
    assert len(commits) == 1 and len(adds) == 1 and "GRADED" in adds[0] and (tmp_path / "GRADED").read_text() != stale, (adds, commits)


def test_an_added_step_on_a_unit_with_an_applied_id_reword_row_and_a_row_the_prose_does_not_meet_launches_the_author_4847(tmp_path, skill_edit, run_cli):
    head = "| ID | Requirement | Why |\n|---|---|---|\n"
    case = skill_edit(listing="## unit.md\n\n" + head + "| A1 | The widget is blue. | because |\n", issue=(
        "## Problem\n\nText.\n\n## Requirements\n\n### unit.md\n\n" + head
        + "| A1<reword> | The widget is blue. | because |\n| A2 | The widget is round. | shape |\n"),
        grade=[(1, "A2: FAIL - not round\n"), (0, "")], guard=lambda unit, base, pins: [])

    code, out, err = run_cli(case.step, ["--added", "make it round", str(tmp_path / "issue.md"), "unit.md"])

    assert (code, len(case.launched), "already holds" in err) == (0, 1, False), (code, out, err, case.launched)


def test_4918_a_regrade_step_diff_step_appends_on_prose_the_repair_left_owing_refreshes_graded_launches_no_author_and_its_half_ticks(tmp_path, skill_edit, run_cli):
    """The ⟦skill-edit⟧ ⟦added⟧ step diff-step.sh appends after a ⟦branch-repair⟧ whose prose owes a grade, its line
    as add_ledger_step writes it, names the unit, is no "added step graded PASS before any author ran" refusal: it
    grades PASS, commits the refreshed GRADED line with no author, exits 3, and skill-edit-half.sh takes that 3 as a
    tick."""
    grade_prose = importlib.import_module("veri.grade_prose")
    add_ledger_step = importlib.import_module("veri.add_ledger_step")
    ledger = importlib.import_module("veri.ledger")
    half = importlib.import_module("veri.skill_edit_half")

    def grade(path, unit):
        importlib.import_module("veri.graded_file").record_graded(unit, grade_prose.signature(path, unit), "g2")
        return 0, ""

    case = skill_edit(unit="The widget is painted blue.\n", grade=grade)
    importlib.import_module("veri.graded_file").record_graded("unit.md", grade_prose.signature("REQUIREMENTS.md", "unit.md"), "g1")
    (tmp_path / "unit.md").write_text("The widget is painted a deep blue.\n")
    stale = (tmp_path / "GRADED").read_text()
    repair = "fix what verify-branch rejected ⟦diff-checked⟧ ⟦branch-repair⟧"
    (tmp_path / ".tdd").mkdir()
    plan = tmp_path / ".tdd" / "issue-12.md"
    plan.write_text("# Plan\n\n- [x] %s\n" % repair)
    assert add_ledger_step.add(add_ledger_step.Request(str(plan), "after", repair, ("regrade `unit.md` ⟦skill-edit⟧",)),
                               add_ledger_step.Options(regrade=True)) == 0
    step = [line for line in plan.read_text().splitlines() if line.startswith("- [ ] ")][0][len("- [ ] "):]

    code, out, err = run_cli(case.step, ["--added", step, str(tmp_path / "issue.md"), ledger.unit_of(step)])

    commits = [c for c in case.commands if c[:2] == ["git", "commit"]]
    assert (ledger.is_skill_edit(step), ledger.is_added(step), ledger.unit_of(step)) == (True, True, "unit.md")
    assert (code, case.launched, "before any author ran" in err) == (3, [], False), (code, err)
    assert len(commits) == 1 and "GRADED" in commits[0] and (tmp_path / "GRADED").read_text() != stale, commits
    assert half.author_code(1, "%d\n" % code) == 3
