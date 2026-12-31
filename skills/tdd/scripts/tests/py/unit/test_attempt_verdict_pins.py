"""Characterization cases for the verdict on an author attempt, driven through author_attempts of
veri/skill_edit_attempts.py."""
import importlib
import pathlib
import types

import pytest

UNIT_TEXT = "## Paint\n\nThe widget is painted a deep blue.\n"
EDITED_TEXT = "## Paint\n\nThe widget is painted blue.\n"
OTHER_TEXT = "\n## Size\n\nThe widget is small.\n"
TABLE = "\n## Requirements\n\n| ID | Requirement | Why |\n|---|---|---|\n| A1 | The widget is blue. | because |\n"
LISTING = "## unit.md\n\n| ID | Requirement | Why |\n|---|---|---|\n| A1 | The widget is blue. | because |\n"
ROW_TEXT = "The widget is plain blue."
REWORDED = LISTING.replace("The widget is blue.", ROW_TEXT)
FIRST = (1, "A1: FAIL - no\n")
UNCHANGED = "FAIL: the author left the prose and the rows unchanged\n"
OUT_OF_SCOPE = "FAIL: the edit changed text outside the step's scope: %s\n"


@pytest.fixture
def attempts(tmp_path, monkeypatch):
    module = importlib.import_module("veri.skill_edit_attempts")
    monkeypatch.chdir(tmp_path)
    (tmp_path / "unit.md").write_text(UNIT_TEXT)
    (tmp_path / "REQUIREMENTS.md").write_text(LISTING)
    for name, fresh in (("_attempt", [1]), ("_pins", [()]), ("_change", [None])):
        monkeypatch.setattr(module, name, fresh)
    monkeypatch.setattr(module.grader_leaf, "modern_python_dir", lambda: "")
    monkeypatch.setenv("VERI_SKILL_EDIT_BUDGET", "2")
    return module


def _write(files):
    for name, text in files.items():
        pathlib.Path(name).parent.mkdir(parents=True, exist_ok=True)
        pathlib.Path(name).write_text(text)


def _read(name):
    return pathlib.Path(name).read_text()


def _fake_author(attempts, monkeypatch, *edits):
    """Each launch writes the next of `edits` ({file: text}); returns the reasons each launch was given."""
    given, pending = [], list(edits)

    def launch(name, prompt, *args, env=None):
        given.append(_read(prompt).split("Grader FAIL reasons:\n", 1)[1].split("\nChange to make:")[0]
                     .split("\nPin files:")[0].removesuffix("\n"))
        _write(pending.pop(0))
        return types.SimpleNamespace(returncode=0)

    monkeypatch.setattr(attempts.leaf, "launch", launch)
    return given


def _fake_trace(attempts, monkeypatch, *answers, writes=None):
    sentences, pending = [], list(answers)

    def traced(request):
        sentences.append(list(request.sentences))
        _write(writes or {})
        return pending.pop(0) if pending else (None, [])

    monkeypatch.setattr(attempts.skill_edit_tracing, "traced", traced)
    return sentences


def _fake_grades(attempts, monkeypatch, *grades):
    graded, answers = [], list(grades)

    def grade_unit(path, unit):
        graded.append(_read("unit.md"))
        code, out = answers.pop(0)
        return types.SimpleNamespace(code=code, out=out)

    monkeypatch.setattr(attempts.grade_prose, "grade_unit", grade_unit)
    return graded


def _job(change=None, pins=(), guards=(), scope=()):
    answers = list(guards)
    return types.SimpleNamespace(unit="unit.md", pins=list(pins), change=change, rows=[("A1", ROW_TEXT)],
                                 guard=lambda: answers.pop(0) if answers else (0, ""), scope=list(scope))


def _snapshot(text=UNIT_TEXT):
    return {"unit.md": text.encode()}


def test_an_accepted_attempt_returns_the_grade_and_keeps_the_authors_edit(attempts, monkeypatch):
    given = _fake_author(attempts, monkeypatch, {"unit.md": EDITED_TEXT})
    sentences = _fake_trace(attempts, monkeypatch)
    graded = _fake_grades(attempts, monkeypatch, (0, "PASS\n"))

    assert attempts.author_attempts(_job(), FIRST, _snapshot()) == (0, "PASS\n")

    assert given == ["A1: FAIL - no\n"]
    assert sentences == [["The widget is painted blue."]]
    assert graded == [EDITED_TEXT]
    assert (_read("unit.md"), _read("REQUIREMENTS.md")) == (EDITED_TEXT, LISTING)


