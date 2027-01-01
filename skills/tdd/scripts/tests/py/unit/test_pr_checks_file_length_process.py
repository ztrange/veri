"""Cases for pr-checks.sh's record of the files left over their limit (#6767) that start a real process."""
import importlib
import os

import pytest
import test_pr_checks

import repo_builder

STEP = "- [x] split `%s`, 450 lines over 400, to reach 400 ⟦file-length⟧ ⟦diff-checked⟧\n"
RECORD = ".tdd/issue-12-file-length"


@pytest.mark.process("pr-checks' git calls in a repository built by repo_builder")
def test_6767_existing_files_that_get_no_step_any_more_are_recorded_and_committed_alone_and_the_checks_go_on(
        tmp_path, monkeypatch, run_cli):
    fused = importlib.import_module("veri.fused")
    pr_checks = importlib.import_module("veri.pr_checks")
    monkeypatch.setattr(pr_checks, "default_branch", lambda wt: "main")
    real = fused.run_script
    wt = repo_builder.new_repo(tmp_path / ".tdd" / "wt" / "12")
    repo_builder.git(wt, "config", "user.name", "veri")
    repo_builder.git(wt, "config", "user.email", "veri@example.test")
    rule = importlib.import_module("veri.ensure_run_state_ignored").RULE
    (wt / ".tdd").mkdir()
    (wt / ".tdd" / "issue-12.md").write_text(
        test_pr_checks.LEDGER + STEP % "src/a.py" + STEP % "src/big file.py" + STEP % "src/done.py")
    base = repo_builder.commit_all(wt, "plan", **{".gitignore": "".join(line + "\n" for line in rule),
                                                  "notes.txt": "one\n"})
    repo_builder.git(wt, "update-ref", "refs/remotes/origin/main", base)
    (wt / ".tdd" / "issue-12-preflight").write_text("worktree=%s\nfast_cmd=make unit\n" % wt)
    (wt / "notes.txt").write_text("staged, not the record's\n")
    repo_builder.git(wt, "add", "notes.txt")
    printed = ("src/a.py 450 400 reach 400\nsrc/left out.py 700 400 reach 600\n"
               "src/big file.py 1200 1000 reach 1000\n")
    fake = test_pr_checks.Fake(wt, {("file-length.sh", None): (1, printed)})

    def answer(name, *args, **kw):
        return (real if os.path.basename(name) == "git" else fake)(name, *args, **kw)

    monkeypatch.setattr(fused, "run_script", answer)
    code, out, err = run_cli(pr_checks, ["12"], cwd=str(tmp_path))

    assert (code, out.splitlines()[-1]) == (0, "candidates="), out + err
    assert "unwired.sh" in fake.names()
    rows = {row[0]: row[1:] for row in (line.split(" | ") for line in (wt / RECORD).read_text().splitlines())}
    assert {path: row[0] for path, row in rows.items()} == {
        "src/a.py": "450", "src/left out.py": "700", "src/big file.py": "1200"}
    stepped, capped = rows["src/a.py"][1], rows["src/left out.py"][1]
    assert rows["src/big file.py"][1] == stepped
    assert "failed" in stepped and "too little" in stepped and "cap" not in stepped, stepped
    assert "cap of 3" in capped and "failed" not in capped, capped
    assert repo_builder.git(wt, "rev-parse", "HEAD~1") == base
    assert repo_builder.git(wt, "show", "--name-only", "--format=", "HEAD") == RECORD
    assert repo_builder.git(wt, "show", "HEAD:" + RECORD) == (wt / RECORD).read_text().strip()


