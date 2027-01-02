"""In-process cases for veri/grade_prose.py: a unit's signature, its GRADED line and the record of a reject."""
import importlib

import pytest


@pytest.fixture
def grade_prose():
    return importlib.import_module("veri.grade_prose")


def test_a_units_signature_changes_when_its_text_changes_and_not_when_only_a_why_cell_changes_1725(
        tmp_path, monkeypatch, grade_prose):
    (tmp_path / "skills" / "tdd" / "scripts").mkdir(parents=True)
    (tmp_path / "skills" / "tdd" / "grader.conf").write_text("model=sonnet-4\n")
    monkeypatch.setattr(grade_prose, "SCRIPTS", str(tmp_path / "skills" / "tdd" / "scripts"))
    monkeypatch.chdir(tmp_path)

    def signed(prose, why):
        (tmp_path / "unit.md").write_text(prose)
        (tmp_path / "REQUIREMENTS.md").write_text(
            "## unit.md\n\n| ID | Requirement | Why |\n|---|---|---|\n| A1 | The widget is blue. | %s |\n" % why)
        return grade_prose.signature("REQUIREMENTS.md", "unit.md")

    base = signed("The widget is painted a deep blue.\n", "because")
    assert (signed("The widget is painted a deep blue.\n", "a different reason") == base,
            signed("The widget is painted a deep red.\n", "because") != base) == (True, True)


def test_a_units_signature_changes_when_any_id_cell_or_any_requirement_cell_of_its_list_changes_1725(
        tmp_path, monkeypatch, grade_prose):
    (tmp_path / "skills" / "tdd" / "scripts").mkdir(parents=True)
    (tmp_path / "skills" / "tdd" / "grader.conf").write_text("model=sonnet-4\n")
    (tmp_path / "unit.md").write_text("The widget is painted a deep blue.\n")
    monkeypatch.setattr(grade_prose, "SCRIPTS", str(tmp_path / "skills" / "tdd" / "scripts"))
    monkeypatch.chdir(tmp_path)

    def signed(first_id, first_req, second_id, second_req):
        (tmp_path / "REQUIREMENTS.md").write_text(
            "## unit.md\n\n| ID | Requirement | Why |\n|---|---|---|\n"
            "| %s | %s | because |\n| %s | %s | because |\n" % (first_id, first_req, second_id, second_req))
        return grade_prose.signature("REQUIREMENTS.md", "unit.md")

    base = signed("A1", "The widget is blue.", "A2", "The widget is round.")
    changed = [signed("B1", "The widget is blue.", "A2", "The widget is round."),
               signed("A1", "The widget is red.", "A2", "The widget is round."),
               signed("A1", "The widget is blue.", "B2", "The widget is round."),
               signed("A1", "The widget is blue.", "A2", "The widget is square.")]
    assert [s != base for s in changed] == [True] * 4


def test_4010_a_units_signature_is_the_value_it_was_before_the_grader_stopped_loading_the_project_claude_md(
        tmp_path, monkeypatch, grade_prose):
    (tmp_path / "skills" / "tdd" / "scripts").mkdir(parents=True)
    (tmp_path / "skills" / "tdd" / "grader.conf").write_text("model=sonnet-4\n")
    (tmp_path / "unit.md").write_text("The widget is painted a deep blue.\n")
    (tmp_path / "REQUIREMENTS.md").write_text(
        "## unit.md\n\n| ID | Requirement | Why |\n|---|---|---|\n| A1 | The widget is blue. | because |\n")
    monkeypatch.setattr(grade_prose, "SCRIPTS", str(tmp_path / "skills" / "tdd" / "scripts"))
    monkeypatch.chdir(tmp_path)

    assert grade_prose.signature("REQUIREMENTS.md", "unit.md") == (
        "f361d178d1bf7ebb72a81b0081587b3f694b6e7676453da140311f85bba28073")


