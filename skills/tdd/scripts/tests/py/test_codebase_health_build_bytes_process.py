"""Cases for the build_bytes figure of codebase_health.py over real Go repositories."""
import importlib
import json
import os
import shutil
import subprocess
import sys

import pytest

from repo_builder import commit_all, new_repo
from stub_script import write_stub


@pytest.fixture(autouse=True)
def python3_with_the_test_tools(monkeypatch):
    monkeypatch.setenv("PATH", f"{os.path.dirname(sys.executable)}{os.pathsep}{os.environ['PATH']}")


@pytest.mark.process("git ls-files and a real go over a repository holding a program that does not compile")
def test_build_bytes_of_a_go_repository_with_a_program_that_does_not_compile_is_left_out_and_named(
        tmp_path, run_cli, monkeypatch):
    codebase_health = importlib.import_module("veri.codebase_health")
    monkeypatch.delenv("GOFLAGS", raising=False)
    repo = new_repo(tmp_path / "repo")
    files = {
        "CLAUDE.md": "veri: fast tests: `go test ./lib`\n",
        "go.mod": "module example.test/m\n\ngo 1.21\n",
        "lib/lib.go": "package lib\n\nfunc Own() int {\n\treturn 1\n}\n",
        "lib/lib_test.go": 'package lib\n\nimport "testing"\n\nfunc TestOwn(t *testing.T) {\n\tOwn()\n}\n',
        "cmd/broken/main.go": "package main\n\nfunc main() {\n\tundefined()\n}\n",
    }
    for name, text in files.items():
        (repo / name).parent.mkdir(parents=True, exist_ok=True)
        (repo / name).write_text(text)
    commit_all(repo, "module")

    code, out, err = run_cli(codebase_health, [], cwd=repo)

    named = [line for line in err.splitlines() if "build_bytes" in line]
    assert (code, sorted(json.loads(out or "{}")), len(named)) == (0, sorted([
        "commit", "cores", "total_tests", "functions", "functions_tested", "unit_tests", "unit_seconds",
        "code_files", "code_lines", "test_files", "test_lines", "code_files_over", "test_files_over",
        "dependencies", "dependencies_direct"]), 1)


@pytest.mark.process("git ls-files and a real go building two programs whose folders share a base name")
def test_build_bytes_of_a_go_repository_with_no_cmd_folder_sums_every_main_package_two_of_one_name_both_counted(
        tmp_path, run_cli, monkeypatch):
    codebase_health = importlib.import_module("veri.codebase_health")
    monkeypatch.delenv("GOFLAGS", raising=False)
    repo = new_repo(tmp_path / "repo")
    files = {
        "CLAUDE.md": "veri: fast tests: `go test ./...`\n",
        "go.mod": "module example.test/m\n\ngo 1.21\n",
        "lib/lib.go": "package lib\n\nfunc Own() int {\n\treturn 1\n}\n",
        "a/tool/main.go": "package main\n\nfunc main() {}\n",
        "b/tool/main.go": 'package main\n\nimport "fmt"\n\nfunc main() {\n\tfmt.Println("b")\n}\n',
    }
    for name, text in files.items():
        (repo / name).parent.mkdir(parents=True, exist_ok=True)
        (repo / name).write_text(text)
    commit_all(repo, "module")
    built = [tmp_path / "a-tool", tmp_path / "b-tool"]
    for program, package in zip(built, ("./a/tool", "./b/tool"), strict=True):
        subprocess.run(["go", "build", "-o", str(program), package], cwd=repo, check=True)

    code, out, _ = run_cli(codebase_health, [], cwd=repo)

    assert (code, json.loads(out or "{}").get("build_bytes")) == (0, sum(program.stat().st_size for program in built))


@pytest.mark.process("git ls-files and a real go over a repository holding a plain file named cmd")
def test_build_bytes_of_a_go_repository_with_a_plain_file_named_cmd_is_still_the_size_of_its_main_packages(
        tmp_path, run_cli, monkeypatch):
    codebase_health = importlib.import_module("veri.codebase_health")
    monkeypatch.delenv("GOFLAGS", raising=False)
    repo = new_repo(tmp_path / "repo")
    files = {
        "CLAUDE.md": "veri: fast tests: `go test ./...`\n",
        "go.mod": "module example.test/m\n\ngo 1.21\n",
        "cmd": "not a folder\n",
        "tools/gen/main.go": "package main\n\nfunc main() {}\n",
    }
    for name, text in files.items():
        (repo / name).parent.mkdir(parents=True, exist_ok=True)
        (repo / name).write_text(text)
    commit_all(repo, "module")
    built = tmp_path / "gen"
    subprocess.run(["go", "build", "-o", str(built), "./tools/gen"], cwd=repo, check=True)

    code, out, _ = run_cli(codebase_health, [], cwd=repo)

    assert (code, json.loads(out or "{}").get("build_bytes")) == (0, built.stat().st_size)


