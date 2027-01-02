"""In-process cases for veri/codebase_health.py when a tracked file is missing or unreadable (#6605, PRD 066.1)."""
import importlib
import json
import os
import re

import pytest
from codebase_health_support import SHA, answer_git


@pytest.fixture
def codebase_health():
    return importlib.import_module("veri.codebase_health")


def test_a_tracked_code_file_missing_from_the_working_tree_leaves_the_figures_read_from_it_out_names_them_and_exits_0(
        codebase_health, run_cli, fake_processes, tmp_path):
    (tmp_path / "app.py").write_text("def main():\n    return 0\n")
    (tmp_path / "test_app.py").write_text("def test_main():\n    pass\n")
    answer_git(fake_processes, ["app.py", "gone.py", "test_app.py"])

    code, out, err = run_cli(codebase_health, [], cwd=tmp_path)

    printed = json.loads(out or "{}")
    read_from_it = ("code_lines", "code_files_over", "functions")
    assert (code, [key for key in read_from_it if key in printed],
            [key for key in read_from_it if not re.search(rf"\b{key}\b", err)],
            printed.get("test_lines"), printed.get("test_files_over")) == (0, [], [], 2, 0)


def test_a_tracked_go_test_file_missing_from_the_working_tree_leaves_total_tests_and_unit_tests_out_and_names_each(
        codebase_health, run_cli, fake_processes, tmp_path):
    (tmp_path / "go.mod").write_text("module example.test/m\n")
    (tmp_path / "main_test.go").write_text("package main\nfunc TestOne(t *testing.T) {}\n")
    fast_in_a_shell = " ".join(str(byte) for byte in b"go test ./...")
    fake_processes.answers({"git rev-parse HEAD": (0, SHA + "\n", ""),
                            "git ls-files": (0, "go.mod\0gone_test.go\0main_test.go\0", ""),
                            fast_in_a_shell: (0, "ok  \texample.test/m\t0.01s\n", "")},
                           default=(1, "", ""))
    absent = ("total_tests", "unit_tests")

    code, out, err = run_cli(codebase_health, [], cwd=tmp_path)

    printed = json.loads(out or "{}")
    named = {key: len([line for line in err.splitlines() if re.search(rf"\b{key}\b", line)]) for key in absent}
    assert (code, [key for key in absent if key in printed], named) == (0, [], dict.fromkeys(absent, 1))


def test_a_go_test_file_that_is_not_utf_8_leaves_only_total_tests_and_unit_tests_out_and_names_each_in_one_stderr_line(
        codebase_health, run_cli, fake_processes, monkeypatch, tmp_path):
    monkeypatch.setattr(os, "sched_getaffinity", lambda pid: {0, 1}, raising=False)
    monkeypatch.setattr(codebase_health, "clock", lambda: 100.0)
    (tmp_path / "go.mod").write_text("module example.test/m\n")
    (tmp_path / "main.go").write_text("package main\nfunc main() {}\n")
    (tmp_path / "main_test.go").write_text("package main\nfunc TestOne(t *testing.T) {}\n")
    (tmp_path / "wide_test.go").write_bytes("package main\nfunc TestTwo(t *testing.T) {}".encode("utf-16"))
    fast_in_a_shell = " ".join(str(byte) for byte in b"go test ./...")
    fake_processes.answers({"git rev-parse HEAD": (0, SHA + "\n", ""),
                            "git ls-files": (0, "go.mod\0main.go\0main_test.go\0wide_test.go\0", ""),
                            fast_in_a_shell: (0, "ok  \texample.test/m\t0.01s\n", ""),
                            "go tool cover": (0, "example.test/m/main.go:2:\tmain\t100.0%\n", ""),
                            "go list": (0, "", "")},
                           default=(1, "", ""))
    others = {"commit": SHA, "cores": 2, "unit_seconds": 0, "functions": 1, "functions_tested": 1,
              "code_files": 1, "code_lines": 2, "test_files": 2, "test_lines": 4, "code_files_over": 0,
              "test_files_over": 0, "dependencies": 0, "dependencies_direct": 0}
    absent = ("total_tests", "unit_tests")

    code, out, err = run_cli(codebase_health, [], cwd=tmp_path)

    named = {key: len([line for line in err.splitlines() if re.search(rf"\b{key}\b", line)]) for key in absent}
    assert (code, json.loads(out or "{}"), named) == (0, others, dict.fromkeys(absent, 1))


