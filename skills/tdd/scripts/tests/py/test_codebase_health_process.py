"""Cases for codebase_health.py over real git repositories, so that "tracked" and "symbolic link" are git's own."""
import importlib
import json
import os
import shutil
import signal
import subprocess
import sys
import venv
from pathlib import Path

import _pytest
import iniconfig
import packaging
import pluggy
import py
import pygments
import pytest

from conftest import STARTS_PYTEST_EXEMPT
from repo_builder import commit_all, git, new_repo
from stub_script import write_stub


@pytest.fixture(autouse=True)
def python3_with_the_test_tools(monkeypatch):
    monkeypatch.setenv("PATH", f"{os.path.dirname(sys.executable)}{os.pathsep}{os.environ['PATH']}")


def lines(count):
    return "x\n" * count


SOURCES = {
    "app.py": "x\nx\nx",
    "main.go": lines(2),
    "run.sh": lines(4),
    "web/app.js": lines(5),
    "web/style.css": lines(6),
    "pkg/helpers_test.py": lines(7),
    "test_app.py": lines(11),
    "pkg/main_test.go": lines(12),
    "pkg/conftest.py": lines(13),
    "tests/helper.sh": lines(14),
    "a/b/testdata/fixture.js": lines(15),
    "web/tests/deep/x.css": lines(16),
    "README.md": lines(100),
    "config.yml": lines(100),
    "web/types.ts": lines(100),
}


def counts(out):
    printed = json.loads(out or "{}")
    return {key: printed.get(key) for key in ("code_files", "code_lines", "test_files", "test_lines")}


@pytest.mark.process("codebase-health.sh itself, started by /bin/sh with a bad argument")
def test_the_script_hands_its_arguments_to_the_module_so_a_bad_one_prints_the_usage_line_and_exits_2(tmp_path):
    repo = new_repo(tmp_path / "repo")
    (repo / "README.md").write_text("neither language\n")
    commit_all(repo, "tree")
    script = Path(__file__).resolve().parents[2] / "codebase-health.sh"

    ran = subprocess.run(["sh", str(script), "extra"], cwd=repo, capture_output=True, text=True)

    assert (ran.returncode, ran.stdout, "usage: codebase-health.sh" in ran.stderr.splitlines()) == (2, "", True)


@pytest.mark.process("git ls-files over a repository holding a symbolic link and an untracked file")
@pytest.mark.parametrize("go_mod", [False, True], ids=["python", "go"])
def test_counts_the_tracked_code_and_test_files_and_their_lines(tmp_path, run_cli, go_mod):
    codebase_health = importlib.import_module("veri.codebase_health")
    repo = new_repo(tmp_path / "repo")
    files = dict(SOURCES, **({"go.mod": "module example.test/m\n"} if go_mod else {}))
    for name, text in files.items():
        (repo / name).parent.mkdir(parents=True, exist_ok=True)
        (repo / name).write_text(text)
    (repo / "link.py").symlink_to("app.py")
    (repo / "tests" / "link.sh").symlink_to("helper.sh")
    commit_all(repo, "tree")
    (repo / "untracked.py").write_text(lines(50))

    code, out, _ = run_cli(codebase_health, [], cwd=repo)

    assert (code, counts(out)) == (0, {"code_files": 6, "code_lines": 27, "test_files": 6, "test_lines": 81})
    if go_mod:
        git(repo, "rm", "-q", "app.py", "link.py", "test_app.py", "pkg/conftest.py", "pkg/helpers_test.py")
        (repo / "untracked.py").unlink()
        commit_all(repo, "no python")

        code, out, _ = run_cli(codebase_health, [], cwd=repo)

        assert (code, counts(out)) == (0, {"code_files": 4, "code_lines": 17, "test_files": 4, "test_lines": 57})


@pytest.mark.process("git ls-files and a real pytest collection at the root of a Python repository")
def test_total_tests_is_the_number_of_cases_pytest_collects_at_the_root_each_parametrized_case_counted(
        tmp_path, run_cli, monkeypatch, request):
    monkeypatch.setitem(STARTS_PYTEST_EXEMPT, f"test_codebase_health_process.py::{request.node.name}",
                        "codebase_health.py collects the measured repository's tests with pytest")
    codebase_health = importlib.import_module("veri.codebase_health")
    repo = new_repo(tmp_path / "repo")
    (repo / "test_cases.py").write_text(
        "import pytest\n\n\n"
        "def test_plain():\n    pass\n\n\n"
        '@pytest.mark.parametrize("n", [1, 2, 3])\n'
        "def test_each(n):\n    pass\n")
    (repo / "pkg").mkdir()
    (repo / "pkg" / "test_box.py").write_text("class TestBox:\n    def test_method(self):\n        pass\n")
    commit_all(repo, "cases")

    code, out, _ = run_cli(codebase_health, [], cwd=repo)

    assert (code, json.loads(out or "{}").get("total_tests")) == (0, 5)


@pytest.mark.process("git ls-files and a real pytest collection under the repository's own pytest.ini")
def test_total_tests_counts_each_collected_case_when_the_repositorys_pytest_ini_adds_q_to_the_options(
        tmp_path, run_cli, monkeypatch, request):
    monkeypatch.setitem(STARTS_PYTEST_EXEMPT, f"test_codebase_health_process.py::{request.node.name}",
                        "codebase_health.py collects the measured repository's tests with pytest")
    codebase_health = importlib.import_module("veri.codebase_health")
    repo = new_repo(tmp_path / "repo")
    (repo / "pytest.ini").write_text("[pytest]\naddopts = -q\n")
    (repo / "test_cases.py").write_text(
        "import pytest\n\n\n"
        "def test_plain():\n    pass\n\n\n"
        '@pytest.mark.parametrize("n", [1, 2, 3])\n'
        "def test_each(n):\n    pass\n")
    commit_all(repo, "cases")

    code, out, _ = run_cli(codebase_health, [], cwd=repo)

    assert (code, json.loads(out or "{}").get("total_tests")) == (0, 4)


@pytest.mark.process("git ls-files and a real pytest collection of a module whose import warns")
def test_total_tests_leaves_out_a_line_of_the_warnings_summary_that_holds_two_colons(
        tmp_path, run_cli, monkeypatch, request):
    monkeypatch.setitem(STARTS_PYTEST_EXEMPT, f"test_codebase_health_process.py::{request.node.name}",
                        "codebase_health.py collects the measured repository's tests with pytest")
    codebase_health = importlib.import_module("veri.codebase_health")
    repo = new_repo(tmp_path / "repo")
    (repo / "test_cases.py").write_text(
        "import warnings\n\n"
        'warnings.warn("std::string is old")\n\n\n'
        "def test_plain():\n    pass\n")
    commit_all(repo, "cases")

    code, out, _ = run_cli(codebase_health, [], cwd=repo)

    assert (code, json.loads(out or "{}").get("total_tests")) == (0, 1)


