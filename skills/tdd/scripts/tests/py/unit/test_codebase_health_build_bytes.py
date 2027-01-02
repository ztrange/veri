"""In-process cases for the build_bytes figure of veri/codebase_health.py (#6605, PRD 066.1)."""
import importlib
import json
import re

import pytest
from codebase_health_support import SHA, answer_git


@pytest.fixture
def codebase_health():
    return importlib.import_module("veri.codebase_health")


@pytest.mark.parametrize("claude_md", [{"CLAUDE.md": "# notes\n"}, {}], ids=["no-shipped-folder-line", "no-claude-md"])
def test_a_python_repository_that_names_no_shipped_folder_leaves_build_bytes_out_and_names_it_in_one_stderr_line(
        codebase_health, run_cli, fake_processes, tmp_path, claude_md):
    files = {"app.py": "def main():\n    return 0\n", **claude_md}
    for name, text in files.items():
        (tmp_path / name).write_text(text)
    answer_git(fake_processes, files)

    code, out, err = run_cli(codebase_health, [], cwd=tmp_path)

    printed = json.loads(out or "{}")
    named = [line for line in err.splitlines() if re.search(r"\bbuild_bytes\b", line)]
    assert (code, printed.get("commit"), "build_bytes" in printed, len(named)) == (0, SHA, False, 1)


@pytest.mark.parametrize("claude_md",[{"CLAUDE.md": "# notes\n"}, {}], ids=["no-shipped-folder-line", "no-claude-md"])
def test_the_stderr_line_for_build_bytes_of_a_python_repository_with_no_shipped_folder_gives_the_reason_it_names_none(
        codebase_health, run_cli, fake_processes, tmp_path, claude_md):
    files = {"app.py": "x\n", **claude_md}
    for name, text in files.items():
        (tmp_path / name).write_text(text)
    answer_git(fake_processes, files)

    _, _, err = run_cli(codebase_health, [], cwd=tmp_path)

    reasons = [line.partition("build_bytes left out: ")[2] for line in err.splitlines()
               if re.search(r"\bbuild_bytes\b", line)]
    assert reasons == ["CLAUDE.md names no shipped folder"]


@pytest.mark.parametrize("written", ["pack/kit", "`pack/kit`"], ids=["bare", "backticks"])
def test_build_bytes_of_a_python_repository_is_the_bytes_of_the_tracked_files_under_its_shipped_folder(
        codebase_health, run_cli, fake_processes, tmp_path, written):
    tracked = {"CLAUDE.md": f"# notes\n\nveri: shipped folder: {written}\n",
               "app.py": "def main():\n    return 0\n",
               "pack/kit/run.py": "x\n" * 5,
               "pack/kit/docs/guide.md": "é" * 50,
               "pack/kit-old/run.py": "y" * 1000,
               "pack/notes.md": "z" * 2000}
    untracked = {"pack/kit/scratch.txt": "u" * 4000}
    for name, text in {**tracked, **untracked}.items():
        (tmp_path / name).parent.mkdir(parents=True, exist_ok=True)
        (tmp_path / name).write_bytes(text.encode())
    answer_git(fake_processes, tracked)

    code, out, _ = run_cli(codebase_health, [], cwd=tmp_path)

    assert (code, json.loads(out or "{}").get("build_bytes")) == (0, 110)


def test_build_bytes_of_a_python_repository_is_the_same_when_its_shipped_folder_is_written_with_a_trailing_slash(
        codebase_health, run_cli, fake_processes, tmp_path):
    tracked = {"CLAUDE.md": "", "app.py": "x\n", "skills/run.py": "y\n" * 5, "skills/docs/guide.md": "z" * 60,
               "skills-old/run.py": "w" * 1000}
    for name, text in tracked.items():
        (tmp_path / name).parent.mkdir(parents=True, exist_ok=True)
        (tmp_path / name).write_text(text)
    answer_git(fake_processes, tracked)

    measured = {}
    for written in ("skills", "skills/"):
        (tmp_path / "CLAUDE.md").write_text(f"veri: shipped folder: {written}\n")
        code, out, _ = run_cli(codebase_health, [], cwd=tmp_path)
        measured[written] = (code, json.loads(out or "{}").get("build_bytes"))

    assert measured == {"skills": (0, 70), "skills/": (0, 70)}


