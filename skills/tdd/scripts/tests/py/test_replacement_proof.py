"""In-process cases for veri/replacement_proof.py, the module replacement-proof.sh is a shim over."""
import importlib
import json

import pytest

from replacement_proof_support import (
    MIGRATE_DONE,
    MIGRATE_OPEN,
    REPLACEMENT_DONE,
    REPLACEMENT_OPEN,
    SEAM_DONE,
    make_fed_commits,
)
from repo_builder import commit_all, git, new_repo


@pytest.fixture
def fed_commits(fed_commits, fake_processes, tmp_path):
    return make_fed_commits(fed_commits, fake_processes, tmp_path)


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


def test_6324_no_argument_is_refused_with_the_usage_line_and_exit_2(tmp_path, run_cli):
    replacement_proof = importlib.import_module("veri.replacement_proof")

    answer = run_cli(replacement_proof, [], cwd=tmp_path)

    assert answer == (2, "", "usage: replacement-proof.sh <n> [--files]\n")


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
