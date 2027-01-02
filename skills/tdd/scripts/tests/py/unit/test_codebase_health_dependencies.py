"""In-process cases for the dependency figures of veri/codebase_health.py (#6605, PRD 066.1)."""
import importlib
import json
import os
import re

import pytest
from codebase_health_support import SHA, answer_git


@pytest.fixture
def codebase_health():
    return importlib.import_module("veri.codebase_health")


def test_dependencies_are_the_distinct_pins_of_the_tracked_requirements_txt_files_and_direct_ones_the_distinct_names_of_the_in_files(
        codebase_health, run_cli, fake_processes, tmp_path):
    files = {
        "app.py": "x\n",
        "requirements.in": "# named here\n\nalpha==1.0\nbeta>=2  # floor\n",
        "requirements-dev.in": "-r requirements.in\n-c requirements.txt\nalpha==1.0\ndelta\n",
        "requirements.txt": ("# the lock\n"
                             "-r requirements-dev.txt\n"
                             "alpha==1.0 \\\n"
                             "    --hash=sha256:aaaa \\\n"
                             "    --hash=sha256:bbbb\n"
                             "    # via -r requirements.in\n"
                             "beta==2.0 \\\n"
                             "    --hash=sha256:cccc\n"
                             "gamma==3.0  # via alpha\n"),
        "requirements-dev.txt": "-c requirements.txt\nalpha==1.0\ndelta==4.0\n",
    }
    untracked = {"requirements-local.in": "omega\n", "requirements-local.txt": "omega==9.0\n"}
    for name, text in {**files, **untracked}.items():
        (tmp_path / name).write_text(text)
    answer_git(fake_processes, files)

    code, out, _ = run_cli(codebase_health, [], cwd=tmp_path)

    printed = json.loads(out or "{}")
    assert (code, printed.get("dependencies"), printed.get("dependencies_direct")) == (0, 4, 3)


def test_dependencies_count_a_python_package_once_however_its_requirements_files_spell_its_name(
        codebase_health, run_cli, fake_processes, tmp_path):
    files = {
        "app.py": "x\n",
        "requirements.in": "Foo_bar\nother\n",
        "requirements-dev.in": "foo-bar\nfoo.bar\nFOO-_.Bar\n",
        "requirements.txt": "Foo_bar==1.0\nother==2.0\n",
        "requirements-dev.txt": "foo-bar==1.0\nfoo.bar==1.0\nFOO-_.Bar==1.0\n",
    }
    for name, text in files.items():
        (tmp_path / name).write_text(text)
    answer_git(fake_processes, files)

    code, out, _ = run_cli(codebase_health, [], cwd=tmp_path)

    printed = json.loads(out or "{}")
    assert (code, printed.get("dependencies"), printed.get("dependencies_direct")) == (0, 2, 2)


@pytest.mark.parametrize("line,expected",
                         [("foo[bar]==1\n", 1), ("foo>=1\n", 0), ('foo; python_version == "3.12"\n', 0),
                          ("foo  # ==1\n", 0)],
                         ids=["extras", "no-pin", "marker-only", "comment-only"])
def test_dependencies_count_a_python_requirements_line_only_when_it_pins_its_package(
        codebase_health, run_cli, fake_processes, tmp_path, line, expected):
    (tmp_path / "app.py").write_text("x\n")
    (tmp_path / "requirements.txt").write_text(line)
    answer_git(fake_processes, ["app.py", "requirements.txt"])

    code, out, _ = run_cli(codebase_health, [], cwd=tmp_path)

    assert (code, json.loads(out or "{}").get("dependencies")) == (0, expected)


def test_requirements_files_in_subfolders_are_matched_by_base_name_and_counted(
        codebase_health, run_cli, fake_processes, tmp_path):
    files = {
        "app.py": "x\n",
        "services/api/requirements.txt": "alpha==1.0\nbeta==2.0\n",
        "services/api/requirements-dev.in": "alpha\n",
        "requirements/base.txt": "omega==1.0\n",
        "requirements/base.in": "omega\n",
    }
    for name, text in files.items():
        (tmp_path / name).parent.mkdir(parents=True, exist_ok=True)
        (tmp_path / name).write_text(text)
    answer_git(fake_processes, files)

    code, out, _ = run_cli(codebase_health, [], cwd=tmp_path)

    printed = json.loads(out or "{}")
    assert (code, printed.get("dependencies"), printed.get("dependencies_direct")) == (0, 2, 1)