def test_build_bytes_of_a_python_repository_is_the_same_when_its_shipped_folder_is_written_with_a_leading_dot_slash(
        codebase_health, run_cli, fake_processes, tmp_path):
    tracked = {"CLAUDE.md": "", "app.py": "x\n", "skills/run.py": "y\n" * 5, "skills/docs/guide.md": "z" * 60,
               "skills-old/run.py": "w" * 1000}
    for name, text in tracked.items():
        (tmp_path / name).parent.mkdir(parents=True, exist_ok=True)
        (tmp_path / name).write_text(text)
    answer_git(fake_processes, tracked)

    measured = {}
    for written in ("skills", "./skills"):
        (tmp_path / "CLAUDE.md").write_text(f"veri: shipped folder: {written}\n")
        code, out, _ = run_cli(codebase_health, [], cwd=tmp_path)
        measured[written] = (code, json.loads(out or "{}").get("build_bytes"))

    assert measured == {"skills": (0, 70), "./skills": (0, 70)}


def test_a_shipped_folder_that_holds_no_tracked_file_leaves_build_bytes_out_and_names_it_in_one_stderr_line(
        codebase_health, run_cli, fake_processes, tmp_path):
    (tmp_path / "CLAUDE.md").write_text("veri: shipped folder: skills\n")
    (tmp_path / "app.py").write_text("x\n")
    (tmp_path / "skills").mkdir()
    (tmp_path / "skills" / "run.py").write_text("y\n")
    answer_git(fake_processes, ["CLAUDE.md", "app.py", "skills/run.py"])
    _, complete, _ = run_cli(codebase_health, [], cwd=tmp_path)
    others = json.loads(complete)
    del others["build_bytes"]
    (tmp_path / "CLAUDE.md").write_text("veri: shipped folder: no-such-folder\n")

    code, out, err = run_cli(codebase_health, [], cwd=tmp_path)

    named = [line for line in err.splitlines() if re.search(r"\bbuild_bytes\b", line)]
    assert (code, json.loads(out or "{}"), len(named)) == (0, others, 1)


def test_the_stderr_line_for_build_bytes_of_a_shipped_folder_with_no_tracked_file_gives_the_reason_it_holds_none(
        codebase_health, run_cli, fake_processes, tmp_path):
    (tmp_path / "CLAUDE.md").write_text("veri: shipped folder: no-such-folder\n")
    (tmp_path / "app.py").write_text("x\n")
    answer_git(fake_processes, ["CLAUDE.md", "app.py"])

    _, _, err = run_cli(codebase_health, [], cwd=tmp_path)

    reasons = [line.partition("build_bytes left out: ")[2] for line in err.splitlines()
               if re.search(r"\bbuild_bytes\b", line)]
    assert reasons == ["the shipped folder no-such-folder/ holds no tracked file"]


def test_the_stderr_line_for_build_bytes_of_a_go_repository_with_no_go_executable_gives_the_reason_no_go_executable(
        codebase_health, run_cli, fake_processes, tmp_path):
    files = {"go.mod": "module example.test/m\n", "main.go": "package main\nfunc main() {}\n"}
    for name, text in files.items():
        (tmp_path / name).write_text(text)
    fake_processes.answers({"git rev-parse HEAD": (0, SHA + "\n", ""),
                            "git ls-files": (0, "".join(name + "\0" for name in files), ""),
                            "go ": FileNotFoundError(2, "No such file or directory", "go")},
                           default=(1, "", ""))

    code, out, err = run_cli(codebase_health, [], cwd=tmp_path)

    named = [line for line in err.splitlines() if re.search(r"\bbuild_bytes\b", line)]
    assert (code, [line.endswith(": no go executable") for line in named]) == (0, [True])


def test_a_tracked_dangling_symlink_under_the_shipped_folder_does_not_abort_the_measurement(
        codebase_health, run_cli, fake_processes, tmp_path):
    (tmp_path / "CLAUDE.md").write_text("veri: shipped folder: skills\n")
    (tmp_path / "app.py").write_text("x\n")
    (tmp_path / "skills").mkdir()
    (tmp_path / "skills" / "gone").symlink_to("nowhere")
    answer_git(fake_processes, ["CLAUDE.md", "app.py", "skills/gone"])

    code, out, _ = run_cli(codebase_health, [], cwd=tmp_path)

    assert (code, json.loads(out or "{}").get("commit")) == (0, SHA)


