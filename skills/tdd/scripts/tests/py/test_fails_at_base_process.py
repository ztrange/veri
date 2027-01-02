"""Cases for fails-at-base.sh (PRD 050.3b D12) that drive a real git repository."""
import importlib
import os
import re
import shutil
import subprocess

import pytest

from conftest import ROOT, SCRIPTS
from repo_builder import commit_all, git, new_repo
from test_run_dir_process import bare_repository, separate_git_dir, submodule

CLAUDE = "veri: one test file: PYTHONPATH=. python3 \"$1\"\n"


def run_printed_case(tmp_path, path, title, script):
    """fails-at-base.sh on <path>::<title>, where <path> is a shell <script> the one-test-file command runs."""
    repo = new_repo(tmp_path / "repo")
    base = commit_all(repo, "base", **{"CLAUDE.md": "veri: one test file: sh \"$1\"\n"})
    commit_all(repo, "run", **{path: script})
    (repo / ".tdd").mkdir()
    (repo / ".tdd" / "issue-7-branch-base").write_text(base + "\n")
    return subprocess.run([str(SCRIPTS / "fails-at-base.sh"), "7", "%s::%s" % (path, title)], cwd=repo,
                          stdin=subprocess.DEVNULL, capture_output=True, text=True, timeout=60)


@pytest.mark.process("fails-at-base.sh, git worktree and the one-test-file command, all real, in a throwaway repository")
def test_5382_a_case_over_a_function_added_after_the_base_fails_there_and_one_over_an_old_function_does_not(tmp_path):
    repo = new_repo(tmp_path / "repo")
    base = commit_all(repo, "base", **{"calc.py": "def old():\n    return 1\n", "CLAUDE.md": CLAUDE})
    commit_all(repo, "run", **{"calc.py": "def old():\n    return 1\n\n\ndef new():\n    return 2\n",
                               "tests/test_new.py": "import calc\nassert calc.new() == 2\n",
                               "tests/test_old.py": "import calc\nassert calc.old() == 1\n"})
    (repo / ".tdd").mkdir()
    (repo / ".tdd" / "issue-7-branch-base").write_text(base + "\n")
    before = git(repo, "worktree", "list")

    def run(case):
        return subprocess.run([str(SCRIPTS / "fails-at-base.sh"), "7", case], cwd=repo, stdin=subprocess.DEVNULL,
                              capture_output=True, text=True, timeout=60)

    added, held = run("tests/test_new.py"), run("tests/test_old.py")

    assert (added.returncode, held.returncode) == (0, 1), added.stderr + held.stderr
    assert git(repo, "worktree", "list") == before


@pytest.mark.process("fails-at-base.sh, git worktree and the one-test-file command, all real, in a throwaway repository")
def test_5382_a_case_importing_a_module_first_added_after_the_base_fails_there(tmp_path):
    repo = new_repo(tmp_path / "repo")
    base = commit_all(repo, "base", **{"calc.py": "def old():\n    return 1\n", "CLAUDE.md": CLAUDE})
    commit_all(repo, "run", **{"fresh.py": "def made():\n    return 3\n",
                               "tests/test_fresh.py": "import fresh\nassert fresh.made() == 3\n"})
    (repo / ".tdd").mkdir()
    (repo / ".tdd" / "issue-7-branch-base").write_text(base + "\n")
    before = git(repo, "worktree", "list")

    result = subprocess.run([str(SCRIPTS / "fails-at-base.sh"), "7", "tests/test_fresh.py"], cwd=repo,
                            stdin=subprocess.DEVNULL, capture_output=True, text=True, timeout=60)

    assert result.returncode == 0, result.stderr
    assert git(repo, "worktree", "list") == before


@pytest.mark.process("fails-at-base.sh, git worktree and the one-test-file command, all real, in a throwaway repository")
def test_5382_an_uncommitted_case_over_a_function_the_base_held_passes_there_and_exits_1(tmp_path):
    repo = new_repo(tmp_path / "repo")
    base = commit_all(repo, "base", **{"calc.py": "def old():\n    return 1\n", "CLAUDE.md": CLAUDE})
    commit_all(repo, "run", **{"calc.py": "def old():\n    return 1\n\n\ndef new():\n    return 2\n"})
    (repo / ".tdd").mkdir()
    (repo / ".tdd" / "issue-7-branch-base").write_text(base + "\n")
    (repo / "tests").mkdir()
    (repo / "tests" / "test_old.py").write_text("import calc\nassert calc.old() == 1\n")

    result = subprocess.run([str(SCRIPTS / "fails-at-base.sh"), "7", "tests/test_old.py"], cwd=repo,
                            stdin=subprocess.DEVNULL, capture_output=True, text=True, timeout=60)

    assert result.returncode == 1, result.stderr


@pytest.mark.process("fails-at-base.sh, git worktree and the one-test-file command, all real, in a throwaway repository")
def test_5382_more_than_two_arguments_exit_2_with_the_usage_line_and_run_no_case(tmp_path):
    repo = new_repo(tmp_path / "repo")
    marker = tmp_path / "ran"
    base = commit_all(repo, "base", **{"calc.py": "def old():\n    return 1\n", "CLAUDE.md": CLAUDE})
    commit_all(repo, "run", **{"tests/test_marks.py": "open(%r, 'w').close()\nassert False\n" % str(marker)})
    (repo / ".tdd").mkdir()
    (repo / ".tdd" / "issue-7-branch-base").write_text(base + "\n")

    result = subprocess.run([str(SCRIPTS / "fails-at-base.sh"), "7", "tests/test_marks.py", "extra"], cwd=repo,
                            stdin=subprocess.DEVNULL, capture_output=True, text=True, timeout=60)

    assert (result.returncode, "usage: fails-at-base.sh" in result.stderr, marker.exists()) == (2, True, False), result.stderr


