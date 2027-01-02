"""refactor_owed: the applied, not-done and test-only sections render prints and what list leaves out."""
import importlib
import io
import sys

import pytest


@pytest.fixture
def refactor_owed():
    return importlib.import_module("veri.refactor_owed")


def test_applied_takes_a_candidate_off_every_step_render_lists_as_owed_and_lists_it_as_applied_naming_the_sha_952(
        monkeypatch, capsys, tmp_path, refactor_owed):
    owed = tmp_path / "owed.md"
    owed.write_text("### S1\n- extract venv_path_advice\n### S2\n- extract venv_path_advice\n")
    code = refactor_owed.main(["applied", str(owed), "extract venv_path_advice", "1a9ce1d"])
    capsys.readouterr()
    assert code == 0

    code = refactor_owed.main(["render", str(owed)])
    out = capsys.readouterr().out
    assert code == 0
    assert [line for line in out.splitlines() if line == "- extract venv_path_advice"] == []
    assert [line for line in out.splitlines() if "extract venv_path_advice" in line and "1a9ce1d" in line] != []


def test_render_still_lists_as_owed_under_its_step_a_candidate_no_applied_call_named_beside_an_applied_one_952(
        monkeypatch, capsys, tmp_path, refactor_owed):
    owed = tmp_path / "owed.md"
    owed.write_text("### S1\n- extract venv_path_advice\n- fold the two awk passes into one\n"
                    "### S2\n- extract venv_path_advice\n- name the bounds walk once\n")
    code = refactor_owed.main(["applied", str(owed), "extract venv_path_advice", "1a9ce1d"])
    capsys.readouterr()
    assert code == 0

    code = refactor_owed.main(["render", str(owed)])
    out = capsys.readouterr().out
    owed_section = out.split("\n### Applied")[0]
    assert (code, owed_section) == (
        0, "## Refactor owed\n\n### S1\n- fold the two awk passes into one\n"
           "### S2\n- name the bounds walk once\n")


def test_render_prints_no_heading_for_a_step_whose_only_leftovers_are_test_only_and_lists_them_under_test_only_989(
        monkeypatch, capsys, tmp_path, refactor_owed):
    owed = tmp_path / "owed.md"
    monkeypatch.setattr(sys, "stdin", io.StringIO("CANDIDATES: test-only | fold helper A\n"))
    assert refactor_owed.main(["append", str(owed), "step one", "a.sh"]) == 0

    code = refactor_owed.main(["render", str(owed)])
    out = capsys.readouterr().out
    section = out[out.index("### Test-only"):] if "### Test-only" in out else ""
    assert (code, [line for line in out.splitlines() if line == "### step one"], section) == (
        0, [], "### Test-only\n\n"
               "These change only test files (tests/ directories, *.test.*, JS/TS *.spec.*, Go *_test.go, Python test_*.py and *_test.py); the structural pass does not work them.\n\n"
               "- fold helper A\n")


def test_render_prints_the_structural_steps_heading_and_bullet_and_not_a_test_only_steps_heading_989(
        monkeypatch, capsys, tmp_path, refactor_owed):
    owed = tmp_path / "owed.md"
    monkeypatch.setattr(sys, "stdin", io.StringIO("CANDIDATES: test-only | fold helper A\n"))
    assert refactor_owed.main(["append", str(owed), "step one", "a.sh"]) == 0
    monkeypatch.setattr(sys, "stdin", io.StringIO("CANDIDATES: structural | real one\n"))
    assert refactor_owed.main(["append", str(owed), "step two", "b.sh"]) == 0

    code = refactor_owed.main(["render", str(owed)])
    out = capsys.readouterr().out
    assert (code, [line for line in out.splitlines() if line == "### step one"],
            "### step two\n- real one\n" in out) == (0, [], True)


