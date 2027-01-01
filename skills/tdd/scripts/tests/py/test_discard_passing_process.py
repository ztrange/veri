"""Cases for discard-passing.sh that start the real entry point over a real repository."""
import subprocess

import pytest

import repo_builder
from conftest import SCRIPTS

STEP = "a widget is blue ⟦criterion 1⟧"
KEPT = "def test_kept():\r\n    assert True  \r\n\r\n\r\ndef test_also_kept():\n    assert 1"
ADDED = "\n\n\ndef test_added():\n    assert True\n"


@pytest.fixture
def run_tree(tmp_path):
    repo = repo_builder.new_repo(tmp_path / "repo")
    (repo / "tests").mkdir()
    (repo / "tests" / "test_widget.py").write_bytes(KEPT.encode())
    (repo / ".tdd").mkdir()
    (repo / ".tdd" / "issue-12.md").write_text("# Plan for #12\n\n- [ ] %s\n" % STEP)
    repo_builder.commit_all(repo, "base")
    (repo / ".tdd" / "verdict-pin.exit").write_text("0\n")
    (repo / ".tdd" / "verify-pin.reason").write_text("the widget is blue\n")
    (repo / ".tdd" / "fails-at-base.record").write_text("%s\ntests/test_new.py::test_added\n1\n" % STEP)
    return repo


def changed_outside_run_state(repo):
    return repo_builder.git(repo, "status", "--porcelain", "--untracked-files=all", "--", ".", ":(exclude).tdd")


@pytest.mark.process("git")
@pytest.mark.parametrize("path, staged", [
    ("tests/test_new.py", False),
    ("tests/deeper/test_new.py", True),
    ("tests/test_widget.py", False),
    ("tests/test_widget.py", True),
], ids=["new-file", "staged-new-file", "added-case", "staged-added-case"])
def test_6739_discard_passing_puts_every_changed_test_file_back_as_head_holds_it(run_tree, path, staged):
    changed = run_tree / path
    held = changed.read_bytes() if changed.exists() else None
    changed.parent.mkdir(exist_ok=True)
    changed.write_bytes((held or b"") + ADDED.encode())
    if staged:
        repo_builder.git(run_tree, "add", path)

    ran = subprocess.run([str(SCRIPTS / "discard-passing.sh"), "12"], cwd=run_tree, capture_output=True, text=True)

    assert ran.returncode == 0, ran.stdout + ran.stderr
    assert (changed.read_bytes() if changed.exists() else None) == held
    assert changed_outside_run_state(run_tree) == ""