@pytest.mark.process("fails-at-base.sh, git worktree and the one-test-file command, all real, in a throwaway repository")
def test_5382_a_run_with_no_branch_base_record_exits_2_naming_the_record_and_runs_no_case(tmp_path):
    repo = new_repo(tmp_path / "repo")
    marker = tmp_path / "ran"
    commit_all(repo, "base", **{"calc.py": "def old():\n    return 1\n", "CLAUDE.md": CLAUDE,
                                "tests/test_marks.py": "open(%r, 'w').close()\nassert False\n" % str(marker)})
    (repo / ".tdd").mkdir()

    result = subprocess.run([str(SCRIPTS / "fails-at-base.sh"), "7", "tests/test_marks.py"], cwd=repo,
                            stdin=subprocess.DEVNULL, capture_output=True, text=True, timeout=60)

    assert (result.returncode, "issue-7-branch-base" in result.stderr, marker.exists()) == (2, True, False), result.stderr


@pytest.mark.process("fails-at-base.sh, git worktree and the one-test-file command, all real, in a throwaway repository")
def test_5382_a_branch_base_record_naming_no_commit_exits_2_naming_the_record_and_what_it_holds_and_runs_no_case(tmp_path):
    repo = new_repo(tmp_path / "repo")
    marker = tmp_path / "ran"
    commit_all(repo, "base", **{"calc.py": "def old():\n    return 1\n", "CLAUDE.md": CLAUDE,
                                "tests/test_marks.py": "open(%r, 'w').close()\nassert False\n" % str(marker)})
    (repo / ".tdd").mkdir()
    (repo / ".tdd" / "issue-7-branch-base").write_text("not-a-commit-0123\n")

    result = subprocess.run([str(SCRIPTS / "fails-at-base.sh"), "7", "tests/test_marks.py"], cwd=repo,
                            stdin=subprocess.DEVNULL, capture_output=True, text=True, timeout=60)

    named = "issue-7-branch-base" in result.stderr and "not-a-commit-0123" in result.stderr
    assert (result.returncode, named, marker.exists()) == (2, True, False), result.stderr


@pytest.mark.process("fails-at-base.sh, git worktree and the one-test-file command, all real, in a throwaway repository")
def test_5382_a_case_run_that_exits_127_exits_2_naming_the_exit_code_and_is_not_read_as_failing_at_the_base(tmp_path):
    repo = new_repo(tmp_path / "repo")
    base = commit_all(repo, "base", **{"calc.py": "def old():\n    return 1\n", "CLAUDE.md": CLAUDE})
    commit_all(repo, "run", **{"tests/test_gone.py": "import os\nos._exit(127)\n"})
    (repo / ".tdd").mkdir()
    (repo / ".tdd" / "issue-7-branch-base").write_text(base + "\n")
    before = git(repo, "worktree", "list")

    result = subprocess.run([str(SCRIPTS / "fails-at-base.sh"), "7", "tests/test_gone.py"], cwd=repo,
                            stdin=subprocess.DEVNULL, capture_output=True, text=True, timeout=60)

    assert (result.returncode, "127" in result.stderr, git(repo, "worktree", "list")) == (2, True, before), result.stderr


@pytest.mark.process("fails-at-base.sh, git worktree and the one-test-file command, all real, in a throwaway repository")
def test_5778_run_from_a_linked_worktree_it_reads_the_main_trees_branch_base_record(tmp_path):
    repo = new_repo(tmp_path / "repo")
    base = commit_all(repo, "base", **{"calc.py": "def old():\n    return 1\n", "CLAUDE.md": CLAUDE})
    commit_all(repo, "run", **{"calc.py": "def old():\n    return 1\n\n\ndef new():\n    return 2\n",
                               "tests/test_new.py": "import calc\nassert calc.new() == 2\n"})
    (repo / ".tdd").mkdir()
    (repo / ".tdd" / "issue-7-branch-base").write_text(base + "\n")
    run_wt = tmp_path / "run-wt"
    git(repo, "worktree", "add", "--detach", str(run_wt), "HEAD")

    result = subprocess.run([str(SCRIPTS / "fails-at-base.sh"), "7", "tests/test_new.py"], cwd=run_wt,
                            stdin=subprocess.DEVNULL, capture_output=True, text=True, timeout=60)

    assert result.returncode == 0, result.stderr


@pytest.mark.process("fails-at-base.sh, git worktree and the setup and one-test-file commands, all real, in a throwaway repository")
def test_5778_the_setup_line_runs_in_the_scratch_worktree_before_the_case(tmp_path):
    claude = ("veri: setup: printf '#!/bin/sh\\nexec python3 \"$1\"\\n' > runner.sh && chmod +x runner.sh\n"
              "veri: one test file: PYTHONPATH=. ./runner.sh \"$1\"\n")
    repo = new_repo(tmp_path / "repo")
    base = commit_all(repo, "base", **{"calc.py": "def old():\n    return 1\n", "CLAUDE.md": claude})
    commit_all(repo, "run", **{"calc.py": "def old():\n    return 1\n\n\ndef new():\n    return 2\n",
                               "tests/test_new.py": "import calc\nassert calc.new() == 2\n"})
    (repo / ".tdd").mkdir()
    (repo / ".tdd" / "issue-7-branch-base").write_text(base + "\n")

    result = subprocess.run([str(SCRIPTS / "fails-at-base.sh"), "7", "tests/test_new.py"], cwd=repo,
                            stdin=subprocess.DEVNULL, capture_output=True, text=True, timeout=60)

    assert result.returncode == 0, result.stderr


@pytest.mark.process("fails-at-base.sh, git worktree and the veri.toml setup and one-test-file commands, all real, in a throwaway repository")
def test_6840_the_veri_toml_setup_command_of_the_scratch_worktree_runs_ahead_of_its_claude_md_line(tmp_path):
    claude = "veri: setup: exit 3\nveri: one test file: PYTHONPATH=. ./runner.sh \"$1\"\n"
    toml = ("[commands]\n"
            "setup = '''printf '#!/bin/sh\\nexec python3 \"$1\"\\n' > runner.sh && chmod +x runner.sh'''\n")
    repo = new_repo(tmp_path / "repo")
    base = commit_all(repo, "base", **{"calc.py": "def old():\n    return 1\n", "CLAUDE.md": claude,
                                       "veri.toml": toml})
    commit_all(repo, "run", **{"calc.py": "def old():\n    return 1\n\n\ndef new():\n    return 2\n",
                               "veri.toml": "[commands]\nsetup = 'exit 4'\n",
                               "tests/test_new.py": "import calc\nassert calc.new() == 2\n"})
    (repo / ".tdd").mkdir()
    (repo / ".tdd" / "issue-7-branch-base").write_text(base + "\n")

    result = subprocess.run([str(SCRIPTS / "fails-at-base.sh"), "7", "tests/test_new.py"], cwd=repo,
                            stdin=subprocess.DEVNULL, capture_output=True, text=True, timeout=60)

    assert result.returncode == 0, result.stderr


