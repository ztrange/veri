"""Medium cases for veri/mutation_parity.py: rows mutating a veri module, judged by pytest and a declared runner started for real."""
import difflib
import importlib
import os
import subprocess
import time

import pytest

from mutation_parity_process_support import MODULE

PYTEST_SUITE = """import sys
sys.path.insert(0, "skills/tdd/scripts/veri")
import gate


def test_old():
    assert gate.code() == 2


def test_kept():
    assert gate.code() == 2


def test_unrelated():
    assert True
"""


@pytest.mark.process("pytest and python3 started by pytest() and node_fails(), importing a veri module under a same-size mutation reverted within the second")
def test_1501_pytest_suite_row_leaves_no_mutated_bytecode_and_unmutated_runs_read_current_source(tmp_path, monkeypatch, run_cli):
    for name in ("PYTHONDONTWRITEBYTECODE", "PYTHONPYCACHEPREFIX"):
        monkeypatch.delenv(name, raising=False)
    source = tmp_path / MODULE
    source.parent.mkdir(parents=True)
    source.write_text("def code():\n    return 2\n")
    aged = time.time() - 30
    os.utime(source, (aged, aged))
    suite = tmp_path / "checks" / "test_gate.py"
    suite.parent.mkdir()
    suite.write_text(PYTEST_SUITE)
    mutated = source.read_text().replace("return 2", "return 1")
    patch = tmp_path / "gate.patch"
    patch.write_text("".join(difflib.unified_diff(
        source.read_text().splitlines(True), mutated.splitlines(True), "a/" + MODULE, "b/" + MODULE)))
    table = tmp_path / "pairs.tsv"
    table.write_text("\t".join(["checks/test_gate.py", "checks/test_gate.py::test_old", "redundant",
                                "checks/test_gate.py::test_kept", str(patch)]) + "\n")
    importlib.invalidate_caches()
    mutation_parity = importlib.import_module("veri.mutation_parity")
    leg_python = mutation_parity.venv_python()
    interpreter = tmp_path / "interp"
    interpreter.write_text('#!/bin/sh\nexec "%s" "$@"\n' % leg_python)
    interpreter.chmod(0o755)
    monkeypatch.setattr(mutation_parity, "venv_python", lambda: str(interpreter))

    code, out, err = run_cli(mutation_parity, [str(table)], cwd=tmp_path)

    leftover = sorted(str(p.relative_to(tmp_path)) for p in tmp_path.rglob("gate.*.pyc"))
    after = subprocess.run([leg_python, "-c", "import sys; sys.path.insert(0, 'skills/tdd/scripts/veri'); import gate; print(gate.code())"],
                           cwd=tmp_path, capture_output=True, text=True, stdin=subprocess.DEVNULL)
    assert (code, out.strip().endswith("proven"), leftover, after.stdout.strip()) == (0, True, [], "2"), (
        "exit=%s stdout=%r stderr=%r; bytecode left %r; module imported after the tool exits answers %r, want '2'"
        % (code, out, err, leftover, after.stdout.strip()))


UNCAUGHT_SUITE = PYTEST_SUITE.replace("def test_kept():\n    assert gate.code() == 2", "def test_kept():\n    assert True")


@pytest.mark.process("pytest and python3 started by pytest() and node_fails(), applying a mutation only the old case notices")
def test_1808_unproven_row_names_the_old_case_on_stderr_as_a_missing_test_and_leaves_stdout_unchanged(tmp_path, monkeypatch, run_cli):
    source = tmp_path / MODULE
    source.parent.mkdir(parents=True)
    source.write_text("def code():\n    return 2\n")
    suite = tmp_path / "checks" / "test_gate.py"
    suite.parent.mkdir()
    suite.write_text(UNCAUGHT_SUITE)
    mutated = source.read_text().replace("return 2", "return 1")
    patch = tmp_path / "gate.patch"
    patch.write_text("".join(difflib.unified_diff(
        source.read_text().splitlines(True), mutated.splitlines(True), "a/" + MODULE, "b/" + MODULE)))
    row = ["checks/test_gate.py", "checks/test_gate.py::test_old", "redundant",
           "checks/test_gate.py::test_kept", str(patch)]
    table = tmp_path / "pairs.tsv"
    table.write_text("\t".join(row) + "\n")
    importlib.invalidate_caches()
    mutation_parity = importlib.import_module("veri.mutation_parity")
    interpreter = tmp_path / "interp"
    interpreter.write_text('#!/bin/sh\nexec "%s" "$@"\n' % mutation_parity.venv_python())
    interpreter.chmod(0o755)
    monkeypatch.setattr(mutation_parity, "venv_python", lambda: str(interpreter))

    code, out, err = run_cli(mutation_parity, [str(table)], cwd=tmp_path)

    want = "UNPINNED: checks/test_gate.py::test_old: no kept case fails when its mutation is applied\n"
    assert (code, out, err) == (
        1, "\t".join([row[1], row[3], row[4], "unproven"]) + "\n", want)


