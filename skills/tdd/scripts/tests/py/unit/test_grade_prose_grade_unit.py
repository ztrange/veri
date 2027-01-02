"""In-process cases for veri/grade_prose.py: grade_unit, its reader and the tree's own signature formula."""
import importlib
import json
import pathlib
import tempfile

import pytest


@pytest.fixture
def grade_prose():
    return importlib.import_module("veri.grade_prose")


def test_grade_unit_answers_like_main_for_the_same_path_and_unit_a_versionless_grader_model_exits_2_with_the_same_stderr(
        tmp_path, monkeypatch, run_cli, capfd, grade_prose, fake_processes):
    (tmp_path / "skills" / "tdd" / "scripts").mkdir(parents=True)
    (tmp_path / "skills" / "tdd" / "grader.conf").write_text("model=sonnet\n")
    (tmp_path / "unit.md").write_text("The widget is painted a deep blue.\n")
    (tmp_path / "REQUIREMENTS.md").write_text(
        "## unit.md\n\n| ID | Requirement | Why |\n|---|---|---|\n| A1 | The widget is blue. | because |\n")
    monkeypatch.setattr(grade_prose, "SCRIPTS", str(tmp_path / "skills" / "tdd" / "scripts"))
    fake = fake_processes.answers({})
    monkeypatch.chdir(tmp_path)

    code = grade_prose.grade_unit("REQUIREMENTS.md", "unit.md").code
    captured = capfd.readouterr()
    via_main = run_cli(grade_prose, ["REQUIREMENTS.md", "unit.md"], cwd=tmp_path)

    assert via_main[0] == code == 2
    assert (captured.out, captured.err) == (via_main[1], via_main[2])
    assert "names no version" in captured.err
    assert fake.calls == []


def _grader_tree(tmp_path, monkeypatch, grade_prose, fake_processes, reply):
    """A tree with one unit and its one-row list, whose grader leaf answers `reply`; returns the prompts it read."""
    (tmp_path / "skills" / "tdd" / "scripts").mkdir(parents=True)
    (tmp_path / "skills" / "tdd" / "grader.conf").write_text("model=sonnet-4\n")
    (tmp_path / "unit.md").write_text("The working tree says green.\n")
    (tmp_path / "REQUIREMENTS.md").write_text(
        "## unit.md\n\n| ID | Requirement | Why |\n|---|---|---|\n| A1 | The widget is blue. | because |\n")
    (tmp_path / ".tdd").mkdir()
    prompts = []

    def launch(line, **kwargs):
        with open(line.split()[3], encoding="utf-8") as f:
            prompts.append(f.read())
        (tmp_path / ".tdd" / "grade-prose.log").write_text(json.dumps({"type": "result", "result": reply}) + "\n")
        return (0, "", "")

    monkeypatch.setenv("PATH", "")
    monkeypatch.setattr(grade_prose, "SCRIPTS", str(tmp_path / "skills" / "tdd" / "scripts"))
    fake_processes.answers({"supervise.sh": launch})
    monkeypatch.chdir(tmp_path)
    return prompts


def test_grade_unit_grades_the_text_its_reader_answers_and_returns_the_failing_rows_without_printing_them(
        tmp_path, monkeypatch, capsys, grade_prose, fake_processes):
    prompts = _grader_tree(tmp_path, monkeypatch, grade_prose, fake_processes,
                           "BEGIN GRADES\nA1: FAIL - says teal\nVERDICT: REJECT\nEND GRADES\n")

    grading = grade_prose.grade_unit("REQUIREMENTS.md", "unit.md", read=lambda file: "The reader says teal.\n")

    first = prompts[0] if prompts else ""
    assert (grading.code, grading.verdict, grading.failing, grading.lines, grading.out) == (
        1, "REJECT", ("A1",), ("A1: FAIL - says teal",), "A1: FAIL - says teal\n")
    assert ("The reader says teal." in first, "The working tree says green." in first) == (True, False)
    assert capsys.readouterr().out == ""


