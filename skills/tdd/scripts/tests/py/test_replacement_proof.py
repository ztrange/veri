"""In-process cases for veri/replacement_proof.py, the module replacement-proof.sh is a shim over."""
import importlib
import json
import os
import subprocess

import pytest

from repo_builder import commit_all, git, new_repo

SEAM_DONE = ("- [x] wrap parse() in src/parse.py through bin/parse ⟦phases: seam,surround⟧ ⟦criterion 1⟧"
             " ⟂ seam done ⟂ surround done\n")
REPLACEMENT_DONE = "- [x] the new component reads a plan ⟦replacement⟧ ⟦criterion 1⟧\n"
REPLACEMENT_OPEN = "- [ ] the new component writes a plan ⟦replacement⟧ ⟦criterion 1⟧\n"
MIGRATE = "move the callers and delete the region ⟦phases: migrate, contract-b⟧ ⟦criterion 1⟧"
MIGRATE_DONE = f"- [x] {MIGRATE} ⟂ migrate done ⟂ contract-b done\n"
MIGRATE_OPEN = f"- [ ] {MIGRATE}\n"


@pytest.fixture
def fed_commits(fed_commits, fake_processes, tmp_path):
    """conftest's fed_commits, with `git add` and `git commit` landing in the fed log."""
    def start(branch):
        repo = fed_commits(branch=branch)

        def stage(paths, cwd):
            repo.add(*(os.path.relpath(os.path.join(cwd or tmp_path, path), tmp_path) for path in paths))

        def add(line, **kwargs):
            stage([word for word in fake.argvs[-1][2:] if not word.startswith("-")], kwargs.get("cwd"))
            return 0, "", ""

        def commit(line, **kwargs):
            argv = fake.argvs[-1]
            if "--" in argv:
                stage(argv[argv.index("--") + 1:], kwargs.get("cwd"))
            repo.commit(argv[argv.index("-m") + 1], all="-a" in argv)
            return 0, "", ""

        fake = fake_processes.answers({**repo.git_answers(), "git add": add, "git commit": commit})
        return repo
    return start


@pytest.mark.parametrize("steps", [
    [SEAM_DONE, REPLACEMENT_DONE, MIGRATE_DONE],
    [SEAM_DONE, REPLACEMENT_DONE, REPLACEMENT_OPEN, MIGRATE_OPEN],
], ids=["no-open-migrate-step", "open-replacement-step"])
def test_6324_no_group_ready_to_prove_exits_2_with_one_stderr_line_and_runs_no_probe(
    tmp_path, run_cli, monkeypatch, steps
):
    replacement_proof = importlib.import_module("veri.replacement_proof")
    probed = []
    monkeypatch.setattr(importlib.import_module("surround_mutants"), "probe", lambda *row: probed.append(row) or "red")
    records = tmp_path / ".tdd"
    records.mkdir()
    (records / "issue-7-preflight").write_text(f"worktree={tmp_path}\n", encoding="utf-8")
    (records / "issue-7.md").write_text("".join(steps), encoding="utf-8")
    report = {"type": "result", "result": "MUTANT: component.py | return 1 | return 2\n"}
    (records / "develop-breaks.out").write_text(json.dumps(report) + "\n", encoding="utf-8")
    (tmp_path / "component.py").write_text("def one():\n    return 1\n", encoding="utf-8")

    code, out, err = run_cli(replacement_proof, ["7"], cwd=tmp_path)

    assert (code, out, len(err.splitlines())) == (2, "", 1)
    assert probed == []


def test_6324_files_with_no_group_ready_to_prove_exits_2_and_lists_nothing(
    tmp_path, run_cli, fed_commits, fake_processes
):
    replacement_proof = importlib.import_module("veri.replacement_proof")
    repo = fed_commits(branch="tdd/7-x")
    records = tmp_path / ".tdd"
    records.mkdir()
    (records / "issue-7-preflight").write_text(f"worktree={tmp_path}\n", encoding="utf-8")
    (records / "issue-7.md").write_text(SEAM_DONE + REPLACEMENT_DONE + REPLACEMENT_OPEN + MIGRATE_OPEN,
                                        encoding="utf-8")
    repo.add(".tdd/issue-7.md")
    repo.commit("plan")
    fake_processes.answers({**repo.git_answers(), "git ls-tree": lambda line, **kwargs: (0, "", "")})

    code, out, err = run_cli(replacement_proof, ["7", "--files"], cwd=tmp_path)

    assert (code, out, err) == (2, "", "replacement-proof.sh: no group is ready to prove\n")


def test_6324_ready_group_whose_every_mutant_row_goes_red_exits_0(tmp_path, run_cli, fed_commits, monkeypatch):
    replacement_proof = importlib.import_module("veri.replacement_proof")
    probed = []
    monkeypatch.setattr(importlib.import_module("surround_mutants"), "probe",
                        lambda row, command: probed.append(row) or "red")
    repo = fed_commits(branch="tdd/7-x")
    records = tmp_path / ".tdd"
    records.mkdir()
    (tmp_path / "tests").mkdir()
    (tmp_path / "CLAUDE.md").write_text("veri: one test file: pytest \"$1\"\n", encoding="utf-8")
    ledger = records / "issue-7.md"
    ledger.write_text(SEAM_DONE + REPLACEMENT_DONE.replace("[x]", "[ ]") + MIGRATE_OPEN, encoding="utf-8")
    repo.add("CLAUDE.md", ".tdd/issue-7.md")
    repo.commit("plan")
    rows = [("component.py", f"return {number}\n", "return None\n")
            for number in range(1, 6)]
    (tmp_path / "component.py").write_text(
        "".join(f"def f{number}():\n    return {number}\n" for number in range(1, 6)), encoding="utf-8")
    (tmp_path / "tests" / "test_component.py").write_text(
        "def test_f1():\n    assert f1() == 1\n", encoding="utf-8")
    ledger.write_text(SEAM_DONE + REPLACEMENT_DONE + MIGRATE_OPEN, encoding="utf-8")
    repo.add("component.py", "tests/test_component.py", ".tdd/issue-7.md")
    repo.commit("feat: the new component reads a plan")
    (records / "issue-7-preflight").write_text(f"worktree={tmp_path}\n", encoding="utf-8")
    report = {"type": "result",
              "result": "".join(f"MUTANT: {file} | {old.strip()} | {new.strip()}\n" for file, old, new in rows)}
    (records / "develop-breaks.out").write_text(json.dumps(report) + "\n", encoding="utf-8")

    code, _, err = run_cli(replacement_proof, ["7"], cwd=tmp_path)

    assert (code, err) == (0, "")
    assert probed == [(file, old.strip(), new.strip()) for file, old, new in rows]


def test_6324_ready_group_with_surviving_mutant_rows_exits_1_names_them_and_records_no_proof(
    tmp_path, run_cli, fed_commits, monkeypatch
):
    replacement_proof = importlib.import_module("veri.replacement_proof")
    survivors = {"return 2", "return 4"}
    monkeypatch.setattr(importlib.import_module("surround_mutants"), "probe",
                        lambda row, command: "survived" if row[1] in survivors else "red")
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
    (tmp_path / "tests" / "test_component.py").write_text(
        "def test_f1():\n    assert f1() == 1\n", encoding="utf-8")
    ledger.write_text(SEAM_DONE + REPLACEMENT_DONE + MIGRATE_OPEN, encoding="utf-8")
    repo.add("component.py", "tests/test_component.py", ".tdd/issue-7.md")
    repo.commit("feat: the new component reads a plan")
    (records / "issue-7-preflight").write_text(f"worktree={tmp_path}\n", encoding="utf-8")
    report = {"type": "result",
              "result": "".join(f"MUTANT: component.py | return {number} | return None\n" for number in range(1, 6))}
    (records / "develop-breaks.out").write_text(json.dumps(report) + "\n", encoding="utf-8")

    code, out, _ = run_cli(replacement_proof, ["7"], cwd=tmp_path)

    assert code == 1
    assert [line for line in out.splitlines() if line.endswith(" survived")] == [
        "component.py | return 2 | return None survived",
        "component.py | return 4 | return None survived",
    ]
    assert ledger.read_text(encoding="utf-8").splitlines(keepends=True)[-1] == MIGRATE_OPEN


def test_6324_ready_group_with_every_applied_row_red_but_too_few_of_them_exits_1_short_and_records_no_proof(
    tmp_path, run_cli, fed_commits, monkeypatch
):
    replacement_proof = importlib.import_module("veri.replacement_proof")
    monkeypatch.setattr(importlib.import_module("surround_mutants"), "probe", lambda row, command: "red")
    monkeypatch.setenv("VERI_SURROUND_MUTANTS", "4")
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
        "".join(f"def f{number}():\n    return {number}\n" for number in range(1, 4)), encoding="utf-8")
    (tmp_path / "tests" / "test_component.py").write_text(
        "def test_f1():\n    assert f1() == 1\n", encoding="utf-8")
    ledger.write_text(SEAM_DONE + REPLACEMENT_DONE + MIGRATE_OPEN, encoding="utf-8")
    repo.add("component.py", "tests/test_component.py", ".tdd/issue-7.md")
    repo.commit("feat: the new component reads a plan")
    (records / "issue-7-preflight").write_text(f"worktree={tmp_path}\n", encoding="utf-8")
    report = {"type": "result",
              "result": "".join(f"MUTANT: component.py | return {number} | return None\n" for number in (1, 2, 3, 9))}
    (records / "develop-breaks.out").write_text(json.dumps(report) + "\n", encoding="utf-8")
    recorded = {path.name: path.read_bytes() for path in records.iterdir()}

    code, out, _ = run_cli(replacement_proof, ["7"], cwd=tmp_path)

    assert (code, out.splitlines()[-1]) == (1, "short 3 of 4")
    assert {path.name: path.read_bytes() for path in records.iterdir()} == recorded


