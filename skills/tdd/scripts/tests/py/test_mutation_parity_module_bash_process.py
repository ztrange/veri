"""Medium cases for veri/mutation_parity.py: rows mutating a veri module, judged by a bash suite started for real."""
import difflib
import importlib
import os
import subprocess
import sys
import time

import pytest

from mutation_parity_process_support import MODULE

SUITE = """#!/bin/sh
cd "$(dirname "$0")/../skills/tdd/scripts/veri" || exit 2
pass=0; fail=0
if python3 -c 'import sys; sys.path.insert(0, "."); import gate; sys.exit(gate.code() != 2)'; then
  pass=2
else
  fail=2
  echo "FAIL - old case"
  echo "FAIL - kept case"
fi
pass=$((pass + 1))
echo "----"
echo "$pass passed, $fail failed"
[ "$fail" -eq 0 ]
"""


@pytest.mark.process("a bash suite and python3 started by failed_cases(), importing a veri module under a same-size mutation reverted within the second")
def test_1501_same_size_mutation_reverted_within_a_second_leaves_no_mutated_bytecode(tmp_path, monkeypatch, run_cli):
    for name in ("PYTHONDONTWRITEBYTECODE", "PYTHONPYCACHEPREFIX"):
        monkeypatch.delenv(name, raising=False)
    source = tmp_path / MODULE
    source.parent.mkdir(parents=True)
    source.write_text("def code():\n    return 2\n")
    aged = time.time() - 30
    os.utime(source, (aged, aged))
    suite = tmp_path / "checks" / "gate.sh"
    suite.parent.mkdir()
    suite.write_text(SUITE)
    suite.chmod(0o755)
    mutated = source.read_text().replace("return 2", "return 1")
    patch = tmp_path / "gate.patch"
    patch.write_text("".join(difflib.unified_diff(
        source.read_text().splitlines(True), mutated.splitlines(True), "a/" + MODULE, "b/" + MODULE)))
    table = tmp_path / "pairs.tsv"
    table.write_text("\t".join(["checks/gate.sh", "old case", "redundant", "kept case", str(patch)]) + "\n")
    importlib.invalidate_caches()
    mutation_parity = importlib.import_module("veri.mutation_parity")

    code, out, err = run_cli(mutation_parity, [str(table)], cwd=tmp_path)

    leftover = sorted(str(p.relative_to(tmp_path)) for p in tmp_path.rglob("gate.*.pyc"))
    after = subprocess.run([sys.executable, "-c", "import sys; sys.path.insert(0, 'skills/tdd/scripts/veri'); import gate; print(gate.code())"],
                           cwd=tmp_path, capture_output=True, text=True, stdin=subprocess.DEVNULL)
    assert (code, out.strip().endswith("proven"), leftover, after.stdout.strip()) == (0, True, [], "2"), (
        "exit=%s stdout=%r stderr=%r; bytecode left %r; module imported after the tool exits answers %r, want '2'"
        % (code, out, err, leftover, after.stdout.strip()))


@pytest.mark.process("a bash suite and python3 started by failed_cases(), whose old case name contains '::'")
def test_1843_bash_suite_row_whose_old_case_name_contains_double_colon_gets_a_verdict(tmp_path, monkeypatch, run_cli):
    source = tmp_path / MODULE
    source.parent.mkdir(parents=True)
    source.write_text("def code():\n    return 2\n")
    suite = tmp_path / "checks" / "gate.sh"
    suite.parent.mkdir()
    suite.write_text(SUITE.replace("old case", "gate::old case"))
    suite.chmod(0o755)
    mutated = source.read_text().replace("return 2", "return 1")
    patch = tmp_path / "gate.patch"
    patch.write_text("".join(difflib.unified_diff(
        source.read_text().splitlines(True), mutated.splitlines(True), "a/" + MODULE, "b/" + MODULE)))
    table = tmp_path / "pairs.tsv"
    table.write_text("\t".join(["checks/gate.sh", "gate::old case", "redundant", "kept case", str(patch)]) + "\n")
    importlib.invalidate_caches()
    mutation_parity = importlib.import_module("veri.mutation_parity")

    code, out, err = run_cli(mutation_parity, [str(table)], cwd=tmp_path)

    assert (code, out.strip().endswith("proven")) == (0, True), (
        "exit=%s stdout=%r stderr=%r; want exit 0 and a proven verdict for a bash suite row" % (code, out, err))


