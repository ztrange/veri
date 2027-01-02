"""In-process cases for veri/build_verify_prompt.py: the branch prompt and the spec rows it reads at the branch base."""
import importlib
import importlib.util
import re

import pytest
from build_verify_prompt_support import (
    every_file_tracked,
    tracked_tree,  # noqa: F401
)


@pytest.fixture
def build_verify_prompt():
    return importlib.import_module("veri.build_verify_prompt")


def test_main_renders_the_branch_prompt_with_exit_0_from_the_branch_diff_the_spec_and_the_fast_command_and_no_ambient_input(
        tmp_path, monkeypatch, capsysbinary, build_verify_prompt):
    spec = tmp_path / "spec.md"
    spec.write_bytes(b'zorblat("Frob & Nitz/Quux") must return "frob-nitz-quux".\n')
    fast = 'make unit ZORBLAT=branch -- --only "frob & nitz/quux"'
    monkeypatch.setenv("VERI_STEP", "I tidied the helper because it was ugly")
    monkeypatch.setenv("VERI_RATIONALE", "the author meant well")

    code = build_verify_prompt.main(["--fast-cmd", fast, "--branch-base", "0123abcdef", "branch", str(spec)])
    out, err = capsysbinary.readouterr()
    assert (code, err) == (0, b"")
    assert (b"git diff 0123abcdef..HEAD" in out, b'zorblat("Frob & Nitz/Quux")' in out, fast.encode() in out,
            b"{{" in out, b"tidied the helper" in out, b"the author meant well" in out) == (
        True, True, True, False, False, False)


def test_main_reads_the_branch_prompts_named_spec_rows_at_the_branch_base_not_at_head(
        tmp_path, monkeypatch, capsysbinary, fake_processes, build_verify_prompt):
    monkeypatch.chdir(tmp_path)
    (tmp_path / "specs").mkdir()
    (tmp_path / "specs" / "prd-zz.md").write_bytes(b"| ZZ1 | the HEAD wording leaf-edited-it |\n")
    spec = tmp_path / "issue.md"
    spec.write_bytes(b"Frob must nitz.\n\nSpec: specs/prd-zz.md , rows ZZ1\n")
    at_base = b"| ZZ1 | the base wording predates the run |\n"

    def show(line, **_):
        return (0, at_base.decode(), "") if line.endswith(":specs/prd-zz.md") or line.endswith(":./specs/prd-zz.md") else (1, "", "")

    fake_processes.answers({"git ls-files": every_file_tracked, "git show": show}, default=(0, "", ""))
    code = build_verify_prompt.main(["--fast-cmd", "make unit", "--branch-base", "0123abcdef", "branch", str(spec)])
    out, _ = capsysbinary.readouterr()

    assert (code, b"the base wording predates the run" in out, b"leaf-edited-it" in out) == (0, True, False)


def test_main_appends_nothing_to_the_branch_prompts_spec_when_the_named_spec_file_holds_no_rows_at_the_branch_base(
        tmp_path, monkeypatch, capsysbinary, fake_processes, build_verify_prompt):
    monkeypatch.chdir(tmp_path)
    spec = tmp_path / "issue.md"
    spec_text = b"Frob must nitz.\n\nSpec: specs/prd-zz.md , rows ZZ1"
    spec.write_bytes(spec_text)

    def show(line, **_):
        return (0, "# prd-zz\n\nProse only, no table.\n", "") if ":" in line else (1, "", "")

    fake_processes.answers({"git ls-files": every_file_tracked, "git show": show}, default=(0, "", ""))
    code = build_verify_prompt.main(["--fast-cmd", "make unit", "--branch-base", "0123abcdef", "branch", str(spec)])
    out, _ = capsysbinary.readouterr()

    assert (code, out.split(spec_text, 1)[1][:29]) == (0, b"\n\nRun the fast command, `make")


def test_main_reads_the_branch_prompts_spec_rows_named_mid_line_by_a_blob_url_and_a_row_range(
        tmp_path, monkeypatch, capsysbinary, fake_processes, build_verify_prompt):
    monkeypatch.chdir(tmp_path)
    spec = tmp_path / "issue.md"
    spec.write_bytes(b"Goal: frob. Spec: https://github.com/o/r/blob/main/specs/prd-zz.md , rows ZZ2-ZZ3 (zz.1). More.\n")
    at_base = "| ZZ1 | outside-the-range |\n| ZZ2 | second-row-wording |\n| ZZ3 | third-row-wording |\n| ZZ4 | past-the-range |\n"

    def show(line, **_):
        return (0, at_base, "") if line.endswith("0123abcdef:specs/prd-zz.md") else (1, "", "")

    fake_processes.answers({"git ls-files": every_file_tracked, "git show": show}, default=(0, "", ""))
    code = build_verify_prompt.main(["--fast-cmd", "make unit", "--branch-base", "0123abcdef", "branch", str(spec)])
    out, _ = capsysbinary.readouterr()

    assert (code, [word in out for word in (b"outside-the-range", b"second-row-wording", b"third-row-wording",
                                            b"past-the-range")]) == (0, [False, True, True, False])