def test_a_units_signature_changes_when_the_grader_conf_model_changes_1725(
        tmp_path, monkeypatch, grade_prose):
    (tmp_path / "skills" / "tdd" / "scripts").mkdir(parents=True)
    conf = tmp_path / "skills" / "tdd" / "grader.conf"
    (tmp_path / "unit.md").write_text("The widget is painted a deep blue.\n")
    (tmp_path / "REQUIREMENTS.md").write_text(
        "## unit.md\n\n| ID | Requirement | Why |\n|---|---|---|\n| A1 | The widget is blue. | because |\n")
    monkeypatch.setattr(grade_prose, "SCRIPTS", str(tmp_path / "skills" / "tdd" / "scripts"))
    monkeypatch.chdir(tmp_path)

    def signed(model):
        conf.write_text("model=%s\n" % model)
        return grade_prose.signature("REQUIREMENTS.md", "unit.md")

    assert signed("opus-4") != signed("sonnet-4")


def test_a_pass_on_a_nested_unit_records_its_signature_in_the_skills_graded_and_writes_no_graded_beside_the_unit_1911(
        tmp_path, monkeypatch, run_cli, grade_prose, fake_processes):
    (tmp_path / "skills" / "tdd" / "scripts").mkdir(parents=True)
    (tmp_path / "skills" / "tdd" / "grader.conf").write_text("model=sonnet-4\n")
    (tmp_path / "skills" / "demo" / "prompts").mkdir(parents=True)
    (tmp_path / "skills" / "demo" / "prompts" / "x.md").write_text("The widget is painted a deep blue.\n")
    (tmp_path / "REQUIREMENTS.md").write_text(
        "## skills/demo/prompts/x.md\n\n| ID | Requirement | Why |\n|---|---|---|\n"
        "| A1 | The widget is blue. | because |\n")
    (tmp_path / ".tdd").mkdir()
    (tmp_path / ".tdd" / "grade-prose.log").write_text(
        '{"type":"result","subtype":"success","is_error":false,"result":'
        '"BEGIN GRADES\\nA1: PASS - ok\\nVERDICT: PASS\\nEND GRADES"}\n')

    def launch(line, **kwargs):
        return (0, "", "")

    monkeypatch.setenv("PATH", "")
    monkeypatch.setattr(grade_prose, "SCRIPTS", str(tmp_path / "skills" / "tdd" / "scripts"))
    fake_processes.answers({}, default=launch)

    code, out, err = run_cli(grade_prose, ["REQUIREMENTS.md", "skills/demo/prompts/x.md"], cwd=tmp_path)

    graded = tmp_path / "skills" / "demo" / "GRADED"
    recorded = graded.read_text().split()[:1] if graded.exists() else []
    assert (code, recorded, (tmp_path / "skills" / "demo" / "prompts" / "GRADED").exists()) \
        == (0, ["skills/demo/prompts/x.md"], False), (code, err)


