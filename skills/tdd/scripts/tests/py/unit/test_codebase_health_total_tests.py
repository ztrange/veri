"""In-process cases for the total_tests figure of veri/codebase_health.py (#6605, PRD 066.1)."""
import importlib
import json
import os
import re

import pytest
from codebase_health_support import SHA, answer_git


@pytest.fixture
def codebase_health():
    return importlib.import_module("veri.codebase_health")


def test_total_tests_counts_every_top_level_go_test_function_of_the_test_files_whatever_the_build_line_and_not_test_main(
        codebase_health, run_cli, fake_processes, tmp_path):
    files = {
        "go.mod": "module example.test/m\n",
        "main.go": "package main\nfunc TestConnection() {}\nfunc main() {}\n",
        "main_test.go": ("package main\n"
                         "func TestMain(m *testing.M) {}\n"
                         "func TestOne(t *testing.T) {}\n"
                         "func TestMainFlow(t *testing.T) {}\n"
                         "func (s *Suite) TestMethod() {}\n"
                         "/*\nfunc TestCommentedOut(t *testing.T) {}\n*/\n"
                         "func helper() {}\n"),
        "pkg/slow_test.go": "//go:build integration\n\npackage pkg\nfunc TestSlow(t *testing.T) {}\n",
        "pkg/never_test.go": "//go:build ignore\n\npackage pkg\nfunc TestNever(t *testing.T) {}\n",
    }
    for name, text in files.items():
        (tmp_path / name).parent.mkdir(exist_ok=True)
        (tmp_path / name).write_text(text)
    answer_git(fake_processes, files)

    code, out, _ = run_cli(codebase_health, [], cwd=tmp_path)

    assert (code, json.loads(out or "{}").get("total_tests")) == (0, 4)


def test_total_tests_does_not_count_a_go_function_whose_name_goes_on_from_test_with_a_lowercase_letter(
        codebase_health, run_cli, fake_processes, tmp_path):
    files = {
        "go.mod": "module example.test/m\n",
        "main_test.go": ("package main\n"
                         "func Testimony() {}\n"
                         "func Test(t *testing.T) {}\n"
                         "func Test_x(t *testing.T) {}\n"
                         "func Test1(t *testing.T) {}\n"),
    }
    for name, text in files.items():
        (tmp_path / name).write_text(text)
    answer_git(fake_processes, files)

    code, out, _ = run_cli(codebase_health, [], cwd=tmp_path)

    assert (code, json.loads(out or "{}").get("total_tests")) == (0, 3)


def test_total_tests_tells_a_lowercase_from_an_uppercase_letter_outside_ascii_after_test_in_a_go_function_name(
        codebase_health, run_cli, fake_processes, tmp_path):
    files = {
        "go.mod": "module example.test/m\n",
        "main_test.go": ("package main\n"
                         "func Testétude() {}\n"
                         "func TestÉtude(t *testing.T) {}\n"),
    }
    for name, text in files.items():
        (tmp_path / name).write_text(text, encoding="utf-8")
    answer_git(fake_processes, files)

    code, out, _ = run_cli(codebase_health, [], cwd=tmp_path)

    assert (code, json.loads(out or "{}").get("total_tests")) == (0, 1)


def test_a_go_repository_with_no_tracked_test_go_file_has_total_tests_0_and_no_stderr_line_names_it(
        codebase_health, run_cli, fake_processes, tmp_path):
    files = {"go.mod": "module example.test/m\n", "main.go": "package main\nfunc main() {}\n"}
    for name, text in files.items():
        (tmp_path / name).write_text(text)
    answer_git(fake_processes, files)

    code, out, err = run_cli(codebase_health, [], cwd=tmp_path)

    named = [line for line in err.splitlines() if re.search(r"\btotal_tests\b", line)]
    assert (code, json.loads(out or "{}").get("total_tests"), named) == (0, 0, [])


