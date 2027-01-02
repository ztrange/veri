"""In-process cases for veri/codebase_health.py when reading an input raises (#6605, PRD 066.1)."""
import importlib
import json
import os
import re

import pytest
from codebase_health_support import PYTHON_INPUTS, SHA


@pytest.fixture
def codebase_health():
    return importlib.import_module("veri.codebase_health")


GO_INPUTS = {"go.mod": "module example.test/m\n", "main.go": "package main\nfunc main() {}\n",
             "main_test.go": "package main\nfunc TestOne(t *testing.T) {}\n",
             "CLAUDE.md": "veri: fast tests: `./check.sh`\n"}


@pytest.mark.parametrize("error", [OSError, ValueError, RuntimeError])
@pytest.mark.parametrize("files,unreadable,lost", [
    (PYTHON_INPUTS, "open app.py", ("code_lines", "code_files_over", "functions", "functions_tested")),
    (PYTHON_INPUTS, "open test_app.py", ("test_lines", "test_files_over")),
    (PYTHON_INPUTS, "open requirements.txt", ("dependencies",)),
    (PYTHON_INPUTS, "open requirements.in", ("dependencies_direct",)),
    (PYTHON_INPUTS, "lstat skills/guide.md", ("build_bytes",)),
    (PYTHON_INPUTS, "open CLAUDE.md", ("unit_tests", "unit_seconds", "functions_tested", "build_bytes")),
    (PYTHON_INPUTS, "run python3 -m pytest", ("total_tests",)),
    (PYTHON_INPUTS, "run python3 -c", ("functions_tested",)),
    (GO_INPUTS, "open main.go", ("code_lines", "code_files_over", "functions", "functions_tested")),
    (GO_INPUTS, "open main_test.go", ("test_lines", "test_files_over", "total_tests", "unit_tests")),
    (GO_INPUTS, "open go.mod", ("dependencies", "dependencies_direct", "functions_tested")),
    (GO_INPUTS, "open CLAUDE.md", ("unit_tests", "unit_seconds", "functions_tested")),
    (GO_INPUTS, "run go tool cover", ("functions_tested",)),
    (GO_INPUTS, "run go list", ("build_bytes",)),
    (GO_INPUTS, "getsize 0", ("build_bytes",)),
], ids=["py-source", "py-test", "txt", "in", "shipped-file", "py-claude-md", "collection", "coverage-data",
        "go-source", "go-test", "go-mod", "go-claude-md", "cover-report", "go-list", "go-program"])
def test_an_oserror_or_valueerror_reading_an_input_leaves_out_only_its_figures_and_any_other_error_ends_the_command(
        codebase_health, run_cli, fake_processes, monkeypatch, tmp_path, files, unreadable, lost, error):
    monkeypatch.delenv("COVERAGE_PROCESS_START", raising=False)
    monkeypatch.setattr(codebase_health, "clock", lambda: 100.0)
    for name, text in files.items():
        (tmp_path / name).parent.mkdir(exist_ok=True)
        (tmp_path / name).write_text(text)

    def fast_run(line, **kwargs):
        if "COVERAGE_PROCESS_START" in kwargs["env"]:
            scratch = os.path.dirname(kwargs["env"]["COVERAGE_PROCESS_START"])
            with open(os.path.join(scratch, "data.host.1"), "w") as data:
                data.write("")
        return 0, "1 passed in 0.01s\n", ""

    def go_build(line, **kwargs):
        with open(line.split()[3], "w") as program:
            program.write("program")
        return 0, "", ""

    answers = {"git rev-parse HEAD": (0, SHA + "\n", ""),
               "git ls-files": (0, "".join(name + "\0" for name in files), ""),
               " ".join(str(byte) for byte in b"./check.sh"): fast_run,
               "python3 -m pytest": (0, "test_app.py::test_main\n", ""),
               "python3 -c": (0, "{}", ""),
               "go tool cover": (0, "example.test/m/main.go:2:\tmain\t100.0%\n", ""),
               "go list": (0, "example.test/m\n", ""),
               "go build": go_build}
    fake_processes.answers(answers)
    _, complete, _ = run_cli(codebase_health, [], cwd=tmp_path)
    complete = json.loads(complete)
    how, target = unreadable.split(" ", 1)
    failure = error("injected failure")

    def failing(real):
        def call(path, *args, **kwargs):
            if os.path.basename(str(path)) == os.path.basename(target):
                raise failure
            return real(path, *args, **kwargs)
        return call

    if how == "run":
        fake_processes.answers({**answers, target: failure})
    elif how == "open":
        for module in (codebase_health, codebase_health.go_fast_run, codebase_health.detect_test_command):
            monkeypatch.setattr(module, "open", failing(open), raising=False)
    elif how == "lstat":
        monkeypatch.setattr(os, "lstat", failing(os.lstat))
    else:
        monkeypatch.setattr(os.path, "getsize", failing(os.path.getsize))

    code, out, err = run_cli(codebase_health, [], cwd=tmp_path)

    assert set(lost) <= set(complete)
    if error is RuntimeError:
        assert (code, out, "RuntimeError" in err) == (2, "", True)
        return
    named = {key: len([line for line in err.splitlines() if re.search(rf"\b{key}\b", line)]) for key in lost}
    assert (code, json.loads(out or "{}"), named) == (
        0, {key: value for key, value in complete.items() if key not in lost}, dict.fromkeys(lost, 1))


