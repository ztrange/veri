"""Cases for the set-aside appends file rebase_onto_default.py leaves, reapplies and removes, with a real process."""
import importlib
import os
import pathlib
import shutil
import subprocess

import pytest


@pytest.fixture
def rebase_onto_default():
    return importlib.import_module("veri.rebase_onto_default")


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
    code, _, _ = run_cli(rebase_onto_default, [], cwd=clone)

    assert (code, ledger.read_text()) == (0, "- [x] step one\n- [ ] step two ⟦added⟧\n")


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

    assert ledger.read_text().splitlines() == ["- [x] twin step", "- [ ] other step", "- [ ] twin step"]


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

    assert (code, [str(p) in err.split() for p in [saved, *kept]]) == (2, [True, True, True])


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
