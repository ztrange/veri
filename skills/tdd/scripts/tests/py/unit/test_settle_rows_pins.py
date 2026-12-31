"""Characterization cases for what skill-edit-step.sh does from applying an issue's rows to grading the unit."""
import importlib
import json
import pathlib
import re
import subprocess
import types

import pytest

UNIT = "The widget is painted a deep blue.\n"
HEAD = "| ID | Requirement | Why |\n|---|---|---|\n"
A1 = "| A1 | The widget is blue. | because |\n"
LISTING = "## unit.md\n\n" + HEAD + A1
OTHER = "## other.md\n\n" + HEAD + "| B1 | Other. | o |\n"
GRADED = "unit.md sig 2026-01-01 g1 t1\nother.md sig2 2026-01-01 g2 t2\n"
NO_ROWS = "## Problem\n\nText.\n"
REFUSED = "added step names a unit no requirements list claims, so nothing would change: add a line\n"
MESSAGE = "docs: requirements for unit.md, graded"


def stated(*rows):
    return "## Requirements\n\n### unit.md\n\n" + HEAD + "".join(rows)


@pytest.fixture
def step(tmp_path, monkeypatch, run_cli):
    """Runs skill-edit-step.sh's main over a tree in tmp_path, with the grader, the author, the trace leaf, git and
    the event log faked. A file given as None is not written."""
    monkeypatch.chdir(tmp_path)
    module = importlib.import_module("veri.skill_edit_step")
    seen = types.SimpleNamespace(graded=0, authored=[], claims=[], git=[], events=[])

    def run(flags=(), unit=UNIT, listing=LISTING, issue=NO_ROWS, graded=None, grades=(), author=None):
        for name, text in (("unit.md", unit), ("REQUIREMENTS.md", listing), ("issue.md", issue), ("GRADED", graded)):
            if text is not None:
                (tmp_path / name).write_bytes(text.encode())
        answers = list(grades)

        def grade_unit(*a):
            seen.graded += 1
            code, out = answers.pop(0)
            return types.SimpleNamespace(code=code, out=out)

        def launch_author(name, prompt, *args, env=None):
            seen.authored.append(pathlib.Path(prompt).read_text())
            if author is not None:
                (tmp_path / "unit.md").write_text(author)
            return types.SimpleNamespace(returncode=0)

        def launch_trace(where, wt, name, command, prompt, env, out, err, clear=()):
            claims = re.findall(r"^CLAIM (\S+)", pathlib.Path(prompt).read_text(), re.M)
            seen.claims.append(claims)
            said = "\n".join("TRACED %s skills/widget.py:1" % c for c in claims)
            pathlib.Path(".tdd", name + ".log").write_text(json.dumps(
                {"type": "result", "subtype": "success", "is_error": False, "result": said}) + "\n")

        def git(cmd, **kw):
            seen.git.append(cmd)
            return subprocess.CompletedProcess(cmd, 0, "abc1234\n", "")

        fused = importlib.import_module("veri.fused")
        monkeypatch.setattr(fused, "launch", launch_trace)
        monkeypatch.setattr(fused, "call", lambda *a, **k: (0, "", ""))
        monkeypatch.setattr(importlib.import_module("veri.grade_prose"), "grade_unit", grade_unit)
        monkeypatch.setattr(importlib.import_module("veri.leaf"), "launch", launch_author)
        monkeypatch.setattr(importlib.import_module("veri.grader_leaf"), "modern_python_dir", lambda: "")
        monkeypatch.setattr(module.skill_edit_guard, "offending", lambda *a: [])
        monkeypatch.setattr(module.event, "append_at", lambda place, name, data: seen.events.append((name, data)))
        monkeypatch.setattr(module, "subprocess", types.SimpleNamespace(run=git, PIPE=subprocess.PIPE))
        seen.code, seen.out, seen.err = run_cli(module, [*flags, "issue.md", "unit.md"])
        return seen

    def read(name):
        path = tmp_path / name
        return path.read_bytes().decode() if path.exists() else None

    run.read = read
    return run


def commits(seen):
    return [c for c in seen.git if c[1] != "rev-parse"]


def committed(*files):
    return [["git", "add", *files], ["git", "commit", "-q", "-m", MESSAGE, *files]]


@pytest.mark.parametrize("flags", [(), ("--added", "add a line"), ("--change", "do it")],
                         ids=["plain", "added", "change"])
def test_dropping_every_row_commits_the_emptied_list_and_graded_with_no_grading(step, flags):
    seen = step(flags, listing=LISTING + "\n" + OTHER, graded=GRADED,
                issue=stated("| A1 | (dropped) | gone |\n"))

    assert (seen.code, seen.out, seen.err) == (0, "", "")
    assert commits(seen) == committed("REQUIREMENTS.md", "GRADED")
    assert step.read("REQUIREMENTS.md") == OTHER
    assert step.read("GRADED") == "other.md sig2 2026-01-01 g2 t2\n"
    assert step.read("unit.md") == UNIT
    assert (seen.graded, seen.authored, seen.claims, seen.events) == (0, [], [], [])


def test_dropping_every_row_with_no_graded_file_commits_the_list_alone(step):
    seen = step(issue=stated("| A1 | (dropped) | gone |\n"))

    assert seen.code == 0
    assert commits(seen) == committed("REQUIREMENTS.md")
    assert step.read("REQUIREMENTS.md") == ""
    assert step.read("GRADED") is None


