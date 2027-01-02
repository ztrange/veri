"""In-process cases for the functions_tested figure of veri/codebase_health.py and its coverage data (#6605, PRD 066.1)."""
import importlib
import json
import os
import re

import pytest
from codebase_health_support import SHA


@pytest.fixture
def codebase_health():
    return importlib.import_module("veri.codebase_health")


def test_a_go_measurement_with_no_go_executable_leaves_out_the_figures_needing_it_names_them_and_exits_0(
        codebase_health, run_cli, fake_processes, monkeypatch, tmp_path):
    monkeypatch.setattr(os, "sched_getaffinity", lambda pid: {0, 1}, raising=False)
    files = {"go.mod": "module example.test/m\n", "main.go": "package main\nfunc main() {}\n",
             "main_test.go": "package main\nfunc TestOne(t *testing.T) {}\n"}
    for name, text in files.items():
        (tmp_path / name).write_text(text)
    fast_in_a_shell = " ".join(str(byte) for byte in b"go test ./...")
    fake_processes.answers({"git rev-parse HEAD": (0, SHA + "\n", ""),
                            "git ls-files": (0, "".join(name + "\0" for name in files), ""),
                            fast_in_a_shell: (127, "", "go: not found\n"),
                            "go ": FileNotFoundError(2, "No such file or directory", "go")},
                           default=(1, "", ""))
    others = {"commit": SHA, "cores": 2, "total_tests": 1, "functions": 1, "code_files": 1, "code_lines": 2,
              "test_files": 1, "test_lines": 2, "code_files_over": 0, "test_files_over": 0, "dependencies": 0,
              "dependencies_direct": 0}
    absent = ("unit_tests", "unit_seconds", "functions_tested", "build_bytes")

    code, out, err = run_cli(codebase_health, [], cwd=tmp_path)

    named = {key: len([line for line in err.splitlines() if re.search(rf"\b{key}\b", line)]) for key in absent}
    assert (code, json.loads(out or "{}"), named) == (0, others, dict.fromkeys(absent, 1))


def test_a_go_repository_whose_fast_command_exits_0_with_no_go_executable_leaves_functions_tested_out_and_names_it(
        codebase_health, run_cli, fake_processes, monkeypatch, tmp_path):
    monkeypatch.setattr(os, "sched_getaffinity", lambda pid: {0, 1}, raising=False)
    monkeypatch.setattr(codebase_health, "clock", lambda: 100.0)
    files = {"go.mod": "module example.test/m\n", "main.go": "package main\nfunc main() {}\n",
             "main_test.go": "package main\nfunc TestOne(t *testing.T) {}\n",
             "CLAUDE.md": "veri: fast tests: `./check.sh`\n"}
    for name, text in files.items():
        (tmp_path / name).write_text(text)
    fast_in_a_shell = " ".join(str(byte) for byte in b"./check.sh")
    fake_processes.answers({"git rev-parse HEAD": (0, SHA + "\n", ""),
                            "git ls-files": (0, "".join(name + "\0" for name in files), ""),
                            fast_in_a_shell: (0, "", ""),
                            "go ": FileNotFoundError(2, "No such file or directory", "go")},
                           default=(1, "", ""))
    others = {"commit": SHA, "cores": 2, "unit_tests": 1, "unit_seconds": 0, "total_tests": 1, "functions": 1,
              "code_files": 1, "code_lines": 2, "test_files": 1, "test_lines": 2, "code_files_over": 0,
              "test_files_over": 0, "dependencies": 0, "dependencies_direct": 0}

    code, out, err = run_cli(codebase_health, [], cwd=tmp_path)

    named = {key: [line for line in err.splitlines() if re.search(rf"\b{key}\b", line)]
             for key in ("functions_tested", "build_bytes")}
    assert (code, json.loads(out or "{}"), {key: len(lines) for key, lines in named.items()}) == (
        0, others, {"functions_tested": 1, "build_bytes": 1})
    assert re.search(r"\bgo\b", named["functions_tested"][0])


