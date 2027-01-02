"""In-process cases for veri/replacement_proof.py: which of the group's own cases a row is run against."""
import importlib
import json
import subprocess

import pytest

from replacement_proof_support import MIGRATE_OPEN, REPLACEMENT_DONE, SEAM_DONE, make_fed_commits


@pytest.fixture
def fed_commits(fed_commits, fake_processes, tmp_path):
    return make_fed_commits(fed_commits, fake_processes, tmp_path)


def test_6324_row_only_a_pin_goes_red_on_survives_when_the_pin_shares_the_pytest_file(
    tmp_path, run_cli, fed_commits, monkeypatch
):
    replacement_proof = importlib.import_module("veri.replacement_proof")
    catches = {"test_new": {1, 3, 4, 5}, "test_pin": {2}}
    file = "tests/test_component.py"

    def probe(row, command):
        ran = [case for case in catches if file in command or f"{file}::{case}" in command]
        return "red" if any(int(row[1].split()[1]) in catches[case] for case in ran) else "survived"

    monkeypatch.setattr(importlib.import_module("surround_mutants"), "probe", probe)
    repo = fed_commits(branch="tdd/7-x")
    records = tmp_path / ".tdd"
    records.mkdir()
    (tmp_path / "tests").mkdir()
    (tmp_path / "CLAUDE.md").write_text("veri: one test file: pytest \"$1\"\n", encoding="utf-8")
    ledger = records / "issue-7.md"
    seam_open = SEAM_DONE.replace("[x]", "[ ]").split(" ⟂ ")[0] + "\n"
    replacement_open = REPLACEMENT_DONE.replace("[x]", "[ ]")
    ledger.write_text(seam_open + replacement_open + MIGRATE_OPEN, encoding="utf-8")
    repo.add("CLAUDE.md", ".tdd/issue-7.md")
    repo.commit("plan")
    pin = "def test_pin():\n    assert f2() == 2\n"
    (tmp_path / file).write_text(pin, encoding="utf-8")
    ledger.write_text(SEAM_DONE + replacement_open + MIGRATE_OPEN, encoding="utf-8")
    repo.add(file, ".tdd/issue-7.md")
    repo.commit("test: pin the region")
    (tmp_path / "component.py").write_text(
        "".join(f"def f{number}():\n    return {number}\n" for number in range(1, 6)), encoding="utf-8")
    (tmp_path / file).write_text(pin + "\n\ndef test_new():\n    assert f1() == 1\n", encoding="utf-8")
    ledger.write_text(SEAM_DONE + REPLACEMENT_DONE + MIGRATE_OPEN, encoding="utf-8")
    repo.add("component.py", file, ".tdd/issue-7.md")
    repo.commit("feat: the new component reads a plan")
    (records / "issue-7-preflight").write_text(f"worktree={tmp_path}\n", encoding="utf-8")
    report = {"type": "result",
              "result": "".join(f"MUTANT: component.py | return {number} | return None\n" for number in range(1, 6))}
    (records / "develop-breaks.out").write_text(json.dumps(report) + "\n", encoding="utf-8")

    code, out, _ = run_cli(replacement_proof, ["7"], cwd=tmp_path)

    assert (code, [line for line in out.splitlines() if line.endswith(" survived")]) == (
        1, ["component.py | return 2 | return None survived"])