def test_6324_one_mutant_row_repeated_five_times_counts_as_one_break_exits_1_short_and_records_no_proof(
    tmp_path, run_cli, fed_commits, monkeypatch
):
    replacement_proof = importlib.import_module("veri.replacement_proof")
    monkeypatch.setattr(importlib.import_module("surround_mutants"), "probe", lambda row, command: "red")
    repo = fed_commits(branch="tdd/7-x")
    records = tmp_path / ".tdd"
    records.mkdir()
    (tmp_path / "tests").mkdir()
    (tmp_path / "CLAUDE.md").write_text("veri: one test file: pytest \"$1\"\n", encoding="utf-8")
    ledger = records / "issue-7.md"
    ledger.write_text(SEAM_DONE + REPLACEMENT_DONE.replace("[x]", "[ ]") + MIGRATE_OPEN, encoding="utf-8")
    repo.add("CLAUDE.md", ".tdd/issue-7.md")
    repo.commit("plan")
    (tmp_path / "component.py").write_text("def f1():\n    return 1\n", encoding="utf-8")
    (tmp_path / "tests" / "test_component.py").write_text(
        "def test_f1():\n    assert f1() == 1\n", encoding="utf-8")
    ledger.write_text(SEAM_DONE + REPLACEMENT_DONE + MIGRATE_OPEN, encoding="utf-8")
    repo.add("component.py", "tests/test_component.py", ".tdd/issue-7.md")
    repo.commit("feat: the new component reads a plan")
    (records / "issue-7-preflight").write_text(f"worktree={tmp_path}\n", encoding="utf-8")
    report = {"type": "result", "result": "MUTANT: component.py | return 1 | return None\n" * 5}
    (records / "develop-breaks.out").write_text(json.dumps(report) + "\n", encoding="utf-8")

    code, out, _ = run_cli(replacement_proof, ["7"], cwd=tmp_path)

    assert (code, out.splitlines()[-1], ledger.read_text(encoding="utf-8")) == (
        1, "short 1 of 5", SEAM_DONE + REPLACEMENT_DONE + MIGRATE_OPEN)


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


def test_6324_exit_0_commits_the_ledger_with_the_proof_mark_ending_the_group_migrate_line(
    tmp_path, run_cli, fed_commits, monkeypatch
):
    replacement_proof = importlib.import_module("veri.replacement_proof")
    monkeypatch.setattr(importlib.import_module("surround_mutants"), "probe", lambda row, command: "red")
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
    (tmp_path / "tests" / "test_component.py").write_text(
        "def test_f1():\n    assert f1() == 1\n", encoding="utf-8")
    ledger.write_text(SEAM_DONE + REPLACEMENT_DONE + MIGRATE_OPEN, encoding="utf-8")
    repo.add("component.py", "tests/test_component.py", ".tdd/issue-7.md")
    repo.commit("feat: the new component reads a plan")
    (records / "issue-7-preflight").write_text(f"worktree={tmp_path}\n", encoding="utf-8")
    report = {"type": "result",
              "result": "".join(f"MUTANT: component.py | return {number} | return None\n" for number in range(1, 6))}
    (records / "develop-breaks.out").write_text(json.dumps(report) + "\n", encoding="utf-8")

    code, _, _ = run_cli(replacement_proof, ["7"], cwd=tmp_path)

    proven = SEAM_DONE + REPLACEMENT_DONE + MIGRATE_OPEN.rstrip("\n") + " ⟂ proof done\n"
    assert (code, repo.snapshots[repo.head][1][".tdd/issue-7.md"]) == (0, proven)


@pytest.mark.parametrize("returns, answer", [
    (None, "red"),
    ((11, 12, 13, 14, 15), "red"),
    ((1, 2, 3, 4, 5, 6), "no-answer"),
], ids=["unreadable-report", "no-row-can-be-applied", "a-row-the-probe-answers-2"])
def test_6324_ready_group_whose_rows_give_no_answer_exits_2_and_records_no_proof(
    tmp_path, run_cli, fed_commits, monkeypatch, returns, answer
):
    replacement_proof = importlib.import_module("veri.replacement_proof")
    monkeypatch.setattr(importlib.import_module("surround_mutants"), "probe",
                        lambda row, command: answer if row[1] == "return 6" else "red")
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
        "".join(f"def f{number}():\n    return {number}\n" for number in range(1, 7)), encoding="utf-8")
    (tmp_path / "tests" / "test_component.py").write_text(
        "def test_f1():\n    assert f1() == 1\n", encoding="utf-8")
    ledger.write_text(SEAM_DONE + REPLACEMENT_DONE + MIGRATE_OPEN, encoding="utf-8")
    repo.add("component.py", "tests/test_component.py", ".tdd/issue-7.md")
    repo.commit("feat: the new component reads a plan")
    (records / "issue-7-preflight").write_text(f"worktree={tmp_path}\n", encoding="utf-8")
    if returns:
        report = {"type": "result",
                  "result": "".join(f"MUTANT: component.py | return {number} | return None\n" for number in returns)}
        (records / "develop-breaks.out").write_text(json.dumps(report) + "\n", encoding="utf-8")

    code, _, _ = run_cli(replacement_proof, ["7"], cwd=tmp_path)

    assert (code, ledger.read_text(encoding="utf-8")) == (2, SEAM_DONE + REPLACEMENT_DONE + MIGRATE_OPEN)


@pytest.mark.parametrize("file, cases", [
    ("tests/component.test.js",
     'test("f1", () => {\n  expect(f1()).toBe(1);\n});\n\ntest("f2", () => {\n  expect(f2()).toBe(2);\n});\n'),
    ("component_test.go",
     "func TestF1(t *testing.T) {\n\tcheck(t, f1(), 1)\n}\n\nfunc TestF2(t *testing.T) {\n\tcheck(t, f2(), 2)\n}\n"),
], ids=["js", "go"])
def test_6324_js_or_go_test_file_the_group_added_cases_to_is_run_as_the_whole_file_once_per_row(
    tmp_path, run_cli, fed_commits, monkeypatch, file, cases
):
    replacement_proof = importlib.import_module("veri.replacement_proof")
    ran = []

    def probe(row, command):
        ran.append([argument for argument in command if argument.startswith(file)])
        return "red"

    monkeypatch.setattr(importlib.import_module("surround_mutants"), "probe", probe)
    repo = fed_commits(branch="tdd/7-x")
    records = tmp_path / ".tdd"
    records.mkdir()
    (tmp_path / "tests").mkdir()
    (tmp_path / "CLAUDE.md").write_text("veri: one test file: run-tests \"$1\"\n", encoding="utf-8")
    ledger = records / "issue-7.md"
    ledger.write_text(SEAM_DONE + REPLACEMENT_DONE.replace("[x]", "[ ]") + MIGRATE_OPEN, encoding="utf-8")
    repo.add("CLAUDE.md", ".tdd/issue-7.md")
    repo.commit("plan")
    (tmp_path / "component.py").write_text(
        "".join(f"def f{number}():\n    return {number}\n" for number in range(1, 6)), encoding="utf-8")
    (tmp_path / file).write_text(cases, encoding="utf-8")
    ledger.write_text(SEAM_DONE + REPLACEMENT_DONE + MIGRATE_OPEN, encoding="utf-8")
    repo.add("component.py", file, ".tdd/issue-7.md")
    repo.commit("feat: the new component reads a plan")
    (records / "issue-7-preflight").write_text(f"worktree={tmp_path}\n", encoding="utf-8")
    report = {"type": "result",
              "result": "".join(f"MUTANT: component.py | return {number} | return None\n" for number in range(1, 6))}
    (records / "develop-breaks.out").write_text(json.dumps(report) + "\n", encoding="utf-8")

    code, _, _ = run_cli(replacement_proof, ["7"], cwd=tmp_path)

    assert (code, ran) == (0, [[file]] * 5)


@pytest.mark.parametrize("file, pin, own", [
    ("tests/component.test.js",
     'test("pin", () => {\n  expect(f2()).toBe(2);\n});\n',
     'test("f1", () => {\n  expect(f1()).toBe(1);\n});\n'),
    ("component_test.go",
     "func TestPin(t *testing.T) {\n\tcheck(t, f2(), 2)\n}\n",
     "func TestF1(t *testing.T) {\n\tcheck(t, f1(), 1)\n}\n"),
], ids=["js", "go"])
def test_6324_js_or_go_test_file_also_holding_a_pin_exits_2_with_one_stderr_line_naming_it_and_runs_no_probe(
    tmp_path, run_cli, fed_commits, monkeypatch, file, pin, own
):
    replacement_proof = importlib.import_module("veri.replacement_proof")
    probed = []
    monkeypatch.setattr(importlib.import_module("surround_mutants"), "probe",
                        lambda row, command: probed.append(row) or "red")
    repo = fed_commits(branch="tdd/7-x")
    records = tmp_path / ".tdd"
    records.mkdir()
    (tmp_path / "tests").mkdir()
    (tmp_path / "CLAUDE.md").write_text("veri: one test file: run-tests \"$1\"\n", encoding="utf-8")
    ledger = records / "issue-7.md"
    seam_open = SEAM_DONE.replace("[x]", "[ ]").split(" ⟂ ")[0] + "\n"
    replacement_open = REPLACEMENT_DONE.replace("[x]", "[ ]")
    ledger.write_text(seam_open + replacement_open + MIGRATE_OPEN, encoding="utf-8")
    repo.add("CLAUDE.md", ".tdd/issue-7.md")
    repo.commit("plan")
    (tmp_path / file).write_text(pin, encoding="utf-8")
    ledger.write_text(SEAM_DONE + replacement_open + MIGRATE_OPEN, encoding="utf-8")
    repo.add(file, ".tdd/issue-7.md")
    repo.commit("test: pin the region")
    (tmp_path / "component.py").write_text(
        "".join(f"def f{number}():\n    return {number}\n" for number in range(1, 6)), encoding="utf-8")
    (tmp_path / file).write_text(pin + "\n" + own, encoding="utf-8")
    ledger.write_text(SEAM_DONE + REPLACEMENT_DONE + MIGRATE_OPEN, encoding="utf-8")
    repo.add("component.py", file, ".tdd/issue-7.md")
    repo.commit("feat: the new component reads a plan")
    (records / "issue-7-preflight").write_text(f"worktree={tmp_path}\n", encoding="utf-8")
    report = {"type": "result",
              "result": "".join(f"MUTANT: component.py | return {number} | return None\n" for number in range(1, 6))}
    (records / "develop-breaks.out").write_text(json.dumps(report) + "\n", encoding="utf-8")

    code, _, err = run_cli(replacement_proof, ["7"], cwd=tmp_path)

    assert (code, len(err.splitlines()), file in err, probed) == (2, 1, True, [])