@pytest.mark.process("fails-at-base.sh, git worktree and the setup command, all real, in a throwaway repository")
def test_5778_a_setup_line_ending_non_zero_exits_2_naming_the_code_and_runs_no_case(tmp_path):
    marker = tmp_path / "ran"
    claude = "veri: setup: exit 3\nveri: one test file: PYTHONPATH=. python3 \"$1\"\n"
    repo = new_repo(tmp_path / "repo")
    base = commit_all(repo, "base", **{"calc.py": "def old():\n    return 1\n", "CLAUDE.md": claude})
    commit_all(repo, "run", **{"tests/test_marks.py": "open(%r, 'w').close()\nassert False\n" % str(marker)})
    (repo / ".tdd").mkdir()
    (repo / ".tdd" / "issue-7-branch-base").write_text(base + "\n")

    result = subprocess.run([str(SCRIPTS / "fails-at-base.sh"), "7", "tests/test_marks.py"], cwd=repo,
                            stdin=subprocess.DEVNULL, capture_output=True, text=True, timeout=60)

    named = "the setup command ended with 3" in result.stderr
    assert (result.returncode, named, marker.exists()) == (2, True, False), result.stderr


@pytest.mark.process("fails-at-base.sh, git worktree and the one-test-file command, all real, in a throwaway repository")
def test_5845_a_one_file_run_exiting_1_that_names_the_case_still_exits_0(tmp_path):
    claude = "veri: one test file: echo \"--- FAIL: TestAdds (0.00s)\"; exit 1\n"
    repo = new_repo(tmp_path / "repo")
    base = commit_all(repo, "base", **{"calc.py": "def old():\n    return 1\n", "CLAUDE.md": claude})
    commit_all(repo, "run", **{"pkg/calc_test.go": "package pkg\n"})
    (repo / ".tdd").mkdir()
    (repo / ".tdd" / "issue-7-branch-base").write_text(base + "\n")

    result = subprocess.run([str(SCRIPTS / "fails-at-base.sh"), "7", "pkg/calc_test.go::TestAdds"], cwd=repo,
                            stdin=subprocess.DEVNULL, capture_output=True, text=True, timeout=60)

    assert result.returncode == 0, result.stderr


@pytest.mark.process("fails-at-base.sh, git worktree and the one-test-file command, all real, in a throwaway repository")
def test_5967_a_case_that_passes_only_through_the_runs_change_to_a_conftest_fails_at_base(tmp_path):
    repo = new_repo(tmp_path / "repo")
    base = commit_all(repo, "base", **{"calc.py": "def old():\n    return 1\n", "CLAUDE.md": CLAUDE,
                                       "tests/conftest.py": "GUARD = False\n"})
    commit_all(repo, "run", **{"tests/conftest.py": "GUARD = True\n",
                               "tests/test_guard.py": "import conftest\nassert conftest.GUARD\n"})
    (repo / ".tdd").mkdir()
    (repo / ".tdd" / "issue-7-branch-base").write_text(base + "\n")

    result = subprocess.run([str(SCRIPTS / "fails-at-base.sh"), "7", "tests/test_guard.py"], cwd=repo,
                            stdin=subprocess.DEVNULL, capture_output=True, text=True, timeout=60)

    assert result.returncode == 0, result.stderr


@pytest.mark.process("fails-at-base.sh, git worktree and the one-test-file command, all real, in a throwaway repository")
def test_5967_a_changed_case_file_passing_against_the_base_conftest_is_kept_at_head_and_exits_1(tmp_path):
    repo = new_repo(tmp_path / "repo")
    base = commit_all(repo, "base", **{"CLAUDE.md": CLAUDE, "tests/conftest.py": "GUARD = False\n",
                                       "tests/test_guard.py": "assert False\n"})
    commit_all(repo, "run", **{"tests/conftest.py": "GUARD = True\n",
                               "tests/test_guard.py": "import conftest\nassert not conftest.GUARD\n"})
    (repo / ".tdd").mkdir()
    (repo / ".tdd" / "issue-7-branch-base").write_text(base + "\n")

    result = subprocess.run([str(SCRIPTS / "fails-at-base.sh"), "7", "tests/test_guard.py"], cwd=repo,
                            stdin=subprocess.DEVNULL, capture_output=True, text=True, timeout=60)

    assert result.returncode == 1, result.stderr


@pytest.mark.process("fails-at-base.sh, git worktree and the one-test-file command, all real, in a throwaway repository")
def test_6120_a_pytest_node_id_still_reaches_the_one_test_file_command_whole_as_its_first_argument(tmp_path):
    got = tmp_path / "got"
    claude = "veri: one test file: printf '%%s' \"$1\" > '%s'\n" % got
    repo = new_repo(tmp_path / "repo")
    base = commit_all(repo, "base", **{"CLAUDE.md": claude})
    commit_all(repo, "run", **{"tests/test_calc.py": "def test_adds():\n    pass\n"})
    (repo / ".tdd").mkdir()
    (repo / ".tdd" / "issue-7-branch-base").write_text(base + "\n")

    result = subprocess.run([str(SCRIPTS / "fails-at-base.sh"), "7", "tests/test_calc.py::test_adds"], cwd=repo,
                            stdin=subprocess.DEVNULL, capture_output=True, text=True, timeout=60)

    assert (result.returncode, got.read_text()) == (1, "tests/test_calc.py::test_adds"), result.stderr