def test_main_renders_grade_units_record_to_the_bytes_grade_prose_printed_a_pass_as_one_empty_line(
        tmp_path, monkeypatch, run_cli, grade_prose, fake_processes):
    _grader_tree(tmp_path, monkeypatch, grade_prose, fake_processes,
                 "BEGIN GRADES\nA1: PASS - blue\nVERDICT: PASS\nEND GRADES\n")

    grading = grade_prose.grade_unit("REQUIREMENTS.md", "unit.md")
    code, out, err = run_cli(grade_prose, ["REQUIREMENTS.md", "unit.md"], cwd=tmp_path)

    assert (grading.code, grading.verdict, grading.failing, grading.lines, grading.out) == (0, "PASS", (), (), "\n")
    assert (code, out) == (0, grading.out), err


def test_in_a_tree_holding_grade_prose_py_a_pass_through_a_non_default_reader_signs_the_text_that_reader_returned_under_the_trees_formula_3891(
        tmp_path, monkeypatch, grade_prose, fake_processes):
    _grader_tree(tmp_path, monkeypatch, grade_prose, fake_processes,
                 "BEGIN GRADES\nA1: PASS - blue\nVERDICT: PASS\nEND GRADES\n")
    tree_module = tmp_path / "skills" / "tdd" / "scripts" / "veri" / "grade_prose.py"
    tree_module.parent.mkdir()
    with open(grade_prose.__file__, encoding="utf-8") as f:
        tree_module.write_text(f.read() + "\n\nSCRIPTS = %r\n_running_stamp = stamp\n\n\ndef stamp(parts):\n"
                               "    return _running_stamp(parts + [\"tree-formula\"])\n"
                               % str(tmp_path / "skills" / "tdd" / "scripts"))
    claims = grade_prose.requirements.claims("REQUIREMENTS.md", "unit.md")
    under_tree_formula = {grade_prose.stamp([text, claims, "sonnet-4", "tree-formula"]): text
                          for text in ("The default branch says blue.\n", "The working tree says green.\n")}

    grading = grade_prose.grade_unit("REQUIREMENTS.md", "unit.md", read=lambda file: "The default branch says blue.\n")

    graded = tmp_path / "GRADED"
    fields = graded.read_text().split() if graded.exists() else []
    signed = under_tree_formula.get(fields[1], fields[1]) if len(fields) > 1 else None
    assert (grading.code, fields[:1], signed) == (0, ["unit.md"], "The default branch says blue.\n")


def _tree_whose_signature_takes_no_text(tmp_path, grade_prose):
    """Gives the tree its own grade_prose.py, signing under its own formula with a signature() that takes no text."""
    tree_module = tmp_path / "skills" / "tdd" / "scripts" / "veri" / "grade_prose.py"
    tree_module.parent.mkdir()
    with open(grade_prose.__file__, encoding="utf-8") as f:
        tree_module.write_text(f.read() + "\n\nSCRIPTS = %r\n\n\ndef signature(path, unit):\n"
                               "    return stamp([unit_text(unit), requirements.claims(path, unit), grader_model(), "
                               "\"tree-formula\"])\n" % str(tmp_path / "skills" / "tdd" / "scripts"))


def test_a_pass_through_the_default_reader_in_a_tree_whose_signature_takes_no_text_still_writes_that_trees_signature_3891(
        tmp_path, monkeypatch, capsys, grade_prose, fake_processes):
    _grader_tree(tmp_path, monkeypatch, grade_prose, fake_processes,
                 "BEGIN GRADES\nA1: PASS - blue\nVERDICT: PASS\nEND GRADES\n")
    _tree_whose_signature_takes_no_text(tmp_path, grade_prose)
    claims = grade_prose.requirements.claims("REQUIREMENTS.md", "unit.md")
    trees = grade_prose.stamp(["The working tree says green.\n", claims, "sonnet-4", "tree-formula"])

    grading = grade_prose.grade_unit("REQUIREMENTS.md", "unit.md")

    graded = tmp_path / "GRADED"
    fields = graded.read_text().split() if graded.exists() else []
    assert (grading.code, fields[:2]) == (0, ["unit.md", trees]), capsys.readouterr().err