def test_6324_surviving_rows_append_a_committed_rebuild_pair_each_before_the_migrate_step_and_exit_1(
    tmp_path, run_cli, fed_commits, monkeypatch
):
    replacement_proof = importlib.import_module("veri.replacement_proof")
    ledger_growth = importlib.import_module("veri.ledger_growth")
    ledger_module = importlib.import_module("ledger")
    survivors = {'return "⟦two⟧⟂"', "return 4"}
    monkeypatch.setattr(importlib.import_module("surround_mutants"), "probe",
                        lambda row, command: "survived" if row[1] in survivors else "red")
    repo = fed_commits(branch="tdd/7-x")
    records = tmp_path / ".tdd"
    records.mkdir()
    (tmp_path / "tests").mkdir()
    (tmp_path / "CLAUDE.md").write_text("veri: one test file: pytest \"$1\"\n", encoding="utf-8")
    ledger = records / "issue-7.md"
    migrate_open = MIGRATE_OPEN.replace("criterion 1", "criterion 3")
    ledger.write_text(SEAM_DONE + REPLACEMENT_DONE.replace("[x]", "[ ]") + migrate_open, encoding="utf-8")
    repo.add("CLAUDE.md", ".tdd/issue-7.md")
    repo.commit("plan")
    returns = ["1", '"⟦two⟧⟂"', "3", "4", "5"]
    (tmp_path / "component.py").write_text(
        "".join(f"def f{number}():\n    return {value}\n" for number, value in enumerate(returns, 1)),
        encoding="utf-8")
    (tmp_path / "tests" / "test_component.py").write_text(
        "def test_f1():\n    assert f1() == 1\n", encoding="utf-8")
    ledger.write_text(SEAM_DONE + REPLACEMENT_DONE + migrate_open, encoding="utf-8")
    repo.add("component.py", "tests/test_component.py", ".tdd/issue-7.md")
    built = repo.commit("feat: the new component reads a plan")
    (records / "issue-7-preflight").write_text(f"worktree={tmp_path}\n", encoding="utf-8")
    new = {'"⟦two⟧⟂"': '"⟦go-red⟧"'}
    report = {"type": "result",
              "result": "".join(f"MUTANT: component.py | return {value} | return {new.get(value, 'None')}\n"
                                for value in returns)}
    (records / "develop-breaks.out").write_text(json.dumps(report) + "\n", encoding="utf-8")
    planned = tmp_path / "planned.md"
    planned.write_text(ledger.read_text(encoding="utf-8"), encoding="utf-8")

    code, _, _ = run_cli(replacement_proof, ["7"], cwd=tmp_path)

    assert code == 1
    lines = ledger.read_text(encoding="utf-8").splitlines(keepends=True)
    assert (lines[:2], lines[-1]) == ([SEAM_DONE, REPLACEMENT_DONE], migrate_open)
    pairs = lines[2:-1]
    kinds = [[mark for mark in ("⟦diff-checked⟧", "⟦replacement⟧")
              if ledger_module.has_kind(ledger_module.ledger_steps(line)[0].text, mark)] for line in pairs]
    assert kinds == [["⟦diff-checked⟧"], ["⟦replacement⟧"]] * 2
    named = [("component.py", 'return "[two]"', 'return "[go-red]"')] * 2 + [
        ("component.py", "return 4", "return None")] * 2
    for line, parts in zip(pairs, named, strict=True):
        assert line.startswith("- [ ] ") and line.endswith(" ⟦criterion 3⟧\n")
        assert all(part in line for part in parts)
        assert "⟂" not in line and "⟦two⟧" not in line and "⟦go-red⟧" not in line
    after_built = list(repo.snapshots)[list(repo.snapshots).index(built) + 1:]
    assert [repo.snapshots[rev][0].startswith("plan:") for rev in after_built] == [True]
    assert repo.snapshots[repo.head][1][".tdd/issue-7.md"] == "".join(lines)
    assert run_cli(ledger_growth, [str(planned), str(ledger)], cwd=tmp_path)[0] == 0
    events = (records / "events.jsonl").read_text(encoding="utf-8").splitlines()
    assert [line for line in events if json.loads(line).get("event") == "bail"] == []


def test_6324_commit_that_appends_the_rebuild_pairs_also_commits_the_added_steps_record(
    tmp_path, run_cli, fed_commits, monkeypatch
):
    replacement_proof = importlib.import_module("veri.replacement_proof")
    monkeypatch.setattr(importlib.import_module("surround_mutants"), "probe",
                        lambda row, command: "survived" if row[1] == "return 2" else "red")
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
    (tmp_path / "tests" / "test_component.py").write_text(
        "def test_f1():\n    assert f1() == 1\n", encoding="utf-8")
    ledger.write_text(SEAM_DONE + REPLACEMENT_DONE + MIGRATE_OPEN, encoding="utf-8")
    repo.add("component.py", "tests/test_component.py", ".tdd/issue-7.md")
    built = repo.commit("feat: the new component reads a plan")
    (records / "issue-7-preflight").write_text(f"worktree={tmp_path}\n", encoding="utf-8")
    report = {"type": "result",
              "result": "".join(f"MUTANT: component.py | return {number} | return None\n" for number in range(1, 6))}
    (records / "develop-breaks.out").write_text(json.dumps(report) + "\n", encoding="utf-8")

    code, _, _ = run_cli(replacement_proof, ["7"], cwd=tmp_path)

    appending = list(repo.snapshots)[list(repo.snapshots).index(built) + 1:]
    assert (code, len(appending)) == (1, 1)
    record = repo.snapshots[appending[0]][1].get(".tdd/issue-7-added.md", "")
    assert [line.count("component.py | return 2 | return None") for line in record.splitlines()] == [1, 1]


def test_6324_surviving_row_whose_rebuild_pair_cannot_be_appended_while_a_verifier_runs_exits_2_and_commits_nothing(
    tmp_path, run_cli, fed_commits, monkeypatch
):
    replacement_proof = importlib.import_module("veri.replacement_proof")
    pid_file = importlib.import_module("add_ledger_step").pid_file
    monkeypatch.setattr(pid_file, "recorded_started", lambda tree: "1")
    monkeypatch.setattr(pid_file, "ancestors", lambda: set())
    monkeypatch.setattr(os, "kill", lambda pid, sig: None)
    monkeypatch.setattr(importlib.import_module("surround_mutants"), "probe",
                        lambda row, command: "survived" if row[1] == "return 2" else "red")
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
    (tmp_path / "tests" / "test_component.py").write_text(
        "def test_f1():\n    assert f1() == 1\n", encoding="utf-8")
    ledger.write_text(SEAM_DONE + REPLACEMENT_DONE + MIGRATE_OPEN, encoding="utf-8")
    repo.add("component.py", "tests/test_component.py", ".tdd/issue-7.md")
    built = repo.commit("feat: the new component reads a plan")
    (records / "issue-7-preflight").write_text(f"worktree={tmp_path}\n", encoding="utf-8")
    (records / "verify-red.pid").write_text("111\n", encoding="utf-8")
    report = {"type": "result",
              "result": "".join(f"MUTANT: component.py | return {number} | return None\n" for number in range(1, 6))}
    (records / "develop-breaks.out").write_text(json.dumps(report) + "\n", encoding="utf-8")

    code, _, _ = run_cli(replacement_proof, ["7"], cwd=tmp_path)

    assert (code, ledger.read_text(encoding="utf-8"), repo.head) == (
        2, SEAM_DONE + REPLACEMENT_DONE + MIGRATE_OPEN, built)


REBUILT_PAIR = (
    "- [x] remove the code behind the surviving break component.py | return 9 | return None"
    " ⟦diff-checked⟧ ⟦added⟧ ⟦criterion 1⟧\n"
    "- [x] build the behaviour of the surviving break component.py | return 9 | return None"
    " ⟦replacement⟧ ⟦added⟧ ⟦criterion 1⟧\n")
EARLIER_GROUP = (
    SEAM_DONE.replace("parse", "lex")
    + "- [x] the new lexer reads a token ⟦replacement⟧ ⟦criterion 1⟧\n"
    + REBUILT_PAIR
    + "- [x] move the lexer's callers ⟦phases: migrate, contract-b⟧ ⟦criterion 1⟧ ⟂ migrate done ⟂ contract-b done\n")


@pytest.mark.parametrize("before_migrate, spent", [
    (SEAM_DONE + REPLACEMENT_DONE + REBUILT_PAIR, True),
    (EARLIER_GROUP + SEAM_DONE + REPLACEMENT_DONE, False),
], ids=["rebuild-pair-in-this-group", "rebuild-pair-in-an-earlier-group"])
def test_6324_row_surviving_a_group_that_had_its_rebuild_round_bails_replacement_unproven_and_appends_no_step(
    tmp_path, run_cli, fed_commits, monkeypatch, before_migrate, spent
):
    replacement_proof = importlib.import_module("veri.replacement_proof")
    bails = []

    def call(name, *args, **kw):
        if os.path.basename(name) == "bail.sh":
            note = tmp_path / args[args.index("--note-file") + 1]
            bails.append((args[:2], note.read_text(encoding="utf-8")))
        return 0, "", ""

    monkeypatch.setattr(importlib.import_module("veri.fused"), "call", call)
    monkeypatch.setattr(importlib.import_module("surround_mutants"), "probe",
                        lambda row, command: "survived" if row[1] in {"return 2", "return 4"} else "red")
    repo = fed_commits(branch="tdd/7-x")
    records = tmp_path / ".tdd"
    records.mkdir()
    (tmp_path / "tests").mkdir()
    (tmp_path / "CLAUDE.md").write_text("veri: one test file: pytest \"$1\"\n", encoding="utf-8")
    ledger = records / "issue-7.md"
    ledger.write_text((before_migrate + MIGRATE_OPEN).replace("[x]", "[ ]", 1), encoding="utf-8")
    repo.add("CLAUDE.md", ".tdd/issue-7.md")
    repo.commit("plan")
    (tmp_path / "component.py").write_text(
        "".join(f"def f{number}():\n    return {number}\n" for number in range(1, 6)), encoding="utf-8")
    (tmp_path / "tests" / "test_component.py").write_text(
        "def test_f1():\n    assert f1() == 1\n", encoding="utf-8")
    ledger.write_text(before_migrate + MIGRATE_OPEN, encoding="utf-8")
    repo.add("component.py", "tests/test_component.py", ".tdd/issue-7.md")
    built = repo.commit("feat: the new component reads a plan")
    (records / "issue-7-preflight").write_text(f"worktree={tmp_path}\n", encoding="utf-8")
    report = {"type": "result",
              "result": "".join(f"MUTANT: component.py | return {number} | return None\n" for number in range(1, 6))}
    (records / "develop-breaks.out").write_text(json.dumps(report) + "\n", encoding="utf-8")

    code, _, _ = run_cli(replacement_proof, ["7"], cwd=tmp_path)

    lines = ledger.read_text(encoding="utf-8")
    appended = lines.count("\n") - (before_migrate + MIGRATE_OPEN).count("\n")
    assert (code, [args for args, _ in bails], appended, repo.head == built) == (
        (1, [("7", "replacement-unproven")], 0, True) if spent else (1, [], 4, False))
    for _, note in bails:
        for row in ("return 2", "return 4"):
            assert any("component.py" in line and row in line and "return None" in line for line in note.splitlines())