@pytest.mark.process("fails-at-base.sh, git worktree and the one-test-file command, all real, in a throwaway repository")
def test_6120_a_non_python_case_passing_at_the_base_runs_its_file_by_path_alone_and_exits_1(tmp_path):
    claude = ("veri: one test file: [ -f \"$1\" ] || { echo \"No tests found, exiting with code 1. Pattern: $1\"; "
              "exit 1; }; sh \"$1\"\n")
    repo = new_repo(tmp_path / "repo")
    base = commit_all(repo, "base", **{"CLAUDE.md": claude})
    commit_all(repo, "run", **{"a.test.ts": "echo '✓ adds two numbers (2 ms)'\n"})
    (repo / ".tdd").mkdir()
    (repo / ".tdd" / "issue-7-branch-base").write_text(base + "\n")

    result = subprocess.run([str(SCRIPTS / "fails-at-base.sh"), "7", "a.test.ts::adds two numbers"], cwd=repo,
                            stdin=subprocess.DEVNULL, capture_output=True, text=True, timeout=60)

    assert result.returncode == 1, result.stderr


@pytest.mark.process("fails-at-base.sh, git worktree and the one-test-file command, all real, in a throwaway repository")
def test_6120_a_non_python_case_whose_own_result_line_says_failed_exits_0_beside_other_failing_and_passing_cases(tmp_path):
    result = run_printed_case(tmp_path, "a.test.ts", "adds two numbers",
                              "echo '✓ keeps zero (1 ms)'\necho '✕ subtracts two numbers (2 ms)'\n"
                              "echo '✕ adds two numbers (3 ms)'\nexit 1\n")

    assert result.returncode == 0, result.stderr


@pytest.mark.process("fails-at-base.sh, git worktree and the one-test-file command, all real, in a throwaway repository")
def test_6120_a_non_python_case_whose_own_result_line_says_passed_exits_1_though_another_case_of_its_file_failed(tmp_path):
    result = run_printed_case(tmp_path, "a.test.ts", "adds two numbers",
                              "echo '✓ adds two numbers (2 ms)'\n"
                              "echo '✕ subtracts two numbers (3 ms)'\nexit 1\n")

    assert result.returncode == 1, result.stderr


@pytest.mark.process("fails-at-base.sh, git worktree and the one-test-file command, all real, in a throwaway repository")
def test_6120_a_non_python_run_exiting_0_that_never_prints_the_cases_own_result_exits_2_naming_the_case(tmp_path):
    claude = ("veri: one test file: [ -f \"$1\" ] || { echo \"No tests found, exiting with code 1. Pattern: $1\"; "
              "exit 1; }; echo \"PASS $1\"\n")
    repo = new_repo(tmp_path / "repo")
    base = commit_all(repo, "base", **{"CLAUDE.md": claude, "a.test.ts": "ok\n"})
    (repo / ".tdd").mkdir()
    (repo / ".tdd" / "issue-7-branch-base").write_text(base + "\n")

    result = subprocess.run([str(SCRIPTS / "fails-at-base.sh"), "7", "a.test.ts::adds two numbers"], cwd=repo,
                            stdin=subprocess.DEVNULL, capture_output=True, text=True, timeout=60)

    assert (result.returncode, "adds two numbers" in result.stderr) == (2, True), result.stderr


@pytest.mark.process("fails-at-base.sh, git worktree and the one-test-file command, all real, in a throwaway repository")
def test_6120_a_non_python_run_exiting_1_that_holds_the_case_name_only_outside_its_own_result_line_exits_2_naming_it(tmp_path):
    result = run_printed_case(tmp_path, "a.test.ts", "adds two numbers",
                              "echo '✕ adds two numbers quickly (3 ms)'\n"
                              "echo 'Ran all test suites with tests matching \"adds two numbers\".'\n"
                              "exit 1\n")

    assert (result.returncode, "adds two numbers" in result.stderr) == (2, True), result.stderr


@pytest.mark.process("fails-at-base.sh, git worktree and the one-test-file command, all real, in a throwaway repository")
def test_6120_a_non_python_run_showing_both_a_passed_and_a_failed_line_under_the_cases_title_exits_2_naming_it(tmp_path):
    result = run_printed_case(tmp_path, "a.test.ts", "adds two numbers",
                              "echo '✓ adds two numbers (2 ms)'\necho '✕ adds two numbers (3 ms)'\n"
                              "exit 1\n")

    assert (result.returncode, "adds two numbers" in result.stderr) == (2, True), result.stderr


@pytest.mark.process("fails-at-base.sh, git worktree and the one-test-file command, all real, in a throwaway repository")
def test_6120_a_vitest_failed_line_with_file_and_describe_names_and_a_bare_duration_exits_0(tmp_path):
    result = run_printed_case(tmp_path, "a.test.ts", "adds two numbers",
                              "echo ' × a.test.ts > math > adds two numbers 3ms'\nexit 1\n")

    assert result.returncode == 0, result.stderr


@pytest.mark.process("fails-at-base.sh, git worktree and the one-test-file command, all real, in a throwaway repository")
def test_6120_a_vitest_passed_line_with_file_and_describe_names_and_a_bare_duration_exits_1(tmp_path):
    result = run_printed_case(tmp_path, "a.test.ts", "adds two numbers",
                              "echo ' ✓ a.test.ts > math > adds two numbers 2ms'\nexit 0\n")

    assert result.returncode == 1, result.stderr


@pytest.mark.process("fails-at-base.sh, git worktree and the one-test-file command, all real, in a throwaway repository")
def test_6120_a_go_passed_line_is_read_as_the_cases_own_result_and_exits_1(tmp_path):
    result = run_printed_case(tmp_path, "pkg/calc_test.go", "TestAdds", "echo '--- PASS: TestAdds (0.00s)'\nexit 0\n")

    assert result.returncode == 1, result.stderr