def test_a_full_pass_writes_a_graded_line_naming_the_grader_template_after_unit_signature_date_and_grading_id_2474(
        tmp_path, monkeypatch, run_cli, grade_prose, fake_processes):
    import hashlib
    import re

    (tmp_path / "skills" / "tdd" / "scripts").mkdir(parents=True)
    (tmp_path / "skills" / "tdd" / "grader.conf").write_text("model=sonnet-4\n")
    (tmp_path / "skills" / "demo").mkdir(parents=True)
    (tmp_path / "skills" / "demo" / "x.md").write_text("The widget is painted a deep blue.\n")
    (tmp_path / "REQUIREMENTS.md").write_text(
        "## skills/demo/x.md\n\n| ID | Requirement | Why |\n|---|---|---|\n"
        "| A1 | The widget is blue. | because |\n")
    (tmp_path / ".tdd").mkdir()
    (tmp_path / ".tdd" / "grade-prose.log").write_text(
        '{"type":"result","subtype":"success","is_error":false,"result":'
        '"BEGIN GRADES\\nA1: PASS - ok\\nVERDICT: PASS\\nEND GRADES"}\n')

    def launch(line, **kwargs):
        return (0, "", "")

    monkeypatch.setenv("PATH", "")
    monkeypatch.setattr(grade_prose, "SCRIPTS", str(tmp_path / "skills" / "tdd" / "scripts"))
    fake_processes.answers({}, default=launch)

    code, out, err = run_cli(grade_prose, ["REQUIREMENTS.md", "skills/demo/x.md"], cwd=tmp_path)

    graded = tmp_path / "skills" / "demo" / "GRADED"
    fields = graded.read_text().split() if graded.exists() else []
    template = hashlib.sha256(importlib.import_module("veri.grader_leaf").GRADER_INSTRUCTIONS.encode("utf-8")).hexdigest()
    shape = [code, len(fields) > 4 and fields[0], len(fields) > 4 and bool(re.fullmatch(r"[0-9a-f]{64}", fields[1])),
             len(fields) > 4 and bool(re.fullmatch(r"\d{4}-\d{2}-\d{2}", fields[2])),
             len(fields) > 4 and len(fields[4]) >= 7 and template.startswith(fields[4])]
    assert shape == [0, "skills/demo/x.md", True, True, True], (graded.read_text() if graded.exists() else err)


def test_a_rejected_unit_exits_1_writes_no_graded_line_and_leaves_a_record_keyed_by_the_unit_and_its_signature_2121(
        tmp_path, monkeypatch, run_cli, grade_prose, fake_processes):
    (tmp_path / "skills" / "tdd" / "scripts").mkdir(parents=True)
    (tmp_path / "skills" / "tdd" / "grader.conf").write_text("model=sonnet-4\n")
    (tmp_path / "unit.md").write_text("The widget is painted a deep blue.\n")
    (tmp_path / "REQUIREMENTS.md").write_text(
        "## unit.md\n\n| ID | Requirement | Why |\n|---|---|---|\n| A1 | The widget is blue. | because |\n")
    (tmp_path / ".tdd").mkdir()
    (tmp_path / ".tdd" / "grade-prose.log").write_text(
        '{"type":"result","subtype":"success","is_error":false,"result":'
        '"BEGIN GRADES\\nA1: FAIL - not stated\\nVERDICT: REJECT\\nEND GRADES"}\n')

    def launch(line, **kwargs):
        return (0, "", "")

    monkeypatch.setenv("PATH", "")
    monkeypatch.setattr(grade_prose, "SCRIPTS", str(tmp_path / "skills" / "tdd" / "scripts"))
    fake_processes.answers({}, default=launch)
    monkeypatch.chdir(tmp_path)
    sig = grade_prose.signature("REQUIREMENTS.md", "unit.md")

    code, out, err = run_cli(grade_prose, ["REQUIREMENTS.md", "unit.md"], cwd=tmp_path)

    inputs = {"unit.md", "REQUIREMENTS.md", "grader.conf", "grade-prose.log"}
    records = [f for f in tmp_path.rglob("*") if f.is_file() and f.name not in inputs
               and "unit.md" in f.read_text(errors="ignore") and sig in f.read_text(errors="ignore")]
    assert (code, (tmp_path / "unit.md").parent.joinpath("GRADED").exists(), len(records) > 0) \
        == (1, False, True), (code, [str(r) for r in records], err)