@pytest.mark.parametrize("listed, named", [
    ("ZZ1, ZZ2", ["ZZ1", "ZZ2"]),
    ("ZZ1–ZZ3", ["ZZ1", "ZZ2", "ZZ3"]),
    ("ZZ1-3", ["ZZ1", "ZZ2", "ZZ3"]),
    ("ZZ1, ZZ3-4", ["ZZ1", "ZZ3", "ZZ4"]),
    ("Zz1, Zz2", ["Zz1", "Zz2"]),
], ids=["comma-list", "en-dash-range", "bare-end-first-range", "bare-end-later-range", "lowercase-prefix"])
def test_main_reads_exactly_the_branch_prompts_spec_rows_each_form_of_a_rows_list_names_6558(
        tmp_path, monkeypatch, capsysbinary, fake_processes, build_verify_prompt, listed, named):
    monkeypatch.chdir(tmp_path)
    spec = tmp_path / "issue.md"
    spec.write_bytes(f"Spec: specs/prd-zz.md , rows {listed}\n".encode())
    at_base = "".join(f"| {row} | wording-of-{row} |\n" for row in ("ZZ1", "ZZ2", "ZZ3", "ZZ4", "ZZ5", "Zz1", "Zz2", "Zz3"))

    def show(line, **_):
        return (0, at_base, "") if line.endswith("0123abcdef:specs/prd-zz.md") else (1, "", "")

    fake_processes.answers({"git ls-files": every_file_tracked, "git show": show}, default=(0, "", ""))
    code = build_verify_prompt.main(["--fast-cmd", "make unit", "--branch-base", "0123abcdef", "branch", str(spec)])
    out, _ = capsysbinary.readouterr()

    assert (code, re.findall(rb"wording-of-(\w+)", out)) == (0, [row.encode() for row in named])


def test_main_separates_the_branch_prompts_spec_row_blocks_from_several_spec_lines_with_a_blank_line_6558(
        tmp_path, monkeypatch, capsysbinary, fake_processes, build_verify_prompt):
    monkeypatch.chdir(tmp_path)
    spec = tmp_path / "issue.md"
    spec.write_bytes(b"Spec: specs/prd-zz.md , rows ZZ1\nSpec: specs/prd-yy.md , rows YY1\n")

    def show(line, **_):
        if line.endswith("0123abcdef:specs/prd-zz.md"):
            return (0, "| ZZ1 | first-file-wording |\n", "")
        return (0, "| YY1 | second-file-wording |\n", "") if line.endswith("0123abcdef:specs/prd-yy.md") else (1, "", "")

    fake_processes.answers({"git ls-files": every_file_tracked, "git show": show}, default=(0, "", ""))
    code = build_verify_prompt.main(["--fast-cmd", "make unit", "--branch-base", "0123abcdef", "branch", str(spec)])
    out, _ = capsysbinary.readouterr()

    assert (code, b"| ZZ1 | first-file-wording |\n\n| YY1 | second-file-wording |" in out) == (0, True)


def test_main_takes_only_lines_that_start_with_a_pipe_as_the_branch_prompts_spec_rows_6558(
        tmp_path, monkeypatch, capsysbinary, fake_processes, build_verify_prompt):
    monkeypatch.chdir(tmp_path)
    spec = tmp_path / "issue.md"
    spec.write_bytes(b"Spec: specs/prd-zz.md , rows ZZ1\n")
    at_base = "Prose naming | ZZ1 | mid-line-pipe-wording\n| ZZ1 | table-row-wording |\n"

    def show(line, **_):
        return (0, at_base, "") if line.endswith("0123abcdef:specs/prd-zz.md") else (1, "", "")

    fake_processes.answers({"git ls-files": every_file_tracked, "git show": show}, default=(0, "", ""))
    code = build_verify_prompt.main(["--fast-cmd", "make unit", "--branch-base", "0123abcdef", "branch", str(spec)])
    out, _ = capsysbinary.readouterr()

    assert (code, b"table-row-wording" in out, b"mid-line-pipe-wording" in out) == (0, True, False)


def test_main_reads_the_branch_prompts_spec_rows_from_a_spec_holding_non_utf8_bytes_6558(
        tmp_path, monkeypatch, capsysbinary, fake_processes, build_verify_prompt):
    monkeypatch.chdir(tmp_path)
    spec = tmp_path / "issue.md"
    spec.write_bytes(b"Frob \xff\xfe must nitz.\n\nSpec: specs/prd-zz.md , rows ZZ1\n")

    def show(line, **_):
        return (0, "| ZZ1 | named-row-wording |\n", "") if line.endswith("0123abcdef:specs/prd-zz.md") else (1, "", "")

    fake_processes.answers({"git ls-files": every_file_tracked, "git show": show}, default=(0, "", ""))
    code = build_verify_prompt.main(["--fast-cmd", "make unit", "--branch-base", "0123abcdef", "branch", str(spec)])
    out, _ = capsysbinary.readouterr()

    assert (code, b"Frob \xff\xfe must nitz." in out, b"| ZZ1 | named-row-wording |" in out) == (0, True, True)


