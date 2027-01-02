"""In-process cases for veri/replacement_proof.py: the rebuild pair a surviving row appends."""
import importlib
import json
import os

import pytest

from replacement_proof_support import MIGRATE_OPEN, REPLACEMENT_DONE, SEAM_DONE, make_fed_commits


@pytest.fixture
def fed_commits(fed_commits, fake_processes, tmp_path):
    return make_fed_commits(fed_commits, fake_processes, tmp_path)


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
