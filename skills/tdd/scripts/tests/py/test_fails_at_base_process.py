"""Cases for fails-at-base.sh (PRD 050.3b D12) that drive a real git repository."""
import subprocess

import pytest

from conftest import SCRIPTS
from repo_builder import commit_all, git, new_repo

CLAUDE = "veri: one test file: PYTHONPATH=. python3 \"$1\"\n"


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
def test_5845_a_one_file_run_exiting_1_that_never_names_the_case_exits_2_naming_the_case_not_0(tmp_path):
    claude = "veri: one test file: echo '[setup failed]'; exit 1\n"
    repo = new_repo(tmp_path / "repo")
    base = commit_all(repo, "base", **{"calc.py": "def old():\n    return 1\n", "CLAUDE.md": claude})
    commit_all(repo, "run", **{"pkg/calc_test.go": "package pkg\n"})
    (repo / ".tdd").mkdir()
    (repo / ".tdd" / "issue-7-branch-base").write_text(base + "\n")

    result = subprocess.run([str(SCRIPTS / "fails-at-base.sh"), "7", "pkg/calc_test.go::TestAdds"], cwd=repo,
                            stdin=subprocess.DEVNULL, capture_output=True, text=True, timeout=60)

    assert (result.returncode, "TestAdds" in result.stderr) == (2, True), result.stderr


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
    claude = "veri: one test file: sh \"$1\"\n"
    repo = new_repo(tmp_path / "repo")
    base = commit_all(repo, "base", **{"CLAUDE.md": claude})
    commit_all(repo, "run", **{"a.test.ts": "echo '✓ keeps zero (1 ms)'\necho '✕ subtracts two numbers (2 ms)'\n"
                                            "echo '✕ adds two numbers (3 ms)'\nexit 1\n"})
    (repo / ".tdd").mkdir()
    (repo / ".tdd" / "issue-7-branch-base").write_text(base + "\n")

    result = subprocess.run([str(SCRIPTS / "fails-at-base.sh"), "7", "a.test.ts::adds two numbers"], cwd=repo,
                            stdin=subprocess.DEVNULL, capture_output=True, text=True, timeout=60)

    assert result.returncode == 0, result.stderr


@pytest.mark.process("fails-at-base.sh, git worktree and the one-test-file command, all real, in a throwaway repository")
def test_6120_a_non_python_case_whose_own_result_line_says_passed_exits_1_though_another_case_of_its_file_failed(tmp_path):
    claude = "veri: one test file: sh \"$1\"\n"
    repo = new_repo(tmp_path / "repo")
    base = commit_all(repo, "base", **{"CLAUDE.md": claude})
    commit_all(repo, "run", **{"a.test.ts": "echo '✓ adds two numbers (2 ms)'\n"
                                            "echo '✕ subtracts two numbers (3 ms)'\nexit 1\n"})
    (repo / ".tdd").mkdir()
    (repo / ".tdd" / "issue-7-branch-base").write_text(base + "\n")

    result = subprocess.run([str(SCRIPTS / "fails-at-base.sh"), "7", "a.test.ts::adds two numbers"], cwd=repo,
                            stdin=subprocess.DEVNULL, capture_output=True, text=True, timeout=60)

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
    claude = "veri: one test file: sh \"$1\"\n"
    repo = new_repo(tmp_path / "repo")
    base = commit_all(repo, "base", **{"CLAUDE.md": claude})
    commit_all(repo, "run", **{"a.test.ts": "echo '✕ adds two numbers quickly (3 ms)'\n"
                                            "echo 'Ran all test suites with tests matching \"adds two numbers\".'\n"
                                            "exit 1\n"})
    (repo / ".tdd").mkdir()
    (repo / ".tdd" / "issue-7-branch-base").write_text(base + "\n")

    result = subprocess.run([str(SCRIPTS / "fails-at-base.sh"), "7", "a.test.ts::adds two numbers"], cwd=repo,
                            stdin=subprocess.DEVNULL, capture_output=True, text=True, timeout=60)

    assert (result.returncode, "adds two numbers" in result.stderr) == (2, True), result.stderr


@pytest.mark.process("fails-at-base.sh, git worktree and the one-test-file command, all real, in a throwaway repository")
def test_6120_a_non_python_run_showing_both_a_passed_and_a_failed_line_under_the_cases_title_exits_2_naming_it(tmp_path):
    claude = "veri: one test file: sh \"$1\"\n"
    repo = new_repo(tmp_path / "repo")
    base = commit_all(repo, "base", **{"CLAUDE.md": claude})
    commit_all(repo, "run", **{"a.test.ts": "echo '✓ adds two numbers (2 ms)'\necho '✕ adds two numbers (3 ms)'\n"
                                            "exit 1\n"})
    (repo / ".tdd").mkdir()
    (repo / ".tdd" / "issue-7-branch-base").write_text(base + "\n")

    result = subprocess.run([str(SCRIPTS / "fails-at-base.sh"), "7", "a.test.ts::adds two numbers"], cwd=repo,
                            stdin=subprocess.DEVNULL, capture_output=True, text=True, timeout=60)

    assert (result.returncode, "adds two numbers" in result.stderr) == (2, True), result.stderr


