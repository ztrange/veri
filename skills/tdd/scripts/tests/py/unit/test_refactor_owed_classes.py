"""refactor_owed: which candidate classes append records, and the not-done, coupling and taken rows."""
import importlib
import io
import sys

import pytest


@pytest.fixture
def refactor_owed():
    return importlib.import_module("veri.refactor_owed")


def test_append_records_only_the_other_structural_candidate_for_one_with_only_whitespace_after_the_bar_820(
        monkeypatch, tmp_path, refactor_owed):
    owed = tmp_path / "owed.md"
    monkeypatch.setattr(sys, "stdin", io.StringIO("CANDIDATES: structural |  \t \n"
                                                  "CANDIDATES: structural | extract the parser\n"))
    code = refactor_owed.main(["append", str(owed), "S"])
    written = owed.read_bytes() if owed.exists() else b""
    assert (code, written) == (0, b"### S\n- extract the parser\n")


@pytest.mark.parametrize("cls", ["cosmetic", "test-only", "out-of-scope"])
def test_append_records_only_the_other_structural_candidate_and_nothing_for_an_empty_candidate_of_another_class_1035(
        cls, monkeypatch, tmp_path, refactor_owed):
    owed = tmp_path / "owed.md"
    monkeypatch.setattr(sys, "stdin", io.StringIO(f"CANDIDATES: {cls} |\n"
                                                  "CANDIDATES: structural | extract the parser\n"))
    code = refactor_owed.main(["append", str(owed), "S"])
    written = owed.read_bytes() if owed.exists() else b""
    assert (code, written) == (0, b"### S\n- extract the parser\n")


def test_append_records_an_out_of_bounds_candidate_under_its_own_class_and_list_does_not_print_it_2305(
        monkeypatch, capsys, tmp_path, refactor_owed):
    owed = tmp_path / "owed.md"
    report = ("CANDIDATES: structural | fold the two awk passes into one\n"
              "CANDIDATES: test-only | tidy the fixture\n"
              "CANDIDATES: out-of-scope | rename the lib helper\n"
              "CANDIDATES: out-of-bounds | drop the dead branch in an untouched script\n")
    monkeypatch.setattr(sys, "stdin", io.StringIO(report))
    assert refactor_owed.main(["append", str(owed), "step one", "a.sh"]) == 0

    code = refactor_owed.main(["list", str(owed)])
    assert (owed.read_text().splitlines(), code, capsys.readouterr().out) == (
        ["### step one", "- fold the two awk passes into one", "- test-only | tidy the fixture",
         "- out-of-scope | rename the lib helper",
         "- out-of-bounds | drop the dead branch in an untouched script"],
        0, "fold the two awk passes into one\nrename the lib helper\n")


def test_append_records_an_in_step_candidate_whose_cover_answered_no_and_list_prints_its_transform_2305(
        monkeypatch, capsys, tmp_path, refactor_owed):
    owed = tmp_path / "owed.md"
    report = ("CANDIDATES: in-step | lib/a.sh,lib/b.sh | fold the two awk passes into one\n"
              "COVERED: no\n")
    monkeypatch.setattr(sys, "stdin", io.StringIO(report))
    assert refactor_owed.main(["append", str(owed), "step one", "a.sh"]) == 0

    code = refactor_owed.main(["list", str(owed)])
    assert (code, capsys.readouterr().out) == (0, "fold the two awk passes into one\n")


def test_append_records_nothing_for_an_in_step_candidate_whose_cover_answered_yes_2305(
        monkeypatch, tmp_path, refactor_owed):
    owed = tmp_path / "owed.md"
    report = ("CANDIDATES: in-step | a.sh | fold x\n"
              "COVERED: yes\n")
    monkeypatch.setattr(sys, "stdin", io.StringIO(report))
    assert (refactor_owed.main(["append", str(owed), "step one", "a.sh"]), owed.exists()) == (0, False)