def test_a_pass_through_a_non_default_reader_in_a_tree_whose_signature_takes_no_text_exits_2_and_writes_no_signature_3891(
        tmp_path, monkeypatch, capsys, grade_prose, fake_processes):
    _grader_tree(tmp_path, monkeypatch, grade_prose, fake_processes,
                 "BEGIN GRADES\nA1: PASS - blue\nVERDICT: PASS\nEND GRADES\n")
    _tree_whose_signature_takes_no_text(tmp_path, grade_prose)

    grading = grade_prose.grade_unit("REQUIREMENTS.md", "unit.md", read=lambda file: "The default branch says blue.\n")

    err = capsys.readouterr().err
    named = ("signature-formula-disagreement" in err, "unit.md" in err)
    assert (grading.code, grading.out, named, (tmp_path / "GRADED").exists()) == (2, "", (True, True), False), err


def test_6537_a_grading_whose_tree_formula_gives_no_signature_exits_2_with_its_grading_event_already_journalled(
        tmp_path, monkeypatch, capsys, grade_prose, fake_processes):
    _grader_tree(tmp_path, monkeypatch, grade_prose, fake_processes,
                 "BEGIN GRADES\nA1: PASS - blue\nVERDICT: PASS\nEND GRADES\n")
    _tree_whose_signature_takes_no_text(tmp_path, grade_prose)

    grading = grade_prose.grade_unit("REQUIREMENTS.md", "unit.md", read=lambda file: "The default branch says blue.\n")

    events = tmp_path / ".tdd" / "events.jsonl"
    journalled = [(e.get("event"), e.get("unit"), e.get("verdict"))
                  for e in map(json.loads, events.read_text().splitlines() if events.exists() else [])]
    assert (grading.code, journalled) == (2, [("grading", "unit.md", "PASS")]), capsys.readouterr().err


_ROW_A1_ONLY = "BEGIN GRADES\nA1: PASS - blue\nVERDICT: PASS\nEND GRADES\n"


_ROW_A2_ONLY = "BEGIN GRADES\nA2: PASS - round\nVERDICT: PASS\nEND GRADES\n"


@pytest.mark.parametrize("leaves, code", [
    ([(0, _ROW_A1_ONLY), (0, _ROW_A2_ONLY)], 0),
    ([(1, "")], 2),
    ([(0, _ROW_A1_ONLY), (1, "")], 2),
], ids=["passes-after-a-follow-up", "first-leaf-exits-non-zero", "follow-up-leaf-exits-non-zero"])
def test_6537_a_returned_grading_leaves_none_of_its_prompt_files_in_the_temporary_directory(
        tmp_path, monkeypatch, capsys, grade_prose, fake_processes, leaves, code):
    _grader_tree(tmp_path, monkeypatch, grade_prose, fake_processes, "")
    (tmp_path / "REQUIREMENTS.md").write_text(
        "## unit.md\n\n| ID | Requirement | Why |\n|---|---|---|\n"
        "| A1 | The widget is blue. | because |\n| A2 | The widget is round. | because |\n")
    temporary = tmp_path / "temporary"
    temporary.mkdir()
    monkeypatch.setattr(tempfile, "tempdir", str(temporary))
    replies = iter(leaves)
    prompts = []

    def launch(line, **kwargs):
        prompts.append(pathlib.Path(line.split()[3]))
        status, reply = next(replies)
        (tmp_path / ".tdd" / "grade-prose.log").write_text(json.dumps({"type": "result", "result": reply}) + "\n")
        return (status, "", "")

    fake_processes.answers({"supervise.sh": launch})

    grading = grade_prose.grade_unit("REQUIREMENTS.md", "unit.md")

    assert (grading.code, [p.parent for p in prompts], list(temporary.iterdir())) == (
        code, [temporary] * len(leaves), []), capsys.readouterr().err


