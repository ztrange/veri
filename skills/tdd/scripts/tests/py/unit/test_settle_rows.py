"""In-process cases for skill_edit_step.settle_rows."""
import importlib
import types

HEAD = "| ID | Requirement | Why |\n|---|---|---|\n"
A1 = "| A1 | The widget is blue. | because |\n"
A2 = "| A2 | The widget is round. | shape |\n"
LISTING = "## unit.md\n\n" + HEAD + A1
ISSUE = "## Requirements\n\n### unit.md\n\n" + HEAD + A2


def test_a_claimed_unit_gets_the_issues_rows_is_graded_and_returns_the_outcome(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    (tmp_path / "unit.md").write_text("The widget is painted a deep blue.\n")
    (tmp_path / "REQUIREMENTS.md").write_text(LISTING)
    (tmp_path / "issue.md").write_text(ISSUE)
    graded_lists = []

    def grade_unit(path, unit):
        graded_lists.append((unit, (tmp_path / path).read_text()))
        return types.SimpleNamespace(code=1, out="A2: FAIL - not round\n")

    monkeypatch.setattr(importlib.import_module("veri.grade_prose"), "grade_unit", grade_unit)
    module = importlib.import_module("veri.skill_edit_step")
    step = types.SimpleNamespace(issue="issue.md", unit="unit.md", flags={"--added": None, "--change": None},
                                 undo=lambda: None)

    answer = module.settle_rows(step)

    assert answer == (None, (False, [("A2", "The widget is round.")], 1, "A2: FAIL - not round\n"))
    assert graded_lists == [("unit.md", LISTING + A2)]


def test_an_added_step_whose_unit_already_grades_pass_ends_the_step_with_2(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    (tmp_path / "unit.md").write_text("The widget is painted a deep blue and is round.\n")
    (tmp_path / "REQUIREMENTS.md").write_text(LISTING + A2)
    (tmp_path / "issue.md").write_text(ISSUE)
    monkeypatch.setattr(importlib.import_module("veri.grade_prose"), "grade_unit",
                        lambda path, unit: types.SimpleNamespace(code=0, out="A2: PASS\n"))
    module = importlib.import_module("veri.skill_edit_step")
    step = types.SimpleNamespace(issue="issue.md", unit="unit.md",
                                 flags={"--added": "say the widget is round", "--change": None}, undo=lambda: None)

    answer = module.settle_rows(step)

    assert answer == (2, None)


def test_a_unit_no_requirements_list_claims_ends_the_step_with_3_grading_nothing(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    (tmp_path / "unit.md").write_text("The widget is painted a deep blue.\n")
    (tmp_path / "REQUIREMENTS.md").write_text("## other.md\n\n" + HEAD + A1)
    (tmp_path / "issue.md").write_text("Make the widget round.\n")
    graded_units = []

    def grade_unit(path, unit):
        graded_units.append(unit)
        return types.SimpleNamespace(code=1, out="FAIL: graded\n")

    monkeypatch.setattr(importlib.import_module("veri.grade_prose"), "grade_unit", grade_unit)
    module = importlib.import_module("veri.skill_edit_step")
    step = types.SimpleNamespace(issue="issue.md", unit="unit.md", flags={"--added": None, "--change": None},
                                 undo=lambda: None)

    answer = module.settle_rows(step)

    assert answer == (3, None)
    assert graded_units == []


def test_dropping_every_row_of_a_claimed_unit_commits_the_list_and_graded_and_ends_the_step_with_0(tmp_path,
                                                                                                   monkeypatch):
    monkeypatch.chdir(tmp_path)
    (tmp_path / "unit.md").write_text("The widget is painted a deep blue.\n")
    (tmp_path / "REQUIREMENTS.md").write_text(LISTING)
    (tmp_path / "GRADED").write_text("unit.md sig 2026-01-01 g1 t1\nother.md sig9 2026-01-01 g9 t9\n")
    (tmp_path / "issue.md").write_text("## Requirements\n\n### unit.md\n\n" + HEAD + "| A1 | (dropped) | gone |\n")
    module = importlib.import_module("veri.skill_edit_step")
    git_calls = []
    monkeypatch.setattr(module, "subprocess", types.SimpleNamespace(run=lambda cmd, **kw: git_calls.append(cmd)))
    step = types.SimpleNamespace(issue="issue.md", unit="unit.md", flags={"--added": None, "--change": None},
                                 undo=lambda: None)

    answer = module.settle_rows(step)

    assert answer == (0, None)
    assert (tmp_path / "GRADED").read_text() == "other.md sig9 2026-01-01 g9 t9\n"
    files = ["REQUIREMENTS.md", "GRADED"]
    assert git_calls == [["git", "add", *files],
                         ["git", "commit", "-q", "-m", "docs: requirements for unit.md, graded", *files]]


def test_an_added_step_on_a_unit_no_requirements_list_claims_ends_the_step_with_2_naming_it(tmp_path, monkeypatch,
                                                                                            capsys):
    monkeypatch.chdir(tmp_path)
    (tmp_path / "unit.md").write_text("The widget is painted a deep blue.\n")
    (tmp_path / "REQUIREMENTS.md").write_text("## other.md\n\n" + HEAD + A1)
    (tmp_path / "issue.md").write_text("Make the widget round.\n")
    module = importlib.import_module("veri.skill_edit_step")
    step = types.SimpleNamespace(issue="issue.md", unit="unit.md",
                                 flags={"--added": "say the widget is round", "--change": None}, undo=lambda: None)

    answer = module.settle_rows(step)

    assert answer == (2, None)
    said = capsys.readouterr().err.splitlines()
    assert len(said) == 1
    assert "nothing would change" in said[0]
    assert "say the widget is round" in said[0]


def test_an_added_step_refused_on_an_unclaimed_unit_leaves_list_unit_and_graded_byte_identical(tmp_path,
                                                                                               monkeypatch):
    monkeypatch.chdir(tmp_path)
    names = ("REQUIREMENTS.md", "unit.md", "GRADED")
    before = [("## other.md\n\n" + HEAD + A1).encode(),
              ("The widget is painted a deep blue.\n\n## Requirements\n\n" + HEAD).encode(),
              b"other.md sig2 2026-01-01 g2 t2"]
    for name, data in zip(names, before, strict=True):
        (tmp_path / name).write_bytes(data)
    (tmp_path / "issue.md").write_text("Make the widget round.\n")
    module = importlib.import_module("veri.skill_edit_step")
    files = importlib.import_module("skill_edit_files")
    snapshot = files.read_existing(names)
    applied = []

    def undo():
        applied.extend((tmp_path / name).read_bytes() for name in names)
        files.restore(snapshot, *names)

    step = types.SimpleNamespace(issue="issue.md", unit="unit.md",
                                 flags={"--added": "say the widget is round", "--change": None}, undo=undo)

    answer = module.settle_rows(step)

    assert answer == (2, None)
    assert [(tmp_path / name).read_bytes() for name in names] == before
    assert [then != was for then, was in zip(applied, before, strict=True)] == [True, True, True]


def test_a_step_without_added_on_an_unclaimed_unit_returns_3_leaving_the_applied_rows_in_place(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    names = ("REQUIREMENTS.md", "unit.md", "GRADED")
    before = [("## other.md\n\n" + HEAD + A1).encode(),
              ("The widget is painted a deep blue.\n\n## Requirements\n\n" + HEAD).encode(),
              b"other.md sig2 2026-01-01 g2 t2"]
    for name, data in zip(names, before, strict=True):
        (tmp_path / name).write_bytes(data)
    (tmp_path / "issue.md").write_text("Make the widget round.\n")
    module = importlib.import_module("veri.skill_edit_step")
    files = importlib.import_module("skill_edit_files")
    snapshot = files.read_existing(names)
    step = types.SimpleNamespace(issue="issue.md", unit="unit.md", flags={"--added": None, "--change": None},
                                 undo=lambda: files.restore(snapshot, *names))

    answer = module.settle_rows(step)

    assert answer == (3, None)
    assert [(tmp_path / name).read_bytes() != data for name, data in zip(names, before, strict=True)] == [True] * 3


def test_a_requirements_table_moved_out_of_a_claimed_unit_into_the_list_is_reported_as_moved(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    (tmp_path / "unit.md").write_text("The widget is painted a deep blue.\n\n## Requirements\n\n" + HEAD + A1)
    (tmp_path / "REQUIREMENTS.md").write_text("## other.md\n\n" + HEAD + A1)
    (tmp_path / "issue.md").write_text(ISSUE)
    monkeypatch.setattr(importlib.import_module("veri.grade_prose"), "grade_unit",
                        lambda path, unit: types.SimpleNamespace(code=1, out="A2: FAIL - not round\n"))
    module = importlib.import_module("veri.skill_edit_step")
    step = types.SimpleNamespace(issue="issue.md", unit="unit.md", flags={"--added": None, "--change": None},
                                 undo=lambda: None)

    answer = module.settle_rows(step)

    assert answer == (None, (True, [("A1", "The widget is blue."), ("A2", "The widget is round.")], 1,
                             "A2: FAIL - not round\n"))