def test_a_grade_of_no_answer_ends_the_attempts_with_the_edit_left(attempts, monkeypatch):
    given = _fake_author(attempts, monkeypatch, {"unit.md": EDITED_TEXT})
    _fake_trace(attempts, monkeypatch)
    _fake_grades(attempts, monkeypatch, (2, "no verdict\n"))

    assert attempts.author_attempts(_job(), FIRST, _snapshot()) == (2, "no verdict\n")

    assert len(given) == 1
    assert (_read("unit.md"), _read("REQUIREMENTS.md")) == (EDITED_TEXT, LISTING)


def test_stray_paths_are_put_back_as_the_author_found_them_and_named_to_the_next_author(attempts, monkeypatch):
    _write({"held.py": "ORIGINAL\n", "pins.py": "PIN\n"})
    stray = "held.py\nnew.py\n.tdd/kept.md\n"
    edit = {"unit.md": EDITED_TEXT, "held.py": "EDITED\n", "new.py": "NEW\n", ".tdd/kept.md": "kept\n",
            "pins.py": "PIN 2\n", "other.py": "OTHER\n"}
    given = _fake_author(attempts, monkeypatch, edit, {})
    sentences = _fake_trace(attempts, monkeypatch)
    graded = _fake_grades(attempts, monkeypatch, (0, "PASS\n"))

    result = attempts.author_attempts(_job(pins=["pins.py"], guards=[(1, stray)]), FIRST, _snapshot())

    assert result == (0, "PASS\n")
    assert given == ["A1: FAIL - no\n", stray]
    assert (len(sentences), graded) == (1, [UNIT_TEXT])
    assert (_read("held.py"), _read("pins.py"), _read("unit.md")) == ("ORIGINAL\n", "PIN\n", UNIT_TEXT)
    assert not pathlib.Path("new.py").exists()
    assert (_read(".tdd/kept.md"), _read("other.py"), _read("REQUIREMENTS.md")) == ("kept\n", "OTHER\n", REWORDED)


def test_a_stray_path_on_the_last_attempt_is_returned_as_a_rejection(attempts, monkeypatch):
    _fake_author(attempts, monkeypatch, {"new.py": "1\n"}, {"new.py": "2\n"})
    sentences = _fake_trace(attempts, monkeypatch)

    result = attempts.author_attempts(_job(guards=[(1, "new.py\n")] * 2), FIRST, _snapshot())

    assert result == (1, "new.py\n")
    assert sentences == []
    assert not pathlib.Path("new.py").exists()


def test_a_guard_with_no_answer_ends_the_attempts_and_puts_nothing_back(attempts, monkeypatch):
    given = _fake_author(attempts, monkeypatch, {"unit.md": EDITED_TEXT, "new.py": "NEW\n"})
    sentences = _fake_trace(attempts, monkeypatch)
    graded = _fake_grades(attempts, monkeypatch)

    result = attempts.author_attempts(_job(guards=[(2, "refused\n")]), FIRST, _snapshot())

    assert result == (2, "refused\n")
    assert (len(given), sentences, graded) == (1, [], [])
    assert (_read("unit.md"), _read("new.py"), _read("REQUIREMENTS.md")) == (EDITED_TEXT, "NEW\n", LISTING)


def test_an_edit_outside_the_scope_is_rejected_untraced_and_named_to_the_next_author(attempts, monkeypatch):
    _write({"unit.md": UNIT_TEXT + OTHER_TEXT})
    stray = UNIT_TEXT + OTHER_TEXT.replace("small", "large")
    given = _fake_author(attempts, monkeypatch, {"unit.md": stray}, {"unit.md": stray})
    sentences = _fake_trace(attempts, monkeypatch)
    graded = _fake_grades(attempts, monkeypatch)

    result = attempts.author_attempts(_job(scope=["deep blue"]), FIRST, _snapshot(UNIT_TEXT + OTHER_TEXT))

    assert result == (1, OUT_OF_SCOPE % "The widget is small.")
    assert given == ["A1: FAIL - no\n", OUT_OF_SCOPE % "The widget is small."]
    assert (sentences, graded) == ([], [])
    assert (_read("unit.md"), _read("REQUIREMENTS.md")) == (UNIT_TEXT + OTHER_TEXT, REWORDED)


@pytest.mark.parametrize("stop", [1, 2])
def test_a_trace_that_stops_the_step_returns_its_code_and_puts_the_files_back(attempts, monkeypatch, stop):
    _write({"pins.py": "PIN\n"})
    given = _fake_author(attempts, monkeypatch, {"unit.md": EDITED_TEXT, "pins.py": "PIN 2\n"})
    _fake_trace(attempts, monkeypatch, (stop, []))
    graded = _fake_grades(attempts, monkeypatch)

    assert attempts.author_attempts(_job(pins=["pins.py"]), FIRST, _snapshot()) == (stop, "")

    assert (len(given), graded) == (1, [])
    assert (_read("unit.md"), _read("pins.py"), _read("REQUIREMENTS.md")) == (UNIT_TEXT, "PIN\n", LISTING)