@pytest.mark.process("git ls-files and a real pytest run by the repository's declared fast command")
def test_unit_tests_is_the_passed_skipped_xfailed_and_xpassed_cases_of_a_run_of_the_fast_command(
        tmp_path, run_cli, monkeypatch, request):
    monkeypatch.setitem(STARTS_PYTEST_EXEMPT, f"test_codebase_health_process.py::{request.node.name}",
                        "codebase_health.py runs the measured repository's tests with pytest")
    codebase_health = importlib.import_module("veri.codebase_health")
    repo = new_repo(tmp_path / "repo")
    (repo / "CLAUDE.md").write_text("veri: fast tests: `python3 -m pytest fast`\n")
    (repo / "fast").mkdir()
    (repo / "fast" / "test_fast.py").write_text(
        "import pytest\n\n\n"
        '@pytest.mark.parametrize("n", [1, 2, 3])\n'
        "def test_passes(n):\n    pass\n\n\n"
        "def test_skipped():\n    pytest.skip('no')\n\n\n"
        "@pytest.mark.xfail\n"
        "def test_xfailed():\n    assert False\n\n\n"
        "@pytest.mark.xfail\n"
        "def test_xpassed():\n    pass\n")
    (repo / "slow").mkdir()
    (repo / "slow" / "test_slow.py").write_text("def test_outside_the_fast_command():\n    pass\n")
    commit_all(repo, "cases")

    code, out, _ = run_cli(codebase_health, [], cwd=repo)

    assert (code, json.loads(out or "{}").get("unit_tests")) == (0, 6)


@pytest.mark.process("git ls-files and a real pytest run by a fast command that prints before pytest")
def test_unit_tests_ignores_a_passed_count_the_fast_command_prints_outside_the_pytest_summary(
        tmp_path, run_cli, monkeypatch, request):
    monkeypatch.setitem(STARTS_PYTEST_EXEMPT, f"test_codebase_health_process.py::{request.node.name}",
                        "codebase_health.py runs the measured repository's tests with pytest")
    codebase_health = importlib.import_module("veri.codebase_health")
    repo = new_repo(tmp_path / "repo")
    (repo / "CLAUDE.md").write_text('veri: fast tests: `echo "5 passed" && python3 -m pytest`\n')
    (repo / "test_cases.py").write_text(
        "import pytest\n\n\n"
        '@pytest.mark.parametrize("n", [1, 2, 3])\n'
        "def test_passes(n):\n    pass\n")
    commit_all(repo, "cases")

    code, out, _ = run_cli(codebase_health, [], cwd=repo)

    assert (code, json.loads(out or "{}").get("unit_tests")) == (0, 3)


@pytest.mark.process("git ls-files and a real unittest run by a fast command that reports no pytest case counts")
def test_unit_tests_is_left_out_and_named_when_the_passing_fast_command_reports_no_pytest_case_counts(
        tmp_path, run_cli, monkeypatch, request):
    monkeypatch.setitem(STARTS_PYTEST_EXEMPT, f"test_codebase_health_process.py::{request.node.name}",
                        "codebase_health.py collects the measured repository's tests with pytest")
    codebase_health = importlib.import_module("veri.codebase_health")
    repo = new_repo(tmp_path / "repo")
    (repo / "CLAUDE.md").write_text("veri: fast tests: `python3 -m unittest`\n")
    (repo / "test_cases.py").write_text(
        "import unittest\n\n\n"
        "class Cases(unittest.TestCase):\n"
        "    def test_passes(self):\n        pass\n")
    commit_all(repo, "cases")

    code, out, err = run_cli(codebase_health, [], cwd=repo)

    named = [line for line in err.splitlines() if "unit_tests" in line]
    assert (code, json.loads(out or "{}").get("unit_tests", "left out"), len(named)) == (0, "left out", 1)


@pytest.mark.process("git ls-files and a real pytest run by a fast command that logs each of its starts")
def test_one_measurement_starts_the_fast_command_of_a_python_repository_exactly_once(
        tmp_path, run_cli, monkeypatch, request):
    monkeypatch.setitem(STARTS_PYTEST_EXEMPT, f"test_codebase_health_process.py::{request.node.name}",
                        "codebase_health.py runs the measured repository's tests with pytest")
    codebase_health = importlib.import_module("veri.codebase_health")
    repo = new_repo(tmp_path / "repo")
    starts = tmp_path / "starts"
    (repo / "CLAUDE.md").write_text(f"veri: fast tests: `echo started >> '{starts}' && python3 -m pytest`\n")
    (repo / "test_cases.py").write_text("def test_passes():\n    pass\n")
    commit_all(repo, "cases")

    code, _, _ = run_cli(codebase_health, [], cwd=repo)

    assert (code, starts.read_text() if starts.exists() else "") == (0, "started\n")


@pytest.mark.process("git ls-files and a real shell running the repository's declared fast command")
def test_unit_seconds_is_the_whole_seconds_the_injected_clock_advances_over_the_fast_run(
        tmp_path, run_cli, monkeypatch, request):
    monkeypatch.setitem(STARTS_PYTEST_EXEMPT, f"test_codebase_health_process.py::{request.node.name}",
                        "codebase_health.py collects the measured repository's tests with pytest")
    codebase_health = importlib.import_module("veri.codebase_health")
    repo = new_repo(tmp_path / "repo")
    ran = tmp_path / "ran"
    (repo / "CLAUDE.md").write_text(f"veri: fast tests: `echo '1 passed in 0.01s' && touch '{ran}'`\n")
    (repo / "test_cases.py").write_text("def test_passes():\n    pass\n")
    commit_all(repo, "cases")
    monkeypatch.setattr(codebase_health, "clock", lambda: 142.25 if ran.exists() else 100.0, raising=False)

    code, out, _ = run_cli(codebase_health, [], cwd=repo)

    assert (code, json.loads(out or "{}").get("unit_seconds")) == (0, 42)


