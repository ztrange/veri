"""In-process cases for veri/codebase_health.py, the module codebase-health.sh is a shim over (#6605, PRD 066.1)."""
import importlib
import json
import os
import re
from pathlib import Path

import pytest
from codebase_health_support import PYTHON_INPUTS, SHA, answer_git


@pytest.fixture
def codebase_health():
    return importlib.import_module("veri.codebase_health")


def test_any_argument_prints_the_usage_line_on_stderr_and_nothing_on_stdout_and_exits_2(codebase_health, run_cli):
    code, out, err = run_cli(codebase_health, ["extra"])

    assert (code, out, "usage: codebase-health.sh" in err.splitlines()) == (2, "", True)


def test_at_the_root_of_a_python_repository_prints_one_json_object_whose_commit_is_the_full_sha_of_head(
        codebase_health, run_cli, fake_processes, tmp_path):
    sha = "0123456789abcdef0123456789abcdef01234567"
    (tmp_path / "app.py").write_text("def main():\n    return 0\n")
    answer_git(fake_processes, ["app.py"], sha)

    code, out, _ = run_cli(codebase_health, [], cwd=tmp_path)

    assert (code, json.loads(out or "{}").get("commit")) == (0, sha)


def test_in_a_repository_with_no_tracked_py_file_and_no_root_go_mod_prints_nothing_says_so_on_stderr_and_exits_3(
        codebase_health, run_cli, fake_processes, tmp_path):
    (tmp_path / "README.md").write_text("# notes\n")
    (tmp_path / "run.sh").write_text("echo run\n")
    answer_git(fake_processes, ["README.md", "run.sh"])

    code, out, err = run_cli(codebase_health, [], cwd=tmp_path)

    assert (code, out, bool(err.strip())) == (3, "", True)


def test_a_repository_with_no_tracked_py_file_and_its_only_go_mod_in_a_subfolder_prints_nothing_and_exits_3(
        codebase_health, run_cli, fake_processes, tmp_path):
    files = {"README.md": "# notes\n",
             "tools/go.mod": "module example.test/tools\n",
             "tools/main.go": "package main\nfunc main() {}\n"}
    (tmp_path / "tools").mkdir()
    for name, text in files.items():
        (tmp_path / name).write_text(text)
    answer_git(fake_processes, files)

    code, out, _ = run_cli(codebase_health, [], cwd=tmp_path)

    assert (code, out) == (3, "")


def test_counts_the_code_files_over_400_lines_and_the_test_files_over_1000(
        codebase_health, run_cli, fake_processes, tmp_path):
    files = {"at_limit.py": 400, "past_limit.py": 401, "test_at_limit.py": 1000, "test_past_limit.py": 1001}
    for name, count in files.items():
        (tmp_path / name).write_text("x\n" * count)
    answer_git(fake_processes, files)

    code, out, _ = run_cli(codebase_health, [], cwd=tmp_path)

    printed = json.loads(out or "{}")
    assert (code, printed.get("code_files_over"), printed.get("test_files_over")) == (0, 1, 1)


def test_a_tracked_myconftest_py_is_counted_as_a_code_file_not_as_a_test_file(
        codebase_health, run_cli, fake_processes, tmp_path):
    (tmp_path / "myconftest.py").write_text("x\n")
    answer_git(fake_processes, ["myconftest.py"])

    code, out, _ = run_cli(codebase_health, [], cwd=tmp_path)

    printed = json.loads(out or "{}")
    assert (code, printed.get("code_files"), printed.get("test_files")) == (0, 1, 0)


def test_cores_is_the_number_of_processors_in_the_affinity_of_this_process_not_the_count_of_the_machine(
        codebase_health, run_cli, fake_processes, monkeypatch, tmp_path):
    monkeypatch.setattr(os, "sched_getaffinity", lambda pid: {1, 4, 6}, raising=False)
    monkeypatch.setattr(os, "cpu_count", lambda: 8)
    (tmp_path / "app.py").write_text("x\n")
    answer_git(fake_processes, ["app.py"])

    code, out, _ = run_cli(codebase_health, [], cwd=tmp_path)

    assert (code, json.loads(out or "{}").get("cores")) == (0, 3)


def test_cores_is_the_count_of_the_machine_on_a_platform_that_gives_no_cpu_affinity(
        codebase_health, run_cli, fake_processes, monkeypatch, tmp_path):
    monkeypatch.delattr(os, "sched_getaffinity", raising=False)
    monkeypatch.setattr(os, "cpu_count", lambda: 8)
    (tmp_path / "app.py").write_text("x\n")
    answer_git(fake_processes, ["app.py"])

    code, out, _ = run_cli(codebase_health, [], cwd=tmp_path)

    assert (code, json.loads(out or "{}").get("cores")) == (0, 8)


