"""In-process cases for the fast run's figures of veri/codebase_health.py (#6605, PRD 066.1)."""
import importlib
import json
import os
import re
import signal

import pytest
from codebase_health_support import SHA, answer_git


@pytest.fixture
def codebase_health():
    return importlib.import_module("veri.codebase_health")


def test_a_repository_with_no_fast_command_leaves_unit_tests_unit_seconds_and_functions_tested_out_and_names_each(
        codebase_health, run_cli, fake_processes, monkeypatch, tmp_path):
    monkeypatch.setattr(os, "sched_getaffinity", lambda pid: {0, 1}, raising=False)
    files = {"app.py": "def main():\n    return 0\n", "test_app.py": "def test_main():\n    pass\n",
             "requirements.in": "alpha\n", "requirements.txt": "alpha==1.0\n"}
    for name, text in files.items():
        (tmp_path / name).write_text(text)
    fake_processes.answers({"git rev-parse HEAD": (0, SHA + "\n", ""),
                            "git ls-files": (0, "".join(name + "\0" for name in files), ""),
                            "python3 -m pytest": (0, "test_app.py::test_main\n", "")},
                           default=(1, "", ""))
    others = {"commit": SHA, "cores": 2, "total_tests": 1, "functions": 1, "code_files": 1, "code_lines": 2,
              "test_files": 1, "test_lines": 2, "code_files_over": 0, "test_files_over": 0, "dependencies": 1,
              "dependencies_direct": 1}
    absent = ("unit_tests", "unit_seconds", "functions_tested")

    code, out, err = run_cli(codebase_health, [], cwd=tmp_path)

    printed = json.loads(out or "{}")
    named = {key: [line for line in err.splitlines() if re.search(rf"\b{key}\b", line)] for key in absent}
    assert (code, printed, {key: len(lines) for key, lines in named.items()}) == (
        0, others, dict.fromkeys(absent, 1))
    assert all(re.search("fast|test command", lines[0], re.IGNORECASE) for lines in named.values())


def test_unit_tests_of_a_go_repository_whose_fast_command_succeeds_counts_the_test_functions_of_the_files_with_no_build_line(
        codebase_health, run_cli, fake_processes, tmp_path):
    files = {
        "go.mod": "module example.test/m\n",
        "main_test.go": ("package main\n"
                         "func TestMain(m *testing.M) {}\n"
                         "func TestOne(t *testing.T) {}\n"
                         "func TestTwo(t *testing.T) {}\n"),
        "pkg/slow_test.go": "//go:build integration\n\npackage pkg\nfunc TestSlow(t *testing.T) {}\n",
    }
    for name, text in files.items():
        (tmp_path / name).parent.mkdir(exist_ok=True)
        (tmp_path / name).write_text(text)
    fast_in_a_shell = " ".join(str(byte) for byte in b"go test ./...")
    fake_processes.answers({"git rev-parse HEAD": (0, SHA + "\n", ""),
                            "git ls-files": (0, "".join(name + "\0" for name in files), ""),
                            fast_in_a_shell: (0, "ok  \texample.test/m\t0.01s\n", "")},
                           default=(1, "", ""))

    code, out, _ = run_cli(codebase_health, [], cwd=tmp_path)

    assert (code, json.loads(out or "{}").get("unit_tests")) == (0, 2)


def test_unit_tests_of_a_go_repository_counts_the_tests_of_a_file_whose_only_go_build_line_is_in_a_raw_string(
        codebase_health, run_cli, fake_processes, tmp_path):
    files = {
        "go.mod": "module example.test/m\n",
        "main_test.go": ("package main\n"
                         "func TestOne(t *testing.T) {}\n"
                         "const source = `\n"
                         "//go:build ignore\n"
                         "`\n"
                         "func TestTwo(t *testing.T) {}\n"),
    }
    for name, text in files.items():
        (tmp_path / name).write_text(text)
    fast_in_a_shell = " ".join(str(byte) for byte in b"go test ./...")
    fake_processes.answers({"git rev-parse HEAD": (0, SHA + "\n", ""),
                            "git ls-files": (0, "".join(name + "\0" for name in files), ""),
                            fast_in_a_shell: (0, "ok  \texample.test/m\t0.01s\n", "")},
                           default=(1, "", ""))

    code, out, _ = run_cli(codebase_health, [], cwd=tmp_path)

    assert (code, json.loads(out or "{}").get("unit_tests")) == (0, 2)


