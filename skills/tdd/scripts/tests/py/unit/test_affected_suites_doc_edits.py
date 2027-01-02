"""In-process cases for veri/affected_suites.py: an edit to a skill document and the test files naming it."""
import importlib

import pytest
from affected_suites_support import SCRIPTS_REL, SUITES, affected_by


@pytest.fixture
def affected():
    return importlib.import_module("veri.affected_suites")


def doc_edit_with_pytest_file(fake_processes, run_cli, affected, tmp_path, doc, pytest_file):
    return affected_by(
        fake_processes, run_cli, affected, tmp_path, [doc],
        {doc: "# doc\n\nstep 2\n",
         SCRIPTS_REL + "tests/py/unit/" + pytest_file: 'def test_step():\n    open("%s").read()\n' % doc,
         SCRIPTS_REL + "tests/py/unit/test_decoy_not_mentioning_it.py": "def test_other():\n    pass\n"})


@pytest.mark.parametrize("doc, pytest_file", [
    ("SCRIPTS", "test_catalogue.py"), ("PREFLIGHT", "test_preflight_file.py"),
    ("STOPPING", "test_stopping_file.py"), ("RECONCILE", "test_reconcile_file.py"),
    ("BAIL", "test_bail_file.py"), ("PIN", "test_pin_file.py"), ("SKILL-EDIT", "test_skill_edit_file.py"),
    ("RESUME", "test_resume_file.py"), ("REVISE", "test_revise_file.py"),
    ("STRUCTURAL", "test_structural_file.py"), ("PHASED", "test_phased_file.py"),
    ("REFACTOR-KIND", "test_refactor_kind_file.py"), ("LEGACY", "test_legacy_file.py"),
])
def test_an_edit_to_a_skill_doc_prints_exactly_the_pytest_file_mentioning_it_without_widening(
        fake_processes, run_cli, affected, tmp_path, doc, pytest_file):
    assert doc_edit_with_pytest_file(fake_processes, run_cli, affected, tmp_path, "skills/tdd/%s.md" % doc,
                                     pytest_file) == (0, SUITES + "py/unit/" + pytest_file + "\n", "")


def test_an_edit_to_draft_pr_md_prints_the_two_pytest_files_naming_it_and_neither_unplaced_nor_every_suite(
        fake_processes, run_cli, affected, tmp_path):
    doc = "skills/tdd/DRAFT-PR.md"
    unit = SCRIPTS_REL + "tests/py/unit/"
    code, out, err = affected_by(
        fake_processes, run_cli, affected, tmp_path, [doc],
        {doc: "# doc\n\nstep 2\n",
         unit + "test_reads_draft_pr_a.py": 'def test_a():\n    open("%s").read()\n' % doc,
         unit + "test_reads_draft_pr_b.py": 'def test_b():\n    open("%s").read()\n' % doc,
         unit + "test_decoy_one.py": "def test_c():\n    pass\n",
         unit + "test_decoy_two.py": "def test_d():\n    pass\n"})
    assert (code, set(out.splitlines()), err) == (
        0, {unit + "test_reads_draft_pr_a.py", unit + "test_reads_draft_pr_b.py"}, "")


def test_an_edit_to_suite_repair_md_prints_the_two_pytest_files_naming_it_and_neither_unplaced_nor_every_suite(
        fake_processes, run_cli, affected, tmp_path):
    doc = "skills/tdd/SUITE-REPAIR.md"
    unit = SCRIPTS_REL + "tests/py/unit/"
    code, out, err = affected_by(
        fake_processes, run_cli, affected, tmp_path, [doc],
        {doc: "# doc\n\nstep 2\n",
         unit + "test_reads_suite_repair_a.py": 'def test_a():\n    open("%s").read()\n' % doc,
         unit + "test_reads_suite_repair_b.py": 'def test_b():\n    open("%s").read()\n' % doc,
         unit + "test_decoy_one.py": "def test_c():\n    pass\n",
         unit + "test_decoy_two.py": "def test_d():\n    pass\n"})
    assert (code, set(out.splitlines()), err) == (
        0, {unit + "test_reads_suite_repair_a.py", unit + "test_reads_suite_repair_b.py"}, "")


def test_an_edit_to_diff_checked_md_prints_the_two_pytest_files_naming_it_and_neither_unplaced_nor_every_suite(
        fake_processes, run_cli, affected, tmp_path):
    doc = "skills/tdd/DIFF-CHECKED.md"
    unit = SCRIPTS_REL + "tests/py/unit/"
    code, out, err = affected_by(
        fake_processes, run_cli, affected, tmp_path, [doc],
        {doc: "# doc\n\nstep 2\n",
         unit + "test_reads_diff_checked_a.py": 'def test_a():\n    open("%s").read()\n' % doc,
         unit + "test_reads_diff_checked_b.py": 'def test_b():\n    open("%s").read()\n' % doc,
         unit + "test_decoy_one.py": "def test_c():\n    pass\n",
         unit + "test_decoy_two.py": "def test_d():\n    pass\n"})
    assert (code, set(out.splitlines()), err) == (
        0, {unit + "test_reads_diff_checked_a.py", unit + "test_reads_diff_checked_b.py"}, "")


def test_every_changed_input_prints_its_pytest_file_and_no_test_sh_path_beside_planted_bash_suites(
        fake_processes, run_cli, affected, tmp_path):
    py = SCRIPTS_REL + "tests/py/"
    touched = ["CLAUDE.md", "skills/tdd/SKILL.md", "skills/tdd/PREFLIGHT.md",
               SCRIPTS_REL + "tests/fixtures/sample.txt", SCRIPTS_REL + "prompts/develop.md",
               SCRIPTS_REL + "alpha-tool.sh", SCRIPTS_REL + "veri/beta.py"]
    files = {name: "x\n" for name in touched}
    files.update({
        py + "unit/test_reads_skill.py": 'open("skills/tdd/SKILL.md")\n',
        py + "unit/test_reads_preflight.py": 'open("skills/tdd/PREFLIGHT.md")\n',
        py + "test_alpha_tool.py": "def test_x(): pass\n",
        py + "unit/test_beta.py": "def test_x(): pass\n",
    })
    for bash in ("claude-md", "skill", "preflight", "fixtures", "prompts", "alpha-tool", "beta"):
        files[SUITES + bash + ".test.sh"] = "#!/bin/bash\n"
        files[SUITES + "unit/" + bash + ".test.sh"] = "#!/bin/bash\n"
    code, out, err = affected_by(fake_processes, run_cli, affected, tmp_path, touched, files)
    assert (code, out.splitlines(), err) == (0, sorted([
        py + "test_alpha_tool.py", py + "unit/test_beta.py",
        py + "unit/test_reads_preflight.py", py + "unit/test_reads_skill.py"]), "")