def test_6324_case_a_replacement_commit_added_that_is_gone_at_head_is_not_run_and_rows_red_on_the_rest_exit_0(
    tmp_path, run_cli, fed_commits, monkeypatch
):
    replacement_proof = importlib.import_module("veri.replacement_proof")
    file = "tests/test_component.py"
    kept = "def test_kept():\n    assert f1() == 1\n"

    def probe(row, command):
        ids = [argument for argument in command if argument.startswith(f"{file}::")]
        return "red" if ids == [f"{file}::test_kept"] else "no-answer"

    monkeypatch.setattr(importlib.import_module("surround_mutants"), "probe", probe)
    repo = fed_commits(branch="tdd/7-x")
    records = tmp_path / ".tdd"
    records.mkdir()
    (tmp_path / "tests").mkdir()
    (tmp_path / "CLAUDE.md").write_text("veri: one test file: pytest \"$1\"\n", encoding="utf-8")
    ledger = records / "issue-7.md"
    ledger.write_text(SEAM_DONE + REPLACEMENT_DONE.replace("[x]", "[ ]") + MIGRATE_OPEN, encoding="utf-8")
    repo.add("CLAUDE.md", ".tdd/issue-7.md")
    repo.commit("plan")
    (tmp_path / "component.py").write_text(
        "".join(f"def f{number}():\n    return {number}\n" for number in range(1, 6)), encoding="utf-8")
    (tmp_path / file).write_text(kept + "\n\ndef test_gone():\n    assert f2() == 2\n", encoding="utf-8")
    ledger.write_text(SEAM_DONE + REPLACEMENT_DONE + MIGRATE_OPEN, encoding="utf-8")
    repo.add("component.py", file, ".tdd/issue-7.md")
    repo.commit("feat: the new component reads a plan")
    (tmp_path / file).write_text(kept, encoding="utf-8")
    repo.add(file)
    repo.commit("refactor: drop a case")
    (records / "issue-7-preflight").write_text(f"worktree={tmp_path}\n", encoding="utf-8")
    report = {"type": "result",
              "result": "".join(f"MUTANT: component.py | return {number} | return None\n" for number in range(1, 6))}
    (records / "develop-breaks.out").write_text(json.dumps(report) + "\n", encoding="utf-8")

    code, out, _ = run_cli(replacement_proof, ["7"], cwd=tmp_path)

    assert (code, out.splitlines()) == (
        0, [f"component.py | return {number} | return None red" for number in range(1, 6)])


def test_6324_method_a_replacement_commit_added_inside_a_pytest_class_is_run_by_its_class_qualified_id(
    tmp_path, run_cli, fed_commits, monkeypatch
):
    replacement_proof = importlib.import_module("veri.replacement_proof")
    file = "tests/test_component.py"

    def probe(row, command):
        ids = [argument for argument in command if argument.startswith(file)]
        return "red" if ids == [f"{file}::TestComponent::test_reads"] else "no-answer"

    monkeypatch.setattr(importlib.import_module("surround_mutants"), "probe", probe)
    repo = fed_commits(branch="tdd/7-x")
    records = tmp_path / ".tdd"
    records.mkdir()
    (tmp_path / "tests").mkdir()
    (tmp_path / "CLAUDE.md").write_text("veri: one test file: pytest \"$1\"\n", encoding="utf-8")
    ledger = records / "issue-7.md"
    ledger.write_text(SEAM_DONE + REPLACEMENT_DONE.replace("[x]", "[ ]") + MIGRATE_OPEN, encoding="utf-8")
    repo.add("CLAUDE.md", ".tdd/issue-7.md")
    repo.commit("plan")
    (tmp_path / "component.py").write_text(
        "".join(f"def f{number}():\n    return {number}\n" for number in range(1, 6)), encoding="utf-8")
    (tmp_path / file).write_text(
        "class TestComponent:\n    def test_reads(self):\n        assert f1() == 1\n", encoding="utf-8")
    ledger.write_text(SEAM_DONE + REPLACEMENT_DONE + MIGRATE_OPEN, encoding="utf-8")
    repo.add("component.py", file, ".tdd/issue-7.md")
    repo.commit("feat: the new component reads a plan")
    (records / "issue-7-preflight").write_text(f"worktree={tmp_path}\n", encoding="utf-8")
    report = {"type": "result",
              "result": "".join(f"MUTANT: component.py | return {number} | return None\n" for number in range(1, 6))}
    (records / "develop-breaks.out").write_text(json.dumps(report) + "\n", encoding="utf-8")

    code, out, _ = run_cli(replacement_proof, ["7"], cwd=tmp_path)

    assert (code, out.splitlines()) == (
        0, [f"component.py | return {number} | return None red" for number in range(1, 6)])


