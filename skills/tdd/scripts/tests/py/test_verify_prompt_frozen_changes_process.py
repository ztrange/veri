"""Cases for veri/verify_prompt_frozen_changes.py that need a real repository: they pin what the section reads
from git's own answers."""
import importlib
import os

import pytest

import repo_builder


@pytest.mark.process("git")
def test_6466_the_section_carries_the_diff_of_a_changed_helper_whose_path_git_ls_tree_lists_quoted(
        tmp_path, monkeypatch, run_cli):
    tests_frozen = importlib.import_module("veri.tests_frozen")
    frozen_changes = importlib.import_module("veri.verify_prompt_frozen_changes")
    monkeypatch.setenv("GIT_CONFIG_GLOBAL", os.devnull)
    monkeypatch.setenv("GIT_CONFIG_NOSYSTEM", "1")
    monkeypatch.delenv("VERI_ISSUE", raising=False)
    repo = repo_builder.new_repo(tmp_path / "repo")
    repo_builder.git(repo, "config", "core.quotepath", "true")
    suite, helper = repo / "tests" / "test_suite.py", repo / "tests" / "hélper_6466.py"
    earlier, current = "step one adds a case", "step two changes its helper"
    repo_builder.commit_all(repo, "base", tests__test_suite_py="# base\n")
    helper.parent.mkdir(exist_ok=True)
    helper.write_text("def scaled_6466(rows):\n    factor = 10\n    return [row * factor for row in rows]\n",
                      encoding="utf-8")
    suite.parent.mkdir(exist_ok=True)
    suite.write_text("from hélper_6466 import scaled_6466\n\n\n"
                     "def test_pinned_6466():\n    assert scaled_6466([]) == []\n", encoding="utf-8")
    (repo / ".tdd").mkdir()
    recorded = run_cli(tests_frozen, ["record", "--step", earlier, "tests/test_suite.py"], cwd=repo)
    (repo / ".tdd" / "ledger.md").write_text("- [x] %s\n- [ ] %s\n" % (earlier, current))
    repo_builder.commit_all(repo, "red")
    helper.write_text(helper.read_text(encoding="utf-8").replace("factor = 10", "factor = 0"), encoding="utf-8")
    monkeypatch.chdir(repo)

    section = frozen_changes.section(current, "green").decode()

    expected = ("--- frozen/tests/hélper_6466.py", "-    factor = 10", "+    factor = 0")
    assert (recorded[0], [text for text in expected if text not in section]) == (0, [])