@pytest.mark.process("git ls-files and a real go building the programs of cmd/ beside a main package elsewhere")
def test_build_bytes_of_a_go_repository_with_a_cmd_folder_sums_the_programs_of_cmd_and_no_other_main_package(
        tmp_path, run_cli, monkeypatch):
    codebase_health = importlib.import_module("veri.codebase_health")
    monkeypatch.delenv("GOFLAGS", raising=False)
    repo = new_repo(tmp_path / "repo")
    files = {
        "CLAUDE.md": "veri: fast tests: `go test ./...`\n",
        "go.mod": "module example.test/m\n\ngo 1.21\n",
        "lib/lib.go": "package lib\n\nfunc Own() int {\n\treturn 1\n}\n",
        "cmd/one/main.go": "package main\n\nfunc main() {}\n",
        "cmd/two/main.go": 'package main\n\nimport "fmt"\n\nfunc main() {\n\tfmt.Println("two")\n}\n',
        "tools/gen/main.go": "package main\n\nfunc main() {}\n",
    }
    for name, text in files.items():
        (repo / name).parent.mkdir(parents=True, exist_ok=True)
        (repo / name).write_text(text)
    commit_all(repo, "module")
    built = [tmp_path / "one", tmp_path / "two"]
    for program, package in zip(built, ("./cmd/one", "./cmd/two"), strict=True):
        subprocess.run(["go", "build", "-o", str(program), package], cwd=repo, check=True)

    code, out, _ = run_cli(codebase_health, [], cwd=repo)

    assert (code, json.loads(out or "{}").get("build_bytes")) == (0, sum(program.stat().st_size for program in built))


@pytest.mark.process("git ls-files and a real go, behind a script noting where each program is built")
def test_the_folder_a_go_measurement_builds_into_is_outside_the_repository_and_gone_once_the_command_has_ended(
        tmp_path, run_cli, monkeypatch):
    codebase_health = importlib.import_module("veri.codebase_health")
    monkeypatch.delenv("GOFLAGS", raising=False)
    repo = new_repo(tmp_path / "repo")
    files = {
        "CLAUDE.md": "veri: fast tests: `go test ./...`\n",
        "go.mod": "module example.test/m\n\ngo 1.21\n",
        "cmd/one/main.go": "package main\n\nfunc main() {}\n",
    }
    for name, text in files.items():
        (repo / name).parent.mkdir(parents=True, exist_ok=True)
        (repo / name).write_text(text)
    commit_all(repo, "module")
    outputs = tmp_path / "outputs"
    (tmp_path / "bin").mkdir()
    write_stub(tmp_path / "bin" / "go",
               'previous=\n'
               'for argument in "$@"; do\n'
               f'  [ "$previous" = -o ] && printf \'%s\\n\' "$argument" >> \'{outputs}\'\n'
               '  previous=$argument\n'
               'done\n'
               f'exec \'{shutil.which("go")}\' "$@"\n')
    monkeypatch.setenv("PATH", f"{tmp_path / 'bin'}{os.pathsep}{os.environ['PATH']}")

    code, out, _ = run_cli(codebase_health, [], cwd=repo)

    noted = outputs.read_text().splitlines() if outputs.exists() else []
    folders = [(repo / output).parent.resolve() for output in noted]
    assert (code, json.loads(out or "{}").get("build_bytes", 0) > 0, len(folders),
            [folder.is_relative_to(repo.resolve()) or folder.exists() for folder in folders]) == (0, True, 1, [False])


@pytest.mark.process("git ls-files and a real go over a repository holding no main package")
def test_build_bytes_of_a_go_repository_with_no_main_package_is_left_out_and_named(
        tmp_path, run_cli, monkeypatch):
    codebase_health = importlib.import_module("veri.codebase_health")
    monkeypatch.delenv("GOFLAGS", raising=False)
    repo = new_repo(tmp_path / "repo")
    files = {
        "CLAUDE.md": "veri: fast tests: `go test ./...`\n",
        "go.mod": "module example.test/m\n\ngo 1.21\n",
        "lib/lib.go": "package lib\n\nfunc Own() int {\n\treturn 1\n}\n",
    }
    for name, text in files.items():
        (repo / name).parent.mkdir(parents=True, exist_ok=True)
        (repo / name).write_text(text)
    commit_all(repo, "module")

    code, out, err = run_cli(codebase_health, [], cwd=repo)

    named = [line for line in err.splitlines() if "build_bytes" in line]
    assert (code, json.loads(out or "{}").get("build_bytes", "left out"), len(named)) == (0, "left out", 1)