def test_6324_method_a_replacement_commit_added_inside_nested_test_classes_is_run_by_its_full_class_chain_id(
    tmp_path, run_cli, fed_commits, monkeypatch
):
    replacement_proof = importlib.import_module("veri.replacement_proof")
    file = "tests/test_component.py"

    def probe(row, command):
        ids = [argument for argument in command if argument.startswith(file)]
        return "red" if ids == [f"{file}::TestComponent::TestReading::test_reads"] else "no-answer"

    monkeypatch.setattr(importlib.import_module("surround_mutants"), "probe", probe)
    repo = fed_commits(branch="tdd/7-x")
    records = tmp_path / ".tdd"
    records.mkdir()
    (tmp_path / "tests").mkdir()
    (tmp_path / "CLAUDE.md").write_text("veri: one test file: pytest \"$1\"\n", encoding="utf-8")
    ledger = records / "issue-7.md"
    ledger.write_text(SEAM_DONE + REPLACEMENT_DONE.replace("[x]", "[ ]") + MIGRATE_OPEN, encoding="utf-8")
    repo.add("CLAUDE.md", ".tdd/issue-7.md")
    repo.commit("plan")
    (tmp_path / "component.py").write_text(
        "".join(f"def f{number}():\n    return {number}\n" for number in range(1, 6)), encoding="utf-8")
    (tmp_path / file).write_text(
        "class TestComponent:\n    class TestReading:\n        def test_reads(self):\n            assert f1() == 1\n", encoding="utf-8")
    ledger.write_text(SEAM_DONE + REPLACEMENT_DONE + MIGRATE_OPEN, encoding="utf-8")
    repo.add("component.py", file, ".tdd/issue-7.md")
    repo.commit("feat: the new component reads a plan")
    (records / "issue-7-preflight").write_text(f"worktree={tmp_path}\n", encoding="utf-8")
    report = {"type": "result",
              "result": "".join(f"MUTANT: component.py | return {number} | return None\n" for number in range(1, 6))}
    (records / "develop-breaks.out").write_text(json.dumps(report) + "\n", encoding="utf-8")

    code, out, _ = run_cli(replacement_proof, ["7"], cwd=tmp_path)

    assert (code, out.splitlines()) == (
        0, [f"component.py | return {number} | return None red" for number in range(1, 6)])


def test_6324_case_a_replacement_commit_added_inside_an_if_block_is_run_by_its_id(
    tmp_path, run_cli, fed_commits, monkeypatch
):
    replacement_proof = importlib.import_module("veri.replacement_proof")
    file = "tests/test_component.py"

    def probe(row, command):
        ids = [argument for argument in command if argument.startswith(file)]
        return "red" if ids == [f"{file}::test_reads"] else "no-answer"

    monkeypatch.setattr(importlib.import_module("surround_mutants"), "probe", probe)
    repo = fed_commits(branch="tdd/7-x")
    records = tmp_path / ".tdd"
    records.mkdir()
    (tmp_path / "tests").mkdir()
    (tmp_path / "CLAUDE.md").write_text("veri: one test file: pytest \"$1\"\n", encoding="utf-8")
    ledger = records / "issue-7.md"
    ledger.write_text(SEAM_DONE + REPLACEMENT_DONE.replace("[x]", "[ ]") + MIGRATE_OPEN, encoding="utf-8")
    repo.add("CLAUDE.md", ".tdd/issue-7.md")
    repo.commit("plan")
    (tmp_path / "component.py").write_text(
        "".join(f"def f{number}():\n    return {number}\n" for number in range(1, 6)), encoding="utf-8")
    (tmp_path / file).write_text(
        "if True:\n    def test_reads():\n        assert f1() == 1\n", encoding="utf-8")
    ledger.write_text(SEAM_DONE + REPLACEMENT_DONE + MIGRATE_OPEN, encoding="utf-8")
    repo.add("component.py", file, ".tdd/issue-7.md")
    repo.commit("feat: the new component reads a plan")
    (records / "issue-7-preflight").write_text(f"worktree={tmp_path}\n", encoding="utf-8")
    report = {"type": "result",
              "result": "".join(f"MUTANT: component.py | return {number} | return None\n" for number in range(1, 6))}
    (records / "develop-breaks.out").write_text(json.dumps(report) + "\n", encoding="utf-8")

    code, out, _ = run_cli(replacement_proof, ["7"], cwd=tmp_path)

    assert (code, out.splitlines()) == (
        0, [f"component.py | return {number} | return None red" for number in range(1, 6)])