@pytest.mark.process("pytest and python3 started by pytest() and node_fails(), for a .py suite row")
def test_1843_pytest_suite_row_is_still_judged_by_the_pytest_runner_and_gets_a_verdict(tmp_path, monkeypatch, run_cli):
    source = tmp_path / MODULE
    source.parent.mkdir(parents=True)
    source.write_text("def code():\n    return 2\n")
    suite = tmp_path / "checks" / "test_gate.py"
    suite.parent.mkdir()
    suite.write_text(PYTEST_SUITE)
    mutated = source.read_text().replace("return 2", "return 1")
    patch = tmp_path / "gate.patch"
    patch.write_text("".join(difflib.unified_diff(
        source.read_text().splitlines(True), mutated.splitlines(True), "a/" + MODULE, "b/" + MODULE)))
    table = tmp_path / "pairs.tsv"
    table.write_text("\t".join(["checks/test_gate.py", "checks/test_gate.py::test_old", "redundant",
                                "checks/test_gate.py::test_kept", str(patch)]) + "\n")
    importlib.invalidate_caches()
    mutation_parity = importlib.import_module("veri.mutation_parity")
    interpreter = tmp_path / "interp"
    interpreter.write_text('#!/bin/sh\nexec "%s" "$@"\n' % mutation_parity.venv_python())
    interpreter.chmod(0o755)
    monkeypatch.setattr(mutation_parity, "venv_python", lambda: str(interpreter))

    code, out, err = run_cli(mutation_parity, [str(table)], cwd=tmp_path)

    assert (code, out.strip().endswith("proven")) == (0, True), (
        "exit=%s stdout=%r stderr=%r; want exit 0 and a proven verdict for a pytest suite row" % (code, out, err))


@pytest.mark.process("pytest and python3 started by pytest() and node_fails(), run with a VERI_* tunable set in the caller")
def test_1667_pytest_case_row_sees_no_veri_or_claude_variable_from_the_caller_except_veri_venv(tmp_path, monkeypatch, run_cli):
    monkeypatch.delenv("VERI_POLL", raising=False)
    monkeypatch.setenv("VERI_MODEL_REVISE", "opus")
    monkeypatch.setenv("CLAUDE_BIN", "/nonexistent")
    source = tmp_path / MODULE
    source.parent.mkdir(parents=True)
    source.write_text("def code():\n    return 2\n")
    suite = tmp_path / "checks" / "test_gate.py"
    suite.parent.mkdir()
    leak = ("import os\n\n\ndef leaked():\n"
            "    return sorted(k for k in os.environ if k.startswith(('VERI_', 'CLAUDE_')) and k != 'VERI_VENV')\n\n\n")
    guarded = PYTEST_SUITE.replace("\n\ndef test_old", "\n\n" + leak.rstrip("\n") + "\n\n\ndef test_old", 1)
    guarded = guarded.replace("    assert gate.code() == 2", "    assert leaked() == []\n    assert gate.code() == 2")
    assert guarded.count("assert leaked() == []") == 2
    suite.write_text(guarded)
    mutated = source.read_text().replace("return 2", "return 1")
    patch = tmp_path / "gate.patch"
    patch.write_text("".join(difflib.unified_diff(
        source.read_text().splitlines(True), mutated.splitlines(True), "a/" + MODULE, "b/" + MODULE)))
    table = tmp_path / "pairs.tsv"
    table.write_text("\t".join(["checks/test_gate.py", "checks/test_gate.py::test_old", "redundant",
                                "checks/test_gate.py::test_kept", str(patch)]) + "\n")
    importlib.invalidate_caches()
    mutation_parity = importlib.import_module("veri.mutation_parity")
    interpreter = tmp_path / "interp"
    interpreter.write_text('#!/bin/sh\nexec "%s" "$@"\n' % mutation_parity.venv_python())
    interpreter.chmod(0o755)
    monkeypatch.setattr(mutation_parity, "venv_python", lambda: str(interpreter))

    code, out, err = run_cli(mutation_parity, [str(table)], cwd=tmp_path)

    assert (code, out.strip().endswith("proven")) == (0, True), (
        "exit=%s stdout=%r stderr=%r; want the unmutated pytest run to see no VERI_*/CLAUDE_* variable" % (code, out, err))


FAILING_OLD_SUITE = PYTEST_SUITE.replace("def test_old():\n    assert gate.code() == 2", "def test_old():\n    assert gate.code() == 3")