def test_render_prints_no_heading_for_a_step_whose_every_structural_bullet_is_applied_and_lists_them_under_applied_989(
        monkeypatch, capsys, tmp_path, refactor_owed):
    owed = tmp_path / "o2.md"
    monkeypatch.setattr(sys, "stdin", io.StringIO("CANDIDATES: structural | x\n"))
    assert refactor_owed.main(["append", str(owed), "step A", "b.sh"]) == 0
    assert refactor_owed.main(["applied", str(owed), "x", "abc123"]) == 0

    code = refactor_owed.main(["render", str(owed)])
    out = capsys.readouterr().out
    section = out[out.index("### Applied"):] if "### Applied" in out else ""
    assert (code, [line for line in out.splitlines() if line == "### step A"], section) == (
        0, [], "### Applied\n\n- x — abc123\n")


@pytest.mark.parametrize("reason", ["budget-spent", "no-predicate", "transform-rejected", "uncovered"])
def test_render_lists_a_not_done_candidate_with_its_reason_under_not_done_only_and_list_omits_it_1963(
        capsys, tmp_path, refactor_owed, reason):
    owed = tmp_path / "owed.md"
    candidate = "inline the one-use wrapper in lib"
    assert refactor_owed.main(["not-done", str(owed), candidate, reason]) == 0
    capsys.readouterr()

    code = refactor_owed.main(["render", str(owed)])
    lines = capsys.readouterr().out.splitlines()
    heads = [i for i, line in enumerate(lines) if line == "### Not done"]
    after = lines[heads[0] + 1:] if heads else []
    section = after[:next((i for i, line in enumerate(after) if line.startswith("### ")), len(after))]
    listed = refactor_owed.main(["list", str(owed)])
    assert (code, len(heads), [line for line in section if candidate in line and reason in line],
            sum(candidate in line for line in lines), listed, capsys.readouterr().out) == (
        0, 1, [line for line in section if candidate in line and reason in line], 1, 3, "")
    assert [line for line in section if candidate in line and reason in line]


def test_list_omits_a_candidate_recorded_as_applied_and_still_prints_the_ones_not_applied_1023(
        monkeypatch, capsys, tmp_path, refactor_owed):
    owed = tmp_path / "owed.md"
    owed.write_text("### S7\n- extract the shared partial\n- fold the two awk passes into one\n"
                    "### S8\n- extract the shared partial\n- name the bounds walk once\n")
    assert refactor_owed.main(["applied", str(owed), "extract the shared partial", "2130b6c1d"]) == 0
    capsys.readouterr()

    code = refactor_owed.main(["list", str(owed)])
    assert (code, capsys.readouterr().out) == (
        0, "fold the two awk passes into one\nname the bounds walk once\n")


def test_list_prints_an_unapplied_out_of_scope_candidate_like_a_structural_one_most_occurrences_first_1963(
        capsys, tmp_path, refactor_owed):
    owed = tmp_path / "owed.md"
    owed.write_text("### S1\n- fold the two awk passes into one\n- out-of-scope | rename the lib helper\n"
                    "- out-of-scope | drop the dead branch in lib\n- test-only | tidy the fixture\n"
                    "### S2\n- out-of-scope | rename the lib helper\n- name the bounds walk once\n")
    assert refactor_owed.main(["applied", str(owed), "out-of-scope | drop the dead branch in lib", "abc1234"]) == 0
    capsys.readouterr()

    code = refactor_owed.main(["list", str(owed)])
    assert (code, capsys.readouterr().out) == (
        0, "rename the lib helper\nfold the two awk passes into one\nname the bounds walk once\n")


def test_list_exits_3_printing_nothing_when_every_structural_candidate_is_recorded_as_applied_1023(
        capsys, tmp_path, refactor_owed):
    owed = tmp_path / "owed.md"
    owed.write_text("### S7\n- extract the shared partial\n### S8\n- name the bounds walk once\n")
    assert refactor_owed.main(["applied", str(owed), "extract the shared partial", "2130b6c1d"]) == 0
    assert refactor_owed.main(["applied", str(owed), "name the bounds walk once", "abc1234"]) == 0
    capsys.readouterr()

    code = refactor_owed.main(["list", str(owed)])
    assert (code, capsys.readouterr().out) == (3, "")


