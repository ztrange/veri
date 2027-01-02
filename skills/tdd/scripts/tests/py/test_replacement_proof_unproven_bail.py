"""In-process cases for veri/replacement_proof.py: the replacement-unproven bail after the rebuild round."""
import importlib
import json
import os

import pytest

from replacement_proof_support import MIGRATE_OPEN, REPLACEMENT_DONE, SEAM_DONE, make_fed_commits


@pytest.fixture
def fed_commits(fed_commits, fake_processes, tmp_path):
    return make_fed_commits(fed_commits, fake_processes, tmp_path)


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