def test_dependencies_direct_counts_each_python_requirement_given_only_as_a_url_as_a_dependency_of_its_own(
        codebase_health, run_cli, fake_processes, tmp_path):
    (tmp_path / "app.py").write_text("x\n")
    (tmp_path / "requirements.in").write_text("git+https://example.test/a.git\ngit+https://example.test/b.git\n")
    answer_git(fake_processes, ["app.py", "requirements.in"])

    code, out, _ = run_cli(codebase_health, [], cwd=tmp_path)

    assert (code, json.loads(out or "{}").get("dependencies_direct")) == (0, 2)


def test_dependencies_direct_counts_two_python_urls_that_differ_only_in_an_underscore_and_a_hyphen_as_two(
        codebase_health, run_cli, fake_processes, tmp_path):
    (tmp_path / "app.py").write_text("x\n")
    (tmp_path / "requirements.in").write_text("git+https://example.test/a_b.git\ngit+https://example.test/a-b.git\n")
    answer_git(fake_processes, ["app.py", "requirements.in"])

    code, out, _ = run_cli(codebase_health, [], cwd=tmp_path)

    assert (code, json.loads(out or "{}").get("dependencies_direct")) == (0, 2)


@pytest.mark.parametrize("present,missing_key,present_key",
                         [("requirements.in", "dependencies", "dependencies_direct"),
                          ("requirements.txt", "dependencies_direct", "dependencies")],
                         ids=["no-txt", "no-in"])
def test_a_python_repository_with_no_tracked_requirements_file_of_one_kind_leaves_its_dependency_count_out_and_names_it(
        codebase_health, run_cli, fake_processes, tmp_path, present, missing_key, present_key):
    files = {"app.py": "x\n", present: "alpha==1.0\n"}
    for name, text in files.items():
        (tmp_path / name).write_text(text)
    answer_git(fake_processes, files)

    code, out, err = run_cli(codebase_health, [], cwd=tmp_path)

    printed = json.loads(out or "{}")
    named = [line for line in err.splitlines() if re.search(rf"\b{missing_key}\b", line)]
    assert (code, missing_key in printed, printed.get(present_key), len(named)) == (0, False, 1, 1)


@pytest.mark.parametrize("present,missing_key,reason",
                         [("requirements.in", "dependencies", "no tracked requirements*.txt file"),
                          ("requirements.txt", "dependencies_direct", "no tracked requirements*.in file")],
                         ids=["no-txt", "no-in"])
def test_the_stderr_line_for_a_dependency_figure_with_no_tracked_file_to_read_gives_the_reason_no_tracked_requirements_file(
        codebase_health, run_cli, fake_processes, tmp_path, present, missing_key, reason):
    files = {"app.py": "x\n", present: "alpha==1.0\n"}
    for name, text in files.items():
        (tmp_path / name).write_text(text)
    answer_git(fake_processes, files)

    code, _, err = run_cli(codebase_health, [], cwd=tmp_path)

    reasons = [line.partition(f"{missing_key} left out: ")[2] for line in err.splitlines()
               if f"{missing_key} left out: " in line]
    assert (code, reasons) == (0, [reason])


@pytest.mark.parametrize("gone,missing_key,present,present_key",
                         [("requirements.txt", "dependencies", "requirements.in", "dependencies_direct"),
                          ("requirements.in", "dependencies_direct", "requirements.txt", "dependencies")],
                         ids=["txt", "in"])
