"""Cases for rebase-onto-default.sh and veri/rebase_onto_default.py that start a real process."""
import importlib
import json
import os
import pathlib
import shutil
import subprocess
import sys

import pytest

from conftest import SCRIPTS


@pytest.fixture
def rebase_onto_default():
    return importlib.import_module("veri.rebase_onto_default")


@pytest.mark.process("git: a real clone rebased onto an origin that moved")
def test_main_rebases_a_real_branch_behind_origin_main_exits_0_prints_the_pre_rebase_and_onto_shas_and_keeps_its_commit_on_top(
        monkeypatch, tmp_path, rebase_onto_default, run_cli):
    for who in ("AUTHOR", "COMMITTER"):
        monkeypatch.setenv(f"GIT_{who}_NAME", "veri")
        monkeypatch.setenv(f"GIT_{who}_EMAIL", "veri@example.test")

    def git(repo, *args):
        return subprocess.run(["git", "-C", str(repo), *args], check=True, text=True,
                              stdout=subprocess.PIPE, stderr=subprocess.DEVNULL).stdout.strip()

    def commit(repo, name, body, message):
        (repo / name).write_text(body)
        git(repo, "add", "-A")
        git(repo, "commit", "-q", "-m", message)

    origin, seed, clone = tmp_path / "origin.git", tmp_path / "seed", tmp_path / "clone"
    subprocess.run(["git", "init", "-q", "--bare", "-b", "main", str(origin)], check=True)
    subprocess.run(["git", "init", "-q", "-b", "main", str(seed)], check=True)
    commit(seed, "file.txt", "base\n", "initial")
    git(seed, "push", "-q", str(origin), "main")
    subprocess.run(["git", "clone", "-q", str(origin), str(clone)], check=True, stderr=subprocess.DEVNULL)
    git(clone, "checkout", "-q", "-b", "tdd/1-a-run")
    commit(clone, "work.txt", "the run's work\n", "feat: a step's green commit (#1)")
    commit(seed, "other.txt", "another run's work\n", "feat: another run merged (#2)")
    git(seed, "push", "-q", str(origin), "main")
    pre = git(clone, "rev-parse", "HEAD")
    onto = git(seed, "rev-parse", "HEAD")
    (clone / ".tdd").mkdir()  # a main clone's run state, ignored
    (clone / ".git" / "info" / "exclude").write_text(".tdd/\n")

    code, out, err = run_cli(rebase_onto_default, [], cwd=clone, env={"VERI_STATE_LABEL_ISSUE": "1"})

    assert (code, out, err) == (0, f"{pre}\n{onto}\n", "")
    # a main working tree: the stage lines reach the issue's journal alone, never its .tdd/events.jsonl (#4866)
    journal, = tmp_path.glob("runs/*/1.jsonl")
    marks = [json.loads(line) for line in journal.read_text().splitlines()]
    assert ((clone / ".tdd" / "events.jsonl").exists(), [(m["event"], m["stage"], m.get("status"), m["issue"]) for m in marks]) == (
        False, [("stage-start", "rebase", None, "1"), ("stage-end", "rebase", "0", "1")])
    assert git(clone, "rev-parse", "HEAD~1") == onto
    assert git(clone, "log", "-1", "--format=%s") == "feat: a step's green commit (#1)"
    assert git(clone, "status", "--porcelain=v1", "--untracked-files=all") == ""


@pytest.mark.process("git: a real clone with tracked changes outside .tdd, refused before any rebase")
def test_main_refuses_with_2_naming_each_tracked_change_outside_tdd_and_starts_no_rebase_2576(
        monkeypatch, tmp_path, rebase_onto_default, run_cli):
    for who in ("AUTHOR", "COMMITTER"):
        monkeypatch.setenv(f"GIT_{who}_NAME", "veri")
        monkeypatch.setenv(f"GIT_{who}_EMAIL", "veri@example.test")

    def git(repo, *args):
        return subprocess.run(["git", "-C", str(repo), *args], check=True, text=True,
                              stdout=subprocess.PIPE, stderr=subprocess.DEVNULL).stdout.strip()

    def commit(repo, name, body, message):
        (repo / name).write_text(body)
        git(repo, "add", "-A")
        git(repo, "commit", "-q", "-m", message)

    origin, seed, clone = tmp_path / "origin.git", tmp_path / "seed", tmp_path / "clone"
    subprocess.run(["git", "init", "-q", "--bare", "-b", "main", str(origin)], check=True)
    subprocess.run(["git", "init", "-q", "-b", "main", str(seed)], check=True)
    commit(seed, "file.txt", "base\n", "initial")
    git(seed, "push", "-q", str(origin), "main")
    subprocess.run(["git", "clone", "-q", str(origin), str(clone)], check=True, stderr=subprocess.DEVNULL)
    git(clone, "checkout", "-q", "-b", "tdd/1-a-run")
    commit(clone, "work.txt", "the run's work\n", "feat: a step's green commit (#1)")
    commit(seed, "other.txt", "another run's work\n", "feat: another run merged (#2)")
    git(seed, "push", "-q", str(origin), "main")
    (clone / "file.txt").write_text("dirt\n")
    (clone / "work.txt").write_text("more dirt\n")
    pre = git(clone, "rev-parse", "HEAD")

    code, out, err = run_cli(rebase_onto_default, [], cwd=clone)

    assert (code, out) == (2, "")
    assert "file.txt" in err and "work.txt" in err
    assert err.startswith("rebase-onto-default: ")
    assert git(clone, "rev-parse", "HEAD") == pre
    assert (clone / "file.txt").read_text() == "dirt\n"
    assert (clone / "work.txt").read_text() == "more dirt\n"


@pytest.mark.process("git: real clones left untouched by an up-to-date run and by an aborted conflicting rebase")
def test_main_leaves_head_the_tree_and_the_rebase_state_untouched_when_up_to_date_with_3_and_when_a_rebase_conflicts_with_1_under_either_backend(
        monkeypatch, tmp_path, rebase_onto_default, run_cli):
    for who in ("AUTHOR", "COMMITTER"):
        monkeypatch.setenv(f"GIT_{who}_NAME", "veri")
        monkeypatch.setenv(f"GIT_{who}_EMAIL", "veri@example.test")

    def git(repo, *args):
        return subprocess.run(["git", "-C", str(repo), *args], check=True, text=True,
                              stdout=subprocess.PIPE, stderr=subprocess.DEVNULL).stdout.strip()

    def commit(repo, files, message, *flags):
        for name, body in files.items():
            (repo / name).write_text(body)
        git(repo, "add", "-A")
        git(repo, "commit", "-q", *flags, "-m", message)

    def fixture(name, backend=None):
        root = tmp_path / name
        origin, seed, clone = root / "origin.git", root / "seed", root / "clone"
        root.mkdir()
        subprocess.run(["git", "init", "-q", "--bare", "-b", "main", str(origin)], check=True)
        subprocess.run(["git", "init", "-q", "-b", "main", str(seed)], check=True)
        commit(seed, {"file.txt": "base\n"}, "initial")
        git(seed, "push", "-q", str(origin), "main")
        subprocess.run(["git", "clone", "-q", str(origin), str(clone)], check=True,
                       stderr=subprocess.DEVNULL)
        if backend:
            git(clone, "config", "rebase.backend", backend)
        git(clone, "checkout", "-q", "-b", "tdd/1-a-run")
        return seed, origin, clone

    def untouched(clone, pre, code, out, err, want_code, want_out):
        assert code == want_code
        assert (err == "") == (want_code == 3)
        assert sorted(out.split()) == want_out
        assert git(clone, "rev-parse", "HEAD") == pre
        # The branch-base record is the run's own, ignored in a real run's .tdd/ (#4374).
        assert git(clone, "status", "--porcelain=v1", "--untracked-files=all", "--",
                   ".", ":!.tdd/issue-1-branch-base") == ""
        for d in ("rebase-merge", "rebase-apply"):
            assert not os.path.exists(git(clone, "rev-parse", "--path-format=absolute", "--git-path", d))

    seed, origin, clone = fixture("up-to-date")
    commit(clone, {"work.txt": "the run's work\n"}, "feat: a step's green commit (#1)")
    git(clone, "fetch", "-q", "origin")
    pre = git(clone, "rev-parse", "HEAD")
    untouched(clone, pre, *run_cli(rebase_onto_default, [], cwd=clone), 3, [])

    for backend in (None, "apply"):
        seed, origin, clone = fixture(f"conflict-{backend}", backend)
        commit(clone, {"work.txt": "the run's work\n", "file.txt": "the run's edit\n"},
               "feat: a step's green commit (#1)")
        commit(seed, {"file.txt": "another run's edit\n", "work.txt": "another run's work\n"},
               "feat: another run merged (#2)")
        git(seed, "push", "-q", str(origin), "main")
        pre = git(clone, "rev-parse", "HEAD")
        untouched(clone, pre, *run_cli(rebase_onto_default, [], cwd=clone), 1, ["file.txt", "work.txt"])


@pytest.mark.process("git: a real clone whose conflicting rebase is resolved by hand, then re-recorded with --resolved")
def test_main_resolved_re_records_the_branch_base_as_the_onto_sha_a_hand_resolved_conflicting_rebase_landed_on_and_exits_0_4553(
        monkeypatch, tmp_path, rebase_onto_default, run_cli):
    for who in ("AUTHOR", "COMMITTER"):
        monkeypatch.setenv(f"GIT_{who}_NAME", "veri")
        monkeypatch.setenv(f"GIT_{who}_EMAIL", "veri@example.test")

    def git(repo, *args):
        return subprocess.run(["git", "-C", str(repo), *args], check=True, text=True,
                              stdout=subprocess.PIPE, stderr=subprocess.DEVNULL).stdout.strip()

    def commit(repo, name, body, message):
        (repo / name).write_text(body)
        git(repo, "add", "-A")
        git(repo, "commit", "-q", "-m", message)

    origin, seed, clone = tmp_path / "origin.git", tmp_path / "seed", tmp_path / "clone"
    subprocess.run(["git", "init", "-q", "--bare", "-b", "main", str(origin)], check=True)
    subprocess.run(["git", "init", "-q", "-b", "main", str(seed)], check=True)
    commit(seed, "file.txt", "base\n", "initial")
    git(seed, "push", "-q", str(origin), "main")
    subprocess.run(["git", "clone", "-q", str(origin), str(clone)], check=True, stderr=subprocess.DEVNULL)
    old_base = git(clone, "rev-parse", "HEAD")
    (clone / ".git" / "info" / "exclude").write_text(".tdd/\n")
    (clone / ".tdd").mkdir()
    record = clone / ".tdd" / "issue-1-branch-base"
    record.write_text(f"{old_base}\n")  # preflight's record at the cut
    git(clone, "checkout", "-q", "-b", "tdd/1-a-run")
    commit(clone, "file.txt", "the run's edit\n", "feat: a step's green commit (#1)")
    commit(seed, "file.txt", "another run's edit\n", "feat: another run merged (#2)")
    git(seed, "push", "-q", str(origin), "main")
    onto = git(seed, "rev-parse", "HEAD")

    assert run_cli(rebase_onto_default, [], cwd=clone)[0] == 1
    # The develop-rebase leaf redoes the rebase onto <onto-sha> and resolves it.
    subprocess.run(["git", "-C", str(clone), "rebase", onto], text=True,
                   stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    (clone / "file.txt").write_text("both edits\n")
    git(clone, "add", "file.txt")
    git(clone, "-c", "core.editor=true", "rebase", "--continue")
    assert git(clone, "rev-parse", "HEAD~1") == onto
    assert record.read_text() == f"{old_base}\n"

    code, out, err = run_cli(rebase_onto_default, ["--resolved", onto], cwd=clone)

    assert (code, err) == (0, "")
    assert record.read_text() == f"{onto}\n"


@pytest.mark.process("rebase-onto-default.sh run through a symlink to the skill directory, from the caller's clone")
def test_main_run_through_a_symlink_from_another_directory_rebases_the_callers_clone_and_never_the_skills_repository(
        monkeypatch, tmp_path):
    for who in ("AUTHOR", "COMMITTER"):
        monkeypatch.setenv(f"GIT_{who}_NAME", "veri")
        monkeypatch.setenv(f"GIT_{who}_EMAIL", "veri@example.test")
    skill = os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))

    def git(repo, *args):
        return subprocess.run(["git", "-C", str(repo), *args], check=True, text=True,
                              stdout=subprocess.PIPE, stderr=subprocess.DEVNULL).stdout.strip()

    def commit(repo, name, body, message):
        (repo / name).write_text(body)
        git(repo, "add", "-A")
        git(repo, "commit", "-q", "-m", message)

    origin, seed, clone = tmp_path / "origin.git", tmp_path / "seed", tmp_path / "clone"
    subprocess.run(["git", "init", "-q", "--bare", "-b", "main", str(origin)], check=True)
    subprocess.run(["git", "init", "-q", "-b", "main", str(seed)], check=True)
    commit(seed, "file.txt", "base\n", "initial")
    git(seed, "push", "-q", str(origin), "main")
    subprocess.run(["git", "clone", "-q", str(origin), str(clone)], check=True, stderr=subprocess.DEVNULL)
    git(clone, "checkout", "-q", "-b", "tdd/1-a-run")
    commit(clone, "work.txt", "the run's work\n", "feat: a step's green commit (#1)")
    commit(seed, "other.txt", "another run's work\n", "feat: another run merged (#2)")
    git(seed, "push", "-q", str(origin), "main")
    git(clone, "fetch", "-q", "origin")
    pre = git(clone, "rev-parse", "HEAD")
    onto = git(clone, "rev-parse", "origin/main")
    skill_head = git(skill, "rev-parse", "HEAD")
    (tmp_path / "linked-skill").symlink_to(skill, target_is_directory=True)

    done = subprocess.run([str(tmp_path / "linked-skill" / "scripts" / "rebase-onto-default.sh")],
                          cwd=clone, text=True, stdout=subprocess.PIPE, stderr=subprocess.PIPE)

    assert (done.returncode, done.stdout, done.stderr) == (0, f"{pre}\n{onto}\n", "")
    assert git(clone, "rev-parse", "HEAD~1") == onto
    assert git(skill, "rev-parse", "HEAD") == skill_head