def test_a_pass_on_unchanged_text_after_a_reject_exits_1_names_the_reject_and_writes_no_graded_line_2121(
        tmp_path, monkeypatch, run_cli, grade_prose, fake_processes):
    (tmp_path / "skills" / "tdd" / "scripts").mkdir(parents=True)
    (tmp_path / "skills" / "tdd" / "grader.conf").write_text("model=sonnet-4\n")
    (tmp_path / "unit.md").write_text("The widget is painted a deep blue.\n")
    (tmp_path / "REQUIREMENTS.md").write_text(
        "## unit.md\n\n| ID | Requirement | Why |\n|---|---|---|\n| A1 | The widget is blue. | because |\n")
    (tmp_path / ".tdd").mkdir()
    replies = {
        "first": '{"type":"result","subtype":"success","is_error":false,"result":'
                 '"BEGIN GRADES\\nA1: FAIL - not stated\\nVERDICT: REJECT\\nEND GRADES"}\n',
        "second": '{"type":"result","subtype":"success","is_error":false,"result":'
                  '"BEGIN GRADES\\nA1: PASS - blue\\nVERDICT: PASS\\nEND GRADES"}\n'}
    run = ["first"]

    def launch(line, **kwargs):
        (tmp_path / ".tdd" / "grade-prose.log").write_text(replies[run[0]])
        return (0, "", "")

    monkeypatch.setenv("PATH", "")
    monkeypatch.setattr(grade_prose, "SCRIPTS", str(tmp_path / "skills" / "tdd" / "scripts"))
    fake_processes.answers({}, default=launch)
    run_cli(grade_prose, ["REQUIREMENTS.md", "unit.md"], cwd=tmp_path)
    run[0] = "second"

    code, out, err = run_cli(grade_prose, ["REQUIREMENTS.md", "unit.md"], cwd=tmp_path)

    assert (code, (tmp_path / "GRADED").exists(), "REJECT" in out + err) == (1, False, True), (code, out, err)


def test_a_pass_after_a_reject_and_a_change_of_the_text_exits_0_and_signs_the_new_text_2121(
        tmp_path, monkeypatch, run_cli, grade_prose, fake_processes):
    (tmp_path / "skills" / "tdd" / "scripts").mkdir(parents=True)
    (tmp_path / "skills" / "tdd" / "grader.conf").write_text("model=sonnet-4\n")
    (tmp_path / "unit.md").write_text("The widget is painted a deep blue.\n")
    (tmp_path / "REQUIREMENTS.md").write_text(
        "## unit.md\n\n| ID | Requirement | Why |\n|---|---|---|\n| A1 | The widget is blue. | because |\n")
    (tmp_path / ".tdd").mkdir()
    replies = {
        "first": '{"type":"result","subtype":"success","is_error":false,"result":'
                 '"BEGIN GRADES\\nA1: FAIL - not stated\\nVERDICT: REJECT\\nEND GRADES"}\n',
        "second": '{"type":"result","subtype":"success","is_error":false,"result":'
                  '"BEGIN GRADES\\nA1: PASS - blue\\nVERDICT: PASS\\nEND GRADES"}\n'}
    run = ["first"]

    def launch(line, **kwargs):
        (tmp_path / ".tdd" / "grade-prose.log").write_text(replies[run[0]])
        return (0, "", "")

    monkeypatch.setenv("PATH", "")
    monkeypatch.setattr(grade_prose, "SCRIPTS", str(tmp_path / "skills" / "tdd" / "scripts"))
    fake_processes.answers({}, default=launch)
    monkeypatch.chdir(tmp_path)
    run_cli(grade_prose, ["REQUIREMENTS.md", "unit.md"], cwd=tmp_path)
    run[0] = "second"
    (tmp_path / "unit.md").write_text("The widget is painted a deep blue, stated plainly as blue.\n")
    new_sig = grade_prose.signature("REQUIREMENTS.md", "unit.md")

    code, out, err = run_cli(grade_prose, ["REQUIREMENTS.md", "unit.md"], cwd=tmp_path)

    graded = tmp_path / "GRADED"
    line = graded.read_text().split() if graded.exists() else []
    assert (code, line[:2]) == (0, ["unit.md", new_sig]), (code, out, err)