def test_a_tracked_requirements_file_missing_from_the_working_tree_leaves_its_dependency_count_out_and_names_it(
        codebase_health, run_cli, fake_processes, tmp_path, gone, missing_key, present, present_key):
    files = {"app.py": "def main():\n    return 0\n", present: "alpha==1.0\n"}
    for name, text in files.items():
        (tmp_path / name).write_text(text)
    answer_git(fake_processes, [*files, gone])
    others = {"commit": SHA, "code_files": 1, "code_lines": 2, "test_files": 0, "test_lines": 0,
              "code_files_over": 0, "test_files_over": 0, "functions": 1, present_key: 1}

    code, out, err = run_cli(codebase_health, [], cwd=tmp_path)

    printed = json.loads(out or "{}")
    named = [line for line in err.splitlines() if re.search(rf"\b{missing_key}\b", line)]
    assert (code, {key: printed.get(key) for key in others}, missing_key in printed, len(named)) == (0, others, False, 1)
    assert "missing" in named[0]


@pytest.mark.parametrize("undecodable,missing_key,present,present_key",
                         [("requirements.txt", "dependencies", "requirements.in", "dependencies_direct"),
                          ("requirements.in", "dependencies_direct", "requirements.txt", "dependencies")],
                         ids=["txt", "in"])
def test_a_tracked_requirements_file_that_is_not_utf_8_leaves_its_dependency_count_out_and_names_it(
        codebase_health, run_cli, fake_processes, tmp_path, undecodable, missing_key, present, present_key):
    files = {"app.py": "def main():\n    return 0\n", present: "alpha==1.0\n"}
    for name, text in files.items():
        (tmp_path / name).write_text(text)
    (tmp_path / undecodable).write_bytes("alpha==1.0\n".encode("utf-16"))
    answer_git(fake_processes, [*files, undecodable])
    others = {"commit": SHA, "code_files": 1, "code_lines": 2, "test_files": 0, "test_lines": 0,
              "code_files_over": 0, "test_files_over": 0, "functions": 1, present_key: 1}

    code, out, err = run_cli(codebase_health, [], cwd=tmp_path)

    printed = json.loads(out or "{}")
    named = [line for line in err.splitlines() if re.search(rf"\b{missing_key}\b", line)]
    assert (code, {key: printed.get(key) for key in others}, missing_key in printed, len(named)) == (0, others, False, 1)
    assert re.search(r"utf-?8|decode", named[0], re.IGNORECASE)


def test_a_utf_16_requirements_file_is_left_out_where_the_locale_encoding_is_latin_1(
        codebase_health, run_cli, fake_processes, monkeypatch, tmp_path):
    def open_under_latin_1(file, mode="r", *args, **kwargs):
        if "b" not in mode and not args[1:] and kwargs.get("encoding") in (None, "locale"):
            kwargs["encoding"] = "latin-1"
        return open(file, mode, *args, **kwargs)

    (tmp_path / "app.py").write_text("def main():\n    return 0\n")
    (tmp_path / "requirements.in").write_bytes("alpha==1.0\n".encode("utf-16"))
    answer_git(fake_processes, ["app.py", "requirements.in"])
    monkeypatch.setattr(codebase_health, "open", open_under_latin_1, raising=False)

    code, out, err = run_cli(codebase_health, [], cwd=tmp_path)

    named = [line for line in err.splitlines() if re.search(r"\bdependencies_direct\b", line)]
    assert (code, "dependencies_direct" in json.loads(out or "{}"), len(named)) == (0, False, 1)


def test_dependencies_of_a_go_repository_are_the_modules_its_root_go_mod_requires_and_direct_ones_those_not_indirect(
        codebase_health, run_cli, fake_processes, tmp_path):
    files = {
        "go.mod": ("module example.test/m\n\n"
                   "go 1.22\n\n"
                   "require example.test/single v1.0.0\n"
                   "require example.test/single-indirect v1.0.0 // indirect\n\n"
                   "require (\n"
                   "\texample.test/block v1.2.0\n"
                   "\texample.test/block-indirect v0.3.0 // indirect\n"
                   "\texample.test/other-indirect v0.4.0 // indirect\n"
                   ")\n\n"
                   "exclude example.test/excluded v1.0.0\n\n"
                   "replace (\n"
                   "\texample.test/block => ../block\n"
                   ")\n"),
        "main.go": "package main\nfunc main() {}\n",
        "tools/go.mod": "module example.test/tools\n\nrequire example.test/nested v1.0.0\n",
    }
    for name, text in files.items():
        (tmp_path / name).parent.mkdir(exist_ok=True)
        (tmp_path / name).write_text(text)
    answer_git(fake_processes, files)

    code, out, _ = run_cli(codebase_health, [], cwd=tmp_path)

    printed = json.loads(out or "{}")
    assert (code, printed.get("dependencies"), printed.get("dependencies_direct")) == (0, 5, 2)