def test_unit_tests_of_a_go_repository_leaves_out_a_file_whose_go_build_line_follows_a_block_comment_with_a_package_line(
        codebase_health, run_cli, fake_processes, tmp_path):
    files = {
        "go.mod": "module example.test/m\n",
        "main_test.go": "package main\nfunc TestOne(t *testing.T) {}\n",
        "slow_test.go": ("/*\n"
                         "package main holds the slow cases.\n"
                         "*/\n"
                         "\n"
                         "//go:build integration\n"
                         "\n"
                         "package main\n"
                         "func TestSlow(t *testing.T) {}\n"),
    }
    for name, text in files.items():
        (tmp_path / name).write_text(text)
    fast_in_a_shell = " ".join(str(byte) for byte in b"go test ./...")
    fake_processes.answers({"git rev-parse HEAD": (0, SHA + "\n", ""),
                            "git ls-files": (0, "".join(name + "\0" for name in files), ""),
                            fast_in_a_shell: (0, "ok  \texample.test/m\t0.01s\n", "")},
                           default=(1, "", ""))

    code, out, _ = run_cli(codebase_health, [], cwd=tmp_path)

    assert (code, json.loads(out or "{}").get("unit_tests")) == (0, 1)


def test_unit_seconds_of_a_go_repository_is_the_whole_seconds_the_injected_clock_advances_over_the_fast_run(
        codebase_health, run_cli, fake_processes, monkeypatch, tmp_path):
    files = {"go.mod": "module example.test/m\n",
             "main_test.go": "package main\nfunc TestOne(t *testing.T) {}\n"}
    for name, text in files.items():
        (tmp_path / name).write_text(text)
    now = [100.0]
    monkeypatch.setattr(codebase_health, "clock", lambda: now[0])

    def fast_run(line, **kwargs):
        now[0] += 42.75
        return 0, "ok  \texample.test/m\t0.01s\n", ""

    fast_in_a_shell = " ".join(str(byte) for byte in b"go test ./...")
    fake_processes.answers({"git rev-parse HEAD": (0, SHA + "\n", ""),
                            "git ls-files": (0, "".join(name + "\0" for name in files), ""),
                            fast_in_a_shell: fast_run},
                           default=(1, "", ""))

    code, out, _ = run_cli(codebase_health, [], cwd=tmp_path)

    assert (code, json.loads(out or "{}").get("unit_seconds")) == (0, 42)


def test_unit_tests_of_a_python_repository_does_not_count_the_deselected_cases_of_pytests_summary_line(
        codebase_health, run_cli, fake_processes, tmp_path):
    (tmp_path / "CLAUDE.md").write_text("veri: fast tests: `./check.sh`\n")
    (tmp_path / "app.py").write_text("def main():\n    return 0\n")
    fast_in_a_shell = " ".join(str(byte) for byte in b"./check.sh")
    fake_processes.answers({"git rev-parse HEAD": (0, SHA + "\n", ""),
                            "git ls-files": (0, "CLAUDE.md\0app.py\0", ""),
                            fast_in_a_shell: (0, "3 passed, 2 deselected in 0.01s\n", ""),
                            "python3 -m pytest": (0, "test_app.py::test_main\n", "")},
                           default=(1, "", ""))

    code, out, _ = run_cli(codebase_health, [], cwd=tmp_path)

    assert (code, json.loads(out or "{}").get("unit_tests")) == (0, 3)


def test_unit_tests_of_a_python_repository_does_not_count_the_warnings_of_pytests_summary_line(
        codebase_health, run_cli, fake_processes, tmp_path):
    (tmp_path / "CLAUDE.md").write_text("veri: fast tests: `./check.sh`\n")
    (tmp_path / "app.py").write_text("def main():\n    return 0\n")
    fast_in_a_shell = " ".join(str(byte) for byte in b"./check.sh")
    fake_processes.answers({"git rev-parse HEAD": (0, SHA + "\n", ""),
                            "git ls-files": (0, "CLAUDE.md\0app.py\0", ""),
                            fast_in_a_shell: (0, "3 passed, 2 warnings in 0.01s\n", ""),
                            "python3 -m pytest": (0, "test_app.py::test_main\n", "")},
                           default=(1, "", ""))

    code, out, _ = run_cli(codebase_health, [], cwd=tmp_path)

    assert (code, json.loads(out or "{}").get("unit_tests")) == (0, 3)