def test_the_stderr_line_for_total_tests_and_unit_tests_of_a_go_test_file_that_is_not_utf_8_gives_the_reason_file_and_error(
        codebase_health, run_cli, fake_processes, tmp_path):
    (tmp_path / "go.mod").write_text("module example.test/m\n")
    (tmp_path / "wide_test.go").write_bytes("package main\nfunc TestTwo(t *testing.T) {}".encode("utf-16"))
    fast_in_a_shell = " ".join(str(byte) for byte in b"go test ./...")
    fake_processes.answers({"git rev-parse HEAD": (0, SHA + "\n", ""),
                            "git ls-files": (0, "go.mod\0wide_test.go\0", ""),
                            fast_in_a_shell: (0, "ok  \texample.test/m\t0.01s\n", "")},
                           default=(1, "", ""))

    code, _, err = run_cli(codebase_health, [], cwd=tmp_path)

    reasons = {key: [line.partition(f"{key} left out: ")[2] for line in err.splitlines()
                     if f"{key} left out: " in line] for key in ("total_tests", "unit_tests")}
    assert (code, reasons) == (0, dict.fromkeys(
        reasons, ["wide_test.go: 'utf-8' codec can't decode byte 0xff in position 0: invalid start byte"]))


def test_a_tracked_go_file_that_is_not_a_test_file_missing_from_the_working_tree_keeps_total_tests_and_unit_tests(
        codebase_health, run_cli, fake_processes, tmp_path):
    (tmp_path / "go.mod").write_text("module example.test/m\n")
    (tmp_path / "main_test.go").write_text("package main\nfunc TestOne(t *testing.T) {}\n")
    fast_in_a_shell = " ".join(str(byte) for byte in b"go test ./...")
    fake_processes.answers({"git rev-parse HEAD": (0, SHA + "\n", ""),
                            "git ls-files": (0, "go.mod\0gone.go\0main_test.go\0", ""),
                            fast_in_a_shell: (0, "ok  \texample.test/m\t0.01s\n", "")},
                           default=(1, "", ""))
    counted = ("total_tests", "unit_tests")

    code, out, err = run_cli(codebase_health, [], cwd=tmp_path)

    printed = json.loads(out or "{}")
    named = [key for key in counted if re.search(rf"\b{key}\b", err)]
    assert (code, {key: printed.get(key) for key in counted}, named) == (0, dict.fromkeys(counted, 1), [])


def test_a_tracked_test_go_file_missing_or_unreadable_in_a_python_repository_keeps_total_tests_and_unit_tests(
        codebase_health, run_cli, fake_processes, tmp_path):
    (tmp_path / "CLAUDE.md").write_text("veri: fast tests: `./check.sh`\n")
    (tmp_path / "app.py").write_text("def main():\n    return 0\n")
    (tmp_path / "dir_test.go").mkdir()
    fast_in_a_shell = " ".join(str(byte) for byte in b"./check.sh")
    fake_processes.answers({"git rev-parse HEAD": (0, SHA + "\n", ""),
                            "git ls-files": (0, "CLAUDE.md\0app.py\0dir_test.go\0gone_test.go\0", ""),
                            fast_in_a_shell: (0, "1 passed in 0.01s\n", ""),
                            "python3 -m pytest": (0, "test_app.py::test_main\n", "")},
                           default=(1, "", ""))
    counted = ("total_tests", "unit_tests")

    code, out, err = run_cli(codebase_health, [], cwd=tmp_path)

    printed = json.loads(out or "{}")
    named = [key for key in counted if re.search(rf"\b{key}\b", err)]
    assert (code, {key: printed.get(key) for key in counted}, named) == (0, dict.fromkeys(counted, 1), [])