def test_6324_case_a_replacement_commit_added_inside_an_except_block_is_run_by_its_id(
    tmp_path, run_cli, fed_commits, monkeypatch
):
    replacement_proof = importlib.import_module("veri.replacement_proof")
    file = "tests/test_component.py"

    def probe(row, command):
        ids = [argument for argument in command if argument.startswith(file)]
        return "red" if ids == [f"{file}::test_reads"] else "no-answer"

    monkeypatch.setattr(importlib.import_module("surround_mutants"), "probe", probe)
    repo = fed_commits(branch="tdd/7-x")
    records = tmp_path / ".tdd"
    records.mkdir()
    (tmp_path / "tests").mkdir()
    (tmp_path / "CLAUDE.md").write_text("veri: one test file: pytest \"$1\"\n", encoding="utf-8")
    ledger = records / "issue-7.md"
    ledger.write_text(SEAM_DONE + REPLACEMENT_DONE.replace("[x]", "[ ]") + MIGRATE_OPEN, encoding="utf-8")
    repo.add("CLAUDE.md", ".tdd/issue-7.md")
    repo.commit("plan")
    (tmp_path / "component.py").write_text(
        "".join(f"def f{number}():\n    return {number}\n" for number in range(1, 6)), encoding="utf-8")
    (tmp_path / file).write_text(
        "try:\n    import absent\nexcept ImportError:\n    def test_reads():\n        assert f1() == 1\n",
        encoding="utf-8")
    ledger.write_text(SEAM_DONE + REPLACEMENT_DONE + MIGRATE_OPEN, encoding="utf-8")
    repo.add("component.py", file, ".tdd/issue-7.md")
    repo.commit("feat: the new component reads a plan")
    (records / "issue-7-preflight").write_text(f"worktree={tmp_path}\n", encoding="utf-8")
    report = {"type": "result",
              "result": "".join(f"MUTANT: component.py | return {number} | return None\n" for number in range(1, 6))}
    (records / "develop-breaks.out").write_text(json.dumps(report) + "\n", encoding="utf-8")

    code, out, _ = run_cli(replacement_proof, ["7"], cwd=tmp_path)

    assert (code, out.splitlines()) == (
        0, [f"component.py | return {number} | return None red" for number in range(1, 6)])


def test_6324_case_a_replacement_commit_added_as_an_async_def_test_is_run_by_its_id(
    tmp_path, run_cli, fed_commits, monkeypatch
):
    replacement_proof = importlib.import_module("veri.replacement_proof")
    file = "tests/test_component.py"

    def probe(row, command):
        ids = [argument for argument in command if argument.startswith(file)]
        return "red" if ids == [f"{file}::test_reads"] else "no-answer"

    monkeypatch.setattr(importlib.import_module("surround_mutants"), "probe", probe)
    repo = fed_commits(branch="tdd/7-x")
    records = tmp_path / ".tdd"
    records.mkdir()
    (tmp_path / "tests").mkdir()
    (tmp_path / "CLAUDE.md").write_text("veri: one test file: pytest \"$1\"\n", encoding="utf-8")
    ledger = records / "issue-7.md"
    ledger.write_text(SEAM_DONE + REPLACEMENT_DONE.replace("[x]", "[ ]") + MIGRATE_OPEN, encoding="utf-8")
    repo.add("CLAUDE.md", ".tdd/issue-7.md")
    repo.commit("plan")
    (tmp_path / "component.py").write_text(
        "".join(f"def f{number}():\n    return {number}\n" for number in range(1, 6)), encoding="utf-8")
    (tmp_path / file).write_text(
        "async def test_reads():\n    assert f1() == 1\n", encoding="utf-8")
    ledger.write_text(SEAM_DONE + REPLACEMENT_DONE + MIGRATE_OPEN, encoding="utf-8")
    repo.add("component.py", file, ".tdd/issue-7.md")
    repo.commit("feat: the new component reads a plan")
    (records / "issue-7-preflight").write_text(f"worktree={tmp_path}\n", encoding="utf-8")
    report = {"type": "result",
              "result": "".join(f"MUTANT: component.py | return {number} | return None\n" for number in range(1, 6))}
    (records / "develop-breaks.out").write_text(json.dumps(report) + "\n", encoding="utf-8")

    code, out, _ = run_cli(replacement_proof, ["7"], cwd=tmp_path)

    assert (code, out.splitlines()) == (
        0, [f"component.py | return {number} | return None red" for number in range(1, 6)])