def test_unit_tests_of_a_python_repository_is_the_sum_over_the_summary_lines_of_two_pytest_runs_of_one_fast_command(
        codebase_health, run_cli, fake_processes, tmp_path):
    (tmp_path / "CLAUDE.md").write_text("veri: fast tests: `./check.sh`\n")
    (tmp_path / "app.py").write_text("def main():\n    return 0\n")
    fast_in_a_shell = " ".join(str(byte) for byte in b"./check.sh")
    fake_processes.answers({"git rev-parse HEAD": (0, SHA + "\n", ""),
                            "git ls-files": (0, "CLAUDE.md\0app.py\0", ""),
                            fast_in_a_shell: (0, "3 passed in 0.01s\n2 passed, 1 skipped in 0.02s\n", ""),
                            "python3 -m pytest": (0, "test_app.py::test_main\n", "")},
                           default=(1, "", ""))

    code, out, _ = run_cli(codebase_health, [], cwd=tmp_path)

    assert (code, json.loads(out or "{}").get("unit_tests")) == (0, 6)


def test_unit_tests_of_a_python_repository_does_not_count_a_pytest_summary_line_the_fast_command_writes_on_stderr(
        codebase_health, run_cli, fake_processes, tmp_path):
    (tmp_path / "CLAUDE.md").write_text("veri: fast tests: `./check.sh`\n")
    (tmp_path / "app.py").write_text("def main():\n    return 0\n")
    fast_in_a_shell = " ".join(str(byte) for byte in b"./check.sh")
    fake_processes.answers({"git rev-parse HEAD": (0, SHA + "\n", ""),
                            "git ls-files": (0, "CLAUDE.md\0app.py\0", ""),
                            fast_in_a_shell: (0, "3 passed in 0.01s\n", "2 passed in 0.02s\n"),
                            "python3 -m pytest": (0, "test_app.py::test_main\n", "")},
                           default=(1, "", ""))

    code, out, _ = run_cli(codebase_health, [], cwd=tmp_path)

    assert (code, json.loads(out or "{}").get("unit_tests")) == (0, 3)


@pytest.mark.parametrize("fast,files,language_figures", [
    ("pytest -q",
     {"pytest.ini": "[pytest]\n", "app.py": "def main():\n    return 0\n",
      "test_app.py": "def test_main():\n    pass\n", "requirements.in": "alpha\n",
      "requirements.txt": "alpha==1.0\n"},
     {"dependencies": 1, "dependencies_direct": 1}),
    ("go test ./...",
     {"go.mod": "module example.test/m\n", "main.go": "package main\nfunc main() {}\n",
      "main_test.go": "package main\nfunc TestOne(t *testing.T) {}\n"},
     {"dependencies": 0, "dependencies_direct": 0}),
], ids=["python", "go"])
def test_a_fast_command_that_exits_non_zero_leaves_out_the_three_run_figures_and_names_each_with_its_exit_code(
        codebase_health, run_cli, fake_processes, monkeypatch, tmp_path, fast, files, language_figures):
    monkeypatch.setattr(os, "sched_getaffinity", lambda pid: {0, 1}, raising=False)
    for name, text in files.items():
        (tmp_path / name).write_text(text)
    fast_in_a_shell = " ".join(str(byte) for byte in fast.encode())
    fake_processes.answers({"git rev-parse HEAD": (0, SHA + "\n", ""),
                            "git ls-files": (0, "".join(name + "\0" for name in files), ""),
                            "python3 -m pytest": (0, "test_app.py::test_main\n", ""),
                            fast_in_a_shell: (7, "", "")},
                           default=(1, "", ""))
    others = {"commit": SHA, "cores": 2, "total_tests": 1, "functions": 1, "code_files": 1, "code_lines": 2,
              "test_files": 1, "test_lines": 2, "code_files_over": 0, "test_files_over": 0, **language_figures}
    absent = ("unit_tests", "unit_seconds", "functions_tested")

    code, out, err = run_cli(codebase_health, [], cwd=tmp_path)

    exit_code_named = {key: [bool(re.search(r"\b7\b", line)) for line in err.splitlines()
                             if re.search(rf"\b{key}\b", line)] for key in absent}
    assert (code, json.loads(out or "{}"), exit_code_named) == (0, others, {key: [True] for key in absent})


def test_the_stderr_line_for_each_run_figure_of_a_failed_fast_command_gives_the_reason_the_fast_command_exited_n(
        codebase_health, run_cli, fake_processes, tmp_path):
    (tmp_path / "CLAUDE.md").write_text("veri: fast tests: `make unit`\n")
    (tmp_path / "app.py").write_text("def main():\n    return 0\n")
    fast_in_a_shell = " ".join(str(byte) for byte in b"make unit")
    fake_processes.answers({"git rev-parse HEAD": (0, SHA + "\n", ""),
                            "git ls-files": (0, "CLAUDE.md\0app.py\0", ""),
                            fast_in_a_shell: (7, "", "")},
                           default=(1, "", ""))
    absent = ("unit_tests", "unit_seconds", "functions_tested")

    _, _, err = run_cli(codebase_health, [], cwd=tmp_path)

    reasons = {key: [line.partition(f"{key} left out: ")[2] for line in err.splitlines()
                     if re.search(rf"\b{key}\b", line)] for key in absent}
    assert reasons == {key: ["the fast command exited 7"] for key in absent}


