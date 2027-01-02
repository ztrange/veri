"""In-process cases for veri/grade_prose.py, the module grade-prose.sh is a shim over."""
import importlib
import subprocess

import pytest


@pytest.fixture
def grade_prose():
    return importlib.import_module("veri.grade_prose")


def test_a_grader_conf_model_value_that_names_no_version_makes_grade_prose_exit_2_before_anything_is_launched(
        tmp_path, monkeypatch, run_cli, grade_prose, fake_processes):
    (tmp_path / "skills" / "tdd" / "scripts").mkdir(parents=True)
    (tmp_path / "skills" / "tdd" / "grader.conf").write_text("model=sonnet\n")
    (tmp_path / "unit.md").write_text("The widget is painted a deep blue.\n")
    (tmp_path / "REQUIREMENTS.md").write_text(
        "## unit.md\n\n| ID | Requirement | Why |\n|---|---|---|\n| A1 | The widget is blue. | because |\n")
    monkeypatch.setattr(grade_prose, "SCRIPTS", str(tmp_path / "skills" / "tdd" / "scripts"))
    fake = fake_processes.answers({})

    code, out, err = run_cli(grade_prose, ["REQUIREMENTS.md", "unit.md"], cwd=tmp_path)

    assert (code, fake.argvs) == (2, []), (code, fake.argvs, err)


def test_a_grader_conf_model_value_with_a_digit_but_no_version_makes_grade_prose_exit_2_before_anything_is_launched(
        tmp_path, monkeypatch, run_cli, grade_prose, fake_processes):
    (tmp_path / "skills" / "tdd" / "scripts").mkdir(parents=True)
    (tmp_path / "skills" / "tdd" / "grader.conf").write_text("model=sonnet-x2\n")
    (tmp_path / "unit.md").write_text("The widget is painted a deep blue.\n")
    (tmp_path / "REQUIREMENTS.md").write_text(
        "## unit.md\n\n| ID | Requirement | Why |\n|---|---|---|\n| A1 | The widget is blue. | because |\n")
    monkeypatch.setattr(grade_prose, "SCRIPTS", str(tmp_path / "skills" / "tdd" / "scripts"))
    fake = fake_processes.answers({})

    code, out, err = run_cli(grade_prose, ["REQUIREMENTS.md", "unit.md"], cwd=tmp_path)

    assert (code, fake.argvs) == (2, []), (code, fake.argvs, err)


def test_the_prompt_grade_prose_renders_carries_the_poc_grader_instructions_with_the_verdict_line_inside_the_grades_block_1874(
        tmp_path, monkeypatch, run_cli, grade_prose, fake_processes):
    (tmp_path / "skills" / "tdd" / "scripts").mkdir(parents=True)
    (tmp_path / "skills" / "tdd" / "grader.conf").write_text("model=sonnet-4\n")
    (tmp_path / "unit.md").write_text("The widget is painted a deep blue.\n")
    (tmp_path / "REQUIREMENTS.md").write_text(
        "## unit.md\n\n| ID | Requirement | Why |\n|---|---|---|\n| A1 | The widget is blue. | because |\n")
    rendered = []

    def refuse(line, **kwargs):
        argv = fake.argvs[-1]
        with open(argv[-1], encoding="utf-8") as f:
            rendered.append(f.read())
        return (2, "", "")

    monkeypatch.setenv("PATH", "")
    monkeypatch.setattr(grade_prose, "SCRIPTS", str(tmp_path / "skills" / "tdd" / "scripts"))
    fake = fake_processes.answers({}, default=refuse)

    run_cli(grade_prose, ["REQUIREMENTS.md", "unit.md"], cwd=tmp_path)

    prompt = rendered[0] if rendered else ""
    begin, end = prompt.find("BEGIN GRADES"), prompt.find("END GRADES")
    verdict = prompt.find("VERDICT:", begin)
    assert ("You judge only what the prose states" in prompt, 0 <= begin < verdict < end) == (True, True), prompt


def test_the_prompt_grade_prose_renders_states_that_an_empty_unit_is_graded_fail_on_every_row_without_reading_tools_2062(
        tmp_path, monkeypatch, run_cli, grade_prose, fake_processes):
    (tmp_path / "skills" / "tdd" / "scripts").mkdir(parents=True)
    (tmp_path / "skills" / "tdd" / "grader.conf").write_text("model=sonnet-4\n")
    (tmp_path / "unit.md").write_text("")
    (tmp_path / "REQUIREMENTS.md").write_text(
        "## unit.md\n\n| ID | Requirement | Why |\n|---|---|---|\n| A1 | The widget is blue. | because |\n")
    rendered = []

    def refuse(line, **kwargs):
        argv = fake.argvs[-1]
        with open(argv[-1], encoding="utf-8") as f:
            rendered.append(f.read())
        return (2, "", "")

    monkeypatch.setenv("PATH", "")
    monkeypatch.setattr(grade_prose, "SCRIPTS", str(tmp_path / "skills" / "tdd" / "scripts"))
    fake = fake_processes.answers({}, default=refuse)

    run_cli(grade_prose, ["REQUIREMENTS.md", "unit.md"], cwd=tmp_path)

    prompt = " ".join((rendered[0] if rendered else "").split())
    assert "empty unit is graded FAIL on every requirement row without using any reading tool" in prompt, prompt