def test_a_go_repository_whose_fast_command_succeeds_with_no_go_executable_gives_that_as_the_functions_tested_reason(
        codebase_health, run_cli, fake_processes, tmp_path):
    files = {"go.mod": "module example.test/m\n", "main.go": "package main\nfunc main() {}\n",
             "CLAUDE.md": "veri: fast tests: `./check.sh`\n"}
    for name, text in files.items():
        (tmp_path / name).write_text(text)
    fast_in_a_shell = " ".join(str(byte) for byte in b"./check.sh")
    fake_processes.answers({"git rev-parse HEAD": (0, SHA + "\n", ""),
                            "git ls-files": (0, "".join(name + "\0" for name in files), ""),
                            fast_in_a_shell: (0, "", ""),
                            "go ": FileNotFoundError(2, "No such file or directory", "go")},
                           default=(1, "", ""))

    code, out, err = run_cli(codebase_health, [], cwd=tmp_path)

    named = [line for line in err.splitlines() if re.search(r"\bfunctions_tested\b", line)]
    assert (code, [line.endswith(": no go executable") for line in named]) == (0, [True])


def test_a_failure_to_read_the_coverage_data_leaves_functions_tested_out_and_names_it_with_the_readers_exit_code(
        codebase_health, run_cli, fake_processes, monkeypatch, tmp_path):
    monkeypatch.setattr(codebase_health, "clock", lambda: 100.0)
    files = {"app.py": "def main():\n    return 0\n", "CLAUDE.md": "veri: fast tests: `./check.sh`\n"}
    for name, text in files.items():
        (tmp_path / name).write_text(text)

    def fast_run(line, **kwargs):
        scratch = os.path.dirname(kwargs["env"]["COVERAGE_PROCESS_START"])
        with open(os.path.join(scratch, "data.host.1"), "w") as data:
            data.write("not coverage data")
        return 0, "1 passed in 0.01s\n", ""

    fast_in_a_shell = " ".join(str(byte) for byte in b"./check.sh")
    fake_processes.answers({"git rev-parse HEAD": (0, SHA + "\n", ""),
                            "git ls-files": (0, "".join(name + "\0" for name in files), ""),
                            "python3 -c": (9, "", ""),
                            fast_in_a_shell: fast_run},
                           default=(1, "", ""))

    code, out, err = run_cli(codebase_health, [], cwd=tmp_path)

    printed = json.loads(out or "{}")
    exit_code_named = [bool(re.search(r"\b9\b", line)) for line in err.splitlines()
                       if re.search(r"\bfunctions_tested\b", line)]
    assert (code, printed.get("unit_tests"), printed.get("unit_seconds"), "functions_tested" in printed,
            exit_code_named) == (0, 1, 0, False, [True])


def test_the_stderr_line_for_functions_tested_of_a_failed_coverage_data_read_gives_the_reason_reading_it_exited_n(
        codebase_health, run_cli, fake_processes, tmp_path):
    files = {"app.py": "def main(): return 0\n", "CLAUDE.md": "veri: fast tests: `./check.sh`\n"}
    for name, text in files.items():
        (tmp_path / name).write_text(text)

    def fast_run(line, **kwargs):
        scratch = os.path.dirname(kwargs["env"]["COVERAGE_PROCESS_START"])
        with open(os.path.join(scratch, "data.host.1"), "w") as data:
            data.write("not coverage data")
        return 0, "1 passed in 0.01s\n", ""

    fast_in_a_shell = " ".join(str(byte) for byte in b"./check.sh")
    fake_processes.answers({"git rev-parse HEAD": (0, SHA + "\n", ""),
                            "git ls-files": (0, "".join(name + "\0" for name in files), ""),
                            "python3 -c": (9, "", ""),
                            fast_in_a_shell: fast_run},
                           default=(1, "", ""))

    _, _, err = run_cli(codebase_health, [], cwd=tmp_path)

    reasons = [line.partition("functions_tested left out: ")[2] for line in err.splitlines()
               if re.search(r"\bfunctions_tested\b", line)]
    assert reasons == ["reading the coverage data exited 9"]