def test_render_prints_one_blank_line_between_refactor_owed_and_the_first_subsection_when_no_step_entry_is_left_1018(
        capsys, tmp_path, refactor_owed):
    owed = tmp_path / "owed.md"
    owed.write_text("### S1\n- x\n### S2\n- test-only | t\n")
    assert refactor_owed.main(["applied", str(owed), "x", "abc1234"]) == 0
    capsys.readouterr()

    code = refactor_owed.main(["render", str(owed)])
    out = capsys.readouterr().out
    assert (code, out.partition("\nThese change")[0]) == (0, "## Refactor owed\n\n### Test-only\n")


def test_render_prints_nothing_and_returns_0_when_no_step_entry_test_only_or_applied_transform_is_left_1018(
        capsys, tmp_path, refactor_owed):
    owed = tmp_path / "owed.md"
    owed.write_text("### S1\n### S2\n")

    code = refactor_owed.main(["render", str(owed)])
    assert (code, capsys.readouterr().out) == (0, "")


def test_render_prints_the_same_bytes_as_before_1018_for_an_owed_file_with_a_step_entry_left_1018(
        capsys, tmp_path, refactor_owed):
    owed = tmp_path / "owed.md"
    owed.write_text("### S1\n- a\n- test-only | t\n- out-of-scope | o\n### S2\n- x\n")
    assert refactor_owed.main(["applied", str(owed), "x", "abc1234"]) == 0
    capsys.readouterr()

    code = refactor_owed.main(["render", str(owed)])
    assert (code, capsys.readouterr().out) == (
        0, "## Refactor owed\n\n### S1\n- a\n- o\n"
           "\n### Test-only\n\n"
           "These change only test files (tests/ directories, *.test.*, JS/TS *.spec.*, Go *_test.go, Python test_*.py and *_test.py); the structural pass does not work them.\n\n"
           "- t\n"
           "\n### Applied\n\n- x — abc1234\n")


def test_list_omits_and_render_shows_once_under_not_done_a_not_done_candidate_that_is_also_a_step_bullet_1963(
        capsys, tmp_path, refactor_owed):
    owed = tmp_path / "owed.md"
    candidate = "inline the one-use wrapper in lib"
    owed.write_text(f"### S1\n- {candidate}\n- name the bounds walk once\n")
    assert refactor_owed.main(["not-done", str(owed), candidate, "budget-spent"]) == 0
    capsys.readouterr()

    listed = refactor_owed.main(["list", str(owed)])
    listing = capsys.readouterr().out
    code = refactor_owed.main(["render", str(owed)])
    lines = capsys.readouterr().out.splitlines()
    head = lines.index("### Not done")
    assert (listed, listing, code, sum(candidate in line for line in lines),
            f"- {candidate} — budget-spent" in lines[head + 1:]) == (
        0, "name the bounds walk once\n", 0, 1, True)


def test_list_omits_and_render_shows_only_under_applied_an_out_of_scope_candidate_recorded_applied_with_the_listed_text_1963(
        capsys, tmp_path, refactor_owed):
    owed = tmp_path / "owed.md"
    candidate = "rename the lib helper"
    owed.write_text(f"### S1\n- out-of-scope | {candidate}\n- name the bounds walk once\n")
    assert refactor_owed.main(["applied", str(owed), candidate, "abc1234"]) == 0
    capsys.readouterr()

    listed = refactor_owed.main(["list", str(owed)])
    listing = capsys.readouterr().out
    code = refactor_owed.main(["render", str(owed)])
    lines = capsys.readouterr().out.splitlines()
    head = lines.index("### Applied")
    assert (listed, listing, code, sum(candidate in line for line in lines),
            f"- {candidate} — abc1234" in lines[head + 1:]) == (
        0, "name the bounds walk once\n", 0, 1, True)