@pytest.mark.process("pytest and python3 started by pytest() and node_fails(), for a row whose old case already fails unmutated")
def test_1667_row_whose_unmutated_suite_already_fails_is_unproven_with_no_missing_test_line(tmp_path, monkeypatch, run_cli):
    source = tmp_path / MODULE
    source.parent.mkdir(parents=True)
    source.write_text("def code():\n    return 2\n")
    suite = tmp_path / "checks" / "test_gate.py"
    suite.parent.mkdir()
    suite.write_text(FAILING_OLD_SUITE)
    mutated = source.read_text().replace("return 2", "return 1")
    patch = tmp_path / "gate.patch"
    patch.write_text("".join(difflib.unified_diff(
        source.read_text().splitlines(True), mutated.splitlines(True), "a/" + MODULE, "b/" + MODULE)))
    row = ["checks/test_gate.py", "checks/test_gate.py::test_old", "redundant",
           "checks/test_gate.py::test_kept", str(patch)]
    table = tmp_path / "pairs.tsv"
    table.write_text("\t".join(row) + "\n")
    importlib.invalidate_caches()
    mutation_parity = importlib.import_module("veri.mutation_parity")
    interpreter = tmp_path / "interp"
    interpreter.write_text('#!/bin/sh\nexec "%s" "$@"\n' % mutation_parity.venv_python())
    interpreter.chmod(0o755)
    monkeypatch.setattr(mutation_parity, "venv_python", lambda: str(interpreter))

    code, out, err = run_cli(mutation_parity, [str(table)], cwd=tmp_path)

    assert (code, out, err) == (
        1, "\t".join([row[1], row[3], row[4], "unproven"]) + "\n",
        "already failing unmutated: old case checks/test_gate.py::test_old\n")


RUNNER_SUITE = """import sys
sys.path.insert(0, "skills/tdd/scripts/veri")
import gate


def check():
    if gate.code() != 2:
        print("FAIL - old case")
        return False
    return True


def test_old():
    check()


if __name__ == "__main__":
    sys.exit(0 if check() else 1)
"""


@pytest.mark.process("pytest and a real runner script started through sh -c, for a .py suite whose failing check pytest cannot see")
def test_5933_py_suite_pytest_sees_passing_under_the_mutation_is_proven_by_the_declared_one_test_file_command(tmp_path, monkeypatch, run_cli):
    source = tmp_path / MODULE
    source.parent.mkdir(parents=True)
    source.write_text("def code():\n    return 2\n")
    suite = tmp_path / "checks" / "gate_suite.py"
    suite.parent.mkdir()
    suite.write_text(RUNNER_SUITE)
    (tmp_path / "CLAUDE.md").write_text('veri: one test file: python3 "$1"\n')
    mutated = source.read_text().replace("return 2", "return 1")
    patch = tmp_path / "gate.patch"
    patch.write_text("".join(difflib.unified_diff(
        source.read_text().splitlines(True), mutated.splitlines(True), "a/" + MODULE, "b/" + MODULE)))
    row = ["checks/gate_suite.py", "checks/gate_suite.py::test_old", "redundant",
           "checks/gate_suite.py::test_old", str(patch)]
    table = tmp_path / "pairs.tsv"
    table.write_text("\t".join(row) + "\n")
    importlib.invalidate_caches()
    mutation_parity = importlib.import_module("veri.mutation_parity")
    interpreter = tmp_path / "interp"
    interpreter.write_text('#!/bin/sh\nexec "%s" "$@"\n' % mutation_parity.venv_python())
    interpreter.chmod(0o755)
    monkeypatch.setattr(mutation_parity, "venv_python", lambda: str(interpreter))

    code, out, err = run_cli(mutation_parity, [str(table)], cwd=tmp_path)

    assert (code, out.strip().split("\t")[-1]) == (0, "proven"), (
        "exit=%s stdout=%r stderr=%r; want exit 0 and proven from the file-level runner" % (code, out, err))


FORGIVING_SUITE = RUNNER_SUITE.replace("sys.exit(0 if check() else 1)", "check()\n    sys.exit(0)")


