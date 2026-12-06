"""PRD 014.1: the old pages and their helpers are gone. session-cost is not among them: PRD 049.2 re-adds it."""
import subprocess

import pytest

import conftest
from conftest import ROOT, SCRIPTS

DASH = "dash" + "board"
RLOG = "render" + "-leaf-" + "log"
RLOG_PY = "render" + "_leaf_" + "log"

SWEEP_EXCLUSIONS = [
    ":!docs", ":!projects", ":!specs", ":!.tdd",
    ":!skills/tdd/scripts/veri/affected_suites.py",
    ":!skills/tdd/scripts/tests/py/unit/test_affected_suites.py",
    ":!skills/tdd/scripts/tests/py/test_affected_suites_process.py",
    ":!skills/tdd/scripts/tests/py/test_recipe_one_pytest_process.py", ":!Makefile",
    ":!**/REQUIREMENTS.md",
]


def test_no_path_under_the_prd_014_1_remove_list_exists():
    removed = [
        f"{DASH}.sh",
        f"{DASH}.html",
        f"veri/{DASH}.py",
        f"{RLOG}.sh",
        f"veri/{RLOG_PY}.py",
        f"tests/fixtures/{RLOG}",
        f"tests/py/test_{DASH}.py",
        f"tests/py/test_{RLOG_PY}.py",
    ]
    assert [p for p in removed if (SCRIPTS / p).exists()] == []


@pytest.mark.process("git: git grep -iE over the repository's tracked files")
@pytest.mark.tree_audit("every tracked file outside docs/, projects/, specs/ and .tdd/")
def test_no_tracked_file_outside_the_record_names_the_removed_scripts(monkeypatch, request):
    monkeypatch.setitem(conftest.STARTS_GIT_IN_REPOSITORY_EXEMPT, conftest.case_tail(request),
                        "the repository's own tracked files are the subject")
    pattern = "|".join([DASH, "render" + ".leaf." + "log"])
    found = subprocess.run(
        ["git", "-C", str(ROOT), "grep", "-iE", pattern, "--", ".",
         *SWEEP_EXCLUSIONS],
        capture_output=True, text=True,
    )
    assert found.returncode == 1 and found.stdout == ""


@pytest.mark.process("git: init, add and git grep in a throwaway repository")
def test_sweep_exclusions_skip_a_requirements_md_row_citing_the_dash_repo(tmp_path):
    rows = tmp_path / "skills" / "x" / "REQUIREMENTS.md"
    rows.parent.mkdir(parents=True)
    rows.write_text(f"| B1 | cites ztrange/veri-{DASH}#1 |\n")
    for argv in (["init", "-q"], ["add", "."]):
        subprocess.run(["git", "-C", str(tmp_path), *argv], check=True, capture_output=True)
    found = subprocess.run(
        ["git", "-C", str(tmp_path), "grep", "-iE", DASH, "--", ".", *SWEEP_EXCLUSIONS],
        capture_output=True, text=True,
    )
    assert found.returncode == 1 and found.stdout == ""


@pytest.mark.process("git: init, add and git grep in a throwaway repository")
def test_sweep_exclusions_still_find_a_non_requirements_file_naming_the_dash_word(tmp_path):
    notes = tmp_path / "skills" / "x" / "NOTES.md"
    notes.parent.mkdir(parents=True)
    notes.write_text(f"see the {DASH} page\n")
    for argv in (["init", "-q"], ["add", "."]):
        subprocess.run(["git", "-C", str(tmp_path), *argv], check=True, capture_output=True)
    found = subprocess.run(
        ["git", "-C", str(tmp_path), "grep", "-iE", DASH, "--", ".", *SWEEP_EXCLUSIONS],
        capture_output=True, text=True,
    )
    assert found.returncode == 0 and "skills/x/NOTES.md" in found.stdout


@pytest.mark.process("git: init, add and git grep in a throwaway repository")
def test_sweep_exclusions_still_find_a_look_alike_of_requirements_md_naming_the_dash_word(tmp_path):
    names = ["REQUIREMENTS.md.bak", "NOT_REQUIREMENTS.md"]
    for name in names:
        look_alike = tmp_path / "skills" / "x" / name
        look_alike.parent.mkdir(parents=True, exist_ok=True)
        look_alike.write_text(f"see the {DASH} page\n")
    for argv in (["init", "-q"], ["add", "."]):
        subprocess.run(["git", "-C", str(tmp_path), *argv], check=True, capture_output=True)
    found = subprocess.run(
        ["git", "-C", str(tmp_path), "grep", "-iE", DASH, "--", ".", *SWEEP_EXCLUSIONS],
        capture_output=True, text=True,
    )
    assert found.returncode == 0
    assert all(f"skills/x/{name}" in found.stdout for name in names)


def test_invisible_work_suite_samples_never_use_the_removed_page_name():
    text = ((SCRIPTS / "tests/py/unit/test_invisible_work.py").read_text()
            + (SCRIPTS / "tests/py/test_invisible_work_process.py").read_text())
    assert DASH not in text.lower()