def test_the_stderr_line_for_each_run_figure_of_a_repository_with_no_fast_command_gives_the_reason_no_command_gave_it(
        codebase_health, run_cli, fake_processes, tmp_path):
    (tmp_path / "app.py").write_text("def main():\n    return 0\n")
    answer_git(fake_processes, ["app.py"])
    absent = ("unit_tests", "unit_seconds", "functions_tested")

    _, _, err = run_cli(codebase_health, [], cwd=tmp_path)

    reasons = {key: [line.partition(f"{key} left out: ")[2] for line in err.splitlines()
                     if re.search(rf"\b{key}\b", line)] for key in absent}
    assert reasons == {key: ["no fast test command gave it"] for key in absent}


@pytest.mark.parametrize("fast, files, passed", [
    ("make unit",
     {"CLAUDE.md": "veri: fast tests: `make unit`\n", "app.py": "def main():\n    return 0\n"},
     "1 passed in 0.01s\n"),
    ("go test ./...",
     {"go.mod": "module example.test/m\n", "main.go": "package main\nfunc main() {}\n",
      "main_test.go": "package main\nfunc TestOne(t *testing.T) {}\n"},
     "ok  \texample.test/m\t0.01s\n"),
], ids=["python", "go"])
def test_a_fast_command_killed_by_a_signal_leaves_the_three_run_figures_out_of_the_object(
        codebase_health, run_cli, fake_processes, tmp_path, fast, files, passed):
    for name, text in files.items():
        (tmp_path / name).write_text(text)
    fast_in_a_shell = " ".join(str(byte) for byte in fast.encode())
    fake_processes.answers({"git rev-parse HEAD": (0, SHA + "\n", ""),
                            "git ls-files": (0, "".join(name + "\0" for name in files), ""),
                            fast_in_a_shell: (-signal.SIGKILL, passed, ""),
                            "go tool cover": (0, "example.test/m/main.go:2:\tmain\t100.0%\n", "")},
                           default=(1, "", ""))

    code, out, _ = run_cli(codebase_health, [], cwd=tmp_path)

    printed = json.loads(out or "{}")
    assert (code, printed.get("commit"), {"unit_tests", "unit_seconds", "functions_tested"} & set(printed)) == (
        0, SHA, set())


@pytest.mark.parametrize("fast, files, passed", [
    ("make unit",
     {"CLAUDE.md": "veri: fast tests: `make unit`\n", "app.py": "def main():\n    return 0\n"},
     "1 passed in 0.01s\n"),
    ("go test ./...",
     {"go.mod": "module example.test/m\n", "main.go": "package main\nfunc main() {}\n",
      "main_test.go": "package main\nfunc TestOne(t *testing.T) {}\n"},
     "ok  \texample.test/m\t0.01s\n"),
], ids=["python", "go"])
def test_a_fast_command_that_exits_5_leaves_the_three_run_figures_out_of_the_object(
        codebase_health, run_cli, fake_processes, tmp_path, fast, files, passed):
    for name, text in files.items():
        (tmp_path / name).write_text(text)
    fast_in_a_shell = " ".join(str(byte) for byte in fast.encode())
    fake_processes.answers({"git rev-parse HEAD": (0, SHA + "\n", ""),
                            "git ls-files": (0, "".join(name + "\0" for name in files), ""),
                            fast_in_a_shell: (5, passed, ""),
                            "go tool cover": (0, "example.test/m/main.go:2:\tmain\t100.0%\n", "")},
                           default=(1, "", ""))

    code, out, _ = run_cli(codebase_health, [], cwd=tmp_path)

    printed = json.loads(out or "{}")
    assert (code, printed.get("commit"), {"unit_tests", "unit_seconds", "functions_tested"} & set(printed)) == (
        0, SHA, set())