@pytest.mark.process("pytest and a real runner script started through sh -c, for a .py suite whose runner exits zero under the mutation")
def test_5933_py_suite_whose_declared_runner_exits_zero_under_the_mutation_is_owed(tmp_path, monkeypatch, run_cli):
    source = tmp_path / MODULE
    source.parent.mkdir(parents=True)
    source.write_text("def code():\n    return 2\n")
    suite = tmp_path / "checks" / "gate_suite.py"
    suite.parent.mkdir()
    suite.write_text(FORGIVING_SUITE)
    (tmp_path / "CLAUDE.md").write_text('veri: one test file: python3 "$1"\n')
    mutated = source.read_text().replace("return 2", "return 1")
    patch = tmp_path / "gate.patch"
    patch.write_text("".join(difflib.unified_diff(
        source.read_text().splitlines(True), mutated.splitlines(True), "a/" + MODULE, "b/" + MODULE)))
    row = ["checks/gate_suite.py", "checks/gate_suite.py::test_old", "redundant",
           "checks/gate_suite.py::test_old", str(patch)]
    table = tmp_path / "pairs.tsv"
    table.write_text("\t".join(row) + "\n")
    importlib.invalidate_caches()
    mutation_parity = importlib.import_module("veri.mutation_parity")
    interpreter = tmp_path / "interp"
    interpreter.write_text('#!/bin/sh\nexec "%s" "$@"\n' % mutation_parity.venv_python())
    interpreter.chmod(0o755)
    monkeypatch.setattr(mutation_parity, "venv_python", lambda: str(interpreter))

    code, out, err = run_cli(mutation_parity, [str(table)], cwd=tmp_path)

    assert (code, out.strip().split("\t")[-1]) == (1, "owed"), (
        "exit=%s stdout=%r stderr=%r; want exit 1 and owed from the file-level runner" % (code, out, err))


@pytest.mark.process("pytest started for a .py suite whose failing check pytest cannot see, in a repo declaring no one-test-file command")
def test_5933_py_suite_pytest_sees_passing_with_no_declared_one_test_file_command_is_owed(tmp_path, monkeypatch, run_cli):
    source = tmp_path / MODULE
    source.parent.mkdir(parents=True)
    source.write_text("def code():\n    return 2\n")
    suite = tmp_path / "checks" / "gate_suite.py"
    suite.parent.mkdir()
    suite.write_text(RUNNER_SUITE)
    mutated = source.read_text().replace("return 2", "return 1")
    patch = tmp_path / "gate.patch"
    patch.write_text("".join(difflib.unified_diff(
        source.read_text().splitlines(True), mutated.splitlines(True), "a/" + MODULE, "b/" + MODULE)))
    row = ["checks/gate_suite.py", "checks/gate_suite.py::test_old", "redundant",
           "checks/gate_suite.py::test_old", str(patch)]
    table = tmp_path / "pairs.tsv"
    table.write_text("\t".join(row) + "\n")
    importlib.invalidate_caches()
    mutation_parity = importlib.import_module("veri.mutation_parity")
    interpreter = tmp_path / "interp"
    interpreter.write_text('#!/bin/sh\nexec "%s" "$@"\n' % mutation_parity.venv_python())
    interpreter.chmod(0o755)
    monkeypatch.setattr(mutation_parity, "venv_python", lambda: str(interpreter))

    code, out, err = run_cli(mutation_parity, [str(table)], cwd=tmp_path)

    assert (code, out.strip().split("\t")[-1]) == (1, "owed"), (
        "exit=%s stdout=%r stderr=%r; want exit 1 and owed with no declared runner" % (code, out, err))


BROKEN_SUITE = RUNNER_SUITE.replace("sys.exit(0 if check() else 1)", "check()\n    sys.exit(1)")


@pytest.mark.process("pytest and a real runner script started through sh -c, for a .py suite whose runner exits non-zero unmutated")
def test_5933_py_suite_whose_declared_runner_exits_nonzero_unmutated_is_unproven(tmp_path, monkeypatch, run_cli):
    source = tmp_path / MODULE
    source.parent.mkdir(parents=True)
    source.write_text("def code():\n    return 2\n")
    suite = tmp_path / "checks" / "gate_suite.py"
    suite.parent.mkdir()
    suite.write_text(BROKEN_SUITE)
    (tmp_path / "CLAUDE.md").write_text('veri: one test file: python3 "$1"\n')
    mutated = source.read_text().replace("return 2", "return 1")
    patch = tmp_path / "gate.patch"
    patch.write_text("".join(difflib.unified_diff(
        source.read_text().splitlines(True), mutated.splitlines(True), "a/" + MODULE, "b/" + MODULE)))
    row = ["checks/gate_suite.py", "checks/gate_suite.py::test_old", "redundant",
           "checks/gate_suite.py::test_old", str(patch)]
    table = tmp_path / "pairs.tsv"
    table.write_text("\t".join(row) + "\n")
    importlib.invalidate_caches()
    mutation_parity = importlib.import_module("veri.mutation_parity")
    interpreter = tmp_path / "interp"
    interpreter.write_text('#!/bin/sh\nexec "%s" "$@"\n' % mutation_parity.venv_python())
    interpreter.chmod(0o755)
    monkeypatch.setattr(mutation_parity, "venv_python", lambda: str(interpreter))

    code, out, err = run_cli(mutation_parity, [str(table)], cwd=tmp_path)

    assert (code, out.strip().split("\t")[-1]) == (1, "unproven"), (
        "exit=%s stdout=%r stderr=%r; want exit 1 and unproven from the file-level runner" % (code, out, err))