@pytest.mark.parametrize("files,unreadable,source,lost", [
    (PYTHON_INPUTS, "run python3 -m pytest", "pytest collection", ("total_tests",)),
    (PYTHON_INPUTS, "run ./check.sh", "the fast run", ("unit_tests", "unit_seconds", "functions_tested")),
    (PYTHON_INPUTS, "run python3 -c", "the coverage data", ("functions_tested",)),
    (GO_INPUTS, "run go tool cover", "go tool cover", ("functions_tested",)),
    (GO_INPUTS, "run go list", "the built programs", ("build_bytes",)),
    (PYTHON_INPUTS, "lstat skills/guide.md", "a file the shipped folder is read from", ("build_bytes",)),
], ids=["collection", "fast-run", "coverage-data", "cover-report", "built-programs", "shipped-file"])
def test_the_stderr_line_for_a_figure_whose_input_named_in_words_raises_an_oserror_gives_the_input_and_the_error(
        codebase_health, run_cli, fake_processes, monkeypatch, tmp_path, files, unreadable, source, lost):
    monkeypatch.delenv("COVERAGE_PROCESS_START", raising=False)
    for name, text in files.items():
        (tmp_path / name).parent.mkdir(exist_ok=True)
        (tmp_path / name).write_text(text)

    def fast_run(line, **kwargs):
        if "COVERAGE_PROCESS_START" in kwargs["env"]:
            scratch = os.path.dirname(kwargs["env"]["COVERAGE_PROCESS_START"])
            with open(os.path.join(scratch, "data.host.1"), "w") as data:
                data.write("")
        return 0, "1 passed in 0.01s\n", ""

    def in_a_shell(command):
        return " ".join(str(byte) for byte in command.encode())

    answers = {"git rev-parse HEAD": (0, SHA + "\n", ""),
               "git ls-files": (0, "".join(name + "\0" for name in files), ""),
               in_a_shell("./check.sh"): fast_run,
               "python3 -m pytest": (0, "test_app.py::test_main\n", ""),
               "python3 -c": (0, "{}", ""),
               "go tool cover": (0, "example.test/m/main.go:2:\tmain\t100.0%\n", ""),
               "go list": (0, "", "")}
    how, target = unreadable.split(" ", 1)
    failure = OSError("injected failure")
    if how == "run":
        answers[in_a_shell(target) if target == "./check.sh" else target] = failure
    else:
        real_lstat = os.lstat

        def failing_lstat(path, *args, **kwargs):
            if os.path.basename(str(path)) == os.path.basename(target):
                raise failure
            return real_lstat(path, *args, **kwargs)

        monkeypatch.setattr(os, "lstat", failing_lstat)
    fake_processes.answers(answers)

    code, _, err = run_cli(codebase_health, [], cwd=tmp_path)

    reasons = {key: [line.partition(f"{key} left out: ")[2] for line in err.splitlines()
                     if f"{key} left out: " in line] for key in lost}
    assert (code, reasons) == (0, dict.fromkeys(lost, [f"{source}: injected failure"]))