@pytest.mark.process("fails-at-base.sh, git worktree and the one-test-file command, all real, in a throwaway repository")
def test_6120_a_vitest_failed_top_level_line_with_a_bare_duration_exits_0(tmp_path):
    result = run_printed_case(tmp_path, "a.test.ts", "adds two numbers", "echo '   × adds two numbers 3ms'\nexit 1\n")

    assert result.returncode == 0, result.stderr


@pytest.mark.process("fails-at-base.sh, git worktree and the one-test-file command, all real, in a throwaway repository")
def test_6120_a_non_python_run_exiting_0_that_shows_the_case_only_as_failed_exits_2_naming_it(tmp_path):
    result = run_printed_case(tmp_path, "a.test.ts", "adds two numbers", "echo '✕ adds two numbers (3 ms)'\nexit 0\n")

    assert (result.returncode, "adds two numbers" in result.stderr) == (2, True), result.stderr


@pytest.mark.process("fails-at-base.sh, git worktree and the one-test-file command, all real, in a throwaway repository")
def test_6154_a_playwright_failed_list_line_for_the_title_after_a_describe_exits_0(tmp_path):
    result = run_printed_case(tmp_path, "walk.spec.ts", "reaches the end",
                              "echo '  ✘  1 [project] › dir/walk.spec.ts:239:1 › the walk "
                              "› reaches the end (10.7s)'\nexit 1\n")

    assert result.returncode == 0, result.stderr


@pytest.mark.process("fails-at-base.sh, git worktree and the one-test-file command, all real, in a throwaway repository")
def test_6154_a_playwright_passed_list_line_for_the_title_with_no_describe_exits_1(tmp_path):
    result = run_printed_case(tmp_path, "walk.spec.ts", "reaches the end",
                              "echo '  ✓  1 [project] › dir/walk.spec.ts:239:1 "
                              "› reaches the end (10.7s)'\nexit 0\n")

    assert result.returncode == 1, result.stderr


@pytest.mark.process("fails-at-base.sh, git worktree and the one-test-file command, all real, in a throwaway repository")
@pytest.mark.parametrize("duration", ["345ms", "1.2m"])
def test_6154_a_playwright_list_line_timed_in_ms_or_minutes_is_read_as_the_cases_result(tmp_path, duration):
    result = run_printed_case(tmp_path, "walk.spec.ts", "reaches the end",
                              "echo '  ✘  1 [project] › dir/walk.spec.ts:239:1 "
                              "› reaches the end (%s)'\nexit 1\n" % duration)

    assert result.returncode == 0, result.stderr


@pytest.mark.process("fails-at-base.sh, git worktree and the one-test-file command, all real, in a throwaway repository")
def test_6154_a_playwright_list_line_with_a_retry_suffix_before_the_duration_is_read_as_the_cases_result(tmp_path):
    result = run_printed_case(tmp_path, "walk.spec.ts", "reaches the end",
                              "echo '  ✘  2 [project] › dir/walk.spec.ts:239:1 "
                              "› reaches the end (retry #1) (10.7s)'\nexit 1\n")

    assert result.returncode == 0, result.stderr


@pytest.mark.process("fails-at-base.sh, git worktree and the one-test-file command, all real, in a throwaway repository")
@pytest.mark.parametrize("mark, ends, answers", [("\x1b[32m✓", 0, 1), ("\x1b[31m×", 1, 0)], ids=["passed", "failed"])
def test_6161_a_vitest_result_line_carrying_ansi_colour_codes_is_read_as_the_cases_result(tmp_path, mark, ends, answers):
    result = run_printed_case(tmp_path, "src/a.test.ts", "adds two numbers",
                              "echo ' %s\x1b[39m src/a.test.ts\x1b[2m > \x1b[22madds two numbers\x1b[32m 2\x1b[2mms"
                              "\x1b[22m\x1b[39m'\nexit %d\n" % (mark, ends))

    assert result.returncode == answers, result.stderr


@pytest.mark.process("fails-at-base.sh, git worktree and the one-test-file command, all real, in a throwaway repository")
def test_6161_a_passed_line_coloured_with_a_multi_parameter_code_exits_1(tmp_path):
    result = run_printed_case(tmp_path, "src/a.test.ts", "adds two numbers",
                              "echo ' \x1b[1;32m✓\x1b[0m src/a.test.ts > adds two numbers 2ms'\nexit 0\n")

    assert result.returncode == 1, result.stderr


@pytest.mark.process("fails-at-base.sh, git worktree and the one-test-file command, all real, in a throwaway repository")
def test_6161_a_passing_run_that_never_names_the_case_exits_2_saying_what_the_one_test_file_command_must_print(tmp_path):
    result = run_printed_case(tmp_path, "src/a.test.ts", "adds two numbers",
                              "echo ' ✓ src/a.test.ts (3 tests) 13ms'\nexit 0\n")

    said = [part in result.stderr for part in ("veri: one test file:", "one line per case", "--reporter=verbose")]
    assert (result.returncode, said) == (2, [True, True, True]), result.stderr


@pytest.mark.process("fails-at-base.sh, git worktree and the one-test-file command, all real, in a throwaway repository")
@pytest.mark.parametrize("line, ends", [(" × adds two numbers 3ms", 0)], ids=["ends-0-shown-only-failed"])
def test_6161_a_refusal_other_than_a_passing_run_never_naming_the_case_does_not_name_the_verbose_reporter(
        tmp_path, line, ends):
    result = run_printed_case(tmp_path, "src/a.test.ts", "adds two numbers", "echo '%s'\nexit %d\n" % (line, ends))

    assert (result.returncode, "--reporter=verbose" in result.stderr) == (2, False), result.stderr


@pytest.mark.process("fails-at-base.sh, git worktree and the one-test-file command, all real, in a throwaway repository")
def test_6286_a_go_package_that_does_not_build_at_the_base_never_names_the_case_and_exits_0(tmp_path):
    result = run_printed_case(tmp_path, "pkg/calc_test.go", "TestAdds",
                              "printf '# m/p\\n./calc_test.go:9:2: undefined: Add\\n'\n"
                              "printf 'FAIL\\tm/p [build failed]\\nFAIL\\n'\nexit 1\n")

    assert result.returncode == 0, result.stderr