@pytest.mark.parametrize("listing", [None, OTHER], ids=["no-list", "other-sections-only"])
def test_a_unit_no_list_claims_exits_3_silently_committing_nothing(step, listing):
    seen = step(listing=listing, graded=GRADED)

    assert (seen.code, seen.out, seen.err) == (3, "", "")
    assert commits(seen) == []
    assert (step.read("REQUIREMENTS.md"), step.read("unit.md"), step.read("GRADED")) == (listing, UNIT, GRADED)
    assert (seen.graded, seen.authored, seen.events) == (0, [], [])


TABLED_UNIT = UNIT + "\n## Requirements\n\n" + HEAD
UNSIGNED = "other.md sig2 2026-01-01 g2 t2"


@pytest.mark.parametrize("listing", [None, OTHER], ids=["no-list", "other-sections-only"])
@pytest.mark.parametrize("flags", [("--added", "add a line"), ("--added", "add a line", "--change", "do it")],
                         ids=["added", "added-and-change"])
def test_an_added_step_on_an_unclaimed_unit_is_refused_leaving_list_unit_and_graded_byte_identical(step, flags,
                                                                                                    listing):
    seen = step(flags, unit=TABLED_UNIT, listing=listing, graded=UNSIGNED)

    assert (seen.code, seen.out, seen.err) == (2, "", REFUSED)
    assert commits(seen) == []
    assert (step.read("REQUIREMENTS.md"), step.read("unit.md"), step.read("GRADED")) == (listing, TABLED_UNIT, UNSIGNED)
    assert (seen.graded, seen.authored, seen.claims) == (0, [], [])


def test_without_added_the_unclaimed_units_empty_table_stays_moved_and_uncommitted(step):
    seen = step(unit=TABLED_UNIT, listing=None, graded=UNSIGNED)

    assert (seen.code, seen.out, seen.err) == (3, "", "")
    assert commits(seen) == []
    assert step.read("unit.md") == UNIT
    assert step.read("REQUIREMENTS.md") == "## unit.md\n\n" + HEAD
    assert step.read("GRADED") == UNSIGNED + "\n"


def test_an_added_step_on_a_unit_that_does_not_exist_is_refused_creating_no_file(step):
    seen = step(("--added", "add a line"), unit=None, listing=None)

    assert (seen.code, seen.err) == (2, REFUSED)
    assert (step.read("REQUIREMENTS.md"), step.read("unit.md"), step.read("GRADED")) == (None, None, None)


def test_a_unit_already_graded_pass_commits_list_and_graded_and_exits_3_logging_no_author(step):
    seen = step(graded=GRADED, grades=[(0, "")])

    assert (seen.code, seen.out, seen.err) == (3, "", "")
    assert commits(seen) == committed("REQUIREMENTS.md", "GRADED")
    assert seen.events == [("skill-edit-no-author", ["unit=unit.md"])]
    assert (seen.graded, seen.authored) == (1, [])


def test_a_table_moved_out_of_the_unit_is_committed_with_the_unit(step):
    seen = step(unit=UNIT + "\n## Requirements\n\n" + HEAD + A1, listing=None, graded=GRADED, grades=[(0, "")])

    assert seen.code == 3
    assert commits(seen) == committed("REQUIREMENTS.md", "GRADED", "unit.md")
    assert step.read("REQUIREMENTS.md") == LISTING
    assert step.read("unit.md") == UNIT


def test_a_failing_grade_hands_its_reasons_to_the_author_and_traces_the_rows_the_issue_changed(step):
    seen = step(issue=stated("| A2 | The widget is round. | shape |\n"), graded=GRADED,
                grades=[(1, "A2: FAIL - not round\n"), (0, "")], author="The widget is round and blue.\n")

    assert (seen.code, seen.out, seen.err) == (0, "", "")
    assert commits(seen) == committed("REQUIREMENTS.md", "GRADED", "unit.md")
    assert len(seen.authored) == 1 and "A2: FAIL - not round" in seen.authored[0]
    assert seen.claims[0][0] == "A2" and "A1" not in seen.claims[0]
    assert step.read("REQUIREMENTS.md") == LISTING + "| A2 | The widget is round. | shape |\n"
    assert seen.events == []


def test_an_empty_unit_is_failed_without_grading_it_first(step):
    seen = step(unit="", grades=[(0, "")], author=UNIT)

    assert seen.code == 0
    assert seen.graded == 1
    assert len(seen.authored) == 1 and "FAIL: unit is empty" in seen.authored[0]


def test_every_attempt_rejected_exits_1_printing_the_reasons_and_restoring_all_three_files(step):
    seen = step(issue=stated("| A2 | The widget is round. | shape |\n"), graded=UNSIGNED,
                grades=[(1, "A2: FAIL - not round\n")] * 4, author="Changed.\n")

    assert seen.code == 1
    assert "A2: FAIL - not round" in seen.out
    assert commits(seen) == []
    assert (step.read("REQUIREMENTS.md"), step.read("unit.md"), step.read("GRADED")) == (LISTING, UNIT, UNSIGNED)


def test_an_added_step_already_graded_pass_is_refused_with_exit_2(step):
    seen = step(("--added", "add a line"), graded=GRADED, grades=[(0, "")])

    assert seen.code == 2
    assert seen.err == "added step graded PASS before any author ran, so no prose would change: add a line\n"
    assert commits(seen) == []
    assert (step.read("REQUIREMENTS.md"), step.read("unit.md"), step.read("GRADED")) == (LISTING, UNIT, GRADED)