def test_dependencies_of_a_go_require_block_are_its_modules_whatever_the_comment_lines_above_them_hold(
        codebase_health, run_cli, fake_processes, tmp_path):
    files = {
        "go.mod": ("module example.test/m\n\n"
                   "require (\n"
                   "\t// pinned (see notes)\n"
                   "\t// stay on v1.2.0\n"
                   "\texample.test/block v1.2.0\n"
                   "\texample.test/block-indirect v0.3.0 // indirect\n"
                   ")\n"),
        "main.go": "package main\nfunc main() {}\n",
    }
    for name, text in files.items():
        (tmp_path / name).write_text(text)
    answer_git(fake_processes, files)

    code, out, _ = run_cli(codebase_health, [], cwd=tmp_path)

    printed = json.loads(out or "{}")
    assert (code, printed.get("dependencies"), printed.get("dependencies_direct")) == (0, 2, 1)


def test_dependencies_of_a_go_require_block_go_on_past_a_closing_parenthesis_in_the_comment_at_the_end_of_a_module_line(
        codebase_health, run_cli, fake_processes, tmp_path):
    files = {
        "go.mod": ("module example.test/m\n\n"
                   "require (\n"
                   "\texample.test/a v1.0.0 // indirect (see notes)\n"
                   "\texample.test/b v1.0.0\n"
                   "\texample.test/c v1.0.0 // indirect\n"
                   ")\n"),
        "main.go": "package main\nfunc main() {}\n",
    }
    for name, text in files.items():
        (tmp_path / name).write_text(text)
    answer_git(fake_processes, files)

    code, out, _ = run_cli(codebase_health, [], cwd=tmp_path)

    printed = json.loads(out or "{}")
    assert (code, printed.get("dependencies"), printed.get("dependencies_direct")) == (0, 3, 1)


def test_dependencies_direct_of_a_go_repository_counts_a_module_whose_line_ends_in_a_comment_other_than_indirect(
        codebase_health, run_cli, fake_processes, tmp_path):
    files = {
        "go.mod": ("module example.test/m\n\n"
                   "require (\n"
                   "\texample.test/a v1.0.0 // pinned for the build\n"
                   "\texample.test/b v1.0.0 // indirect\n"
                   ")\n"),
        "main.go": "package main\nfunc main() {}\n",
    }
    for name, text in files.items():
        (tmp_path / name).write_text(text)
    answer_git(fake_processes, files)

    code, out, _ = run_cli(codebase_health, [], cwd=tmp_path)

    assert (code, json.loads(out or "{}").get("dependencies_direct")) == (0, 1)