@pytest.mark.process("git ls-files and a real pytest run by the fast command, with coverage.py watching it")
def test_functions_tested_counts_only_the_functions_whose_body_ran_in_the_fast_run(
        tmp_path, run_cli, monkeypatch, request):
    monkeypatch.setitem(STARTS_PYTEST_EXEMPT, f"test_codebase_health_process.py::{request.node.name}",
                        "codebase_health.py runs the measured repository's tests with pytest")
    codebase_health = importlib.import_module("veri.codebase_health")
    repo = new_repo(tmp_path / "repo")
    (repo / "CLAUDE.md").write_text("veri: fast tests: `true && python3 -m pytest`\n")
    (repo / "lib").mkdir()
    (repo / "lib" / "entry.py").write_text("def called():\n    return 1\n\n\ndef not_called():\n    return 2\n")
    (repo / "lib" / "git.py").write_text("def only_imported():\n    return 3\n\n\ndef one_line(): return 4\n")
    (repo / "test_cases.py").write_text(
        "import os\nimport sys\n\n"
        'sys.path.append(os.path.join(os.path.dirname(__file__), "lib"))\n'
        "import entry\nimport git\n\n\n"
        "def test_calls_one():\n"
        "    assert (entry.called(), git.only_imported.__name__) == (1, 'only_imported')\n")
    commit_all(repo, "cases")

    code, out, _ = run_cli(codebase_health, [], cwd=repo)

    printed = json.loads(out or "{}")
    assert (code, printed.get("functions"), printed.get("functions_tested")) == (0, 4, 1)


@pytest.mark.process("git ls-files and a real pytest run by the fast command, with coverage.py watching an import")
def test_functions_tested_leaves_out_a_never_called_one_line_function_on_line_1_of_an_imported_module(
        tmp_path, run_cli, monkeypatch, request):
    monkeypatch.setitem(STARTS_PYTEST_EXEMPT, f"test_codebase_health_process.py::{request.node.name}",
                        "codebase_health.py runs the measured repository's tests with pytest")
    codebase_health = importlib.import_module("veri.codebase_health")
    repo = new_repo(tmp_path / "repo")
    (repo / "CLAUDE.md").write_text("veri: fast tests: `python3 -m pytest`\n")
    (repo / "first_line.py").write_text("def never(): return 1\n\n\ndef called():\n    return 2\n")
    (repo / "called_first_line.py").write_text("def called_too(): return 3\n")
    (repo / "test_cases.py").write_text(
        "import called_first_line\n"
        "import first_line\n\n\n"
        "def test_calls_two():\n"
        "    assert (first_line.called(), called_first_line.called_too()) == (2, 3)\n")
    commit_all(repo, "cases")

    code, out, _ = run_cli(codebase_health, [], cwd=repo)

    printed = json.loads(out or "{}")
    assert (code, printed.get("functions"), printed.get("functions_tested")) == (0, 3, 2), out


@pytest.mark.process("git ls-files and a real pytest run by the fast command, importing one-line first statements below line 1")
def test_functions_tested_counts_a_one_line_first_statement_below_line_1_only_when_the_run_calls_it(
        tmp_path, run_cli, monkeypatch, request):
    monkeypatch.setitem(STARTS_PYTEST_EXEMPT, f"test_codebase_health_process.py::{request.node.name}",
                        "codebase_health.py runs the measured repository's tests with pytest")
    codebase_health = importlib.import_module("veri.codebase_health")
    repo = new_repo(tmp_path / "repo")
    (repo / "CLAUDE.md").write_text("veri: fast tests: `python3 -m pytest`\n")
    (repo / "only_imported.py").write_text("# a\n# b\ndef never(): return 1\n")
    (repo / "called_below.py").write_text("# a\n# b\ndef called(): return 2\n")
    (repo / "test_cases.py").write_text(
        "import called_below\n"
        "import only_imported\n\n\n"
        "def test_calls_one():\n"
        "    assert called_below.called() == 2\n")
    commit_all(repo, "cases")

    code, out, err = run_cli(codebase_health, [], cwd=repo)

    printed = json.loads(out or "{}")
    assert (code, printed.get("functions"), printed.get("functions_tested")) == (0, 2, 1), err


@pytest.mark.process("git ls-files and a real pytest run by the fast command, importing a default value that runs code")
@pytest.mark.parametrize("never_called", [
    pytest.param("def never(a=tuple(i for i in ())): return a\n", id="generator-expression"),
    pytest.param("def never(a=(lambda: 0)()): return a\n", id="called-lambda"),
    pytest.param("def never(b=1,\n          a=tuple(i for i in ())): return a\n", id="signature-over-two-lines"),
])
def test_functions_tested_leaves_out_a_never_called_function_whose_default_runs_code_on_its_body_line_6694(
        tmp_path, run_cli, monkeypatch, request, never_called):
    monkeypatch.setitem(STARTS_PYTEST_EXEMPT, f"test_codebase_health_process.py::{request.node.name}",
                        "codebase_health.py runs the measured repository's tests with pytest")
    codebase_health = importlib.import_module("veri.codebase_health")
    repo = new_repo(tmp_path / "repo")
    (repo / "CLAUDE.md").write_text("veri: fast tests: `python3 -m pytest`\n")
    (repo / "m.py").write_text("# a\n# b\n" + never_called)
    (repo / "test_cases.py").write_text("import m\n\n\ndef test_passes():\n    pass\n")
    commit_all(repo, "cases")

    code, out, err = run_cli(codebase_health, [], cwd=repo)

    printed = json.loads(out or "{}")
    assert (code, printed.get("functions"), printed.get("functions_tested")) == (0, 1, 0), err


@pytest.mark.process("git ls-files and a real pytest run by the fast command, importing a keyword-only default that runs code")
def test_functions_tested_leaves_out_a_never_called_function_whose_keyword_only_default_runs_code_6694(
        tmp_path, run_cli, monkeypatch, request):
    monkeypatch.setitem(STARTS_PYTEST_EXEMPT, f"test_codebase_health_process.py::{request.node.name}",
                        "codebase_health.py runs the measured repository's tests with pytest")
    codebase_health = importlib.import_module("veri.codebase_health")
    repo = new_repo(tmp_path / "repo")
    (repo / "CLAUDE.md").write_text("veri: fast tests: `python3 -m pytest`\n")
    (repo / "m.py").write_text("# a\n# b\ndef never(*, a=tuple(i for i in ())): return a\n")
    (repo / "test_cases.py").write_text("import m\n\n\ndef test_passes():\n    pass\n")
    commit_all(repo, "cases")

    code, out, err = run_cli(codebase_health, [], cwd=repo)

    printed = json.loads(out or "{}")
    assert (code, printed.get("functions"), printed.get("functions_tested")) == (0, 1, 0), err