@pytest.mark.process("a bash suite and python3 started by failed_cases(), run with a VERI_* tunable set in the caller")
def test_1667_bash_suite_row_sees_no_veri_or_claude_variable_from_the_caller_except_veri_venv(tmp_path, monkeypatch, run_cli):
    monkeypatch.delenv("VERI_POLL", raising=False)
    monkeypatch.setenv("VERI_MODEL_REVISE", "opus")
    monkeypatch.setenv("CLAUDE_BIN", "/nonexistent")
    monkeypatch.setenv("VERI_VENV", str(tmp_path / "venv"))
    source = tmp_path / MODULE
    source.parent.mkdir(parents=True)
    source.write_text("def code():\n    return 2\n")
    suite = tmp_path / "checks" / "gate.sh"
    suite.parent.mkdir()
    guarded = SUITE.replace("if python3 -c", "if ! env | grep -v '^VERI_VENV=' | grep -q -E '^(VERI|CLAUDE)_' && python3 -c")
    assert guarded != SUITE
    suite.write_text(guarded)
    suite.chmod(0o755)
    mutated = source.read_text().replace("return 2", "return 1")
    patch = tmp_path / "gate.patch"
    patch.write_text("".join(difflib.unified_diff(
        source.read_text().splitlines(True), mutated.splitlines(True), "a/" + MODULE, "b/" + MODULE)))
    table = tmp_path / "pairs.tsv"
    table.write_text("\t".join(["checks/gate.sh", "old case", "redundant", "kept case", str(patch)]) + "\n")
    importlib.invalidate_caches()
    mutation_parity = importlib.import_module("veri.mutation_parity")

    code, out, err = run_cli(mutation_parity, [str(table)], cwd=tmp_path)

    assert (code, out.strip().endswith("proven")) == (0, True), (
        "exit=%s stdout=%r stderr=%r; want the unmutated run to see no VERI_*/CLAUDE_* variable" % (code, out, err))


@pytest.mark.process("a bash suite and python3 started by failed_cases(), one proven and one owed row, run with a VERI_* tunable set in the caller")
def test_1667_proven_row_still_reports_proven_and_an_owed_row_still_exits_1_with_a_tunable_set(tmp_path, monkeypatch, run_cli):
    monkeypatch.setenv("VERI_MODEL_REVISE", "opus")
    source = tmp_path / MODULE
    source.parent.mkdir(parents=True)
    source.write_text("def code():\n    return 2\n")
    suite = tmp_path / "checks" / "gate.sh"
    suite.parent.mkdir()
    suite.write_text(SUITE)
    suite.chmod(0o755)
    mutated = source.read_text().replace("return 2", "return 1")
    patch = tmp_path / "gate.patch"
    patch.write_text("".join(difflib.unified_diff(
        source.read_text().splitlines(True), mutated.splitlines(True), "a/" + MODULE, "b/" + MODULE)))
    proven = ["checks/gate.sh", "old case", "redundant", "kept case", str(patch)]
    owed = ["checks/gate.sh", "never failing case", "redundant", "kept case", str(patch)]
    table = tmp_path / "pairs.tsv"
    table.write_text("\t".join(proven) + "\n" + "\t".join(owed) + "\n")
    importlib.invalidate_caches()
    mutation_parity = importlib.import_module("veri.mutation_parity")

    code, out, err = run_cli(mutation_parity, [str(table)], cwd=tmp_path)

    want = "\t".join([proven[1], proven[3], proven[4], "proven"]) + "\n" + "\t".join([owed[1], owed[3], owed[4], "owed"]) + "\n"
    assert (code, out) == (1, want), "exit=%s stdout=%r stderr=%r" % (code, out, err)
