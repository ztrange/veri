"""In-process cases for veri/codebase_health.py, the module codebase-health.sh is a shim over (#6605, PRD 066.1)."""
import importlib
import json
import os
import re
import signal
from pathlib import Path

import pytest

SHA = "0123456789abcdef0123456789abcdef01234567"


def answer_git(fake_processes, tracked, sha=SHA):
    fake_processes.answers({"git rev-parse HEAD": (0, sha + "\n", ""),
                            "git ls-files": (0, "".join(name + "\0" for name in tracked), "")},
                           default=(1, "", ""))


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
        config = Path(kwargs["env"]["COVERAGE_PROCESS_START"]).read_text()
        plugin = re.search(r"plugins\s*=\s*(\S+)", config)[1] + ".py"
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


PYTHON_INPUTS = {"app.py": "def main():\n    return 0\n", "test_app.py": "def test_main():\n    pass\n",
                 "requirements.in": "alpha\n", "requirements.txt": "alpha==1.0\n", "skills/guide.md": "guide\n",
                 "CLAUDE.md": "veri: fast tests: `./check.sh`\nveri: shipped folder: skills\n"}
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
        for module in (codebase_health, codebase_health.detect_test_command, codebase_health.go_fast_run,
                       codebase_health.go_measurement):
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