def test_6324_bail_sh_failing_on_a_row_that_survived_the_rebuild_round_exits_2(
    tmp_path, run_cli, fed_commits, monkeypatch
):
    replacement_proof = importlib.import_module("veri.replacement_proof")
    bails = []

    def call(name, *args, **kw):
        if os.path.basename(name) == "bail.sh":
            bails.append(args[:2])
            return 1, "", ""
        return 0, "", ""

    monkeypatch.setattr(importlib.import_module("veri.fused"), "call", call)
    monkeypatch.setattr(importlib.import_module("surround_mutants"), "probe",
                        lambda row, command: "survived" if row[1] == "return 2" else "red")
    repo = fed_commits(branch="tdd/7-x")
    records = tmp_path / ".tdd"
    records.mkdir()
    (tmp_path / "tests").mkdir()
    (tmp_path / "CLAUDE.md").write_text("veri: one test file: pytest \"$1\"\n", encoding="utf-8")
    ledger = records / "issue-7.md"
    before_migrate = SEAM_DONE + REPLACEMENT_DONE + REBUILT_PAIR
    ledger.write_text((before_migrate + MIGRATE_OPEN).replace("[x]", "[ ]", 1), encoding="utf-8")
    repo.add("CLAUDE.md", ".tdd/issue-7.md")
    repo.commit("plan")
    (tmp_path / "component.py").write_text(
        "".join(f"def f{number}():\n    return {number}\n" for number in range(1, 6)), encoding="utf-8")
    (tmp_path / "tests" / "test_component.py").write_text(
        "def test_f1():\n    assert f1() == 1\n", encoding="utf-8")
    ledger.write_text(before_migrate + MIGRATE_OPEN, encoding="utf-8")
    repo.add("component.py", "tests/test_component.py", ".tdd/issue-7.md")
    repo.commit("feat: the new component reads a plan")
    (records / "issue-7-preflight").write_text(f"worktree={tmp_path}\n", encoding="utf-8")
    report = {"type": "result",
              "result": "".join(f"MUTANT: component.py | return {number} | return None\n" for number in range(1, 6))}
    (records / "develop-breaks.out").write_text(json.dumps(report) + "\n", encoding="utf-8")

    code, _, _ = run_cli(replacement_proof, ["7"], cwd=tmp_path)

    assert (code, bails) == (2, [("7", "replacement-unproven")])


def test_6324_replacement_unproven_bail_passes_replacement_proof_as_the_phase(
    tmp_path, run_cli, fed_commits, monkeypatch
):
    replacement_proof = importlib.import_module("veri.replacement_proof")
    bails = []

    def call(name, *args, **kw):
        if os.path.basename(name) == "bail.sh":
            bails.append(args[:3])
        return 0, "", ""

    monkeypatch.setattr(importlib.import_module("veri.fused"), "call", call)
    monkeypatch.setattr(importlib.import_module("surround_mutants"), "probe",
                        lambda row, command: "survived" if row[1] == "return 2" else "red")
    repo = fed_commits(branch="tdd/7-x")
    records = tmp_path / ".tdd"
    records.mkdir()
    (tmp_path / "tests").mkdir()
    (tmp_path / "CLAUDE.md").write_text("veri: one test file: pytest \"$1\"\n", encoding="utf-8")
    ledger = records / "issue-7.md"
    before_migrate = SEAM_DONE + REPLACEMENT_DONE + REBUILT_PAIR
    ledger.write_text((before_migrate + MIGRATE_OPEN).replace("[x]", "[ ]", 1), encoding="utf-8")
    repo.add("CLAUDE.md", ".tdd/issue-7.md")
    repo.commit("plan")
    (tmp_path / "component.py").write_text(
        "".join(f"def f{number}():\n    return {number}\n" for number in range(1, 6)), encoding="utf-8")
    (tmp_path / "tests" / "test_component.py").write_text(
        "def test_f1():\n    assert f1() == 1\n", encoding="utf-8")
    ledger.write_text(before_migrate + MIGRATE_OPEN, encoding="utf-8")
    repo.add("component.py", "tests/test_component.py", ".tdd/issue-7.md")
    repo.commit("feat: the new component reads a plan")
    (records / "issue-7-preflight").write_text(f"worktree={tmp_path}\n", encoding="utf-8")
    report = {"type": "result",
              "result": "".join(f"MUTANT: component.py | return {number} | return None\n" for number in range(1, 6))}
    (records / "develop-breaks.out").write_text(json.dumps(report) + "\n", encoding="utf-8")

    run_cli(replacement_proof, ["7"], cwd=tmp_path)

    assert bails == [("7", "replacement-unproven", "replacement-proof")]


def test_6324_replacement_unproven_note_writes_each_surviving_row_on_one_line_with_its_ledger_marks_neutralised(
    tmp_path, run_cli, fed_commits, monkeypatch
):
    replacement_proof = importlib.import_module("veri.replacement_proof")
    notes = []

    def call(name, *args, **kw):
        if os.path.basename(name) == "bail.sh":
            notes.append((tmp_path / args[args.index("--note-file") + 1]).read_text(encoding="utf-8"))
        return 0, "", ""

    survivors = {'return "⟦two⟧⟂"', "return 4"}
    monkeypatch.setattr(importlib.import_module("veri.fused"), "call", call)
    monkeypatch.setattr(importlib.import_module("surround_mutants"), "probe",
                        lambda row, command: "survived" if row[1] in survivors else "red")
    repo = fed_commits(branch="tdd/7-x")
    records = tmp_path / ".tdd"
    records.mkdir()
    (tmp_path / "tests").mkdir()
    (tmp_path / "CLAUDE.md").write_text("veri: one test file: pytest \"$1\"\n", encoding="utf-8")
    ledger = records / "issue-7.md"
    before_migrate = SEAM_DONE + REPLACEMENT_DONE + REBUILT_PAIR
    ledger.write_text((before_migrate + MIGRATE_OPEN).replace("[x]", "[ ]", 1), encoding="utf-8")
    repo.add("CLAUDE.md", ".tdd/issue-7.md")
    repo.commit("plan")
    returns = ["1", '"⟦two⟧⟂"', "3", "4", "5"]
    (tmp_path / "component.py").write_text(
        "".join(f"def f{number}():\n    return {value}\n" for number, value in enumerate(returns, 1)),
        encoding="utf-8")
    (tmp_path / "tests" / "test_component.py").write_text(
        "def test_f1():\n    assert f1() == 1\n", encoding="utf-8")
    ledger.write_text(before_migrate + MIGRATE_OPEN, encoding="utf-8")
    repo.add("component.py", "tests/test_component.py", ".tdd/issue-7.md")
    repo.commit("feat: the new component reads a plan")
    (records / "issue-7-preflight").write_text(f"worktree={tmp_path}\n", encoding="utf-8")
    new = {'"⟦two⟧⟂"': '"⟦go-red⟧"', "4": "4\n+ 1"}
    report = {"type": "result",
              "result": "".join(f"MUTANT: component.py | return {value} | return {new.get(value, 'None')}\n"
                                for value in returns)}
    (records / "develop-breaks.out").write_text(json.dumps(report) + "\n", encoding="utf-8")

    run_cli(replacement_proof, ["7"], cwd=tmp_path)

    [note] = notes
    named = [("component.py", 'return "[two]"', 'return "[go-red]"'), ("component.py", "return 4", "return 4 + 1")]
    for line, parts in zip(note.splitlines(), named, strict=True):
        assert all(part in line for part in parts)
        assert not set("⟦⟧⟂") & set(line)