def test_6537_a_unit_whose_heading_matches_no_line_is_refused_by_grade_unit_with_the_reason_on_stderr_and_no_launch(
        monkeypatch, capsys, grade_prose):
    launched = []
    monkeypatch.setattr(grade_prose.leaf, "launch", lambda *a, **k: launched.append(a))
    monkeypatch.setattr(grade_prose, "grader_model", lambda: "sonnet-4")
    monkeypatch.setattr(grade_prose, "grader_conf", lambda: {"model": "sonnet-4"})

    grading = grade_prose.grade_unit("REQUIREMENTS.md", "unit.md#Gone", read=lambda file: "## Other\nelse\n")

    assert (grading.code, capsys.readouterr().err, launched) == (
        2, "grade-prose.sh: unit.md#Gone: its heading matches 0 unfenced heading lines of unit.md, not one\n", [])


def test_6537_the_left_out_rows_follow_up_and_both_re_grades_keep_their_streams_under_the_rows_log_name(
        tmp_path, monkeypatch, capsys, grade_prose, fake_processes):
    _grader_tree(tmp_path, monkeypatch, grade_prose, fake_processes, "")
    (tmp_path / "REQUIREMENTS.md").write_text(
        "## unit.md\n\n| ID | Requirement | Why |\n|---|---|---|\n"
        "| A1 | The widget is blue. | because |\n| A2 | The widget is round. | because |\n")
    fail = "BEGIN GRADES\nA2: FAIL - %s\nVERDICT: REJECT\nEND GRADES\n"
    streams = [json.dumps({"type": "result", "result": reply}) + "\n"
               for reply in (_ROW_A1_ONLY, fail % "follow-up", fail % "first re-grade", fail % "second re-grade")]
    replies = iter(streams)

    def launch(line, **kwargs):
        (tmp_path / ".tdd" / "grade-prose.log").write_text(next(replies))
        return (0, "", "")

    fake_processes.answers({"supervise.sh": launch})

    grading = grade_prose.grade_unit("REQUIREMENTS.md", "unit.md")

    kept = {log.name: log.read_text() for log in (tmp_path / ".tdd").glob("grade-prose-*.log")}
    assert (grading.code, kept) == (1, {
        "grade-prose-unit.md.log": streams[0],
        "grade-prose-unit.md.rows.log": streams[1],
        "grade-prose-unit.md.rows.2.log": streams[2],
        "grade-prose-unit.md.rows.3.log": streams[3]}), capsys.readouterr().err


def test_6537_a_follow_up_grading_an_already_graded_row_again_keeps_only_the_line_of_the_missing_row(
        tmp_path, monkeypatch, capsys, grade_prose, fake_processes):
    _grader_tree(tmp_path, monkeypatch, grade_prose, fake_processes, "")
    (tmp_path / "REQUIREMENTS.md").write_text(
        "## unit.md\n\n| ID | Requirement | Why |\n|---|---|---|\n"
        "| A1 | The widget is blue. | because |\n| A2 | The widget is round. | because |\n")
    replies = iter([_ROW_A1_ONLY,
                    "BEGIN GRADES\nA1: FAIL - not blue\nA2: PASS - round\nVERDICT: REJECT\nEND GRADES\n"])

    def launch(line, **kwargs):
        (tmp_path / ".tdd" / "grade-prose.log").write_text(
            json.dumps({"type": "result", "result": next(replies)}) + "\n")
        return (0, "", "")

    fake_processes.answers({"supervise.sh": launch})

    grading = grade_prose.grade_unit("REQUIREMENTS.md", "unit.md")

    assert (grading.code, grading.verdict, grading.failing) == (0, "PASS", ()), capsys.readouterr().err