def test_build_bytes_of_a_python_repository_adds_nothing_for_a_folder_whose_path_only_contains_the_shipped_name(
        codebase_health, run_cli, fake_processes, tmp_path):
    tracked = {"CLAUDE.md": "veri: shipped folder: skills\n", "app.py": "x\n", "skills/run.py": "y\n" * 5,
               "other/skills/run.py": "w" * 1000}
    for name, text in tracked.items():
        (tmp_path / name).parent.mkdir(parents=True, exist_ok=True)
        (tmp_path / name).write_text(text)
    answer_git(fake_processes, tracked)

    code, out, _ = run_cli(codebase_health, [], cwd=tmp_path)

    assert (code, json.loads(out or "{}").get("build_bytes")) == (0, 10)


def test_build_bytes_of_a_python_repository_counts_a_tracked_symlink_as_the_links_own_size_not_its_targets(
        codebase_health, run_cli, fake_processes, tmp_path):
    (tmp_path / "CLAUDE.md").write_text("veri: shipped folder: skills\n")
    (tmp_path / "app.py").write_text("x\n")
    (tmp_path / "outside").mkdir()
    (tmp_path / "outside" / "big.bin").write_text("b" * 5000)
    (tmp_path / "skills").mkdir()
    (tmp_path / "skills" / "run.py").write_text("y\n" * 5)
    (tmp_path / "skills" / "big").symlink_to("../outside/big.bin")
    (tmp_path / "skills" / "gone").symlink_to("nowhere")
    answer_git(fake_processes, ["CLAUDE.md", "app.py", "outside/big.bin",
                                "skills/run.py", "skills/big", "skills/gone"])

    code, out, _ = run_cli(codebase_health, [], cwd=tmp_path)

    link_sizes = len("../outside/big.bin") + len("nowhere")
    assert (code, json.loads(out or "{}").get("build_bytes")) == (0, 10 + link_sizes)


def test_a_tracked_file_under_the_shipped_folder_missing_from_the_working_tree_leaves_build_bytes_out_and_names_it(
        codebase_health, run_cli, fake_processes, tmp_path):
    (tmp_path / "CLAUDE.md").write_text("veri: shipped folder: skills\n")
    (tmp_path / "app.py").write_text("x\n")
    (tmp_path / "skills").mkdir()
    (tmp_path / "skills" / "run.py").write_text("y\n" * 5)
    (tmp_path / "skills" / "gone.md").write_text("z" * 60)
    answer_git(fake_processes, ["CLAUDE.md", "app.py", "skills/run.py", "skills/gone.md"])
    _, complete, _ = run_cli(codebase_health, [], cwd=tmp_path)
    others = json.loads(complete)
    del others["build_bytes"]
    (tmp_path / "skills" / "gone.md").unlink()

    code, out, err = run_cli(codebase_health, [], cwd=tmp_path)

    named = [line for line in err.splitlines() if re.search(r"\bbuild_bytes\b", line)]
    assert (code, json.loads(out or "{}"), len(named)) == (0, others, 1)
    assert re.search(r"gone\.md|missing", named[0])


def test_a_tracked_file_under_the_shipped_folder_whose_parent_folder_is_now_a_file_leaves_build_bytes_out_and_names_it(
        codebase_health, run_cli, fake_processes, tmp_path):
    (tmp_path / "CLAUDE.md").write_text("veri: shipped folder: skills\n")
    (tmp_path / "app.py").write_text("x\n")
    (tmp_path / "skills" / "sub").mkdir(parents=True)
    (tmp_path / "skills" / "sub" / "gone.md").write_text("z" * 60)
    answer_git(fake_processes, ["CLAUDE.md", "app.py", "skills/sub/gone.md"])
    _, complete, _ = run_cli(codebase_health, [], cwd=tmp_path)
    others = json.loads(complete)
    del others["build_bytes"]
    (tmp_path / "skills" / "sub" / "gone.md").unlink()
    (tmp_path / "skills" / "sub").rmdir()
    (tmp_path / "skills" / "sub").write_text("now a file\n")

    code, out, err = run_cli(codebase_health, [], cwd=tmp_path)

    named = [line for line in err.splitlines() if re.search(r"\bbuild_bytes\b", line)]
    assert (code, json.loads(out or "{}"), len(named)) == (0, others, 1)
    assert re.search(r"gone\.md|not a directory", named[0], re.IGNORECASE)