def test_append_exits_2_naming_an_unknown_class_on_stderr_and_records_nothing_2305(
        monkeypatch, capsys, tmp_path, refactor_owed):
    owed = tmp_path / "owed.md"
    report = ("CANDIDATES: structural | extract the parser\n"
              "CANDIDATES: in-steps | a.sh | fold x\n"
              "COVERED: no\n")
    monkeypatch.setattr(sys, "stdin", io.StringIO(report))
    code = refactor_owed.main(["append", str(owed), "step one", "a.sh"])
    captured = capsys.readouterr()
    assert (code, captured.out, "in-steps" in captured.err, owed.exists()) == (2, "", True, False)


def test_append_records_only_the_in_step_candidate_whose_own_cover_answered_no_2349(
        monkeypatch, tmp_path, refactor_owed):
    owed = tmp_path / "owed.md"
    report = ("CANDIDATES: in-step | a.sh | fold the covered pass\n"
              "COVERED: yes\n"
              "CANDIDATES: in-step | b.sh | fold the uncovered pass\n"
              "COVERED: no\n")
    monkeypatch.setattr(sys, "stdin", io.StringIO(report))
    code = refactor_owed.main(["append", str(owed), "step one", "a.sh,b.sh"])
    assert (code, owed.read_text().splitlines()) == (0, ["### step one", "- fold the uncovered pass"])


def test_append_2893_records_a_structural_transform_test_only_when_the_bounds_are_go_and_js_spec_test_files(
        monkeypatch, tmp_path, refactor_owed):
    owed = tmp_path / "owed.md"
    monkeypatch.setattr(sys, "stdin", io.StringIO("CANDIDATES: structural | t\n"))
    code = refactor_owed.main(["append", str(owed), "S", "pkg/x_test.go,src/foo.spec.ts"])
    written = owed.read_bytes() if owed.exists() else b""
    assert (code, written) == (0, b"### S\n- test-only | t\n")


def test_not_done_records_an_out_of_bounds_candidate_and_render_shows_it_under_not_done_with_its_reason_3237(
        capsys, tmp_path, refactor_owed):
    owed = tmp_path / "owed.md"
    candidate = "inline the one-use wrapper in lib"
    code = refactor_owed.main(["not-done", str(owed), candidate, "out-of-bounds"])
    capsys.readouterr()
    rendered = refactor_owed.main(["render", str(owed)])
    lines = capsys.readouterr().out.splitlines()
    head = lines.index("### Not done") if "### Not done" in lines else len(lines)
    assert (code, rendered, f"- {candidate} — out-of-bounds" in lines[head + 1:]) == (0, 0, True)


def test_not_done_still_exits_2_and_writes_nothing_for_a_reason_outside_the_five_3237(
        tmp_path, refactor_owed):
    owed = tmp_path / "owed.md"
    code = refactor_owed.main(["not-done", str(owed), "inline the one-use wrapper in lib", "out-of-bound"])
    assert (code, owed.exists()) == (2, False)


def test_not_done_records_a_candidate_with_the_reason_testability_4117(tmp_path, refactor_owed):
    owed = tmp_path / "owed.md"

    code = refactor_owed.main(["not-done", str(owed), "zorblat refuses an empty nitz: 4 stubs and setup (a spy)",
                               "testability"])

    assert (code, owed.read_text() if owed.exists() else None) == (
        0, "not-done | testability | zorblat refuses an empty nitz: 4 stubs and setup (a spy)\n")


def test_not_done_records_a_coupling_candidate_that_refactor_candidates_lists_and_list_does_not_print_4124(
        capsys, tmp_path, refactor_owed):
    owed = tmp_path / "owed.md"
    code = refactor_owed.main(["not-done", str(owed), "mutual reference: src/a.py src/b.py", "coupling"])
    listed = refactor_owed.main(["list", str(owed)])
    candidates = importlib.import_module("veri.refactor_candidates")
    assert (code, listed, capsys.readouterr().out, list(candidates.rows(owed.read_text()))) == (
        0, 3, "", ["- coupling | mutual reference: src/a.py src/b.py"])