@pytest.mark.process("fails-at-base.sh, git worktree and the one-test-file command, all real, in a throwaway repository")
def test_6120_a_vitest_failed_line_with_file_and_describe_names_and_a_bare_duration_exits_0(tmp_path):
    claude = "veri: one test file: sh \"$1\"\n"
    repo = new_repo(tmp_path / "repo")
    base = commit_all(repo, "base", **{"CLAUDE.md": claude})
    commit_all(repo, "run", **{"a.test.ts": "echo ' × a.test.ts > math > adds two numbers 3ms'\nexit 1\n"})
    (repo / ".tdd").mkdir()
    (repo / ".tdd" / "issue-7-branch-base").write_text(base + "\n")

    result = subprocess.run([str(SCRIPTS / "fails-at-base.sh"), "7", "a.test.ts::adds two numbers"], cwd=repo,
                            stdin=subprocess.DEVNULL, capture_output=True, text=True, timeout=60)

    assert result.returncode == 0, result.stderr


@pytest.mark.process("fails-at-base.sh, git worktree and the one-test-file command, all real, in a throwaway repository")
def test_6120_a_vitest_passed_line_with_file_and_describe_names_and_a_bare_duration_exits_1(tmp_path):
    claude = "veri: one test file: sh \"$1\"\n"
    repo = new_repo(tmp_path / "repo")
    base = commit_all(repo, "base", **{"CLAUDE.md": claude})
    commit_all(repo, "run", **{"a.test.ts": "echo ' ✓ a.test.ts > math > adds two numbers 2ms'\nexit 0\n"})
    (repo / ".tdd").mkdir()
    (repo / ".tdd" / "issue-7-branch-base").write_text(base + "\n")

    result = subprocess.run([str(SCRIPTS / "fails-at-base.sh"), "7", "a.test.ts::adds two numbers"], cwd=repo,
                            stdin=subprocess.DEVNULL, capture_output=True, text=True, timeout=60)

    assert result.returncode == 1, result.stderr


@pytest.mark.process("fails-at-base.sh, git worktree and the one-test-file command, all real, in a throwaway repository")
def test_6120_a_go_passed_line_is_read_as_the_cases_own_result_and_exits_1(tmp_path):
    claude = "veri: one test file: sh \"$1\"\n"
    repo = new_repo(tmp_path / "repo")
    base = commit_all(repo, "base", **{"CLAUDE.md": claude})
    commit_all(repo, "run", **{"pkg/calc_test.go": "echo '--- PASS: TestAdds (0.00s)'\nexit 0\n"})
    (repo / ".tdd").mkdir()
    (repo / ".tdd" / "issue-7-branch-base").write_text(base + "\n")

    result = subprocess.run([str(SCRIPTS / "fails-at-base.sh"), "7", "pkg/calc_test.go::TestAdds"], cwd=repo,
                            stdin=subprocess.DEVNULL, capture_output=True, text=True, timeout=60)

    assert result.returncode == 1, result.stderr


@pytest.mark.process("fails-at-base.sh, git worktree and the one-test-file command, all real, in a throwaway repository")
def test_6120_a_vitest_failed_top_level_line_with_a_bare_duration_exits_0(tmp_path):
    claude = "veri: one test file: sh \"$1\"\n"
    repo = new_repo(tmp_path / "repo")
    base = commit_all(repo, "base", **{"CLAUDE.md": claude})
    commit_all(repo, "run", **{"a.test.ts": "echo '   × adds two numbers 3ms'\nexit 1\n"})
    (repo / ".tdd").mkdir()
    (repo / ".tdd" / "issue-7-branch-base").write_text(base + "\n")

    result = subprocess.run([str(SCRIPTS / "fails-at-base.sh"), "7", "a.test.ts::adds two numbers"], cwd=repo,
                            stdin=subprocess.DEVNULL, capture_output=True, text=True, timeout=60)

    assert result.returncode == 0, result.stderr


@pytest.mark.process("fails-at-base.sh, git worktree and the one-test-file command, all real, in a throwaway repository")
def test_6120_a_non_python_run_exiting_0_that_shows_the_case_only_as_failed_exits_2_naming_it(tmp_path):
    claude = "veri: one test file: sh \"$1\"\n"
    repo = new_repo(tmp_path / "repo")
    base = commit_all(repo, "base", **{"CLAUDE.md": claude})
    commit_all(repo, "run", **{"a.test.ts": "echo '✕ adds two numbers (3 ms)'\nexit 0\n"})
    (repo / ".tdd").mkdir()
    (repo / ".tdd" / "issue-7-branch-base").write_text(base + "\n")

    result = subprocess.run([str(SCRIPTS / "fails-at-base.sh"), "7", "a.test.ts::adds two numbers"], cwd=repo,
                            stdin=subprocess.DEVNULL, capture_output=True, text=True, timeout=60)

    assert (result.returncode, "adds two numbers" in result.stderr) == (2, True), result.stderr