def test_a_tracked_go_file_that_is_not_a_test_file_missing_from_the_working_tree_leaves_functions_tested_out_and_names_it(
        codebase_health, run_cli, fake_processes, tmp_path):
    (tmp_path / "go.mod").write_text("module example.test/m\n")
    (tmp_path / "main.go").write_text("package main\nfunc main() {}\n")
    fast_in_a_shell = " ".join(str(byte) for byte in b"go test ./...")
    covered = "example.test/m/main.go:2:\tmain\t100.0%\n"
    fake_processes.answers({"git rev-parse HEAD": (0, SHA + "\n", ""),
                            "git ls-files": (0, "go.mod\0gone.go\0main.go\0", ""),
                            fast_in_a_shell: (0, "ok  \texample.test/m\t0.01s\n", ""),
                            "go tool cover": (0, covered, "")},
                           default=(1, "", ""))

    code, out, err = run_cli(codebase_health, [], cwd=tmp_path)

    printed = json.loads(out or "{}")
    named = [line for line in err.splitlines() if re.search(r"\bfunctions_tested\b", line)]
    assert (code, "functions_tested" in printed, len(named)) == (0, False, 1)
    assert re.search(r"gone\.go|missing", named[0])


def test_functions_tested_of_a_go_repository_counts_only_the_file_that_ran_of_two_files_of_one_name_in_two_folders(
        codebase_health, run_cli, fake_processes, tmp_path):
    files = {"go.mod": "module example.test/m\n",
             "ran/util.go": "package ran\nfunc Ran() {}\n",
             "idle/util.go": "package idle\nfunc Idle() {}\n",
             "CLAUDE.md": "veri: fast tests: `./check.sh`\n"}
    for name, text in files.items():
        (tmp_path / name).parent.mkdir(exist_ok=True)
        (tmp_path / name).write_text(text)
    fast_in_a_shell = " ".join(str(byte) for byte in b"./check.sh")
    covered = ("example.test/m/idle/util.go:2:\tIdle\t0.0%\n"
               "example.test/m/ran/util.go:2:\tRan\t100.0%\n")
    fake_processes.answers({"git rev-parse HEAD": (0, SHA + "\n", ""),
                            "git ls-files": (0, "".join(name + "\0" for name in files), ""),
                            fast_in_a_shell: (0, "", ""),
                            "go tool cover": (0, covered, "")},
                           default=(1, "", ""))

    code, out, _ = run_cli(codebase_health, [], cwd=tmp_path)

    printed = json.loads(out or "{}")
    assert (code, printed.get("functions"), printed.get("functions_tested")) == (0, 2, 1)


def test_a_python_code_file_that_is_missing_or_does_not_parse_leaves_functions_tested_out_and_names_it_in_one_stderr_line(
        codebase_health, run_cli, fake_processes, monkeypatch, tmp_path):
    monkeypatch.setattr(codebase_health, "clock", lambda: 100.0)
    (tmp_path / "app.py").write_text("def main():\n    return 0\n")
    (tmp_path / "broken.py").write_text("def broken(:\n")
    (tmp_path / "CLAUDE.md").write_text("veri: fast tests: `./check.sh`\n")

    def fast_run(line, **kwargs):
        scratch = os.path.dirname(kwargs["env"]["COVERAGE_PROCESS_START"])
        with open(os.path.join(scratch, "data.host.1"), "w") as data:
            data.write("")
        return 0, "1 passed in 0.01s\n", ""

    fast_in_a_shell = " ".join(str(byte) for byte in b"./check.sh")
    seen = {}

    for unread, reason in (("gone.py", r"gone\.py|missing"), ("broken.py", r"broken\.py|pars|syntax")):
        fake_processes.answers({"git rev-parse HEAD": (0, SHA + "\n", ""),
                                "git ls-files": (0, f"CLAUDE.md\0app.py\0{unread}\0", ""),
                                "python3 -c": (0, "{}", ""),
                                fast_in_a_shell: fast_run},
                               default=(1, "", ""))

        code, out, err = run_cli(codebase_health, [], cwd=tmp_path)

        printed = json.loads(out or "{}")
        named = [bool(re.search(reason, line)) for line in err.splitlines()
                 if re.search(r"\bfunctions_tested\b", line)]
        seen[unread] = (code, printed.get("unit_tests"), "functions_tested" in printed, named)

    assert seen == dict.fromkeys(("gone.py", "broken.py"), (0, 1, False, [True]))


