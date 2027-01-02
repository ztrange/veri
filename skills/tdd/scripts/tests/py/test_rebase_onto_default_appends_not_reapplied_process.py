"""Cases for rebase_onto_default.py stopping with 2 when the kept appends cannot be reapplied, with a real process."""
import importlib
import os
import pathlib
import shutil
import subprocess

import pytest


@pytest.fixture
def rebase_onto_default():
    return importlib.import_module("veri.rebase_onto_default")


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