@pytest.mark.process("fails-at-base.sh, git worktree and the one-test-file command, all real, in a throwaway repository")
def test_6154_a_playwright_failed_list_line_for_the_title_after_a_describe_exits_0(tmp_path):
    claude = "veri: one test file: sh \"$1\"\n"
    repo = new_repo(tmp_path / "repo")
    base = commit_all(repo, "base", **{"CLAUDE.md": claude})
    commit_all(repo, "run", **{"walk.spec.ts": "echo '  ✘  1 [project] › dir/walk.spec.ts:239:1 › the walk "
                                               "› reaches the end (10.7s)'\nexit 1\n"})
    (repo / ".tdd").mkdir()
    (repo / ".tdd" / "issue-7-branch-base").write_text(base + "\n")

    result = subprocess.run([str(SCRIPTS / "fails-at-base.sh"), "7", "walk.spec.ts::reaches the end"], cwd=repo,
                            stdin=subprocess.DEVNULL, capture_output=True, text=True, timeout=60)

    assert result.returncode == 0, result.stderr


@pytest.mark.process("fails-at-base.sh, git worktree and the one-test-file command, all real, in a throwaway repository")
def test_6154_a_playwright_passed_list_line_for_the_title_with_no_describe_exits_1(tmp_path):
    claude = "veri: one test file: sh \"$1\"\n"
    repo = new_repo(tmp_path / "repo")
    base = commit_all(repo, "base", **{"CLAUDE.md": claude})
    commit_all(repo, "run", **{"walk.spec.ts": "echo '  ✓  1 [project] › dir/walk.spec.ts:239:1 "
                                               "› reaches the end (10.7s)'\nexit 0\n"})
    (repo / ".tdd").mkdir()
    (repo / ".tdd" / "issue-7-branch-base").write_text(base + "\n")

    result = subprocess.run([str(SCRIPTS / "fails-at-base.sh"), "7", "walk.spec.ts::reaches the end"], cwd=repo,
                            stdin=subprocess.DEVNULL, capture_output=True, text=True, timeout=60)

    assert result.returncode == 1, result.stderr


@pytest.mark.process("fails-at-base.sh, git worktree and the one-test-file command, all real, in a throwaway repository")
@pytest.mark.parametrize("duration", ["345ms", "1.2m"])
def test_6154_a_playwright_list_line_timed_in_ms_or_minutes_is_read_as_the_cases_result(tmp_path, duration):
    claude = "veri: one test file: sh \"$1\"\n"
    repo = new_repo(tmp_path / "repo")
    base = commit_all(repo, "base", **{"CLAUDE.md": claude})
    commit_all(repo, "run", **{"walk.spec.ts": "echo '  ✘  1 [project] › dir/walk.spec.ts:239:1 "
                                               "› reaches the end (%s)'\nexit 1\n" % duration})
    (repo / ".tdd").mkdir()
    (repo / ".tdd" / "issue-7-branch-base").write_text(base + "\n")

    result = subprocess.run([str(SCRIPTS / "fails-at-base.sh"), "7", "walk.spec.ts::reaches the end"], cwd=repo,
                            stdin=subprocess.DEVNULL, capture_output=True, text=True, timeout=60)

    assert result.returncode == 0, result.stderr


@pytest.mark.process("fails-at-base.sh, git worktree and the one-test-file command, all real, in a throwaway repository")
def test_6154_a_playwright_list_line_with_a_retry_suffix_before_the_duration_is_read_as_the_cases_result(tmp_path):
    claude = "veri: one test file: sh \"$1\"\n"
    repo = new_repo(tmp_path / "repo")
    base = commit_all(repo, "base", **{"CLAUDE.md": claude})
    commit_all(repo, "run", **{"walk.spec.ts": "echo '  ✘  2 [project] › dir/walk.spec.ts:239:1 "
                                               "› reaches the end (retry #1) (10.7s)'\nexit 1\n"})
    (repo / ".tdd").mkdir()
    (repo / ".tdd" / "issue-7-branch-base").write_text(base + "\n")

    result = subprocess.run([str(SCRIPTS / "fails-at-base.sh"), "7", "walk.spec.ts::reaches the end"], cwd=repo,
                            stdin=subprocess.DEVNULL, capture_output=True, text=True, timeout=60)

    assert result.returncode == 0, result.stderr
