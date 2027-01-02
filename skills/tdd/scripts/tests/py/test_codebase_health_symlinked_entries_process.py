"""Cases for the entries that record called functions: matched through a symbolic link, made once a function."""
import importlib
import json
import os
import subprocess
import sys

import pytest

from conftest import STARTS_PYTEST_EXEMPT
from repo_builder import commit_all, new_repo


@pytest.fixture(autouse=True)
def python3_with_the_test_tools(monkeypatch):
    monkeypatch.setenv("PATH", f"{os.path.dirname(sys.executable)}{os.pathsep}{os.environ['PATH']}")


@pytest.mark.process("git ls-files and a real pytest run by the fast command, importing through a symbolic link")
def test_functions_tested_counts_a_called_function_with_a_lambda_default_imported_through_a_symlinked_folder_6694(
        tmp_path, run_cli, monkeypatch, request):
    monkeypatch.setitem(STARTS_PYTEST_EXEMPT, f"{os.path.basename(__file__)}::{request.node.name}",
                        "codebase_health.py runs the measured repository's tests with pytest")
    codebase_health = importlib.import_module("veri.codebase_health")
    repo = new_repo(tmp_path / "repo")
    (repo / "CLAUDE.md").write_text("veri: fast tests: `python3 -m pytest`\n")
    (repo / "lib").mkdir()
    (repo / "lib" / "shapes.py").write_text(
        "# below line 1\ndef called(a=(lambda: 0)()): return a\ndef never(a=(lambda: 0)()): return a\n")
    (repo / "other").mkdir()
    (repo / "other" / "shapes.py").write_text("# below line 1\ndef called(a=(lambda: 0)()): return a\n")
    (repo / "alias").symlink_to("lib")
    (repo / "test_cases.py").write_text(
        "import os\nimport sys\n\n"
        'sys.path.insert(0, os.path.join(os.path.dirname(__file__), "alias"))\n'
        "import shapes\n\n\n"
        "def test_calls_one():\n"
        "    assert os.path.islink(os.path.dirname(shapes.__file__)) and shapes.called() == 0\n")
    commit_all(repo, "cases")

    code, out, err = run_cli(codebase_health, [], cwd=repo)

    printed = json.loads(out or "{}")
    assert (code, printed.get("functions"), printed.get("functions_tested")) == (0, 3, 1), err


@pytest.mark.process("a real python3 that loads the defaults recorder, whose hook is a monitoring tool of its whole process")
def test_the_defaults_recorder_is_hooked_once_for_each_function_however_often_it_is_called_6694(tmp_path):
    python_coverage = importlib.import_module("veri.python_coverage")
    recorder = python_coverage.DEFAULTS_PLUGIN
    environment = python_coverage.install_recorders(
        str(tmp_path), None, {recorder: python_coverage.DEFAULTS_RECORDER})
    (tmp_path / "calls_each_thrice.py").write_text(
        "import json\n"
        "import sys\n\n"
        f"import {recorder} as recorder\n\n\n"
        "def first():\n    pass\n\n\n"
        "def second():\n    pass\n\n\n"
        "hooked = []\n\n\n"
        "def spy(code, offset):\n"
        "    if code in (first.__code__, second.__code__):\n"
        "        hooked.append(code.co_name)\n"
        "    return record(code, offset)\n\n\n"
        "events = sys.monitoring.events\n"
        "record = sys.monitoring.register_callback(recorder.TOOL, events.PY_START, None)\n"
        "sys.monitoring.register_callback(recorder.TOOL, events.PY_START, spy)\n"
        "for function in (first, second) * 3:\n"
        "    function()\n"
        "json.dump(hooked, sys.stdout)\n")

    ran = subprocess.run([sys.executable, "calls_each_thrice.py"], cwd=tmp_path,
                         env={**os.environ, **environment}, capture_output=True, text=True)

    assert ran.returncode == 0, ran.stderr
    recorded = [name for _, _, name in map(json.loads, (tmp_path / "entries").read_text().splitlines())
                if name in ("first", "second")]
    assert (json.loads(ran.stdout), recorded) == (["first", "second"], ["first", "second"])