def test_the_prompt_grade_prose_renders_fails_a_row_naming_a_file_section_or_identifier_unless_the_prose_names_it_2443(grade_prose):
    prompt = " ".join(importlib.import_module("veri.grader_leaf").prompt("unit.md", "prose", "X1\tThe prose cites `README.md`.").split())

    assert "A requirement row that names a concrete artefact (a file, a section heading or an identifier) FAILS when the prose does not name that artefact too" in prompt, prompt


def test_a_fenced_hash_line_equal_to_the_units_heading_never_starts_its_section_1874(grade_prose):
    text = "# Intro\n```\n## unit.md\nfenced body\n```\ntext\n## unit.md\nreal body\n"
    assert grade_prose.section(text, "unit.md") == "## unit.md\nreal body\n"


def test_a_unit_headed_section_with_a_tilde_fence_holding_a_hash_line_is_one_section_ending_at_the_next_real_heading_1978(grade_prose):
    text = "## unit.md\nbefore\n~~~\n# fenced\n~~~\nafter\n## next\nother\n"
    assert grade_prose.section(text, "unit.md") == "## unit.md\nbefore\n~~~\n# fenced\n~~~\nafter\n"


def test_a_unit_with_no_requirements_list_in_the_requirements_file_makes_grade_prose_exit_2_before_anything_is_launched_1874(
        tmp_path, monkeypatch, run_cli, grade_prose, fake_processes):
    (tmp_path / "skills" / "tdd" / "scripts").mkdir(parents=True)
    (tmp_path / "skills" / "tdd" / "grader.conf").write_text("model=sonnet-4\n")
    (tmp_path / "unit.md").write_text("The widget is painted a deep blue.\n")
    (tmp_path / "REQUIREMENTS.md").write_text(
        "## other.md\n\n| ID | Requirement | Why |\n|---|---|---|\n| A1 | The widget is blue. | because |\n")
    (tmp_path / ".tdd").mkdir()
    (tmp_path / ".tdd" / "grade-prose.log").write_text(
        '{"type":"result","subtype":"success","is_error":false,"result":'
        '"BEGIN GRADES\\nVERDICT: PASS\\nEND GRADES"}\n')
    launched = []

    def launch(line, **kwargs):
        argv = fake.argvs[-1]
        launched.append(argv)
        return (0, "", "")

    monkeypatch.setenv("PATH", "")
    monkeypatch.setattr(grade_prose, "SCRIPTS", str(tmp_path / "skills" / "tdd" / "scripts"))
    fake = fake_processes.answers({}, default=launch)

    code, out, err = run_cli(grade_prose, ["REQUIREMENTS.md", "unit.md"], cwd=tmp_path)

    assert (code, fake.argvs) == (2, []), (code, fake.argvs, err)


def test_a_line_indented_four_spaces_that_starts_with_backticks_is_text_so_a_real_heading_after_it_still_ends_the_section_1978(grade_prose):
    text = "## unit.md\nbefore\n    ```\nafter\n## next\nother\n"
    assert grade_prose.section(text, "unit.md") == "## unit.md\nbefore\n    ```\nafter\n"


def test_grade_prose_and_requirements_read_fences_through_the_markdown_sections_reader_1978_4016(
        tmp_path, monkeypatch, grade_prose):
    import markdown_sections
    requirements = importlib.import_module("veri.requirements")
    reader = importlib.import_module("veri.markdown_sections")
    calls = []

    def spy(name):
        def wrapped(*a, **k):
            calls.append(name)
            return getattr(markdown_sections, "_orig_" + name)(*a, **k)
        return wrapped

    for name in ("fenced_lines",):
        original = getattr(markdown_sections, name)
        monkeypatch.setattr(markdown_sections, "_orig_" + name, original, raising=False)
        monkeypatch.setattr(reader, "_orig_" + name, getattr(reader, name), raising=False)
        for owner in (markdown_sections, reader):
            monkeypatch.setattr(owner, name, spy(name))
        for consumer in (grade_prose, requirements):
            if getattr(consumer, name, None) in (original, getattr(reader, "_orig_" + name)):
                monkeypatch.setattr(consumer, name, spy(name))

    (tmp_path / "unit.md").write_text("## unit.md\nbody\n## next\nother\n")
    (tmp_path / "REQUIREMENTS.md").write_text(
        "## unit.md\n\n| ID | Requirement | Why |\n|---|---|---|\n| A1 | blue | because |\n")

    grade_prose.unit_text(str(tmp_path / "unit.md") + "#unit.md")
    through_grade_prose = set(calls)
    calls.clear()
    requirements.units(str(tmp_path / "REQUIREMENTS.md"))
    requirements.claims(str(tmp_path / "REQUIREMENTS.md"), "unit.md")

    assert (through_grade_prose, set(calls)) == ({"fenced_lines"}, {"fenced_lines"}), (
        through_grade_prose, set(calls))