@pytest.mark.process("git ls-files and a real pytest run by the fast command, calling functions whose default values run code")
def test_functions_tested_counts_a_called_one_line_function_whose_default_runs_code_below_line_1_6694(
        tmp_path, run_cli, monkeypatch, request):
    monkeypatch.setitem(STARTS_PYTEST_EXEMPT, f"test_codebase_health_process.py::{request.node.name}",
                        "codebase_health.py runs the measured repository's tests with pytest")
    codebase_health = importlib.import_module("veri.codebase_health")
    repo = new_repo(tmp_path / "repo")
    (repo / "CLAUDE.md").write_text("veri: fast tests: `python3 -m pytest`\n")
    (repo / "m.py").write_text(
        "# a\n# b\n"
        "def generator_default(a=tuple(i for i in ())): return a\n"
        "def lambda_default(a=(lambda: 0)()): return a\n")
    (repo / "test_cases.py").write_text(
        "import m\n\n\n"
        "def test_calls_both():\n"
        "    assert (m.generator_default(), m.lambda_default()) == ((), 0)\n")
    commit_all(repo, "cases")

    code, out, err = run_cli(codebase_health, [], cwd=repo)

    printed = json.loads(out or "{}")
    assert (code, printed.get("functions"), printed.get("functions_tested")) == (0, 2, 2), err


@pytest.mark.process("git ls-files and a real pytest run by the fast command, calling a method named like a line-1 function")
def test_functions_tested_leaves_out_a_never_called_line_1_function_when_a_method_of_its_name_is_called(
        tmp_path, run_cli, monkeypatch, request):
    monkeypatch.setitem(STARTS_PYTEST_EXEMPT, f"test_codebase_health_process.py::{request.node.name}",
                        "codebase_health.py runs the measured repository's tests with pytest")
    codebase_health = importlib.import_module("veri.codebase_health")
    repo = new_repo(tmp_path / "repo")
    (repo / "CLAUDE.md").write_text("veri: fast tests: `python3 -m pytest`\n")
    (repo / "same_name.py").write_text(
        "def never(): return 1\n\n\n"
        "class Holder:\n"
        "    def never(self):\n"
        "        return 2\n")
    (repo / "test_cases.py").write_text(
        "import same_name\n\n\n"
        "def test_calls_the_method():\n"
        "    assert same_name.Holder().never() == 2\n")
    commit_all(repo, "cases")

    code, out, err = run_cli(codebase_health, [], cwd=repo)

    printed = json.loads(out or "{}")
    assert (code, printed.get("functions"), printed.get("functions_tested")) == (0, 2, 1), err


@pytest.mark.process("git ls-files and a real pytest run by the fast command, calling two line-1 functions of one name")
def test_functions_tested_counts_both_of_two_called_line_1_functions_of_one_name_in_two_files(
        tmp_path, run_cli, monkeypatch, request):
    monkeypatch.setitem(STARTS_PYTEST_EXEMPT, f"test_codebase_health_process.py::{request.node.name}",
                        "codebase_health.py runs the measured repository's tests with pytest")
    codebase_health = importlib.import_module("veri.codebase_health")
    repo = new_repo(tmp_path / "repo")
    (repo / "CLAUDE.md").write_text("veri: fast tests: `python3 -m pytest`\n")
    (repo / "one.py").write_text("def called(): return 1\n")
    (repo / "two.py").write_text("def called(): return 2\n")
    (repo / "test_cases.py").write_text(
        "import one\n"
        "import two\n\n\n"
        "def test_calls_both():\n"
        "    assert (one.called(), two.called()) == (1, 2)\n")
    commit_all(repo, "cases")

    code, out, err = run_cli(codebase_health, [], cwd=repo)

    printed = json.loads(out or "{}")
    assert (code, printed.get("functions"), printed.get("functions_tested")) == (0, 2, 2), err


@pytest.mark.process("git ls-files and a real pytest run by the fast command, over two code files of one name")
def test_functions_tested_counts_the_called_functions_of_each_of_two_code_files_of_one_name_in_two_folders(
        tmp_path, run_cli, monkeypatch, request):
    monkeypatch.setitem(STARTS_PYTEST_EXEMPT, f"test_codebase_health_process.py::{request.node.name}",
                        "codebase_health.py runs the measured repository's tests with pytest")
    codebase_health = importlib.import_module("veri.codebase_health")
    repo = new_repo(tmp_path / "repo")
    (repo / "CLAUDE.md").write_text("veri: fast tests: `python3 -m pytest`\n")
    (repo / "left").mkdir()
    (repo / "left" / "shared.py").write_text("def called():\n    return 1\n\n\ndef never():\n    return 0\n")
    (repo / "right").mkdir()
    (repo / "right" / "shared.py").write_text(
        "def called():\n    return 2\n\n\ndef also_called():\n    return 3\n\n\ndef never():\n    return 0\n")
    (repo / "test_cases.py").write_text(
        "import left.shared\n"
        "import right.shared\n\n\n"
        "def test_calls_them():\n"
        "    assert (left.shared.called(), right.shared.called(), right.shared.also_called()) == (1, 2, 3)\n")
    commit_all(repo, "cases")

    code, out, err = run_cli(codebase_health, [], cwd=repo)

    printed = json.loads(out or "{}")
    assert (code, printed.get("functions"), printed.get("functions_tested")) == (0, 5, 3), err


@pytest.mark.process("git ls-files and a real python3 script as the fast command, which calls no line-1 function")
def test_functions_tested_is_still_given_when_the_fast_run_calls_no_line_1_function(
        tmp_path, run_cli, monkeypatch, request):
    monkeypatch.setitem(STARTS_PYTEST_EXEMPT, f"test_codebase_health_process.py::{request.node.name}",
                        "codebase_health.py collects the measured repository's tests with pytest")
    codebase_health = importlib.import_module("veri.codebase_health")
    repo = new_repo(tmp_path / "repo")
    (repo / "CLAUDE.md").write_text("veri: fast tests: `python3 check.py`\n")
    (repo / "first_line.py").write_text("def never(): return 1\n\n\ndef called():\n    return 2\n")
    (repo / "check.py").write_text("import first_line\n\nfirst_line.called()\n")
    commit_all(repo, "cases")

    code, out, err = run_cli(codebase_health, [], cwd=repo)

    printed = json.loads(out or "{}")
    assert (code, printed.get("functions"), printed.get("functions_tested")) == (0, 2, 1), err