@pytest.mark.parametrize("before_migrate", [
    SEAM_DONE + REPLACEMENT_DONE,
    SEAM_DONE + REPLACEMENT_DONE + REBUILT_PAIR,
], ids=["group-before-its-rebuild-round", "group-after-its-rebuild-round"])
def test_6324_surviving_row_beside_a_row_with_no_answer_exits_2_appends_no_pair_commits_nothing_and_runs_no_bail(
    tmp_path, run_cli, fed_commits, monkeypatch, before_migrate
):
    replacement_proof = importlib.import_module("veri.replacement_proof")
    bails = []

    def call(name, *args, **kw):
        if os.path.basename(name) == "bail.sh":
            bails.append(args[:2])
        return 0, "", ""

    monkeypatch.setattr(importlib.import_module("veri.fused"), "call", call)
    answers = {"return 2": "survived", "return 4": "no-answer"}
    monkeypatch.setattr(importlib.import_module("surround_mutants"), "probe",
                        lambda row, command: answers.get(row[1], "red"))
    repo = fed_commits(branch="tdd/7-x")
    records = tmp_path / ".tdd"
    records.mkdir()
    (tmp_path / "tests").mkdir()
    (tmp_path / "CLAUDE.md").write_text("veri: one test file: pytest \"$1\"\n", encoding="utf-8")
    ledger = records / "issue-7.md"
    ledger.write_text((before_migrate + MIGRATE_OPEN).replace("[x]", "[ ]", 1), encoding="utf-8")
    repo.add("CLAUDE.md", ".tdd/issue-7.md")
    repo.commit("plan")
    (tmp_path / "component.py").write_text(
        "".join(f"def f{number}():\n    return {number}\n" for number in range(1, 6)), encoding="utf-8")
    (tmp_path / "tests" / "test_component.py").write_text(
        "def test_f1():\n    assert f1() == 1\n", encoding="utf-8")
    ledger.write_text(before_migrate + MIGRATE_OPEN, encoding="utf-8")
    repo.add("component.py", "tests/test_component.py", ".tdd/issue-7.md")
    built = repo.commit("feat: the new component reads a plan")
    (records / "issue-7-preflight").write_text(f"worktree={tmp_path}\n", encoding="utf-8")
    report = {"type": "result",
              "result": "".join(f"MUTANT: component.py | return {number} | return None\n" for number in range(1, 6))}
    (records / "develop-breaks.out").write_text(json.dumps(report) + "\n", encoding="utf-8")

    code, _, _ = run_cli(replacement_proof, ["7"], cwd=tmp_path)

    assert (code, bails, ledger.read_text(encoding="utf-8"), repo.head == built) == (
        2, [], before_migrate + MIGRATE_OPEN, True)


def test_6324_later_group_runs_only_its_own_cases_and_is_not_refused_for_an_earlier_groups_pin(
    tmp_path, run_cli, fed_commits, monkeypatch
):
    replacement_proof = importlib.import_module("veri.replacement_proof")
    ran = []

    def probe(row, command):
        ran.append([argument for argument in command if argument.endswith(".test.js")])
        return "red"

    monkeypatch.setattr(importlib.import_module("surround_mutants"), "probe", probe)
    repo = fed_commits(branch="tdd/7-x")
    records = tmp_path / ".tdd"
    records.mkdir()
    (tmp_path / "tests").mkdir()
    (tmp_path / "CLAUDE.md").write_text("veri: one test file: run-tests \"$1\"\n", encoding="utf-8")
    (tmp_path / "component.py").write_text(
        "".join(f"def f{number}():\n    return {number}\n" for number in range(1, 6)), encoding="utf-8")
    ledger = records / "issue-7.md"
    done = [line.replace(old, new)
            for old, new in (("parse", "load"), ("parse", "parse"))
            for line in (SEAM_DONE, REPLACEMENT_DONE.replace("a plan", f"a plan to {new}"),
                         MIGRATE_DONE.replace("the region", f"the {new} region"))]
    lines = [line.replace("[x]", "[ ]").split(" ⟂ ")[0].rstrip("\n") + "\n" for line in done]
    ledger.write_text("".join(lines), encoding="utf-8")
    repo.add("CLAUDE.md", "component.py", ".tdd/issue-7.md")
    repo.commit("plan")

    def case(name):
        return f'test("{name}", () => {{\n  expect({name}()).toBe(1);\n}});\n'

    shared, earlier, pins = "tests/component.test.js", "tests/earlier.test.js", "tests/pins.test.js"
    written = [(shared, case("earlierPin")), (earlier, case("earlierOwn")), None,
               (pins, case("laterPin")), (shared, case("earlierPin") + "\n" + case("laterOwn"))]
    for at, change in enumerate(written):
        lines[at] = done[at]
        ledger.write_text("".join(lines), encoding="utf-8")
        if change:
            (tmp_path / change[0]).write_text(change[1], encoding="utf-8")
            repo.add(change[0])
        repo.add(".tdd/issue-7.md")
        repo.commit(f"step {at + 1}")
    (records / "issue-7-preflight").write_text(f"worktree={tmp_path}\n", encoding="utf-8")
    report = {"type": "result",
              "result": "".join(f"MUTANT: component.py | return {number} | return None\n" for number in range(1, 6))}
    (records / "develop-breaks.out").write_text(json.dumps(report) + "\n", encoding="utf-8")

    code, _, err = run_cli(replacement_proof, ["7"], cwd=tmp_path)

    assert (code, err, ran) == (0, "", [[shared]] * 5)


def test_6324_files_prints_the_non_test_files_the_group_replacement_commits_added_and_still_at_head_and_probes_nothing(
    tmp_path, run_cli, fed_commits, fake_processes, monkeypatch
):
    replacement_proof = importlib.import_module("veri.replacement_proof")
    probed = []
    monkeypatch.setattr(importlib.import_module("surround_mutants"), "probe", lambda *row: probed.append(row) or "red")
    repo = fed_commits(branch="tdd/7-x")
    records = tmp_path / ".tdd"
    records.mkdir()
    (tmp_path / "tests").mkdir()
    ledger = records / "issue-7.md"
    lines = [SEAM_DONE, REPLACEMENT_DONE, REPLACEMENT_DONE.replace("reads", "writes"), MIGRATE_OPEN]
    opened = [line.replace("[x]", "[ ]").split(" ⟂ ")[0].rstrip("\n") + "\n" for line in lines]

    def commit(done, *written, gone=()):
        ledger.write_text("".join(lines[:done] + opened[done:]), encoding="utf-8")
        for path in written:
            (tmp_path / path).write_text(f"# {path} after {done}\n", encoding="utf-8")
        for path in gone:
            (tmp_path / path).unlink()
        repo.add(".tdd/issue-7.md", *written, *gone)
        repo.commit(f"step {done}")

    commit(0, "existing.py")
    commit(1, "seam.py", "tests/test_pins.py")
    commit(2, "reader.py", "dropped.py", "existing.py", "tests/test_reader.py")
    commit(3, "writer.py", "tests/test_writer.py", gone=("dropped.py",))
    (records / "issue-7-preflight").write_text(f"worktree={tmp_path}\n", encoding="utf-8")

    def tree(rev):
        name = rev.rstrip("^").removesuffix("~1")
        number = int((repo.head if name == "HEAD" else name)[1:]) - (name != rev)
        return repo.snapshots[f"c{number}"][1]

    def listed(line, paths):
        end = "\0" if " -z " in line else "\n"
        return 0, "".join(path + end for path in sorted(paths)), ""

    def diff(line, **kwargs):
        revs = [word for part in line.split()[2:] for word in part.split("..") if word[:1] == "c" or word[:4] == "HEAD"]
        before, after = tree(revs[0]), tree(revs[1])
        paths = set(after) - set(before)
        if "--diff-filter=A" not in line.split():
            paths |= {path for path in before if before[path] != after.get(path)}
        return listed(line, paths)

    fake_processes.answers({
        **repo.git_answers(),
        "git diff-tree": diff,
        "git diff": diff,
        "git ls-tree": lambda line, **kwargs: listed(
            line, tree(next(word for word in line.split() if word == "HEAD" or word[1:2].isdigit()))),
    })

    code, out, _ = run_cli(replacement_proof, ["7", "--files"], cwd=tmp_path)

    assert (code, sorted(out.splitlines()), probed) == (0, ["reader.py", "writer.py"], [])


def test_6324_report_with_no_mutant_row_exits_2_and_records_no_proof(tmp_path, run_cli, fed_commits, monkeypatch):
    replacement_proof = importlib.import_module("veri.replacement_proof")
    monkeypatch.setattr(importlib.import_module("surround_mutants"), "probe", lambda row, command: "red")
    repo = fed_commits(branch="tdd/7-x")
    records = tmp_path / ".tdd"
    records.mkdir()
    (tmp_path / "tests").mkdir()
    (tmp_path / "CLAUDE.md").write_text("veri: one test file: pytest \"$1\"\n", encoding="utf-8")
    ledger = records / "issue-7.md"
    ledger.write_text(SEAM_DONE + REPLACEMENT_DONE.replace("[x]", "[ ]") + MIGRATE_OPEN, encoding="utf-8")
    repo.add("CLAUDE.md", ".tdd/issue-7.md")
    repo.commit("plan")
    (tmp_path / "component.py").write_text("def f1():\n    return 1\n", encoding="utf-8")
    (tmp_path / "tests" / "test_component.py").write_text(
        "def test_f1():\n    assert f1() == 1\n", encoding="utf-8")
    ledger.write_text(SEAM_DONE + REPLACEMENT_DONE + MIGRATE_OPEN, encoding="utf-8")
    repo.add("component.py", "tests/test_component.py", ".tdd/issue-7.md")
    built = repo.commit("feat: the new component reads a plan")
    (records / "issue-7-preflight").write_text(f"worktree={tmp_path}\n", encoding="utf-8")
    report = {"type": "result", "result": "I found no break to write.\n"}
    (records / "develop-breaks.out").write_text(json.dumps(report) + "\n", encoding="utf-8")

    code, _, _ = run_cli(replacement_proof, ["7"], cwd=tmp_path)

    assert (code, ledger.read_text(encoding="utf-8"), repo.head == built) == (
        2, SEAM_DONE + REPLACEMENT_DONE + MIGRATE_OPEN, True)


def test_6324_extra_or_unknown_arguments_are_refused_with_the_usage_line_and_exit_2(tmp_path, run_cli):
    replacement_proof = importlib.import_module("veri.replacement_proof")

    answers = [run_cli(replacement_proof, argv, cwd=tmp_path)
               for argv in (["7", "--bogus"], ["7", "--files", "extra"])]

    assert answers == [(2, "", "usage: replacement-proof.sh <n> [--files]\n")] * 2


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


def test_6324_veri_surround_mutants_below_1_with_every_row_red_exits_2_and_records_no_proof(
    tmp_path, run_cli, fed_commits, monkeypatch
):
    replacement_proof = importlib.import_module("veri.replacement_proof")
    monkeypatch.setattr(importlib.import_module("surround_mutants"), "probe", lambda row, command: "red")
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
    (tmp_path / "tests" / "test_component.py").write_text(
        "def test_f1():\n    assert f1() == 1\n", encoding="utf-8")
    ledger.write_text(SEAM_DONE + REPLACEMENT_DONE + MIGRATE_OPEN, encoding="utf-8")
    repo.add("component.py", "tests/test_component.py", ".tdd/issue-7.md")
    built = repo.commit("feat: the new component reads a plan")
    (records / "issue-7-preflight").write_text(f"worktree={tmp_path}\n", encoding="utf-8")
    report = {"type": "result",
              "result": "".join(f"MUTANT: component.py | return {number} | return None\n" for number in range(1, 6))}
    (records / "develop-breaks.out").write_text(json.dumps(report) + "\n", encoding="utf-8")

    code, _, _ = run_cli(replacement_proof, ["7"], env={"VERI_SURROUND_MUTANTS": "0"}, cwd=tmp_path)

    assert (code, ledger.read_text(encoding="utf-8"), repo.head == built) == (
        2, SEAM_DONE + REPLACEMENT_DONE + MIGRATE_OPEN, True)


