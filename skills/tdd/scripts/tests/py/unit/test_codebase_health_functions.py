"""In-process cases for the functions figure of veri/codebase_health.py (#6605, PRD 066.1)."""
import importlib
import json
import os
import re

import pytest
from codebase_health_support import answer_git


@pytest.fixture
def codebase_health():
    return importlib.import_module("veri.codebase_health")


def test_functions_counts_every_def_and_async_def_of_the_python_code_files_and_none_in_tests_strings_or_comments(
        codebase_health, run_cli, fake_processes, tmp_path):
    files = {
        "app.py": ('"""\ndef in_a_docstring():\n"""\n'
                   "# def in_a_comment():\n"
                   "TEMPLATE = '''\ndef in_a_string():\n    pass\n'''\n"
                   "def plain():\n"
                   "    def nested():\n        pass\n"
                   "async def waits():\n    pass\n"
                   "class Box:\n"
                   "    def method(self):\n        pass\n"
                   "    async def async_method(self):\n        pass\n"),
        "test_app.py": "def test_plain():\n    pass\n",
        "tests/helper.py": "def helper():\n    pass\n",
    }
    for name, text in files.items():
        (tmp_path / name).parent.mkdir(exist_ok=True)
        (tmp_path / name).write_text(text)
    answer_git(fake_processes, files)

    code, out, _ = run_cli(codebase_health, [], cwd=tmp_path)

    assert (code, json.loads(out or "{}").get("functions")) == (0, 5)


def test_a_python_code_file_that_does_not_parse_leaves_functions_out_and_names_it_with_its_reason_in_one_stderr_line(
        codebase_health, run_cli, fake_processes, monkeypatch, tmp_path):
    sha = "0123456789abcdef0123456789abcdef01234567"
    monkeypatch.setattr(os, "sched_getaffinity", lambda pid: {0, 1}, raising=False)
    files = {"app.py": "def main():\n    return 0\n", "broken.py": "def broken(:\n",
             "test_app.py": "def test_main():\n    pass\n"}
    for name, text in files.items():
        (tmp_path / name).write_text(text)
    answer_git(fake_processes, files, sha)
    others = {"commit": sha, "cores": 2, "code_files": 2, "code_lines": 3, "test_files": 1, "test_lines": 2,
              "code_files_over": 0, "test_files_over": 0}

    code, out, err = run_cli(codebase_health, [], cwd=tmp_path)

    printed = json.loads(out or "{}")
    named = [line for line in err.splitlines() if re.search(r"\bfunctions\b", line)]
    assert (code, {key: printed.get(key) for key in others}, "functions" in printed, len(named)) == (0, others, False, 1)
    assert re.search("pars|syntax", named[0], re.IGNORECASE)


def test_the_stderr_line_for_functions_and_functions_tested_of_a_code_file_with_a_syntax_error_says_it_does_not_parse(
        codebase_health, run_cli, fake_processes, tmp_path):
    (tmp_path / "broken.py").write_text("def broken(:\n")
    answer_git(fake_processes, ["broken.py"])

    code, _, err = run_cli(codebase_health, [], cwd=tmp_path)

    reasons = {key: [line.partition(f"{key} left out: ")[2] for line in err.splitlines()
                     if f"{key} left out: " in line] for key in ("functions", "functions_tested")}
    assert (code, reasons) == (0, dict.fromkeys(reasons, ["broken.py does not parse"]))


def test_functions_counts_every_function_and_method_of_the_go_code_files_and_none_in_tests_raw_strings_or_block_comments(
        codebase_health, run_cli, fake_processes, tmp_path):
    files = {
        "go.mod": "module example.test/m\n",
        "main.go": ("package main\n"
                    "/*\nfunc inABlockComment() {}\n*/\n"
                    "var template = `\nfunc inARawString() {}\n`\n"
                    "func main() {\n"
                    "\tcall := func() {}\n"
                    "\tcall()\n"
                    "}\n"
                    "type Box[T any] struct{ item T }\n"
                    "func (b *Box[T]) Item() T {\n\treturn b.item\n}\n"
                    "func (Box[T]) Empty() {}\n"
                    "func First[T any](items []T) T {\n\treturn items[0]\n}\n"),
        "pkg/util.go": "package pkg\ntype Handler func(string) error\nfunc Run() {}\n",
        "main_test.go": "package main\nfunc TestMain_(t *testing.T) {}\n",
        "tests/helper.go": "package tests\nfunc Helper() {}\n",
    }
    for name, text in files.items():
        (tmp_path / name).parent.mkdir(exist_ok=True)
        (tmp_path / name).write_text(text)
    answer_git(fake_processes, files)

    code, out, _ = run_cli(codebase_health, [], cwd=tmp_path)

    assert (code, json.loads(out or "{}").get("functions")) == (0, 5)