@pytest.mark.process("fails-at-base.sh, git worktree and the one-test-file command, all real, in a throwaway repository")
def test_6286_a_go_setup_failure_that_never_names_the_case_still_exits_2_with_the_never_showed_message(tmp_path):
    result = run_printed_case(tmp_path, "pkg/calc_test.go", "TestAdds",
                              "printf '# m/p\\npattern ./...: cannot load\\n'\n"
                              "printf 'FAIL\\tm/p [setup failed]\\nFAIL\\n'\nexit 1\n")

    assert (result.returncode, result.stderr) == (
        2, "fails-at-base: the run never showed the result of the case TestAdds, no answer\n")


@pytest.mark.process("fails-at-base.sh, git worktree and the one-test-file command, all real, in a throwaway repository")
@pytest.mark.parametrize("passed, other", [
    ("ok 1 - adds two numbers", "not ok 2 - subtracts two numbers"),
    ("    ok 1 - adds two numbers (0.94186ms)", "not ok 2 - subtracts two numbers"),
    ("✔ adds two numbers (0.94186ms)", "✖ subtracts two numbers (1.5ms)"),
    ("  ✔ adds two numbers (0.94186ms)", "✖ subtracts two numbers (1.5ms)"),
], ids=["tap", "tap-indented", "spec", "spec-indented"])
def test_6278_a_node_test_passed_line_is_read_as_the_cases_own_result_and_exits_1_though_another_case_failed(
        tmp_path, passed, other):
    result = run_printed_case(tmp_path, "a.test.mjs", "adds two numbers",
                              "echo '%s'\necho '%s'\nexit 1\n" % (passed, other))

    assert result.returncode == 1, result.stderr


@pytest.mark.process("fails-at-base.sh, git worktree and the one-test-file command, all real, in a throwaway repository")
@pytest.mark.parametrize("failed, other", [
    ("not ok 1 - adds two numbers", "ok 2 - subtracts two numbers"),
    ("    not ok 1 - adds two numbers (0.733497ms)", "ok 2 - subtracts two numbers"),
    ("✖ adds two numbers (0.733497ms)", "✔ subtracts two numbers (1.5ms)"),
    ("  ✖ adds two numbers (0.733497ms)", "✔ subtracts two numbers (1.5ms)"),
], ids=["tap", "tap-indented", "spec", "spec-indented"])
def test_6278_a_node_test_failed_line_is_read_as_the_cases_own_failed_result_and_exits_0(tmp_path, failed, other):
    result = run_printed_case(tmp_path, "a.test.mjs", "adds two numbers",
                              "echo '%s'\necho '%s'\nexit 1\n" % (failed, other))

    assert result.returncode == 0, result.stderr


@pytest.mark.process("fails-at-base.sh, git worktree and the one-test-file command, all real, in a throwaway repository")
@pytest.mark.parametrize("title, line, answers", [
    ("rejects issue #5", r"ok 1 - rejects issue \#5", 1),
    ("rejects issue #5", r"not ok 1 - rejects issue \#5", 0),
    (r"splits on \ only", r"ok 1 - splits on \\ only", 1),
    (r"splits on \ only", r"not ok 1 - splits on \\ only", 0),
], ids=["hash-passed", "hash-failed", "backslash-passed", "backslash-failed"])
def test_6278_a_node_test_tap_line_with_an_escaped_title_is_read_as_the_cases_own_result(tmp_path, title, line, answers):
    result = run_printed_case(tmp_path, "a.test.mjs", title, "printf '%%s\\n' '%s'\nexit 1\n" % line)

    assert result.returncode == answers, result.stderr


@pytest.mark.process("fails-at-base.sh, git worktree and the one-test-file command, all real, in a throwaway repository")
@pytest.mark.parametrize("line", [
    "not ok 1 - a.test.mjs",
    "✖ a.test.mjs (40.499271ms)",
], ids=["tap", "spec"])
def test_6278_a_node_test_file_reported_failed_in_a_run_that_never_names_the_case_exits_0(tmp_path, line):
    result = run_printed_case(tmp_path, "a.test.mjs", "adds two numbers", "echo '%s'\nexit 1\n" % line)

    assert result.returncode == 0, result.stderr


@pytest.mark.process("fails-at-base.sh, git worktree and the one-test-file command, all real, in a throwaway repository")
def test_6278_a_node_test_run_failing_only_another_case_and_another_file_exits_2_with_the_never_showed_message(tmp_path):
    result = run_printed_case(tmp_path, "a.test.mjs", "adds two numbers",
                              "echo 'not ok 1 - subtracts two numbers'\necho 'not ok 2 - b.test.mjs'\nexit 1\n")

    assert (result.returncode, result.stderr) == (
        2, "fails-at-base: the run never showed the result of the case adds two numbers, no answer\n")


@pytest.mark.process("fails-at-base.sh, git worktree and the one-test-file command, all real, in a throwaway repository")
@pytest.mark.parametrize("error", ["ModuleNotFoundError", "ImportError"])
@pytest.mark.parametrize("named", ["tests/test_calc.py", "test_calc.py", "tests.test_calc"],
                         ids=["path", "file-name", "module-name"])
def test_6336_a_python_run_at_the_base_whose_import_error_names_the_test_file_and_not_the_case_exits_0(
        tmp_path, error, named):
    claude = "veri: one test file: echo \"%s: cannot load %s\"; exit 1\n" % (error, named)
    repo = new_repo(tmp_path / "repo")
    base = commit_all(repo, "base", **{"CLAUDE.md": claude})
    commit_all(repo, "run", **{"tests/test_calc.py": "def test_adds():\n    pass\n"})
    (repo / ".tdd").mkdir()
    (repo / ".tdd" / "issue-7-branch-base").write_text(base + "\n")

    result = subprocess.run([str(SCRIPTS / "fails-at-base.sh"), "7", "tests/test_calc.py::test_adds"], cwd=repo,
                            stdin=subprocess.DEVNULL, capture_output=True, text=True, timeout=60)

    assert result.returncode == 0, result.stderr