@pytest.mark.process("git: a real resumed worktree whose tracked ledger carries an uncommitted append, discarded by the resume's own commands, then rebased onto a default branch that moved twice")
def test_main_after_the_resume_discard_rebases_a_ledger_with_an_uncommitted_append_and_keeps_the_append_across_two_resumes_1547(
        monkeypatch, tmp_path, rebase_onto_default, run_cli):
    for who in ("AUTHOR", "COMMITTER"):
        monkeypatch.setenv(f"GIT_{who}_NAME", "veri")
        monkeypatch.setenv(f"GIT_{who}_EMAIL", "veri@example.test")
    discard = str(pathlib.Path(__file__).resolve().parents[2] / "resume-clean.sh")

    def git(repo, *args):
        return subprocess.run(["git", "-C", str(repo), *args], check=True, text=True,
                              stdout=subprocess.PIPE, stderr=subprocess.DEVNULL).stdout.strip()

    def commit(repo, name, body, message):
        (repo / name).parent.mkdir(exist_ok=True)
        (repo / name).write_text(body)
        git(repo, "add", "-A")
        git(repo, "commit", "-q", "-m", message)

    def resume(clone):
        subprocess.run([discard], cwd=clone, check=True,
                       stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        return run_cli(rebase_onto_default, [], cwd=clone)[0]

    origin, seed, clone = tmp_path / "origin.git", tmp_path / "seed", tmp_path / "clone"
    subprocess.run(["git", "init", "-q", "--bare", "-b", "main", str(origin)], check=True)
    subprocess.run(["git", "init", "-q", "-b", "main", str(seed)], check=True)
    commit(seed, "file.txt", "base\n", "initial")
    git(seed, "push", "-q", str(origin), "main")
    subprocess.run(["git", "clone", "-q", str(origin), str(clone)], check=True, stderr=subprocess.DEVNULL)
    git(clone, "checkout", "-q", "-b", "tdd/1-a-run")
    commit(clone, ".tdd/issue-1.md", "- [x] step one\n", "plan: scope #1 (#1)")
    commit(clone, "work.txt", "the run's work\n", "feat: a step's green commit (#1)")
    ledger = clone / ".tdd" / "issue-1.md"
    ledger.write_text(ledger.read_text() + "- [ ] step two ⟦added⟧\n")

    expected = "- [x] step one\n- [ ] step two ⟦added⟧\n"

    commit(seed, "other.txt", "another run's work\n", "feat: another run merged (#2)")
    git(seed, "push", "-q", str(origin), "main")
    assert resume(clone) == 0
    assert ledger.read_text() == expected

    commit(seed, "third.txt", "a third run's work\n", "feat: a third run merged (#3)")
    git(seed, "push", "-q", str(origin), "main")
    assert resume(clone) == 0
    assert ledger.read_text() == expected


@pytest.mark.process("git and tick-ledger.sh: a real resumed worktree whose ledger tick was written before a green commit that the kill prevented, discarded by the resume's own commands, then rebased")
def test_main_after_the_resume_discard_leaves_a_tick_whose_green_commit_never_landed_unticked_and_keeps_other_appends_1547(
        monkeypatch, tmp_path, rebase_onto_default, run_cli):
    for who in ("AUTHOR", "COMMITTER"):
        monkeypatch.setenv(f"GIT_{who}_NAME", "veri")
        monkeypatch.setenv(f"GIT_{who}_EMAIL", "veri@example.test")
    scripts = pathlib.Path(__file__).resolve().parents[2]
    discard = str(pathlib.Path(__file__).resolve().parents[2] / "resume-clean.sh")

    def git(repo, *args):
        return subprocess.run(["git", "-C", str(repo), *args], check=True, text=True,
                              stdout=subprocess.PIPE, stderr=subprocess.DEVNULL).stdout.strip()

    def commit(repo, name, body, message):
        (repo / name).parent.mkdir(exist_ok=True)
        (repo / name).write_text(body)
        git(repo, "add", "-A")
        git(repo, "commit", "-q", "-m", message)

    origin, seed, clone = tmp_path / "origin.git", tmp_path / "seed", tmp_path / "clone"
    subprocess.run(["git", "init", "-q", "--bare", "-b", "main", str(origin)], check=True)
    subprocess.run(["git", "init", "-q", "-b", "main", str(seed)], check=True)
    commit(seed, "file.txt", "base\n", "initial")
    git(seed, "push", "-q", str(origin), "main")
    subprocess.run(["git", "clone", "-q", str(origin), str(clone)], check=True, stderr=subprocess.DEVNULL)
    git(clone, "checkout", "-q", "-b", "tdd/1-a-run")
    commit(clone, ".tdd/issue-1.md", "- [ ] step one\n- [ ] step two\n", "plan: scope #1 (#1)")
    commit(clone, "work.txt", "before the green\n", "test: a red (#1)")
    ledger = clone / ".tdd" / "issue-1.md"
    subprocess.run([str(scripts / "tick-ledger.sh"), "--refactor-pending", str(ledger), "step one"], check=True)
    ledger.write_text(ledger.read_text() + "- [ ] step three ⟦added⟧\n")
    (clone / "work.txt").write_text("the green code, killed before its commit\n")

    commit(seed, "other.txt", "another run's work\n", "feat: another run merged (#2)")
    git(seed, "push", "-q", str(origin), "main")
    subprocess.run([discard], cwd=clone, check=True,
                   stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    assert run_cli(rebase_onto_default, [], cwd=clone)[0] == 0

    assert (clone / "work.txt").read_text() == "before the green\n"
    assert ledger.read_text() == "- [ ] step one\n- [ ] step two\n- [ ] step three ⟦added⟧\n"


@pytest.mark.process("git: a real resumed worktree whose uncommitted .tdd/ append no longer applies once the rebase moved the lines around it")
def test_main_stops_with_exit_2_naming_the_file_and_the_kept_appends_when_they_cannot_be_reapplied_after_the_rebase_1547(
        monkeypatch, tmp_path, rebase_onto_default, run_cli):
    for who in ("AUTHOR", "COMMITTER"):
        monkeypatch.setenv(f"GIT_{who}_NAME", "veri")
        monkeypatch.setenv(f"GIT_{who}_EMAIL", "veri@example.test")

    def git(repo, *args):
        return subprocess.run(["git", "-C", str(repo), *args], check=True, text=True,
                              stdout=subprocess.PIPE, stderr=subprocess.DEVNULL).stdout.strip()

    def commit(repo, name, body, message):
        (repo / name).parent.mkdir(exist_ok=True)
        (repo / name).write_text(body)
        git(repo, "add", "-A")
        git(repo, "commit", "-q", "-m", message)

    origin, seed, clone = tmp_path / "origin.git", tmp_path / "seed", tmp_path / "clone"
    subprocess.run(["git", "init", "-q", "--bare", "-b", "main", str(origin)], check=True)
    subprocess.run(["git", "init", "-q", "-b", "main", str(seed)], check=True)
    commit(seed, ".tdd/notes.md", "a\nb\nc\n", "initial")
    git(seed, "push", "-q", str(origin), "main")
    subprocess.run(["git", "clone", "-q", str(origin), str(clone)], check=True, stderr=subprocess.DEVNULL)
    git(clone, "checkout", "-q", "-b", "tdd/1-a-run")
    commit(clone, "work.txt", "the run's work\n", "feat: a step's green commit (#1)")
    notes = clone / ".tdd" / "notes.md"
    notes.write_text("a\nb\nc\nd\n")
    commit(seed, ".tdd/notes.md", "a\nb\nchanged\n", "feat: another run merged (#2)")
    git(seed, "push", "-q", str(origin), "main")

    code, _, err = run_cli(rebase_onto_default, [], cwd=clone)

    kept = [pathlib.Path(token) if os.path.isabs(token) else clone / token for token in err.split()]
    kept = [path for path in kept if path.is_file() and path != notes and "+d\n" in path.read_text()]
    assert (code, ".tdd/notes.md" in err, len(kept)) == (2, True, 1)


@pytest.mark.process("git, tick-ledger.sh and add-ledger-step.sh: a real resumed worktree whose ledger carries an append right after a step ticked in the same uncommitted change, discarded by the resume's own commands, then rebased")
def test_main_after_the_resume_discard_keeps_an_append_right_after_a_tick_whose_green_commit_never_landed_and_unticks_the_step_1547(
        monkeypatch, tmp_path, rebase_onto_default, run_cli):
    for who in ("AUTHOR", "COMMITTER"):
        monkeypatch.setenv(f"GIT_{who}_NAME", "veri")
        monkeypatch.setenv(f"GIT_{who}_EMAIL", "veri@example.test")
    scripts = pathlib.Path(__file__).resolve().parents[2]
    discard = str(pathlib.Path(__file__).resolve().parents[2] / "resume-clean.sh")

    def git(repo, *args):
        return subprocess.run(["git", "-C", str(repo), *args], check=True, text=True,
                              stdout=subprocess.PIPE, stderr=subprocess.DEVNULL).stdout.strip()

    def commit(repo, name, body, message):
        (repo / name).parent.mkdir(exist_ok=True)
        (repo / name).write_text(body)
        git(repo, "add", "-A")
        git(repo, "commit", "-q", "-m", message)

    origin, seed, clone = tmp_path / "origin.git", tmp_path / "seed", tmp_path / "clone"
    subprocess.run(["git", "init", "-q", "--bare", "-b", "main", str(origin)], check=True)
    subprocess.run(["git", "init", "-q", "-b", "main", str(seed)], check=True)
    commit(seed, "file.txt", "base\n", "initial")
    git(seed, "push", "-q", str(origin), "main")
    subprocess.run(["git", "clone", "-q", str(origin), str(clone)], check=True, stderr=subprocess.DEVNULL)
    git(clone, "checkout", "-q", "-b", "tdd/1-a-run")
    commit(clone, ".tdd/issue-1.md", "- [ ] step one\n- [ ] step two\n", "plan: scope #1 (#1)")
    commit(clone, "work.txt", "before the green\n", "test: a red (#1)")
    ledger = clone / ".tdd" / "issue-1.md"
    subprocess.run([str(scripts / "tick-ledger.sh"), "--refactor-pending", str(ledger), "step one"], check=True)
    subprocess.run([str(scripts / "add-ledger-step.sh"), str(ledger), "after", "step one", "step added"], check=True)
    (clone / "work.txt").write_text("the green code, killed before its commit\n")

    commit(seed, "other.txt", "another run's work\n", "feat: another run merged (#2)")
    git(seed, "push", "-q", str(origin), "main")
    subprocess.run([discard], cwd=clone, check=True,
                   stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    assert run_cli(rebase_onto_default, [], cwd=clone)[0] == 0

    assert ledger.read_text() == "- [ ] step one\n- [ ] step added ⟦added⟧\n- [ ] step two\n"


@pytest.mark.process("git: a real resumed worktree whose ledger's last committed line has no trailing newline and carries an uncommitted append, discarded by the resume's own commands, then rebased")
def test_main_after_the_resume_discard_keeps_an_append_to_a_ledger_whose_last_committed_line_had_no_trailing_newline_1547(
        monkeypatch, tmp_path, rebase_onto_default, run_cli):
    for who in ("AUTHOR", "COMMITTER"):
        monkeypatch.setenv(f"GIT_{who}_NAME", "veri")
        monkeypatch.setenv(f"GIT_{who}_EMAIL", "veri@example.test")
    discard = str(pathlib.Path(__file__).resolve().parents[2] / "resume-clean.sh")

    def git(repo, *args):
        return subprocess.run(["git", "-C", str(repo), *args], check=True, text=True,
                              stdout=subprocess.PIPE, stderr=subprocess.DEVNULL).stdout.strip()

    def commit(repo, name, body, message):
        (repo / name).parent.mkdir(exist_ok=True)
        (repo / name).write_text(body)
        git(repo, "add", "-A")
        git(repo, "commit", "-q", "-m", message)

    origin, seed, clone = tmp_path / "origin.git", tmp_path / "seed", tmp_path / "clone"
    subprocess.run(["git", "init", "-q", "--bare", "-b", "main", str(origin)], check=True)
    subprocess.run(["git", "init", "-q", "-b", "main", str(seed)], check=True)
    commit(seed, "file.txt", "base\n", "initial")
    git(seed, "push", "-q", str(origin), "main")
    subprocess.run(["git", "clone", "-q", str(origin), str(clone)], check=True, stderr=subprocess.DEVNULL)
    git(clone, "checkout", "-q", "-b", "tdd/1-a-run")
    commit(clone, ".tdd/issue-1.md", "- [ ] step one", "plan: scope #1 (#1)")
    ledger = clone / ".tdd" / "issue-1.md"
    ledger.write_text(ledger.read_text() + "\n- [ ] step added ⟦added⟧\n")

    commit(seed, "other.txt", "another run's work\n", "feat: another run merged (#2)")
    git(seed, "push", "-q", str(origin), "main")
    subprocess.run([discard], cwd=clone, check=True,
                   stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    assert run_cli(rebase_onto_default, [], cwd=clone)[0] == 0

    assert ledger.read_text() == "- [ ] step one\n- [ ] step added ⟦added⟧\n"


@pytest.mark.process("git: a real resumed worktree whose ledger carries an uncommitted instead-of replacement, discarded by the resume's own commands, then rebased")
def test_main_after_the_resume_discard_keeps_the_line_an_instead_of_replacement_adds_to_a_ledger_1547(
        monkeypatch, tmp_path, rebase_onto_default, run_cli):
    for who in ("AUTHOR", "COMMITTER"):
        monkeypatch.setenv(f"GIT_{who}_NAME", "veri")
        monkeypatch.setenv(f"GIT_{who}_EMAIL", "veri@example.test")
    scripts = pathlib.Path(__file__).resolve().parents[2]
    discard = str(pathlib.Path(__file__).resolve().parents[2] / "resume-clean.sh")

    def git(repo, *args):
        return subprocess.run(["git", "-C", str(repo), *args], check=True, text=True,
                              stdout=subprocess.PIPE, stderr=subprocess.DEVNULL).stdout.strip()

    def commit(repo, name, body, message):
        (repo / name).parent.mkdir(exist_ok=True)
        (repo / name).write_text(body)
        git(repo, "add", "-A")
        git(repo, "commit", "-q", "-m", message)

    origin, seed, clone = tmp_path / "origin.git", tmp_path / "seed", tmp_path / "clone"
    subprocess.run(["git", "init", "-q", "--bare", "-b", "main", str(origin)], check=True)
    subprocess.run(["git", "init", "-q", "-b", "main", str(seed)], check=True)
    commit(seed, "file.txt", "base\n", "initial")
    git(seed, "push", "-q", str(origin), "main")
    subprocess.run(["git", "clone", "-q", str(origin), str(clone)], check=True, stderr=subprocess.DEVNULL)
    git(clone, "checkout", "-q", "-b", "tdd/1-a-run")
    commit(clone, ".tdd/issue-1.md", "- [ ] step one\n- [ ] step two\n", "plan: scope #1 (#1)")
    ledger = clone / ".tdd" / "issue-1.md"
    subprocess.run([str(scripts / "add-ledger-step.sh"), str(ledger), "instead-of", "step two", "step replaced"], check=True)

    commit(seed, "other.txt", "another run's work\n", "feat: another run merged (#2)")
    git(seed, "push", "-q", str(origin), "main")
    subprocess.run([discard], cwd=clone, check=True,
                   stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    assert run_cli(rebase_onto_default, [], cwd=clone)[0] == 0

    assert ledger.read_text() == "- [ ] step one\n- [ ] step replaced ⟦added⟧\n"


@pytest.mark.process("git, tick-ledger.sh and add-ledger-step.sh: a real resumed worktree whose ledger carries a stale tick next to an uncommitted instead-of replacement, discarded by the resume's own commands, then rebased")
def test_main_after_the_resume_discard_unticks_a_stale_tick_next_to_an_instead_of_replacement_and_keeps_the_replacement_1547(
        monkeypatch, tmp_path, rebase_onto_default, run_cli):
    for who in ("AUTHOR", "COMMITTER"):
        monkeypatch.setenv(f"GIT_{who}_NAME", "veri")
        monkeypatch.setenv(f"GIT_{who}_EMAIL", "veri@example.test")
    scripts = pathlib.Path(__file__).resolve().parents[2]
    discard = str(pathlib.Path(__file__).resolve().parents[2] / "resume-clean.sh")

    def git(repo, *args):
        return subprocess.run(["git", "-C", str(repo), *args], check=True, text=True,
                              stdout=subprocess.PIPE, stderr=subprocess.DEVNULL).stdout.strip()

    def commit(repo, name, body, message):
        (repo / name).parent.mkdir(exist_ok=True)
        (repo / name).write_text(body)
        git(repo, "add", "-A")
        git(repo, "commit", "-q", "-m", message)

    origin, seed, clone = tmp_path / "origin.git", tmp_path / "seed", tmp_path / "clone"
    subprocess.run(["git", "init", "-q", "--bare", "-b", "main", str(origin)], check=True)
    subprocess.run(["git", "init", "-q", "-b", "main", str(seed)], check=True)
    commit(seed, "file.txt", "base\n", "initial")
    git(seed, "push", "-q", str(origin), "main")
    subprocess.run(["git", "clone", "-q", str(origin), str(clone)], check=True, stderr=subprocess.DEVNULL)
    git(clone, "checkout", "-q", "-b", "tdd/1-a-run")
    commit(clone, ".tdd/issue-1.md", "- [ ] step one\n- [ ] step two\n", "plan: scope #1 (#1)")
    ledger = clone / ".tdd" / "issue-1.md"
    subprocess.run([str(scripts / "tick-ledger.sh"), "--refactor-pending", str(ledger), "step one"], check=True)
    subprocess.run([str(scripts / "add-ledger-step.sh"), str(ledger), "instead-of", "step two", "step replaced"], check=True)

    commit(seed, "other.txt", "another run's work\n", "feat: another run merged (#2)")
    git(seed, "push", "-q", str(origin), "main")
    subprocess.run([discard], cwd=clone, check=True,
                   stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    assert run_cli(rebase_onto_default, [], cwd=clone)[0] == 0

    assert ledger.read_text() == "- [ ] step one\n- [ ] step replaced ⟦added⟧\n"


@pytest.mark.process("git: a real resumed worktree whose uncommitted ledger append the resume's discard cannot re-apply because git apply fails, run through the discard as SKILL.md writes it")
def test_main_stops_the_resume_discard_with_exit_2_naming_the_file_and_the_kept_appends_when_its_git_apply_fails_1547(
        monkeypatch, tmp_path):
    for who in ("AUTHOR", "COMMITTER"):
        monkeypatch.setenv(f"GIT_{who}_NAME", "veri")
        monkeypatch.setenv(f"GIT_{who}_EMAIL", "veri@example.test")
    discard = str(pathlib.Path(__file__).resolve().parents[2] / "resume-clean.sh")
    real_git = shutil.which("git")

    def git(repo, *args):
        return subprocess.run(["git", "-C", str(repo), *args], check=True, text=True,
                              stdout=subprocess.PIPE, stderr=subprocess.DEVNULL).stdout.strip()

    clone = tmp_path / "clone"
    subprocess.run(["git", "init", "-q", "-b", "tdd/1-a-run", str(clone)], check=True)
    (clone / ".tdd").mkdir()
    ledger = clone / ".tdd" / "issue-1.md"
    ledger.write_text("- [ ] step one\n")
    git(clone, "add", "-A")
    git(clone, "commit", "-q", "-m", "plan: scope #1 (#1)")
    ledger.write_text(ledger.read_text() + "- [ ] step added ⟦added⟧\n")

    shim = tmp_path / "bin"
    shim.mkdir()
    (shim / "git").write_text(f'#!/bin/sh\n[ "$1" = apply ] && exit 1\nexec {real_git} "$@"\n')
    (shim / "git").chmod(0o755)
    env = {**os.environ, "PATH": f"{shim}:{os.environ['PATH']}"}

    done = subprocess.run([discard], cwd=clone, env=env, text=True,
                          stdout=subprocess.DEVNULL, stderr=subprocess.PIPE)

    kept = [pathlib.Path(token) if os.path.isabs(token) else clone / token for token in done.stderr.split()]
    kept = [path for path in kept if path.is_file() and path != ledger and "+- [ ] step added ⟦added⟧\n" in path.read_text()]
    assert (done.returncode, ".tdd/issue-1.md" in done.stderr, len(kept)) == (2, True, 1)


@pytest.mark.process("git: a real resumed worktree whose rebase conflicts and is aborted, with an uncommitted ledger append that git apply then fails to restore")
def test_main_exits_2_naming_the_file_and_the_kept_appends_when_they_cannot_be_reapplied_after_a_conflict_abort_1547(
        monkeypatch, tmp_path, rebase_onto_default, run_cli):
    for who in ("AUTHOR", "COMMITTER"):
        monkeypatch.setenv(f"GIT_{who}_NAME", "veri")
        monkeypatch.setenv(f"GIT_{who}_EMAIL", "veri@example.test")
    real_git = shutil.which("git")

    def git(repo, *args):
        return subprocess.run(["git", "-C", str(repo), *args], check=True, text=True,
                              stdout=subprocess.PIPE, stderr=subprocess.DEVNULL).stdout.strip()

    def commit(repo, files, message):
        for name, body in files.items():
            (repo / name).parent.mkdir(exist_ok=True)
            (repo / name).write_text(body)
        git(repo, "add", "-A")
        git(repo, "commit", "-q", "-m", message)

    origin, seed, clone = tmp_path / "origin.git", tmp_path / "seed", tmp_path / "clone"
    subprocess.run(["git", "init", "-q", "--bare", "-b", "main", str(origin)], check=True)
    subprocess.run(["git", "init", "-q", "-b", "main", str(seed)], check=True)
    commit(seed, {"file.txt": "base\n", ".tdd/issue-1.md": "- [ ] step one\n"}, "initial")
    git(seed, "push", "-q", str(origin), "main")
    subprocess.run(["git", "clone", "-q", str(origin), str(clone)], check=True, stderr=subprocess.DEVNULL)
    git(clone, "checkout", "-q", "-b", "tdd/1-a-run")
    commit(clone, {"file.txt": "the run's edit\n"}, "feat: a step's green commit (#1)")
    ledger = clone / ".tdd" / "issue-1.md"
    ledger.write_text(ledger.read_text() + "- [ ] step added ⟦added⟧\n")
    commit(seed, {"file.txt": "another run's edit\n"}, "feat: another run merged (#2)")
    git(seed, "push", "-q", str(origin), "main")

    shim = tmp_path / "bin"
    shim.mkdir()
    (shim / "git").write_text(f'#!/bin/sh\n[ "$1" = apply ] && exit 1\nexec {real_git} "$@"\n')
    (shim / "git").chmod(0o755)
    monkeypatch.setenv("PATH", f"{shim}:{os.environ['PATH']}")

    code, _, err = run_cli(rebase_onto_default, [], cwd=clone)

    kept = [pathlib.Path(token) if os.path.isabs(token) else clone / token for token in err.split()]
    kept = [path for path in kept if path.is_file() and path != ledger and "+- [ ] step added ⟦added⟧\n" in path.read_text()]
    assert (code, ".tdd/issue-1.md" in err, len(kept)) == (2, True, 1)


@pytest.mark.process("git: a real resumed worktree whose rebase is refused without a conflict to abort, with an uncommitted ledger append that git apply then fails to restore")
def test_main_exits_2_naming_the_file_and_the_kept_appends_when_they_cannot_be_reapplied_after_a_rebase_refused_without_a_conflict_1547(
        monkeypatch, tmp_path, rebase_onto_default, run_cli):
    for who in ("AUTHOR", "COMMITTER"):
        monkeypatch.setenv(f"GIT_{who}_NAME", "veri")
        monkeypatch.setenv(f"GIT_{who}_EMAIL", "veri@example.test")
    real_git = shutil.which("git")

    def git(repo, *args):
        return subprocess.run(["git", "-C", str(repo), *args], check=True, text=True,
                              stdout=subprocess.PIPE, stderr=subprocess.DEVNULL).stdout.strip()

    def commit(repo, files, message):
        for name, body in files.items():
            (repo / name).parent.mkdir(exist_ok=True)
            (repo / name).write_text(body)
        git(repo, "add", "-A")
        git(repo, "commit", "-q", "-m", message)

    origin, seed, clone = tmp_path / "origin.git", tmp_path / "seed", tmp_path / "clone"
    subprocess.run(["git", "init", "-q", "--bare", "-b", "main", str(origin)], check=True)
    subprocess.run(["git", "init", "-q", "-b", "main", str(seed)], check=True)
    commit(seed, {"file.txt": "base\n", ".tdd/issue-1.md": "- [ ] step one\n"}, "initial")
    git(seed, "push", "-q", str(origin), "main")
    subprocess.run(["git", "clone", "-q", str(origin), str(clone)], check=True, stderr=subprocess.DEVNULL)
    git(clone, "checkout", "-q", "-b", "tdd/1-a-run")
    commit(clone, {"file.txt": "the run's edit\n"}, "feat: a step's green commit (#1)")
    ledger = clone / ".tdd" / "issue-1.md"
    ledger.write_text(ledger.read_text() + "- [ ] step added ⟦added⟧\n")
    commit(seed, {"file.txt": "another run's edit\n"}, "feat: another run merged (#2)")
    git(seed, "push", "-q", str(origin), "main")

    shim = tmp_path / "bin"
    shim.mkdir()
    (shim / "git").write_text(f'#!/bin/sh\ncase "$1" in apply|rebase) exit 1;; esac\nexec {real_git} "$@"\n')
    (shim / "git").chmod(0o755)
    monkeypatch.setenv("PATH", f"{shim}:{os.environ['PATH']}")

    code, _, err = run_cli(rebase_onto_default, [], cwd=clone)

    kept = [pathlib.Path(token) if os.path.isabs(token) else clone / token for token in err.split()]
    kept = [path for path in kept if path.is_file() and path != ledger and "+- [ ] step added ⟦added⟧\n" in path.read_text()]
    assert (code, ".tdd/issue-1.md" in err, len(kept)) == (2, True, 1)


@pytest.mark.process("git and add-ledger-step.sh: a real resumed worktree whose ledger carries an uncommitted line inserted right before a committed ticked step, discarded by the resume's own commands, then rebased")
def test_main_after_the_resume_discard_keeps_a_line_inserted_right_before_a_ticked_step_and_does_not_duplicate_the_step_1547(
        monkeypatch, tmp_path, rebase_onto_default, run_cli):
    for who in ("AUTHOR", "COMMITTER"):
        monkeypatch.setenv(f"GIT_{who}_NAME", "veri")
        monkeypatch.setenv(f"GIT_{who}_EMAIL", "veri@example.test")
    scripts = pathlib.Path(__file__).resolve().parents[2]
    discard = str(pathlib.Path(__file__).resolve().parents[2] / "resume-clean.sh")

    def git(repo, *args):
        return subprocess.run(["git", "-C", str(repo), *args], check=True, text=True,
                              stdout=subprocess.PIPE, stderr=subprocess.DEVNULL).stdout.strip()

    def commit(repo, name, body, message):
        (repo / name).parent.mkdir(exist_ok=True)
        (repo / name).write_text(body)
        git(repo, "add", "-A")
        git(repo, "commit", "-q", "-m", message)

    origin, seed, clone = tmp_path / "origin.git", tmp_path / "seed", tmp_path / "clone"
    subprocess.run(["git", "init", "-q", "--bare", "-b", "main", str(origin)], check=True)
    subprocess.run(["git", "init", "-q", "-b", "main", str(seed)], check=True)
    commit(seed, "file.txt", "base\n", "initial")
    git(seed, "push", "-q", str(origin), "main")
    subprocess.run(["git", "clone", "-q", str(origin), str(clone)], check=True, stderr=subprocess.DEVNULL)
    git(clone, "checkout", "-q", "-b", "tdd/1-a-run")
    commit(clone, ".tdd/issue-1.md", "- [x] step one\n- [ ] step two\n", "plan: scope #1 (#1)")
    ledger = clone / ".tdd" / "issue-1.md"
    subprocess.run([str(scripts / "add-ledger-step.sh"), str(ledger), "before", "step one", "step inserted"], check=True)

    commit(seed, "other.txt", "another run's work\n", "feat: another run merged (#2)")
    git(seed, "push", "-q", str(origin), "main")
    subprocess.run([discard], cwd=clone, check=True,
                   stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    assert run_cli(rebase_onto_default, [], cwd=clone)[0] == 0

    assert ledger.read_text() == "- [ ] step inserted ⟦added⟧\n- [x] step one\n- [ ] step two\n"


@pytest.mark.process("git and add-ledger-step.sh: a real resumed worktree whose ledger carries an uncommitted instead-of replacement whose new text starts with the replaced step's text, discarded by the resume's own commands, then rebased")
def test_main_after_the_resume_discard_keeps_an_instead_of_replacement_whose_new_text_starts_with_the_old_text_1547(
        monkeypatch, tmp_path, rebase_onto_default, run_cli):
    for who in ("AUTHOR", "COMMITTER"):
        monkeypatch.setenv(f"GIT_{who}_NAME", "veri")
        monkeypatch.setenv(f"GIT_{who}_EMAIL", "veri@example.test")
    scripts = pathlib.Path(__file__).resolve().parents[2]
    discard = str(pathlib.Path(__file__).resolve().parents[2] / "resume-clean.sh")

    def git(repo, *args):
        return subprocess.run(["git", "-C", str(repo), *args], check=True, text=True,
                              stdout=subprocess.PIPE, stderr=subprocess.DEVNULL).stdout.strip()

    def commit(repo, name, body, message):
        (repo / name).parent.mkdir(exist_ok=True)
        (repo / name).write_text(body)
        git(repo, "add", "-A")
        git(repo, "commit", "-q", "-m", message)

    origin, seed, clone = tmp_path / "origin.git", tmp_path / "seed", tmp_path / "clone"
    subprocess.run(["git", "init", "-q", "--bare", "-b", "main", str(origin)], check=True)
    subprocess.run(["git", "init", "-q", "-b", "main", str(seed)], check=True)
    commit(seed, "file.txt", "base\n", "initial")
    git(seed, "push", "-q", str(origin), "main")
    subprocess.run(["git", "clone", "-q", str(origin), str(clone)], check=True, stderr=subprocess.DEVNULL)
    git(clone, "checkout", "-q", "-b", "tdd/1-a-run")
    commit(clone, ".tdd/issue-1.md", "- [ ] step one\n- [ ] step two\n", "plan: scope #1 (#1)")
    ledger = clone / ".tdd" / "issue-1.md"
    subprocess.run([str(scripts / "add-ledger-step.sh"), str(ledger), "instead-of", "step two", "step two extended"], check=True)

    commit(seed, "other.txt", "another run's work\n", "feat: another run merged (#2)")
    git(seed, "push", "-q", str(origin), "main")
    subprocess.run([discard], cwd=clone, check=True,
                   stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    assert run_cli(rebase_onto_default, [], cwd=clone)[0] == 0

    assert ledger.read_text() == "- [ ] step one\n- [ ] step two extended ⟦added⟧\n"


@pytest.mark.process("git: a real resumed worktree whose tracked metrics file carries an uncommitted rewritten row, discarded by the resume's own commands, then rebased")
def test_main_after_the_resume_discard_keeps_a_rewritten_row_of_a_tracked_metrics_file_unchanged_1547(
        monkeypatch, tmp_path, rebase_onto_default, run_cli):
    for who in ("AUTHOR", "COMMITTER"):
        monkeypatch.setenv(f"GIT_{who}_NAME", "veri")
        monkeypatch.setenv(f"GIT_{who}_EMAIL", "veri@example.test")
    discard = str(pathlib.Path(__file__).resolve().parents[2] / "resume-clean.sh")

    def git(repo, *args):
        return subprocess.run(["git", "-C", str(repo), *args], check=True, text=True,
                              stdout=subprocess.PIPE, stderr=subprocess.DEVNULL).stdout.strip()

    def commit(repo, name, body, message):
        (repo / name).parent.mkdir(exist_ok=True)
        (repo / name).write_text(body)
        git(repo, "add", "-A")
        git(repo, "commit", "-q", "-m", message)

    origin, seed, clone = tmp_path / "origin.git", tmp_path / "seed", tmp_path / "clone"
    subprocess.run(["git", "init", "-q", "--bare", "-b", "main", str(origin)], check=True)
    subprocess.run(["git", "init", "-q", "-b", "main", str(seed)], check=True)
    commit(seed, "file.txt", "base\n", "initial")
    git(seed, "push", "-q", str(origin), "main")
    subprocess.run(["git", "clone", "-q", str(origin), str(clone)], check=True, stderr=subprocess.DEVNULL)
    git(clone, "checkout", "-q", "-b", "tdd/1-a-run")
    commit(clone, ".tdd/issue-1.md", "- [ ] step one\n", "plan: scope #1 (#1)")
    commit(clone, ".tdd/issue-1-metrics.md", "| step | cost |\n| one | 0.10 |\n| two | 0.20 |\n", "metrics (#1)")
    metrics = clone / ".tdd" / "issue-1-metrics.md"
    rewritten = "| step | cost |\n| one | 0.10 |\n| two | 0.35 |\n"
    metrics.write_text(rewritten)

    commit(seed, "other.txt", "another run's work\n", "feat: another run merged (#2)")
    git(seed, "push", "-q", str(origin), "main")
    subprocess.run([discard], cwd=clone, check=True,
                   stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    assert run_cli(rebase_onto_default, [], cwd=clone)[0] == 0

    assert metrics.read_text() == rewritten


@pytest.mark.process("git: a real resumed worktree whose rebase-onto-default.sh is killed by SIGKILL inside git rebase, after it set the uncommitted ledger append aside, then resumed through the discard as SKILL.md writes it")
def test_main_after_a_kill_mid_rebase_the_next_resume_reapplies_the_set_aside_appends_or_exits_2_naming_where_they_are_1611(
        monkeypatch, tmp_path, rebase_onto_default, run_cli):
    for who in ("AUTHOR", "COMMITTER"):
        monkeypatch.setenv(f"GIT_{who}_NAME", "veri")
        monkeypatch.setenv(f"GIT_{who}_EMAIL", "veri@example.test")
    scripts = pathlib.Path(__file__).resolve().parents[2]
    discard = str(pathlib.Path(__file__).resolve().parents[2] / "resume-clean.sh")
    real_git = shutil.which("git")
    append = "- [ ] step two ⟦added⟧\n"

    def git(repo, *args):
        return subprocess.run(["git", "-C", str(repo), *args], check=True, text=True,
                              stdout=subprocess.PIPE, stderr=subprocess.DEVNULL).stdout.strip()

    def commit(repo, name, body, message):
        (repo / name).parent.mkdir(exist_ok=True)
        (repo / name).write_text(body)
        git(repo, "add", "-A")
        git(repo, "commit", "-q", "-m", message)

    origin, seed, clone = tmp_path / "origin.git", tmp_path / "seed", tmp_path / "clone"
    subprocess.run(["git", "init", "-q", "--bare", "-b", "main", str(origin)], check=True)
    subprocess.run(["git", "init", "-q", "-b", "main", str(seed)], check=True)
    commit(seed, "file.txt", "base\n", "initial")
    git(seed, "push", "-q", str(origin), "main")
    subprocess.run(["git", "clone", "-q", str(origin), str(clone)], check=True, stderr=subprocess.DEVNULL)
    git(clone, "checkout", "-q", "-b", "tdd/1-a-run")
    commit(clone, ".tdd/issue-1.md", "- [x] step one\n", "plan: scope #1 (#1)")
    commit(clone, "work.txt", "the run's work\n", "feat: a step's green commit (#1)")
    ledger = clone / ".tdd" / "issue-1.md"
    ledger.write_text(ledger.read_text() + append)
    commit(seed, "other.txt", "another run's work\n", "feat: another run merged (#2)")
    git(seed, "push", "-q", str(origin), "main")

    shim = tmp_path / "bin"
    shim.mkdir()
    (shim / "git").write_text(
        f'#!/bin/sh\n[ "$1" = rebase ] && {{ kill -KILL $PPID; sleep 5; exit 1; }}\nexec {real_git} "$@"\n')
    (shim / "git").chmod(0o755)
    killed = subprocess.run([str(scripts / "rebase-onto-default.sh")], cwd=clone, stdin=subprocess.DEVNULL,
                            env={**os.environ, "PATH": f"{shim}:{os.environ['PATH']}"},
                            stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    assert killed.returncode < 0
    assert append not in ledger.read_text()

    subprocess.run([discard], cwd=clone,
                   stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    code, _, err = run_cli(rebase_onto_default, [], cwd=clone)

    named = [pathlib.Path(token) if os.path.isabs(token) else clone / token for token in err.split()]
    named = [path for path in named if path.is_file() and path != ledger and append in path.read_text()]
    assert (code, append in ledger.read_text() or len(named) == 1) == (code, True) and code in (0, 2)


def _failing_apply_env_1611(tmp_path):
    shim = tmp_path / "bin"
    shim.mkdir()
    (shim / "git").write_text(f'#!/bin/sh\n[ "$1" = apply ] && exit 1\nexec {shutil.which("git")} "$@"\n')
    (shim / "git").chmod(0o755)
    return {**os.environ, "PATH": f"{shim}:{os.environ['PATH']}"}


def _resumed_clone_1611(monkeypatch, tmp_path, ledger_text, message):
    for who in ("AUTHOR", "COMMITTER"):
        monkeypatch.setenv(f"GIT_{who}_NAME", "veri")
        monkeypatch.setenv(f"GIT_{who}_EMAIL", "veri@example.test")
    scripts = pathlib.Path(__file__).resolve().parents[2]
    discard = str(pathlib.Path(__file__).resolve().parents[2] / "resume-clean.sh")

    def git(repo, *args):
        return subprocess.run(["git", "-C", str(repo), *args], check=True, text=True,
                              stdout=subprocess.PIPE, stderr=subprocess.DEVNULL).stdout.strip()

    clone = tmp_path / "clone"
    subprocess.run(["git", "init", "-q", "-b", "tdd/1-a-run", str(clone)], check=True)
    (clone / ".tdd").mkdir()
    ledger = clone / ".tdd" / "issue-1.md"
    ledger.write_text(ledger_text)
    git(clone, "add", "-A")
    git(clone, "commit", "-q", "-m", message)
    return scripts, clone, ledger, git, discard


@pytest.mark.process("git: a real resumed worktree whose resume discard cannot re-apply the uncommitted ledger appends twice in a row, run through the discard as SKILL.md writes it")
def test_main_keeps_both_sets_of_appends_recoverable_and_named_when_two_resume_discards_fail_to_reapply_in_a_row_1611(
        monkeypatch, tmp_path):
    scripts, clone, ledger, git, discard = _resumed_clone_1611(
        monkeypatch, tmp_path, "- [ ] step one\n", "plan: scope #1 (#1)")
    first, second = "- [ ] first failure's step ⟦added⟧\n", "- [ ] second failure's step ⟦added⟧\n"

    env = _failing_apply_env_1611(tmp_path)

    def resume_discard():
        return subprocess.run([discard], cwd=clone, env=env, text=True,
                              stdout=subprocess.DEVNULL, stderr=subprocess.PIPE)

    ledger.write_text(ledger.read_text() + first)
    one = resume_discard()
    ledger.write_text(ledger.read_text() + second)
    two = resume_discard()

    named = [pathlib.Path(token) if os.path.isabs(token) else clone / token
             for token in (one.stderr + two.stderr).split()]
    kept = "".join(path.read_text() for path in dict.fromkeys(named) if path.is_file() and path != ledger)
    assert (one.returncode, two.returncode, f"+{first}" in kept, f"+{second}" in kept) == (2, 2, True, True)


@pytest.mark.process("git: a real resumed worktree holding a set-aside-tdd-appends.diff and kept-tdd-appends.diff* files, whose resume discard cannot re-apply the uncommitted appends, run as SKILL.md writes it")
def test_resume_discard_stop_names_the_set_aside_file_and_every_kept_file_when_its_reapply_fails_1638(
        monkeypatch, tmp_path):
    scripts, clone, ledger, git, discard = _resumed_clone_1611(
        monkeypatch, tmp_path, "- [ ] step one\n", "plan: scope #1 (#1)")
    gitdir = pathlib.Path(git(clone, "rev-parse", "--absolute-git-dir"))
    saved = [gitdir / "set-aside-tdd-appends.diff", gitdir / "kept-tdd-appends.diff",
             gitdir / "kept-tdd-appends.diff.1700000000.42"]
    for path in saved:
        path.write_text("earlier appends\n")
    ledger.write_text(ledger.read_text() + "- [ ] new step ⟦added⟧\n")

    run = subprocess.run([discard], cwd=clone,
                         env=_failing_apply_env_1611(tmp_path), text=True,
                         stdout=subprocess.DEVNULL, stderr=subprocess.PIPE)

    assert (run.returncode, [p.name in run.stderr for p in saved]) == (2, [True, True, True])


@pytest.mark.process("git and tick-ledger.sh: a real resumed worktree whose ledger carries a step ticked by a green commit on the branch and then reworded in the uncommitted copy, discarded by the resume's own commands")
def test_main_after_the_resume_discard_unticks_a_reworded_step_even_though_its_green_commit_is_on_the_branch_1611(
        monkeypatch, tmp_path):
    scripts, clone, ledger, git, discard = _resumed_clone_1611(
        monkeypatch, tmp_path, "- [ ] step one\n- [ ] step two\n", "plan: scope #1 (#1)")
    subprocess.run([str(scripts / "tick-ledger.sh"), str(ledger), "step one"], check=True)
    git(clone, "add", "-A")
    git(clone, "commit", "-q", "-m", "fix: step one (#1)")
    ledger.write_text(ledger.read_text().replace("step one", "step one reworded"))

    subprocess.run([discard], cwd=clone, check=True,
                   stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)

    assert ledger.read_text() == "- [ ] step one reworded\n- [ ] step two\n"


@pytest.mark.process("git: a real resumed worktree whose ledger carries two steps of identical text, one ticked by a green commit on the branch and one ticked only in the uncommitted copy, discarded by the resume's own commands")
def test_main_after_the_resume_discard_judges_each_tick_of_two_steps_with_identical_text_on_its_own_1611(
        monkeypatch, tmp_path):
    scripts, clone, ledger, git, discard = _resumed_clone_1611(
        monkeypatch, tmp_path, "- [ ] same step\n- [x] same step\n", "fix: the second same step (#1)")
    ledger.write_text("- [x] same step\n- [x] same step\n")

    subprocess.run([discard], cwd=clone, check=True,
                   stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)

    assert ledger.read_text() == "- [ ] same step\n- [x] same step\n"


@pytest.mark.process("git and tick-ledger.sh: a real resumed worktree whose ledger carries an uncommitted line inserted above a step ticked by a green commit on the branch, discarded by the resume's own commands")
def test_main_after_the_resume_discard_keeps_the_tick_of_a_committed_step_when_a_line_is_inserted_above_it_1611(
        monkeypatch, tmp_path):
    scripts, clone, ledger, git, discard = _resumed_clone_1611(
        monkeypatch, tmp_path, "- [ ] step one\n- [ ] step two\n", "plan: scope #1 (#1)")
    subprocess.run([str(scripts / "tick-ledger.sh"), str(ledger), "step two"], check=True)
    git(clone, "add", "-A")
    git(clone, "commit", "-q", "-m", "fix: step two (#1)")
    ticked = ledger.read_text()
    ledger.write_text("- [ ] inserted step ⟦added⟧\n" + ticked)

    subprocess.run([discard], cwd=clone, check=True,
                   stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)

    assert ledger.read_text() == "- [ ] inserted step ⟦added⟧\n" + ticked


@pytest.mark.process("git: a real resumed worktree whose ledger carries a stale tick on a step whose text matches no committed tick, at the line position of a committed tick, discarded by the resume's own commands")
def test_main_after_the_resume_discard_unticks_a_stale_tick_at_the_line_position_of_a_committed_tick_1611(
        monkeypatch, tmp_path):
    scripts, clone, ledger, git, discard = _resumed_clone_1611(
        monkeypatch, tmp_path, "- [ ] step one\n- [x] step two\n", "fix: step two (#1)")
    ledger.write_text("- [ ] step one\n- [x] step three\n")

    subprocess.run([discard], cwd=clone, check=True,
                   stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)

    assert ledger.read_text() == "- [ ] step one\n- [ ] step three\n"


@pytest.mark.process("git: a real resumed worktree whose ledger carries two ticked steps of identical text in the uncommitted copy and one committed tick of that text, discarded by the resume's own commands")
def test_main_after_the_resume_discard_keeps_exactly_one_tick_of_two_working_ticks_with_one_committed_tick_of_that_text_1611(
        monkeypatch, tmp_path):
    scripts, clone, ledger, git, discard = _resumed_clone_1611(
        monkeypatch, tmp_path, "- [x] twin step\n- [ ] other step\n- [ ] twin step\n", "fix: a twin step (#1)")
    ledger.write_text("- [x] twin step\n- [ ] other step\n- [x] twin step\n")

    subprocess.run([discard], cwd=clone, check=True,
                   stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)

    lines = ledger.read_text().splitlines()
    assert (len(lines), lines.count("- [x] twin step"), lines.count("- [ ] twin step"), "- [ ] other step" in lines) == (3, 1, 1, True)


@pytest.mark.process("git: a real resumed worktree whose resume discard fails to re-apply appends A, then re-applies appends B, then whose rebase-onto-default.sh fails to re-apply B, run through the discard as SKILL.md writes it")
def test_main_keeps_the_appends_an_earlier_failed_reapply_saved_when_a_later_reapply_fails_after_the_rebase_and_names_every_saved_file_1611(
        monkeypatch, tmp_path, rebase_onto_default, run_cli):
    for who in ("AUTHOR", "COMMITTER"):
        monkeypatch.setenv(f"GIT_{who}_NAME", "veri")
        monkeypatch.setenv(f"GIT_{who}_EMAIL", "veri@example.test")
    scripts = pathlib.Path(__file__).resolve().parents[2]
    discard = str(pathlib.Path(__file__).resolve().parents[2] / "resume-clean.sh")
    first, second = "- [ ] first failure's step ⟦added⟧\n", "- [ ] second failure's step ⟦added⟧\n"

    def git(repo, *args):
        return subprocess.run(["git", "-C", str(repo), *args], check=True, text=True,
                              stdout=subprocess.PIPE, stderr=subprocess.DEVNULL).stdout.strip()

    def commit(repo, name, body, message):
        (repo / name).parent.mkdir(exist_ok=True)
        (repo / name).write_text(body)
        git(repo, "add", "-A")
        git(repo, "commit", "-q", "-m", message)

    origin, seed, clone = tmp_path / "origin.git", tmp_path / "seed", tmp_path / "clone"
    subprocess.run(["git", "init", "-q", "--bare", "-b", "main", str(origin)], check=True)
    subprocess.run(["git", "init", "-q", "-b", "main", str(seed)], check=True)
    commit(seed, ".tdd/issue-1.md", "- [ ] step one\n", "initial")
    git(seed, "push", "-q", str(origin), "main")
    subprocess.run(["git", "clone", "-q", str(origin), str(clone)], check=True, stderr=subprocess.DEVNULL)
    git(clone, "checkout", "-q", "-b", "tdd/1-a-run")
    commit(clone, "work.txt", "the run's work\n", "feat: a step's green commit (#1)")
    commit(seed, "other.txt", "another run's work\n", "feat: another run merged (#2)")
    git(seed, "push", "-q", str(origin), "main")
    ledger = clone / ".tdd" / "issue-1.md"

    failing = _failing_apply_env_1611(tmp_path)

    def resume_discard(env):
        return subprocess.run([discard], cwd=clone, env=env, text=True,
                              stdout=subprocess.DEVNULL, stderr=subprocess.PIPE)

    ledger.write_text(ledger.read_text() + first)
    one = resume_discard(failing)
    ledger.write_text(ledger.read_text() + second)
    two = resume_discard(os.environ)
    rebased = subprocess.run([str(scripts / "rebase-onto-default.sh")], cwd=clone, env=failing, text=True,
                             stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.PIPE)

    def saved(stderr):
        tokens = [pathlib.Path(t) if os.path.isabs(t) else clone / t for t in stderr.split()]
        return [p for p in dict.fromkeys(tokens) if p.is_file() and p != ledger and "+++ b/.tdd/issue-1.md" in p.read_text()]

    on_disk = "".join(p.read_text() for p in saved(one.stderr))
    named = "".join(p.read_text() for p in saved(rebased.stderr))
    assert (one.returncode, two.returncode, rebased.returncode) == (2, 0, 2)
    assert (f"+{first}" in on_disk, f"+{first}" in named, f"+{second}" in named) == (True, True, True)


@pytest.mark.process("git: a real resumed worktree whose resume discard fails to re-apply the uncommitted ledger appends while a file saved by an earlier failure is on disk, run through the discard as SKILL.md writes it")
def test_main_stops_the_second_failing_resume_discard_naming_the_earlier_saved_file_and_its_own_1611(
        monkeypatch, tmp_path):
    scripts, clone, ledger, git, discard = _resumed_clone_1611(
        monkeypatch, tmp_path, "- [ ] step one\n", "plan: scope #1 (#1)")
    first, second = "- [ ] first failure's step ⟦added⟧\n", "- [ ] second failure's step ⟦added⟧\n"

    env = _failing_apply_env_1611(tmp_path)

    def resume_discard():
        return subprocess.run([discard], cwd=clone, env=env, text=True,
                              stdout=subprocess.DEVNULL, stderr=subprocess.PIPE)

    def saved(stderr):
        tokens = [pathlib.Path(t) if os.path.isabs(t) else clone / t for t in stderr.split()]
        return [p for p in dict.fromkeys(tokens) if p.is_file() and p != ledger and "+++ b/.tdd/issue-1.md" in p.read_text()]

    ledger.write_text(ledger.read_text() + first)
    resume_discard()
    ledger.write_text(ledger.read_text() + second)
    two = resume_discard()

    named = "".join(p.read_text() for p in saved(two.stderr))
    assert (two.returncode, f"+{first}" in named, f"+{second}" in named) == (2, True, True)


@pytest.mark.process("git: a real clone holding a set-aside-tdd-appends.diff left by a killed run whose re-apply git apply fails")
def test_main_exits_2_naming_the_set_aside_file_and_keeps_it_when_its_reapply_fails_1611(
        monkeypatch, tmp_path, rebase_onto_default, run_cli):
    for who in ("AUTHOR", "COMMITTER"):
        monkeypatch.setenv(f"GIT_{who}_NAME", "veri")
        monkeypatch.setenv(f"GIT_{who}_EMAIL", "veri@example.test")

    def git(repo, *args):
        return subprocess.run(["git", "-C", str(repo), *args], check=True, text=True,
                              stdout=subprocess.PIPE, stderr=subprocess.DEVNULL).stdout.strip()

    origin, seed, clone = tmp_path / "origin.git", tmp_path / "seed", tmp_path / "clone"
    subprocess.run(["git", "init", "-q", "--bare", "-b", "main", str(origin)], check=True)
    subprocess.run(["git", "init", "-q", "-b", "main", str(seed)], check=True)
    (seed / ".tdd").mkdir()
    (seed / ".tdd" / "issue-1.md").write_text("- [ ] step one\n")
    git(seed, "add", "-A")
    git(seed, "commit", "-q", "-m", "initial")
    git(seed, "push", "-q", str(origin), "main")
    subprocess.run(["git", "clone", "-q", str(origin), str(clone)], check=True, stderr=subprocess.DEVNULL)
    saved = pathlib.Path(git(clone, "rev-parse", "--absolute-git-dir")) / "set-aside-tdd-appends.diff"
    saved.write_text("--- a/.tdd/issue-1.md\n+++ b/.tdd/issue-1.md\n@@ -1 +1,2 @@\n - [ ] step one\n+- [ ] step two\n")
    before = saved.read_text()
    monkeypatch.setenv("PATH", _failing_apply_env_1611(tmp_path)["PATH"])

    code, _, err = run_cli(rebase_onto_default, [], cwd=clone)

    assert (code, str(saved) in err, saved.is_file() and saved.read_text() == before) == (2, True, True)


@pytest.mark.process("git: a real clone holding a set-aside-tdd-appends.diff and kept-tdd-appends.diff* files from earlier failures, whose re-apply git apply fails")
def test_main_exits_2_naming_the_set_aside_file_and_every_kept_file_when_its_reapply_fails_1638(
        monkeypatch, tmp_path, rebase_onto_default, run_cli):
    for who in ("AUTHOR", "COMMITTER"):
        monkeypatch.setenv(f"GIT_{who}_NAME", "veri")
        monkeypatch.setenv(f"GIT_{who}_EMAIL", "veri@example.test")

    def git(repo, *args):
        return subprocess.run(["git", "-C", str(repo), *args], check=True, text=True,
                              stdout=subprocess.PIPE, stderr=subprocess.DEVNULL).stdout.strip()

    origin, seed, clone = tmp_path / "origin.git", tmp_path / "seed", tmp_path / "clone"
    subprocess.run(["git", "init", "-q", "--bare", "-b", "main", str(origin)], check=True)
    subprocess.run(["git", "init", "-q", "-b", "main", str(seed)], check=True)
    (seed / ".tdd").mkdir()
    (seed / ".tdd" / "issue-1.md").write_text("- [ ] step one\n")
    git(seed, "add", "-A")
    git(seed, "commit", "-q", "-m", "initial")
    git(seed, "push", "-q", str(origin), "main")
    subprocess.run(["git", "clone", "-q", str(origin), str(clone)], check=True, stderr=subprocess.DEVNULL)
    gitdir = pathlib.Path(git(clone, "rev-parse", "--absolute-git-dir"))
    saved = gitdir / "set-aside-tdd-appends.diff"
    saved.write_text("--- a/.tdd/issue-1.md\n+++ b/.tdd/issue-1.md\n@@ -1 +1,2 @@\n - [ ] step one\n+- [ ] step two\n")
    kept = [gitdir / "kept-tdd-appends.diff", gitdir / "kept-tdd-appends.diff.1700000000.42"]
    for path in kept:
        path.write_text("earlier appends\n")
    monkeypatch.setenv("PATH", _failing_apply_env_1611(tmp_path)["PATH"])

    code, _, err = run_cli(rebase_onto_default, [], cwd=clone)

    assert (code, [str(p) in err for p in [saved, *kept]]) == (2, [True, True, True])


@pytest.mark.process("git: a real clone behind origin with uncommitted ledger appends and a kept-tdd-appends.diff from an earlier failure, whose re-apply after the rebase git apply fails")
def test_main_exits_2_naming_the_set_aside_file_it_left_and_every_kept_file_when_the_reapply_after_the_rebase_fails_1638(
        monkeypatch, tmp_path, rebase_onto_default, run_cli):
    for who in ("AUTHOR", "COMMITTER"):
        monkeypatch.setenv(f"GIT_{who}_NAME", "veri")
        monkeypatch.setenv(f"GIT_{who}_EMAIL", "veri@example.test")

    def git(repo, *args):
        return subprocess.run(["git", "-C", str(repo), *args], check=True, text=True,
                              stdout=subprocess.PIPE, stderr=subprocess.DEVNULL).stdout.strip()

    origin, seed, clone = tmp_path / "origin.git", tmp_path / "seed", tmp_path / "clone"
    subprocess.run(["git", "init", "-q", "--bare", "-b", "main", str(origin)], check=True)
    subprocess.run(["git", "init", "-q", "-b", "main", str(seed)], check=True)
    (seed / ".tdd").mkdir()
    (seed / ".tdd" / "issue-1.md").write_text("- [ ] step one\n")
    git(seed, "add", "-A")
    git(seed, "commit", "-q", "-m", "initial")
    git(seed, "push", "-q", str(origin), "main")
    subprocess.run(["git", "clone", "-q", str(origin), str(clone)], check=True, stderr=subprocess.DEVNULL)
    (seed / "other.txt").write_text("another run's work\n")
    git(seed, "add", "-A")
    git(seed, "commit", "-q", "-m", "feat: another run merged (#2)")
    git(seed, "push", "-q", str(origin), "main")
    (clone / ".tdd" / "issue-1.md").write_text("- [ ] step one\n- [ ] step two\n")
    gitdir = pathlib.Path(git(clone, "rev-parse", "--absolute-git-dir"))
    (gitdir / "kept-tdd-appends.diff").write_text("earlier appends\n")
    real_path = os.environ["PATH"]
    monkeypatch.setenv("PATH", _failing_apply_env_1611(tmp_path)["PATH"])

    code, _, err = run_cli(rebase_onto_default, [], cwd=clone)
    monkeypatch.setenv("PATH", real_path)
    run_cli(rebase_onto_default, [], cwd=clone)
    git(clone, "reset", "--hard", "-q")

    holders = [p for p in gitdir.glob("*-tdd-appends.diff*") if "step two" in p.read_text()]
    assert (code, [p.name.startswith("kept-tdd-appends.diff") for p in holders],
            (gitdir / "set-aside-tdd-appends.diff").exists(), [str(p) in err for p in holders]) == (
        2, [True], False, [True])


@pytest.mark.process("git: a real resumed worktree whose committed ledger ticks a step that still carries ⟂ refactor pending while the uncommitted copy has the mark taken off, discarded by the resume's own commands")
def test_main_after_the_resume_discard_keeps_a_tick_whose_committed_step_carries_refactor_pending_and_whose_working_copy_does_not_1611(
        monkeypatch, tmp_path):
    scripts, clone, ledger, git, discard = _resumed_clone_1611(
        monkeypatch, tmp_path, "- [x] step one ⟂ refactor pending\n- [ ] step two\n", "fix: step one (#1)")
    ledger.write_text("- [x] step one\n- [ ] step two\n")

    subprocess.run([discard], cwd=clone, check=True,
                   stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)

    assert ledger.read_text() == "- [x] step one\n- [ ] step two\n"


@pytest.mark.process("git: a real clone already holding origin/main, with a set-aside-tdd-appends.diff left by a killed rebase, run through rebase-onto-default twice")
def test_main_removes_the_set_aside_appends_once_it_reapplies_them_so_the_next_resume_exits_3_again_1611(
        monkeypatch, tmp_path, rebase_onto_default, run_cli):
    for who in ("AUTHOR", "COMMITTER"):
        monkeypatch.setenv(f"GIT_{who}_NAME", "veri")
        monkeypatch.setenv(f"GIT_{who}_EMAIL", "veri@example.test")

    def git(repo, *args):
        return subprocess.run(["git", "-C", str(repo), *args], check=True, text=True,
                              stdout=subprocess.PIPE, stderr=subprocess.DEVNULL).stdout.strip()

    origin, clone = tmp_path / "origin.git", tmp_path / "clone"
    subprocess.run(["git", "init", "-q", "--bare", "-b", "main", str(origin)], check=True)
    subprocess.run(["git", "clone", "-q", str(origin), str(clone)], check=True, stderr=subprocess.DEVNULL)
    git(clone, "checkout", "-q", "-b", "main")
    ledger = clone / ".tdd" / "issue-1.md"
    ledger.parent.mkdir()
    ledger.write_text("- [x] step one\n")
    git(clone, "add", "-A")
    git(clone, "commit", "-q", "-m", "plan: scope #1 (#1)")
    git(clone, "push", "-q", "origin", "main")
    git(clone, "checkout", "-q", "-b", "tdd/1-a-run")
    append = "- [ ] step two ⟦added⟧\n"
    ledger.write_text(ledger.read_text() + append)
    saved = pathlib.Path(git(clone, "rev-parse", "--git-path", "set-aside-tdd-appends.diff"))
    saved = saved if saved.is_absolute() else clone / saved
    saved.write_text(git(clone, "diff") + "\n")
    git(clone, "checkout", "--", ".tdd/issue-1.md")

    first = run_cli(rebase_onto_default, [], cwd=clone)[0]
    left = saved.is_file()
    second = run_cli(rebase_onto_default, [], cwd=clone)[0]

    assert (first, left, second, ledger.read_text()) == (3, False, 3, "- [x] step one\n" + append)


def _failed_reapply_after_the_rebase_1638(monkeypatch, tmp_path, rebase_onto_default, run_cli, kept_text):
    for who in ("AUTHOR", "COMMITTER"):
        monkeypatch.setenv(f"GIT_{who}_NAME", "veri")
        monkeypatch.setenv(f"GIT_{who}_EMAIL", "veri@example.test")

    def git(repo, *args):
        return subprocess.run(["git", "-C", str(repo), *args], check=True, text=True,
                              stdout=subprocess.PIPE, stderr=subprocess.DEVNULL).stdout.strip()

    origin, seed, clone = tmp_path / "origin.git", tmp_path / "seed", tmp_path / "clone"
    subprocess.run(["git", "init", "-q", "--bare", "-b", "main", str(origin)], check=True)
    subprocess.run(["git", "init", "-q", "-b", "main", str(seed)], check=True)
    (seed / ".tdd").mkdir()
    (seed / ".tdd" / "issue-1.md").write_text("- [ ] step one\n")
    git(seed, "add", "-A")
    git(seed, "commit", "-q", "-m", "initial")
    git(seed, "push", "-q", str(origin), "main")
    subprocess.run(["git", "clone", "-q", str(origin), str(clone)], check=True, stderr=subprocess.DEVNULL)
    (seed / "other.txt").write_text("another run's work\n")
    git(seed, "add", "-A")
    git(seed, "commit", "-q", "-m", "feat: another run merged (#2)")
    git(seed, "push", "-q", str(origin), "main")
    (clone / ".tdd" / "issue-1.md").write_text("- [ ] step one\n- [ ] step two\n")
    gitdir = pathlib.Path(git(clone, "rev-parse", "--absolute-git-dir"))
    (gitdir / "kept-tdd-appends.diff.1").write_text(kept_text)
    monkeypatch.setenv("PATH", _failing_apply_env_1611(tmp_path)["PATH"])

    code, _, err = run_cli(rebase_onto_default, [], cwd=clone)
    return code, err, gitdir


@pytest.mark.process("git: a real clone behind origin with uncommitted ledger appends, whose re-apply after the rebase git apply fails")
def test_main_removes_the_set_aside_appends_as_soon_as_their_reapply_after_the_rebase_fails_1638(
        monkeypatch, tmp_path, rebase_onto_default, run_cli):
    code, _, gitdir = _failed_reapply_after_the_rebase_1638(
        monkeypatch, tmp_path, rebase_onto_default, run_cli, "earlier appends\n")

    holders = [p.name for p in gitdir.glob("*-tdd-appends.diff*") if "step two" in p.read_text()]
    assert (code, (gitdir / "set-aside-tdd-appends.diff").exists(), len(holders)) == (2, False, 1)


@pytest.mark.process("git: a real clone behind origin with uncommitted ledger appends and a kept-tdd-appends.diff.1 from an earlier failure, whose re-apply after the rebase git apply fails")
def test_main_leaves_an_earlier_kept_appends_file_unchanged_when_the_reapply_after_the_rebase_fails_1638(
        monkeypatch, tmp_path, rebase_onto_default, run_cli):
    code, err, gitdir = _failed_reapply_after_the_rebase_1638(
        monkeypatch, tmp_path, rebase_onto_default, run_cli, "earlier appends\n")

    earlier = gitdir / "kept-tdd-appends.diff.1"
    assert (code, earlier.read_text(), str(earlier) in err) == (2, "earlier appends\n", True)


@pytest.mark.process("rebase-onto-default.sh run for real, in a directory that is no git repository")
def test_rebase_onto_default_sh_forwards_the_modules_exit_code_as_its_own(tmp_path):
    ran = subprocess.run([str(SCRIPTS / "rebase-onto-default.sh")], cwd=tmp_path, capture_output=True, text=True,
                         env={"VERI_HOME": os.environ["VERI_HOME"],
                              "PATH": os.path.dirname(sys.executable) + ":/usr/bin:/bin",
                              "PYTHONDONTWRITEBYTECODE": "1", "GIT_CEILING_DIRECTORIES": str(tmp_path.parent)})

    assert (ran.returncode, ran.stdout) == (2, "")
    assert ran.stderr.endswith("rebase-onto-default: refs/remotes/origin/HEAD is not set — no default branch to rebase onto\n")


@pytest.mark.process("git: a real clone whose branch added a requirement row the moved origin main also added under another unit")
def test_4922_a_branch_row_whose_id_the_new_base_took_is_renumbered_after_the_rebase(
        monkeypatch, tmp_path, rebase_onto_default, run_cli):
    for who in ("AUTHOR", "COMMITTER"):
        monkeypatch.setenv(f"GIT_{who}_NAME", "veri")
        monkeypatch.setenv(f"GIT_{who}_EMAIL", "veri@example.test")

    def git(repo, *args):
        return subprocess.run(["git", "-C", str(repo), *args], check=True, text=True,
                              stdout=subprocess.PIPE, stderr=subprocess.DEVNULL).stdout.strip()

    def table(unit, rows):
        return f"## {unit}\n\n| ID | Requirement | Why |\n|---|---|---|\n" + "".join(
            f"| {i} | {text} | because |\n" for i, text in rows) + "\n"

    def requirements(a_rows, b_rows):
        return table("a.md", a_rows) + table("b.md", b_rows)

    base = requirements([("PL1", "a one"), ("PL2", "a two"), ("PL3", "a three")],
                        [("PL4", "b one"), ("PL5", "b two"), ("PL6", "b three")])
    origin, seed, clone = tmp_path / "origin.git", tmp_path / "seed", tmp_path / "clone"
    subprocess.run(["git", "init", "-q", "--bare", "-b", "main", str(origin)], check=True)
    subprocess.run(["git", "init", "-q", "-b", "main", str(seed)], check=True)
    (seed / "REQUIREMENTS.md").write_text(base)
    git(seed, "add", "-A")
    git(seed, "commit", "-q", "-m", "initial")
    git(seed, "push", "-q", str(origin), "main")
    subprocess.run(["git", "clone", "-q", str(origin), str(clone)], check=True, stderr=subprocess.DEVNULL)
    git(clone, "checkout", "-q", "-b", "tdd/4922-a-run")
    (clone / "REQUIREMENTS.md").write_text(requirements(
        [("PL1", "a one"), ("PL2", "a two"), ("PL3", "a three")],
        [("PL4", "b one"), ("PL5", "b two"), ("PL6", "b three"), ("PL267", "the branch's row")]))
    git(clone, "commit", "-q", "-am", "docs: the run's row (#4922)")
    (seed / "REQUIREMENTS.md").write_text(requirements(
        [("PL1", "a one"), ("PL2", "a two"), ("PL3", "a three"), ("PL267", "main's row")],
        [("PL4", "b one"), ("PL5", "b two"), ("PL6", "b three")]))
    git(seed, "commit", "-q", "-am", "docs: another run's row (#2)")
    git(seed, "push", "-q", str(origin), "main")
    (clone / ".tdd").mkdir()
    (clone / ".git" / "info" / "exclude").write_text(".tdd/\n")

    code, _, _ = run_cli(rebase_onto_default, [], cwd=clone)

    ids = [line.split("|")[1].strip() for line in (clone / "REQUIREMENTS.md").read_text().splitlines()
           if line.startswith("| PL")]
    rows = {line.split("|")[1].strip(): line.split("|")[2].strip()
            for line in (clone / "REQUIREMENTS.md").read_text().splitlines() if line.startswith("| PL")}
    assert (code, sorted(ids) == sorted(set(ids)), rows.get("PL267"), rows.get("PL268"),
            git(clone, "status", "--porcelain=v1", "--untracked-files=all")) == (
        0, True, "main's row", "the branch's row", "")


@pytest.mark.process("git: a real clone whose branch holds rows the renumbering must leave alone beside one it must renumber")
def test_4922_rows_without_a_letters_then_digits_id_and_files_the_branch_did_not_change_are_left_alone(
        monkeypatch, tmp_path, rebase_onto_default, run_cli):
    for who in ("AUTHOR", "COMMITTER"):
        monkeypatch.setenv(f"GIT_{who}_NAME", "veri")
        monkeypatch.setenv(f"GIT_{who}_EMAIL", "veri@example.test")

    def git(repo, *args):
        return subprocess.run(["git", "-C", str(repo), *args], check=True, text=True,
                              stdout=subprocess.PIPE, stderr=subprocess.DEVNULL).stdout.strip()

    head = "| ID | Requirement | Why |\n|---|---|---|\n"
    root_base = f"## a.md\n\n{head}| PL1 | one | because |\n\n"
    odd_rows = "| 12 | numeric id | because |\n| x-9 | dashed id | because |\n|\n| PL7\n"
    origin, seed, clone = tmp_path / "origin.git", tmp_path / "seed", tmp_path / "clone"
    subprocess.run(["git", "init", "-q", "--bare", "-b", "main", str(origin)], check=True)
    subprocess.run(["git", "init", "-q", "-b", "main", str(seed)], check=True)
    (seed / "docs").mkdir()
    (seed / "REQUIREMENTS.md").write_text(root_base)
    (seed / "docs" / "REQUIREMENTS.md").write_text(f"## d.md\n\n{head}| PL1 | d one | because |\n")
    git(seed, "add", "-A")
    git(seed, "commit", "-q", "-m", "initial")
    git(seed, "push", "-q", str(origin), "main")
    subprocess.run(["git", "clone", "-q", str(origin), str(clone)], check=True, stderr=subprocess.DEVNULL)
    git(clone, "checkout", "-q", "-b", "tdd/4922-a-run")
    (clone / "REQUIREMENTS.md").write_text(root_base + f"## b.md\n\n{head}{odd_rows}| PL267 | the branch's row | because |\n")
    (clone / "sub").mkdir()
    new_file = f"## n.md\n\n{head}| PL267 | new file row | because |\n"
    (clone / "sub" / "REQUIREMENTS.md").write_text(new_file)
    git(clone, "add", "-A")
    git(clone, "commit", "-q", "-m", "docs: the run's rows (#4922)")
    (seed / "REQUIREMENTS.md").write_text(f"## c.md\n\n{head}| PL267 | main's row | because |\n\n" + root_base)
    (seed / "docs" / "REQUIREMENTS.md").write_text(f"## d.md\n\n{head}| PL1 | d one | because |\n| PL2 | d two | because |\n")
    git(seed, "commit", "-q", "-am", "docs: another run's rows (#2)")
    git(seed, "push", "-q", str(origin), "main")
    (clone / ".tdd").mkdir()
    (clone / ".git" / "info" / "exclude").write_text(".tdd/\n")

    code, _, _ = run_cli(rebase_onto_default, [], cwd=clone)

    text = (clone / "REQUIREMENTS.md").read_text()
    assert (code, "| PL267 | main's row |" in text, "| PL268 | the branch's row |" in text,
            odd_rows in text, (clone / "sub" / "REQUIREMENTS.md").read_text(),
            git(clone, "log", "--format=%s", "--", "docs/REQUIREMENTS.md"),
            git(clone, "status", "--porcelain=v1", "--untracked-files=all")) == (
        0, True, True, True, new_file, "docs: another run's rows (#2)\ninitial", "")


@pytest.mark.process("git: a real clone whose branch collides on a row ID in a nested REQUIREMENTS.md and in a file of another name")
def test_4922_a_collision_in_a_nested_requirements_file_is_renumbered_and_one_in_another_file_is_not(
        monkeypatch, tmp_path, rebase_onto_default, run_cli):
    for who in ("AUTHOR", "COMMITTER"):
        monkeypatch.setenv(f"GIT_{who}_NAME", "veri")
        monkeypatch.setenv(f"GIT_{who}_EMAIL", "veri@example.test")

    def git(repo, *args):
        return subprocess.run(["git", "-C", str(repo), *args], check=True, text=True,
                              stdout=subprocess.PIPE, stderr=subprocess.DEVNULL).stdout.strip()

    head = "| ID | Requirement | Why |\n|---|---|---|\n"

    def nested(a_extra="", b_extra=""):
        return (f"## a.md\n\n{head}| PL1 | a one | because |\n{a_extra}\n"
                f"## b.md\n\n{head}| PL2 | b one | because |\n{b_extra}")

    def notes(top="", bottom=""):
        return top + "x\n" * 8 + bottom

    origin, seed, clone = tmp_path / "origin.git", tmp_path / "seed", tmp_path / "clone"
    subprocess.run(["git", "init", "-q", "--bare", "-b", "main", str(origin)], check=True)
    subprocess.run(["git", "init", "-q", "-b", "main", str(seed)], check=True)
    (seed / "deep" / "er").mkdir(parents=True)
    (seed / "deep" / "er" / "REQUIREMENTS.md").write_text(nested())
    (seed / "notes.md").write_text(notes())
    git(seed, "add", "-A")
    git(seed, "commit", "-q", "-m", "initial")
    git(seed, "push", "-q", str(origin), "main")
    subprocess.run(["git", "clone", "-q", str(origin), str(clone)], check=True, stderr=subprocess.DEVNULL)
    git(clone, "checkout", "-q", "-b", "tdd/4922-a-run")
    (clone / "deep" / "er" / "REQUIREMENTS.md").write_text(nested(b_extra="| PL267 | the branch's row | because |\n"))
    (clone / "notes.md").write_text(notes(bottom="| PL267 | branch note | because |\n"))
    git(clone, "commit", "-q", "-am", "docs: the run's rows (#4922)")
    (seed / "deep" / "er" / "REQUIREMENTS.md").write_text(nested(a_extra="| PL267 | main's row | because |\n"))
    (seed / "notes.md").write_text(notes(top="| PL267 | main note | because |\n"))
    git(seed, "commit", "-q", "-am", "docs: another run's rows (#2)")
    git(seed, "push", "-q", str(origin), "main")
    (clone / ".tdd").mkdir()
    (clone / ".git" / "info" / "exclude").write_text(".tdd/\n")

    code, _, _ = run_cli(rebase_onto_default, [], cwd=clone)

    text = (clone / "deep" / "er" / "REQUIREMENTS.md").read_text()
    other = (clone / "notes.md").read_text()
    assert (code, "| PL267 | main's row |" in text, "| PL268 | the branch's row |" in text,
            "| PL267 | main note |" in other, "| PL267 | branch note |" in other,
            git(clone, "status", "--porcelain=v1", "--untracked-files=all")) == (
        0, True, True, True, True, "")


def _4922_rebase(monkeypatch, tmp_path, run_cli, rebase_onto_default, base, branch, main):
    """Rebase a clone whose branch wrote <branch> over <base> onto an origin main that wrote <main>; the rebased file."""
    for who in ("AUTHOR", "COMMITTER"):
        monkeypatch.setenv(f"GIT_{who}_NAME", "veri")
        monkeypatch.setenv(f"GIT_{who}_EMAIL", "veri@example.test")

    def git(repo, *args):
        return subprocess.run(["git", "-C", str(repo), *args], check=True, text=True,
                              stdout=subprocess.PIPE, stderr=subprocess.DEVNULL).stdout.strip()

    origin, seed, clone = tmp_path / "origin.git", tmp_path / "seed", tmp_path / "clone"
    subprocess.run(["git", "init", "-q", "--bare", "-b", "main", str(origin)], check=True)
    subprocess.run(["git", "init", "-q", "-b", "main", str(seed)], check=True)
    (seed / "REQUIREMENTS.md").write_text(base)
    git(seed, "add", "-A")
    git(seed, "commit", "-q", "-m", "initial")
    git(seed, "push", "-q", str(origin), "main")
    subprocess.run(["git", "clone", "-q", str(origin), str(clone)], check=True, stderr=subprocess.DEVNULL)
    git(clone, "checkout", "-q", "-b", "tdd/4922-a-run")
    (clone / "REQUIREMENTS.md").write_text(branch)
    git(clone, "commit", "-q", "-am", "docs: the run's rows (#4922)")
    (seed / "REQUIREMENTS.md").write_text(main)
    git(seed, "commit", "-q", "-am", "docs: another run's rows (#2)")
    git(seed, "push", "-q", str(origin), "main")
    (clone / ".tdd").mkdir()
    (clone / ".git" / "info" / "exclude").write_text(".tdd/\n")

    code, _, _ = run_cli(rebase_onto_default, [], cwd=clone)

    return code, (clone / "REQUIREMENTS.md").read_text(), git(clone, "status", "--porcelain=v1", "--untracked-files=all")


def _4922_table(unit, rows):
    return f"## {unit}\n\n| ID | Requirement | Why |\n|---|---|---|\n" + "".join(
        f"| {i} | {text} | because |\n" for i, text in rows) + "\n"


@pytest.mark.process("git: a real clone whose branch reworded a row the moved origin main still holds under its ID")
def test_4922_a_row_the_branch_reworded_keeps_its_id_after_the_rebase(monkeypatch, tmp_path, rebase_onto_default, run_cli):
    a, b = [("PL1", "a one"), ("PL2", "a two")], [("PL3", "b one")]
    code, text, status = _4922_rebase(
        monkeypatch, tmp_path, run_cli, rebase_onto_default,
        base=_4922_table("a.md", a) + _4922_table("b.md", b),
        branch=_4922_table("a.md", [("PL1", "a one"), ("PL2", "a two, reworded")]) + _4922_table("b.md", b),
        main=_4922_table("a.md", a) + _4922_table("b.md", [*b, ("PL4", "main's row")]))

    assert (code, "| PL2 | a two, reworded |" in text, "| PL4 | main's row |" in text, "PL5" in text, status) == (
        0, True, True, False, "")


@pytest.mark.process("git: a real clone whose branch added two rows whose IDs the moved origin main also added")
def test_4922_two_branch_rows_whose_ids_the_new_base_took_get_two_distinct_free_ids(
        monkeypatch, tmp_path, rebase_onto_default, run_cli):
    a, b = [("PL1", "a one")], [("PL2", "b one")]
    code, text, status = _4922_rebase(
        monkeypatch, tmp_path, run_cli, rebase_onto_default,
        base=_4922_table("a.md", a) + _4922_table("b.md", b),
        branch=_4922_table("a.md", a) + _4922_table("b.md", [*b, ("PL3", "branch three"), ("PL4", "branch four")]),
        main=_4922_table("a.md", [*a, ("PL3", "main three"), ("PL4", "main four")]) + _4922_table("b.md", b))

    assert (code, "| PL3 | main three |" in text, "| PL4 | main four |" in text,
            "| PL5 | branch three |" in text, "| PL6 | branch four |" in text, status) == (0, True, True, True, True, "")


@pytest.mark.process("git: a real clone whose branch added a row under an ID the moved origin main does not hold")
def test_4922_a_branch_row_whose_id_the_new_base_does_not_hold_keeps_it_and_the_rebase_adds_no_commit(
        monkeypatch, tmp_path, rebase_onto_default, run_cli):
    a, b = [("PL1", "a one")], [("PL2", "b one")]
    code, text, status = _4922_rebase(
        monkeypatch, tmp_path, run_cli, rebase_onto_default,
        base=_4922_table("a.md", a) + _4922_table("b.md", b),
        branch=_4922_table("a.md", a) + _4922_table("b.md", [*b, ("PL4", "branch four")]),
        main=_4922_table("a.md", [*a, ("PL3", "main three")]) + _4922_table("b.md", b))
    commits = subprocess.run(["git", "-C", str(tmp_path / "clone"), "log", "--format=%s", "origin/main..HEAD"],
                             check=True, text=True, stdout=subprocess.PIPE).stdout.splitlines()

    assert (code, "| PL4 | branch four |" in text, "| PL3 | main three |" in text, "PL5" in text, commits, status) == (
        0, True, True, False, ["docs: the run's rows (#4922)"], "")


@pytest.mark.process("git: a real clone whose branch already holds a duplicate requirement ID before an unrelated rebase")
def test_5098_a_duplicate_id_the_branch_tip_already_held_exits_2_naming_it_and_its_file_and_adds_no_renumber_commit(
        monkeypatch, tmp_path, rebase_onto_default, run_cli):
    for who in ("AUTHOR", "COMMITTER"):
        monkeypatch.setenv(f"GIT_{who}_NAME", "veri")
        monkeypatch.setenv(f"GIT_{who}_EMAIL", "veri@example.test")

    def git(repo, *args):
        return subprocess.run(["git", "-C", str(repo), *args], check=True, text=True,
                              stdout=subprocess.PIPE, stderr=subprocess.DEVNULL).stdout.strip()

    origin, seed, clone = tmp_path / "origin.git", tmp_path / "seed", tmp_path / "clone"
    subprocess.run(["git", "init", "-q", "--bare", "-b", "main", str(origin)], check=True)
    subprocess.run(["git", "init", "-q", "-b", "main", str(seed)], check=True)
    (seed / "REQUIREMENTS.md").write_text(_4922_table("a.md", [("X1", "A.")]))
    git(seed, "add", "-A")
    git(seed, "commit", "-q", "-m", "initial")
    git(seed, "push", "-q", str(origin), "main")
    subprocess.run(["git", "clone", "-q", str(origin), str(clone)], check=True, stderr=subprocess.DEVNULL)
    git(clone, "checkout", "-q", "-b", "tdd/5098-a-run")
    (clone / "REQUIREMENTS.md").write_text(_4922_table("a.md", [("X1", "A.")]) + _4922_table("b.md", [("X1", "B.")]))
    git(clone, "commit", "-q", "-am", "docs: a duplicate within the branch (#5098)")
    (seed / "other.txt").write_text("another run's work\n")
    git(seed, "add", "-A")
    git(seed, "commit", "-q", "-m", "feat: another run merged (#2)")
    git(seed, "push", "-q", str(origin), "main")
    (clone / ".tdd").mkdir()
    (clone / ".git" / "info" / "exclude").write_text(".tdd/\n")

    code, _, err = run_cli(rebase_onto_default, [], cwd=clone)

    subjects = git(clone, "log", "--format=%s", "origin/main..HEAD").splitlines()
    assert (code, "X1" in err, "REQUIREMENTS.md" in err,
            "docs: renumber requirement rows the rebase base already holds" in subjects) == (2, True, True, False), err


@pytest.mark.process("git: a real clone whose branch repeats a row ID only in a tracked file other than REQUIREMENTS.md")
def test_5098_a_row_id_repeated_only_outside_a_requirements_file_is_not_refused_and_the_rebase_exits_0(
        monkeypatch, tmp_path, rebase_onto_default, run_cli):
    for who in ("AUTHOR", "COMMITTER"):
        monkeypatch.setenv(f"GIT_{who}_NAME", "veri")
        monkeypatch.setenv(f"GIT_{who}_EMAIL", "veri@example.test")

    def git(repo, *args):
        return subprocess.run(["git", "-C", str(repo), *args], check=True, text=True,
                              stdout=subprocess.PIPE, stderr=subprocess.DEVNULL).stdout.strip()

    origin, seed, clone = tmp_path / "origin.git", tmp_path / "seed", tmp_path / "clone"
    subprocess.run(["git", "init", "-q", "--bare", "-b", "main", str(origin)], check=True)
    subprocess.run(["git", "init", "-q", "-b", "main", str(seed)], check=True)
    (seed / "REQUIREMENTS.md").write_text(_4922_table("a.md", [("X1", "A.")]))
    git(seed, "add", "-A")
    git(seed, "commit", "-q", "-m", "initial")
    git(seed, "push", "-q", str(origin), "main")
    subprocess.run(["git", "clone", "-q", str(origin), str(clone)], check=True, stderr=subprocess.DEVNULL)
    git(clone, "checkout", "-q", "-b", "tdd/5098-a-run")
    notes = _4922_table("a.md", [("X1", "A.")]) + _4922_table("b.md", [("X1", "B.")])
    (clone / "notes.md").write_text(notes)
    git(clone, "add", "-A")
    git(clone, "commit", "-q", "-m", "docs: notes repeating a row ID (#5098)")
    (seed / "other.txt").write_text("another run's work\n")
    git(seed, "add", "-A")
    git(seed, "commit", "-q", "-m", "feat: another run merged (#2)")
    git(seed, "push", "-q", str(origin), "main")
    (clone / ".tdd").mkdir()
    (clone / ".git" / "info" / "exclude").write_text(".tdd/\n")

    code, _, err = run_cli(rebase_onto_default, [], cwd=clone)

    rebased = git(clone, "merge-base", "--is-ancestor", "origin/main", "HEAD") == ""
    assert (code, rebased, (clone / "notes.md").read_text() == notes,
            git(clone, "log", "--format=%s", "origin/main..HEAD").splitlines()) == (
        0, True, True, ["docs: notes repeating a row ID (#5098)"]), err


@pytest.mark.process("git: a real clone whose branch added a (dropped) row under an ID the moved origin main also added")
def test_5098_a_dropped_row_whose_id_the_new_base_took_is_not_given_a_new_id_by_the_renumber(
        monkeypatch, tmp_path, rebase_onto_default, run_cli):
    a, b = [("PL1", "a one")], [("PL2", "b one")]
    code, text, _ = _4922_rebase(
        monkeypatch, tmp_path, run_cli, rebase_onto_default,
        base=_4922_table("a.md", a) + _4922_table("b.md", b),
        branch=_4922_table("a.md", a) + _4922_table("b.md", [*b, ("PL3", "(dropped)")]),
        main=_4922_table("a.md", [*a, ("PL3", "main three")]) + _4922_table("b.md", b))

    dropped = [line.split("|")[1].strip() for line in text.splitlines()
               if line.startswith("| PL") and line.split("|")[2].strip() == "(dropped)"]
    assert (code, "| PL3 | main three |" in text, dropped) == (0, True, ["PL3"]), text


@pytest.mark.process("git: a real clone whose branch base already held a duplicate requirement ID")
def test_5098_a_duplicate_id_the_branch_base_already_held_is_not_the_branchs_and_the_rebase_exits_0(
        monkeypatch, tmp_path, rebase_onto_default, run_cli):
    code, text, status = _4922_rebase(
        monkeypatch, tmp_path, run_cli, rebase_onto_default,
        base=_4922_table("a.md", [("PL1", "a one")]) + _4922_table("b.md", [("PL1", "b one")]),
        branch=_4922_table("a.md", [("PL1", "a one"), ("PL2", "a two")]) + _4922_table("b.md", [("PL1", "b one")]),
        main=_4922_table("a.md", [("PL1", "a one")]) + _4922_table("b.md", [("PL1", "b one"), ("PL3", "b three")]))

    assert (code, "| PL2 | a two |" in text, "| PL3 | b three |" in text, text.count("| PL1 |"), status) == (
        0, True, True, 2, ""), text


@pytest.mark.process("git: a real clone rebased twice after its (dropped) row kept an ID the moved origin main took")
def test_5098_a_second_rebase_after_a_dropped_row_kept_an_id_the_base_took_exits_0(
        monkeypatch, tmp_path, rebase_onto_default, run_cli):
    a, b = [("PL1", "a one")], [("PL2", "b one")]
    first, _, _ = _4922_rebase(
        monkeypatch, tmp_path, run_cli, rebase_onto_default,
        base=_4922_table("a.md", a) + _4922_table("b.md", b),
        branch=_4922_table("a.md", a) + _4922_table("b.md", [*b, ("PL3", "(dropped)")]),
        main=_4922_table("a.md", [*a, ("PL3", "main three")]) + _4922_table("b.md", b))
    seed, clone = tmp_path / "seed", tmp_path / "clone"
    (seed / "other.txt").write_text("another run's work\n")
    origin = str(tmp_path / "origin.git")
    for args in (["add", "-A"], ["commit", "-q", "-m", "feat: another run merged (#3)"], ["push", "-q", origin, "main"]):
        subprocess.run(["git", "-C", str(seed), *args], check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)

    second, _, err = run_cli(rebase_onto_default, [], cwd=clone)

    assert (first, second, (clone / "other.txt").is_file()) == (0, 0, True), err


@pytest.mark.process("git: a real clone whose branch deleted a REQUIREMENTS.md the moved origin main still holds")
def test_4922_a_branch_that_deleted_a_requirements_file_rebases_with_0_and_prints_both_shas(
        monkeypatch, tmp_path, rebase_onto_default, run_cli):
    for who in ("AUTHOR", "COMMITTER"):
        monkeypatch.setenv(f"GIT_{who}_NAME", "veri")
        monkeypatch.setenv(f"GIT_{who}_EMAIL", "veri@example.test")

    def git(repo, *args):
        return subprocess.run(["git", "-C", str(repo), *args], check=True, text=True,
                              stdout=subprocess.PIPE, stderr=subprocess.DEVNULL).stdout.strip()

    origin, seed, clone = tmp_path / "origin.git", tmp_path / "seed", tmp_path / "clone"
    subprocess.run(["git", "init", "-q", "--bare", "-b", "main", str(origin)], check=True)
    subprocess.run(["git", "init", "-q", "-b", "main", str(seed)], check=True)
    (seed / "sub").mkdir()
    (seed / "sub" / "REQUIREMENTS.md").write_text(_4922_table("a.md", [("PL1", "a one")]))
    git(seed, "add", "-A")
    git(seed, "commit", "-q", "-m", "initial")
    git(seed, "push", "-q", str(origin), "main")
    subprocess.run(["git", "clone", "-q", str(origin), str(clone)], check=True, stderr=subprocess.DEVNULL)
    git(clone, "checkout", "-q", "-b", "tdd/4922-a-run")
    git(clone, "rm", "-q", "sub/REQUIREMENTS.md")
    git(clone, "commit", "-q", "-m", "docs: drop the sub requirements (#4922)")
    (seed / "other.txt").write_text("another run's work\n")
    git(seed, "add", "-A")
    git(seed, "commit", "-q", "-m", "feat: another run merged (#2)")
    git(seed, "push", "-q", str(origin), "main")
    pre, onto = git(clone, "rev-parse", "HEAD"), git(seed, "rev-parse", "HEAD")
    (clone / ".tdd").mkdir()
    (clone / ".git" / "info" / "exclude").write_text(".tdd/\n")

    code, out, err = run_cli(rebase_onto_default, [], cwd=clone)

    assert (code, out, err, (clone / "sub" / "REQUIREMENTS.md").exists(), git(clone, "rev-parse", "HEAD~1"),
            git(clone, "status", "--porcelain=v1", "--untracked-files=all")) == (
        0, f"{pre}\n{onto}\n", "", False, onto, "")


@pytest.mark.process("git: a real clone of a stacked run whose local stack branch is ahead of origin's, rebased with and"
                     " without a .tdd/github-outage naming Git Operations")
@pytest.mark.parametrize("outage", [True, False])
def test_a_stacked_rebase_under_a_git_operations_outage_asks_origin_nothing_and_lands_on_the_local_stack(
        monkeypatch, tmp_path, rebase_onto_default, run_cli, outage):
    for who in ("AUTHOR", "COMMITTER"):
        monkeypatch.setenv(f"GIT_{who}_NAME", "veri")
        monkeypatch.setenv(f"GIT_{who}_EMAIL", "veri@example.test")

    def git(repo, *args):
        return subprocess.run(["git", "-C", str(repo), *args], check=True, text=True,
                              stdout=subprocess.PIPE, stderr=subprocess.DEVNULL).stdout.strip()

    def commit(repo, name, body, message):
        (repo / name).write_text(body)
        git(repo, "add", "-A")
        git(repo, "commit", "-q", "-m", message)

    origin, seed, clone = tmp_path / "origin.git", tmp_path / "seed", tmp_path / "clone"
    subprocess.run(["git", "init", "-q", "--bare", "-b", "main", str(origin)], check=True)
    subprocess.run(["git", "init", "-q", "-b", "main", str(seed)], check=True)
    commit(seed, "CLAUDE.md", "veri: stack branch: stack\n", "initial")
    git(seed, "push", "-q", str(origin), "main")
    git(seed, "checkout", "-q", "-b", "stack")
    commit(seed, "stacked.txt", "joined\n", "feat: a join origin's stack holds")
    git(seed, "push", "-q", str(origin), "stack")
    remote = git(seed, "rev-parse", "HEAD")
    subprocess.run(["git", "clone", "-q", str(origin), str(clone)], check=True, stderr=subprocess.DEVNULL)
    git(clone, "checkout", "-q", "-b", "stack", "origin/stack")
    commit(clone, "ahead.txt", "local\n", "feat: a join the local stack holds alone")
    local = git(clone, "rev-parse", "HEAD")
    git(clone, "checkout", "-q", "-b", "tdd/1-a-run", "origin/main")
    commit(clone, "work.txt", "the run's work\n", "feat: a step's green commit")
    (clone / ".git" / "info" / "exclude").write_text(".tdd/\n")
    (clone / ".tdd").mkdir()
    (clone / ".tdd" / "issue-1-base").write_text("stack\n")
    if outage:
        (clone / ".tdd" / "github-outage").write_text(
            "Incident with Git\tGit Operations, Pull Requests\t2026-11-16 05:59\t42\n")
    gitmod = rebase_onto_default.stack_branch.git
    asked = []

    def spy(real):
        def spied(*args, **kwargs):
            asked.append(args)
            return real(*args, **kwargs)
        return spied

    monkeypatch.setattr(rebase_onto_default, "git", spy(rebase_onto_default.git))
    monkeypatch.setattr(gitmod, "git", spy(gitmod.git))
    monkeypatch.setattr(gitmod, "network", spy(gitmod.network))
    onto = local if outage else remote

    code, out, err = run_cli(rebase_onto_default, [], cwd=clone)

    record = clone / ".tdd" / "issue-1-branch-base"
    assert (code, out.splitlines()[-1:], record.read_text() if record.exists() else None,
            git(clone, "rev-parse", "HEAD~1"), [a for a in asked if {"fetch", "ls-remote"} & set(a)] == []) == (
        0, [onto], onto + "\n", onto, outage)


@pytest.mark.process("git, rebase-onto-default.sh and push-branch.sh: a real pushed run branch carrying an unpushed "
                     "commit whose rebase conflicts, resolved by hand and re-recorded with --resolved, then pushed")
def test_5049_after_a_conflicted_rebase_resolved_by_hand_the_push_rebased_from_the_head_read_before_it_lands(
        monkeypatch, tmp_path, rebase_onto_default, run_cli):
    push_branch = importlib.import_module("veri.push_branch")
    monkeypatch.setattr(importlib.import_module("veri.pointer_comment"), "after_push", lambda: None)
    for who in ("AUTHOR", "COMMITTER"):
        monkeypatch.setenv(f"GIT_{who}_NAME", "veri")
        monkeypatch.setenv(f"GIT_{who}_EMAIL", "veri@example.test")
    landed_env = {"VERI_ISSUE": "1", "VERI_ACTOR": "conductor", "VERI_PUSH_BACKOFF": "0", "VERI_PUSH_RETRIES": "0"}

    def git(repo, *args):
        return subprocess.run(["git", "-C", str(repo), *args], check=True, text=True,
                              stdout=subprocess.PIPE, stderr=subprocess.DEVNULL).stdout.strip()

    def commit(repo, name, body, message):
        (repo / name).write_text(body)
        git(repo, "add", "-A")
        git(repo, "commit", "-q", "-m", message)

    origin, seed, clone = tmp_path / "origin.git", tmp_path / "seed", tmp_path / "clone"
    subprocess.run(["git", "init", "-q", "--bare", "-b", "main", str(origin)], check=True)
    subprocess.run(["git", "init", "-q", "-b", "main", str(seed)], check=True)
    commit(seed, "file.txt", "base\n", "initial")
    git(seed, "push", "-q", str(origin), "main")
    subprocess.run(["git", "clone", "-q", str(origin), str(clone)], check=True, stderr=subprocess.DEVNULL)
    (clone / ".git" / "info" / "exclude").write_text(".tdd/\n")
    (clone / ".tdd").mkdir()
    git(clone, "checkout", "-q", "-b", "tdd/1-a-run")
    commit(clone, "work.txt", "the run's work\n", "feat: a step's green commit (#1)")
    assert run_cli(push_branch, [], env=landed_env, cwd=clone)[0] == 0
    commit(clone, "file.txt", "the run's edit\n", "docs: regrade the prose the branch signed (#1)")
    commit(seed, "file.txt", "another run's edit\n", "feat: another run merged (#2)")
    git(seed, "push", "-q", str(origin), "main")
    onto = git(seed, "rev-parse", "HEAD")
    pre = git(clone, "rev-parse", "HEAD")  # DRAFT-PR.md's `git rev-parse HEAD   # → <pre-rebase-sha>`
    assert run_cli(rebase_onto_default, [], cwd=clone, env={"VERI_STATE_LABEL_ISSUE": "1"})[0] == 1
    # The develop-rebase leaf redoes the rebase onto <onto-sha> and resolves it.
    subprocess.run(["git", "-C", str(clone), "rebase", onto], text=True,
                   stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    (clone / "file.txt").write_text("both edits\n")
    git(clone, "add", "file.txt")
    git(clone, "-c", "core.editor=true", "rebase", "--continue")
    assert run_cli(rebase_onto_default, ["--resolved", onto], cwd=clone)[0] == 0
    tip = git(clone, "rev-parse", "HEAD")

    code, out, err = run_cli(push_branch, ["--rebased-from=%s" % pre], env=landed_env, cwd=clone)

    assert (code, git(origin, "rev-parse", "tdd/1-a-run")) == (0, tip), err


@pytest.mark.process("rebase-onto-default.sh refusing a bare --resolved as a real process")
def test_rebase_onto_default_sh_hands_its_arguments_to_main(tmp_path):
    ran = subprocess.run([str(SCRIPTS / "rebase-onto-default.sh"), "--resolved"], cwd=tmp_path,
                         stdin=subprocess.DEVNULL, capture_output=True, text=True)

    assert (ran.returncode, ran.stdout) == (2, "")
    assert ran.stderr == ("rebase-onto-default: --resolved takes one <onto-sha>\n"
                          "usage: rebase-onto-default.sh [--graded-only] | --resolved <onto-sha>\n")


@pytest.mark.process("git: a real rebase in a worktree or main working tree, the owner and mode of every entry read before and after")
@pytest.mark.parametrize("euid, remote, linked", [
    pytest.param(1000, "true", True, id="not-uid-0-with-remote-true"),
    pytest.param(0, None, True, id="uid-0-without-remote"),
    pytest.param(0, "true", False, id="cloud-root-main-working-tree"),
])
def test_main_changes_no_owner_or_mode_beyond_what_git_rewrites_outside_a_cloud_root_worktree_6140(
        monkeypatch, tmp_path, rebase_onto_default, run_cli, euid, remote, linked):
    for who in ("AUTHOR", "COMMITTER"):
        monkeypatch.setenv(f"GIT_{who}_NAME", "veri")
        monkeypatch.setenv(f"GIT_{who}_EMAIL", "veri@example.test")

    def git(repo, *args):
        return subprocess.run(["git", "-C", str(repo), *args], check=True, text=True,
                              stdout=subprocess.PIPE, stderr=subprocess.DEVNULL).stdout.strip()

    def commit(repo, name, body, message):
        (repo / name).write_text(body)
        git(repo, "add", "-A")
        git(repo, "commit", "-q", "-m", message)

    def entries(root):
        found = {path: path.lstat() for path in [root, *root.rglob("*")]}
        return {path: (at.st_ino, (at.st_uid, at.st_gid, at.st_mode)) for path, at in found.items()}

    umask = os.umask(0o022)
    try:
        origin, seed, clone = tmp_path / "origin.git", tmp_path / "seed", tmp_path / "clone"
        subprocess.run(["git", "init", "-q", "--bare", "-b", "main", str(origin)], check=True)
        subprocess.run(["git", "init", "-q", "-b", "main", str(seed)], check=True)
        commit(seed, "file.txt", "base\n", "initial")
        git(seed, "push", "-q", str(origin), "main")
        subprocess.run(["git", "clone", "-q", str(origin), str(clone)], check=True, stderr=subprocess.DEVNULL)
        checkout = clone / ".tdd" / "wt" / "1" if linked else clone
        if linked:
            git(clone, "worktree", "add", "-q", "-b", "tdd/1-a-run", str(checkout))
        else:
            git(clone, "checkout", "-q", "-b", "tdd/1-a-run")
        commit(checkout, "work.txt", "the run's work\n", "feat: a step's green commit (#1)")
        commit(seed, "file.txt", "another run's edit\n", "feat: another run merged (#2)")
        git(seed, "push", "-q", str(origin), "main")
        before = entries(clone)

        chowned = []
        monkeypatch.setattr(os, "geteuid", lambda: euid)
        monkeypatch.setattr(os, "chown", lambda path, *args, **kwargs: chowned.append(path))
        if remote:
            monkeypatch.setenv("CLAUDE_CODE_REMOTE", remote)
        else:
            monkeypatch.delenv("CLAUDE_CODE_REMOTE", raising=False)

        code, _, err = run_cli(rebase_onto_default, [], cwd=checkout)
    finally:
        os.umask(umask)

    assert (code, err) == (0, "")
    assert (checkout / "file.txt").read_text() == "another run's edit\n"
    after = entries(clone)
    kept = [path for path in before.keys() & after.keys() if before[path][0] == after[path][0]]
    assert {path: (before[path][1], after[path][1]) for path in kept if before[path][1] != after[path][1]} == {}
    written = after.keys() - set(kept)
    assert [path for path in written if after[path][1][2] & 0o020 and not path.is_symlink()] == []
    assert chowned == []


@pytest.mark.process("git: a real run worktree rebased, aborted on a conflict, or left without its appends, the owner handed over read at each chown")
@pytest.mark.parametrize("ending, want_code", [
    pytest.param("rebased", 0, id="rebased"),
    pytest.param("conflict", 1, id="aborted-on-a-conflict"),
    pytest.param("appends-lost", 2, id="appends-not-reapplied"),
])
def test_main_hands_every_tracked_file_it_rewrote_in_a_cloud_root_run_worktree_to_uid_and_gid_1000_however_it_ends_6140(
        monkeypatch, tmp_path, rebase_onto_default, run_cli, ending, want_code):
    for who in ("AUTHOR", "COMMITTER"):
        monkeypatch.setenv(f"GIT_{who}_NAME", "veri")
        monkeypatch.setenv(f"GIT_{who}_EMAIL", "veri@example.test")

    def git(repo, *args):
        return subprocess.run(["git", "-C", str(repo), *args], check=True, text=True,
                              stdout=subprocess.PIPE, stderr=subprocess.DEVNULL).stdout.strip()

    def commit(repo, files, message):
        for name, body in files.items():
            (repo / name).parent.mkdir(exist_ok=True)
            (repo / name).write_text(body)
        git(repo, "add", "-A")
        git(repo, "commit", "-q", "-m", message)

    origin, seed, clone = tmp_path / "origin.git", tmp_path / "seed", tmp_path / "clone"
    subprocess.run(["git", "init", "-q", "--bare", "-b", "main", str(origin)], check=True)
    subprocess.run(["git", "init", "-q", "-b", "main", str(seed)], check=True)
    commit(seed, {"file.txt": "base\n", ".tdd/issue-1.md": "- [ ] step one\n- [ ] step two\n"}, "initial")
    git(seed, "push", "-q", str(origin), "main")
    subprocess.run(["git", "clone", "-q", str(origin), str(clone)], check=True, stderr=subprocess.DEVNULL)
    checkout = clone / ".tdd" / "wt" / "1"
    git(clone, "worktree", "add", "-q", "-b", "tdd/1-a-run", str(checkout))
    commit(checkout, {"file.txt": "the run's edit\n"} if ending == "conflict" else {"work.txt": "the run's work\n"},
           "feat: a step's green commit (#1)")
    upstream = {"file.txt": "another run's edit\n"}
    if ending == "appends-lost":
        upstream[".tdd/issue-1.md"] = "- [ ] step one\n- [ ] step two, reworded\n"
    commit(seed, upstream, "feat: another run merged (#2)")
    git(seed, "push", "-q", str(origin), "main")
    ledger = checkout / ".tdd" / "issue-1.md"
    ledger.write_text(ledger.read_text() + "- [ ] step three\n")

    def tracked():
        return [checkout / name for name in git(checkout, "ls-files").splitlines()]

    def written(path):
        found = os.lstat(path)
        return found.st_ino, found.st_mtime_ns, pathlib.Path(path).read_bytes()

    long_ago = 10**18
    for path in tracked():
        os.utime(path, ns=(long_ago, long_ago))
    handed = {}

    def chown(path, uid, gid, **kwargs):
        if (uid, gid) == (1000, 1000) and os.path.isfile(path):
            handed[os.path.realpath(path)] = written(path)

    monkeypatch.setattr(os, "geteuid", lambda: 0)
    monkeypatch.setattr(os, "chown", chown)
    monkeypatch.setenv("CLAUDE_CODE_REMOTE", "true")

    code, _, err = run_cli(rebase_onto_default, [], cwd=checkout)

    assert code == want_code, err
    rewritten = [path for path in tracked() if path.lstat().st_mtime_ns != long_ago]
    assert {checkout / "file.txt", ledger} <= set(rewritten)
    assert [str(path.relative_to(checkout)) for path in rewritten
            if handed.get(os.path.realpath(path)) != written(path)] == []


@pytest.mark.process("git: a real run worktree rebased, then the renumbering commit refused by a hook, the owner handed over read at each chown")
def test_main_hands_every_tracked_file_it_rewrote_in_a_cloud_root_run_worktree_to_uid_and_gid_1000_when_the_rebase_raises_6140(
        monkeypatch, tmp_path, rebase_onto_default, run_cli):
    for who in ("AUTHOR", "COMMITTER"):
        monkeypatch.setenv(f"GIT_{who}_NAME", "veri")
        monkeypatch.setenv(f"GIT_{who}_EMAIL", "veri@example.test")

    def git(repo, *args):
        return subprocess.run(["git", "-C", str(repo), *args], check=True, text=True,
                              stdout=subprocess.PIPE, stderr=subprocess.DEVNULL).stdout.strip()

    def commit(repo, files, message):
        for name, body in files.items():
            (repo / name).parent.mkdir(exist_ok=True)
            (repo / name).write_text(body)
        git(repo, "add", "-A")
        git(repo, "commit", "-q", "-m", message)

    def requirements(a_rows, b_rows):
        return _4922_table("a.md", a_rows) + _4922_table("b.md", b_rows)

    a_rows, b_rows = [("PL1", "a one"), ("PL2", "a two")], [("PL3", "b one"), ("PL4", "b two")]
    origin, seed, clone = tmp_path / "origin.git", tmp_path / "seed", tmp_path / "clone"
    subprocess.run(["git", "init", "-q", "--bare", "-b", "main", str(origin)], check=True)
    subprocess.run(["git", "init", "-q", "-b", "main", str(seed)], check=True)
    commit(seed, {"file.txt": "base\n", "REQUIREMENTS.md": requirements(a_rows, b_rows),
                  ".tdd/issue-1.md": "- [ ] step one\n"}, "initial")
    git(seed, "push", "-q", str(origin), "main")
    subprocess.run(["git", "clone", "-q", str(origin), str(clone)], check=True, stderr=subprocess.DEVNULL)
    checkout = clone / ".tdd" / "wt" / "1"
    git(clone, "worktree", "add", "-q", "-b", "tdd/1-a-run", str(checkout))
    commit(checkout, {"REQUIREMENTS.md": requirements(a_rows, b_rows + [("PL5", "the branch's row")])},
           "docs: the run's row (#1)")
    commit(seed, {"file.txt": "another run's edit\n",
                  "REQUIREMENTS.md": requirements(a_rows + [("PL5", "main's row")], b_rows)},
           "feat: another run merged (#2)")
    git(seed, "push", "-q", str(origin), "main")
    hook = clone / ".git" / "hooks" / "pre-commit"
    hook.write_text("#!/bin/sh\nexit 1\n")
    hook.chmod(0o755)
    ledger = checkout / ".tdd" / "issue-1.md"
    ledger.write_text(ledger.read_text() + "- [ ] step two\n")

    def tracked():
        return [checkout / name for name in git(checkout, "ls-files").splitlines()]

    def written(path):
        found = os.lstat(path)
        return found.st_ino, found.st_mtime_ns, pathlib.Path(path).read_bytes()

    long_ago = 10**18
    for path in tracked():
        os.utime(path, ns=(long_ago, long_ago))
    handed = {}

    def chown(path, uid, gid, **kwargs):
        if (uid, gid) == (1000, 1000) and os.path.isfile(path):
            handed[os.path.realpath(path)] = written(path)

    monkeypatch.setattr(os, "geteuid", lambda: 0)
    monkeypatch.setattr(os, "chown", chown)
    monkeypatch.setenv("CLAUDE_CODE_REMOTE", "true")

    code, _, err = run_cli(rebase_onto_default, [], cwd=checkout)

    assert (code, "rebase-onto-default.sh: CalledProcessError: " in err) == (2, True), err
    rewritten = [path for path in tracked() if path.lstat().st_mtime_ns != long_ago]
    assert {checkout / "file.txt", checkout / "REQUIREMENTS.md", ledger} <= set(rewritten)
    assert [str(path.relative_to(checkout)) for path in rewritten
            if handed.get(os.path.realpath(path)) != written(path)] == []


@pytest.mark.process("git: a real run worktree already holding origin/main, its set-aside appends re-applied, the owner handed over read at each chown")
def test_main_hands_each_tdd_file_whose_set_aside_appends_it_reapplied_to_uid_and_gid_1000_when_up_to_date_with_3_in_a_cloud_root_run_worktree_6140(
        monkeypatch, tmp_path, rebase_onto_default, run_cli):
    for who in ("AUTHOR", "COMMITTER"):
        monkeypatch.setenv(f"GIT_{who}_NAME", "veri")
        monkeypatch.setenv(f"GIT_{who}_EMAIL", "veri@example.test")

    def git(repo, *args):
        return subprocess.run(["git", "-C", str(repo), *args], check=True, text=True,
                              stdout=subprocess.PIPE, stderr=subprocess.DEVNULL).stdout.strip()

    origin, clone = tmp_path / "origin.git", tmp_path / "clone"
    subprocess.run(["git", "init", "-q", "--bare", "-b", "main", str(origin)], check=True)
    subprocess.run(["git", "clone", "-q", str(origin), str(clone)], check=True, stderr=subprocess.DEVNULL)
    git(clone, "checkout", "-q", "-b", "main")
    (clone / ".tdd").mkdir()
    for name in ("issue-1.md", "issue-1-notes.md"):
        (clone / ".tdd" / name).write_text("- [x] step one\n")
    git(clone, "add", "-A")
    git(clone, "commit", "-q", "-m", "plan: scope #1 (#1)")
    git(clone, "push", "-q", "origin", "main")
    checkout = clone / ".tdd" / "wt" / "1"
    git(clone, "worktree", "add", "-q", "-b", "tdd/1-a-run", str(checkout))
    appended = [checkout / ".tdd" / "issue-1.md", checkout / ".tdd" / "issue-1-notes.md"]
    for path in appended:
        path.write_text(path.read_text() + "- [ ] step two\n")
    saved = pathlib.Path(git(checkout, "rev-parse", "--git-path", "set-aside-tdd-appends.diff"))
    saved.write_text(git(checkout, "diff") + "\n")
    git(checkout, "checkout", "--", ".tdd")

    def written(path):
        found = os.lstat(path)
        return found.st_ino, found.st_mtime_ns, pathlib.Path(path).read_bytes()

    long_ago = 10**18
    for path in appended:
        os.utime(path, ns=(long_ago, long_ago))
    handed = {}

    def chown(path, uid, gid, **kwargs):
        if (uid, gid) == (1000, 1000) and os.path.isfile(path):
            handed[os.path.realpath(path)] = written(path)

    monkeypatch.setattr(os, "geteuid", lambda: 0)
    monkeypatch.setattr(os, "chown", chown)
    monkeypatch.setenv("CLAUDE_CODE_REMOTE", "true")

    code, _, err = run_cli(rebase_onto_default, [], cwd=checkout)

    assert code == 3, err
    assert [path.read_text() for path in appended] == ["- [x] step one\n- [ ] step two\n"] * 2
    assert [path.name for path in appended if path.lstat().st_mtime_ns == long_ago] == []
    assert [path.name for path in appended if handed.get(os.path.realpath(path)) != written(path)] == []