def test_functions_counts_both_go_functions_that_each_stand_between_two_block_comments(
        codebase_health, run_cli, fake_processes, tmp_path):
    files = {
        "go.mod": "module example.test/m\n",
        "main.go": ("package main\n"
                    "/* before first */\n"
                    "func first() {}\n"
                    "/* after first */\n"
                    "/* before second */\n"
                    "func second() {}\n"
                    "/* after second */\n"),
    }
    for name, text in files.items():
        (tmp_path / name).write_text(text)
    answer_git(fake_processes, files)

    code, out, _ = run_cli(codebase_health, [], cwd=tmp_path)

    assert (code, json.loads(out or "{}").get("functions")) == (0, 2)


def test_functions_counts_the_go_functions_between_comment_openers_and_backticks_held_in_strings_runes_and_line_comments(
        codebase_health, run_cli, fake_processes, tmp_path):
    files = {
        "go.mod": "module example.test/m\n",
        "main.go": ("package main\n"
                    'var opener = "/*"\n'
                    "func betweenStrings() {}\n"
                    'var closer = "*/"\n'
                    "var tick = '`'\n"
                    "func betweenRunes() {}\n"
                    "var tock = '`'\n"
                    "// one ` backtick\n"
                    "func afterLineComment() {}\n"
                    "var raw = `text`\n"),
    }
    for name, text in files.items():
        (tmp_path / name).write_text(text)
    answer_git(fake_processes, files)

    code, out, _ = run_cli(codebase_health, [], cwd=tmp_path)

    assert (code, json.loads(out or "{}").get("functions")) == (0, 3)


def test_functions_counts_the_go_functions_between_quoted_strings_and_rune_literals_that_hold_an_escaped_quote(
        codebase_health, run_cli, fake_processes, tmp_path):
    files = {
        "go.mod": "module example.test/m\n",
        "main.go": ("package main\n"
                    'var quote = "\\""\n'
                    "func betweenStrings() {}\n"
                    'var again = "\\""\n'
                    "var tick = '\\''\n"
                    "func betweenRunes() {}\n"
                    "var tock = '\\''\n"),
    }
    for name, text in files.items():
        (tmp_path / name).write_text(text)
    answer_git(fake_processes, files)

    code, out, _ = run_cli(codebase_health, [], cwd=tmp_path)

    assert (code, json.loads(out or "{}").get("functions")) == (0, 2)


def test_functions_does_not_count_a_go_func_that_stands_in_the_middle_of_a_line(
        codebase_health, run_cli, fake_processes, tmp_path):
    files = {
        "go.mod": "module example.test/m\n",
        "main.go": ("package main\n"
                    "var double = func (n int) int { return n * 2 }\n"
                    "func main() {\n"
                    "\tdefer func () {}()\n"
                    "}\n"),
    }
    for name, text in files.items():
        (tmp_path / name).write_text(text)
    answer_git(fake_processes, files)

    code, out, _ = run_cli(codebase_health, [], cwd=tmp_path)

    assert (code, json.loads(out or "{}").get("functions")) == (0, 1)


def test_functions_of_a_python_repository_does_not_count_a_lambda(
        codebase_health, run_cli, fake_processes, tmp_path):
    (tmp_path / "app.py").write_text("def main():\n    return sorted([], key=lambda item: item)\n"
                                     "double = lambda number: number * 2\n")
    answer_git(fake_processes, ["app.py"])

    code, out, _ = run_cli(codebase_health, [], cwd=tmp_path)

    assert (code, json.loads(out or "{}").get("functions")) == (0, 1)


@pytest.mark.parametrize("root_files,expected", [({"go.mod": "module example.test/m\n"}, 2), ({}, 3)],
                         ids=["go", "python"])
def test_functions_counts_only_the_code_files_of_the_language_measured(
        codebase_health, run_cli, fake_processes, tmp_path, root_files, expected):
    files = {**root_files,
             "main.go": "package main\nfunc main() {}\nfunc run() {}\n",
             "app.py": "def one():\n    pass\ndef two():\n    pass\ndef three():\n    pass\n"}
    for name, text in files.items():
        (tmp_path / name).write_text(text)
    answer_git(fake_processes, files)

    code, out, _ = run_cli(codebase_health, [], cwd=tmp_path)

    assert (code, json.loads(out or "{}").get("functions")) == (0, expected)


def test_a_repository_whose_only_go_mod_is_in_a_subfolder_is_measured_as_python_and_functions_counts_its_python_ones(
        codebase_health, run_cli, fake_processes, tmp_path):
    files = {"app.py": "def one():\n    pass\ndef two():\n    pass\ndef three():\n    pass\n",
             "tools/go.mod": "module example.test/tools\n",
             "tools/main.go": "package main\nfunc main() {}\nfunc run() {}\n"}
    (tmp_path / "tools").mkdir()
    for name, text in files.items():
        (tmp_path / name).write_text(text)
    answer_git(fake_processes, files)

    code, out, _ = run_cli(codebase_health, [], cwd=tmp_path)

    assert (code, json.loads(out or "{}").get("functions")) == (0, 3)