def test_this_repository_names_skills_as_its_shipped_folder(codebase_health):
    claude_md = Path(__file__).resolve().parents[6] / "CLAUDE.md"

    declared = codebase_health.detect_test_command.declared_in(str(claude_md), b"veri: shipped folder:")

    assert declared == b"skills"


def test_scripts_md_has_one_entry_for_codebase_health_sh():
    scripts_md = Path(__file__).resolve().parents[4] / "SCRIPTS.md"

    entries = re.findall(r"^- `\$S/codebase-health\.sh[` ]", scripts_md.read_text(), re.M)

    assert len(entries) == 1


def test_in_a_python_repository_the_fast_runs_figures_and_reasons_come_before_those_of_the_collected_tests_dependencies_and_build_bytes(
        codebase_health, run_cli, fake_processes, monkeypatch, tmp_path):
    monkeypatch.delenv("COVERAGE_PROCESS_START", raising=False)
    monkeypatch.setattr(codebase_health, "clock", lambda: 100.0)
    for name, text in PYTHON_INPUTS.items():
        if name != "requirements.in":
            (tmp_path / name).parent.mkdir(exist_ok=True)
            (tmp_path / name).write_text(text)
    fast_in_a_shell = " ".join(str(byte) for byte in b"./check.sh")
    fake_processes.answers({"git rev-parse HEAD": (0, SHA + "\n", ""),
                            "git ls-files": (0, "".join(name + "\0" for name in PYTHON_INPUTS), ""),
                            fast_in_a_shell: (0, "1 passed in 0.01s\n", ""),
                            "python3 -m pytest": (0, "test_app.py::test_main\n", ""),
                            "python3 -c": (0, "{}", "")})

    code, out, err = run_cli(codebase_health, [], cwd=tmp_path)

    ordered = ("unit_seconds", "unit_tests", "total_tests", "dependencies", "build_bytes")
    printed = [key for key in json.loads(out or "{}") if key in ordered]
    left_out = [line.partition(" left out: ")[0].split()[-1] for line in err.splitlines() if " left out: " in line]
    assert (code, printed, left_out) == (0, list(ordered), ["functions_tested", "dependencies_direct"])


def test_in_a_go_repository_the_fast_runs_figures_and_reasons_come_before_those_of_the_dependencies_and_build_bytes(
        codebase_health, run_cli, fake_processes, monkeypatch, tmp_path):
    monkeypatch.setattr(codebase_health, "clock", lambda: 100.0)
    files = {"main.go": "package main\nfunc main() {}\n",
             "main_test.go": "package main\nfunc TestOne(t *testing.T) {}\n",
             "CLAUDE.md": "veri: fast tests: `./check.sh`\n"}
    for name, text in files.items():
        (tmp_path / name).write_text(text)

    def build(line, **kwargs):
        Path(line.split()[3]).write_bytes(b"x")
        return 0, "", ""

    fast_in_a_shell = " ".join(str(byte) for byte in b"./check.sh")
    fake_processes.answers({"git rev-parse HEAD": (0, SHA + "\n", ""),
                            "git ls-files": (0, "".join(name + "\0" for name in ["go.mod", *files]), ""),
                            fast_in_a_shell: (0, "", ""),
                            "go tool cover": (1, "", ""),
                            "go list": (0, "example.test/m\n", ""),
                            "go build": build})

    def measured():
        code, out, err = run_cli(codebase_health, [], cwd=tmp_path)
        ordered = ("unit_seconds", "unit_tests", "dependencies", "dependencies_direct", "build_bytes")
        printed = [key for key in json.loads(out or "{}") if key in ordered]
        left_out = [line.partition(" left out: ")[0].split()[-1] for line in err.splitlines() if " left out: " in line]
        return code, printed, left_out

    without_go_mod = measured()
    (tmp_path / "go.mod").write_text("module example.test/m\n")
    with_go_mod = measured()

    assert without_go_mod == (0, ["unit_seconds", "unit_tests", "build_bytes"],
                              ["functions_tested", "dependencies", "dependencies_direct"])
    assert with_go_mod == (0, ["unit_seconds", "unit_tests", "dependencies", "dependencies_direct", "build_bytes"],
                           ["functions_tested"])