@pytest.mark.process("git ls-files and a real pytest run by the fast command, importing through a symbolic link")
def test_functions_tested_counts_a_called_line_1_function_of_a_module_imported_through_a_symlinked_folder(
        tmp_path, run_cli, monkeypatch, request):
    monkeypatch.setitem(STARTS_PYTEST_EXEMPT, f"test_codebase_health_process.py::{request.node.name}",
                        "codebase_health.py runs the measured repository's tests with pytest")
    codebase_health = importlib.import_module("veri.codebase_health")
    repo = new_repo(tmp_path / "repo")
    (repo / "CLAUDE.md").write_text("veri: fast tests: `python3 -m pytest`\n")
    (repo / "lib").mkdir()
    (repo / "lib" / "first_line.py").write_text("def called(): return 1\n")
    (repo / "alias").symlink_to("lib")
    (repo / "test_cases.py").write_text(
        "import os\nimport sys\n\n"
        'sys.path.insert(0, os.path.join(os.path.dirname(__file__), "alias"))\n'
        "import first_line\n\n\n"
        "def test_calls_it():\n"
        "    assert os.path.islink(os.path.dirname(first_line.__file__)) and first_line.called() == 1\n")
    commit_all(repo, "cases")

    code, out, err = run_cli(codebase_health, [], cwd=repo)

    printed = json.loads(out or "{}")
    assert (code, printed.get("functions"), printed.get("functions_tested")) == (0, 1, 1), err


@pytest.mark.process("git ls-files and a real pytest run by the fast command, calling a function decorated on line 1")
def test_functions_tested_counts_a_called_one_line_function_whose_decorator_stands_on_line_1_of_its_file(
        tmp_path, run_cli, monkeypatch, request):
    monkeypatch.setitem(STARTS_PYTEST_EXEMPT, f"test_codebase_health_process.py::{request.node.name}",
                        "codebase_health.py runs the measured repository's tests with pytest")
    codebase_health = importlib.import_module("veri.codebase_health")
    repo = new_repo(tmp_path / "repo")
    (repo / "CLAUDE.md").write_text("veri: fast tests: `python3 -m pytest`\n")
    (repo / "decorated_first.py").write_text("@staticmethod\ndef called(): return 1\n")
    (repo / "test_cases.py").write_text(
        "import decorated_first\n\n\n"
        "def test_calls_it():\n"
        "    assert decorated_first.called() == 1\n")
    commit_all(repo, "cases")

    code, out, err = run_cli(codebase_health, [], cwd=repo)

    printed = json.loads(out or "{}")
    assert (code, printed.get("functions"), printed.get("functions_tested")) == (0, 1, 1), err


@pytest.mark.process("git ls-files and a real pytest run by the fast command, importing a function decorated on line 1")
def test_functions_tested_leaves_out_a_never_called_one_line_function_whose_decorator_stands_on_line_1_of_its_file(
        tmp_path, run_cli, monkeypatch, request):
    monkeypatch.setitem(STARTS_PYTEST_EXEMPT, f"test_codebase_health_process.py::{request.node.name}",
                        "codebase_health.py runs the measured repository's tests with pytest")
    codebase_health = importlib.import_module("veri.codebase_health")
    repo = new_repo(tmp_path / "repo")
    (repo / "CLAUDE.md").write_text("veri: fast tests: `python3 -m pytest`\n")
    (repo / "decorated_first.py").write_text("@staticmethod\ndef never(): return 1\n")
    (repo / "test_cases.py").write_text(
        "import decorated_first\n\n\n"
        "def test_only_imports_it():\n"
        "    assert decorated_first.__name__ == 'decorated_first'\n")
    commit_all(repo, "cases")

    code, out, err = run_cli(codebase_health, [], cwd=repo)

    printed = json.loads(out or "{}")
    assert (code, printed.get("functions"), printed.get("functions_tested")) == (0, 1, 0), err


@pytest.mark.process("git ls-files and a real pytest run by the fast command, with coverage.py tracing decorated definitions")
def test_functions_tested_counts_a_function_that_ran_and_whose_first_statement_is_a_decorated_def_or_class(
        tmp_path, run_cli, monkeypatch, request):
    monkeypatch.setitem(STARTS_PYTEST_EXEMPT, f"test_codebase_health_process.py::{request.node.name}",
                        "codebase_health.py runs the measured repository's tests with pytest")
    codebase_health = importlib.import_module("veri.codebase_health")
    repo = new_repo(tmp_path / "repo")
    (repo / "CLAUDE.md").write_text("veri: fast tests: `python3 -m pytest`\n")
    (repo / "decorated.py").write_text(
        "def makes_a_def():\n"
        "    @staticmethod\n"
        "    def never_called():\n"
        "        pass\n\n\n"
        "def makes_a_class():\n"
        "    @staticmethod\n"
        "    class Made:\n"
        "        pass\n")
    (repo / "test_cases.py").write_text(
        "import decorated\n\n\n"
        "def test_calls_two():\n"
        "    decorated.makes_a_def()\n"
        "    decorated.makes_a_class()\n")
    commit_all(repo, "cases")

    code, out, _ = run_cli(codebase_health, [], cwd=repo)

    printed = json.loads(out or "{}")
    assert (code, printed.get("functions"), printed.get("functions_tested")) == (0, 3, 2), out


@pytest.mark.process("git ls-files and a real pytest-xdist run by the fast command, with coverage.py watching its workers")
def test_functions_tested_counts_a_function_that_ran_only_in_an_xdist_worker_of_the_fast_run(
        tmp_path, run_cli, monkeypatch, request):
    monkeypatch.setitem(STARTS_PYTEST_EXEMPT, f"test_codebase_health_process.py::{request.node.name}",
                        "codebase_health.py runs the measured repository's tests with pytest")
    codebase_health = importlib.import_module("veri.codebase_health")
    repo = new_repo(tmp_path / "repo")
    (repo / "CLAUDE.md").write_text("veri: fast tests: `python3 -m pytest -n 2`\n")
    (repo / "worked.py").write_text("def called():\n    return 1\n\n\ndef not_called():\n    return 2\n")
    (repo / "test_cases.py").write_text(
        "import os\n\n"
        "import worked\n\n\n"
        "def test_calls_one_in_a_worker():\n"
        "    assert 'PYTEST_XDIST_WORKER' in os.environ and worked.called() == 1\n")
    commit_all(repo, "cases")

    code, out, _ = run_cli(codebase_health, [], cwd=repo)

    printed = json.loads(out or "{}")
    assert (code, printed.get("functions"), printed.get("functions_tested")) == (0, 2, 1)