def test_6324_no_declared_one_test_file_command_exits_2_runs_no_probe_and_records_no_proof(
    tmp_path, run_cli, fed_commits, monkeypatch
):
    replacement_proof = importlib.import_module("veri.replacement_proof")
    probed = []
    monkeypatch.setattr(importlib.import_module("surround_mutants"), "probe", lambda *row: probed.append(row) or "red")
    repo = fed_commits(branch="tdd/7-x")
    records = tmp_path / ".tdd"
    records.mkdir()
    (tmp_path / "tests").mkdir()
    (tmp_path / "CLAUDE.md").write_text("veri: all tests: make test\n", encoding="utf-8")
    ledger = records / "issue-7.md"
    ledger.write_text(SEAM_DONE + REPLACEMENT_DONE.replace("[x]", "[ ]") + MIGRATE_OPEN, encoding="utf-8")
    repo.add("CLAUDE.md", ".tdd/issue-7.md")
    repo.commit("plan")
    (tmp_path / "component.py").write_text("def f1():\n    return 1\n", encoding="utf-8")
    (tmp_path / "tests" / "test_component.py").write_text(
        "def test_f1():\n    assert f1() == 1\n", encoding="utf-8")
    ledger.write_text(SEAM_DONE + REPLACEMENT_DONE + MIGRATE_OPEN, encoding="utf-8")
    repo.add("component.py", "tests/test_component.py", ".tdd/issue-7.md")
    built = repo.commit("feat: the new component reads a plan")
    (records / "issue-7-preflight").write_text(f"worktree={tmp_path}\n", encoding="utf-8")
    report = {"type": "result", "result": "MUTANT: component.py | return 1 | return None\n"}
    (records / "develop-breaks.out").write_text(json.dumps(report) + "\n", encoding="utf-8")

    code, out, _ = run_cli(replacement_proof, ["7"], cwd=tmp_path)

    assert (code, out, probed) == (2, "", [])
    assert (ledger.read_text(encoding="utf-8"), repo.head == built) == (
        SEAM_DONE + REPLACEMENT_DONE + MIGRATE_OPEN, True)


def test_6324_group_with_a_replacement_step_still_open_is_not_ready_though_a_proof_could_run_and_records_nothing(
    tmp_path, run_cli, fed_commits, monkeypatch
):
    replacement_proof = importlib.import_module("veri.replacement_proof")
    probed = []
    monkeypatch.setattr(importlib.import_module("surround_mutants"), "probe", lambda *row: probed.append(row) or "red")
    repo = fed_commits(branch="tdd/7-x")
    records = tmp_path / ".tdd"
    records.mkdir()
    (tmp_path / "tests").mkdir()
    (tmp_path / "CLAUDE.md").write_text("veri: one test file: pytest \"$1\"\n", encoding="utf-8")
    ledger = records / "issue-7.md"
    ledger.write_text(SEAM_DONE + REPLACEMENT_DONE.replace("[x]", "[ ]") + REPLACEMENT_OPEN + MIGRATE_OPEN,
                      encoding="utf-8")
    repo.add("CLAUDE.md", ".tdd/issue-7.md")
    repo.commit("plan")
    (tmp_path / "component.py").write_text(
        "".join(f"def f{number}():\n    return {number}\n" for number in range(1, 6)), encoding="utf-8")
    (tmp_path / "tests" / "test_component.py").write_text(
        "def test_f1():\n    assert f1() == 1\n", encoding="utf-8")
    ledger.write_text(SEAM_DONE + REPLACEMENT_DONE + REPLACEMENT_OPEN + MIGRATE_OPEN, encoding="utf-8")
    repo.add("component.py", "tests/test_component.py", ".tdd/issue-7.md")
    built = repo.commit("feat: the new component reads a plan")
    (records / "issue-7-preflight").write_text(f"worktree={tmp_path}\n", encoding="utf-8")
    report = {"type": "result",
              "result": "".join(f"MUTANT: component.py | return {number} | return None\n" for number in range(1, 6))}
    (records / "develop-breaks.out").write_text(json.dumps(report) + "\n", encoding="utf-8")

    code, out, _ = run_cli(replacement_proof, ["7"], cwd=tmp_path)

    assert (code, out, probed) == (2, "", [])
    assert (ledger.read_text(encoding="utf-8"), repo.head == built) == (
        SEAM_DONE + REPLACEMENT_DONE + REPLACEMENT_OPEN + MIGRATE_OPEN, True)


def test_6324_probe_runs_the_cases_added_by_every_replacement_step_of_the_group_not_only_the_first(
    tmp_path, run_cli, fed_commits, monkeypatch
):
    replacement_proof = importlib.import_module("veri.replacement_proof")
    probed = []
    monkeypatch.setattr(importlib.import_module("surround_mutants"), "probe",
                        lambda row, command: probed.append(command) or "red")
    repo = fed_commits(branch="tdd/7-x")
    records = tmp_path / ".tdd"
    records.mkdir()
    (tmp_path / "tests").mkdir()
    (tmp_path / "CLAUDE.md").write_text("veri: one test file: pytest \"$1\"\n", encoding="utf-8")
    ledger = records / "issue-7.md"
    second_done = REPLACEMENT_DONE.replace("reads", "writes")
    first_open, second_open = (line.replace("[x]", "[ ]") for line in (REPLACEMENT_DONE, second_done))
    ledger.write_text(SEAM_DONE + first_open + second_open + MIGRATE_OPEN, encoding="utf-8")
    repo.add("CLAUDE.md", ".tdd/issue-7.md")
    repo.commit("plan")
    for done, name in ((REPLACEMENT_DONE + second_open, "reader"), (REPLACEMENT_DONE + second_done, "writer")):
        (tmp_path / "tests" / f"test_{name}.py").write_text(f"def test_{name}():\n    pass\n", encoding="utf-8")
        ledger.write_text(SEAM_DONE + done + MIGRATE_OPEN, encoding="utf-8")
        repo.add(f"tests/test_{name}.py", ".tdd/issue-7.md")
        repo.commit(f"feat: the new component {name}")
    (records / "issue-7-preflight").write_text(f"worktree={tmp_path}\n", encoding="utf-8")
    report = {"type": "result",
              "result": "".join(f"MUTANT: component.py | return {number} | return None\n" for number in range(1, 6))}
    (records / "develop-breaks.out").write_text(json.dumps(report) + "\n", encoding="utf-8")

    code, _, err = run_cli(replacement_proof, ["7"], cwd=tmp_path)

    assert (code, err) == (0, "")
    own = ["tests/test_reader.py::test_reader", "tests/test_writer.py::test_writer"]
    assert [[argument for argument in command if "::" in argument] for command in probed] == [own] * 5


def test_6324_js_test_file_whose_added_cases_are_written_with_it_is_run_once_per_row(
    tmp_path, run_cli, fed_commits, monkeypatch
):
    replacement_proof = importlib.import_module("veri.replacement_proof")
    file = "tests/component.test.js"
    ran = []

    def probe(row, command):
        ran.append([argument for argument in command if argument.startswith(file)])
        return "red"

    monkeypatch.setattr(importlib.import_module("surround_mutants"), "probe", probe)
    repo = fed_commits(branch="tdd/7-x")
    records = tmp_path / ".tdd"
    records.mkdir()
    (tmp_path / "tests").mkdir()
    (tmp_path / "CLAUDE.md").write_text("veri: one test file: run-tests \"$1\"\n", encoding="utf-8")
    ledger = records / "issue-7.md"
    ledger.write_text(SEAM_DONE + REPLACEMENT_DONE.replace("[x]", "[ ]") + MIGRATE_OPEN, encoding="utf-8")
    repo.add("CLAUDE.md", ".tdd/issue-7.md")
    repo.commit("plan")
    (tmp_path / "component.py").write_text(
        "".join(f"def f{number}():\n    return {number}\n" for number in range(1, 6)), encoding="utf-8")
    (tmp_path / file).write_text('it("f1", () => {\n  assert.equal(f1(), 1);\n});\n', encoding="utf-8")
    ledger.write_text(SEAM_DONE + REPLACEMENT_DONE + MIGRATE_OPEN, encoding="utf-8")
    repo.add("component.py", file, ".tdd/issue-7.md")
    repo.commit("feat: the new component reads a plan")
    (records / "issue-7-preflight").write_text(f"worktree={tmp_path}\n", encoding="utf-8")
    report = {"type": "result",
              "result": "".join(f"MUTANT: component.py | return {number} | return None\n" for number in range(1, 6))}
    (records / "develop-breaks.out").write_text(json.dumps(report) + "\n", encoding="utf-8")

    code, _, err = run_cli(replacement_proof, ["7"], cwd=tmp_path)

    assert (code, err, ran) == (0, "", [[file]] * 5)