@pytest.mark.process("pr-checks' git calls in a repository built by repo_builder")
def test_6767_a_second_call_with_the_same_files_left_long_makes_no_second_commit_and_the_checks_go_on(
        tmp_path, monkeypatch, run_cli):
    fused = importlib.import_module("veri.fused")
    pr_checks = importlib.import_module("veri.pr_checks")
    monkeypatch.setattr(pr_checks, "default_branch", lambda wt: "main")
    real = fused.run_script
    wt = repo_builder.new_repo(tmp_path / ".tdd" / "wt" / "12")
    repo_builder.git(wt, "config", "user.name", "veri")
    repo_builder.git(wt, "config", "user.email", "veri@example.test")
    (wt / ".tdd").mkdir()
    (wt / ".tdd" / "issue-12.md").write_text(test_pr_checks.LEDGER + STEP % "src/a.py")
    base = repo_builder.commit_all(wt, "plan")
    repo_builder.git(wt, "update-ref", "refs/remotes/origin/main", base)
    (wt / ".tdd" / "issue-12-preflight").write_text("worktree=%s\nfast_cmd=make unit\n" % wt)
    fake = test_pr_checks.Fake(wt, {("file-length.sh", None): (1, "src/a.py 450 400 reach 400\n")})

    def answer(name, *args, **kw):
        return (real if os.path.basename(name) == "git" else fake)(name, *args, **kw)

    monkeypatch.setattr(fused, "run_script", answer)
    code, out, err = run_cli(pr_checks, ["12"], cwd=str(tmp_path))
    assert code == 0, out + err
    first = repo_builder.git(wt, "rev-parse", "HEAD")
    fake.calls.clear()

    code, out, err = run_cli(pr_checks, ["12"], cwd=str(tmp_path))

    assert (code, out.splitlines()[-1]) == (0, "candidates="), out + err
    assert "unwired.sh" in fake.names()
    assert repo_builder.git(wt, "rev-parse", "HEAD") == first

    fake.answers[("file-length.sh", None)] = (1, "src/a.py 430 400 reach 400\n")
    code, out, err = run_cli(pr_checks, ["12"], cwd=str(tmp_path))

    assert code == 0, out + err
    assert repo_builder.git(wt, "rev-parse", "HEAD~1") == first
    assert repo_builder.git(wt, "show", "HEAD:" + RECORD).split(" | ")[:2] == ["src/a.py", "430"]


@pytest.mark.process("pr-checks' git calls in a repository built by repo_builder")
def test_6767_a_pass_that_finds_no_file_left_long_removes_the_committed_record_in_a_commit_of_its_own_and_goes_on(
        tmp_path, monkeypatch, run_cli):
    fused = importlib.import_module("veri.fused")
    pr_checks = importlib.import_module("veri.pr_checks")
    monkeypatch.setattr(pr_checks, "default_branch", lambda wt: "main")
    real = fused.run_script
    wt = repo_builder.new_repo(tmp_path / ".tdd" / "wt" / "12")
    repo_builder.git(wt, "config", "user.name", "veri")
    repo_builder.git(wt, "config", "user.email", "veri@example.test")
    (wt / ".tdd").mkdir()
    (wt / ".tdd" / "issue-12.md").write_text(test_pr_checks.LEDGER + STEP % "src/a.py")
    base = repo_builder.commit_all(wt, "plan", **{"notes.txt": "one\n"})
    repo_builder.git(wt, "update-ref", "refs/remotes/origin/main", base)
    (wt / ".tdd" / "issue-12-preflight").write_text("worktree=%s\nfast_cmd=make unit\n" % wt)
    fake = test_pr_checks.Fake(wt, {("file-length.sh", None): (1, "src/a.py 450 400 reach 400\n")})

    def answer(name, *args, **kw):
        return (real if os.path.basename(name) == "git" else fake)(name, *args, **kw)

    monkeypatch.setattr(fused, "run_script", answer)
    code, out, err = run_cli(pr_checks, ["12"], cwd=str(tmp_path))
    assert code == 0, out + err
    earlier = repo_builder.git(wt, "rev-parse", "HEAD")
    assert repo_builder.git(wt, "ls-files", "--", RECORD) == RECORD
    (wt / "notes.txt").write_text("staged, not the record's\n")
    repo_builder.git(wt, "add", "notes.txt")
    fake.calls.clear()

    fake.answers[("file-length.sh", None)] = (0, "")
    code, out, err = run_cli(pr_checks, ["12"], cwd=str(tmp_path))

    assert (code, out.splitlines()[-1]) == (0, "candidates="), out + err
    assert "unwired.sh" in fake.names()
    assert not (wt / RECORD).exists()
    assert repo_builder.git(wt, "rev-parse", "HEAD~1") == earlier
    assert repo_builder.git(wt, "show", "--name-status", "--format=", "HEAD") == "D\t" + RECORD
    assert repo_builder.git(wt, "diff", "--cached", "--name-only") == "notes.txt"