def test_owed_grades_a_unit_listed_only_in_the_requirements_md_beside_it_with_that_lists_requirements_1911(
        tmp_path, monkeypatch, run_cli, grade_prose, fake_processes):
    (tmp_path / "skills" / "tdd" / "scripts").mkdir(parents=True)
    (tmp_path / "skills" / "tdd" / "grader.conf").write_text("model=sonnet-4\n")
    (tmp_path / "skills" / "demo").mkdir(parents=True)
    (tmp_path / "skills" / "demo" / "x.md").write_text("The widget is painted a deep blue.\n")
    (tmp_path / "skills" / "demo" / "REQUIREMENTS.md").write_text(
        "## skills/demo/x.md\n\n| ID | Requirement | Why |\n|---|---|---|\n"
        "| A1 | The widget is blue. | because |\n")
    (tmp_path / ".tdd").mkdir()
    (tmp_path / ".tdd" / "grade-prose.log").write_text(
        '{"type":"result","subtype":"success","is_error":false,"result":'
        '"BEGIN GRADES\\nA1: PASS - ok\\nVERDICT: PASS\\nEND GRADES"}\n')
    prompts = []

    def launch(line, **kwargs):
        argv = fake.argvs[-1]
        with open(argv[-1], encoding="utf-8") as f:
            prompts.append(f.read())
        return (0, "", "")

    monkeypatch.setenv("PATH", "")
    monkeypatch.setattr(grade_prose, "SCRIPTS", str(tmp_path / "skills" / "tdd" / "scripts"))
    fake = fake_processes.answers({}, default=launch)

    code, out, err = run_cli(grade_prose, ["--owed"], cwd=tmp_path)

    assert (code, [("Unit: skills/demo/x.md" in p, "A1: The widget is blue." in p) for p in prompts]) \
        == (0, [(True, True)]), (code, prompts, err)


@pytest.mark.tree_audit("the skills directory, for every skills/v*/GRADED file")
def test_every_committed_graded_line_names_the_grader_template_it_was_signed_under_2474():
    import pathlib
    import re

    root = pathlib.Path(__file__).resolve().parents[6]
    renamed = sorted(root.glob("skills/v*/GRADED"))
    files = [root / "skills" / "tdd" / "GRADED", root / "operator" / "GRADED"] + renamed
    lines = [line for f in files for line in f.read_text().splitlines() if line.strip()]
    unnamed = [line.split()[0] for line in lines
               if len(line.split()) < 5 or not re.fullmatch(r"[0-9a-f]{7,64}", line.split()[4])]
    assert renamed, "skills/v*/GRADED matched none of the renamed skills' GRADED files"
    assert lines and unnamed == [], unnamed


def test_an_edit_to_the_grader_instructions_leaves_a_units_signature_unchanged_2474(
        tmp_path, monkeypatch, grade_prose):
    (tmp_path / "skills" / "tdd" / "scripts").mkdir(parents=True)
    (tmp_path / "skills" / "tdd" / "grader.conf").write_text("model=sonnet-4\n")
    (tmp_path / "unit.md").write_text("The widget is painted a deep blue.\n")
    (tmp_path / "REQUIREMENTS.md").write_text(
        "## unit.md\n\n| ID | Requirement | Why |\n|---|---|---|\n| A1 | The widget is blue. | because |\n")
    monkeypatch.setattr(grade_prose, "SCRIPTS", str(tmp_path / "skills" / "tdd" / "scripts"))
    monkeypatch.chdir(tmp_path)

    before = grade_prose.signature("REQUIREMENTS.md", "unit.md")
    monkeypatch.setattr(importlib.import_module("veri.grader_leaf"), "GRADER_INSTRUCTIONS", importlib.import_module("veri.grader_leaf").GRADER_INSTRUCTIONS + "\nA new rule.")
    after = grade_prose.signature("REQUIREMENTS.md", "unit.md")

    assert after == before