def test_in_a_file_with_no_fence_a_hash_run_with_no_space_after_it_ends_a_units_own_text_1978_4016(grade_prose):
    text = "## unit.md\nbody\n###deep\nkept\n##next\nother\n"
    assert grade_prose.section(text, "unit.md") == "## unit.md\nbody\n"
    spaceless = "##unit.md\nbody\n#tag\nother\n"
    assert grade_prose.section(spaceless, "unit.md") == "##unit.md\nbody\n"


def test_a_crlf_files_unit_text_is_byte_identical_to_what_main_produced_before_the_section_reader_1978(tmp_path, grade_prose):
    (tmp_path / "unit.md").write_bytes(b"## unit.md\r\nbody\r\n## next\r\nother\r\n")
    assert grade_prose.unit_text(str(tmp_path / "unit.md") + "#unit.md") == "## unit.md\nbody\n"


def test_a_file_with_no_final_newline_has_a_unit_text_byte_identical_to_what_main_produced_with_no_newline_added_1978(tmp_path, grade_prose):
    (tmp_path / "unit.md").write_bytes(b"## unit.md\nbody\n## next\nother")
    (tmp_path / "last.md").write_bytes(b"## first\nx\n## last.md\nbody")
    assert grade_prose.unit_text(str(tmp_path / "unit.md") + "#unit.md") == "## unit.md\nbody\n"
    assert grade_prose.unit_text(str(tmp_path / "last.md") + "#last.md") == "## last.md\nbody"


@pytest.mark.parametrize("char", ["\x0c", "\x85", " "])
def test_a_mid_line_splitlines_separator_stays_inside_its_line_of_the_units_section_2181(grade_prose, char):
    text = "## u\nbefore%safter\nend\n## v\n" % char
    assert grade_prose.section(text, "u") == "## u\nbefore%safter\nend\n" % char


def test_grade_prose_records_a_pass_verdict_when_the_shared_leaf_launch_wrapper_answers_with_an_all_pass_reply_2498(
        tmp_path, monkeypatch, run_cli, grade_prose):
    leaf = importlib.import_module("veri.leaf")
    (tmp_path / "skills" / "tdd" / "scripts").mkdir(parents=True)
    (tmp_path / "skills" / "tdd" / "grader.conf").write_text("model=sonnet-4\n")
    (tmp_path / "unit.md").write_text("The widget is painted a deep blue.\n")
    (tmp_path / "REQUIREMENTS.md").write_text(
        "## unit.md\n\n| ID | Requirement | Why |\n|---|---|---|\n"
        "| A1 | The widget is blue. | because |\n")
    (tmp_path / ".tdd").mkdir()

    def fake_launch(*a, **k):
        (tmp_path / ".tdd" / "grade-prose.log").write_text(
            '{"type":"result","subtype":"success","is_error":false,"result":'
            '"BEGIN GRADES\\nA1: PASS - ok\\nVERDICT: PASS\\nEND GRADES"}\n')
        return subprocess.CompletedProcess(list(a), 0)

    monkeypatch.setenv("PATH", "")
    monkeypatch.setattr(grade_prose, "SCRIPTS", str(tmp_path / "skills" / "tdd" / "scripts"))
    monkeypatch.setattr(leaf, "launch", fake_launch)

    code, out, err = run_cli(grade_prose, ["REQUIREMENTS.md", "unit.md"], cwd=tmp_path)

    graded = tmp_path / "GRADED"
    assert (code, graded.read_text().split()[:1] if graded.exists() else []) == (0, ["unit.md"]), (code, err)


def test_the_prompt_grade_prose_renders_passes_a_row_naming_no_artefact_on_its_meaning_alone_in_any_wording_2443(grade_prose):
    prompt = " ".join(importlib.import_module("veri.grader_leaf").prompt("unit.md", "prose", "X1\tThe widget is blue.").split())

    assert "A row that names no artefact passes on meaning alone, in any wording" in prompt, prompt