@pytest.mark.process("fails-at-base.sh, git worktree and the one-test-file command, all real, in a throwaway repository")
@pytest.mark.parametrize("output", [
    "Segmentation fault",
    "ModuleNotFoundError: No module named 'yaml'",
    "crashed while running tests/test_calc.py",
], ids=["says-nothing", "import-error-not-naming-the-file", "file-named-with-no-import-error"])
def test_6336_a_python_run_at_the_base_with_no_case_name_and_no_import_error_naming_the_test_file_exits_2(
        tmp_path, output):
    claude = "veri: one test file: echo \"%s\"; exit 1\n" % output
    repo = new_repo(tmp_path / "repo")
    base = commit_all(repo, "base", **{"CLAUDE.md": claude})
    commit_all(repo, "run", **{"tests/test_calc.py": "def test_adds():\n    pass\n"})
    (repo / ".tdd").mkdir()
    (repo / ".tdd" / "issue-7-branch-base").write_text(base + "\n")

    result = subprocess.run([str(SCRIPTS / "fails-at-base.sh"), "7", "tests/test_calc.py::test_adds"], cwd=repo,
                            stdin=subprocess.DEVNULL, capture_output=True, text=True, timeout=60)

    assert (result.returncode, result.stderr) == (
        2, "fails-at-base: the run never showed the result of the case test_adds, no answer\n")


@pytest.mark.process("fails-at-base.sh, git worktree and the one-test-file command, all real, in a throwaway repository")
def test_6347_a_jest_suite_failed_to_run_report_under_another_file_still_exits_2_with_the_never_showed_message(tmp_path):
    result = run_printed_case(tmp_path, "src/a.test.ts", "adds two numbers",
                              "echo 'FAIL src/a.test.ts'\necho '  ✕ subtracts two numbers (3 ms)'\n"
                              "echo 'FAIL src/b.test.ts'\necho '  ● Test suite failed to run'\nexit 1\n")

    assert (result.returncode, result.stderr) == (
        2, "fails-at-base: the run never showed the result of the case adds two numbers, no answer\n")


@pytest.mark.process("fails-at-base.sh, git worktree and the one-test-file command, all real, in a throwaway repository")
@pytest.mark.parametrize("header, bullet", [
    ("FAIL src/a.test.ts", "  ● Test suite failed to run"),
    ("\x1b[0m\x1b[7m\x1b[1m\x1b[31m FAIL \x1b[39m\x1b[22m\x1b[27m\x1b[0m \x1b[2msrc/\x1b[22m\x1b[1ma.test.ts\x1b[22m",
     "\x1b[1m  \x1b[1m● \x1b[22m\x1b[1mTest suite failed to run\x1b[22m"),
], ids=["plain", "coloured"])
def test_6347_a_jest_file_that_cannot_load_at_the_base_exits_0(tmp_path, header, bullet):
    report = "%s\n%s\n\n    Cannot find module './a' from 'src/a.test.ts'\n\nTests:       0 total\n" % (header, bullet)

    result = run_printed_case(tmp_path, "src/a.test.ts", "adds two numbers", "cat <<'EOF'\n%sEOF\nexit 1\n" % report)

    assert result.returncode == 0, result.stderr


@pytest.mark.process("fails-at-base.sh, git worktree and the one-test-file command, all real, in a throwaway repository")
@pytest.mark.parametrize("header", [
    "FAIL unit src/a.test.ts",
    "\x1b[0m\x1b[7m\x1b[1m\x1b[31m FAIL \x1b[39m\x1b[22m\x1b[27m\x1b[0m \x1b[0m\x1b[7m\x1b[37m unit "
    "\x1b[39m\x1b[27m\x1b[0m \x1b[2msrc/\x1b[22m\x1b[1ma.test.ts\x1b[22m",
], ids=["plain", "coloured"])
def test_6347_a_jest_file_of_a_project_with_a_display_name_that_cannot_load_at_the_base_exits_0(tmp_path, header):
    report = "%s\n  ● Test suite failed to run\n\n    Cannot find module './a' from 'src/a.test.ts'\n\n" % header

    result = run_printed_case(tmp_path, "src/a.test.ts", "adds two numbers", "cat <<'EOF'\n%sEOF\nexit 1\n" % report)

    assert result.returncode == 0, result.stderr


@pytest.mark.process("fails-at-base.sh, git worktree and the one-test-file command, all real, in a throwaway repository")
def test_6347_a_jest_file_that_logs_before_failing_to_load_at_the_base_exits_0(tmp_path):
    report = ("FAIL src/a.test.ts\n  ● Console\n\n    console.log\n      loading\n\n"
              "      at Object.<anonymous> (src/a.test.ts:1:9)\n\n  ● Test suite failed to run\n\n"
              "    Cannot find module './a' from 'src/a.test.ts'\n\nTests:       0 total\n")

    result = run_printed_case(tmp_path, "src/a.test.ts", "adds two numbers", "cat <<'EOF'\n%sEOF\nexit 1\n" % report)

    assert result.returncode == 0, result.stderr


@pytest.mark.process("fails-at-base.sh, git worktree and the one-test-file command, all real, in a throwaway repository")
def test_6347_a_jest_file_that_logs_a_line_starting_fail_before_failing_to_load_at_the_base_exits_0(tmp_path):
    report = ("FAIL src/a.test.ts\n  ● Console\n\n    console.log\n      FAIL to reach the server\n\n"
              "      at Object.<anonymous> (src/a.test.ts:1:9)\n\n  ● Test suite failed to run\n\n"
              "    Cannot find module './a' from 'src/a.test.ts'\n\nTests:       0 total\n")

    result = run_printed_case(tmp_path, "src/a.test.ts", "adds two numbers", "cat <<'EOF'\n%sEOF\nexit 1\n" % report)

    assert result.returncode == 0, result.stderr


SPACED_ROWS = '''import pathlib

import pytest


@pytest.mark.parametrize("wanted", ["new", None], ids=["range holds no line", "symbol without parentheses"])
def test_row(wanted):
    value = (pathlib.Path(__file__).parents[2] / "planted_value.txt").read_text().strip()
    assert wanted is None or value == wanted
'''