def test_untraced_sentences_are_the_reasons_of_the_next_author_and_nothing_is_graded(attempts, monkeypatch):
    given = _fake_author(attempts, monkeypatch, {"unit.md": EDITED_TEXT}, {"unit.md": EDITED_TEXT})
    untraced = (None, ["UNTRACED S1 none"])
    _fake_trace(attempts, monkeypatch, untraced, untraced)
    graded = _fake_grades(attempts, monkeypatch)

    assert attempts.author_attempts(_job(), FIRST, _snapshot()) == (1, "UNTRACED S1 none\n")

    assert given == ["A1: FAIL - no\n", "UNTRACED S1 none\n"]
    assert graded == []
    assert (_read("unit.md"), _read("REQUIREMENTS.md")) == (UNIT_TEXT, REWORDED)


def test_a_change_that_leaves_the_unit_and_list_as_they_were_is_rejected_on_every_attempt(attempts, monkeypatch):
    given = _fake_author(attempts, monkeypatch, {}, {})
    _fake_trace(attempts, monkeypatch)
    _fake_grades(attempts, monkeypatch, (0, "PASS\n"), (0, "PASS\n"))

    assert attempts.author_attempts(_job(change="drop deep"), (0, ""), _snapshot()) == (1, UNCHANGED)

    assert given == ["", UNCHANGED]
    assert (_read("unit.md"), _read("REQUIREMENTS.md")) == (UNIT_TEXT, REWORDED)


@pytest.mark.parametrize("edit", [{"unit.md": EDITED_TEXT}, {"REQUIREMENTS.md": REWORDED}], ids=["unit", "list"])
def test_a_change_that_edits_either_the_unit_or_the_list_is_accepted(attempts, monkeypatch, edit):
    _fake_author(attempts, monkeypatch, edit)
    _fake_trace(attempts, monkeypatch)
    _fake_grades(attempts, monkeypatch, (0, "PASS\n"))

    assert attempts.author_attempts(_job(change="drop deep"), (0, ""), _snapshot()) == (0, "PASS\n")


def test_a_list_rewritten_by_the_trace_does_not_count_as_the_authors_change(attempts, monkeypatch):
    _fake_author(attempts, monkeypatch, {}, {})
    _fake_trace(attempts, monkeypatch, writes={"REQUIREMENTS.md": REWORDED})
    _fake_grades(attempts, monkeypatch, (0, "PASS\n"), (0, "PASS\n"))

    assert attempts.author_attempts(_job(change="drop deep"), (0, ""), _snapshot()) == (1, UNCHANGED)


@pytest.mark.parametrize("code, reasons", [(1, ["", "graded\n"]), (2, [""])])
def test_an_unchanged_unit_that_does_not_pass_keeps_the_graders_reasons(attempts, monkeypatch, code, reasons):
    given = _fake_author(attempts, monkeypatch, {}, {})
    _fake_trace(attempts, monkeypatch)
    _fake_grades(attempts, monkeypatch, (code, "graded\n"), (code, "graded\n"))

    assert attempts.author_attempts(_job(change="drop deep"), (0, ""), _snapshot()) == (code, "graded\n")

    assert given == reasons


def test_an_unchanged_unit_with_no_change_asked_returns_the_passing_grade(attempts, monkeypatch):
    _fake_author(attempts, monkeypatch, {})
    _fake_trace(attempts, monkeypatch)
    _fake_grades(attempts, monkeypatch, (0, "PASS\n"))

    assert attempts.author_attempts(_job(), FIRST, _snapshot()) == (0, "PASS\n")


def test_a_scoped_edit_is_measured_from_the_unit_as_the_first_author_found_it(attempts, monkeypatch):
    _fake_author(attempts, monkeypatch, {"unit.md": EDITED_TEXT})
    sentences = _fake_trace(attempts, monkeypatch)
    _fake_grades(attempts, monkeypatch, (0, "PASS\n"))

    result = attempts.author_attempts(_job(scope=["deep blue"]), FIRST, _snapshot(UNIT_TEXT + TABLE))

    assert result == (0, "PASS\n")
    assert sentences == [["The widget is painted blue."]]


def test_text_the_snapshot_held_is_not_traced_as_new_when_the_author_puts_it_back(attempts, monkeypatch):
    _fake_author(attempts, monkeypatch, {"unit.md": EDITED_TEXT + TABLE})
    sentences = _fake_trace(attempts, monkeypatch)
    _fake_grades(attempts, monkeypatch, (0, "PASS\n"))

    assert attempts.author_attempts(_job(), FIRST, _snapshot(UNIT_TEXT + TABLE)) == (0, "PASS\n")

    assert sentences == [["The widget is painted blue."]]