@pytest.mark.process("the probe command run for real by sh, through a `veri: one test file:` command")
def test_6324_probe_command_runs_every_own_case_through_the_one_test_file_command_and_passes_only_when_all_do(
    tmp_path, run_cli, fed_commits, monkeypatch
):
    replacement_proof = importlib.import_module("veri.replacement_proof")
    file = "tests/test_component.py"
    names = ("test_a", "test_b", "test_c")
    probed = []
    monkeypatch.setattr(importlib.import_module("surround_mutants"), "probe",
                        lambda row, command: probed.append(command) or "red")
    repo = fed_commits(branch="tdd/7-x")
    records = tmp_path / ".tdd"
    records.mkdir()
    (tmp_path / "tests").mkdir()
    (tmp_path / "CLAUDE.md").write_text(
        "veri: one test file: echo \"$1\" >> ran.log; test \"$1\" != \"$(cat failing)\"\n", encoding="utf-8")
    ledger = records / "issue-7.md"
    ledger.write_text(SEAM_DONE + REPLACEMENT_DONE.replace("[x]", "[ ]") + MIGRATE_OPEN, encoding="utf-8")
    repo.add("CLAUDE.md", ".tdd/issue-7.md")
    repo.commit("plan")
    (tmp_path / file).write_text("".join(f"def {name}():\n    pass\n\n\n" for name in names), encoding="utf-8")
    ledger.write_text(SEAM_DONE + REPLACEMENT_DONE + MIGRATE_OPEN, encoding="utf-8")
    repo.add(file, ".tdd/issue-7.md")
    repo.commit("feat: the new component reads a plan")
    (records / "issue-7-preflight").write_text(f"worktree={tmp_path}\n", encoding="utf-8")
    report = {"type": "result", "result": "MUTANT: component.py | return 1 | return None\n"}
    (records / "develop-breaks.out").write_text(json.dumps(report) + "\n", encoding="utf-8")
    run_cli(replacement_proof, ["7"], cwd=tmp_path)
    monkeypatch.undo()
    own = [f"{file}::{name}" for name in names]

    def run_with(failing):
        (tmp_path / "failing").write_text(failing, encoding="utf-8")
        (tmp_path / "ran.log").write_text("", encoding="utf-8")
        passed = subprocess.run(probed[0], cwd=tmp_path, stdin=subprocess.DEVNULL).returncode == 0
        return passed, (tmp_path / "ran.log").read_text(encoding="utf-8").splitlines()

    assert run_with("none") == (True, own)
    assert [run_with(case)[0] for case in own] == [False, False, False]


@pytest.mark.process("the probe command run for real by sh, through a `veri: one test file:` command")
def test_6324_probe_command_stops_at_the_first_failing_case_and_returns_its_exit_status(
    tmp_path, run_cli, fed_commits, monkeypatch
):
    replacement_proof = importlib.import_module("veri.replacement_proof")
    file = "tests/test_component.py"
    names = ("test_a", "test_b", "test_c")
    probed = []
    monkeypatch.setattr(importlib.import_module("surround_mutants"), "probe",
                        lambda row, command: probed.append(command) or "red")
    repo = fed_commits(branch="tdd/7-x")
    records = tmp_path / ".tdd"
    records.mkdir()
    (tmp_path / "tests").mkdir()
    (tmp_path / "CLAUDE.md").write_text(
        f"veri: one test file: echo \"$1\" >> ran.log; test \"$1\" != {file}::test_b || exit 3\n", encoding="utf-8")
    ledger = records / "issue-7.md"
    ledger.write_text(SEAM_DONE + REPLACEMENT_DONE.replace("[x]", "[ ]") + MIGRATE_OPEN, encoding="utf-8")
    repo.add("CLAUDE.md", ".tdd/issue-7.md")
    repo.commit("plan")
    (tmp_path / file).write_text("".join(f"def {name}():\n    pass\n\n\n" for name in names), encoding="utf-8")
    ledger.write_text(SEAM_DONE + REPLACEMENT_DONE + MIGRATE_OPEN, encoding="utf-8")
    repo.add(file, ".tdd/issue-7.md")
    repo.commit("feat: the new component reads a plan")
    (records / "issue-7-preflight").write_text(f"worktree={tmp_path}\n", encoding="utf-8")
    report = {"type": "result", "result": "MUTANT: component.py | return 1 | return None\n"}
    (records / "develop-breaks.out").write_text(json.dumps(report) + "\n", encoding="utf-8")
    run_cli(replacement_proof, ["7"], cwd=tmp_path)
    monkeypatch.undo()

    code = subprocess.run(probed[0], cwd=tmp_path, stdin=subprocess.DEVNULL).returncode

    ran = (tmp_path / "ran.log").read_text(encoding="utf-8").splitlines()
    assert (code, ran) == (3, [f"{file}::test_a", f"{file}::test_b"])