def test_a_go_require_block_with_no_closing_parenthesis_leaves_both_dependency_counts_out_and_names_each_in_one_stderr_line(
        codebase_health, run_cli, fake_processes, monkeypatch, tmp_path):
    monkeypatch.setattr(os, "sched_getaffinity", lambda pid: {0, 1}, raising=False)
    files = {
        "go.mod": ("module example.test/m\n\n"
                   "require (\n"
                   "\texample.test/a v1.0.0 // indirect\n"
                   "\texample.test/b v1.0.0 // indirect\n"
                   "\texample.test/c v1.0.0 // indirect\n"
                   "\texample.test/d v1.0.0 // indirect\n"
                   "\texample.test/e v1.0.0 // indirect\n"),
        "main.go": "package main\nfunc main() {}\n",
        "main_test.go": "package main\nfunc TestOne(t *testing.T) {}\n",
    }
    for name, text in files.items():
        (tmp_path / name).write_text(text)
    answer_git(fake_processes, files)
    others = {"commit": SHA, "cores": 2, "total_tests": 1, "code_files": 1, "code_lines": 2, "test_files": 1,
              "test_lines": 2, "code_files_over": 0, "test_files_over": 0, "functions": 1}

    code, out, err = run_cli(codebase_health, [], cwd=tmp_path)

    named = {key: [line for line in err.splitlines() if re.search(rf"\b{key}\b", line)]
             for key in ("dependencies", "dependencies_direct")}
    assert (code, json.loads(out or "{}"), {key: len(lines) for key, lines in named.items()}) == (
        0, others, {"dependencies": 1, "dependencies_direct": 1})
    assert all(re.search(r"go\.mod|require", lines[0]) for lines in named.values())


def test_a_go_require_block_left_open_after_a_closed_one_leaves_both_dependency_counts_out_of_the_object(
        codebase_health, run_cli, fake_processes, tmp_path):
    files = {
        "go.mod": ("module example.test/m\n\n"
                   "require (\n"
                   "\texample.test/a v1.0.0\n"
                   ")\n\n"
                   "require (\n"
                   "\texample.test/b v1.0.0 // indirect\n"),
        "main.go": "package main\nfunc main() {}\n",
    }
    for name, text in files.items():
        (tmp_path / name).write_text(text)
    answer_git(fake_processes, files)

    code, out, _ = run_cli(codebase_health, [], cwd=tmp_path)

    assert (code, {"dependencies", "dependencies_direct"} & json.loads(out or "{}").keys()) == (0, set())


def test_the_stderr_line_for_each_dependency_figure_of_a_require_block_left_open_gives_the_reason_it_is_never_closed(
        codebase_health, run_cli, fake_processes, tmp_path):
    files = {"go.mod": "module example.test/m\n\nrequire (\n\texample.test/a v1.0.0\n",
             "main.go": "package main\nfunc main() {}\n"}
    for name, text in files.items():
        (tmp_path / name).write_text(text)
    answer_git(fake_processes, files)

    code, _, err = run_cli(codebase_health, [], cwd=tmp_path)

    reasons = {key: [line.partition(f"{key} left out: ")[2] for line in err.splitlines()
                     if f"{key} left out: " in line] for key in ("dependencies", "dependencies_direct")}
    assert (code, reasons) == (0, dict.fromkeys(reasons, ["a require block in go.mod is never closed"]))


@pytest.mark.parametrize("gone,missing_key,present",
                         [("requirements.txt", "dependencies", "requirements.in"),
                          ("requirements.in", "dependencies_direct", "requirements.txt")],
                         ids=["txt", "in"])
def test_a_tracked_requirements_file_whose_parent_folder_is_now_a_file_leaves_its_dependency_count_out_and_names_it(
        codebase_health, run_cli, fake_processes, tmp_path, gone, missing_key, present):
    (tmp_path / "app.py").write_text("def main():\n    return 0\n")
    (tmp_path / present).write_text("alpha==1.0\n")
    (tmp_path / "reqs").mkdir()
    (tmp_path / "reqs" / gone).write_text("alpha==1.0\n")
    answer_git(fake_processes, ["app.py", present, f"reqs/{gone}"])
    _, complete, _ = run_cli(codebase_health, [], cwd=tmp_path)
    others = json.loads(complete)
    del others[missing_key]
    (tmp_path / "reqs" / gone).unlink()
    (tmp_path / "reqs").rmdir()
    (tmp_path / "reqs").write_text("now a file\n")

    code, out, err = run_cli(codebase_health, [], cwd=tmp_path)

    named = [line for line in err.splitlines() if re.search(rf"\b{missing_key}\b", line)]
    assert (code, json.loads(out or "{}"), len(named)) == (0, others, 1)
    assert re.search(rf"reqs/{re.escape(gone)}|not a directory", named[0], re.IGNORECASE)