def test_main_renders_the_branch_prompt_without_rows_and_names_the_spec_file_absent_at_the_branch_base(
        tmp_path, monkeypatch, capsysbinary, fake_processes, build_verify_prompt):
    monkeypatch.chdir(tmp_path)
    spec = tmp_path / "issue.md"
    spec.write_bytes(b"Frob must nitz.\n\nSpec: specs/prd-new.md , rows ZZ1\n")

    def show(line, **_):
        return (128, "", "fatal: path 'specs/prd-new.md' does not exist in '0123abcdef'\n")

    fake_processes.answers({"git ls-files": every_file_tracked, "git show": show}, default=(0, "", ""))
    code = build_verify_prompt.main(["--fast-cmd", "make unit", "--branch-base", "0123abcdef", "branch", str(spec)])
    out, err = capsysbinary.readouterr()

    assert (code, b"Frob must nitz." in out, b"specs/prd-new.md" in err) == (0, True, True)


def test_main_warns_that_a_spec_path_absent_at_the_branch_base_has_its_rows_left_out_6558(
        tmp_path, monkeypatch, capsysbinary, fake_processes, build_verify_prompt):
    monkeypatch.chdir(tmp_path)
    spec = tmp_path / "issue.md"
    spec.write_bytes(b"Spec: specs/prd-new.md , rows ZZ1\n")

    def show(line, **_):
        return (128, "", "fatal: path 'specs/prd-new.md' does not exist in '0123abcdef'\n")

    fake_processes.answers({"git ls-files": every_file_tracked, "git show": show}, default=(0, "", ""))
    code = build_verify_prompt.main(["--fast-cmd", "make unit", "--branch-base", "0123abcdef", "branch", str(spec)])
    _, err = capsysbinary.readouterr()

    assert (code, err) == (
        0, b"build-verify-prompt: specs/prd-new.md is not at the branch base 0123abcdef; its rows are left out\n")


def test_main_keeps_the_second_spec_files_rows_when_the_first_is_absent_at_the_branch_base_6558(
        tmp_path, monkeypatch, capsysbinary, fake_processes, build_verify_prompt):
    monkeypatch.chdir(tmp_path)
    spec = tmp_path / "issue.md"
    spec.write_bytes(b"Spec: specs/prd-new.md , rows ZZ1\nSpec: specs/prd-yy.md , rows YY1\n")

    def show(line, **_):
        if line.endswith("0123abcdef:specs/prd-yy.md"):
            return (0, "| YY1 | second-file-wording |\n", "")
        return (128, "", "fatal: path does not exist in '0123abcdef'\n")

    fake_processes.answers({"git ls-files": every_file_tracked, "git show": show}, default=(0, "", ""))
    code = build_verify_prompt.main(["--fast-cmd", "make unit", "--branch-base", "0123abcdef", "branch", str(spec)])
    out, _ = capsysbinary.readouterr()

    assert (code, b"| YY1 | second-file-wording |" in out) == (0, True)


def test_main_carries_no_spec_rows_in_a_non_branch_prompt_whose_spec_file_names_a_spec_line(
        tmp_path, monkeypatch, capsysbinary, fake_processes, build_verify_prompt):
    monkeypatch.chdir(tmp_path)
    spec = tmp_path / "issue.md"
    spec.write_bytes(b"Frob must nitz.\n\nSpec: specs/prd-zz.md , rows ZZ1\n")
    at_base = "| ZZ1 | the base wording predates the run |\n"

    def show(line, **_):
        return (0, at_base, "") if ":" in line else (1, "", "")

    fake_processes.answers({"git ls-files": every_file_tracked, "git show": show}, default=(0, "", ""))
    code = build_verify_prompt.main(["--step", "the dead line is gone ⟦diff-checked⟧ ⟦criterion 2⟧", "--fast-cmd", "make unit",
                                     "--branch-base", "0123abcdef", "diff", str(spec), "4567def"])
    out, _ = capsysbinary.readouterr()

    assert (code, b"Frob must nitz." in out, b"the base wording predates the run" in out) == (0, True, False)


def test_branch_refuses_a_leaf_report_path(tmp_path, monkeypatch, capsysbinary, fake_processes, build_verify_prompt):
    monkeypatch.chdir(tmp_path)
    spec = tmp_path / "issue.md"
    spec.write_bytes(b"Frob must nitz.\n")
    fake_processes.answers({"git ls-files": every_file_tracked}, default=(0, "", ""))

    code = build_verify_prompt.main(["--fast-cmd", "make unit", "--branch-base", "0123abcdef", "branch", str(spec),
                                     ".tdd/develop-green.out"])
    out, _ = capsysbinary.readouterr()

    assert (code, out) == (2, b"")