def test_6537_a_follow_up_reply_holding_two_grades_blocks_is_read_by_its_last_one(
        tmp_path, monkeypatch, capsys, grade_prose, fake_processes):
    _grader_tree(tmp_path, monkeypatch, grade_prose, fake_processes, "")
    (tmp_path / "REQUIREMENTS.md").write_text(
        "## unit.md\n\n| ID | Requirement | Why |\n|---|---|---|\n"
        "| A1 | The widget is blue. | because |\n| A2 | The widget is round. | because |\n")
    two_blocks = ("BEGIN GRADES\nA2: FAIL - draft\nVERDICT: REJECT\nEND GRADES\n"
                  "BEGIN GRADES\nA2: PASS - round\nVERDICT: PASS\nEND GRADES\n")
    replies = iter([_ROW_A1_ONLY])
    launched = []

    def launch(line, **kwargs):
        launched.append(line)
        (tmp_path / ".tdd" / "grade-prose.log").write_text(
            json.dumps({"type": "result", "result": next(replies, two_blocks)}) + "\n")
        return (0, "", "")

    fake_processes.answers({"supervise.sh": launch})

    grading = grade_prose.grade_unit("REQUIREMENTS.md", "unit.md")

    assert (grading.code, grading.verdict, grading.failing, len(launched)) == (0, "PASS", (), 2), (
        capsys.readouterr().err)


def test_6537_the_verdict_lines_of_the_first_reply_and_the_follow_up_are_dropped_from_the_merged_verdict(
        tmp_path, monkeypatch, capsys, grade_prose, fake_processes):
    _grader_tree(tmp_path, monkeypatch, grade_prose, fake_processes, "")
    (tmp_path / "REQUIREMENTS.md").write_text(
        "## unit.md\n\n| ID | Requirement | Why |\n|---|---|---|\n"
        "| A1 | The widget is blue. | because |\n| A2 | The widget is round. | because |\n")
    replies = iter(["BEGIN GRADES\nA1: PASS - ok\nVERDICT: FAIL\nEND GRADES\n",
                    "BEGIN GRADES\nA2: PASS - ok\nVERDICT: FAIL\nEND GRADES\n"])

    def launch(line, **kwargs):
        (tmp_path / ".tdd" / "grade-prose.log").write_text(
            json.dumps({"type": "result", "result": next(replies)}) + "\n")
        return (0, "", "")

    fake_processes.answers({"supervise.sh": launch})

    grading = grade_prose.grade_unit("REQUIREMENTS.md", "unit.md")

    assert (grading.code, grading.verdict, grading.failing) == (0, "PASS", ()), capsys.readouterr().err


def test_6537_a_unit_edited_while_it_is_graded_is_signed_as_the_graded_text_when_the_trees_formula_is_the_running_one(
        tmp_path, monkeypatch, capsys, grade_prose, fake_processes):
    _grader_tree(tmp_path, monkeypatch, grade_prose, fake_processes, "")
    claims = grade_prose.requirements.claims("REQUIREMENTS.md", "unit.md")
    graded_text = grade_prose.stamp(["The working tree says green.\n", claims, "sonnet-4"])

    def launch(line, **kwargs):
        (tmp_path / "unit.md").write_text("Edited after the grader read it.\n")
        (tmp_path / ".tdd" / "grade-prose.log").write_text(json.dumps(
            {"type": "result", "result": "BEGIN GRADES\nA1: PASS - blue\nVERDICT: PASS\nEND GRADES\n"}) + "\n")
        return (0, "", "")

    fake_processes.answers({"supervise.sh": launch})

    grading = grade_prose.grade_unit("REQUIREMENTS.md", "unit.md")

    graded = tmp_path / "GRADED"
    fields = graded.read_text().split() if graded.exists() else []
    assert (grading.code, fields[:2]) == (0, ["unit.md", graded_text]), capsys.readouterr().err