def test_4336_convert_reads_each_requirements_md_once_per_call_and_writes_the_signatures_signature_gives(
        tmp_path, monkeypatch, grade_prose):
    (tmp_path / "skills" / "tdd" / "scripts").mkdir(parents=True)
    (tmp_path / "skills" / "tdd" / "grader.conf").write_text("model=sonnet-4\n")
    monkeypatch.setattr(grade_prose, "SCRIPTS", str(tmp_path / "skills" / "tdd" / "scripts"))
    monkeypatch.chdir(tmp_path)
    colours = {"a.md": "blue", "b.md": "red", "c.md": "green"}
    for unit, colour in colours.items():
        (tmp_path / unit).write_text("The widget is painted a deep %s.\n" % colour)
    (tmp_path / "REQUIREMENTS.md").write_text("".join(
        "## %s\n\n| ID | Requirement | Why |\n|---|---|---|\n| A1 | The widget is %s. | because |\n\n" % (unit, colour)
        for unit, colour in colours.items()))
    signatures = {unit: grade_prose.signature("REQUIREMENTS.md", unit) for unit in colours}
    (tmp_path / "GRADED").write_text("".join(
        "%s %s 2026-11-18 grading-id 0123456789ab\n" % (unit, sig) for unit, sig in signatures.items()))
    reads = []
    read_lines = grade_prose.requirements.read_lines

    def counted(path):
        reads.append(path)
        return read_lines(path)

    monkeypatch.setattr(grade_prose.requirements, "read_lines", counted)

    grade_prose.convert("REQUIREMENTS.md")

    written = {line.split(" ")[0]: line.split(" ")[1] for line in (tmp_path / "GRADED").read_text().splitlines()}
    literal = {"a.md": "f361d178d1bf7ebb72a81b0081587b3f694b6e7676453da140311f85bba28073",
               "b.md": "bd3a689ff880c6005450fa5f777a1a7ef89c1c534bdc489060f986d6577743e8",
               "c.md": "a8f7db1812d4fa5debc7f7f069a3664c4a2ac29e448f084ef7444045f7135729"}
    assert (reads.count("REQUIREMENTS.md"), written == signatures, written == literal) == (1, True, True), (
        reads, written, signatures)


def test_4336_a_tree_grade_prose_py_byte_equal_to_the_running_module_signs_through_it_once_per_unit_under_convert(
        tmp_path, monkeypatch, grade_prose):
    tree_module = tmp_path / "skills" / "tdd" / "scripts" / "veri" / "grade_prose.py"
    tree_module.parent.mkdir(parents=True)
    with open(grade_prose.__file__, "rb") as f:
        tree_module.write_bytes(f.read())
    (tmp_path / "skills" / "tdd" / "grader.conf").write_text("model=sonnet-4\n")
    monkeypatch.setattr(grade_prose, "SCRIPTS", str(tmp_path / "skills" / "tdd" / "scripts"))
    monkeypatch.chdir(tmp_path)
    colours = {"a.md": "blue", "b.md": "red", "c.md": "green"}
    for unit, colour in colours.items():
        (tmp_path / unit).write_text("The widget is painted a deep %s.\n" % colour)
    (tmp_path / "REQUIREMENTS.md").write_text("".join(
        "## %s\n\n| ID | Requirement | Why |\n|---|---|---|\n| A1 | The widget is %s. | because |\n\n" % (unit, colour)
        for unit, colour in colours.items()))
    (tmp_path / "GRADED").write_text("".join(
        "%s %s 2026-11-18 grading-id 0123456789ab\n" % (unit, grade_prose.signature("REQUIREMENTS.md", unit))
        for unit in colours))
    signed = []
    signature = grade_prose.signature

    def counted(path, unit, text=None, units=None):
        signed.append(unit)
        return signature(path, unit, text, units)

    monkeypatch.setattr(grade_prose, "signature", counted)

    grade_prose.convert("REQUIREMENTS.md")

    assert (grade_prose.signer() is grade_prose, sorted(signed)) == (True, ["a.md", "b.md", "c.md"]), signed