def test_coverage_data_with_no_calls_file_of_the_line_1_plugin_leaves_functions_tested_out_and_names_it_with_a_reason(
        codebase_health, run_cli, fake_processes, monkeypatch, tmp_path):
    monkeypatch.setattr(codebase_health, "clock", lambda: 100.0)
    files = {"app.py": "def main(): return 0\n", "CLAUDE.md": "veri: fast tests: `./check.sh`\n"}
    for name, text in files.items():
        (tmp_path / name).write_text(text)

    def fast_run(line, **kwargs):
        scratch = os.path.dirname(kwargs["env"]["COVERAGE_PROCESS_START"])
        with open(os.path.join(scratch, "data.host.1"), "w") as data:
            data.write("")
        return 0, "1 passed in 0.01s\n", ""

    fast_in_a_shell = " ".join(str(byte) for byte in b"./check.sh")
    fake_processes.answers({"git rev-parse HEAD": (0, SHA + "\n", ""),
                            "git ls-files": (0, "".join(name + "\0" for name in files), ""),
                            "python3 -c": (0, "{}", ""),
                            fast_in_a_shell: fast_run},
                           default=(1, "", ""))

    code, out, err = run_cli(codebase_health, [], cwd=tmp_path)

    printed = json.loads(out or "{}")
    coverage_named = [bool(re.search(r"\bcoverage\b", line)) for line in err.splitlines()
                      if re.search(r"\bfunctions_tested\b", line)]
    assert (code, printed.get("unit_tests"), printed.get("unit_seconds"), "functions_tested" in printed,
            coverage_named) == (0, 1, 0, False, [True])


@pytest.mark.parametrize("data_files", [[], ["data.host.1"]], ids=["no-data-file", "no-calls-file"])
def test_the_stderr_line_for_functions_tested_of_a_run_with_no_coverage_record_gives_the_reason_coverage_did_not_start(
        codebase_health, run_cli, fake_processes, tmp_path, data_files):
    files = {"app.py": "def main(): return 0\n", "CLAUDE.md": "veri: fast tests: `./check.sh`\n"}
    for name, text in files.items():
        (tmp_path / name).write_text(text)

    def fast_run(line, **kwargs):
        scratch = os.path.dirname(kwargs["env"]["COVERAGE_PROCESS_START"])
        for name in data_files:
            with open(os.path.join(scratch, name), "w") as data:
                data.write("")
        return 0, "1 passed in 0.01s\n", ""

    fast_in_a_shell = " ".join(str(byte) for byte in b"./check.sh")
    fake_processes.answers({"git rev-parse HEAD": (0, SHA + "\n", ""),
                            "git ls-files": (0, "".join(name + "\0" for name in files), ""),
                            "python3 -c": (0, "{}", ""),
                            fast_in_a_shell: fast_run},
                           default=(1, "", ""))

    _, _, err = run_cli(codebase_health, [], cwd=tmp_path)

    reasons = [line.partition("functions_tested left out: ")[2] for line in err.splitlines()
               if re.search(r"\bfunctions_tested\b", line)]
    assert reasons == ["coverage did not start in the fast run"]