def test_a_tracked_source_file_whose_parent_folder_is_now_a_file_leaves_the_figures_read_from_it_out_and_names_each(
        codebase_health, run_cli, fake_processes, tmp_path):
    (tmp_path / "app.py").write_text("def main():\n    return 0\n")
    (tmp_path / "pkg").mkdir()
    (tmp_path / "pkg" / "gone.py").write_text("def gone():\n    return 0\n")
    answer_git(fake_processes, ["app.py", "pkg/gone.py"])
    _, complete, _ = run_cli(codebase_health, [], cwd=tmp_path)
    read_from_it = ("code_lines", "code_files_over", "functions")
    others = {key: value for key, value in json.loads(complete).items() if key not in read_from_it}
    (tmp_path / "pkg" / "gone.py").unlink()
    (tmp_path / "pkg").rmdir()
    (tmp_path / "pkg").write_text("now a file\n")

    code, out, err = run_cli(codebase_health, [], cwd=tmp_path)

    named = {key: [line for line in err.splitlines() if re.search(rf"\b{key}\b", line)] for key in read_from_it}
    assert (code, json.loads(out or "{}"), {key: len(lines) for key, lines in named.items()}) == (
        0, others, dict.fromkeys(read_from_it, 1))
    assert all(re.search(r"gone\.py|not a directory", lines[0], re.IGNORECASE) for lines in named.values())


def test_a_tracked_source_file_whose_parent_folder_is_now_a_file_is_reported_as_missing_from_the_working_tree(
        codebase_health, run_cli, fake_processes, tmp_path):
    (tmp_path / "app.py").write_text("def main():\n    return 0\n")
    (tmp_path / "pkg").write_text("now a file\n")
    answer_git(fake_processes, ["app.py", "pkg/gone.py"])

    code, _, err = run_cli(codebase_health, [], cwd=tmp_path)

    named = [line for line in err.splitlines() if re.search(r"\bcode_lines\b", line)]
    assert (code, named) == (
        0, ["codebase-health.sh: code_lines left out: pkg/gone.py is missing from the working tree"])


def test_a_go_repository_whose_tracked_root_go_mod_is_missing_from_the_working_tree_leaves_the_figures_read_from_it_out(
        codebase_health, run_cli, fake_processes, monkeypatch, tmp_path):
    monkeypatch.setattr(os, "sched_getaffinity", lambda pid: {0, 1}, raising=False)
    monkeypatch.setattr(codebase_health, "clock", lambda: 100.0)
    (tmp_path / "CLAUDE.md").write_text("veri: fast tests: `go test ./...`\n")
    (tmp_path / "main.go").write_text("package main\nfunc main() {}\n")
    (tmp_path / "main_test.go").write_text("package main\nfunc TestOne(t *testing.T) {}\n")
    fast_in_a_shell = " ".join(str(byte) for byte in b"go test ./...")
    fake_processes.answers({"git rev-parse HEAD": (0, SHA + "\n", ""),
                            "git ls-files": (0, "CLAUDE.md\0go.mod\0main.go\0main_test.go\0", ""),
                            fast_in_a_shell: (0, "ok  \texample.test/m\t0.01s\n", ""),
                            "go tool cover": (0, "example.test/m/main.go:2:\tmain\t100.0%\n", "")},
                           default=(1, "", ""))
    absent = ("dependencies", "dependencies_direct", "functions_tested")
    others = {"commit": SHA, "cores": 2, "unit_tests": 1, "unit_seconds": 0, "total_tests": 1, "functions": 1,
              "code_files": 1, "code_lines": 2, "test_files": 1, "test_lines": 2,
              "code_files_over": 0, "test_files_over": 0}

    code, out, err = run_cli(codebase_health, [], cwd=tmp_path)

    printed = json.loads(out or "{}")
    named = {key: [bool(re.search(r"go\.mod|missing", line)) for line in err.splitlines()
                   if re.search(rf"\b{key}\b", line)] for key in absent}
    assert (code, {key: printed.get(key) for key in others}, [key for key in absent if key in printed], named) == (
        0, others, [], {key: [True] for key in absent})