def test_the_fast_run_keeps_the_callers_pythonpath_beside_the_folder_of_the_line_1_plugin(
        codebase_health, run_cli, fake_processes, monkeypatch, tmp_path):
    callers = [str(tmp_path / "lib"), str(tmp_path / "vendor")]
    monkeypatch.setenv("PYTHONPATH", os.pathsep.join(callers))
    files = {"app.py": "def main(): return 0\n", "CLAUDE.md": "veri: fast tests: `./check.sh`\n"}
    for name, text in files.items():
        (tmp_path / name).write_text(text)
    seen = []

    def fast_run(line, **kwargs):
        entries = kwargs["env"]["PYTHONPATH"].split(os.pathsep)
        plugin = "veri_codebase_health_line_1.py"
        seen.append(([entry for entry in entries if entry in callers],
                     sum(os.path.isfile(os.path.join(entry, plugin)) for entry in entries)))
        return 0, "", ""

    fast_in_a_shell = " ".join(str(byte) for byte in b"./check.sh")
    fake_processes.answers({"git rev-parse HEAD": (0, SHA + "\n", ""),
                            "git ls-files": (0, "".join(name + "\0" for name in files), ""),
                            fast_in_a_shell: fast_run},
                           default=(1, "", ""))

    code, _, _ = run_cli(codebase_health, [], cwd=tmp_path)

    assert (code, seen) == (0, [(callers, 1)])


def test_the_fast_run_keeps_the_callers_pythonpath_as_it_is_when_no_function_has_its_body_on_line_1(
        codebase_health, run_cli, fake_processes, monkeypatch, tmp_path):
    callers = os.pathsep.join([str(tmp_path / "lib"), str(tmp_path / "vendor")])
    monkeypatch.setenv("PYTHONPATH", callers)
    files = {"app.py": "def main():\n    return 0\n", "CLAUDE.md": "veri: fast tests: `./check.sh`\n"}
    for name, text in files.items():
        (tmp_path / name).write_text(text)
    seen = []

    def fast_run(line, **kwargs):
        seen.append(kwargs["env"]["PYTHONPATH"])
        return 0, "", ""

    fast_in_a_shell = " ".join(str(byte) for byte in b"./check.sh")
    fake_processes.answers({"git rev-parse HEAD": (0, SHA + "\n", ""),
                            "git ls-files": (0, "".join(name + "\0" for name in files), ""),
                            fast_in_a_shell: fast_run},
                           default=(1, "", ""))

    code, _, _ = run_cli(codebase_health, [], cwd=tmp_path)

    assert (code, seen) == (0, [callers])


def test_the_fast_run_has_no_pythonpath_when_the_caller_has_none_and_no_function_has_its_body_on_line_1(
        codebase_health, run_cli, fake_processes, monkeypatch, tmp_path):
    monkeypatch.delenv("PYTHONPATH", raising=False)
    files = {"app.py": "def main():\n    return 0\n", "CLAUDE.md": "veri: fast tests: `./check.sh`\n"}
    for name, text in files.items():
        (tmp_path / name).write_text(text)
    seen = []

    def fast_run(line, **kwargs):
        seen.append("PYTHONPATH" in kwargs["env"])
        return 0, "", ""

    fast_in_a_shell = " ".join(str(byte) for byte in b"./check.sh")
    fake_processes.answers({"git rev-parse HEAD": (0, SHA + "\n", ""),
                            "git ls-files": (0, "".join(name + "\0" for name in files), ""),
                            fast_in_a_shell: fast_run},
                           default=(1, "", ""))

    code, _, _ = run_cli(codebase_health, [], cwd=tmp_path)

    assert (code, seen) == (0, [False])


def test_the_fast_run_and_the_pytest_collection_keep_the_callers_pytest_addopts_beside_the_no_cache_option(
        codebase_health, run_cli, fake_processes, monkeypatch, tmp_path):
    monkeypatch.setenv("PYTEST_ADDOPTS", "--durations=5")
    files = {"app.py": "def main(): return 0\n", "CLAUDE.md": "veri: fast tests: `./check.sh`\n"}
    for name, text in files.items():
        (tmp_path / name).write_text(text)
    seen = {}

    def started_as(run):
        def answer(line, **kwargs):
            options = kwargs["env"]["PYTEST_ADDOPTS"].split()
            seen[run] = ("--durations=5" in options, "-p no:cacheprovider" in " ".join(options))
            return 0, "", ""
        return answer

    fast_in_a_shell = " ".join(str(byte) for byte in b"./check.sh")
    fake_processes.answers({"git rev-parse HEAD": (0, SHA + "\n", ""),
                            "git ls-files": (0, "".join(name + "\0" for name in files), ""),
                            "python3 -m pytest": started_as("collection"),
                            fast_in_a_shell: started_as("fast run")},
                           default=(1, "", ""))

    code, _, _ = run_cli(codebase_health, [], cwd=tmp_path)

    assert (code, seen) == (0, {"fast run": (True, True), "collection": (True, True)})