def test_a_second_coupling_row_replaces_the_first_and_keeps_every_other_row_4124(tmp_path, refactor_owed):
    owed = tmp_path / "owed.md"
    owed.write_text("### step A\n- inline x\nnot-done | budget-spent | inline x\n")
    codes = [refactor_owed.main(["not-done", str(owed), "mutual reference: a.py b.py", "coupling"]),
             refactor_owed.main(["not-done", str(owed), "mutual reference: c.py d.py", "coupling"])]
    assert (codes, owed.read_text()) == ([0, 0], "### step A\n- inline x\nnot-done | budget-spent | inline x\n"
                                                 "not-done | coupling | mutual reference: c.py d.py\n")


def test_clear_drops_the_coupling_row_keeps_every_other_row_and_refuses_another_reason_4124(tmp_path, refactor_owed):
    owed = tmp_path / "owed.md"
    owed.write_text("### step A\n- inline x\nnot-done | budget-spent | inline x\n"
                    "not-done | coupling | mutual reference: a.py b.py\n")
    codes = [refactor_owed.main(["clear", str(owed), "coupling"]),
             refactor_owed.main(["clear", str(owed), "budget-spent"]),
             refactor_owed.main(["clear", str(tmp_path / "missing.md"), "coupling"])]
    assert (codes, owed.read_text()) == ([0, 2, 0], "### step A\n- inline x\nnot-done | budget-spent | inline x\n")


def test_render_prints_no_line_for_a_taken_row_and_the_candidate_only_as_its_step_bullet_6009(
        capsys, tmp_path, refactor_owed):
    owed = tmp_path / "owed.md"
    owed.write_text("### S1\n- extract venv_path_advice\ntaken | extract venv_path_advice\n")

    code = refactor_owed.main(["render", str(owed)])

    assert (code, capsys.readouterr().out) == (0, "## Refactor owed\n\n### S1\n- extract venv_path_advice\n")


def test_not_done_records_a_no_progress_candidate_and_render_shows_it_under_not_done_with_its_reason_6009(
        capsys, tmp_path, refactor_owed):
    owed = tmp_path / "owed.md"
    candidate = "inline the one-use wrapper in lib"
    code = refactor_owed.main(["not-done", str(owed), candidate, "no-progress"])
    capsys.readouterr()
    rendered = refactor_owed.main(["render", str(owed)])
    lines = capsys.readouterr().out.splitlines()
    head = lines.index("### Not done") if "### Not done" in lines else len(lines)
    assert (code, rendered, f"- {candidate} — no-progress" in lines[head + 1:]) == (0, 0, True)


def test_taken_appends_one_taken_row_and_leaves_the_candidate_listed_beside_a_longer_taken_one_6009(
        capsys, tmp_path, refactor_owed):
    owed = tmp_path / "owed.md"
    before = "### S1\n- extract the parser\ntaken | extract the parser into its own module\n"
    owed.write_text(before)

    code = refactor_owed.main(["taken", str(owed), "extract the parser"])
    capsys.readouterr()

    assert (code, owed.read_text()) == (0, before + "taken | extract the parser\n")
    code = refactor_owed.main(["list", str(owed)])
    assert (code, capsys.readouterr().out) == (0, "extract the parser\n")


def test_taken_exits_1_and_leaves_the_file_unchanged_on_a_candidate_already_taken_6009(tmp_path, refactor_owed):
    owed = tmp_path / "owed.md"
    before = "### S1\n- extract the parser\ntaken | extract the parser\n"
    owed.write_text(before)

    code = refactor_owed.main(["taken", str(owed), "extract the parser"])

    assert (code, owed.read_text()) == (1, before)


def test_taken_exits_2_not_the_already_taken_1_when_the_row_cannot_be_written_6009(tmp_path, refactor_owed):
    unwritable = tmp_path / "owed.md"
    unwritable.mkdir()

    code = refactor_owed.main(["taken", str(unwritable), "extract the parser"])

    assert code == 2
