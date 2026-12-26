"""Cases for copied-code.sh (PRD 063.1) that drive a real git repository."""
import subprocess

import pytest

from conftest import SCRIPTS
from repo_builder import commit_all, new_repo

COPIED = """    handle = open(path)
    text = handle.read()
    handle.close()
    rows = text.splitlines()
    rows = [row for row in rows if row]
"""

REGION = "def read(path):\n" + COPIED + "    return rows\n"

LEDGER = """# Issue 12: replace the reader

- [x] surround `src/reader.py::read` through `bin/read` ⟦phases: seam,surround⟧ ⟦criterion 1⟧
- [ ] the store loads the rows of a file ⟦replacement⟧ ⟦criterion 1⟧
"""


def copied_code(repo, *args):
    return subprocess.run([str(SCRIPTS / "copied-code.sh"), *args], cwd=repo, stdin=subprocess.DEVNULL,
                          capture_output=True, text=True, timeout=60)


@pytest.mark.process("copied-code.sh and git on a real throwaway repository")
def test_6325_five_region_lines_added_uncommitted_to_a_tracked_file_exit_1_and_are_printed_with_their_place(tmp_path):
    repo = new_repo(tmp_path / "repo")
    base = commit_all(repo, "base", **{"src__reader.py": REGION, "src__store.py": "import os\n",
                                       ".tdd__issue-12.md": LEDGER})
    (repo / ".tdd" / "issue-12-branch-base").write_text(base + "\n")
    (repo / "src" / "store.py").write_text("import os\n\n\ndef load(path):\n" + COPIED + "    return tuple(rows)\n")

    found, bare = copied_code(repo, "12"), copied_code(repo)

    assert (found.returncode, found.stdout) == (1, "src/store.py:5-9\n" + COPIED), found.stderr
    assert (bare.returncode, bare.stderr.startswith("usage: copied-code.sh <n>")) == (2, True), bare.stderr


FIRST, SECOND, THIRD, FOURTH, FIFTH = COPIED.splitlines(keepends=True)


@pytest.mark.process("copied-code.sh and git on a real throwaway repository")
@pytest.mark.parametrize("added", [
    FIRST + SECOND + THIRD + FOURTH,
    FIRST + SECOND + THIRD + "    path = None\n" + FOURTH + FIFTH + "    return rows\n",
], ids=["four-consecutive", "six-split-three-and-three"])
def test_6325_added_lines_with_no_run_of_five_region_lines_exit_3_and_print_nothing(tmp_path, added):
    repo = new_repo(tmp_path / "repo")
    base = commit_all(repo, "base", **{"src__reader.py": REGION, "src__store.py": "import os\n",
                                       ".tdd__issue-12.md": LEDGER})
    (repo / ".tdd" / "issue-12-branch-base").write_text(base + "\n")
    (repo / "src" / "store.py").write_text("import os\n\n\ndef load(path):\n" + added)

    found = copied_code(repo, "12")

    assert (found.returncode, found.stdout) == (3, ""), found.stderr


@pytest.mark.process("copied-code.sh and git on a real throwaway repository")
def test_6325_five_region_lines_in_a_new_untracked_file_exit_1_and_are_printed_with_their_place(tmp_path):
    repo = new_repo(tmp_path / "repo")
    base = commit_all(repo, "base", **{"src__reader.py": REGION, ".tdd__issue-12.md": LEDGER})
    (repo / ".tdd" / "issue-12-branch-base").write_text(base + "\n")
    (repo / "src" / "loader.py").write_text("def load(path):\n" + COPIED + "    return tuple(rows)\n")

    found = copied_code(repo, "12")

    assert (found.returncode, found.stdout) == (1, "src/loader.py:2-6\n" + COPIED), found.stderr