def test_a_go_repository_whose_root_go_mod_is_not_utf_8_leaves_the_figures_read_from_it_out_and_names_each(
        codebase_health, run_cli, fake_processes, monkeypatch, tmp_path):
    monkeypatch.setattr(os, "sched_getaffinity", lambda pid: {0, 1}, raising=False)
    monkeypatch.setattr(codebase_health, "clock", lambda: 100.0)
    (tmp_path / "go.mod").write_bytes("// caf\u00e9\nmodule example.test/m\n".encode("latin-1"))
    (tmp_path / "main.go").write_text("package main\nfunc main() {}\n")
    (tmp_path / "main_test.go").write_text("package main\nfunc TestOne(t *testing.T) {}\n")
    fast_in_a_shell = " ".join(str(byte) for byte in b"go test ./...")
    fake_processes.answers({"git rev-parse HEAD": (0, SHA + "\n", ""),
                            "git ls-files": (0, "go.mod\0main.go\0main_test.go\0", ""),
                            fast_in_a_shell: (0, "ok  \texample.test/m\t0.01s\n", ""),
                            "go tool cover": (0, "example.test/m/main.go:2:\tmain\t100.0%\n", ""),
                            "go list": (0, "", "")},
                           default=(1, "", ""))
    absent = ("dependencies", "dependencies_direct", "functions_tested")
    others = {"commit": SHA, "cores": 2, "unit_tests": 1, "unit_seconds": 0, "total_tests": 1, "functions": 1,
              "code_files": 1, "code_lines": 2, "test_files": 1, "test_lines": 2,
              "code_files_over": 0, "test_files_over": 0}

    code, out, err = run_cli(codebase_health, [], cwd=tmp_path)

    named = {key: [bool(re.search(r"go\.mod|utf-?8|decode", line, re.IGNORECASE)) for line in err.splitlines()
                   if re.search(rf"\b{key}\b", line)] for key in absent}
    assert (code, json.loads(out or "{}"), named) == (0, others, {key: [True] for key in absent})


def test_a_go_repository_with_no_root_go_mod_on_disk_and_no_declared_fast_command_leaves_the_three_run_figures_out(
        codebase_health, run_cli, fake_processes, tmp_path):
    (tmp_path / "CLAUDE.md").write_text("# notes\n")
    (tmp_path / "main.go").write_text("package main\nfunc main() {}\n")
    (tmp_path / "main_test.go").write_text("package main\nfunc TestOne(t *testing.T) {}\n")
    fake_processes.answers({"git rev-parse HEAD": (0, SHA + "\n", ""),
                            "git ls-files": (0, "CLAUDE.md\0go.mod\0main.go\0main_test.go\0", ""),
                            "go list": (0, "", "")},
                           default=(1, "", ""))
    absent = ("unit_tests", "unit_seconds", "functions_tested")

    code, out, err = run_cli(codebase_health, [], cwd=tmp_path)

    printed = json.loads(out or "{}")
    named = {key: [bool(re.search(r"fast|test command|go\.mod", line, re.IGNORECASE)) for line in err.splitlines()
                   if re.search(rf"\b{key}\b", line)] for key in absent}
    assert (code, printed.get("commit"), [key for key in absent if key in printed], named) == (
        0, SHA, [], {key: [True] for key in absent})


def test_a_tracked_source_file_replaced_by_a_directory_leaves_the_figures_read_from_it_out_and_names_each(
        codebase_health, run_cli, fake_processes, tmp_path):
    (tmp_path / "CLAUDE.md").write_text("veri: shipped folder: skills\n")
    (tmp_path / "app.py").write_text("def main():\n    return 0\n")
    (tmp_path / "skills").mkdir()
    (tmp_path / "skills" / "gone.py").write_text("def gone():\n    return 0\n")
    answer_git(fake_processes, ["CLAUDE.md", "app.py", "skills/gone.py"])
    _, complete, _ = run_cli(codebase_health, [], cwd=tmp_path)
    read_from_it = ("code_lines", "code_files_over", "functions", "build_bytes")
    others = {key: value for key, value in json.loads(complete).items() if key not in read_from_it}
    (tmp_path / "skills" / "gone.py").unlink()
    (tmp_path / "skills" / "gone.py").mkdir()

    code, out, err = run_cli(codebase_health, [], cwd=tmp_path)

    named = {key: [line for line in err.splitlines() if re.search(rf"\b{key}\b", line)] for key in read_from_it}
    assert (code, json.loads(out or "{}"), {key: len(lines) for key, lines in named.items()}) == (
        0, others, dict.fromkeys(read_from_it, 1))
    assert all(re.search(r"gone\.py|is a directory", lines[0], re.IGNORECASE) for lines in named.values())