def test_6324_ordinary_diff_checked_step_in_the_group_leaves_its_rebuild_round_so_a_surviving_row_appends_a_pair(
    tmp_path, run_cli, fed_commits, monkeypatch
):
    replacement_proof = importlib.import_module("veri.replacement_proof")
    bails = []

    def call(name, *args, **kw):
        if os.path.basename(name) == "bail.sh":
            bails.append(args[:2])
        return 0, "", ""

    monkeypatch.setattr(importlib.import_module("veri.fused"), "call", call)
    monkeypatch.setattr(importlib.import_module("surround_mutants"), "probe",
                        lambda row, command: "survived" if row[1] == "return 2" else "red")
    repo = fed_commits(branch="tdd/7-x")
    records = tmp_path / ".tdd"
    records.mkdir()
    (tmp_path / "tests").mkdir()
    (tmp_path / "CLAUDE.md").write_text("veri: one test file: pytest \"$1\"\n", encoding="utf-8")
    ledger = records / "issue-7.md"
    before_migrate = (SEAM_DONE + REPLACEMENT_DONE
                      + "- [x] remove the unused import from component.py ⟦diff-checked⟧ ⟦criterion 1⟧\n")
    ledger.write_text((before_migrate + MIGRATE_OPEN).replace("[x]", "[ ]", 1), encoding="utf-8")
    repo.add("CLAUDE.md", ".tdd/issue-7.md")
    repo.commit("plan")
    (tmp_path / "component.py").write_text(
        "".join(f"def f{number}():\n    return {number}\n" for number in range(1, 6)), encoding="utf-8")
    (tmp_path / "tests" / "test_component.py").write_text(
        "def test_f1():\n    assert f1() == 1\n", encoding="utf-8")
    ledger.write_text(before_migrate + MIGRATE_OPEN, encoding="utf-8")
    repo.add("component.py", "tests/test_component.py", ".tdd/issue-7.md")
    repo.commit("feat: the new component reads a plan")
    (records / "issue-7-preflight").write_text(f"worktree={tmp_path}\n", encoding="utf-8")
    report = {"type": "result",
              "result": "".join(f"MUTANT: component.py | return {number} | return None\n" for number in range(1, 6))}
    (records / "develop-breaks.out").write_text(json.dumps(report) + "\n", encoding="utf-8")

    code, _, _ = run_cli(replacement_proof, ["7"], cwd=tmp_path)

    open_steps = [line for line in ledger.read_text(encoding="utf-8").splitlines() if line.startswith("- [ ] ")]
    pair = [[mark for mark in ("⟦diff-checked⟧", "⟦replacement⟧") if mark in line]
            for line in open_steps if "component.py | return 2 | return None" in line]
    assert (code, bails, pair, open_steps[-1] + "\n") == (
        1, [], [["⟦diff-checked⟧"], ["⟦replacement⟧"]], MIGRATE_OPEN)


def test_6324_row_surviving_again_after_the_pair_the_script_itself_appended_bails_and_appends_no_second_pair(
    tmp_path, run_cli, fed_commits, monkeypatch
):
    replacement_proof = importlib.import_module("veri.replacement_proof")
    bails = []

    def call(name, *args, **kw):
        if os.path.basename(name) == "bail.sh":
            bails.append(args[:2])
        return 0, "", ""

    monkeypatch.setattr(importlib.import_module("veri.fused"), "call", call)
    monkeypatch.setattr(importlib.import_module("surround_mutants"), "probe",
                        lambda row, command: "survived" if row[1] == "return 2" else "red")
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
    (tmp_path / "tests" / "test_component.py").write_text(
        "def test_f1():\n    assert f1() == 1\n", encoding="utf-8")
    ledger.write_text(SEAM_DONE + REPLACEMENT_DONE + MIGRATE_OPEN, encoding="utf-8")
    repo.add("component.py", "tests/test_component.py", ".tdd/issue-7.md")
    repo.commit("feat: the new component reads a plan")
    (records / "issue-7-preflight").write_text(f"worktree={tmp_path}\n", encoding="utf-8")
    report = {"type": "result",
              "result": "".join(f"MUTANT: component.py | return {number} | return None\n" for number in range(1, 6))}
    (records / "develop-breaks.out").write_text(json.dumps(report) + "\n", encoding="utf-8")
    first, _, _ = run_cli(replacement_proof, ["7"], cwd=tmp_path)
    appended = ledger.read_text(encoding="utf-8")
    ticked = appended.replace("- [ ] ", "- [x] ", appended.count("- [ ] ") - 1)
    ledger.write_text(ticked, encoding="utf-8")
    repo.add(".tdd/issue-7.md")
    rebuilt = repo.commit("feat: the surviving row is rebuilt")

    second, _, _ = run_cli(replacement_proof, ["7"], cwd=tmp_path)

    assert (first, appended.count("\n"), second, bails, ledger.read_text(encoding="utf-8"), repo.head) == (
        1, 5, 1, [("7", "replacement-unproven")], ticked, rebuilt)


def test_6324_no_argument_is_refused_with_the_usage_line_and_exit_2(tmp_path, run_cli):
    replacement_proof = importlib.import_module("veri.replacement_proof")

    answer = run_cli(replacement_proof, [], cwd=tmp_path)

    assert answer == (2, "", "usage: replacement-proof.sh <n> [--files]\n")


@pytest.mark.parametrize("owed", ["0", "two", "1.5"])
@pytest.mark.parametrize("rebuilt, bailed", [
    ("", []),
    (REBUILT_PAIR, [("7", "replacement-unproven")]),
], ids=["first-round-appends-a-pair", "spent-round-bails"])
def test_6324_surviving_row_exits_1_and_gets_its_pair_or_bail_though_veri_surround_mutants_is_no_whole_number_from_1(
    tmp_path, run_cli, fed_commits, monkeypatch, owed, rebuilt, bailed
):
    replacement_proof = importlib.import_module("veri.replacement_proof")
    bails = []

    def call(name, *args, **kw):
        if os.path.basename(name) == "bail.sh":
            bails.append(args[:2])
        return 0, "", ""

    monkeypatch.setattr(importlib.import_module("veri.fused"), "call", call)
    monkeypatch.setattr(importlib.import_module("surround_mutants"), "probe",
                        lambda row, command: "survived" if row[1] == "return 2" else "red")
    repo = fed_commits(branch="tdd/7-x")
    records = tmp_path / ".tdd"
    records.mkdir()
    (tmp_path / "tests").mkdir()
    (tmp_path / "CLAUDE.md").write_text("veri: one test file: pytest \"$1\"\n", encoding="utf-8")
    ledger = records / "issue-7.md"
    before_migrate = SEAM_DONE + REPLACEMENT_DONE + rebuilt
    ledger.write_text(SEAM_DONE + REPLACEMENT_DONE.replace("[x]", "[ ]") + rebuilt + MIGRATE_OPEN, encoding="utf-8")
    repo.add("CLAUDE.md", ".tdd/issue-7.md")
    repo.commit("plan")
    (tmp_path / "component.py").write_text(
        "".join(f"def f{number}():\n    return {number}\n" for number in range(1, 6)), encoding="utf-8")
    (tmp_path / "tests" / "test_component.py").write_text(
        "def test_f1():\n    assert f1() == 1\n", encoding="utf-8")
    ledger.write_text(before_migrate + MIGRATE_OPEN, encoding="utf-8")
    repo.add("component.py", "tests/test_component.py", ".tdd/issue-7.md")
    repo.commit("feat: the new component reads a plan")
    (records / "issue-7-preflight").write_text(f"worktree={tmp_path}\n", encoding="utf-8")
    report = {"type": "result",
              "result": "".join(f"MUTANT: component.py | return {number} | return None\n" for number in range(1, 6))}
    (records / "develop-breaks.out").write_text(json.dumps(report) + "\n", encoding="utf-8")

    code, _, _ = run_cli(replacement_proof, ["7"], env={"VERI_SURROUND_MUTANTS": owed}, cwd=tmp_path)

    committed = repo.snapshots[repo.head][1][".tdd/issue-7.md"]
    assert committed.startswith(before_migrate) and committed.endswith(MIGRATE_OPEN)
    appended = committed[len(before_migrate):-len(MIGRATE_OPEN)].splitlines()
    assert (code, bails, [line.count("component.py | return 2 | return None") for line in appended]) == (
        1, bailed, [] if bailed else [1, 1])


def real_ready_group(repo):
    """A real git repository at <repo> whose group is ready to prove, with one tracked file modified and one also staged."""
    new_repo(repo, "tdd/7-x")
    git(repo, "config", "user.name", "veri")
    git(repo, "config", "user.email", "veri@example.test")
    commit_all(repo, "plan", **{
        "CLAUDE.md": "veri: one test file: pytest \"$1\"\n",
        "modified.txt": "before\n",
        "staged.txt": "before\n",
        ".tdd__issue-7.md": SEAM_DONE + REPLACEMENT_DONE.replace("[x]", "[ ]") + MIGRATE_OPEN,
    })
    commit_all(repo, "feat: the new component reads a plan", **{
        "component.py": "".join(f"def f{number}():\n    return {number}\n" for number in range(1, 6)),
        "tests__test_component.py": "def test_f1():\n    assert f1() == 1\n",
        ".tdd__issue-7.md": SEAM_DONE + REPLACEMENT_DONE + MIGRATE_OPEN,
    })
    report = {"type": "result",
              "result": "".join(f"MUTANT: component.py | return {number} | return None\n" for number in range(1, 6))}
    (repo / ".tdd" / "develop-breaks.out").write_text(json.dumps(report) + "\n", encoding="utf-8")
    for name in ("modified.txt", "staged.txt"):
        (repo / name).write_text("after\n", encoding="utf-8")
    git(repo, "add", "staged.txt")


@pytest.mark.process("git commit in a scratch repository, then git read back")
def test_6324_commit_that_records_the_proof_carries_only_the_ledger_and_leaves_other_modified_files_uncommitted(
    tmp_path, run_cli, monkeypatch
):
    replacement_proof = importlib.import_module("veri.replacement_proof")
    monkeypatch.setattr(importlib.import_module("surround_mutants"), "probe", lambda row, command: "red")
    real_ready_group(tmp_path)
    built = git(tmp_path, "rev-parse", "HEAD")

    code, _, _ = run_cli(replacement_proof, ["7"], cwd=tmp_path)

    assert (code, git(tmp_path, "diff", "--name-only", built, "HEAD").splitlines()) == (0, [".tdd/issue-7.md"])
    assert git(tmp_path, "diff", "--name-only", "HEAD").splitlines() == ["modified.txt", "staged.txt"]


