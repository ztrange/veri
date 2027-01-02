"""Cases for the uncommitted .tdd appends rebase_onto_default.py keeps across a rebase, with a real process."""
import importlib
import pathlib
import subprocess

import pytest


@pytest.fixture
def rebase_onto_default():
    return importlib.import_module("veri.rebase_onto_default")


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