def test_functions_tested_of_a_go_repository_is_matched_by_its_module_line_not_a_comment_above_that_holds_module_x(
        codebase_health, run_cli, fake_processes, tmp_path):
    files = {"go.mod": "// module x\nmodule example.test/m\n",
             "main.go": "package main\nfunc main() {}\n",
             "CLAUDE.md": "veri: fast tests: `./check.sh`\n"}
    for name, text in files.items():
        (tmp_path / name).write_text(text)
    fast_in_a_shell = " ".join(str(byte) for byte in b"./check.sh")
    fake_processes.answers({"git rev-parse HEAD": (0, SHA + "\n", ""),
                            "git ls-files": (0, "".join(name + "\0" for name in files), ""),
                            fast_in_a_shell: (0, "", ""),
                            "go tool cover": (0, "example.test/m/main.go:2:\tmain\t100.0%\n", "")},
                           default=(1, "", ""))

    code, out, _ = run_cli(codebase_health, [], cwd=tmp_path)

    assert (code, json.loads(out or "{}").get("functions_tested")) == (0, 1)


def test_a_failing_go_tool_cover_leaves_functions_tested_out_and_names_it_with_its_exit_code(
        codebase_health, run_cli, fake_processes, monkeypatch, tmp_path):
    monkeypatch.setattr(codebase_health, "clock", lambda: 100.0)
    files = {"go.mod": "module example.test/m\n", "main.go": "package main\nfunc main() {}\n",
             "main_test.go": "package main\nfunc TestOne(t *testing.T) {}\n",
             "CLAUDE.md": "veri: fast tests: `./check.sh`\n"}
    for name, text in files.items():
        (tmp_path / name).write_text(text)
    fast_in_a_shell = " ".join(str(byte) for byte in b"./check.sh")
    fake_processes.answers({"git rev-parse HEAD": (0, SHA + "\n", ""),
                            "git ls-files": (0, "".join(name + "\0" for name in files), ""),
                            fast_in_a_shell: (0, "", ""),
                            "go tool cover": (7, "", "cover: bad profile\n")},
                           default=(1, "", ""))

    code, out, err = run_cli(codebase_health, [], cwd=tmp_path)

    printed = json.loads(out or "{}")
    exit_code_named = [bool(re.search(r"\b7\b", line)) for line in err.splitlines()
                       if re.search(r"\bfunctions_tested\b", line)]
    assert (code, printed.get("unit_tests"), printed.get("unit_seconds"), "functions_tested" in printed,
            exit_code_named) == (0, 1, 0, False, [True])


def test_the_stderr_line_for_functions_tested_of_a_failed_cover_report_gives_the_reason_go_tool_cover_exited_n(
        codebase_health, run_cli, fake_processes, tmp_path):
    files = {"go.mod": "module example.test/m\n", "main.go": "package main\nfunc main() {}\n",
             "CLAUDE.md": "veri: fast tests: `./check.sh`\n"}
    for name, text in files.items():
        (tmp_path / name).write_text(text)
    fast_in_a_shell = " ".join(str(byte) for byte in b"./check.sh")
    fake_processes.answers({"git rev-parse HEAD": (0, SHA + "\n", ""),
                            "git ls-files": (0, "".join(name + "\0" for name in files), ""),
                            fast_in_a_shell: (0, "", ""),
                            "go tool cover": (7, "", "cover: bad profile\n")},
                           default=(1, "", ""))

    _, _, err = run_cli(codebase_health, [], cwd=tmp_path)

    reasons = [line.partition("functions_tested left out: ")[2] for line in err.splitlines()
               if re.search(r"\bfunctions_tested\b", line)]
    assert reasons == ["go tool cover exited 7"]