@pytest.mark.process("git commit in a scratch repository, then git read back")
def test_6324_commit_that_appends_the_rebuild_pairs_carries_only_the_ledger_and_its_added_record(
    tmp_path, run_cli, monkeypatch
):
    replacement_proof = importlib.import_module("veri.replacement_proof")
    monkeypatch.setattr(importlib.import_module("surround_mutants"), "probe",
                        lambda row, command: "survived" if row[1] == "return 2" else "red")
    real_ready_group(tmp_path)
    built = git(tmp_path, "rev-parse", "HEAD")

    code, _, _ = run_cli(replacement_proof, ["7"], cwd=tmp_path)

    assert (code, git(tmp_path, "diff", "--name-only", built, "HEAD").splitlines()) == (
        1, [".tdd/issue-7-added.md", ".tdd/issue-7.md"])
    assert git(tmp_path, "diff", "--name-only", "HEAD").splitlines() == ["modified.txt", "staged.txt"]


def pytest_cases(*names):
    return "".join(f"def test_{name}():\n    assert '{name}'\n\n\n" for name in names)


def go_cases(*names):
    return "package parse\n" + "".join(
        f'\nfunc Test_{name}(t *testing.T) {{\n\tt.Log("{name}")\n}}\n' for name in names)


def shell_cases(*names):
    return "python3 - <<'PY'\n" + pytest_cases(*names) + "PY\n"


@pytest.mark.process("git commits in a scratch repository, then cases_added reading them back")
@pytest.mark.parametrize("write, held, added, moved, answers", [
    (pytest_cases, "tests/test_held.py", "tests/test_added.py", "tests/test_moved.py",
     (["tests/test_held.py::test_new"], ["tests/test_added.py::test_new"], ["tests/test_moved.py::test_old"])),
    (go_cases, "held_test.go", "added_test.go", "moved_test.go",
     (["held_test.go"], ["added_test.go"], ["moved_test.go"])),
    (shell_cases, "tests/held.sh", "tests/added.sh", "tests/moved.sh",
     (["tests/held.sh"], ["tests/added.sh"], ["tests/moved.sh"])),
], ids=["pytest", "go", "shell"])
@pytest.mark.parametrize("change", ["adds-case", "new-file", "renamed-file"])
def test_6647_cases_added_answers_the_cases_a_steps_commit_put_under_a_path(
    tmp_path, monkeypatch, change, write, held, added, moved, answers
):
    replacement_proof = importlib.import_module("veri.replacement_proof")
    step = "the new component reads a plan ⟦replacement⟧ ⟦criterion 1⟧"
    ledger = tmp_path / ".tdd" / "issue-7.md"
    ledger.parent.mkdir()
    ledger.write_text(f"- [ ] {step}\n", encoding="utf-8")
    new_repo(tmp_path, "tdd/7-x")
    (tmp_path / held).parent.mkdir(exist_ok=True)
    (tmp_path / held).write_text(write("old"), encoding="utf-8")
    commit_all(tmp_path, "plan")
    if change == "adds-case":
        (tmp_path / held).write_text(write("old", "new"), encoding="utf-8")
    elif change == "new-file":
        (tmp_path / added).write_text(write("new"), encoding="utf-8")
    else:
        git(tmp_path, "mv", held, moved)
    ledger.write_text(f"- [x] {step}\n", encoding="utf-8")
    commit_all(tmp_path, "feat: the step")
    monkeypatch.chdir(tmp_path)

    answered = replacement_proof.cases_added([step], "7")

    assert answered == answers[["adds-case", "new-file", "renamed-file"].index(change)]


@pytest.mark.process("git commits in a scratch repository, then cases_added reading them back")
@pytest.mark.parametrize("write, held, literal", [
    (pytest_cases, "tests/test_held.py", "'old'"),
    (go_cases, "held_test.go", '"old"'),
    (shell_cases, "tests/held.sh", "'old'"),
], ids=["pytest", "go", "shell"])
def test_6647_cases_added_answers_nothing_for_a_steps_commit_that_only_edits_a_cases_body(
    tmp_path, monkeypatch, write, held, literal
):
    replacement_proof = importlib.import_module("veri.replacement_proof")
    step = "the new component reads a plan ⟦replacement⟧ ⟦criterion 1⟧"
    ledger = tmp_path / ".tdd" / "issue-7.md"
    ledger.parent.mkdir()
    ledger.write_text(f"- [ ] {step}\n", encoding="utf-8")
    new_repo(tmp_path, "tdd/7-x")
    (tmp_path / held).parent.mkdir(exist_ok=True)
    (tmp_path / held).write_text(write("old"), encoding="utf-8")
    commit_all(tmp_path, "plan")
    (tmp_path / held).write_text(write("old").replace(literal, "'edited body'"), encoding="utf-8")
    ledger.write_text(f"- [x] {step}\n", encoding="utf-8")
    commit_all(tmp_path, "feat: the step")
    assert git(tmp_path, "diff", "--name-only", "HEAD~1", "HEAD").splitlines() == [".tdd/issue-7.md", held]
    monkeypatch.chdir(tmp_path)

    answered = replacement_proof.cases_added([step], "7")

    assert answered == []


@pytest.mark.process("git commits in a scratch repository, then cases_added reading them back")
def test_6647_cases_added_answers_the_cases_added_to_a_changed_test_file_whose_name_is_not_utf8(
    tmp_path, monkeypatch
):
    replacement_proof = importlib.import_module("veri.replacement_proof")
    step = "the new component reads a plan ⟦replacement⟧ ⟦criterion 1⟧"
    ledger = tmp_path / ".tdd" / "issue-7.md"
    ledger.parent.mkdir()
    ledger.write_text(f"- [ ] {step}\n", encoding="utf-8")
    new_repo(tmp_path, "tdd/7-x")
    path = os.fsdecode(b"tests/test_held_\xff.py")
    content = tmp_path / "content"

    def stage(*names):
        content.write_text(pytest_cases(*names), encoding="utf-8")
        blob = git(tmp_path, "hash-object", "-w", "content")
        git(tmp_path, "update-index", "--add", "--cacheinfo", "100644", blob, path)
        git(tmp_path, "add", ".tdd/issue-7.md")

    stage("old")
    git(tmp_path, "commit", "-qm", "plan")
    ledger.write_text(f"- [x] {step}\n", encoding="utf-8")
    stage("old", "new")
    git(tmp_path, "commit", "-qm", "feat: the step")
    monkeypatch.chdir(tmp_path)

    answered = replacement_proof.cases_added([step], "7")

    assert answered == [f"{path}::test_new"]


def test_6647_cases_added_reads_no_file_the_steps_commit_did_not_change(
    tmp_path, monkeypatch, fed_commits
):
    replacement_proof = importlib.import_module("veri.replacement_proof")
    case_history = importlib.import_module("case_history")
    step = "the new component reads a plan ⟦replacement⟧ ⟦criterion 1⟧"
    repo = fed_commits(branch="tdd/7-x")
    ledger = tmp_path / ".tdd" / "issue-7.md"
    ledger.parent.mkdir()
    ledger.write_text(f"- [ ] {step}\n", encoding="utf-8")
    (tmp_path / "tests").mkdir()
    (tmp_path / "tests" / "test_held.py").write_text(pytest_cases("old"), encoding="utf-8")
    (tmp_path / "tests" / "test_untouched.py").write_text(pytest_cases("other"), encoding="utf-8")
    (tmp_path / "notes.md").write_text("Call print(x) to see it.\n", encoding="utf-8")
    repo.add(".tdd/issue-7.md", "tests/test_held.py", "tests/test_untouched.py", "notes.md")
    repo.commit("plan")
    (tmp_path / "tests" / "test_held.py").write_text(pytest_cases("old", "new"), encoding="utf-8")
    ledger.write_text(f"- [x] {step}\n", encoding="utf-8")
    repo.add(".tdd/issue-7.md", "tests/test_held.py")
    repo.commit("feat: the step")
    read = set()

    def spy_on(name):
        real = getattr(case_history, name)

        def spy(rev, path, *args, **kwargs):
            read.add(path)
            return real(rev, path, *args, **kwargs)

        monkeypatch.setattr(case_history, name, spy)

    spy_on("text_at")
    spy_on("cases_at")
    monkeypatch.chdir(tmp_path)

    answered = replacement_proof.cases_added([step], "7")

    assert (answered, sorted(read & {"tests/test_untouched.py", "notes.md"})) == (["tests/test_held.py::test_new"], [])


def test_6647_cases_added_reads_at_each_steps_commit_only_the_files_that_commit_changed(
    tmp_path, monkeypatch, fed_commits
):
    replacement_proof = importlib.import_module("veri.replacement_proof")
    case_history = importlib.import_module("case_history")
    steps = [f"the new component reads {what} ⟦replacement⟧ ⟦criterion 1⟧" for what in ("a plan", "a ledger")]
    held = ["tests/test_first.py", "tests/test_second.py"]
    repo = fed_commits(branch="tdd/7-x")
    ledger = tmp_path / ".tdd" / "issue-7.md"
    ledger.parent.mkdir()
    ledger.write_text("".join(f"- [ ] {step}\n" for step in steps), encoding="utf-8")
    (tmp_path / "tests").mkdir()
    for path in held:
        (tmp_path / path).write_text(pytest_cases("old"), encoding="utf-8")
    repo.add(".tdd/issue-7.md", *held)
    repo.commit("plan")
    commits = []
    for done, path in enumerate(held, 1):
        (tmp_path / path).write_text(pytest_cases("old", "new"), encoding="utf-8")
        ledger.write_text("".join(f"- [{'x' if at < done else ' '}] {step}\n" for at, step in enumerate(steps)),
                          encoding="utf-8")
        repo.add(".tdd/issue-7.md", path)
        repo.commit(f"feat: step {done}")
        commits.append(case_history.commit_of("HEAD"))
    read = set()

    def spy_on(name):
        real = getattr(case_history, name)

        def spy(rev, path, *args, **kwargs):
            read.add((rev, path))
            return real(rev, path, *args, **kwargs)

        monkeypatch.setattr(case_history, name, spy)

    spy_on("text_at")
    spy_on("cases_at")
    monkeypatch.chdir(tmp_path)

    answered = replacement_proof.cases_added(steps, "7")

    at_commits = sorted((rev, path) for rev, path in read if rev != "HEAD" and path in held)
    assert (answered, at_commits) == (
        [f"{path}::test_new" for path in held],
        sorted((rev, path) for sha, path in zip(commits, held, strict=True) for rev in (sha, sha + "~1")),
    )