@pytest.mark.process("git ls-files and the real python3 processes the fast command starts, each with coverage.py watching")
@pytest.mark.parametrize("sources, fast_command, functions", [
    pytest.param(
        {"apart.py": "def one():\n    return 1\n\n\ndef two():\n    return 2\n",
         "first.py": "import apart\napart.one()\n",
         "second.py": "import apart\napart.two()\n"},
        "python3 first.py && python3 second.py", 2, id="each-entered-in-a-process-of-its-own"),
    pytest.param(
        {"one_line.py": "def called(): return 1\n",
         "first.py": "import one_line\none_line.called()\n",
         "second.py": "import one_line\n"},
        "python3 first.py && python3 second.py", 1, id="on-line-1-called-before-another-process-starts"),
    pytest.param(
        {"one_line.py": "def called(): return (lambda: 1)()\n",
         "first.py": "import one_line\none_line.called()\n"},
        "python3 first.py", 1, id="on-line-1-that-calls-a-lambda-of-its-own-line"),
])
def test_functions_tested_counts_every_function_the_fast_run_called_in_any_of_its_processes(
        tmp_path, run_cli, monkeypatch, request, sources, fast_command, functions):
    monkeypatch.setitem(STARTS_PYTEST_EXEMPT, f"test_codebase_health_process.py::{request.node.name}",
                        "codebase_health.py collects the measured repository's tests with pytest")
    codebase_health = importlib.import_module("veri.codebase_health")
    repo = new_repo(tmp_path / "repo")
    (repo / "CLAUDE.md").write_text(f"veri: fast tests: `{fast_command}`\n")
    for name, text in sources.items():
        (repo / name).write_text(text)
    commit_all(repo, "cases")

    code, out, err = run_cli(codebase_health, [], cwd=repo)

    printed = json.loads(out or "{}")
    assert (code, printed.get("functions"), printed.get("functions_tested")) == (0, functions, functions), err


def environment_with_pytest_and_no_coverage(path):
    venv.EnvBuilder(with_pip=False, symlinks=True).create(path)
    site = next(path.glob("lib/python*/site-packages"))
    for module in (pytest, _pytest, pluggy, iniconfig, packaging, pygments, py):
        found = Path(module.__file__)
        source = found.parent if found.name == "__init__.py" else found
        (site / source.name).symlink_to(source)
    return path / "bin"


@pytest.mark.process("git ls-files and a real pytest run by the python3 of an environment that has no coverage.py")
def test_without_coverage_in_the_repositorys_environment_only_functions_tested_is_left_out_of_the_run_figures(
        tmp_path, run_cli, monkeypatch, request):
    monkeypatch.setitem(STARTS_PYTEST_EXEMPT, f"test_codebase_health_process.py::{request.node.name}",
                        "codebase_health.py runs the measured repository's tests with pytest")
    codebase_health = importlib.import_module("veri.codebase_health")
    bin_folder = environment_with_pytest_and_no_coverage(tmp_path / "env")
    monkeypatch.setenv("PATH", f"{bin_folder}{os.pathsep}{os.environ['PATH']}")
    monkeypatch.delenv("PYTHONPATH", raising=False)
    assert subprocess.run(["python3", "-c", "import coverage"], capture_output=True).returncode != 0
    repo = new_repo(tmp_path / "repo")
    (repo / "CLAUDE.md").write_text("veri: fast tests: `python3 -m pytest`\n")
    (repo / "worked.py").write_text("\ndef called():\n    return 1\n")
    (repo / "test_cases.py").write_text(
        "import worked\n\n\n"
        "def test_calls_one():\n"
        "    assert worked.called() == 1\n")
    commit_all(repo, "cases")

    code, out, err = run_cli(codebase_health, [], cwd=repo)

    printed = json.loads(out or "{}")
    named = [key for key in ("unit_tests", "unit_seconds", "functions_tested")
             for line in err.splitlines() if key in line]
    assert (code, printed.get("unit_tests"), "unit_seconds" in printed,
            printed.get("functions_tested", "left out"), named) == (0, 1, True, "left out", ["functions_tested"])


@pytest.mark.process("git ls-files and a real go test run by the fast command, with coverage turned on through GOFLAGS")
def test_functions_tested_of_a_go_repository_counts_the_functions_the_fast_run_entered_from_any_package(
        tmp_path, run_cli):
    codebase_health = importlib.import_module("veri.codebase_health")
    repo = new_repo(tmp_path / "repo")
    files = {
        "CLAUDE.md": "veri: fast tests: `go test ./...`\n",
        "go.mod": "module example.test/m\n\ngo 1.21\n",
        "lib/lib.go": ("package lib\n\n"
                       "func Own() int {\n\treturn 1\n}\n\n"
                       "func FromOtherPackage() int {\n\treturn 2\n}\n\n"
                       "func Never() int {\n\treturn 3\n}\n"),
        "lib/lib_test.go": ('package lib\n\nimport "testing"\n\n'
                            "func TestOwn(t *testing.T) {\n\tOwn()\n}\n"),
        "app/app_test.go": ('package app\n\nimport (\n\t"testing"\n\n\t"example.test/m/lib"\n)\n\n'
                            "func TestOther(t *testing.T) {\n\tlib.FromOtherPackage()\n}\n"),
    }
    for name, text in files.items():
        (repo / name).parent.mkdir(parents=True, exist_ok=True)
        (repo / name).write_text(text)
    commit_all(repo, "module")

    code, out, _ = run_cli(codebase_health, [], cwd=repo)

    printed = json.loads(out or "{}")
    assert (code, printed.get("functions"), printed.get("functions_tested")) == (0, 3, 2)


@pytest.mark.process("git ls-files and two real go test runs joined by && in one fast command")
def test_functions_tested_of_a_go_repository_counts_the_functions_entered_in_either_of_two_go_test_runs_6694(
        tmp_path, run_cli):
    codebase_health = importlib.import_module("veri.codebase_health")
    repo = new_repo(tmp_path / "repo")
    files = {
        "CLAUDE.md": "veri: fast tests: `go test ./a && go test ./b`\n",
        "go.mod": "module example.test/m\n\ngo 1.21\n",
    }
    for package in ("a", "b"):
        files[f"{package}/{package}.go"] = f"package {package}\n\nfunc F() int {{\n\treturn 1\n}}\n"
        files[f"{package}/{package}_test.go"] = (f'package {package}\n\nimport "testing"\n\n'
                                                 "func TestF(t *testing.T) {\n\tF()\n}\n")
    for name, text in files.items():
        (repo / name).parent.mkdir(parents=True, exist_ok=True)
        (repo / name).write_text(text)
    commit_all(repo, "module")

    code, out, _ = run_cli(codebase_health, [], cwd=repo)

    printed = json.loads(out or "{}")
    assert (code, printed.get("functions"), printed.get("functions_tested")) == (0, 2, 2)