def test_a_python_repository_whose_pytest_collection_exits_non_zero_leaves_total_tests_out_and_names_it_in_one_stderr_line(
        codebase_health, run_cli, fake_processes, monkeypatch, tmp_path):
    monkeypatch.setattr(os, "sched_getaffinity", lambda pid: {0, 1}, raising=False)
    files = {"app.py": "def main():\n    return 0\n", "test_app.py": "def test_main():\n    pass\n"}
    for name, text in files.items():
        (tmp_path / name).write_text(text)
    answer_git(fake_processes, files)
    others = {"commit": SHA, "cores": 2, "code_files": 1, "code_lines": 2, "test_files": 1, "test_lines": 2,
              "code_files_over": 0, "test_files_over": 0, "functions": 1}

    code, out, err = run_cli(codebase_health, [], cwd=tmp_path)

    printed = json.loads(out or "{}")
    named = [line for line in err.splitlines() if re.search(r"\btotal_tests\b", line)]
    assert (code, {key: printed.get(key) for key in others}, "total_tests" in printed, len(named)) == (0, others, False, 1)
    assert re.search("collect|pytest", named[0], re.IGNORECASE)


def test_a_python_repository_with_a_tracked_test_go_file_whose_pytest_collection_exits_non_zero_leaves_total_tests_out(
        codebase_health, run_cli, fake_processes, monkeypatch, tmp_path):
    monkeypatch.setattr(os, "sched_getaffinity", lambda pid: {0, 1}, raising=False)
    files = {"app.py": "def main():\n    return 0\n",
             "helper_test.go": "package main\nfunc TestOne(t *testing.T) {}\n"}
    for name, text in files.items():
        (tmp_path / name).write_text(text)
    answer_git(fake_processes, files)
    others = {"commit": SHA, "cores": 2, "code_files": 1, "code_lines": 2, "test_files": 1, "test_lines": 2,
              "code_files_over": 0, "test_files_over": 0, "functions": 1}

    code, out, err = run_cli(codebase_health, [], cwd=tmp_path)

    printed = json.loads(out or "{}")
    named = [line for line in err.splitlines() if re.search(r"\btotal_tests\b", line)]
    assert (code, {key: printed.get(key) for key in others}, "total_tests" in printed, len(named)) == (
        0, others, False, 1)
    assert re.search("collect|pytest", named[0], re.IGNORECASE)


def test_a_python_repository_whose_pytest_collects_no_cases_exiting_5_has_total_tests_0_and_no_stderr_line_names_it(
        codebase_health, run_cli, fake_processes, tmp_path):
    (tmp_path / "app.py").write_text("def main():\n    return 0\n")
    fake_processes.answers({"git rev-parse HEAD": (0, SHA + "\n", ""),
                            "git ls-files": (0, "app.py\0", ""),
                            "python3 -m pytest": (5, "\nno tests collected in 0.01s\n", "")},
                           default=(1, "", ""))

    code, out, err = run_cli(codebase_health, [], cwd=tmp_path)

    named = [line for line in err.splitlines() if re.search(r"\btotal_tests\b", line)]
    assert (code, json.loads(out or "{}").get("total_tests"), named) == (0, 0, [])


def test_the_stderr_line_for_total_tests_of_a_failed_pytest_collection_gives_the_reason_pytest_collection_exited_n(
        codebase_health, run_cli, fake_processes, tmp_path):
    (tmp_path / "app.py").write_text("def main():\n    return 0\n")
    fake_processes.answers({"git rev-parse HEAD": (0, SHA + "\n", ""),
                            "git ls-files": (0, "app.py\0", ""),
                            "python3 -m pytest": (4, "", "")},
                           default=(1, "", ""))

    _, _, err = run_cli(codebase_health, [], cwd=tmp_path)

    reasons = [line.partition("total_tests left out: ")[2] for line in err.splitlines()
               if re.search(r"\btotal_tests\b", line)]
    assert reasons == ["pytest collection exited 4"]