def test_a_failing_go_list_leaves_build_bytes_out_and_names_it_with_that_failure_not_a_missing_main_package(
        codebase_health, run_cli, fake_processes, monkeypatch, tmp_path):
    monkeypatch.setattr(codebase_health, "clock", lambda: 100.0)
    files = {"go.mod": "module example.test/m\n", "main.go": "package main\nfunc main() {}\n",
             "CLAUDE.md": "veri: fast tests: `./check.sh`\n"}
    for name, text in files.items():
        (tmp_path / name).write_text(text)
    fast_in_a_shell = " ".join(str(byte) for byte in b"./check.sh")
    fake_processes.answers({"git rev-parse HEAD": (0, SHA + "\n", ""),
                            "git ls-files": (0, "".join(name + "\0" for name in files), ""),
                            fast_in_a_shell: (0, "", ""),
                            "go list": (7, "", "go: errors parsing go.mod\n")},
                           default=(1, "", ""))

    code, out, err = run_cli(codebase_health, [], cwd=tmp_path)

    reasons = [line for line in err.splitlines() if re.search(r"\bbuild_bytes\b", line)]
    named = [(bool(re.search(r"\bgo list\b.*\b7\b", line)), "no main package" in line) for line in reasons]
    assert (code, "build_bytes" in json.loads(out or "{}"), named) == (0, False, [(True, False)])


def test_a_failing_go_build_leaves_build_bytes_out_and_names_it_with_that_failure(
        codebase_health, run_cli, fake_processes, monkeypatch, tmp_path):
    monkeypatch.setattr(codebase_health, "clock", lambda: 100.0)
    files = {"go.mod": "module example.test/m\n", "main.go": "package main\nfunc main() {}\n",
             "CLAUDE.md": "veri: fast tests: `./check.sh`\n"}
    for name, text in files.items():
        (tmp_path / name).write_text(text)
    fast_in_a_shell = " ".join(str(byte) for byte in b"./check.sh")
    fake_processes.answers({"git rev-parse HEAD": (0, SHA + "\n", ""),
                            "git ls-files": (0, "".join(name + "\0" for name in files), ""),
                            fast_in_a_shell: (0, "", ""),
                            "go list": (0, "example.test/m\n", ""),
                            "go build": (7, "", "main.go:2: undefined: x\n")},
                           default=(1, "", ""))

    code, out, err = run_cli(codebase_health, [], cwd=tmp_path)

    reasons = [line for line in err.splitlines() if re.search(r"\bbuild_bytes\b", line)]
    named = [bool(re.search(r"\bgo build\b.*\b7\b", line)) for line in reasons]
    assert (code, "build_bytes" in json.loads(out or "{}"), named) == (0, False, [True])


@pytest.mark.parametrize("go_answers, failed", [
    ({"go list": (7, "", "go: errors parsing go.mod\n")}, "list"),
    ({"go list": (0, "example.test/m\n", ""), "go build": (7, "", "main.go:2: undefined: x\n")}, "build"),
], ids=["list", "build"])
def test_the_stderr_line_for_build_bytes_of_a_failed_go_command_gives_the_reason_the_command_exited_n(
        codebase_health, run_cli, fake_processes, tmp_path, go_answers, failed):
    files = {"go.mod": "module example.test/m\n", "main.go": "package main\nfunc main() {}\n"}
    for name, text in files.items():
        (tmp_path / name).write_text(text)
    fake_processes.answers({"git rev-parse HEAD": (0, SHA + "\n", ""),
                            "git ls-files": (0, "".join(name + "\0" for name in files), ""),
                            **go_answers},
                           default=(1, "", ""))

    _, _, err = run_cli(codebase_health, [], cwd=tmp_path)

    reasons = [line.partition("build_bytes left out: ")[2] for line in err.splitlines()
               if re.search(r"\bbuild_bytes\b", line)]
    assert reasons == [f"go {failed} exited 7"]


def test_the_stderr_line_for_build_bytes_of_a_go_repository_with_no_program_gives_the_reason_no_main_package(
        codebase_health, run_cli, fake_processes, tmp_path):
    files = {"go.mod": "module example.test/m\n", "lib.go": "package lib\nfunc Own() {}\n"}
    for name, text in files.items():
        (tmp_path / name).write_text(text)
    fake_processes.answers({"git rev-parse HEAD": (0, SHA + "\n", ""),
                            "git ls-files": (0, "".join(name + "\0" for name in files), ""),
                            "go list": (0, "", "")},
                           default=(1, "", ""))

    _, _, err = run_cli(codebase_health, [], cwd=tmp_path)

    reasons = [line.partition("build_bytes left out: ")[2] for line in err.splitlines()
               if re.search(r"\bbuild_bytes\b", line)]
    assert reasons == ["no main package"]