@pytest.mark.process("git ls-files and two real go test runs joined by && in one fast command")
def test_functions_tested_of_a_go_repository_counts_a_function_entered_in_both_go_test_runs_once_6694(
        tmp_path, run_cli):
    codebase_health = importlib.import_module("veri.codebase_health")
    repo = new_repo(tmp_path / "repo")
    files = {
        "CLAUDE.md": "veri: fast tests: `go test ./a && go test ./b`\n",
        "go.mod": "module example.test/m\n\ngo 1.21\n",
        "a/a.go": "package a\n\nfunc F() int {\n\treturn 1\n}\n",
        "a/a_test.go": 'package a\n\nimport "testing"\n\nfunc TestF(t *testing.T) {\n\tF()\n}\n',
        "b/b_test.go": ('package b\n\nimport (\n\t"testing"\n\n\t"example.test/m/a"\n)\n\n'
                        "func TestF(t *testing.T) {\n\ta.F()\n}\n"),
    }
    for name, text in files.items():
        (repo / name).parent.mkdir(parents=True, exist_ok=True)
        (repo / name).write_text(text)
    commit_all(repo, "module")

    code, out, _ = run_cli(codebase_health, [], cwd=repo)

    printed = json.loads(out or "{}")
    assert (code, printed.get("functions"), printed.get("functions_tested")) == (0, 1, 1)


@pytest.mark.process("git ls-files and a real go test run by the fast command, under the caller's own GOFLAGS")
def test_the_go_fast_run_keeps_the_tags_in_the_callers_goflags_beside_the_coverage_flags(
        tmp_path, run_cli, monkeypatch):
    codebase_health = importlib.import_module("veri.codebase_health")
    monkeypatch.setenv("GOFLAGS", "-tags=extra")
    repo = new_repo(tmp_path / "repo")
    files = {
        "CLAUDE.md": "veri: fast tests: `go test ./...`\n",
        "go.mod": "module example.test/m\n\ngo 1.21\n",
        "lib/lib.go": ("package lib\n\n"
                       "func Plain() int {\n\treturn 1\n}\n\n"
                       "func Tagged() int {\n\treturn 2\n}\n"),
        "lib/lib_test.go": ('package lib\n\nimport "testing"\n\n'
                            "func TestPlain(t *testing.T) {\n\tPlain()\n}\n"),
        "lib/tagged_test.go": ('//go:build extra\n\npackage lib\n\nimport "testing"\n\n'
                               "func TestTagged(t *testing.T) {\n\tTagged()\n}\n"),
    }
    for name, text in files.items():
        (repo / name).parent.mkdir(parents=True, exist_ok=True)
        (repo / name).write_text(text)
    commit_all(repo, "module")

    code, out, _ = run_cli(codebase_health, [], cwd=repo)

    printed = json.loads(out or "{}")
    assert (code, printed.get("functions"), printed.get("functions_tested")) == (0, 2, 2)


@pytest.mark.process("git ls-files and two real go test runs by the fast command, over one Go test cache")
def test_the_go_fast_run_is_never_answered_from_gos_test_cache(tmp_path, run_cli, monkeypatch):
    codebase_health = importlib.import_module("veri.codebase_health")
    monkeypatch.delenv("GOFLAGS", raising=False)
    repo = new_repo(tmp_path / "repo")
    runs = tmp_path / "runs"
    files = {
        "CLAUDE.md": "veri: fast tests: `go test ./...`\n",
        "go.mod": "module example.test/m\n\ngo 1.21\n",
        "lib/lib_test.go": ('package lib\n\nimport (\n\t"os"\n\t"testing"\n)\n\n'
                            "func TestAppends(t *testing.T) {\n"
                            f"\tf, err := os.OpenFile(`{runs}`, os.O_APPEND|os.O_CREATE|os.O_WRONLY, 0o600)\n"
                            "\tif err != nil {\n\t\tt.Fatal(err)\n\t}\n"
                            "\tdefer f.Close()\n"
                            '\tif _, err := f.WriteString("run\\n"); err != nil {\n\t\tt.Fatal(err)\n\t}\n'
                            "}\n"),
    }
    for name, text in files.items():
        (repo / name).parent.mkdir(parents=True, exist_ok=True)
        (repo / name).write_text(text)
    commit_all(repo, "module")

    codes = [run_cli(codebase_health, [], cwd=repo)[0] for _ in range(2)]

    assert (codes, runs.read_text() if runs.exists() else "") == ([0, 0], "run\nrun\n")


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


def tree_bytes(root):
    return {str(path.relative_to(root)): path.read_bytes() if path.is_file() else None
            for path in root.rglob("*") if path.relative_to(root).parts[0] != ".git"}


@pytest.mark.process("git ls-files and a whole measurement, its real test run and build, over a tree it must not touch")
@pytest.mark.parametrize("language", ["python", "go"])
def test_a_whole_measurement_leaves_the_working_tree_as_it_was_ignored_and_untracked_files_included(
        tmp_path, run_cli, monkeypatch, request, language):
    monkeypatch.setitem(STARTS_PYTEST_EXEMPT, f"test_codebase_health_process.py::{request.node.name}",
                        "codebase_health.py runs the measured repository's tests with pytest")
    codebase_health = importlib.import_module("veri.codebase_health")
    for name in ("PYTHONDONTWRITEBYTECODE", "PYTHONPYCACHEPREFIX", "PYTEST_ADDOPTS", "GOFLAGS"):
        monkeypatch.delenv(name, raising=False)
    repo = new_repo(tmp_path / "repo")
    sources = {
        "python": {
            "CLAUDE.md": "veri: fast tests: `python3 -m pytest`\n",
            "worked.py": "def called():\n    return 1\n",
            "test_cases.py": "import worked\n\n\ndef test_calls_one():\n    assert worked.called() == 1\n",
        },
        "go": {
            "CLAUDE.md": "veri: fast tests: `go test ./...`\n",
            "go.mod": "module example.test/m\n\ngo 1.21\n",
            "lib/lib.go": "package lib\n\nfunc Own() int {\n\treturn 1\n}\n",
            "lib/lib_test.go": 'package lib\n\nimport "testing"\n\nfunc TestOwn(t *testing.T) {\n\tOwn()\n}\n',
            "cmd/one/main.go": "package main\n\nfunc main() {}\n",
        },
    }[language]
    for name, text in {**sources, ".gitignore": "ignored/\n"}.items():
        (repo / name).parent.mkdir(parents=True, exist_ok=True)
        (repo / name).write_text(text)
    commit_all(repo, "tree")
    (repo / "ignored").mkdir()
    (repo / "ignored" / "kept.bin").write_bytes(b"\x00ignored")
    (repo / "untracked.txt").write_text("untracked\n")
    before = tree_bytes(repo)

    code, _, _ = run_cli(codebase_health, [], cwd=repo)

    after = tree_bytes(repo)
    changed = sorted(name for name in before.keys() | after.keys() if before.get(name, "absent") != after.get(name, "absent"))
    assert (code, changed) == (0, [])