def test_applied_records_the_commit_subject_beside_the_sha_and_render_prints_it_while_a_row_without_one_renders_as_before_and_list_omits_both_1963(
        capsys, tmp_path, refactor_owed):
    owed = tmp_path / "owed.md"
    owed.write_text("### S1\n- extract the parser\n- name the walk once\n- keep me\n")
    subject = "refactor: extract the parser (#12)"
    assert refactor_owed.main(["applied", str(owed), "extract the parser", "abc1234", subject]) == 0
    assert refactor_owed.main(["applied", str(owed), "name the walk once", "def5678"]) == 0
    capsys.readouterr()

    listed = refactor_owed.main(["list", str(owed)])
    listing = capsys.readouterr().out
    code = refactor_owed.main(["render", str(owed)])
    lines = capsys.readouterr().out.splitlines()
    head = lines.index("### Applied")
    applied = lines[head + 1:]
    assert (listed, listing, code,
            any("extract the parser" in line and "abc1234" in line and subject in line for line in applied),
            "- name the walk once — def5678" in applied) == (0, "keep me\n", 0, True, True)


def test_list_omits_and_render_shows_once_under_not_done_an_out_of_scope_candidate_recorded_not_done_with_the_listed_text_1963(
        capsys, tmp_path, refactor_owed):
    owed = tmp_path / "owed.md"
    candidate = "rename the lib helper"
    owed.write_text(f"### S1\n- out-of-scope | {candidate}\n- name the bounds walk once\n")
    assert refactor_owed.main(["not-done", str(owed), candidate, "budget-spent"]) == 0
    capsys.readouterr()

    listed = refactor_owed.main(["list", str(owed)])
    listing = capsys.readouterr().out
    code = refactor_owed.main(["render", str(owed)])
    lines = capsys.readouterr().out.splitlines()
    head = lines.index("### Not done")
    assert (listed, listing, code, sum(candidate in line for line in lines),
            f"- {candidate} — budget-spent" in lines[head + 1:]) == (
        0, "name the bounds walk once\n", 0, 1, True)


def test_applied_on_a_not_done_candidate_drops_its_row_alone_so_it_renders_only_as_applied_6234(
        capsys, tmp_path, refactor_owed):
    owed = tmp_path / "owed.md"
    owed.write_text("### S1\n- inline x\n- name the walk once\n"
                    "not-done | transform-rejected | inline x\nnot-done | budget-spent | name the walk once\n")
    code = refactor_owed.main(["applied", str(owed), "inline x", "1a9ce1d"])
    capsys.readouterr()

    rendered = refactor_owed.main(["render", str(owed)])

    candidates = importlib.import_module("veri.refactor_candidates")
    assert (code, rendered, capsys.readouterr().out, list(candidates.rows(owed.read_text()))) == (
        0, 0, "## Refactor owed\n\n### Not done\n\n- name the walk once — budget-spent\n"
              "\n### Applied\n\n- inline x — 1a9ce1d\n",
        ["- budget-spent | name the walk once"])


def test_not_done_step_failed_replaces_the_candidates_earlier_row_and_keeps_every_other_row_6234(
        tmp_path, refactor_owed):
    owed = tmp_path / "owed.md"
    kept = ("### S1\n- inline x\n- inline x in y\n- name the walk once\n"
            "not-done | transform-rejected | inline x in y\nnot-done | budget-spent | name the walk once\n")
    owed.write_text(kept + "not-done | transform-rejected | inline x\n")

    code = refactor_owed.main(["not-done", str(owed), "inline x", "step-failed"])

    assert (code, owed.read_text()) == (0, kept + "not-done | step-failed | inline x\n")