def test_the_temporary_folder_of_the_python_fast_runs_coverage_data_is_removed_after_the_measurement(
        codebase_health, run_cli, fake_processes, tmp_path):
    files = {"app.py": "def main():\n    return 0\n", "CLAUDE.md": "veri: fast tests: `./check.sh`\n"}
    for name, text in files.items():
        (tmp_path / name).write_text(text)
    held = {}

    def fast_run(line, **kwargs):
        scratch = os.path.dirname(kwargs["env"]["COVERAGE_PROCESS_START"])
        with open(os.path.join(scratch, "data.host.1"), "w") as data:
            data.write("")
        held[scratch] = os.listdir(scratch)
        return 0, "1 passed in 0.01s\n", ""

    fast_in_a_shell = " ".join(str(byte) for byte in b"./check.sh")
    fake_processes.answers({"git rev-parse HEAD": (0, SHA + "\n", ""),
                            "git ls-files": (0, "".join(name + "\0" for name in files), ""),
                            "python3 -c": (0, "{}", ""),
                            fast_in_a_shell: fast_run},
                           default=(1, "", ""))

    code, _, _ = run_cli(codebase_health, [], cwd=tmp_path)

    left = [(("data.host.1" in names), os.path.exists(scratch)) for scratch, names in held.items()]
    assert (code, left) == (0, [(True, False)])


def test_the_temporary_folder_of_the_go_fast_runs_cover_profile_is_removed_after_the_measurement(
        codebase_health, run_cli, fake_processes, tmp_path):
    files = {"go.mod": "module example.test/m\n", "main.go": "package main\nfunc main() {}\n",
             "CLAUDE.md": "veri: fast tests: `./check.sh`\n"}
    for name, text in files.items():
        (tmp_path / name).write_text(text)
    held = {}

    def fast_run(line, **kwargs):
        profile = re.search(r"-coverprofile=(\S+)", kwargs["env"]["GOFLAGS"])[1]
        with open(profile, "w") as cover:
            cover.write("mode: set\n")
        held[os.path.dirname(profile)] = os.path.basename(profile)
        return 0, "ok  \texample.test/m\t0.01s\n", ""

    fast_in_a_shell = " ".join(str(byte) for byte in b"./check.sh")
    fake_processes.answers({"git rev-parse HEAD": (0, SHA + "\n", ""),
                            "git ls-files": (0, "".join(name + "\0" for name in files), ""),
                            "go tool cover": (0, "example.test/m/main.go:2:\tmain\t100.0%\n", ""),
                            fast_in_a_shell: fast_run},
                           default=(1, "", ""))

    code, _, _ = run_cli(codebase_health, [], cwd=tmp_path)

    left = [(bool(name), os.path.exists(scratch)) for scratch, name in held.items()]
    assert (code, left) == (0, [(True, False)])


def test_a_go_fast_run_whose_wrapper_kept_no_profile_leaves_gos_own_profile_or_its_absence_alone_6694(
        codebase_health, run_cli, fake_processes, tmp_path):
    files = {"go.mod": "module example.test/m\n", "main.go": "package main\nfunc main() {}\n",
             "CLAUDE.md": "veri: fast tests: `./check.sh`\n"}
    for name, text in files.items():
        (tmp_path / name).write_text(text)
    own_profile = "mode: set\nexample.test/m/main.go:2.14,2.15 0 1\n"
    written = [own_profile, None]
    read_by_cover = []

    def fast_run(line, **kwargs):
        text = written[len(read_by_cover)]
        if text is not None:
            with open(re.search(r"-coverprofile=(\S+)", kwargs["env"]["GOFLAGS"])[1], "w") as profile:
                profile.write(text)
        return 0, "", ""

    def cover(line, **kwargs):
        path = line.partition("-func=")[2]
        if os.path.exists(path):
            with open(path) as profile:
                read_by_cover.append(profile.read())
        else:
            read_by_cover.append(None)
        return 0, "", ""

    fast_in_a_shell = " ".join(str(byte) for byte in b"./check.sh")
    fake_processes.answers({"git rev-parse HEAD": (0, SHA + "\n", ""),
                            "git ls-files": (0, "".join(name + "\0" for name in files), ""),
                            fast_in_a_shell: fast_run,
                            "go tool cover": cover},
                           default=(1, "", ""))

    codes = [run_cli(codebase_health, [], cwd=tmp_path)[0] for _ in written]

    assert (codes, read_by_cover) == ([0, 0], [own_profile, None])