def ran_within(args, cwd, seconds):
    ran = subprocess.Popen(args, cwd=cwd, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True,
                           start_new_session=True)
    try:
        out, _ = ran.communicate(timeout=seconds)
        return ran.returncode, out
    except subprocess.TimeoutExpired:
        return f"still running after {seconds} s", ""
    finally:
        try:
            os.killpg(ran.pid, signal.SIGKILL)
        except (ProcessLookupError, PermissionError):
            pass
        ran.communicate()


@pytest.mark.process("codebase-health.sh itself over a real pytest-xdist run whose test makes builtins.open raise")
def test_the_measurement_ends_and_counts_a_call_made_while_a_test_makes_builtins_open_raise_6804(
        tmp_path, monkeypatch, request):
    monkeypatch.setitem(STARTS_PYTEST_EXEMPT, f"test_codebase_health_process.py::{request.node.name}",
                        "codebase_health.py runs the measured repository's tests with pytest")
    repo = new_repo(tmp_path / "repo")
    (repo / "CLAUDE.md").write_text("veri: fast tests: `python3 -m pytest -q -n 2`\n")
    (repo / "m.py").write_text("def called(a=1):\n    return a\n\n\ndef never_called(b=2):\n    return b\n")
    (repo / "test_cases.py").write_text(
        "import builtins\n\n"
        "import m\n\n\n"
        "def test_open_fails(monkeypatch):\n"
        "    def refuse(*a, **k):\n"
        '        raise PermissionError("no")\n'
        '    monkeypatch.setattr(builtins, "open", refuse)\n'
        "    m.called()\n\n\n"
        "def test_passes():\n"
        "    pass\n")
    commit_all(repo, "cases")
    script = Path(__file__).resolve().parents[2] / "codebase-health.sh"

    code, out = ran_within(["sh", str(script)], repo, 60)

    printed = json.loads(out or "{}")
    assert (code, printed.get("functions"), printed.get("functions_tested"), printed.get("unit_tests")) == (0, 2, 1, 2)


@pytest.mark.process("codebase-health.sh itself over a real pytest-xdist run whose test lists what builtins.open is asked for")
def test_a_test_that_lists_what_builtins_open_is_asked_for_sees_only_the_repositorys_own_files_6804(
        tmp_path, monkeypatch, request):
    monkeypatch.setitem(STARTS_PYTEST_EXEMPT, f"test_codebase_health_process.py::{request.node.name}",
                        "codebase_health.py runs the measured repository's tests with pytest")
    listing = tmp_path / "listing"
    repo = new_repo(tmp_path / "repo")
    (repo / "CLAUDE.md").write_text("veri: fast tests: `python3 -m pytest -q -n 2`\n")
    (repo / "own.txt").write_text("own\n")
    (repo / "m.py").write_text('def called(path="own.txt"):\n    with open(path) as own:\n        return own.read()\n')
    (repo / "test_cases.py").write_text(
        "import builtins\n"
        "import json\n\n"
        "import m\n\n\n"
        "def test_lists_the_opened_files(monkeypatch):\n"
        "    real, opened = builtins.open, []\n\n"
        "    def listed(file, *a, **k):\n"
        "        opened.append(str(file))\n"
        "        return real(file, *a, **k)\n"
        '    monkeypatch.setattr(builtins, "open", listed)\n'
        "    m.called()\n"
        "    monkeypatch.undo()\n"
        f'    with real({str(listing)!r}, "a") as out:\n'
        '        out.write(json.dumps(opened) + "\\n")\n')
    commit_all(repo, "cases")
    script = Path(__file__).resolve().parents[2] / "codebase-health.sh"

    code, out = ran_within(["sh", str(script)], repo, 60)

    printed = json.loads(out or "{}")
    listed = {line for line in listing.read_text().splitlines()} if listing.exists() else set()
    assert (code, printed.get("functions_tested"), listed) == (0, 1, {'["own.txt"]'})


@pytest.mark.process("codebase-health.sh itself over a real pytest run whose test makes json.dumps and os.path.realpath raise")
def test_the_measurement_counts_a_call_made_while_a_test_makes_json_dumps_and_os_path_realpath_raise_6804(
        tmp_path, monkeypatch, request):
    monkeypatch.setitem(STARTS_PYTEST_EXEMPT, f"test_codebase_health_process.py::{request.node.name}",
                        "codebase_health.py runs the measured repository's tests with pytest")
    repo = new_repo(tmp_path / "repo")
    (repo / "CLAUDE.md").write_text("veri: fast tests: `python3 -m pytest -q`\n")
    (repo / "m.py").write_text("def called(a=1):\n    return a\n\n\ndef never_called(b=2):\n    return b\n")
    (repo / "test_cases.py").write_text(
        "import json\n"
        "import os\n\n"
        "import m\n\n\n"
        "def test_dumps_and_realpath_fail(monkeypatch):\n"
        "    def refuse(*a, **k):\n"
        '        raise PermissionError("no")\n'
        '    monkeypatch.setattr(json, "dumps", refuse)\n'
        '    monkeypatch.setattr(os.path, "realpath", refuse)\n'
        "    m.called()\n")
    commit_all(repo, "cases")
    script = Path(__file__).resolve().parents[2] / "codebase-health.sh"

    code, out = ran_within(["sh", str(script)], repo, 60)

    printed = json.loads(out or "{}")
    assert (code, printed.get("functions"), printed.get("functions_tested"), printed.get("unit_tests")) == (0, 2, 1, 1)