@pytest.mark.timeout(120)
@pytest.mark.process("fails-at-base.sh, git worktree, this repository's Makefile and a nested make test, all real, in a throwaway repository")
def test_6513_a_case_of_veris_own_suite_with_a_spaced_parameter_id_exits_0_failing_at_the_base_and_1_passing_there(tmp_path):
    repo = new_repo(tmp_path / "repo")
    scripts = repo / "skills" / "tdd" / "scripts"
    (scripts / "tests" / "py").mkdir(parents=True)
    for name in ("veri", "lib", "prose-owed.sh", "tests/leg"):
        (scripts / name).symlink_to(SCRIPTS / name)
    shutil.copy(ROOT / "Makefile", repo / "Makefile")
    base = commit_all(repo, "base", **{"CLAUDE.md": 'veri: one test file: make test TESTS="$1"\n',
                                       "skills/tdd/scripts/planted_value.txt": "old\n",
                                       "skills/tdd/scripts/tests/py/conftest.py": ""})
    commit_all(repo, "run", **{"skills/tdd/scripts/planted_value.txt": "new\n",
                               "skills/tdd/scripts/tests/py/test_planted_rows.py": SPACED_ROWS})
    (repo / ".tdd").mkdir()
    (repo / ".tdd" / "issue-7-branch-base").write_text(base + "\n")
    env = {k: v for k, v in os.environ.items() if not k.startswith("VERI_")}
    env.update({"VERI_PYTEST_LEGS": os.environ["VERI_PYTEST_LEGS"], "VERI_PYTEST_WORKERS": "1"})

    def run(row):
        case = "skills/tdd/scripts/tests/py/test_planted_rows.py::test_row[%s]" % row
        return subprocess.run([str(SCRIPTS / "fails-at-base.sh"), "7", case], cwd=repo, env=env,
                              stdin=subprocess.DEVNULL, capture_output=True, text=True, timeout=60)

    failing, passing = run("range holds no line"), run("symbol without parentheses")

    assert (failing.returncode, passing.returncode) == (0, 1), failing.stderr + passing.stderr


@pytest.mark.process("fails-at-base.sh, git worktree and the one-test-file command, all real, in a throwaway repository")
def test_6441_each_call_replaces_the_run_worktrees_record_with_the_open_step_the_case_id_and_the_answer(tmp_path):
    repo = new_repo(tmp_path / "repo")
    base = commit_all(repo, "base", **{"calc.py": "def old():\n    return 1\n", "CLAUDE.md": CLAUDE})
    commit_all(repo, "run", **{"tests/test_old.py": "import calc\nassert calc.old() == 1\n",
                               "tests/test_gone.py": "import os\nos._exit(127)\n"})
    (repo / ".tdd").mkdir()
    (repo / ".tdd" / "issue-7-branch-base").write_text(base + "\n")
    run_wt = tmp_path / "run-wt"
    git(repo, "worktree", "add", "--detach", str(run_wt), "HEAD")
    step = "old still answers as it did"
    (run_wt / ".tdd").mkdir()
    (run_wt / ".tdd" / "issue-7.md").write_text("- [x] an earlier step\n- [ ] %s\n- [ ] a later step\n" % step)
    record = run_wt / ".tdd" / "fails-at-base.record"
    record.write_text("an earlier record\n")

    def call(case):
        result = subprocess.run([str(SCRIPTS / "fails-at-base.sh"), "7", case], cwd=run_wt, stdin=subprocess.DEVNULL,
                                capture_output=True, text=True, timeout=60)
        text = record.read_text()
        digits = re.findall(r"\d", text.replace(step, "").replace(case, ""))
        return result.returncode, step in text, case in text, digits, "earlier" in text

    assert call("tests/test_old.py") == (1, True, True, ["1"], False)
    assert call("tests/test_gone.py") == (2, True, True, ["2"], False)
    assert "tests/test_old.py" not in record.read_text()


@pytest.mark.process("git")
@pytest.mark.parametrize("make_checkout", [submodule, separate_git_dir], ids=["submodule", "separate-git-dir"])
def test_read_branch_base_reads_the_checkouts_record_from_a_linked_worktree_6671(tmp_path, make_checkout):
    fails_at_base = importlib.import_module("veri.fails_at_base")
    checkout = make_checkout(tmp_path)
    linked = checkout / ".tdd" / "wt" / "12"
    git(checkout, "worktree", "add", "-q", str(linked), "-b", "r")
    base = git(checkout, "rev-parse", "HEAD")
    (checkout / ".tdd" / "issue-7-branch-base").write_text(base + "\n")

    assert fails_at_base.read_branch_base(str(linked), "7") == (base, None)


@pytest.mark.process("git")
def test_read_branch_base_reads_a_bare_repository_worktrees_own_record_6671(tmp_path):
    fails_at_base = importlib.import_module("veri.fails_at_base")
    linked = tmp_path / "outside"
    git(bare_repository(tmp_path), "worktree", "add", "-q", str(linked), "-b", "r")
    base = git(linked, "rev-parse", "HEAD")
    (linked / ".tdd").mkdir()
    (linked / ".tdd" / "issue-7-branch-base").write_text(base + "\n")

    assert fails_at_base.read_branch_base(str(linked), "7") == (base, None)


@pytest.mark.process("git")
def test_read_branch_base_refuses_a_bare_repository_worktree_without_a_record_of_its_own_6671(tmp_path, capsys):
    fails_at_base = importlib.import_module("veri.fails_at_base")
    bare = bare_repository(tmp_path)
    linked = tmp_path / "outside"
    git(bare, "worktree", "add", "-q", str(linked), "-b", "r")
    (bare / ".tdd").mkdir()
    (bare / ".tdd" / "issue-7-branch-base").write_text(git(linked, "rev-parse", "HEAD") + "\n")

    assert fails_at_base.read_branch_base(str(linked), "7") == (None, 2)
    assert capsys.readouterr().err == "fails-at-base: no .tdd/issue-7-branch-base record\n"
