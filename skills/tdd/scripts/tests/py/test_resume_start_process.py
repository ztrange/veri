"""Cases for resume-start.sh (PRD 038.6, #4389) that start a real process: the shim's usage, and the step base a
carried rebase leaves."""
import importlib
import os
import subprocess

import pytest

from conftest import SCRIPTS
from repo_builder import commit_all, git, new_repo, origin_head_at

LEDGER = ".tdd/issue-12.md"
STEP = "two docs ⟦diff-checked⟧ ⟦criterion 2⟧"
PLAN = "# Plan for #12\n\n- [x] one ⟦criterion 1⟧\n- [ ] %s\n" % STEP
IDENTITY = {"GIT_AUTHOR_NAME": "t", "GIT_AUTHOR_EMAIL": "t@example.com", "GIT_COMMITTER_NAME": "t",
            "GIT_COMMITTER_EMAIL": "t@example.com", "GIT_EDITOR": "true"}


@pytest.mark.process("resume-start.sh's /bin/sh shim exec'd on the interpreter with no argument")
def test_4389_the_shim_with_no_argument_prints_its_usage_and_exits_2(tmp_path):
    ran = subprocess.run([str(SCRIPTS / "resume-start.sh")], cwd=tmp_path, stdin=subprocess.DEVNULL,
                         capture_output=True, text=True, timeout=60)

    assert (ran.returncode, ran.stdout, ran.stderr) == (2, "", "usage: resume-start.sh <n>\n")


@pytest.mark.process("resume-start in-process over real git: a scratch repository whose branch the develop-rebase "
                     "stand-in rebases")
def test_6371_a_rebase_that_needs_no_repair_commit_leaves_the_diff_checked_step_base_at_the_rebased_tick(
        tmp_path, monkeypatch, run_cli):
    fused = importlib.import_module("veri.fused")
    resume_start = importlib.import_module("veri.resume_start")
    diff_step = importlib.import_module("veri.diff_step")
    real = fused.run_script
    wt = new_repo(tmp_path / ".tdd" / "wt" / "12")
    base = commit_all(wt, "base", **{"shared.txt": "base\n"})
    git(wt, "checkout", "-q", "-b", "tdd/12-x")
    (wt / ".tdd").mkdir()
    (wt / LEDGER).write_text(PLAN)
    (wt / "shared.txt").write_text("the done step's edit\n")
    git(wt, "add", "shared.txt")
    git(wt, "add", "-f", LEDGER)
    git(wt, "commit", "-q", "-m", "one (#12)")
    pre = git(wt, "rev-parse", "HEAD")
    git(wt, "checkout", "-q", "main")
    onto = commit_all(wt, "a sibling", **{"shared.txt": "a sibling's edit\n"})
    origin_head_at(wt)
    git(wt, "checkout", "-q", "tdd/12-x")
    for name, text in {
            "preflight": "worktree=%s\nfast_cmd=make unit\ndefault_branch=main\nrun=resume\n"
                         "conflict=shared.txt\npre_rebase_sha=%s\n" % (wt, pre),
            "run-start": "run=resume\nspec=.tdd/issue-12-spec.md\nverify_plan=skip\n",
            "spec.md": "## Acceptance criteria\n\n- [x] first\n- [ ] second\n",
            "branch-base": base + "\n"}.items():
        (wt / ".tdd" / ("issue-12-" + name)).write_text(text)

    def resolve():
        subprocess.run(["git", "rebase", "-q", onto], cwd=wt, env={**os.environ, **IDENTITY}, capture_output=True,
                       timeout=60)
        (wt / "shared.txt").write_text("a sibling's edit\nthe done step's edit\n")
        git(wt, "add", "shared.txt")
        git(wt, "-c", "core.editor=true", "rebase", "--continue")
        (wt / ".tdd" / "develop-rebase.out").write_text("REBASE: RESOLVED\n")

    def answer(name, *args, cwd=None, env=None, **kw):
        what = os.path.basename(name)
        if what == "git":
            return real(name, *args, cwd=cwd, env=env, **kw)
        if what == "detach-leaf.sh" and args[1] == "develop-rebase":
            resolve()
        if what in ("next-pending-refactor.sh", "stop-requested.sh"):
            return 3, "", ""
        said = {"extract-result.sh": "REBASE: RESOLVED\n", "gh": "https://github.com/o/r/pull/77\n",
                "next-unchecked.sh": STEP + "\n", "ledger-steps.sh": STEP + "\n"}
        return 0, said.get(what, ""), ""

    monkeypatch.setattr(fused, "run_script", answer)
    code, out, err = run_cli(resume_start, ["12"], cwd=str(tmp_path), env=IDENTITY)

    assert code == 0, out + err
    tick = git(wt, "log", "-1", "--format=%H", "--grep=^one (#12)$")
    assert (tick != pre, git(wt, "rev-parse", "HEAD~1")) == (True, onto)
    assert diff_step.step_base("12", str(wt)) == tick
    assert (wt / LEDGER).read_text() == PLAN
    assert git(wt, "status", "--porcelain", "--", LEDGER) == ""


@pytest.mark.process("resume-start in-process over real git: a scratch repository whose branch the develop-rebase "
                     "stand-in rebases and repairs")
def test_6371_a_killed_attempts_commit_after_a_verified_rebase_repair_stays_in_the_diff_checked_steps_diff(
        tmp_path, monkeypatch, run_cli):
    fused = importlib.import_module("veri.fused")
    resume_start = importlib.import_module("veri.resume_start")
    diff_step = importlib.import_module("veri.diff_step")
    real = fused.run_script
    wt = new_repo(tmp_path / ".tdd" / "wt" / "12")
    base = commit_all(wt, "base", **{"shared.txt": "base\n"})
    git(wt, "checkout", "-q", "-b", "tdd/12-x")
    (wt / ".tdd").mkdir()
    (wt / LEDGER).write_text(PLAN)
    (wt / "shared.txt").write_text("the done step's edit\n")
    git(wt, "add", "shared.txt")
    git(wt, "add", "-f", LEDGER)
    git(wt, "commit", "-q", "-m", "one (#12)")
    pre = git(wt, "rev-parse", "HEAD")
    git(wt, "checkout", "-q", "main")
    onto = commit_all(wt, "a sibling", **{"shared.txt": "a sibling's edit\n"})
    origin_head_at(wt)
    git(wt, "checkout", "-q", "tdd/12-x")
    for name, text in {
            "preflight": "worktree=%s\nfast_cmd=make unit\ndefault_branch=main\nrun=resume\n"
                         "conflict=shared.txt\npre_rebase_sha=%s\n" % (wt, pre),
            "run-start": "run=resume\nspec=.tdd/issue-12-spec.md\nverify_plan=skip\n",
            "spec.md": "## Acceptance criteria\n\n- [x] first\n- [ ] second\n",
            "branch-base": base + "\n"}.items():
        (wt / ".tdd" / ("issue-12-" + name)).write_text(text)

    def commit(path, text, subject):
        (wt / path).write_text(text)
        git(wt, "add", path)
        git(wt, "commit", "-q", "-m", subject)

    def resolve_and_repair():
        subprocess.run(["git", "rebase", "-q", onto], cwd=wt, env={**os.environ, **IDENTITY}, capture_output=True,
                       timeout=60)
        (wt / "shared.txt").write_text("a sibling's edit\nthe done step's edit\n")
        git(wt, "add", "shared.txt")
        git(wt, "-c", "core.editor=true", "rebase", "--continue")
        commit("repair.txt", "the rebase's repair\n", "repair the rebase (#12)")
        (wt / ".tdd" / "develop-rebase.out").write_text("REBASE: RESOLVED\n")

    def answer(name, *args, cwd=None, env=None, **kw):
        what = os.path.basename(name)
        if what == "git":
            return real(name, *args, cwd=cwd, env=env, **kw)
        if what == "detach-leaf.sh" and args[1] == "develop-rebase":
            resolve_and_repair()
        if what in ("next-pending-refactor.sh", "stop-requested.sh"):
            return 3, "", ""
        said = {"extract-result.sh": "REBASE: RESOLVED\n", "gh": "https://github.com/o/r/pull/77\n",
                "next-unchecked.sh": STEP + "\n", "ledger-steps.sh": STEP + "\n"}
        return 0, said.get(what, ""), ""

    monkeypatch.setattr(fused, "run_script", answer)
    code, out, err = run_cli(resume_start, ["12"], cwd=str(tmp_path), env=IDENTITY)
    assert code == 0, out + err
    assert (wt / "repair.txt").exists()

    commit("docs.md", "the killed attempt's edit\n", "docs (#12)")

    changed = git(wt, "diff", "--name-only", diff_step.step_base("12", str(wt)) + "..HEAD").splitlines()
    assert "docs.md" in changed


@pytest.mark.process("resume-start in-process over real git: a scratch repository whose branch the develop-rebase "
                     "stand-in rebases and repairs")
def test_6371_a_verified_rebase_repair_before_a_step_that_is_not_diff_checked_leaves_the_ledgers_last_commit(
        tmp_path, monkeypatch, run_cli):
    fused = importlib.import_module("veri.fused")
    resume_start = importlib.import_module("veri.resume_start")
    real = fused.run_script
    next_step = "two code ⟦criterion 2⟧"
    plan = "# Plan for #12\n\n- [x] one ⟦criterion 1⟧\n- [ ] %s\n" % next_step
    wt = new_repo(tmp_path / ".tdd" / "wt" / "12")
    base = commit_all(wt, "base", **{"shared.txt": "base\n"})
    git(wt, "checkout", "-q", "-b", "tdd/12-x")
    (wt / ".tdd").mkdir()
    (wt / LEDGER).write_text(plan)
    (wt / "shared.txt").write_text("the done step's edit\n")
    git(wt, "add", "shared.txt")
    git(wt, "add", "-f", LEDGER)
    git(wt, "commit", "-q", "-m", "one (#12)")
    pre = git(wt, "rev-parse", "HEAD")
    git(wt, "checkout", "-q", "main")
    onto = commit_all(wt, "a sibling", **{"shared.txt": "a sibling's edit\n"})
    origin_head_at(wt)
    git(wt, "checkout", "-q", "tdd/12-x")
    for name, text in {
            "preflight": "worktree=%s\nfast_cmd=make unit\ndefault_branch=main\nrun=resume\n"
                         "conflict=shared.txt\npre_rebase_sha=%s\n" % (wt, pre),
            "run-start": "run=resume\nspec=.tdd/issue-12-spec.md\nverify_plan=skip\n",
            "spec.md": "## Acceptance criteria\n\n- [x] first\n- [ ] second\n",
            "branch-base": base + "\n"}.items():
        (wt / ".tdd" / ("issue-12-" + name)).write_text(text)

    def resolve_and_repair():
        subprocess.run(["git", "rebase", "-q", onto], cwd=wt, env={**os.environ, **IDENTITY}, capture_output=True,
                       timeout=60)
        (wt / "shared.txt").write_text("a sibling's edit\nthe done step's edit\n")
        git(wt, "add", "shared.txt")
        git(wt, "-c", "core.editor=true", "rebase", "--continue")
        (wt / "repair.txt").write_text("the rebase's repair\n")
        git(wt, "add", "repair.txt")
        git(wt, "commit", "-q", "-m", "repair the rebase (#12)")
        (wt / ".tdd" / "develop-rebase.out").write_text("REBASE: RESOLVED\n")

    def answer(name, *args, cwd=None, env=None, **kw):
        what = os.path.basename(name)
        if what == "git":
            return real(name, *args, cwd=cwd, env=env, **kw)
        if what == "detach-leaf.sh" and args[1] == "develop-rebase":
            resolve_and_repair()
        if what in ("next-pending-refactor.sh", "stop-requested.sh"):
            return 3, "", ""
        said = {"extract-result.sh": "REBASE: RESOLVED\n", "gh": "https://github.com/o/r/pull/77\n",
                "next-unchecked.sh": next_step + "\n", "ledger-steps.sh": next_step + "\n"}
        return 0, said.get(what, ""), ""

    monkeypatch.setattr(fused, "run_script", answer)
    code, out, err = run_cli(resume_start, ["12"], cwd=str(tmp_path), env=IDENTITY)

    assert code == 0, out + err
    assert (wt / "repair.txt").exists()
    tick = git(wt, "log", "-1", "--format=%H", "--grep=^one (#12)$")
    assert git(wt, "log", "-1", "--format=%H", "--", LEDGER) == tick
    assert (wt / LEDGER).read_text() == plan
    assert git(wt, "status", "--porcelain", "--", LEDGER) == ""


@pytest.mark.process("resume-start in-process over real git: a scratch repository whose branch the develop-rebase "
                     "stand-in rebases and repairs")
def test_6371_a_verified_rebase_repair_over_a_metrics_commit_leaves_the_diff_checked_steps_diff(
        tmp_path, monkeypatch, run_cli):
    fused = importlib.import_module("veri.fused")
    resume_start = importlib.import_module("veri.resume_start")
    diff_step = importlib.import_module("veri.diff_step")
    real = fused.run_script
    wt = new_repo(tmp_path / ".tdd" / "wt" / "12")
    base = commit_all(wt, "base", **{"shared.txt": "base\n"})
    git(wt, "checkout", "-q", "-b", "tdd/12-x")
    (wt / ".tdd").mkdir()
    (wt / LEDGER).write_text(PLAN)
    (wt / "shared.txt").write_text("the done step's edit\n")
    git(wt, "add", "shared.txt")
    git(wt, "add", "-f", LEDGER)
    git(wt, "commit", "-q", "-m", "one (#12)")
    (wt / ".tdd" / "issue-12-metrics.md").write_text("what the bail cost\n")
    git(wt, "add", "-f", ".tdd/issue-12-metrics.md")
    git(wt, "commit", "-q", "-m", "metrics (#12)")
    pre = git(wt, "rev-parse", "HEAD")
    git(wt, "checkout", "-q", "main")
    onto = commit_all(wt, "a sibling", **{"shared.txt": "a sibling's edit\n"})
    origin_head_at(wt)
    git(wt, "checkout", "-q", "tdd/12-x")
    for name, text in {
            "preflight": "worktree=%s\nfast_cmd=make unit\ndefault_branch=main\nrun=resume\n"
                         "conflict=shared.txt\npre_rebase_sha=%s\n" % (wt, pre),
            "run-start": "run=resume\nspec=.tdd/issue-12-spec.md\nverify_plan=skip\n",
            "spec.md": "## Acceptance criteria\n\n- [x] first\n- [ ] second\n",
            "branch-base": base + "\n"}.items():
        (wt / ".tdd" / ("issue-12-" + name)).write_text(text)

    def resolve_and_repair():
        rebase = subprocess.run(["git", "rebase", "-q", onto], cwd=wt, env={**os.environ, **IDENTITY},
                                capture_output=True, text=True, timeout=60)
        conflicted = git(wt, "diff", "--name-only", "--diff-filter=U")
        assert (rebase.returncode, conflicted) == (1, "shared.txt"), rebase.stderr
        (wt / "shared.txt").write_text("a sibling's edit\nthe done step's edit\n")
        git(wt, "add", "shared.txt")
        git(wt, "-c", "core.editor=true", "rebase", "--continue")
        (wt / "repair.txt").write_text("the rebase's repair\n")
        git(wt, "add", "repair.txt")
        git(wt, "commit", "-q", "-m", "repair the rebase (#12)")
        (wt / ".tdd" / "develop-rebase.out").write_text("REBASE: RESOLVED\n")

    def answer(name, *args, cwd=None, env=None, **kw):
        what = os.path.basename(name)
        if what == "git":
            return real(name, *args, cwd=cwd, env=env, **kw)
        if what == "detach-leaf.sh" and args[1] == "develop-rebase":
            resolve_and_repair()
        if what in ("next-pending-refactor.sh", "stop-requested.sh"):
            return 3, "", ""
        said = {"extract-result.sh": "REBASE: RESOLVED\n", "gh": "https://github.com/o/r/pull/77\n",
                "next-unchecked.sh": STEP + "\n", "ledger-steps.sh": STEP + "\n"}
        return 0, said.get(what, ""), ""

    monkeypatch.setattr(fused, "run_script", answer)
    code, out, err = run_cli(resume_start, ["12"], cwd=str(tmp_path), env=IDENTITY)

    assert code == 0, out + err
    assert (wt / "repair.txt").exists()
    changed = git(wt, "diff", "--name-only", diff_step.step_base("12", str(wt)) + "..HEAD").splitlines()
    assert "repair.txt" not in changed
    assert [line for line in (wt / LEDGER).read_text().splitlines() if line.startswith("- [")] == [
        line for line in PLAN.splitlines() if line.startswith("- [")]
    assert git(wt, "status", "--porcelain", "--", LEDGER) == ""


@pytest.mark.process("resume-start in-process over real git: a scratch repository whose branch the develop-rebase "
                     "stand-in rebases and repairs")
def test_6371_a_verified_rebase_repair_over_a_killed_attempts_commit_leaves_only_the_attempt_in_the_diff(
        tmp_path, monkeypatch, run_cli):
    fused = importlib.import_module("veri.fused")
    resume_start = importlib.import_module("veri.resume_start")
    diff_step = importlib.import_module("veri.diff_step")
    real = fused.run_script
    wt = new_repo(tmp_path / ".tdd" / "wt" / "12")
    base = commit_all(wt, "base", **{"shared.txt": "base\n", "other.txt": "as the tick held it\n"})
    git(wt, "checkout", "-q", "-b", "tdd/12-x")
    (wt / ".tdd").mkdir()
    (wt / LEDGER).write_text(PLAN)
    (wt / "shared.txt").write_text("the done step's edit\n")
    git(wt, "add", "shared.txt")
    git(wt, "add", "-f", LEDGER)
    git(wt, "commit", "-q", "-m", "one (#12)")
    (wt / "docs.md").write_text("the killed attempt's new file\n")
    (wt / "other.txt").write_text("the killed attempt's edit\n")
    git(wt, "add", "docs.md", "other.txt")
    git(wt, "commit", "-q", "-m", "docs (#12)")
    pre = git(wt, "rev-parse", "HEAD")
    git(wt, "checkout", "-q", "main")
    onto = commit_all(wt, "a sibling", **{"shared.txt": "a sibling's edit\n"})
    origin_head_at(wt)
    git(wt, "checkout", "-q", "tdd/12-x")
    for name, text in {
            "preflight": "worktree=%s\nfast_cmd=make unit\ndefault_branch=main\nrun=resume\n"
                         "conflict=shared.txt\npre_rebase_sha=%s\n" % (wt, pre),
            "run-start": "run=resume\nspec=.tdd/issue-12-spec.md\nverify_plan=skip\n",
            "spec.md": "## Acceptance criteria\n\n- [x] first\n- [ ] second\n",
            "branch-base": base + "\n"}.items():
        (wt / ".tdd" / ("issue-12-" + name)).write_text(text)
    verified = []

    def resolve_and_repair():
        rebase = subprocess.run(["git", "rebase", "-q", onto], cwd=wt, env={**os.environ, **IDENTITY},
                                capture_output=True, text=True, timeout=60)
        conflicted = git(wt, "diff", "--name-only", "--diff-filter=U")
        assert (rebase.returncode, conflicted) == (1, "shared.txt"), rebase.stderr
        (wt / "shared.txt").write_text("a sibling's edit\nthe done step's edit\n")
        git(wt, "add", "shared.txt")
        git(wt, "-c", "core.editor=true", "rebase", "--continue")
        (wt / "repair.txt").write_text("the rebase's repair\n")
        git(wt, "add", "repair.txt")
        git(wt, "commit", "-q", "-m", "repair the rebase (#12)")
        verified.append(git(wt, "rev-parse", "HEAD"))
        (wt / ".tdd" / "develop-rebase.out").write_text("REBASE: RESOLVED\n")

    def answer(name, *args, cwd=None, env=None, **kw):
        what = os.path.basename(name)
        if what == "git":
            return real(name, *args, cwd=cwd, env=env, **kw)
        if what == "detach-leaf.sh" and args[1] == "develop-rebase":
            resolve_and_repair()
        if what in ("next-pending-refactor.sh", "stop-requested.sh"):
            return 3, "", ""
        said = {"extract-result.sh": "REBASE: RESOLVED\n", "gh": "https://github.com/o/r/pull/77\n",
                "next-unchecked.sh": STEP + "\n", "ledger-steps.sh": STEP + "\n"}
        return 0, said.get(what, ""), ""

    monkeypatch.setattr(fused, "run_script", answer)
    code, out, err = run_cli(resume_start, ["12"], cwd=str(tmp_path), env=IDENTITY)

    assert code == 0, out + err
    assert (wt / "repair.txt").exists()
    step_base = diff_step.step_base("12", str(wt))
    assert git(wt, "diff", "--name-only", step_base + "..HEAD").splitlines() == ["docs.md", "other.txt"]
    assert git(wt, "ls-tree", "--name-only", step_base, "--", "docs.md") == ""
    assert git(wt, "show", step_base + ":other.txt") == git(wt, "show", base + ":other.txt")
    assert verified[0] in git(wt, "rev-list", "HEAD").splitlines()
    assert git(wt, "diff", "--name-only", verified[0], "HEAD").splitlines() == [LEDGER]
    assert git(wt, "status", "--porcelain", "--untracked-files=no") == ""


@pytest.mark.process("resume-start in-process over real git: a scratch repository whose branch the develop-rebase "
                     "stand-in rebases and repairs")
def test_6371_a_verified_rebase_repair_over_a_killed_attempts_rename_leaves_both_paths_in_the_diff(
        tmp_path, monkeypatch, run_cli):
    fused = importlib.import_module("veri.fused")
    resume_start = importlib.import_module("veri.resume_start")
    diff_step = importlib.import_module("veri.diff_step")
    real = fused.run_script
    wt = new_repo(tmp_path / ".tdd" / "wt" / "12")
    base = commit_all(wt, "base", **{"shared.txt": "base\n", "old.md": "a page the attempt renames\n"})
    git(wt, "checkout", "-q", "-b", "tdd/12-x")
    (wt / ".tdd").mkdir()
    (wt / LEDGER).write_text(PLAN)
    (wt / "shared.txt").write_text("the done step's edit\n")
    git(wt, "add", "shared.txt")
    git(wt, "add", "-f", LEDGER)
    git(wt, "commit", "-q", "-m", "one (#12)")
    git(wt, "mv", "old.md", "new.md")
    git(wt, "commit", "-q", "-m", "docs (#12)")
    pre = git(wt, "rev-parse", "HEAD")
    git(wt, "checkout", "-q", "main")
    onto = commit_all(wt, "a sibling", **{"shared.txt": "a sibling's edit\n"})
    origin_head_at(wt)
    git(wt, "checkout", "-q", "tdd/12-x")
    for name, text in {
            "preflight": "worktree=%s\nfast_cmd=make unit\ndefault_branch=main\nrun=resume\n"
                         "conflict=shared.txt\npre_rebase_sha=%s\n" % (wt, pre),
            "run-start": "run=resume\nspec=.tdd/issue-12-spec.md\nverify_plan=skip\n",
            "spec.md": "## Acceptance criteria\n\n- [x] first\n- [ ] second\n",
            "branch-base": base + "\n"}.items():
        (wt / ".tdd" / ("issue-12-" + name)).write_text(text)
    verified = []

    def resolve_and_repair():
        rebase = subprocess.run(["git", "rebase", "-q", onto], cwd=wt, env={**os.environ, **IDENTITY},
                                capture_output=True, text=True, timeout=60)
        conflicted = git(wt, "diff", "--name-only", "--diff-filter=U")
        assert (rebase.returncode, conflicted) == (1, "shared.txt"), rebase.stderr
        (wt / "shared.txt").write_text("a sibling's edit\nthe done step's edit\n")
        git(wt, "add", "shared.txt")
        git(wt, "-c", "core.editor=true", "rebase", "--continue")
        (wt / "repair.txt").write_text("the rebase's repair\n")
        git(wt, "add", "repair.txt")
        git(wt, "commit", "-q", "-m", "repair the rebase (#12)")
        verified.append(git(wt, "rev-parse", "HEAD"))
        (wt / ".tdd" / "develop-rebase.out").write_text("REBASE: RESOLVED\n")

    def answer(name, *args, cwd=None, env=None, **kw):
        what = os.path.basename(name)
        if what == "git":
            return real(name, *args, cwd=cwd, env=env, **kw)
        if what == "detach-leaf.sh" and args[1] == "develop-rebase":
            resolve_and_repair()
        if what in ("next-pending-refactor.sh", "stop-requested.sh"):
            return 3, "", ""
        said = {"extract-result.sh": "REBASE: RESOLVED\n", "gh": "https://github.com/o/r/pull/77\n",
                "next-unchecked.sh": STEP + "\n", "ledger-steps.sh": STEP + "\n"}
        return 0, said.get(what, ""), ""

    monkeypatch.setattr(fused, "run_script", answer)
    code, out, err = run_cli(resume_start, ["12"], cwd=str(tmp_path), env=IDENTITY)

    assert code == 0, out + err
    assert (wt / "repair.txt").exists()
    changed = git(wt, "diff", "--name-only", "--no-renames", diff_step.step_base("12", str(wt)) + "..HEAD")
    assert changed.splitlines() == ["new.md", "old.md"]
    assert git(wt, "diff", "--name-only", "--no-renames", verified[0], "HEAD").splitlines() == [LEDGER]
    assert git(wt, "status", "--porcelain", "--untracked-files=no") == ""


@pytest.mark.process("resume-start in-process over real git: a scratch repository whose branch the develop-rebase "
                     "stand-in rebases and repairs")
def test_6371_a_verified_rebase_repair_over_a_killed_attempts_non_ascii_path_leaves_only_the_attempt_in_the_diff(
        tmp_path, monkeypatch, run_cli):
    fused = importlib.import_module("veri.fused")
    resume_start = importlib.import_module("veri.resume_start")
    diff_step = importlib.import_module("veri.diff_step")
    real = fused.run_script
    wt = new_repo(tmp_path / ".tdd" / "wt" / "12")
    git(wt, "config", "core.quotepath", "true")
    base = commit_all(wt, "base", **{"shared.txt": "base\n"})
    git(wt, "checkout", "-q", "-b", "tdd/12-x")
    (wt / ".tdd").mkdir()
    (wt / LEDGER).write_text(PLAN)
    (wt / "shared.txt").write_text("the done step's edit\n")
    git(wt, "add", "shared.txt")
    git(wt, "add", "-f", LEDGER)
    git(wt, "commit", "-q", "-m", "one (#12)")
    (wt / "é.md").write_text("the killed attempt's new file\n")
    git(wt, "add", "é.md")
    git(wt, "commit", "-q", "-m", "docs (#12)")
    pre = git(wt, "rev-parse", "HEAD")
    git(wt, "checkout", "-q", "main")
    onto = commit_all(wt, "a sibling", **{"shared.txt": "a sibling's edit\n"})
    origin_head_at(wt)
    git(wt, "checkout", "-q", "tdd/12-x")
    for name, text in {
            "preflight": "worktree=%s\nfast_cmd=make unit\ndefault_branch=main\nrun=resume\n"
                         "conflict=shared.txt\npre_rebase_sha=%s\n" % (wt, pre),
            "run-start": "run=resume\nspec=.tdd/issue-12-spec.md\nverify_plan=skip\n",
            "spec.md": "## Acceptance criteria\n\n- [x] first\n- [ ] second\n",
            "branch-base": base + "\n"}.items():
        (wt / ".tdd" / ("issue-12-" + name)).write_text(text)

    def resolve_and_repair():
        rebase = subprocess.run(["git", "rebase", "-q", onto], cwd=wt, env={**os.environ, **IDENTITY},
                                capture_output=True, text=True, timeout=60)
        conflicted = git(wt, "diff", "--name-only", "--diff-filter=U")
        assert (rebase.returncode, conflicted) == (1, "shared.txt"), rebase.stderr
        (wt / "shared.txt").write_text("a sibling's edit\nthe done step's edit\n")
        git(wt, "add", "shared.txt")
        git(wt, "-c", "core.editor=true", "rebase", "--continue")
        (wt / "repair.txt").write_text("the rebase's repair\n")
        git(wt, "add", "repair.txt")
        git(wt, "commit", "-q", "-m", "repair the rebase (#12)")
        (wt / ".tdd" / "develop-rebase.out").write_text("REBASE: RESOLVED\n")

    def answer(name, *args, cwd=None, env=None, **kw):
        what = os.path.basename(name)
        if what == "git":
            return real(name, *args, cwd=cwd, env=env, **kw)
        if what == "detach-leaf.sh" and args[1] == "develop-rebase":
            resolve_and_repair()
        if what in ("next-pending-refactor.sh", "stop-requested.sh"):
            return 3, "", ""
        said = {"extract-result.sh": "REBASE: RESOLVED\n", "gh": "https://github.com/o/r/pull/77\n",
                "next-unchecked.sh": STEP + "\n", "ledger-steps.sh": STEP + "\n"}
        return 0, said.get(what, ""), ""

    monkeypatch.setattr(fused, "run_script", answer)
    code, out, err = run_cli(resume_start, ["12"], cwd=str(tmp_path), env=IDENTITY)

    assert code == 0, out + err
    changed = git(wt, "diff", "--name-only", "-z", diff_step.step_base("12", str(wt)) + "..HEAD")
    assert changed.split("\0") == ["é.md", ""]


@pytest.mark.process("resume-start in-process over real git: a scratch repository whose branch the develop-rebase "
                     "stand-in rebases")
def test_6476_a_revise_rebase_leaf_that_leaves_no_tracked_file_modified_is_verified_again_with_no_commit(
        tmp_path, monkeypatch, run_cli):
    fused = importlib.import_module("veri.fused")
    resume_start = importlib.import_module("veri.resume_start")
    real = fused.run_script
    wt = new_repo(tmp_path / ".tdd" / "wt" / "12")
    base = commit_all(wt, "base", **{"shared.txt": "base\n"})
    git(wt, "checkout", "-q", "-b", "tdd/12-x")
    (wt / ".tdd").mkdir()
    (wt / LEDGER).write_text(PLAN)
    (wt / "shared.txt").write_text("the done step's edit\n")
    git(wt, "add", "shared.txt")
    git(wt, "add", "-f", LEDGER)
    git(wt, "commit", "-q", "-m", "one (#12)")
    pre = git(wt, "rev-parse", "HEAD")
    git(wt, "checkout", "-q", "main")
    onto = commit_all(wt, "a sibling", **{"shared.txt": "a sibling's edit\n"})
    origin_head_at(wt)
    git(wt, "checkout", "-q", "tdd/12-x")
    for name, text in {
            "preflight": "worktree=%s\nfast_cmd=make unit\ndefault_branch=main\nrun=resume\n"
                         "conflict=shared.txt\npre_rebase_sha=%s\n" % (wt, pre),
            "run-start": "run=resume\nspec=.tdd/issue-12-spec.md\nverify_plan=skip\n",
            "spec.md": "## Acceptance criteria\n\n- [x] first\n- [ ] second\n",
            "branch-base": base + "\n"}.items():
        (wt / ".tdd" / ("issue-12-" + name)).write_text(text)
    launched, verdicts = [], [1, 0]

    def resolve():
        subprocess.run(["git", "rebase", "-q", onto], cwd=wt, env={**os.environ, **IDENTITY}, capture_output=True,
                       timeout=60)
        (wt / "shared.txt").write_text("a sibling's edit\nthe done step's edit\n")
        git(wt, "add", "shared.txt")
        git(wt, "-c", "core.editor=true", "rebase", "--continue")
        (wt / ".tdd" / "develop-rebase.out").write_text("REBASE: RESOLVED\n")

    def answer(name, *args, cwd=None, env=None, **kw):
        what = os.path.basename(name)
        if what == "git":
            return real(name, *args, cwd=cwd, env=env, **kw)
        if what == "detach-leaf.sh":
            launched.append((args[1], git(wt, "rev-parse", "HEAD")))
            if args[1] == "develop-rebase":
                resolve()
            if args[1] == "revise-rebase":
                (wt / "scratch.txt").write_text("an untracked file the leaf left\n")
        if what == "wait-leaf.sh" and args[0] == "verdict-rebase":
            return verdicts.pop(0), "", ""
        if what in ("next-pending-refactor.sh", "stop-requested.sh"):
            return 3, "", ""
        said = {"extract-result.sh": "REBASE: RESOLVED\n", "gh": "https://github.com/o/r/pull/77\n",
                "next-unchecked.sh": STEP + "\n", "ledger-steps.sh": STEP + "\n"}
        return 0, said.get(what, ""), ""

    monkeypatch.setattr(fused, "run_script", answer)
    code, out, err = run_cli(resume_start, ["12"], cwd=str(tmp_path), env=IDENTITY)

    assert code == 0, out + err
    assert [leaf for leaf, _ in launched] == ["develop-rebase", "verdict-rebase", "revise-rebase", "verdict-rebase"]
    assert launched[3][1] == launched[1][1]


@pytest.mark.process("resume-start in-process over real git: a scratch repository whose branch the develop-rebase "
                     "stand-in rebases")
def test_6476_a_revise_rebase_leaf_that_leaves_a_tracked_file_modified_has_it_committed_before_the_next_verify(
        tmp_path, monkeypatch, run_cli):
    fused = importlib.import_module("veri.fused")
    resume_start = importlib.import_module("veri.resume_start")
    real = fused.run_script
    wt = new_repo(tmp_path / ".tdd" / "wt" / "12")
    base = commit_all(wt, "base", **{"shared.txt": "base\n"})
    git(wt, "checkout", "-q", "-b", "tdd/12-x")
    (wt / ".tdd").mkdir()
    (wt / LEDGER).write_text(PLAN)
    (wt / "shared.txt").write_text("the done step's edit\n")
    git(wt, "add", "shared.txt")
    git(wt, "add", "-f", LEDGER)
    git(wt, "commit", "-q", "-m", "one (#12)")
    pre = git(wt, "rev-parse", "HEAD")
    git(wt, "checkout", "-q", "main")
    onto = commit_all(wt, "a sibling", **{"shared.txt": "a sibling's edit\n"})
    origin_head_at(wt)
    git(wt, "checkout", "-q", "tdd/12-x")
    for name, text in {
            "preflight": "worktree=%s\nfast_cmd=make unit\ndefault_branch=main\nrun=resume\n"
                         "conflict=shared.txt\npre_rebase_sha=%s\n" % (wt, pre),
            "run-start": "run=resume\nspec=.tdd/issue-12-spec.md\nverify_plan=skip\n",
            "spec.md": "## Acceptance criteria\n\n- [x] first\n- [ ] second\n",
            "branch-base": base + "\n"}.items():
        (wt / ".tdd" / ("issue-12-" + name)).write_text(text)
    launched, verdicts, judged, at_reverify = [], [1, 0], [], []

    def resolve():
        stopped = subprocess.run(["git", "rebase", "-q", onto], cwd=wt, env={**os.environ, **IDENTITY},
                                 capture_output=True, text=True, timeout=60)
        assert stopped.returncode == 1, stopped.stderr + stopped.stdout
        (wt / "shared.txt").write_text("a sibling's edit\nthe done step's edit\n")
        git(wt, "add", "shared.txt")
        git(wt, "-c", "core.editor=true", "rebase", "--continue")
        (wt / ".tdd" / "develop-rebase.out").write_text("REBASE: RESOLVED\n")

    def answer(name, *args, cwd=None, env=None, **kw):
        what = os.path.basename(name)
        if what == "git":
            return real(name, *args, cwd=cwd, env=env, **kw)
        if what == "detach-leaf.sh":
            launched.append(args[1])
            if args[1] == "verdict-rebase":
                judged.append(git(wt, "rev-parse", "HEAD"))
            if args[1] == "develop-rebase":
                resolve()
            if args[1] == "revise-rebase":
                (wt / "shared.txt").write_text("the leaf's repair\n")
                (wt / "scratch.txt").write_text("an untracked file the leaf left\n")
            if args[1] == "verdict-rebase" and "revise-rebase" in launched:
                at_reverify.append((
                    git(wt, "diff", "--name-only", judged[0], "HEAD").splitlines(),
                    git(wt, "log", "-1", "--format=%s").endswith("(#12)"),
                    git(wt, "status", "--porcelain", "--untracked-files=no"),
                    git(wt, "ls-files", "--others", "--", "scratch.txt")))
        if what == "wait-leaf.sh" and args[0] == "verdict-rebase":
            return verdicts.pop(0), "", ""
        if what in ("next-pending-refactor.sh", "stop-requested.sh"):
            return 3, "", ""
        said = {"extract-result.sh": "REBASE: RESOLVED\n", "gh": "https://github.com/o/r/pull/77\n",
                "next-unchecked.sh": STEP + "\n", "ledger-steps.sh": STEP + "\n"}
        return 0, said.get(what, ""), ""

    monkeypatch.setattr(fused, "run_script", answer)
    code, out, err = run_cli(resume_start, ["12"], cwd=str(tmp_path), env=IDENTITY)

    assert code == 0, out + err
    assert launched == ["develop-rebase", "verdict-rebase", "revise-rebase", "verdict-rebase"]
    assert at_reverify == [(["shared.txt"], True, "", "scratch.txt")]


@pytest.mark.process("resume-start in-process over real git: a scratch repository whose branch the develop-rebase "
                     "stand-in rebases, and whose signing program refuses the repair's commit")
def test_6476_a_rebase_repair_whose_commit_fails_is_not_verified_and_exits_2_naming_the_git_call_on_stderr(
        tmp_path, monkeypatch, run_cli):
    fused = importlib.import_module("veri.fused")
    resume_start = importlib.import_module("veri.resume_start")
    real = fused.run_script
    wt = new_repo(tmp_path / ".tdd" / "wt" / "12")
    base = commit_all(wt, "base", **{"shared.txt": "base\n"})
    git(wt, "checkout", "-q", "-b", "tdd/12-x")
    (wt / ".tdd").mkdir()
    (wt / LEDGER).write_text(PLAN)
    (wt / "shared.txt").write_text("the done step's edit\n")
    git(wt, "add", "shared.txt")
    git(wt, "add", "-f", LEDGER)
    git(wt, "commit", "-q", "-m", "one (#12)")
    pre = git(wt, "rev-parse", "HEAD")
    git(wt, "checkout", "-q", "main")
    onto = commit_all(wt, "a sibling", **{"shared.txt": "a sibling's edit\n"})
    origin_head_at(wt)
    git(wt, "checkout", "-q", "tdd/12-x")
    for name, text in {
            "preflight": "worktree=%s\nfast_cmd=make unit\ndefault_branch=main\nrun=resume\n"
                         "conflict=shared.txt\npre_rebase_sha=%s\n" % (wt, pre),
            "run-start": "run=resume\nspec=.tdd/issue-12-spec.md\nverify_plan=skip\n",
            "spec.md": "## Acceptance criteria\n\n- [x] first\n- [ ] second\n",
            "branch-base": base + "\n"}.items():
        (wt / ".tdd" / ("issue-12-" + name)).write_text(text)
    launched, verdicts = [], [1, 0]

    def resolve():
        stopped = subprocess.run(["git", "rebase", "-q", onto], cwd=wt, env={**os.environ, **IDENTITY},
                                 capture_output=True, text=True, timeout=60)
        assert stopped.returncode == 1, stopped.stderr + stopped.stdout
        (wt / "shared.txt").write_text("a sibling's edit\nthe done step's edit\n")
        git(wt, "add", "shared.txt")
        git(wt, "-c", "core.editor=true", "rebase", "--continue")
        (wt / ".tdd" / "develop-rebase.out").write_text("REBASE: RESOLVED\n")

    def answer(name, *args, cwd=None, env=None, **kw):
        what = os.path.basename(name)
        if what == "git":
            return real(name, *args, cwd=cwd, env=env, **kw)
        if what == "detach-leaf.sh":
            launched.append(args[1])
            if args[1] == "develop-rebase":
                resolve()
            if args[1] == "revise-rebase":
                (wt / "shared.txt").write_text("the leaf's repair\n")
                git(wt, "config", "commit.gpgSign", "true")
                git(wt, "config", "gpg.format", "openpgp")
                git(wt, "config", "gpg.program", "false")
        if what == "wait-leaf.sh" and args[0] == "verdict-rebase":
            return verdicts.pop(0), "", ""
        if what in ("next-pending-refactor.sh", "stop-requested.sh"):
            return 3, "", ""
        said = {"extract-result.sh": "REBASE: RESOLVED\n", "gh": "https://github.com/o/r/pull/77\n",
                "next-unchecked.sh": STEP + "\n", "ledger-steps.sh": STEP + "\n"}
        return 0, said.get(what, ""), ""

    monkeypatch.setattr(fused, "run_script", answer)
    code, out, err = run_cli(resume_start, ["12"], cwd=str(tmp_path), env=IDENTITY)

    assert code == 2, out + err
    assert launched == ["develop-rebase", "verdict-rebase", "revise-rebase"]
    assert "git commit" in err


@pytest.mark.process("resume-start in-process over real git: a scratch repository whose ledger a REJECT of a "
                     "test change grows")
def test_6484_the_step_a_reject_adds_is_committed_with_its_added_record_alone_as_a_plan_commit(
        tmp_path, monkeypatch, run_cli):
    fused = importlib.import_module("veri.fused")
    preflight_support = importlib.import_module("veri.preflight_support")
    resume_start = importlib.import_module("veri.resume_start")
    record_path = importlib.import_module("frozen_record").record_path
    real = fused.run_script
    added = ".tdd/issue-12-added.md"
    wt = new_repo(tmp_path / ".tdd" / "wt" / "12")
    base = commit_all(wt, "base", **{"shared.txt": "base\n"})
    origin_head_at(wt)
    git(wt, "checkout", "-q", "-b", "tdd/12-x")
    (wt / ".tdd").mkdir()
    (wt / LEDGER).write_text(PLAN)
    git(wt, "add", "-f", LEDGER)
    git(wt, "commit", "-q", "-m", "one (#12)")
    pre = git(wt, "rev-parse", "HEAD")
    for name, text in {
            "preflight": "worktree=%s\nfast_cmd=make unit\ndefault_branch=main\nrun=resume\n"
                         "conflict=shared.txt\npre_rebase_sha=%s\n" % (wt, pre),
            "run-start": "run=resume\nspec=.tdd/issue-12-spec.md\nverify_plan=skip\n",
            "spec.md": "## Acceptance criteria\n\n- [x] first\n- [ ] second\n",
            "branch-base": base + "\n"}.items():
        (wt / ".tdd" / ("issue-12-" + name)).write_text(text)
    (wt / record_path("one ⟦criterion 1⟧")).write_text("body: tests/t.py\ttest_a\t0\n")
    (wt / ".tdd" / "verify-test-change.reason").write_text("REJECT: tests/t.py::test_a lost its check")
    (wt / "staged.txt").write_text("staged by someone else\n")
    git(wt, "add", "staged.txt")

    def answer(name, *args, cwd=None, env=None, **kw):
        what = os.path.basename(name)
        if what == "git":
            return real(name, *args, cwd=cwd, env=env, **kw)
        if what == "add-ledger-step.sh":
            path, _, anchor, text = args
            line = "- [ ] %s ⟦criterion 2⟧\n" % text
            (wt / path).write_text((wt / path).read_text().replace("- [ ] " + anchor, line + "- [ ] " + anchor))
            (wt / added).write_text(line)
        if what == "tests-frozen.sh":
            return 1, "test_a (one ⟦criterion 1⟧)\n", ""
        if what == "wait-leaf.sh" and args[0] == "verdict-test-change":
            return 1, "", ""
        if what in ("next-pending-refactor.sh", "stop-requested.sh"):
            return 3, "", ""
        said = {"extract-result.sh": "REBASE: RESOLVED\n", "gh": "https://github.com/o/r/pull/77\n",
                "next-unchecked.sh": STEP + "\n", "ledger-steps.sh": STEP + "\n"}
        return 0, said.get(what, ""), ""

    (wt / ".tdd" / "develop-rebase.out").write_text("REBASE: RESOLVED\n")
    monkeypatch.setattr(fused, "run_script", answer)
    monkeypatch.setattr(preflight_support, "run_script", answer)
    code, out, err = run_cli(resume_start, ["12"], cwd=str(tmp_path), env=IDENTITY)

    assert code == 0, out + err
    assert "⟦puts-back: tests/t.py::test_a⟧" in (wt / LEDGER).read_text()
    assert (git(wt, "log", "-1", "--format=%s").startswith("plan: "),
            sorted(git(wt, "show", "--name-only", "--format=", "HEAD").split())) == (True, [added, LEDGER])
    assert git(wt, "status", "--porcelain", "--", LEDGER, added) == ""


@pytest.mark.process("resume-start in-process over real git and the real tests-frozen.sh: a scratch repository whose "
                     "rebase merged the default branch's edit into a locked case")
def test_6484_a_passed_case_a_rebase_merged_the_default_branchs_edit_into_passes_check_earlier(
        tmp_path, monkeypatch, run_cli):
    fused = importlib.import_module("veri.fused")
    preflight_support = importlib.import_module("veri.preflight_support")
    resume_start = importlib.import_module("veri.resume_start")
    tests_frozen = importlib.import_module("veri.tests_frozen")
    real = fused.run_script
    run_env = {**IDENTITY, "VERI_ISSUE": "12"}
    case = "def test_a():\n    a = %d\n    b = 0\n    c = 0\n    d = 0\n    assert f() == %d\n"
    wt = new_repo(tmp_path / ".tdd" / "wt" / "12")
    commit_all(wt, "base", **{"tests__test_t.py": case % (1, 1)})
    git(wt, "checkout", "-q", "-b", "tdd/12-x")
    (wt / ".tdd").mkdir()
    (wt / LEDGER).write_text(PLAN)
    (wt / "tests" / "test_t.py").write_text(case % (5, 1))
    recorded = run_cli(tests_frozen, ["record", "--step", "one ⟦criterion 1⟧", "tests/test_t.py"], cwd=str(wt),
                       env=run_env)
    assert recorded[0] == 0, recorded
    git(wt, "add", "tests/test_t.py")
    git(wt, "add", "-f", LEDGER)
    git(wt, "commit", "-q", "-m", "one (#12)")
    pre = git(wt, "rev-parse", "HEAD")
    git(wt, "checkout", "-q", "main")
    onto = commit_all(wt, "a sibling", **{"tests__test_t.py": case % (1, 3)})
    origin_head_at(wt)
    git(wt, "checkout", "-q", "tdd/12-x")
    subprocess.run(["git", "rebase", "-q", onto], cwd=wt, env={**os.environ, **IDENTITY}, capture_output=True,
                   check=True, timeout=60)
    assert (wt / "tests" / "test_t.py").read_text() == case % (5, 3)
    for name, text in {
            "preflight": "worktree=%s\nfast_cmd=make unit\ndefault_branch=main\nrun=resume\n" % wt,
            "run-start": "run=resume\nspec=.tdd/issue-12-spec.md\nverify_plan=skip\n",
            "spec.md": "## Acceptance criteria\n\n- [x] first\n- [ ] second\n",
            "rebased-from": pre + "\n",
            "branch-base": onto + "\n"}.items():
        (wt / ".tdd" / ("issue-12-" + name)).write_text(text)
    (wt / ".tdd" / "verify-test-change.reason").write_text("PASS: both edits keep the check")
    launched = []

    def answer(name, *args, cwd=None, env=None, **kw):
        what = os.path.basename(name)
        if what in ("git", "tests-frozen.sh"):
            return real(name, *args, cwd=cwd, env=env, **kw)
        if what == "detach-leaf.sh":
            launched.append(args[1])
        if what in ("next-pending-refactor.sh", "stop-requested.sh"):
            return 3, "", ""
        said = {"gh": "https://github.com/o/r/pull/77\n", "next-unchecked.sh": STEP + "\n",
                "ledger-steps.sh": STEP + "\n"}
        return 0, said.get(what, ""), ""

    check = ["check-earlier", LEDGER, "--step", STEP]
    stale = run_cli(tests_frozen, check, cwd=str(wt), env=run_env)[0]
    monkeypatch.setattr(fused, "run_script", answer)
    monkeypatch.setattr(preflight_support, "run_script", answer)
    code, out, err = run_cli(resume_start, ["12"], cwd=str(tmp_path), env=run_env)

    assert (stale, code, launched) == (1, 0, ["verdict-test-change"]), out + err
    checked = run_cli(tests_frozen, check, cwd=str(wt), env=run_env)
    assert checked[0] == 0, checked


@pytest.mark.process("preflight's or resume-start's settlement and then step-tick in-process over real git, the real "
                     "add-ledger-step.sh, tick-ledger.sh and tests-frozen.sh: a scratch repository whose rebase merged "
                     "the default branch's edit into a locked case")
@pytest.mark.parametrize("settled_by", ["preflight", "resume-start"])
def test_6484_a_rejected_case_put_back_and_ticked_passes_check_earlier_for_the_next_step(
        settled_by, tmp_path, monkeypatch, run_cli):
    fused = importlib.import_module("veri.fused")
    preflight = importlib.import_module("veri.preflight")
    preflight_support = importlib.import_module("veri.preflight_support")
    resume_start = importlib.import_module("veri.resume_start")
    step_tick = importlib.import_module("veri.step_tick")
    tests_frozen = importlib.import_module("veri.tests_frozen")
    real = fused.run_script
    run_env = {**IDENTITY, "VERI_ISSUE": "12"}
    case = "def test_a():\n    a = %d\n    b = 0\n    c = 0\n    d = 0\n    assert %s\n"
    wt = new_repo(tmp_path / ".tdd" / "wt" / "12")
    commit_all(wt, "base", **{"tests__test_t.py": case % (1, "f() == 1")})
    git(wt, "checkout", "-q", "-b", "tdd/12-x")
    importlib.import_module("veri.ensure_run_state_ignored").append_rule(str(wt / ".git" / "info" / "exclude"))
    (wt / ".tdd").mkdir()
    (wt / LEDGER).write_text(PLAN)
    (wt / "tests" / "test_t.py").write_text(case % (5, "f() == 1"))
    recorded = run_cli(tests_frozen, ["record", "--step", "one ⟦criterion 1⟧", "tests/test_t.py"], cwd=str(wt),
                       env=run_env)
    assert recorded[0] == 0, recorded
    git(wt, "add", "tests/test_t.py")
    git(wt, "add", "-f", LEDGER)
    git(wt, "commit", "-q", "-m", "one (#12)")
    pre = git(wt, "rev-parse", "HEAD")
    git(wt, "checkout", "-q", "main")
    onto = commit_all(wt, "a sibling", **{"tests__test_t.py": case % (1, "g() == 2")})
    origin_head_at(wt)
    git(wt, "checkout", "-q", "tdd/12-x")
    subprocess.run(["git", "rebase", "-q", onto], cwd=wt, env={**os.environ, **IDENTITY}, capture_output=True,
                   check=True, timeout=60)
    assert (wt / "tests" / "test_t.py").read_text() == case % (5, "g() == 2")
    for name, text in {
            "preflight": "worktree=%s\nfast_cmd=make unit\ndefault_branch=main\nrun=resume\n" % wt,
            "run-start": "run=resume\nspec=.tdd/issue-12-spec.md\nverify_plan=skip\n",
            "spec.md": "## Acceptance criteria\n\n- [x] first\n- [ ] second\n",
            "rebased-from": pre + "\n",
            "branch-base": onto + "\n"}.items():
        (wt / ".tdd" / ("issue-12-" + name)).write_text(text)
    (tmp_path / ".tdd" / "issue-12-branch-base").write_text(onto + "\n")
    (wt / ".tdd" / "verify-test-change.reason").write_text("REJECT: tests/test_t.py::test_a lost its check of f()")
    launched = []

    def answer(name, *args, cwd=None, env=None, **kw):
        what = os.path.basename(name)
        if what in ("git", "tests-frozen.sh", "add-ledger-step.sh", "tick-ledger.sh"):
            return real(name, *args, cwd=cwd, env=env, **kw)
        if what == "detach-leaf.sh":
            launched.append(args[1])
        if what == "wait-leaf.sh":
            return 1, "", ""
        if what in ("next-pending-refactor.sh", "stop-requested.sh"):
            return 3, "", ""
        said = {"gh": "https://github.com/o/r/pull/77\n", "next-unchecked.sh": STEP + "\n",
                "ledger-steps.sh": STEP + "\n", "rebase-onto-default.sh": pre + "\n"}
        return 0, said.get(what, ""), ""

    check = ["check-earlier", LEDGER, "--step", STEP]
    monkeypatch.setattr(fused, "run_script", answer)
    monkeypatch.setattr(preflight_support, "run_script", answer)
    if settled_by == "preflight":
        monkeypatch.chdir(wt)
        monkeypatch.setenv("VERI_ISSUE", "12")
        for key, value in IDENTITY.items():
            monkeypatch.setenv(key, value)
        preflight.handed_back("12", str(wt), LEDGER)
        monkeypatch.chdir(tmp_path)
    else:
        code, out, err = run_cli(resume_start, ["12"], cwd=str(tmp_path), env=run_env)
        assert code == 0, out + err
    assert launched == ["verdict-test-change"]
    assert "⟦puts-back: tests/test_t.py::test_a⟧" in git(wt, "show", "HEAD:" + LEDGER)
    (wt / "tests" / "test_t.py").write_text(case % (5, "g() == 2\n    assert f() == 1"))
    git(wt, "commit", "-q", "-m", "put the check back (#12)", "--", "tests/test_t.py")

    code, out, err = run_cli(step_tick, ["12"], cwd=str(tmp_path), env=run_env)

    assert code == 0, out + err
    assert [line[:5] for line in (wt / LEDGER).read_text().splitlines() if "⟦puts-back: " in line] == ["- [x]"]
    checked = run_cli(tests_frozen, check, cwd=str(wt), env=run_env)
    assert checked[0] == 0, checked


@pytest.mark.process("resume-start then refactor-half in-process over real git: a scratch repository whose branch the "
                     "develop-rebase stand-in rebases, its ledger read by the real next-pending-refactor.sh")
def test_6577_a_rebase_that_needs_no_repair_commit_leaves_the_pending_refactors_range_at_the_green_tick(
        tmp_path, monkeypatch, run_cli):
    fused = importlib.import_module("veri.fused")
    resume_start = importlib.import_module("veri.resume_start")
    refactor_half = importlib.import_module("veri.refactor_half")
    real = fused.run_script
    done_step = "one ⟦criterion 1⟧"
    plan = "# Plan for #12\n\n- [x] %s ⟂ refactor pending\n- [ ] %s\n" % (done_step, STEP)
    wt = new_repo(tmp_path / ".tdd" / "wt" / "12")
    base = commit_all(wt, "base", **{"shared.txt": "base\n", ".gitignore": ".tdd/\n"})
    git(wt, "checkout", "-q", "-b", "tdd/12-x")
    (wt / ".tdd").mkdir()
    (wt / LEDGER).write_text(plan)
    (wt / "shared.txt").write_text("the done step's edit\n")
    git(wt, "add", "shared.txt")
    git(wt, "add", "-f", LEDGER)
    git(wt, "commit", "-q", "-m", "one (#12)")
    pre = git(wt, "rev-parse", "HEAD")
    git(wt, "checkout", "-q", "main")
    onto = commit_all(wt, "a sibling", **{"shared.txt": "a sibling's edit\n"})
    origin_head_at(wt)
    git(wt, "checkout", "-q", "tdd/12-x")
    for name, text in {
            "preflight": "worktree=%s\nfast_cmd=make unit\ndefault_branch=main\nrun=resume\n"
                         "conflict=shared.txt\npre_rebase_sha=%s\n" % (wt, pre),
            "run-start": "run=resume\nspec=.tdd/issue-12-spec.md\nverify_plan=skip\n",
            "spec.md": "## Acceptance criteria\n\n- [x] first\n- [ ] second\n",
            "green-half": "step=%s\ngreen_sha=%s\ntest_path=tests/test_a.py\n" % (done_step, pre),
            "branch-base": base + "\n"}.items():
        (wt / ".tdd" / ("issue-12-" + name)).write_text(text)
    left, launched = [], {}

    def resolve():
        subprocess.run(["git", "rebase", "-q", onto], cwd=wt, env={**os.environ, **IDENTITY}, capture_output=True,
                       timeout=60)
        (wt / "shared.txt").write_text("a sibling's edit\nthe done step's edit\n")
        git(wt, "add", "shared.txt")
        git(wt, "-c", "core.editor=true", "rebase", "--continue")
        (wt / ".tdd" / "develop-rebase.out").write_text("REBASE: RESOLVED\n")
        left.append(git(wt, "rev-parse", "HEAD"))

    def tidy():
        (wt / "tidied.txt").write_text("the refactor's edit\n")
        git(wt, "add", "tidied.txt")
        git(wt, "commit", "-q", "-m", "refactor: tidy (#12)")
        (wt / ".tdd" / "develop-refactor.out").write_text("RESULT: tidy\n")

    def answer(name, *args, cwd=None, env=None, stdin=None, **kw):
        what = os.path.basename(name)
        if what in ("git", "next-pending-refactor.sh"):
            return real(name, *args, cwd=cwd, env=env, stdin=stdin, **kw)
        if what == "detach-leaf.sh":
            launched[args[1]] = args
            if args[1] == "develop-rebase":
                resolve()
            if args[1] == "develop-refactor":
                tidy()
        if what in ("stop-requested.sh", "refactor-triage.sh"):
            return 3, "", ""
        if what == "wait-leaf.sh" and args[0] == "verdict-refactor":
            return 3, "", ""
        if what == "extract-result.sh":
            return 0, stdin, ""
        said = {"gh": "https://github.com/o/r/pull/77\n", "next-unchecked.sh": STEP + "\n",
                "ledger-steps.sh": STEP + "\n", "refactor-budget.sh": "refactor 0/5\n",
                "refactor-touched.sh": "shared.txt\n"}
        return 0, said.get(what, ""), ""

    monkeypatch.setattr(fused, "run_script", answer)
    code, out, err = run_cli(resume_start, ["12"], cwd=str(tmp_path), env=IDENTITY)
    assert (code, out.splitlines()[-1]) == (1, "stopped at 2 next-pending-refactor.sh exit 0"), out + err
    resumed = git(wt, "rev-parse", "HEAD")

    code, out, err = run_cli(refactor_half, ["12"], cwd=str(tmp_path), env=IDENTITY)

    assert (code, out.splitlines()[-1]) == (3, "waiting on verdict-refactor"), out + err
    tick = git(wt, "log", "-1", "--format=%H", "--grep=^one (#12)$")
    assert (tick != pre, resumed) == (True, left[0])
    assert launched["verdict-refactor"][-1] == tick
    assert git(wt, "log", "--format=%s", tick + "..HEAD").splitlines() == ["refactor: tidy (#12)"]


@pytest.mark.process("resume-start then refactor-half in-process over real git: a scratch repository whose branch the "
                     "develop-rebase stand-in rebases and repairs, its ledger read by the real "
                     "next-pending-refactor.sh")
def test_6577_a_verified_rebase_repair_under_a_pending_refactor_that_landed_nothing_moves_before_the_green_commit(
        tmp_path, monkeypatch, run_cli):
    fused = importlib.import_module("veri.fused")
    resume_start = importlib.import_module("veri.resume_start")
    refactor_half = importlib.import_module("veri.refactor_half")
    real = fused.run_script
    done_step = "one ⟦criterion 1⟧"
    plan = "# Plan for #12\n\n- [x] %s ⟂ refactor pending\n- [ ] %s\n" % (done_step, STEP)
    wt = new_repo(tmp_path / ".tdd" / "wt" / "12")
    base = commit_all(wt, "base", **{"shared.txt": "base\n", ".gitignore": ".tdd/\n"})
    git(wt, "checkout", "-q", "-b", "tdd/12-x")
    (wt / ".tdd").mkdir()
    (wt / LEDGER).write_text(plan)
    (wt / "shared.txt").write_text("the done step's edit\n")
    git(wt, "add", "shared.txt")
    git(wt, "add", "-f", LEDGER)
    git(wt, "commit", "-q", "-m", "one (#12)")
    pre = git(wt, "rev-parse", "HEAD")
    git(wt, "checkout", "-q", "main")
    onto = commit_all(wt, "a sibling", **{"shared.txt": "a sibling's edit\n"})
    origin_head_at(wt)
    git(wt, "checkout", "-q", "tdd/12-x")
    for name, text in {
            "preflight": "worktree=%s\nfast_cmd=make unit\ndefault_branch=main\nrun=resume\n"
                         "conflict=shared.txt\npre_rebase_sha=%s\n" % (wt, pre),
            "run-start": "run=resume\nspec=.tdd/issue-12-spec.md\nverify_plan=skip\n",
            "spec.md": "## Acceptance criteria\n\n- [x] first\n- [ ] second\n",
            "green-half": "step=%s\ngreen_sha=%s\ntest_path=tests/test_a.py\n" % (done_step, pre),
            "branch-base": base + "\n"}.items():
        (wt / ".tdd" / ("issue-12-" + name)).write_text(text)
    verified, pushed, launched, marked = [], [], [], []

    def resolve_and_repair():
        rebase = subprocess.run(["git", "rebase", "-q", onto], cwd=wt, env={**os.environ, **IDENTITY},
                                capture_output=True, text=True, timeout=60)
        conflicted = git(wt, "diff", "--name-only", "--diff-filter=U")
        assert (rebase.returncode, conflicted) == (1, "shared.txt"), rebase.stderr
        (wt / "shared.txt").write_text("a sibling's edit\nthe done step's edit\n")
        git(wt, "add", "shared.txt")
        git(wt, "-c", "core.editor=true", "rebase", "--continue")
        (wt / "repair.txt").write_text("the rebase's repair\n")
        git(wt, "add", "repair.txt")
        git(wt, "commit", "-q", "-m", "repair the rebase (#12)")
        (wt / ".tdd" / "develop-rebase.out").write_text("REBASE: RESOLVED\n")
        verified.append(git(wt, "rev-parse", "HEAD^{tree}"))

    def answer(name, *args, cwd=None, env=None, stdin=None, **kw):
        what = os.path.basename(name)
        if what in ("git", "next-pending-refactor.sh"):
            return real(name, *args, cwd=cwd, env=env, stdin=stdin, **kw)
        if what == "detach-leaf.sh":
            launched.append(args[1])
            if args[1] == "develop-rebase":
                resolve_and_repair()
            if args[1] == "develop-refactor":
                (wt / ".tdd" / "develop-refactor.out").write_text("RESULT: nothing left to tidy\n")
        if what == "push-branch.sh":
            pushed.append(git(wt, "rev-parse", "HEAD"))
        if what == "event.sh":
            marked.append(args)
        if what in ("stop-requested.sh", "refactor-triage.sh"):
            return 3, "", ""
        if what == "extract-result.sh":
            return 0, stdin, ""
        said = {"gh": "https://github.com/o/r/pull/77\n", "next-unchecked.sh": STEP + "\n",
                "ledger-steps.sh": STEP + "\n", "refactor-budget.sh": "refactor 0/5\n",
                "refactor-touched.sh": "shared.txt\n"}
        return 0, said.get(what, ""), ""

    monkeypatch.setattr(fused, "run_script", answer)
    code, out, err = run_cli(resume_start, ["12"], cwd=str(tmp_path), env=IDENTITY)
    assert (code, out.splitlines()[-1]) == (1, "stopped at 2 next-pending-refactor.sh exit 0"), out + err
    resumed = git(wt, "rev-parse", "HEAD")

    code, out, err = run_cli(refactor_half, ["12"], cwd=str(tmp_path), env=IDENTITY)

    assert (code, [line for line in out.splitlines() if line.startswith("stopped at")]) == (0, []), out + err
    assert "count=0" in out.splitlines()
    assert "verdict-refactor" not in launched
    assert ("verify-refactor-skipped", "reason=nothing-landed") in marked
    assert git(wt, "log", "--format=%s", onto + "..HEAD").splitlines() == ["one (#12)", "repair the rebase (#12)"]
    assert pushed == [resumed] == [git(wt, "rev-parse", "HEAD")]
    assert git(wt, "log", "-1", "--format=%H", "--", LEDGER) == resumed
    assert git(wt, "show", "HEAD:" + LEDGER) == plan.strip()
    assert git(wt, "rev-parse", "HEAD^{tree}") == verified[0]


@pytest.mark.process("resume-start then refactor-half in-process over real git: a scratch repository whose branch the "
                     "develop-rebase stand-in rebases and repairs, its ledger read by the real "
                     "next-pending-refactor.sh")
def test_6577_a_repair_of_a_line_the_green_commit_wrote_leaves_the_refactors_files_those_of_the_green_tick(
        tmp_path, monkeypatch, run_cli):
    fused = importlib.import_module("veri.fused")
    resume_start = importlib.import_module("veri.resume_start")
    refactor_half = importlib.import_module("veri.refactor_half")
    real = fused.run_script
    done_step = "one ⟦criterion 1⟧"
    plan = "# Plan for #12\n\n- [x] %s ⟂ refactor pending\n- [ ] %s\n" % (done_step, STEP)

    def lines(second, eleventh):
        return "".join("%s\n" % line for line in ["l1", second, *("l%d" % i for i in range(3, 11)), eleventh, "l12"])

    wt = new_repo(tmp_path / ".tdd" / "wt" / "12")
    base = commit_all(wt, "base", **{"shared.txt": lines("l2", "l11"), ".gitignore": ".tdd/\n"})
    git(wt, "checkout", "-q", "-b", "tdd/12-x")
    (wt / ".tdd").mkdir()
    (wt / LEDGER).write_text(plan)
    (wt / "shared.txt").write_text(lines("the done step's line", "l11"))
    git(wt, "add", "shared.txt")
    git(wt, "add", "-f", LEDGER)
    git(wt, "commit", "-q", "-m", "one (#12)")
    pre = git(wt, "rev-parse", "HEAD")
    green_files = git(wt, "diff", "--name-only", pre + "~1", pre).splitlines()
    git(wt, "checkout", "-q", "main")
    onto = commit_all(wt, "a sibling", **{"shared.txt": lines("a sibling's line", "l11")})
    origin_head_at(wt)
    git(wt, "checkout", "-q", "tdd/12-x")
    for name, text in {
            "preflight": "worktree=%s\nfast_cmd=make unit\ndefault_branch=main\nrun=resume\n"
                         "conflict=shared.txt\npre_rebase_sha=%s\n" % (wt, pre),
            "run-start": "run=resume\nspec=.tdd/issue-12-spec.md\nverify_plan=skip\n",
            "spec.md": "## Acceptance criteria\n\n- [x] first\n- [ ] second\n",
            "green-half": "step=%s\ngreen_sha=%s\ntest_path=tests/test_a.py\n" % (done_step, pre),
            "branch-base": base + "\n"}.items():
        (wt / ".tdd" / ("issue-12-" + name)).write_text(text)
    verified, touched_of = [], []

    def resolve_and_repair():
        rebase = subprocess.run(["git", "rebase", "-q", onto], cwd=wt, env={**os.environ, **IDENTITY},
                                capture_output=True, text=True, timeout=60)
        conflicted = git(wt, "diff", "--name-only", "--diff-filter=U")
        assert (rebase.returncode, conflicted) == (1, "shared.txt"), rebase.stderr
        (wt / "shared.txt").write_text(lines("the done step's line", "l11"))
        git(wt, "add", "shared.txt")
        git(wt, "-c", "core.editor=true", "rebase", "--continue")
        (wt / "shared.txt").write_text(lines("the done step's line, repaired", "l11, repaired"))
        (wt / "repair.txt").write_text("the rebase's repair\n")
        git(wt, "add", "shared.txt", "repair.txt")
        git(wt, "commit", "-q", "-m", "repair the rebase (#12)")
        (wt / ".tdd" / "develop-rebase.out").write_text("REBASE: RESOLVED\n")
        verified.append(git(wt, "rev-parse", "HEAD^{tree}"))

    def answer(name, *args, cwd=None, env=None, stdin=None, **kw):
        what = os.path.basename(name)
        if what in ("git", "next-pending-refactor.sh"):
            return real(name, *args, cwd=cwd, env=env, stdin=stdin, **kw)
        if what == "detach-leaf.sh":
            if args[1] == "develop-rebase":
                resolve_and_repair()
            if args[1] == "develop-refactor":
                (wt / ".tdd" / "develop-refactor.out").write_text("RESULT: nothing left to tidy\n")
        if what == "refactor-touched.sh":
            touched_of.append(args[0])
        if what in ("stop-requested.sh", "refactor-triage.sh"):
            return 3, "", ""
        if what == "extract-result.sh":
            return 0, stdin, ""
        said = {"gh": "https://github.com/o/r/pull/77\n", "next-unchecked.sh": STEP + "\n",
                "ledger-steps.sh": STEP + "\n", "refactor-budget.sh": "refactor 0/5\n",
                "refactor-touched.sh": "shared.txt\n"}
        return 0, said.get(what, ""), ""

    monkeypatch.setattr(fused, "run_script", answer)
    code, out, err = run_cli(resume_start, ["12"], cwd=str(tmp_path), env=IDENTITY)
    assert (code, out.splitlines()[-1]) == (1, "stopped at 2 next-pending-refactor.sh exit 0"), out + err

    code, out, err = run_cli(refactor_half, ["12"], cwd=str(tmp_path), env=IDENTITY)

    assert code == 0, out + err
    [tick] = touched_of
    assert git(wt, "diff", "--name-only", tick + "^", tick).splitlines() == green_files
    assert git(wt, "show", tick + "^:shared.txt") == lines("a sibling's line", "l11, repaired").strip()
    assert git(wt, "show", tick + ":shared.txt") == lines("the done step's line, repaired", "l11, repaired").strip()
    assert git(wt, "rev-parse", "HEAD^{tree}") == verified[0]


@pytest.mark.process("resume-start then refactor-half in-process over real git: a scratch repository whose branch the "
                     "develop-rebase stand-in rebases and repairs, its ledger read by the real "
                     "next-pending-refactor.sh")
def test_6577_a_repair_of_only_lines_the_green_commit_wrote_goes_whole_into_the_green_commit(
        tmp_path, monkeypatch, run_cli):
    fused = importlib.import_module("veri.fused")
    resume_start = importlib.import_module("veri.resume_start")
    refactor_half = importlib.import_module("veri.refactor_half")
    real = fused.run_script
    done_step = "one ⟦criterion 1⟧"
    plan = "# Plan for #12\n\n- [x] %s ⟂ refactor pending\n- [ ] %s\n" % (done_step, STEP)
    wt = new_repo(tmp_path / ".tdd" / "wt" / "12")
    base = commit_all(wt, "base", **{"shared.txt": "base\n", ".gitignore": ".tdd/\n"})
    git(wt, "checkout", "-q", "-b", "tdd/12-x")
    (wt / ".tdd").mkdir()
    (wt / LEDGER).write_text(plan)
    (wt / "shared.txt").write_text("the done step's line\n")
    git(wt, "add", "shared.txt")
    git(wt, "add", "-f", LEDGER)
    git(wt, "commit", "-q", "-m", "one (#12)")
    pre = git(wt, "rev-parse", "HEAD")
    git(wt, "checkout", "-q", "main")
    onto = commit_all(wt, "a sibling", **{"shared.txt": "a sibling's line\n"})
    origin_head_at(wt)
    git(wt, "checkout", "-q", "tdd/12-x")
    for name, text in {
            "preflight": "worktree=%s\nfast_cmd=make unit\ndefault_branch=main\nrun=resume\n"
                         "conflict=shared.txt\npre_rebase_sha=%s\n" % (wt, pre),
            "run-start": "run=resume\nspec=.tdd/issue-12-spec.md\nverify_plan=skip\n",
            "spec.md": "## Acceptance criteria\n\n- [x] first\n- [ ] second\n",
            "green-half": "step=%s\ngreen_sha=%s\ntest_path=tests/test_a.py\n" % (done_step, pre),
            "branch-base": base + "\n"}.items():
        (wt / ".tdd" / ("issue-12-" + name)).write_text(text)
    verified, marked = [], []

    def resolve_and_repair():
        rebase = subprocess.run(["git", "rebase", "-q", onto], cwd=wt, env={**os.environ, **IDENTITY},
                                capture_output=True, text=True, timeout=60)
        conflicted = git(wt, "diff", "--name-only", "--diff-filter=U")
        assert (rebase.returncode, conflicted) == (1, "shared.txt"), rebase.stderr
        (wt / "shared.txt").write_text("the done step's line\n")
        git(wt, "add", "shared.txt")
        git(wt, "-c", "core.editor=true", "rebase", "--continue")
        (wt / "shared.txt").write_text("the done step's line, repaired\n")
        git(wt, "add", "shared.txt")
        git(wt, "commit", "-q", "-m", "repair the rebase (#12)")
        (wt / ".tdd" / "develop-rebase.out").write_text("REBASE: RESOLVED\n")
        verified.append(git(wt, "rev-parse", "HEAD^{tree}"))

    def answer(name, *args, cwd=None, env=None, stdin=None, **kw):
        what = os.path.basename(name)
        if what in ("git", "next-pending-refactor.sh"):
            return real(name, *args, cwd=cwd, env=env, stdin=stdin, **kw)
        if what == "detach-leaf.sh":
            if args[1] == "develop-rebase":
                resolve_and_repair()
            if args[1] == "develop-refactor":
                (wt / ".tdd" / "develop-refactor.out").write_text("RESULT: nothing left to tidy\n")
        if what == "event.sh":
            marked.append(args)
        if what in ("stop-requested.sh", "refactor-triage.sh"):
            return 3, "", ""
        if what == "extract-result.sh":
            return 0, stdin, ""
        said = {"gh": "https://github.com/o/r/pull/77\n", "next-unchecked.sh": STEP + "\n",
                "ledger-steps.sh": STEP + "\n", "refactor-budget.sh": "refactor 0/5\n",
                "refactor-touched.sh": "shared.txt\n"}
        return 0, said.get(what, ""), ""

    monkeypatch.setattr(fused, "run_script", answer)
    code, out, err = run_cli(resume_start, ["12"], cwd=str(tmp_path), env=IDENTITY)
    assert (code, out.splitlines()[-1]) == (1, "stopped at 2 next-pending-refactor.sh exit 0"), out + err
    assert [(wt / ".git" / name).exists() for name in ("CHERRY_PICK_HEAD", "sequencer")] == [False, False]
    assert git(wt, "rev-parse", "HEAD^{tree}") == verified[0]
    assert git(wt, "log", "--format=%s", onto + "..HEAD").splitlines() == ["one (#12)"]

    code, out, err = run_cli(refactor_half, ["12"], cwd=str(tmp_path), env=IDENTITY)

    assert code == 0, out + err
    assert ("verify-refactor-skipped", "reason=nothing-landed") in marked


@pytest.mark.process("resume-start then refactor-half in-process over real git: a scratch repository whose branch the "
                     "develop-rebase stand-in rebases and repairs, its ledger read by the real "
                     "next-pending-refactor.sh")
def test_6577_a_repair_of_a_file_the_green_commit_created_goes_into_the_green_commit(
        tmp_path, monkeypatch, run_cli):
    fused = importlib.import_module("veri.fused")
    resume_start = importlib.import_module("veri.resume_start")
    refactor_half = importlib.import_module("veri.refactor_half")
    real = fused.run_script
    done_step = "one ⟦criterion 1⟧"
    plan = "# Plan for #12\n\n- [x] %s ⟂ refactor pending\n- [ ] %s\n" % (done_step, STEP)
    wt = new_repo(tmp_path / ".tdd" / "wt" / "12")
    base = commit_all(wt, "base", **{"shared.txt": "base\n", ".gitignore": ".tdd/\n"})
    git(wt, "checkout", "-q", "-b", "tdd/12-x")
    (wt / ".tdd").mkdir()
    (wt / LEDGER).write_text(plan)
    (wt / "shared.txt").write_text("the done step's line\n")
    (wt / "test_new.py").write_text("the done step's case\n")
    git(wt, "add", "shared.txt", "test_new.py")
    git(wt, "add", "-f", LEDGER)
    git(wt, "commit", "-q", "-m", "one (#12)")
    pre = git(wt, "rev-parse", "HEAD")
    git(wt, "checkout", "-q", "main")
    onto = commit_all(wt, "a sibling", **{"shared.txt": "a sibling's line\n"})
    origin_head_at(wt)
    git(wt, "checkout", "-q", "tdd/12-x")
    for name, text in {
            "preflight": "worktree=%s\nfast_cmd=make unit\ndefault_branch=main\nrun=resume\n"
                         "conflict=shared.txt\npre_rebase_sha=%s\n" % (wt, pre),
            "run-start": "run=resume\nspec=.tdd/issue-12-spec.md\nverify_plan=skip\n",
            "spec.md": "## Acceptance criteria\n\n- [x] first\n- [ ] second\n",
            "green-half": "step=%s\ngreen_sha=%s\ntest_path=tests/test_a.py\n" % (done_step, pre),
            "branch-base": base + "\n"}.items():
        (wt / ".tdd" / ("issue-12-" + name)).write_text(text)
    verified, marked = [], []

    def resolve_and_repair():
        rebase = subprocess.run(["git", "rebase", "-q", onto], cwd=wt, env={**os.environ, **IDENTITY},
                                capture_output=True, text=True, timeout=60)
        conflicted = git(wt, "diff", "--name-only", "--diff-filter=U")
        assert (rebase.returncode, conflicted) == (1, "shared.txt"), rebase.stderr
        (wt / "shared.txt").write_text("the done step's line\n")
        git(wt, "add", "shared.txt")
        git(wt, "-c", "core.editor=true", "rebase", "--continue")
        (wt / "test_new.py").write_text("the done step's case, repaired\n")
        git(wt, "add", "test_new.py")
        git(wt, "commit", "-q", "-m", "repair the rebase (#12)")
        (wt / ".tdd" / "develop-rebase.out").write_text("REBASE: RESOLVED\n")
        verified.append(git(wt, "rev-parse", "HEAD^{tree}"))

    def answer(name, *args, cwd=None, env=None, stdin=None, **kw):
        what = os.path.basename(name)
        if what in ("git", "next-pending-refactor.sh"):
            return real(name, *args, cwd=cwd, env=env, stdin=stdin, **kw)
        if what == "detach-leaf.sh":
            if args[1] == "develop-rebase":
                resolve_and_repair()
            if args[1] == "develop-refactor":
                (wt / ".tdd" / "develop-refactor.out").write_text("RESULT: nothing left to tidy\n")
        if what == "event.sh":
            marked.append(args)
        if what in ("stop-requested.sh", "refactor-triage.sh"):
            return 3, "", ""
        if what == "extract-result.sh":
            return 0, stdin, ""
        said = {"gh": "https://github.com/o/r/pull/77\n", "next-unchecked.sh": STEP + "\n",
                "ledger-steps.sh": STEP + "\n", "refactor-budget.sh": "refactor 0/5\n",
                "refactor-touched.sh": "shared.txt\n"}
        return 0, said.get(what, ""), ""

    monkeypatch.setattr(fused, "run_script", answer)
    code, out, err = run_cli(resume_start, ["12"], cwd=str(tmp_path), env=IDENTITY)
    assert (code, out.splitlines()[-1]) == (1, "stopped at 2 next-pending-refactor.sh exit 0"), out + err
    assert [(wt / ".git" / name).exists() for name in ("CHERRY_PICK_HEAD", "sequencer")] == [False, False]
    assert git(wt, "rev-parse", "HEAD^{tree}") == verified[0]
    assert git(wt, "log", "--format=%s", onto + "..HEAD").splitlines() == ["one (#12)"]

    code, out, err = run_cli(refactor_half, ["12"], cwd=str(tmp_path), env=IDENTITY)

    assert code == 0, out + err
    assert ("verify-refactor-skipped", "reason=nothing-landed") in marked


@pytest.mark.process("resume-start then refactor-half in-process over real git: a scratch repository whose branch the "
                     "develop-rebase stand-in rebases and repairs in two commits, its ledger read by the real "
                     "next-pending-refactor.sh")
def test_6577_a_repair_of_two_commits_to_a_file_the_green_commit_created_goes_into_the_green_commit(
        tmp_path, monkeypatch, run_cli):
    fused = importlib.import_module("veri.fused")
    resume_start = importlib.import_module("veri.resume_start")
    refactor_half = importlib.import_module("veri.refactor_half")
    real = fused.run_script
    done_step = "one ⟦criterion 1⟧"
    plan = "# Plan for #12\n\n- [x] %s ⟂ refactor pending\n- [ ] %s\n" % (done_step, STEP)
    wt = new_repo(tmp_path / ".tdd" / "wt" / "12")
    base = commit_all(wt, "base", **{"shared.txt": "base\n", ".gitignore": ".tdd/\n"})
    git(wt, "checkout", "-q", "-b", "tdd/12-x")
    (wt / ".tdd").mkdir()
    (wt / LEDGER).write_text(plan)
    (wt / "shared.txt").write_text("the done step's line\n")
    (wt / "test_new.py").write_text("the done step's case\n")
    git(wt, "add", "shared.txt", "test_new.py")
    git(wt, "add", "-f", LEDGER)
    git(wt, "commit", "-q", "-m", "one (#12)")
    pre = git(wt, "rev-parse", "HEAD")
    git(wt, "checkout", "-q", "main")
    onto = commit_all(wt, "a sibling", **{"shared.txt": "a sibling's line\n"})
    origin_head_at(wt)
    git(wt, "checkout", "-q", "tdd/12-x")
    for name, text in {
            "preflight": "worktree=%s\nfast_cmd=make unit\ndefault_branch=main\nrun=resume\n"
                         "conflict=shared.txt\npre_rebase_sha=%s\n" % (wt, pre),
            "run-start": "run=resume\nspec=.tdd/issue-12-spec.md\nverify_plan=skip\n",
            "spec.md": "## Acceptance criteria\n\n- [x] first\n- [ ] second\n",
            "green-half": "step=%s\ngreen_sha=%s\ntest_path=tests/test_a.py\n" % (done_step, pre),
            "branch-base": base + "\n"}.items():
        (wt / ".tdd" / ("issue-12-" + name)).write_text(text)
    verified, marked = [], []

    def resolve_and_repair():
        rebase = subprocess.run(["git", "rebase", "-q", onto], cwd=wt, env={**os.environ, **IDENTITY},
                                capture_output=True, text=True, timeout=60)
        conflicted = git(wt, "diff", "--name-only", "--diff-filter=U")
        assert (rebase.returncode, conflicted) == (1, "shared.txt"), rebase.stderr
        (wt / "shared.txt").write_text("the done step's line\n")
        git(wt, "add", "shared.txt")
        git(wt, "-c", "core.editor=true", "rebase", "--continue")
        for text, subject in (("the done step's case, repaired\n", "repair the rebase (#12)"),
                              ("the done step's case, repaired again\n", "repair the rebase again (#12)")):
            (wt / "test_new.py").write_text(text)
            git(wt, "add", "test_new.py")
            git(wt, "commit", "-q", "-m", subject)
        (wt / ".tdd" / "develop-rebase.out").write_text("REBASE: RESOLVED\n")
        verified.append(git(wt, "rev-parse", "HEAD^{tree}"))

    def answer(name, *args, cwd=None, env=None, stdin=None, **kw):
        what = os.path.basename(name)
        if what in ("git", "next-pending-refactor.sh"):
            return real(name, *args, cwd=cwd, env=env, stdin=stdin, **kw)
        if what == "detach-leaf.sh":
            if args[1] == "develop-rebase":
                resolve_and_repair()
            if args[1] == "develop-refactor":
                (wt / ".tdd" / "develop-refactor.out").write_text("RESULT: nothing left to tidy\n")
        if what == "event.sh":
            marked.append(args)
        if what in ("stop-requested.sh", "refactor-triage.sh"):
            return 3, "", ""
        if what == "extract-result.sh":
            return 0, stdin, ""
        said = {"gh": "https://github.com/o/r/pull/77\n", "next-unchecked.sh": STEP + "\n",
                "ledger-steps.sh": STEP + "\n", "refactor-budget.sh": "refactor 0/5\n",
                "refactor-touched.sh": "shared.txt\n"}
        return 0, said.get(what, ""), ""

    monkeypatch.setattr(fused, "run_script", answer)
    code, out, err = run_cli(resume_start, ["12"], cwd=str(tmp_path), env=IDENTITY)
    assert (code, out.splitlines()[-1]) == (1, "stopped at 2 next-pending-refactor.sh exit 0"), out + err
    assert [(wt / ".git" / name).exists() for name in ("CHERRY_PICK_HEAD", "sequencer", "rebase-merge")] == [
        False, False, False]
    assert git(wt, "rev-parse", "HEAD^{tree}") == verified[0]
    assert git(wt, "log", "--format=%s", onto + "..HEAD").splitlines() == ["one (#12)"]

    code, out, err = run_cli(refactor_half, ["12"], cwd=str(tmp_path), env=IDENTITY)

    assert code == 0, out + err
    assert ("verify-refactor-skipped", "reason=nothing-landed") in marked


@pytest.mark.process("resume-start then refactor-half in-process over real git: a scratch repository whose branch the "
                     "develop-rebase stand-in rebases and repairs, its ledger read by the real "
                     "next-pending-refactor.sh")
def test_6577_a_refactor_commit_made_after_a_verified_rebase_repair_is_counted_and_judged_without_the_repair(
        tmp_path, monkeypatch, run_cli):
    fused = importlib.import_module("veri.fused")
    resume_start = importlib.import_module("veri.resume_start")
    refactor_half = importlib.import_module("veri.refactor_half")
    real = fused.run_script
    done_step = "one ⟦criterion 1⟧"
    plan = "# Plan for #12\n\n- [x] %s ⟂ refactor pending\n- [ ] %s\n" % (done_step, STEP)
    wt = new_repo(tmp_path / ".tdd" / "wt" / "12")
    base = commit_all(wt, "base", **{"shared.txt": "base\n", ".gitignore": ".tdd/\n"})
    git(wt, "checkout", "-q", "-b", "tdd/12-x")
    (wt / ".tdd").mkdir()
    (wt / LEDGER).write_text(plan)
    (wt / "shared.txt").write_text("the done step's edit\n")
    git(wt, "add", "shared.txt")
    git(wt, "add", "-f", LEDGER)
    git(wt, "commit", "-q", "-m", "one (#12)")
    pre = git(wt, "rev-parse", "HEAD")
    git(wt, "checkout", "-q", "main")
    onto = commit_all(wt, "a sibling", **{"shared.txt": "a sibling's edit\n"})
    origin_head_at(wt)
    git(wt, "checkout", "-q", "tdd/12-x")
    for name, text in {
            "preflight": "worktree=%s\nfast_cmd=make unit\ndefault_branch=main\nrun=resume\n"
                         "conflict=shared.txt\npre_rebase_sha=%s\n" % (wt, pre),
            "run-start": "run=resume\nspec=.tdd/issue-12-spec.md\nverify_plan=skip\n",
            "spec.md": "## Acceptance criteria\n\n- [x] first\n- [ ] second\n",
            "green-half": "step=%s\ngreen_sha=%s\ntest_path=tests/test_a.py\n" % (done_step, pre),
            "branch-base": base + "\n"}.items():
        (wt / ".tdd" / ("issue-12-" + name)).write_text(text)
    launched = {}

    def resolve_and_repair():
        rebase = subprocess.run(["git", "rebase", "-q", onto], cwd=wt, env={**os.environ, **IDENTITY},
                                capture_output=True, text=True, timeout=60)
        conflicted = git(wt, "diff", "--name-only", "--diff-filter=U")
        assert (rebase.returncode, conflicted) == (1, "shared.txt"), rebase.stderr
        (wt / "shared.txt").write_text("a sibling's edit\nthe done step's edit\n")
        git(wt, "add", "shared.txt")
        git(wt, "-c", "core.editor=true", "rebase", "--continue")
        (wt / "repair.txt").write_text("the rebase's repair\n")
        git(wt, "add", "repair.txt")
        git(wt, "commit", "-q", "-m", "repair the rebase (#12)")
        (wt / ".tdd" / "develop-rebase.out").write_text("REBASE: RESOLVED\n")

    def tidy():
        (wt / "tidied.txt").write_text("the refactor's edit\n")
        git(wt, "add", "tidied.txt")
        git(wt, "commit", "-q", "-m", "refactor: tidy (#12)")
        (wt / ".tdd" / "develop-refactor.out").write_text("RESULT: tidy\n")

    def answer(name, *args, cwd=None, env=None, stdin=None, **kw):
        what = os.path.basename(name)
        if what in ("git", "next-pending-refactor.sh"):
            return real(name, *args, cwd=cwd, env=env, stdin=stdin, **kw)
        if what == "detach-leaf.sh":
            launched[args[1]] = args
            if args[1] == "develop-rebase":
                resolve_and_repair()
            if args[1] == "develop-refactor":
                tidy()
            if args[1] == "verdict-refactor":
                (wt / ".tdd" / "verify-refactor.log").write_text("VERDICT: PASS\n")
        if what in ("stop-requested.sh", "refactor-triage.sh"):
            return 3, "", ""
        if what == "extract-result.sh":
            return 0, stdin, ""
        said = {"gh": "https://github.com/o/r/pull/77\n", "next-unchecked.sh": STEP + "\n",
                "ledger-steps.sh": STEP + "\n", "refactor-budget.sh": "refactor 0/5\n",
                "refactor-touched.sh": "shared.txt\n"}
        return 0, said.get(what, ""), ""

    monkeypatch.setattr(fused, "run_script", answer)
    code, out, err = run_cli(resume_start, ["12"], cwd=str(tmp_path), env=IDENTITY)
    assert (code, out.splitlines()[-1]) == (1, "stopped at 2 next-pending-refactor.sh exit 0"), out + err

    code, out, err = run_cli(refactor_half, ["12"], cwd=str(tmp_path), env=IDENTITY)

    assert (code, [line for line in out.splitlines() if line.startswith("stopped at")]) == (0, []), out + err
    assert "count=1" in out.splitlines()
    judged = launched["verdict-refactor"][-1] + "..HEAD"
    assert git(wt, "diff", "--name-only", judged).splitlines() == ["tidied.txt"]


@pytest.mark.process("resume-start then refactor-half in-process over real git: a scratch repository whose branch the "
                     "develop-rebase stand-in rebases and repairs, its ledger read by the real "
                     "next-pending-refactor.sh")
def test_6577_refactor_commits_landed_before_the_rebase_are_counted_and_judged_without_the_repair(
        tmp_path, monkeypatch, run_cli):
    fused = importlib.import_module("veri.fused")
    resume_start = importlib.import_module("veri.resume_start")
    refactor_half = importlib.import_module("veri.refactor_half")
    real = fused.run_script
    done_step = "one ⟦criterion 1⟧"
    plan = "# Plan for #12\n\n- [x] %s ⟂ refactor pending\n- [ ] %s\n" % (done_step, STEP)
    wt = new_repo(tmp_path / ".tdd" / "wt" / "12")
    base = commit_all(wt, "base", **{"shared.txt": "base\n", ".gitignore": ".tdd/\n"})
    git(wt, "checkout", "-q", "-b", "tdd/12-x")
    (wt / ".tdd").mkdir()
    (wt / LEDGER).write_text(plan)
    (wt / "shared.txt").write_text("the done step's edit\n")
    git(wt, "add", "shared.txt")
    git(wt, "add", "-f", LEDGER)
    git(wt, "commit", "-q", "-m", "one (#12)")
    green = git(wt, "rev-parse", "HEAD")
    commit_all(wt, "refactor: tidy one (#12)", **{"tidied_one.txt": "the refactor's first edit\n"})
    pre = commit_all(wt, "refactor: tidy two (#12)", **{"tidied_two.txt": "the refactor's second edit\n"})
    git(wt, "checkout", "-q", "main")
    onto = commit_all(wt, "a sibling", **{"shared.txt": "a sibling's edit\n"})
    origin_head_at(wt)
    git(wt, "checkout", "-q", "tdd/12-x")
    for name, text in {
            "preflight": "worktree=%s\nfast_cmd=make unit\ndefault_branch=main\nrun=resume\n"
                         "conflict=shared.txt\npre_rebase_sha=%s\n" % (wt, pre),
            "run-start": "run=resume\nspec=.tdd/issue-12-spec.md\nverify_plan=skip\n",
            "spec.md": "## Acceptance criteria\n\n- [x] first\n- [ ] second\n",
            "green-half": "step=%s\ngreen_sha=%s\ntest_path=tests/test_a.py\n" % (done_step, green),
            "branch-base": base + "\n"}.items():
        (wt / ".tdd" / ("issue-12-" + name)).write_text(text)
    launched, verified = {}, []

    def resolve_and_repair():
        rebase = subprocess.run(["git", "rebase", "-q", onto], cwd=wt, env={**os.environ, **IDENTITY},
                                capture_output=True, text=True, timeout=60)
        conflicted = git(wt, "diff", "--name-only", "--diff-filter=U")
        assert (rebase.returncode, conflicted) == (1, "shared.txt"), rebase.stderr
        (wt / "shared.txt").write_text("a sibling's edit\nthe done step's edit\n")
        git(wt, "add", "shared.txt")
        git(wt, "-c", "core.editor=true", "rebase", "--continue")
        (wt / "repair.txt").write_text("the rebase's repair\n")
        git(wt, "add", "repair.txt")
        git(wt, "commit", "-q", "-m", "repair the rebase (#12)")
        (wt / ".tdd" / "develop-rebase.out").write_text("REBASE: RESOLVED\n")
        verified.append(git(wt, "rev-parse", "HEAD^{tree}"))

    def answer(name, *args, cwd=None, env=None, stdin=None, **kw):
        what = os.path.basename(name)
        if what in ("git", "next-pending-refactor.sh"):
            return real(name, *args, cwd=cwd, env=env, stdin=stdin, **kw)
        if what == "detach-leaf.sh":
            launched[args[1]] = args
            if args[1] == "develop-rebase":
                resolve_and_repair()
            if args[1] == "develop-refactor":
                (wt / ".tdd" / "develop-refactor.out").write_text("RESULT: nothing left to tidy\n")
            if args[1] == "verdict-refactor":
                (wt / ".tdd" / "verify-refactor.log").write_text("VERDICT: PASS\n")
        if what in ("stop-requested.sh", "refactor-triage.sh"):
            return 3, "", ""
        if what == "extract-result.sh":
            return 0, stdin, ""
        said = {"gh": "https://github.com/o/r/pull/77\n", "next-unchecked.sh": STEP + "\n",
                "ledger-steps.sh": STEP + "\n", "refactor-budget.sh": "refactor 0/5\n",
                "refactor-touched.sh": "shared.txt\n"}
        return 0, said.get(what, ""), ""

    monkeypatch.setattr(fused, "run_script", answer)
    code, out, err = run_cli(resume_start, ["12"], cwd=str(tmp_path), env=IDENTITY)
    assert (code, out.splitlines()[-1]) == (1, "stopped at 2 next-pending-refactor.sh exit 0"), out + err
    assert git(wt, "rev-parse", "HEAD^{tree}") == verified[0]

    code, out, err = run_cli(refactor_half, ["12"], cwd=str(tmp_path), env=IDENTITY)

    assert (code, [line for line in out.splitlines() if line.startswith("stopped at")]) == (0, []), out + err
    assert "count=2" in out.splitlines(), out
    judged = launched["verdict-refactor"][-1] + "..HEAD"
    assert git(wt, "log", "--reverse", "--format=%s", judged).splitlines() == [
        "refactor: tidy one (#12)", "refactor: tidy two (#12)"]
    assert git(wt, "diff", "--name-only", judged).splitlines() == ["tidied_one.txt", "tidied_two.txt"]


@pytest.mark.process("resume-start in-process over real git: a scratch repository whose branch the develop-rebase "
                     "stand-in rebases, its ledger read by the real next-pending-refactor.sh")
def test_6577_a_rebase_that_needs_no_repair_commit_leaves_the_branch_at_the_commit_develop_rebase_left(
        tmp_path, monkeypatch, run_cli):
    fused = importlib.import_module("veri.fused")
    resume_start = importlib.import_module("veri.resume_start")
    real = fused.run_script
    done_step = "one ⟦criterion 1⟧"
    plan = "# Plan for #12\n\n- [x] %s ⟂ refactor pending\n- [ ] %s\n" % (done_step, STEP)
    wt = new_repo(tmp_path / ".tdd" / "wt" / "12")
    base = commit_all(wt, "base", **{"shared.txt": "base\n", ".gitignore": ".tdd/\n"})
    git(wt, "checkout", "-q", "-b", "tdd/12-x")
    (wt / ".tdd").mkdir()
    (wt / LEDGER).write_text(plan)
    (wt / "shared.txt").write_text("the done step's edit\n")
    git(wt, "add", "shared.txt")
    git(wt, "add", "-f", LEDGER)
    git(wt, "commit", "-q", "-m", "one (#12)")
    green = git(wt, "rev-parse", "HEAD")
    pre = commit_all(wt, "refactor: tidy one (#12)", **{"tidied_one.txt": "the refactor's edit\n"})
    git(wt, "checkout", "-q", "main")
    onto = commit_all(wt, "a sibling", **{"shared.txt": "a sibling's edit\n"})
    origin_head_at(wt)
    git(wt, "checkout", "-q", "tdd/12-x")
    for name, text in {
            "preflight": "worktree=%s\nfast_cmd=make unit\ndefault_branch=main\nrun=resume\n"
                         "conflict=shared.txt\npre_rebase_sha=%s\n" % (wt, pre),
            "run-start": "run=resume\nspec=.tdd/issue-12-spec.md\nverify_plan=skip\n",
            "spec.md": "## Acceptance criteria\n\n- [x] first\n- [ ] second\n",
            "green-half": "step=%s\ngreen_sha=%s\ntest_path=tests/test_a.py\n" % (done_step, green),
            "branch-base": base + "\n"}.items():
        (wt / ".tdd" / ("issue-12-" + name)).write_text(text)
    left = []

    def resolve():
        dated = {**os.environ, **IDENTITY, "GIT_COMMITTER_DATE": "2001-01-01T00:00:00+0000"}

        def rebase(*args):
            return subprocess.run(["git", "-c", "core.editor=true", "rebase", *args], cwd=wt, env=dated,
                                  capture_output=True, text=True, timeout=60)

        conflicted = rebase(onto)
        assert conflicted.returncode == 1, conflicted.stderr
        (wt / "shared.txt").write_text("a sibling's edit\nthe done step's edit\n")
        git(wt, "add", "shared.txt")
        continued = rebase("--continue")
        assert continued.returncode == 0, continued.stderr
        assert git(wt, "log", "--reverse", "--format=%s", onto + "..HEAD").splitlines() == [
            "one (#12)", "refactor: tidy one (#12)"]
        (wt / ".tdd" / "develop-rebase.out").write_text("REBASE: RESOLVED\n")
        left.append(git(wt, "rev-parse", "HEAD"))

    def answer(name, *args, cwd=None, env=None, stdin=None, **kw):
        what = os.path.basename(name)
        if what in ("git", "next-pending-refactor.sh"):
            return real(name, *args, cwd=cwd, env=env, stdin=stdin, **kw)
        if what == "detach-leaf.sh" and args[1] == "develop-rebase":
            resolve()
        if what == "stop-requested.sh":
            return 3, "", ""
        if what == "extract-result.sh":
            return 0, stdin, ""
        said = {"gh": "https://github.com/o/r/pull/77\n", "next-unchecked.sh": STEP + "\n",
                "ledger-steps.sh": STEP + "\n"}
        return 0, said.get(what, ""), ""

    monkeypatch.setattr(fused, "run_script", answer)
    code, out, err = run_cli(resume_start, ["12"], cwd=str(tmp_path), env=IDENTITY)

    assert (code, out.splitlines()[-1]) == (1, "stopped at 2 next-pending-refactor.sh exit 0"), out + err
    assert git(wt, "rev-parse", "HEAD") == left[0]


@pytest.mark.process("resume-start then refactor-half in-process over real git: a scratch repository whose branch the "
                     "develop-rebase stand-in rebases and repairs, its ledger read by the real "
                     "next-pending-refactor.sh")
def test_6577_a_repair_of_a_line_the_green_commit_wrote_goes_into_it_below_the_replayed_refactor_commits(
        tmp_path, monkeypatch, run_cli):
    fused = importlib.import_module("veri.fused")
    resume_start = importlib.import_module("veri.resume_start")
    refactor_half = importlib.import_module("veri.refactor_half")
    real = fused.run_script
    done_step = "one ⟦criterion 1⟧"
    plan = "# Plan for #12\n\n- [x] %s ⟂ refactor pending\n- [ ] %s\n" % (done_step, STEP)
    wt = new_repo(tmp_path / ".tdd" / "wt" / "12")
    base = commit_all(wt, "base", **{"shared.txt": "base\n", ".gitignore": ".tdd/\n"})
    git(wt, "checkout", "-q", "-b", "tdd/12-x")
    (wt / ".tdd").mkdir()
    (wt / LEDGER).write_text(plan)
    (wt / "shared.txt").write_text("the done step's line\n")
    git(wt, "add", "shared.txt")
    git(wt, "add", "-f", LEDGER)
    git(wt, "commit", "-q", "-m", "one (#12)")
    green = git(wt, "rev-parse", "HEAD")
    commit_all(wt, "refactor: tidy one (#12)", **{"tidied_one.txt": "the refactor's first edit\n"})
    pre = commit_all(wt, "refactor: tidy two (#12)", **{"tidied_two.txt": "the refactor's second edit\n"})
    git(wt, "checkout", "-q", "main")
    onto = commit_all(wt, "a sibling", **{"shared.txt": "a sibling's line\n"})
    origin_head_at(wt)
    git(wt, "checkout", "-q", "tdd/12-x")
    for name, text in {
            "preflight": "worktree=%s\nfast_cmd=make unit\ndefault_branch=main\nrun=resume\n"
                         "conflict=shared.txt\npre_rebase_sha=%s\n" % (wt, pre),
            "run-start": "run=resume\nspec=.tdd/issue-12-spec.md\nverify_plan=skip\n",
            "spec.md": "## Acceptance criteria\n\n- [x] first\n- [ ] second\n",
            "green-half": "step=%s\ngreen_sha=%s\ntest_path=tests/test_a.py\n" % (done_step, green),
            "branch-base": base + "\n"}.items():
        (wt / ".tdd" / ("issue-12-" + name)).write_text(text)
    launched, verified = {}, []

    def resolve_and_repair():
        rebase = subprocess.run(["git", "rebase", "-q", onto], cwd=wt, env={**os.environ, **IDENTITY},
                                capture_output=True, text=True, timeout=60)
        conflicted = git(wt, "diff", "--name-only", "--diff-filter=U")
        assert (rebase.returncode, conflicted) == (1, "shared.txt"), rebase.stderr
        (wt / "shared.txt").write_text("the done step's line\n")
        git(wt, "add", "shared.txt")
        git(wt, "-c", "core.editor=true", "rebase", "--continue")
        (wt / "shared.txt").write_text("the done step's line, repaired\n")
        git(wt, "add", "shared.txt")
        git(wt, "commit", "-q", "-m", "repair the rebase (#12)")
        (wt / ".tdd" / "develop-rebase.out").write_text("REBASE: RESOLVED\n")
        verified.append(git(wt, "rev-parse", "HEAD^{tree}"))

    def answer(name, *args, cwd=None, env=None, stdin=None, **kw):
        what = os.path.basename(name)
        if what in ("git", "next-pending-refactor.sh"):
            return real(name, *args, cwd=cwd, env=env, stdin=stdin, **kw)
        if what == "detach-leaf.sh":
            launched[args[1]] = args
            if args[1] == "develop-rebase":
                resolve_and_repair()
            if args[1] == "develop-refactor":
                (wt / ".tdd" / "develop-refactor.out").write_text("RESULT: nothing left to tidy\n")
            if args[1] == "verdict-refactor":
                (wt / ".tdd" / "verify-refactor.log").write_text("VERDICT: PASS\n")
        if what in ("stop-requested.sh", "refactor-triage.sh"):
            return 3, "", ""
        if what == "extract-result.sh":
            return 0, stdin, ""
        said = {"gh": "https://github.com/o/r/pull/77\n", "next-unchecked.sh": STEP + "\n",
                "ledger-steps.sh": STEP + "\n", "refactor-budget.sh": "refactor 0/5\n",
                "refactor-touched.sh": "shared.txt\n"}
        return 0, said.get(what, ""), ""

    monkeypatch.setattr(fused, "run_script", answer)
    code, out, err = run_cli(resume_start, ["12"], cwd=str(tmp_path), env=IDENTITY)
    assert (code, out.splitlines()[-1]) == (1, "stopped at 2 next-pending-refactor.sh exit 0"), out + err
    assert git(wt, "rev-parse", "HEAD^{tree}") == verified[0]

    code, out, err = run_cli(refactor_half, ["12"], cwd=str(tmp_path), env=IDENTITY)

    assert (code, [line for line in out.splitlines() if line.startswith("stopped at")]) == (0, []), out + err
    judged = launched["verdict-refactor"][-1] + "..HEAD"
    assert git(wt, "diff", "--name-only", judged).splitlines() == ["tidied_one.txt", "tidied_two.txt"]
    assert git(wt, "log", "--reverse", "--format=%s", judged).splitlines() == [
        "refactor: tidy one (#12)", "refactor: tidy two (#12)"]
    assert [git(wt, "diff", "--name-only", sha + "^", sha) for sha in ("HEAD~1", "HEAD")] == [
        "tidied_one.txt", "tidied_two.txt"]
    assert git(wt, "show", "HEAD~2:shared.txt") == "the done step's line, repaired"


@pytest.mark.process("resume-start then refactor-half in-process over real git: a scratch repository whose branch the "
                     "develop-rebase stand-in rebases and repairs, its ledger read by the real "
                     "next-pending-refactor.sh")
def test_6577_a_repair_of_a_line_a_replayed_refactor_commit_also_changed_is_not_in_the_judged_changes(
        tmp_path, monkeypatch, run_cli):
    fused = importlib.import_module("veri.fused")
    resume_start = importlib.import_module("veri.resume_start")
    refactor_half = importlib.import_module("veri.refactor_half")
    real = fused.run_script
    done_step = "one ⟦criterion 1⟧"
    plan = "# Plan for #12\n\n- [x] %s ⟂ refactor pending\n- [ ] %s\n" % (done_step, STEP)

    def lines(second, eleventh):
        return "".join("%s\n" % line for line in ["l1", second, *("l%d" % i for i in range(3, 11)), eleventh, "l12"])

    wt = new_repo(tmp_path / ".tdd" / "wt" / "12")
    base = commit_all(wt, "base", **{"shared.txt": lines("l2", "l11"), "clash.txt": "base\n", ".gitignore": ".tdd/\n"})
    git(wt, "checkout", "-q", "-b", "tdd/12-x")
    (wt / ".tdd").mkdir()
    (wt / LEDGER).write_text(plan)
    (wt / "shared.txt").write_text(lines("the done step's second line", "the done step's eleventh line"))
    (wt / "clash.txt").write_text("the done step's edit\n")
    git(wt, "add", "shared.txt", "clash.txt")
    git(wt, "add", "-f", LEDGER)
    git(wt, "commit", "-q", "-m", "one (#12)")
    green = git(wt, "rev-parse", "HEAD")
    pre = commit_all(wt, "refactor: tidy one (#12)",
                     **{"shared.txt": lines("the second line, tidied", "the eleventh line, tidied")})
    git(wt, "checkout", "-q", "main")
    onto = commit_all(wt, "a sibling", **{"clash.txt": "a sibling's edit\n"})
    origin_head_at(wt)
    git(wt, "checkout", "-q", "tdd/12-x")
    for name, text in {
            "preflight": "worktree=%s\nfast_cmd=make unit\ndefault_branch=main\nrun=resume\n"
                         "conflict=clash.txt\npre_rebase_sha=%s\n" % (wt, pre),
            "run-start": "run=resume\nspec=.tdd/issue-12-spec.md\nverify_plan=skip\n",
            "spec.md": "## Acceptance criteria\n\n- [x] first\n- [ ] second\n",
            "green-half": "step=%s\ngreen_sha=%s\ntest_path=tests/test_a.py\n" % (done_step, green),
            "branch-base": base + "\n"}.items():
        (wt / ".tdd" / ("issue-12-" + name)).write_text(text)
    launched, verified = {}, []

    def resolve_and_repair():
        rebase = subprocess.run(["git", "rebase", "-q", onto], cwd=wt, env={**os.environ, **IDENTITY},
                                capture_output=True, text=True, timeout=60)
        conflicted = git(wt, "diff", "--name-only", "--diff-filter=U")
        assert (rebase.returncode, conflicted) == (1, "clash.txt"), rebase.stderr
        (wt / "clash.txt").write_text("a sibling's edit\nthe done step's edit\n")
        git(wt, "add", "clash.txt")
        git(wt, "-c", "core.editor=true", "rebase", "--continue")
        (wt / "shared.txt").write_text(lines("the second line, repaired", "the eleventh line, tidied"))
        (wt / "repair.txt").write_text("the rebase's repair\n")
        git(wt, "add", "shared.txt", "repair.txt")
        git(wt, "commit", "-q", "-m", "repair the rebase (#12)")
        (wt / ".tdd" / "develop-rebase.out").write_text("REBASE: RESOLVED\n")
        verified.append(git(wt, "rev-parse", "HEAD^{tree}"))

    def answer(name, *args, cwd=None, env=None, stdin=None, **kw):
        what = os.path.basename(name)
        if what in ("git", "next-pending-refactor.sh"):
            return real(name, *args, cwd=cwd, env=env, stdin=stdin, **kw)
        if what == "detach-leaf.sh":
            launched[args[1]] = args
            if args[1] == "develop-rebase":
                resolve_and_repair()
            if args[1] == "develop-refactor":
                (wt / ".tdd" / "develop-refactor.out").write_text("RESULT: nothing left to tidy\n")
            if args[1] == "verdict-refactor":
                (wt / ".tdd" / "verify-refactor.log").write_text("VERDICT: PASS\n")
        if what in ("stop-requested.sh", "refactor-triage.sh"):
            return 3, "", ""
        if what == "extract-result.sh":
            return 0, stdin, ""
        said = {"gh": "https://github.com/o/r/pull/77\n", "next-unchecked.sh": STEP + "\n",
                "ledger-steps.sh": STEP + "\n", "refactor-budget.sh": "refactor 0/5\n",
                "refactor-touched.sh": "shared.txt\n"}
        return 0, said.get(what, ""), ""

    monkeypatch.setattr(fused, "run_script", answer)
    code, out, err = run_cli(resume_start, ["12"], cwd=str(tmp_path), env=IDENTITY)
    assert (code, out.splitlines()[-1]) == (1, "stopped at 2 next-pending-refactor.sh exit 0"), out + err
    assert git(wt, "rev-parse", "HEAD^{tree}") == verified[0]

    code, out, err = run_cli(refactor_half, ["12"], cwd=str(tmp_path), env=IDENTITY)

    assert (code, [line for line in out.splitlines() if line.startswith("stopped at")]) == (0, []), out + err
    assert "count=1" in out.splitlines(), out
    judged = launched["verdict-refactor"][-1] + "..HEAD"
    assert git(wt, "log", "--format=%s", judged).splitlines() == ["refactor: tidy one (#12)"]
    changed = [line for line in git(wt, "diff", judged).splitlines()
               if line.startswith(("+", "-")) and not line.startswith(("+++", "---"))]
    assert changed == ["-the done step's eleventh line", "+the eleventh line, tidied"]


@pytest.mark.process("resume-start then refactor-half in-process over real git: a scratch repository whose branch the "
                     "develop-rebase stand-in rebases and repairs, its ledger read by the real "
                     "next-pending-refactor.sh")
def test_6577_a_replayed_refactor_commit_the_repair_leaves_no_change_of_its_own_stays_and_is_counted(
        tmp_path, monkeypatch, run_cli):
    fused = importlib.import_module("veri.fused")
    resume_start = importlib.import_module("veri.resume_start")
    refactor_half = importlib.import_module("veri.refactor_half")
    real = fused.run_script
    done_step = "one ⟦criterion 1⟧"
    plan = "# Plan for #12\n\n- [x] %s ⟂ refactor pending\n- [ ] %s\n" % (done_step, STEP)
    wt = new_repo(tmp_path / ".tdd" / "wt" / "12")
    base = commit_all(wt, "base", **{"shared.txt": "base\n", "clash.txt": "base\n", ".gitignore": ".tdd/\n"})
    git(wt, "checkout", "-q", "-b", "tdd/12-x")
    (wt / ".tdd").mkdir()
    (wt / LEDGER).write_text(plan)
    (wt / "shared.txt").write_text("the done step's line\n")
    (wt / "clash.txt").write_text("the done step's edit\n")
    git(wt, "add", "shared.txt", "clash.txt")
    git(wt, "add", "-f", LEDGER)
    git(wt, "commit", "-q", "-m", "one (#12)")
    green = git(wt, "rev-parse", "HEAD")
    pre = commit_all(wt, "refactor: tidy one (#12)", **{"shared.txt": "the line, tidied\n"})
    git(wt, "checkout", "-q", "main")
    onto = commit_all(wt, "a sibling", **{"clash.txt": "a sibling's edit\n"})
    origin_head_at(wt)
    git(wt, "checkout", "-q", "tdd/12-x")
    for name, text in {
            "preflight": "worktree=%s\nfast_cmd=make unit\ndefault_branch=main\nrun=resume\n"
                         "conflict=clash.txt\npre_rebase_sha=%s\n" % (wt, pre),
            "run-start": "run=resume\nspec=.tdd/issue-12-spec.md\nverify_plan=skip\n",
            "spec.md": "## Acceptance criteria\n\n- [x] first\n- [ ] second\n",
            "green-half": "step=%s\ngreen_sha=%s\ntest_path=tests/test_a.py\n" % (done_step, green),
            "branch-base": base + "\n"}.items():
        (wt / ".tdd" / ("issue-12-" + name)).write_text(text)
    verified = []

    def resolve_and_repair():
        rebase = subprocess.run(["git", "rebase", "-q", onto], cwd=wt, env={**os.environ, **IDENTITY},
                                capture_output=True, text=True, timeout=60)
        conflicted = git(wt, "diff", "--name-only", "--diff-filter=U")
        assert (rebase.returncode, conflicted) == (1, "clash.txt"), rebase.stderr
        (wt / "clash.txt").write_text("a sibling's edit\nthe done step's edit\n")
        git(wt, "add", "clash.txt")
        git(wt, "-c", "core.editor=true", "rebase", "--continue")
        (wt / "shared.txt").write_text("the line, repaired\n")
        git(wt, "add", "shared.txt")
        git(wt, "commit", "-q", "-m", "repair the rebase (#12)")
        (wt / ".tdd" / "develop-rebase.out").write_text("REBASE: RESOLVED\n")
        verified.append(git(wt, "rev-parse", "HEAD^{tree}"))

    def answer(name, *args, cwd=None, env=None, stdin=None, **kw):
        what = os.path.basename(name)
        if what in ("git", "next-pending-refactor.sh"):
            return real(name, *args, cwd=cwd, env=env, stdin=stdin, **kw)
        if what == "detach-leaf.sh":
            if args[1] == "develop-rebase":
                resolve_and_repair()
            if args[1] == "develop-refactor":
                (wt / ".tdd" / "develop-refactor.out").write_text("RESULT: nothing left to tidy\n")
            if args[1] == "verdict-refactor":
                (wt / ".tdd" / "verify-refactor.log").write_text("VERDICT: PASS\n")
        if what in ("stop-requested.sh", "refactor-triage.sh"):
            return 3, "", ""
        if what == "extract-result.sh":
            return 0, stdin, ""
        said = {"gh": "https://github.com/o/r/pull/77\n", "next-unchecked.sh": STEP + "\n",
                "ledger-steps.sh": STEP + "\n", "refactor-budget.sh": "refactor 0/5\n",
                "refactor-touched.sh": "shared.txt\n"}
        return 0, said.get(what, ""), ""

    monkeypatch.setattr(fused, "run_script", answer)
    code, out, err = run_cli(resume_start, ["12"], cwd=str(tmp_path), env=IDENTITY)
    assert (code, out.splitlines()[-1]) == (1, "stopped at 2 next-pending-refactor.sh exit 0"), out + err
    assert subprocess.run(["git", "rev-parse", "-q", "--verify", "CHERRY_PICK_HEAD"], cwd=wt,
                          capture_output=True, timeout=60).returncode == 1
    assert git(wt, "log", "-2", "--format=%s").splitlines() == ["refactor: tidy one (#12)", "one (#12)"]
    assert git(wt, "diff", "--name-only", "HEAD~1", "HEAD") == ""
    assert git(wt, "rev-parse", "HEAD^{tree}") == verified[0]

    code, out, err = run_cli(refactor_half, ["12"], cwd=str(tmp_path), env=IDENTITY)

    assert (code, [line for line in out.splitlines() if line.startswith("stopped at")]) == (0, []), out + err
    assert "count=1" in out.splitlines(), out


@pytest.mark.process("resume-start then refactor-half in-process over real git: a scratch repository whose branch the "
                     "develop-rebase stand-in rebases and repairs, its ledger read by the real "
                     "next-pending-refactor.sh")
def test_6577_a_commit_held_before_the_rebase_that_is_no_refactor_is_not_taken_for_the_repair(
        tmp_path, monkeypatch, run_cli):
    fused = importlib.import_module("veri.fused")
    resume_start = importlib.import_module("veri.resume_start")
    refactor_half = importlib.import_module("veri.refactor_half")
    real = fused.run_script
    done_step = "one ⟦criterion 1⟧"
    plan = "# Plan for #12\n\n- [x] %s ⟂ refactor pending\n- [ ] %s\n" % (done_step, STEP)
    wt = new_repo(tmp_path / ".tdd" / "wt" / "12")
    base = commit_all(wt, "base", **{"shared.txt": "base\n", ".gitignore": ".tdd/\n"})
    git(wt, "checkout", "-q", "-b", "tdd/12-x")
    (wt / ".tdd").mkdir()
    (wt / LEDGER).write_text(plan)
    (wt / "shared.txt").write_text("the done step's edit\n")
    git(wt, "add", "shared.txt")
    git(wt, "add", "-f", LEDGER)
    git(wt, "commit", "-q", "-m", "one (#12)")
    green = git(wt, "rev-parse", "HEAD")
    pre = commit_all(wt, "chore: a hand edit (#12)", **{"by_hand.txt": "a hand edit\n"})
    git(wt, "checkout", "-q", "main")
    onto = commit_all(wt, "a sibling", **{"shared.txt": "a sibling's edit\n"})
    origin_head_at(wt)
    git(wt, "checkout", "-q", "tdd/12-x")
    for name, text in {
            "preflight": "worktree=%s\nfast_cmd=make unit\ndefault_branch=main\nrun=resume\n"
                         "conflict=shared.txt\npre_rebase_sha=%s\n" % (wt, pre),
            "run-start": "run=resume\nspec=.tdd/issue-12-spec.md\nverify_plan=skip\n",
            "spec.md": "## Acceptance criteria\n\n- [x] first\n- [ ] second\n",
            "green-half": "step=%s\ngreen_sha=%s\ntest_path=tests/test_a.py\n" % (done_step, green),
            "branch-base": base + "\n"}.items():
        (wt / ".tdd" / ("issue-12-" + name)).write_text(text)

    def resolve_and_repair():
        rebase = subprocess.run(["git", "rebase", "-q", onto], cwd=wt, env={**os.environ, **IDENTITY},
                                capture_output=True, text=True, timeout=60)
        conflicted = git(wt, "diff", "--name-only", "--diff-filter=U")
        assert (rebase.returncode, conflicted) == (1, "shared.txt"), rebase.stderr
        (wt / "shared.txt").write_text("a sibling's edit\nthe done step's edit\n")
        git(wt, "add", "shared.txt")
        git(wt, "-c", "core.editor=true", "rebase", "--continue")
        (wt / "repair.txt").write_text("the rebase's repair\n")
        git(wt, "add", "repair.txt")
        git(wt, "commit", "-q", "-m", "repair the rebase (#12)")
        (wt / ".tdd" / "develop-rebase.out").write_text("REBASE: RESOLVED\n")

    def answer(name, *args, cwd=None, env=None, stdin=None, **kw):
        what = os.path.basename(name)
        if what in ("git", "next-pending-refactor.sh"):
            return real(name, *args, cwd=cwd, env=env, stdin=stdin, **kw)
        if what == "detach-leaf.sh":
            if args[1] == "develop-rebase":
                resolve_and_repair()
            if args[1] == "develop-refactor":
                (wt / ".tdd" / "develop-refactor.out").write_text("RESULT: nothing left to tidy\n")
        if what in ("stop-requested.sh", "refactor-triage.sh"):
            return 3, "", ""
        if what == "extract-result.sh":
            return 0, stdin, ""
        said = {"gh": "https://github.com/o/r/pull/77\n", "next-unchecked.sh": STEP + "\n",
                "ledger-steps.sh": STEP + "\n", "refactor-budget.sh": "refactor 0/5\n",
                "refactor-touched.sh": "shared.txt\n"}
        return 0, said.get(what, ""), ""

    monkeypatch.setattr(fused, "run_script", answer)
    code, out, err = run_cli(resume_start, ["12"], cwd=str(tmp_path), env=IDENTITY)
    assert (code, out.splitlines()[-1]) == (1, "stopped at 2 next-pending-refactor.sh exit 0"), out + err

    code, out, err = run_cli(refactor_half, ["12"], cwd=str(tmp_path), env=IDENTITY)

    assert (code, out.splitlines()[-1]) == (1, "stopped at 2 subject chore: a hand edit (#12)"), out + err


@pytest.mark.process("resume-start then refactor-half in-process over real git: a scratch repository whose branch the "
                     "develop-rebase stand-in rebases and repairs, its ledger read by the real "
                     "next-pending-refactor.sh")
def test_6577_a_repair_sharing_its_subject_with_a_commit_below_the_green_tick_is_still_moved_before_it(
        tmp_path, monkeypatch, run_cli):
    fused = importlib.import_module("veri.fused")
    resume_start = importlib.import_module("veri.resume_start")
    refactor_half = importlib.import_module("veri.refactor_half")
    real = fused.run_script
    done_step = "one ⟦criterion 1⟧"
    plan = "# Plan for #12\n\n- [x] %s ⟂ refactor pending\n- [ ] %s\n" % (done_step, STEP)
    wt = new_repo(tmp_path / ".tdd" / "wt" / "12")
    base = commit_all(wt, "base", **{"shared.txt": "base\n", ".gitignore": ".tdd/\n"})
    git(wt, "checkout", "-q", "-b", "tdd/12-x")
    commit_all(wt, "repair the rebase (#12)", **{"earlier_repair.txt": "an earlier resume's repair\n"})
    (wt / ".tdd").mkdir()
    (wt / LEDGER).write_text(plan)
    (wt / "shared.txt").write_text("the done step's edit\n")
    git(wt, "add", "shared.txt")
    git(wt, "add", "-f", LEDGER)
    git(wt, "commit", "-q", "-m", "one (#12)")
    pre = git(wt, "rev-parse", "HEAD")
    git(wt, "checkout", "-q", "main")
    onto = commit_all(wt, "a sibling", **{"shared.txt": "a sibling's edit\n"})
    origin_head_at(wt)
    git(wt, "checkout", "-q", "tdd/12-x")
    for name, text in {
            "preflight": "worktree=%s\nfast_cmd=make unit\ndefault_branch=main\nrun=resume\n"
                         "conflict=shared.txt\npre_rebase_sha=%s\n" % (wt, pre),
            "run-start": "run=resume\nspec=.tdd/issue-12-spec.md\nverify_plan=skip\n",
            "spec.md": "## Acceptance criteria\n\n- [x] first\n- [ ] second\n",
            "green-half": "step=%s\ngreen_sha=%s\ntest_path=tests/test_a.py\n" % (done_step, pre),
            "branch-base": base + "\n"}.items():
        (wt / ".tdd" / ("issue-12-" + name)).write_text(text)
    verified, pushed, launched, marked = [], [], [], []

    def resolve_and_repair():
        rebase = subprocess.run(["git", "rebase", "-q", onto], cwd=wt, env={**os.environ, **IDENTITY},
                                capture_output=True, text=True, timeout=60)
        conflicted = git(wt, "diff", "--name-only", "--diff-filter=U")
        assert (rebase.returncode, conflicted) == (1, "shared.txt"), rebase.stderr
        (wt / "shared.txt").write_text("a sibling's edit\nthe done step's edit\n")
        git(wt, "add", "shared.txt")
        git(wt, "-c", "core.editor=true", "rebase", "--continue")
        (wt / "repair.txt").write_text("the rebase's repair\n")
        git(wt, "add", "repair.txt")
        git(wt, "commit", "-q", "-m", "repair the rebase (#12)")
        (wt / ".tdd" / "develop-rebase.out").write_text("REBASE: RESOLVED\n")
        verified.append(git(wt, "rev-parse", "HEAD^{tree}"))

    def answer(name, *args, cwd=None, env=None, stdin=None, **kw):
        what = os.path.basename(name)
        if what in ("git", "next-pending-refactor.sh"):
            return real(name, *args, cwd=cwd, env=env, stdin=stdin, **kw)
        if what == "detach-leaf.sh":
            launched.append(args[1])
            if args[1] == "develop-rebase":
                resolve_and_repair()
            if args[1] == "develop-refactor":
                (wt / ".tdd" / "develop-refactor.out").write_text("RESULT: nothing left to tidy\n")
        if what == "push-branch.sh":
            pushed.append(git(wt, "rev-parse", "HEAD"))
        if what == "event.sh":
            marked.append(args)
        if what in ("stop-requested.sh", "refactor-triage.sh"):
            return 3, "", ""
        if what == "extract-result.sh":
            return 0, stdin, ""
        said = {"gh": "https://github.com/o/r/pull/77\n", "next-unchecked.sh": STEP + "\n",
                "ledger-steps.sh": STEP + "\n", "refactor-budget.sh": "refactor 0/5\n",
                "refactor-touched.sh": "shared.txt\n"}
        return 0, said.get(what, ""), ""

    monkeypatch.setattr(fused, "run_script", answer)
    code, out, err = run_cli(resume_start, ["12"], cwd=str(tmp_path), env=IDENTITY)
    assert (code, out.splitlines()[-1]) == (1, "stopped at 2 next-pending-refactor.sh exit 0"), out + err
    resumed = git(wt, "rev-parse", "HEAD")

    code, out, err = run_cli(refactor_half, ["12"], cwd=str(tmp_path), env=IDENTITY)

    assert (code, [line for line in out.splitlines() if line.startswith("stopped at")]) == (0, []), out + err
    assert "count=0" in out.splitlines()
    assert "verdict-refactor" not in launched
    assert ("verify-refactor-skipped", "reason=nothing-landed") in marked
    assert git(wt, "log", "--format=%s", onto + "..HEAD").splitlines() == [
        "one (#12)", "repair the rebase (#12)", "repair the rebase (#12)"]
    assert pushed == [resumed] == [git(wt, "rev-parse", "HEAD")]
    assert git(wt, "log", "-1", "--format=%H", "--", LEDGER) == resumed
    assert git(wt, "show", "HEAD:" + LEDGER) == plan.strip()
    assert git(wt, "rev-parse", "HEAD^{tree}") == verified[0]


@pytest.mark.process("resume-start then refactor-half in-process over real git: a scratch repository whose branch the "
                     "develop-rebase stand-in rebases and repairs and the revise-rebase stand-in repairs again, its "
                     "ledger read by the real next-pending-refactor.sh")
def test_6577_a_repair_of_develop_rebases_commit_and_a_revise_rebases_is_as_a_whole_outside_the_refactors_range(
        tmp_path, monkeypatch, run_cli):
    fused = importlib.import_module("veri.fused")
    resume_start = importlib.import_module("veri.resume_start")
    refactor_half = importlib.import_module("veri.refactor_half")
    real = fused.run_script
    done_step = "one ⟦criterion 1⟧"
    plan = "# Plan for #12\n\n- [x] %s ⟂ refactor pending\n- [ ] %s\n" % (done_step, STEP)
    wt = new_repo(tmp_path / ".tdd" / "wt" / "12")
    base = commit_all(wt, "base", **{"shared.txt": "base\n", "test_old.py": "an old case\n",
                                     ".gitignore": ".tdd/\n"})
    git(wt, "checkout", "-q", "-b", "tdd/12-x")
    (wt / ".tdd").mkdir()
    (wt / LEDGER).write_text(plan)
    (wt / "shared.txt").write_text("the done step's edit\n")
    git(wt, "add", "shared.txt")
    git(wt, "add", "-f", LEDGER)
    git(wt, "commit", "-q", "-m", "one (#12)")
    pre = git(wt, "rev-parse", "HEAD")
    git(wt, "checkout", "-q", "main")
    onto = commit_all(wt, "a sibling", **{"shared.txt": "a sibling's edit\n"})
    origin_head_at(wt)
    git(wt, "checkout", "-q", "tdd/12-x")
    for name, text in {
            "preflight": "worktree=%s\nfast_cmd=make unit\ndefault_branch=main\nrun=resume\n"
                         "conflict=shared.txt\npre_rebase_sha=%s\n" % (wt, pre),
            "run-start": "run=resume\nspec=.tdd/issue-12-spec.md\nverify_plan=skip\n",
            "spec.md": "## Acceptance criteria\n\n- [x] first\n- [ ] second\n",
            "green-half": "step=%s\ngreen_sha=%s\ntest_path=tests/test_a.py\n" % (done_step, pre),
            "branch-base": base + "\n"}.items():
        (wt / ".tdd" / ("issue-12-" + name)).write_text(text)
    verdicts, verified, launched, marked = [1, 0], [], [], []

    def resolve_and_repair():
        rebase = subprocess.run(["git", "rebase", "-q", onto], cwd=wt, env={**os.environ, **IDENTITY},
                                capture_output=True, text=True, timeout=60)
        conflicted = git(wt, "diff", "--name-only", "--diff-filter=U")
        assert (rebase.returncode, conflicted) == (1, "shared.txt"), rebase.stderr
        (wt / "shared.txt").write_text("a sibling's edit\nthe done step's edit\n")
        git(wt, "add", "shared.txt")
        git(wt, "-c", "core.editor=true", "rebase", "--continue")
        (wt / "repair.txt").write_text("the rebase's repair\n")
        git(wt, "add", "repair.txt")
        git(wt, "commit", "-q", "-m", "repair the rebase (#12)")
        (wt / ".tdd" / "develop-rebase.out").write_text("REBASE: RESOLVED\n")

    def answer(name, *args, cwd=None, env=None, stdin=None, **kw):
        what = os.path.basename(name)
        if what in ("git", "next-pending-refactor.sh"):
            return real(name, *args, cwd=cwd, env=env, stdin=stdin, **kw)
        if what == "detach-leaf.sh":
            launched.append(args[1])
            if args[1] == "develop-rebase":
                resolve_and_repair()
            if args[1] == "revise-rebase":
                (wt / "test_old.py").write_text("an old case, repaired\n")
            if args[1] == "verdict-rebase":
                verified.append(git(wt, "rev-parse", "HEAD^{tree}"))
            if args[1] == "develop-refactor":
                (wt / ".tdd" / "develop-refactor.out").write_text("RESULT: nothing left to tidy\n")
        if what == "wait-leaf.sh" and args[0] == "verdict-rebase":
            return verdicts.pop(0), "", ""
        if what == "event.sh":
            marked.append(args)
        if what in ("stop-requested.sh", "refactor-triage.sh"):
            return 3, "", ""
        if what == "extract-result.sh":
            return 0, stdin, ""
        said = {"gh": "https://github.com/o/r/pull/77\n", "next-unchecked.sh": STEP + "\n",
                "ledger-steps.sh": STEP + "\n", "refactor-budget.sh": "refactor 0/5\n",
                "refactor-touched.sh": "shared.txt\n"}
        return 0, said.get(what, ""), ""

    monkeypatch.setattr(fused, "run_script", answer)
    code, out, err = run_cli(resume_start, ["12"], cwd=str(tmp_path), env=IDENTITY)
    assert (code, out.splitlines()[-1]) == (1, "stopped at 2 next-pending-refactor.sh exit 0"), out + err
    assert launched == ["develop-rebase", "verdict-rebase", "revise-rebase", "verdict-rebase"]

    code, out, err = run_cli(refactor_half, ["12"], cwd=str(tmp_path), env=IDENTITY)

    assert (code, [line for line in out.splitlines() if line.startswith("stopped at")]) == (0, []), out + err
    assert "count=0" in out.splitlines()
    assert "verdict-refactor" not in launched
    assert ("verify-refactor-skipped", "reason=nothing-landed") in marked
    assert git(wt, "log", "--format=%s", onto + "..HEAD").splitlines() == [
        "one (#12)", "fix: repair the rebase (#12)", "repair the rebase (#12)"]
    assert git(wt, "rev-parse", "HEAD^{tree}") == verified[-1]


@pytest.mark.process("resume-start then refactor-half in-process over real git: a scratch repository whose branch the "
                     "develop-rebase stand-in rebases and repairs, its ledger read by the real "
                     "next-pending-refactor.sh")
def test_6577_a_repair_that_deletes_a_file_the_green_commit_modified_moves_before_the_green_commit(
        tmp_path, monkeypatch, run_cli):
    fused = importlib.import_module("veri.fused")
    resume_start = importlib.import_module("veri.resume_start")
    refactor_half = importlib.import_module("veri.refactor_half")
    real = fused.run_script
    done_step = "one ⟦criterion 1⟧"
    plan = "# Plan for #12\n\n- [x] %s ⟂ refactor pending\n- [ ] %s\n" % (done_step, STEP)
    wt = new_repo(tmp_path / ".tdd" / "wt" / "12")
    base = commit_all(wt, "base", **{"shared.txt": "base\n", "old.txt": "base\n", ".gitignore": ".tdd/\n"})
    git(wt, "checkout", "-q", "-b", "tdd/12-x")
    (wt / ".tdd").mkdir()
    (wt / LEDGER).write_text(plan)
    (wt / "shared.txt").write_text("the done step's edit\n")
    (wt / "old.txt").write_text("the done step's edit\n")
    git(wt, "add", "shared.txt", "old.txt")
    git(wt, "add", "-f", LEDGER)
    git(wt, "commit", "-q", "-m", "one (#12)")
    pre = git(wt, "rev-parse", "HEAD")
    git(wt, "checkout", "-q", "main")
    onto = commit_all(wt, "a sibling", **{"shared.txt": "a sibling's edit\n"})
    origin_head_at(wt)
    git(wt, "checkout", "-q", "tdd/12-x")
    for name, text in {
            "preflight": "worktree=%s\nfast_cmd=make unit\ndefault_branch=main\nrun=resume\n"
                         "conflict=shared.txt\npre_rebase_sha=%s\n" % (wt, pre),
            "run-start": "run=resume\nspec=.tdd/issue-12-spec.md\nverify_plan=skip\n",
            "spec.md": "## Acceptance criteria\n\n- [x] first\n- [ ] second\n",
            "green-half": "step=%s\ngreen_sha=%s\ntest_path=tests/test_a.py\n" % (done_step, pre),
            "branch-base": base + "\n"}.items():
        (wt / ".tdd" / ("issue-12-" + name)).write_text(text)
    verified, launched, marked = [], [], []

    def resolve_and_repair():
        rebase = subprocess.run(["git", "rebase", "-q", onto], cwd=wt, env={**os.environ, **IDENTITY},
                                capture_output=True, text=True, timeout=60)
        conflicted = git(wt, "diff", "--name-only", "--diff-filter=U")
        assert (rebase.returncode, conflicted) == (1, "shared.txt"), rebase.stderr
        (wt / "shared.txt").write_text("a sibling's edit\nthe done step's edit\n")
        git(wt, "add", "shared.txt")
        git(wt, "-c", "core.editor=true", "rebase", "--continue")
        git(wt, "rm", "-q", "old.txt")
        git(wt, "commit", "-q", "-m", "repair the rebase (#12)")
        (wt / ".tdd" / "develop-rebase.out").write_text("REBASE: RESOLVED\n")
        verified.append(git(wt, "rev-parse", "HEAD^{tree}"))

    def answer(name, *args, cwd=None, env=None, stdin=None, **kw):
        what = os.path.basename(name)
        if what in ("git", "next-pending-refactor.sh"):
            return real(name, *args, cwd=cwd, env=env, stdin=stdin, **kw)
        if what == "detach-leaf.sh":
            launched.append(args[1])
            if args[1] == "develop-rebase":
                resolve_and_repair()
            if args[1] == "develop-refactor":
                (wt / ".tdd" / "develop-refactor.out").write_text("RESULT: nothing left to tidy\n")
        if what == "event.sh":
            marked.append(args)
        if what in ("stop-requested.sh", "refactor-triage.sh"):
            return 3, "", ""
        if what == "extract-result.sh":
            return 0, stdin, ""
        said = {"gh": "https://github.com/o/r/pull/77\n", "next-unchecked.sh": STEP + "\n",
                "ledger-steps.sh": STEP + "\n", "refactor-budget.sh": "refactor 0/5\n",
                "refactor-touched.sh": "shared.txt\n"}
        return 0, said.get(what, ""), ""

    monkeypatch.setattr(fused, "run_script", answer)
    code, out, err = run_cli(resume_start, ["12"], cwd=str(tmp_path), env=IDENTITY)
    assert (code, out.splitlines()[-1]) == (1, "stopped at 2 next-pending-refactor.sh exit 0"), out + err
    in_progress = ("CHERRY_PICK_HEAD", "sequencer", "rebase-merge", "rebase-apply")
    assert [name for name in in_progress if (wt / ".git" / name).exists()] == []
    resumed = git(wt, "rev-parse", "HEAD")
    assert git(wt, "log", "-1", "--format=%s") == "one (#12)"
    assert git(wt, "log", "-1", "--format=%H", "--", LEDGER) == resumed
    assert git(wt, "show", "HEAD:" + LEDGER) == plan.strip()
    assert git(wt, "rev-parse", "HEAD^{tree}") == verified[0]

    code, out, err = run_cli(refactor_half, ["12"], cwd=str(tmp_path), env=IDENTITY)

    assert code == 0, out + err
    assert "count=0" in out.splitlines()
    assert "verdict-refactor" not in launched
    assert ("verify-refactor-skipped", "reason=nothing-landed") in marked


@pytest.mark.process("resume-start then refactor-half in-process over real git: a scratch repository whose branch the "
                     "develop-rebase stand-in rebases and repairs, its ledger read by the real "
                     "next-pending-refactor.sh")
def test_6577_a_replayed_refactor_commit_of_a_file_the_repair_deletes_stays_and_is_counted(
        tmp_path, monkeypatch, run_cli):
    fused = importlib.import_module("veri.fused")
    resume_start = importlib.import_module("veri.resume_start")
    refactor_half = importlib.import_module("veri.refactor_half")
    real = fused.run_script
    done_step = "one ⟦criterion 1⟧"
    plan = "# Plan for #12\n\n- [x] %s ⟂ refactor pending\n- [ ] %s\n" % (done_step, STEP)
    wt = new_repo(tmp_path / ".tdd" / "wt" / "12")
    base = commit_all(wt, "base", **{"shared.txt": "base\n", "old.txt": "base\n", ".gitignore": ".tdd/\n"})
    git(wt, "checkout", "-q", "-b", "tdd/12-x")
    (wt / ".tdd").mkdir()
    (wt / LEDGER).write_text(plan)
    (wt / "shared.txt").write_text("the done step's edit\n")
    (wt / "old.txt").write_text("the done step's edit\n")
    git(wt, "add", "shared.txt", "old.txt")
    git(wt, "add", "-f", LEDGER)
    git(wt, "commit", "-q", "-m", "one (#12)")
    green = git(wt, "rev-parse", "HEAD")
    pre = commit_all(wt, "refactor: tidy one (#12)", **{"old.txt": "the done step's edit, tidied\n"})
    git(wt, "checkout", "-q", "main")
    onto = commit_all(wt, "a sibling", **{"shared.txt": "a sibling's edit\n"})
    origin_head_at(wt)
    git(wt, "checkout", "-q", "tdd/12-x")
    for name, text in {
            "preflight": "worktree=%s\nfast_cmd=make unit\ndefault_branch=main\nrun=resume\n"
                         "conflict=shared.txt\npre_rebase_sha=%s\n" % (wt, pre),
            "run-start": "run=resume\nspec=.tdd/issue-12-spec.md\nverify_plan=skip\n",
            "spec.md": "## Acceptance criteria\n\n- [x] first\n- [ ] second\n",
            "green-half": "step=%s\ngreen_sha=%s\ntest_path=tests/test_a.py\n" % (done_step, green),
            "branch-base": base + "\n"}.items():
        (wt / ".tdd" / ("issue-12-" + name)).write_text(text)
    verified = []

    def resolve_and_repair():
        rebase = subprocess.run(["git", "rebase", "-q", onto], cwd=wt, env={**os.environ, **IDENTITY},
                                capture_output=True, text=True, timeout=60)
        conflicted = git(wt, "diff", "--name-only", "--diff-filter=U")
        assert (rebase.returncode, conflicted) == (1, "shared.txt"), rebase.stderr
        (wt / "shared.txt").write_text("a sibling's edit\nthe done step's edit\n")
        git(wt, "add", "shared.txt")
        git(wt, "-c", "core.editor=true", "rebase", "--continue")
        git(wt, "rm", "-q", "old.txt")
        git(wt, "commit", "-q", "-m", "repair the rebase (#12)")
        (wt / ".tdd" / "develop-rebase.out").write_text("REBASE: RESOLVED\n")
        verified.append(git(wt, "rev-parse", "HEAD^{tree}"))

    def answer(name, *args, cwd=None, env=None, stdin=None, **kw):
        what = os.path.basename(name)
        if what in ("git", "next-pending-refactor.sh"):
            return real(name, *args, cwd=cwd, env=env, stdin=stdin, **kw)
        if what == "detach-leaf.sh":
            if args[1] == "develop-rebase":
                resolve_and_repair()
            if args[1] == "develop-refactor":
                (wt / ".tdd" / "develop-refactor.out").write_text("RESULT: nothing left to tidy\n")
            if args[1] == "verdict-refactor":
                (wt / ".tdd" / "verify-refactor.log").write_text("VERDICT: PASS\n")
        if what in ("stop-requested.sh", "refactor-triage.sh"):
            return 3, "", ""
        if what == "extract-result.sh":
            return 0, stdin, ""
        said = {"gh": "https://github.com/o/r/pull/77\n", "next-unchecked.sh": STEP + "\n",
                "ledger-steps.sh": STEP + "\n", "refactor-budget.sh": "refactor 0/5\n",
                "refactor-touched.sh": "shared.txt\n"}
        return 0, said.get(what, ""), ""

    monkeypatch.setattr(fused, "run_script", answer)
    code, out, err = run_cli(resume_start, ["12"], cwd=str(tmp_path), env=IDENTITY)
    assert (code, out.splitlines()[-1]) == (1, "stopped at 2 next-pending-refactor.sh exit 0"), out + err
    in_progress = ("CHERRY_PICK_HEAD", "sequencer", "rebase-merge", "rebase-apply")
    assert [name for name in in_progress if (wt / ".git" / name).exists()] == []
    assert git(wt, "log", "-2", "--format=%s").splitlines() == ["refactor: tidy one (#12)", "one (#12)"]
    assert git(wt, "rev-parse", "HEAD^{tree}") == verified[0]

    code, out, err = run_cli(refactor_half, ["12"], cwd=str(tmp_path), env=IDENTITY)

    assert (code, [line for line in out.splitlines() if line.startswith("stopped at")]) == (0, []), out + err
    assert "count=1" in out.splitlines(), out


@pytest.mark.process("resume-start then refactor-half in-process over real git: a scratch repository whose branch the "
                     "develop-rebase stand-in rebases and repairs, its ledger read by the real "
                     "next-pending-refactor.sh")
def test_6577_a_repair_of_a_non_ascii_file_the_green_commit_created_moves_before_the_green_commit(
        tmp_path, monkeypatch, run_cli):
    fused = importlib.import_module("veri.fused")
    resume_start = importlib.import_module("veri.resume_start")
    refactor_half = importlib.import_module("veri.refactor_half")
    real = fused.run_script
    done_step = "one ⟦criterion 1⟧"
    plan = "# Plan for #12\n\n- [x] %s ⟂ refactor pending\n- [ ] %s\n" % (done_step, STEP)
    wt = new_repo(tmp_path / ".tdd" / "wt" / "12")
    base = commit_all(wt, "base", **{"shared.txt": "base\n", ".gitignore": ".tdd/\n"})
    git(wt, "checkout", "-q", "-b", "tdd/12-x")
    (wt / ".tdd").mkdir()
    (wt / LEDGER).write_text(plan)
    (wt / "shared.txt").write_text("the done step's line\n")
    (wt / "test_né.py").write_text("the done step's case\n")
    git(wt, "add", "shared.txt", "test_né.py")
    git(wt, "add", "-f", LEDGER)
    git(wt, "commit", "-q", "-m", "one (#12)")
    pre = git(wt, "rev-parse", "HEAD")
    git(wt, "checkout", "-q", "main")
    onto = commit_all(wt, "a sibling", **{"shared.txt": "a sibling's line\n"})
    origin_head_at(wt)
    git(wt, "checkout", "-q", "tdd/12-x")
    for name, text in {
            "preflight": "worktree=%s\nfast_cmd=make unit\ndefault_branch=main\nrun=resume\n"
                         "conflict=shared.txt\npre_rebase_sha=%s\n" % (wt, pre),
            "run-start": "run=resume\nspec=.tdd/issue-12-spec.md\nverify_plan=skip\n",
            "spec.md": "## Acceptance criteria\n\n- [x] first\n- [ ] second\n",
            "green-half": "step=%s\ngreen_sha=%s\ntest_path=tests/test_a.py\n" % (done_step, pre),
            "branch-base": base + "\n"}.items():
        (wt / ".tdd" / ("issue-12-" + name)).write_text(text)
    verified, marked = [], []

    def resolve_and_repair():
        rebase = subprocess.run(["git", "rebase", "-q", onto], cwd=wt, env={**os.environ, **IDENTITY},
                                capture_output=True, text=True, timeout=60)
        conflicted = git(wt, "diff", "--name-only", "--diff-filter=U")
        assert (rebase.returncode, conflicted) == (1, "shared.txt"), rebase.stderr
        (wt / "shared.txt").write_text("the done step's line\n")
        git(wt, "add", "shared.txt")
        git(wt, "-c", "core.editor=true", "rebase", "--continue")
        (wt / "test_né.py").write_text("the done step's case, repaired\n")
        git(wt, "add", "test_né.py")
        git(wt, "commit", "-q", "-m", "repair the rebase (#12)")
        (wt / ".tdd" / "develop-rebase.out").write_text("REBASE: RESOLVED\n")
        verified.append(git(wt, "rev-parse", "HEAD^{tree}"))

    def answer(name, *args, cwd=None, env=None, stdin=None, **kw):
        what = os.path.basename(name)
        if what in ("git", "next-pending-refactor.sh"):
            return real(name, *args, cwd=cwd, env=env, stdin=stdin, **kw)
        if what == "detach-leaf.sh":
            if args[1] == "develop-rebase":
                resolve_and_repair()
            if args[1] == "develop-refactor":
                (wt / ".tdd" / "develop-refactor.out").write_text("RESULT: nothing left to tidy\n")
        if what == "event.sh":
            marked.append(args)
        if what in ("stop-requested.sh", "refactor-triage.sh"):
            return 3, "", ""
        if what == "extract-result.sh":
            return 0, stdin, ""
        said = {"gh": "https://github.com/o/r/pull/77\n", "next-unchecked.sh": STEP + "\n",
                "ledger-steps.sh": STEP + "\n", "refactor-budget.sh": "refactor 0/5\n",
                "refactor-touched.sh": "shared.txt\n"}
        return 0, said.get(what, ""), ""

    monkeypatch.setattr(fused, "run_script", answer)
    code, out, err = run_cli(resume_start, ["12"], cwd=str(tmp_path), env=IDENTITY)
    assert (code, out.splitlines()[-1]) == (1, "stopped at 2 next-pending-refactor.sh exit 0"), out + err
    in_progress = ("CHERRY_PICK_HEAD", "sequencer", "rebase-merge", "rebase-apply")
    assert [name for name in in_progress if (wt / ".git" / name).exists()] == []
    resumed = git(wt, "rev-parse", "HEAD")
    assert git(wt, "log", "--format=%s", onto + "..HEAD").splitlines() == ["one (#12)"]
    assert git(wt, "log", "-1", "--format=%H", "--", LEDGER) == resumed
    assert git(wt, "show", "HEAD:" + LEDGER) == plan.strip()
    assert git(wt, "rev-parse", "HEAD^{tree}") == verified[0]

    code, out, err = run_cli(refactor_half, ["12"], cwd=str(tmp_path), env=IDENTITY)

    assert code == 0, out + err
    assert "count=0" in out.splitlines()
    assert ("verify-refactor-skipped", "reason=nothing-landed") in marked


@pytest.mark.process("resume-start then refactor-half in-process over real git: a scratch repository whose branch the "
                     "develop-rebase stand-in rebases and repairs, its ledger read by the real "
                     "next-pending-refactor.sh")
def test_6577_a_repair_of_a_line_a_refactor_commit_moved_into_a_file_it_created_is_not_lost(
        tmp_path, monkeypatch, run_cli):
    fused = importlib.import_module("veri.fused")
    resume_start = importlib.import_module("veri.resume_start")
    refactor_half = importlib.import_module("veri.refactor_half")
    real = fused.run_script
    done_step = "one ⟦criterion 1⟧"
    plan = "# Plan for #12\n\n- [x] %s ⟂ refactor pending\n- [ ] %s\n" % (done_step, STEP)
    wt = new_repo(tmp_path / ".tdd" / "wt" / "12")
    base = commit_all(wt, "base", **{"shared.txt": "base\n", "clash.txt": "base\n", ".gitignore": ".tdd/\n"})
    git(wt, "checkout", "-q", "-b", "tdd/12-x")
    (wt / ".tdd").mkdir()
    (wt / LEDGER).write_text(plan)
    (wt / "shared.txt").write_text("base\nthe done step's first line\nthe done step's second line\n")
    (wt / "clash.txt").write_text("the done step's edit\n")
    git(wt, "add", "shared.txt", "clash.txt")
    git(wt, "add", "-f", LEDGER)
    git(wt, "commit", "-q", "-m", "one (#12)")
    green = git(wt, "rev-parse", "HEAD")
    pre = commit_all(wt, "refactor: tidy one (#12)", **{
        "shared.txt": "base\n", "moved.txt": "the done step's first line\nthe done step's second line\n"})
    git(wt, "checkout", "-q", "main")
    onto = commit_all(wt, "a sibling", **{"clash.txt": "a sibling's edit\n"})
    origin_head_at(wt)
    git(wt, "checkout", "-q", "tdd/12-x")
    for name, text in {
            "preflight": "worktree=%s\nfast_cmd=make unit\ndefault_branch=main\nrun=resume\n"
                         "conflict=clash.txt\npre_rebase_sha=%s\n" % (wt, pre),
            "run-start": "run=resume\nspec=.tdd/issue-12-spec.md\nverify_plan=skip\n",
            "spec.md": "## Acceptance criteria\n\n- [x] first\n- [ ] second\n",
            "green-half": "step=%s\ngreen_sha=%s\ntest_path=tests/test_a.py\n" % (done_step, green),
            "branch-base": base + "\n"}.items():
        (wt / ".tdd" / ("issue-12-" + name)).write_text(text)
    verified = []

    def resolve_and_repair():
        rebase = subprocess.run(["git", "rebase", "-q", onto], cwd=wt, env={**os.environ, **IDENTITY},
                                capture_output=True, text=True, timeout=60)
        conflicted = git(wt, "diff", "--name-only", "--diff-filter=U")
        assert (rebase.returncode, conflicted) == (1, "clash.txt"), rebase.stderr
        (wt / "clash.txt").write_text("a sibling's edit\nthe done step's edit\n")
        git(wt, "add", "clash.txt")
        git(wt, "-c", "core.editor=true", "rebase", "--continue")
        (wt / "moved.txt").write_text("the done step's first line, repaired\nthe done step's second line\n")
        git(wt, "add", "moved.txt")
        git(wt, "commit", "-q", "-m", "repair the rebase (#12)")
        (wt / ".tdd" / "develop-rebase.out").write_text("REBASE: RESOLVED\n")
        verified.append(git(wt, "rev-parse", "HEAD^{tree}"))

    def answer(name, *args, cwd=None, env=None, stdin=None, **kw):
        what = os.path.basename(name)
        if what in ("git", "next-pending-refactor.sh"):
            return real(name, *args, cwd=cwd, env=env, stdin=stdin, **kw)
        if what == "detach-leaf.sh":
            if args[1] == "develop-rebase":
                resolve_and_repair()
            if args[1] == "develop-refactor":
                (wt / ".tdd" / "develop-refactor.out").write_text("RESULT: nothing left to tidy\n")
            if args[1] == "verdict-refactor":
                (wt / ".tdd" / "verify-refactor.log").write_text("VERDICT: PASS\n")
        if what in ("stop-requested.sh", "refactor-triage.sh"):
            return 3, "", ""
        if what == "extract-result.sh":
            return 0, stdin, ""
        said = {"gh": "https://github.com/o/r/pull/77\n", "next-unchecked.sh": STEP + "\n",
                "ledger-steps.sh": STEP + "\n", "refactor-budget.sh": "refactor 0/5\n",
                "refactor-touched.sh": "shared.txt\n"}
        return 0, said.get(what, ""), ""

    monkeypatch.setattr(fused, "run_script", answer)
    code, out, err = run_cli(resume_start, ["12"], cwd=str(tmp_path), env=IDENTITY)
    assert (code, out.splitlines()[-1]) == (1, "stopped at 2 next-pending-refactor.sh exit 0"), out + err
    in_progress = ("CHERRY_PICK_HEAD", "sequencer", "rebase-merge", "rebase-apply")
    assert [name for name in in_progress if (wt / ".git" / name).exists()] == []
    assert git(wt, "log", "--reverse", "--format=%s", onto + "..HEAD").splitlines() == [
        "one (#12)", "refactor: tidy one (#12)"]
    assert git(wt, "rev-parse", "HEAD^{tree}") == verified[0]

    code, out, err = run_cli(refactor_half, ["12"], cwd=str(tmp_path), env=IDENTITY)

    assert (code, [line for line in out.splitlines() if line.startswith("stopped at")]) == (0, []), out + err
    assert "count=1" in out.splitlines(), out


@pytest.mark.process("resume-start then refactor-half in-process over real git: a scratch repository whose branch the "
                     "develop-rebase stand-in rebases, repairing inside a replayed refactor commit, its ledger read by "
                     "the real next-pending-refactor.sh")
def test_6577_a_pending_refactor_keeps_the_green_tick_as_the_ledgers_last_commit_when_the_repair_is_inside_its_commit(
        tmp_path, monkeypatch, run_cli):
    fused = importlib.import_module("veri.fused")
    resume_start = importlib.import_module("veri.resume_start")
    refactor_half = importlib.import_module("veri.refactor_half")
    real = fused.run_script
    done_step = "one ⟦criterion 1⟧"
    plan = "# Plan for #12\n\n- [x] %s ⟂ refactor pending\n- [ ] %s\n" % (done_step, STEP)
    wt = new_repo(tmp_path / ".tdd" / "wt" / "12")
    base = commit_all(wt, "base", **{"shared.txt": "base\n", ".gitignore": ".tdd/\n"})
    git(wt, "checkout", "-q", "-b", "tdd/12-x")
    (wt / ".tdd").mkdir()
    (wt / LEDGER).write_text(plan)
    (wt / "done.txt").write_text("the done step's edit\n")
    git(wt, "add", "done.txt")
    git(wt, "add", "-f", LEDGER)
    git(wt, "commit", "-q", "-m", "one (#12)")
    green = git(wt, "rev-parse", "HEAD")
    pre = commit_all(wt, "refactor: tidy one (#12)", **{"shared.txt": "the refactor's edit\n"})
    git(wt, "checkout", "-q", "main")
    onto = commit_all(wt, "a sibling", **{"shared.txt": "a sibling's edit\n"})
    origin_head_at(wt)
    git(wt, "checkout", "-q", "tdd/12-x")
    for name, text in {
            "preflight": "worktree=%s\nfast_cmd=make unit\ndefault_branch=main\nrun=resume\n"
                         "conflict=shared.txt\npre_rebase_sha=%s\n" % (wt, pre),
            "run-start": "run=resume\nspec=.tdd/issue-12-spec.md\nverify_plan=skip\n",
            "spec.md": "## Acceptance criteria\n\n- [x] first\n- [ ] second\n",
            "green-half": "step=%s\ngreen_sha=%s\ntest_path=tests/test_a.py\n" % (done_step, green),
            "branch-base": base + "\n"}.items():
        (wt / ".tdd" / ("issue-12-" + name)).write_text(text)
    launched, left = {}, []

    def resolve_and_repair():
        rebase = subprocess.run(["git", "rebase", "-q", onto], cwd=wt, env={**os.environ, **IDENTITY},
                                capture_output=True, text=True, timeout=60)
        conflicted = git(wt, "diff", "--name-only", "--diff-filter=U")
        assert (rebase.returncode, conflicted) == (1, "shared.txt"), rebase.stderr
        (wt / "shared.txt").write_text("a sibling's edit\nthe refactor's edit\n")
        (wt / "caller.txt").write_text("the rebase's repair\n")
        git(wt, "add", "shared.txt", "caller.txt")
        git(wt, "-c", "core.editor=true", "rebase", "--continue")
        (wt / ".tdd" / "develop-rebase.out").write_text("REBASE: RESOLVED\n")
        left.append(git(wt, "rev-parse", "HEAD"))

    def answer(name, *args, cwd=None, env=None, stdin=None, **kw):
        what = os.path.basename(name)
        if what in ("git", "next-pending-refactor.sh"):
            return real(name, *args, cwd=cwd, env=env, stdin=stdin, **kw)
        if what == "detach-leaf.sh":
            launched[args[1]] = args
            if args[1] == "develop-rebase":
                resolve_and_repair()
            if args[1] == "develop-refactor":
                (wt / ".tdd" / "develop-refactor.out").write_text("RESULT: nothing left to tidy\n")
            if args[1] == "verdict-refactor":
                (wt / ".tdd" / "verify-refactor.log").write_text("VERDICT: PASS\n")
        if what in ("stop-requested.sh", "refactor-triage.sh"):
            return 3, "", ""
        if what == "extract-result.sh":
            return 0, stdin, ""
        said = {"gh": "https://github.com/o/r/pull/77\n", "next-unchecked.sh": STEP + "\n",
                "ledger-steps.sh": STEP + "\n", "refactor-budget.sh": "refactor 0/5\n",
                "refactor-touched.sh": "shared.txt\n"}
        return 0, said.get(what, ""), ""

    monkeypatch.setattr(fused, "run_script", answer)
    code, out, err = run_cli(resume_start, ["12"], cwd=str(tmp_path), env=IDENTITY)
    assert (code, out.splitlines()[-1]) == (1, "stopped at 2 next-pending-refactor.sh exit 0"), out + err
    assert git(wt, "log", "-1", "--format=%s", "--", LEDGER) == "one (#12)"
    assert git(wt, "rev-parse", "HEAD") == left[0]

    code, out, err = run_cli(refactor_half, ["12"], cwd=str(tmp_path), env=IDENTITY)

    assert (code, [line for line in out.splitlines() if line.startswith("stopped at")]) == (0, []), out + err
    assert "count=1" in out.splitlines(), out
    judged = launched["verdict-refactor"][-1] + "..HEAD"
    assert git(wt, "log", "--format=%s", judged).splitlines() == ["refactor: tidy one (#12)"]


@pytest.mark.process("resume-start then refactor-half in-process over real git: a scratch repository whose branch the "
                     "develop-rebase stand-in rebases and repairs, its ledger read by the real "
                     "next-pending-refactor.sh")
def test_6577_a_repair_of_a_line_a_non_last_replayed_refactor_commit_changed_goes_into_the_green_commit(
        tmp_path, monkeypatch, run_cli):
    fused = importlib.import_module("veri.fused")
    resume_start = importlib.import_module("veri.resume_start")
    refactor_half = importlib.import_module("veri.refactor_half")
    real = fused.run_script
    done_step = "one ⟦criterion 1⟧"
    plan = "# Plan for #12\n\n- [x] %s ⟂ refactor pending\n- [ ] %s\n" % (done_step, STEP)

    def lines(second, eleventh):
        return "".join("%s\n" % line for line in ["l1", second, *("l%d" % i for i in range(3, 11)), eleventh, "l12"])

    wt = new_repo(tmp_path / ".tdd" / "wt" / "12")
    base = commit_all(wt, "base", **{"shared.txt": lines("l2", "l11"), "clash.txt": "base\n", ".gitignore": ".tdd/\n"})
    git(wt, "checkout", "-q", "-b", "tdd/12-x")
    (wt / ".tdd").mkdir()
    (wt / LEDGER).write_text(plan)
    (wt / "shared.txt").write_text(lines("the done step's second line", "the done step's eleventh line"))
    (wt / "clash.txt").write_text("the done step's edit\n")
    git(wt, "add", "shared.txt", "clash.txt")
    git(wt, "add", "-f", LEDGER)
    git(wt, "commit", "-q", "-m", "one (#12)")
    green = git(wt, "rev-parse", "HEAD")
    commit_all(wt, "refactor: tidy one (#12)",
               **{"shared.txt": lines("the second line, tidied", "the eleventh line, tidied")})
    pre = commit_all(wt, "refactor: tidy two (#12)", **{"tidied_two.txt": "the refactor's second edit\n"})
    git(wt, "checkout", "-q", "main")
    onto = commit_all(wt, "a sibling", **{"clash.txt": "a sibling's edit\n"})
    origin_head_at(wt)
    git(wt, "checkout", "-q", "tdd/12-x")
    for name, text in {
            "preflight": "worktree=%s\nfast_cmd=make unit\ndefault_branch=main\nrun=resume\n"
                         "conflict=clash.txt\npre_rebase_sha=%s\n" % (wt, pre),
            "run-start": "run=resume\nspec=.tdd/issue-12-spec.md\nverify_plan=skip\n",
            "spec.md": "## Acceptance criteria\n\n- [x] first\n- [ ] second\n",
            "green-half": "step=%s\ngreen_sha=%s\ntest_path=tests/test_a.py\n" % (done_step, green),
            "branch-base": base + "\n"}.items():
        (wt / ".tdd" / ("issue-12-" + name)).write_text(text)
    launched, verified = {}, []

    def resolve_and_repair():
        rebase = subprocess.run(["git", "rebase", "-q", onto], cwd=wt, env={**os.environ, **IDENTITY},
                                capture_output=True, text=True, timeout=60)
        conflicted = git(wt, "diff", "--name-only", "--diff-filter=U")
        assert (rebase.returncode, conflicted) == (1, "clash.txt"), rebase.stderr
        (wt / "clash.txt").write_text("a sibling's edit\nthe done step's edit\n")
        git(wt, "add", "clash.txt")
        git(wt, "-c", "core.editor=true", "rebase", "--continue")
        (wt / "shared.txt").write_text(lines("the second line, repaired", "the eleventh line, tidied"))
        (wt / "repair.txt").write_text("the rebase's repair\n")
        git(wt, "add", "shared.txt", "repair.txt")
        git(wt, "commit", "-q", "-m", "repair the rebase (#12)")
        (wt / ".tdd" / "develop-rebase.out").write_text("REBASE: RESOLVED\n")
        verified.append(git(wt, "rev-parse", "HEAD^{tree}"))

    def answer(name, *args, cwd=None, env=None, stdin=None, **kw):
        what = os.path.basename(name)
        if what in ("git", "next-pending-refactor.sh"):
            return real(name, *args, cwd=cwd, env=env, stdin=stdin, **kw)
        if what == "detach-leaf.sh":
            launched[args[1]] = args
            if args[1] == "develop-rebase":
                resolve_and_repair()
            if args[1] == "develop-refactor":
                (wt / ".tdd" / "develop-refactor.out").write_text("RESULT: nothing left to tidy\n")
            if args[1] == "verdict-refactor":
                (wt / ".tdd" / "verify-refactor.log").write_text("VERDICT: PASS\n")
        if what in ("stop-requested.sh", "refactor-triage.sh"):
            return 3, "", ""
        if what == "extract-result.sh":
            return 0, stdin, ""
        said = {"gh": "https://github.com/o/r/pull/77\n", "next-unchecked.sh": STEP + "\n",
                "ledger-steps.sh": STEP + "\n", "refactor-budget.sh": "refactor 0/5\n",
                "refactor-touched.sh": "shared.txt\n"}
        return 0, said.get(what, ""), ""

    monkeypatch.setattr(fused, "run_script", answer)
    code, out, err = run_cli(resume_start, ["12"], cwd=str(tmp_path), env=IDENTITY)
    assert (code, out.splitlines()[-1]) == (1, "stopped at 2 next-pending-refactor.sh exit 0"), out + err
    assert git(wt, "rev-parse", "HEAD^{tree}") == verified[0]

    code, out, err = run_cli(refactor_half, ["12"], cwd=str(tmp_path), env=IDENTITY)

    assert (code, [line for line in out.splitlines() if line.startswith("stopped at")]) == (0, []), out + err
    judged = launched["verdict-refactor"][-1] + "..HEAD"
    assert git(wt, "log", "--reverse", "--format=%s", judged).splitlines() == [
        "refactor: tidy one (#12)", "refactor: tidy two (#12)"]
    assert git(wt, "show", "HEAD~2:shared.txt") == lines("the second line, repaired",
                                                         "the done step's eleventh line").strip()
    assert [line for line in git(wt, "diff", "HEAD~2", "HEAD~1").splitlines()
            if line.startswith(("+", "-")) and not line.startswith(("+++", "---"))] == [
        "-the done step's eleventh line", "+the eleventh line, tidied"]
    assert git(wt, "diff", "--name-only", "HEAD~1", "HEAD") == "tidied_two.txt"


@pytest.mark.process("resume-start in-process over real git: a scratch repository whose branch the develop-rebase "
                     "stand-in rebases and repairs, its ledger read by the real next-pending-refactor.sh")
def test_6577_a_repair_whose_move_conflicts_continues_the_rebase_with_no_editor_when_git_editor_is_unset(
        tmp_path, monkeypatch, run_cli):
    fused = importlib.import_module("veri.fused")
    resume_start = importlib.import_module("veri.resume_start")
    real = fused.run_script
    done_step = "one ⟦criterion 1⟧"
    plan = "# Plan for #12\n\n- [x] %s ⟂ refactor pending\n- [ ] %s\n" % (done_step, STEP)
    wt = new_repo(tmp_path / ".tdd" / "wt" / "12")
    base = commit_all(wt, "base", **{"shared.txt": "base\n", "old.txt": "base\n", ".gitignore": ".tdd/\n"})
    git(wt, "checkout", "-q", "-b", "tdd/12-x")
    (wt / ".tdd").mkdir()
    (wt / LEDGER).write_text(plan)
    (wt / "shared.txt").write_text("the done step's edit\n")
    (wt / "old.txt").write_text("the done step's edit\n")
    git(wt, "add", "shared.txt", "old.txt")
    git(wt, "add", "-f", LEDGER)
    git(wt, "commit", "-q", "-m", "one (#12)")
    pre = git(wt, "rev-parse", "HEAD")
    git(wt, "checkout", "-q", "main")
    onto = commit_all(wt, "a sibling", **{"shared.txt": "a sibling's edit\n"})
    origin_head_at(wt)
    git(wt, "checkout", "-q", "tdd/12-x")
    for name, text in {
            "preflight": "worktree=%s\nfast_cmd=make unit\ndefault_branch=main\nrun=resume\n"
                         "conflict=shared.txt\npre_rebase_sha=%s\n" % (wt, pre),
            "run-start": "run=resume\nspec=.tdd/issue-12-spec.md\nverify_plan=skip\n",
            "spec.md": "## Acceptance criteria\n\n- [x] first\n- [ ] second\n",
            "green-half": "step=%s\ngreen_sha=%s\ntest_path=tests/test_a.py\n" % (done_step, pre),
            "branch-base": base + "\n"}.items():
        (wt / ".tdd" / ("issue-12-" + name)).write_text(text)
    verified = []

    def resolve_and_repair():
        rebase = subprocess.run(["git", "rebase", "-q", onto], cwd=wt, env={**os.environ, **IDENTITY},
                                capture_output=True, text=True, timeout=60)
        conflicted = git(wt, "diff", "--name-only", "--diff-filter=U")
        assert (rebase.returncode, conflicted) == (1, "shared.txt"), rebase.stderr
        (wt / "shared.txt").write_text("a sibling's edit\nthe done step's edit\n")
        git(wt, "add", "shared.txt")
        git(wt, "-c", "core.editor=true", "rebase", "--continue")
        git(wt, "rm", "-q", "old.txt")
        git(wt, "commit", "-q", "-m", "repair the rebase (#12)")
        (wt / ".tdd" / "develop-rebase.out").write_text("REBASE: RESOLVED\n")
        verified.append(git(wt, "rev-parse", "HEAD^{tree}"))

    def answer(name, *args, cwd=None, env=None, stdin=None, **kw):
        what = os.path.basename(name)
        if what in ("git", "next-pending-refactor.sh"):
            return real(name, *args, cwd=cwd, env=env, stdin=stdin, **kw)
        if what == "detach-leaf.sh" and args[1] == "develop-rebase":
            resolve_and_repair()
        if what == "stop-requested.sh":
            return 3, "", ""
        if what == "extract-result.sh":
            return 0, stdin, ""
        said = {"gh": "https://github.com/o/r/pull/77\n", "next-unchecked.sh": STEP + "\n",
                "ledger-steps.sh": STEP + "\n"}
        return 0, said.get(what, ""), ""

    monkeypatch.setattr(fused, "run_script", answer)
    for name in ("EDITOR", "VISUAL"):
        monkeypatch.delenv(name, raising=False)
    env = {name: value for name, value in IDENTITY.items() if name != "GIT_EDITOR"}
    env.update(TERM="dumb", GIT_CONFIG_GLOBAL=os.devnull, GIT_CONFIG_NOSYSTEM="1")

    code, out, err = run_cli(resume_start, ["12"], cwd=str(tmp_path), env=env)

    assert (code, out.splitlines()[-1]) == (1, "stopped at 2 next-pending-refactor.sh exit 0"), out + err
    assert git(wt, "rev-parse", "HEAD^{tree}") == verified[0]


@pytest.mark.process("resume-start in-process over real git: a scratch repository whose branch the develop-rebase "
                     "stand-in rebases and repairs, its ledger read by the real next-pending-refactor.sh")
def test_6577_a_content_conflict_between_the_green_commit_and_the_moved_repair_is_resolved_for_the_repair(
        tmp_path, monkeypatch, run_cli):
    fused = importlib.import_module("veri.fused")
    resume_start = importlib.import_module("veri.resume_start")
    real = fused.run_script
    done_step = "one ⟦criterion 1⟧"
    plan = "# Plan for #12\n\n- [x] %s ⟂ refactor pending\n- [ ] %s\n" % (done_step, STEP)

    def lines(third_to_ninth):
        return "".join("%s\n" % line for line in ["l1", "l2", *third_to_ninth, "l10"])

    original = ["l%d" % i for i in range(3, 10)]
    written = ["green %d" % i for i in range(3, 10)]
    tidied = written[:2] + original[2:5] + written[5:]
    repaired = tidied[:3] + ["repaired 6"] + tidied[4:]
    wt = new_repo(tmp_path / ".tdd" / "wt" / "12")
    base = commit_all(wt, "base", **{"shared.txt": lines(original), "clash.txt": "base\n", ".gitignore": ".tdd/\n"})
    git(wt, "checkout", "-q", "-b", "tdd/12-x")
    (wt / ".tdd").mkdir()
    (wt / LEDGER).write_text(plan)
    (wt / "shared.txt").write_text(lines(written))
    (wt / "clash.txt").write_text("the done step's edit\n")
    git(wt, "add", "shared.txt", "clash.txt")
    git(wt, "add", "-f", LEDGER)
    git(wt, "commit", "-q", "-m", "one (#12)")
    green = git(wt, "rev-parse", "HEAD")
    pre = commit_all(wt, "refactor: tidy one (#12)", **{"shared.txt": lines(tidied)})
    git(wt, "checkout", "-q", "main")
    onto = commit_all(wt, "a sibling", **{"clash.txt": "a sibling's edit\n"})
    origin_head_at(wt)
    git(wt, "checkout", "-q", "tdd/12-x")
    for name, text in {
            "preflight": "worktree=%s\nfast_cmd=make unit\ndefault_branch=main\nrun=resume\n"
                         "conflict=clash.txt\npre_rebase_sha=%s\n" % (wt, pre),
            "run-start": "run=resume\nspec=.tdd/issue-12-spec.md\nverify_plan=skip\n",
            "spec.md": "## Acceptance criteria\n\n- [x] first\n- [ ] second\n",
            "green-half": "step=%s\ngreen_sha=%s\ntest_path=tests/test_a.py\n" % (done_step, green),
            "branch-base": base + "\n"}.items():
        (wt / ".tdd" / ("issue-12-" + name)).write_text(text)
    verified = []

    def resolve_and_repair():
        rebase = subprocess.run(["git", "rebase", "-q", onto], cwd=wt, env={**os.environ, **IDENTITY},
                                capture_output=True, text=True, timeout=60)
        conflicted = git(wt, "diff", "--name-only", "--diff-filter=U")
        assert (rebase.returncode, conflicted) == (1, "clash.txt"), rebase.stderr
        (wt / "clash.txt").write_text("a sibling's edit\nthe done step's edit\n")
        git(wt, "add", "clash.txt")
        git(wt, "-c", "core.editor=true", "rebase", "--continue")
        (wt / "shared.txt").write_text(lines(repaired))
        git(wt, "add", "shared.txt")
        git(wt, "commit", "-q", "-m", "repair the rebase (#12)")
        (wt / ".tdd" / "develop-rebase.out").write_text("REBASE: RESOLVED\n")
        verified.append(git(wt, "rev-parse", "HEAD^{tree}"))

    def answer(name, *args, cwd=None, env=None, stdin=None, **kw):
        what = os.path.basename(name)
        if what in ("git", "next-pending-refactor.sh"):
            return real(name, *args, cwd=cwd, env=env, stdin=stdin, **kw)
        if what == "detach-leaf.sh" and args[1] == "develop-rebase":
            resolve_and_repair()
        if what == "stop-requested.sh":
            return 3, "", ""
        if what == "extract-result.sh":
            return 0, stdin, ""
        said = {"gh": "https://github.com/o/r/pull/77\n", "next-unchecked.sh": STEP + "\n",
                "ledger-steps.sh": STEP + "\n"}
        return 0, said.get(what, ""), ""

    monkeypatch.setattr(fused, "run_script", answer)

    code, out, err = run_cli(resume_start, ["12"], cwd=str(tmp_path), env=IDENTITY)

    assert (code, out.splitlines()[-1]) == (1, "stopped at 2 next-pending-refactor.sh exit 0"), out + err
    moved = git(wt, "log", "-1", "--format=%H", "--grep=^one (#12)$")
    assert git(wt, "show", moved + ":shared.txt") == lines(original[:3] + ["repaired 6"] + original[4:]).strip()
    assert git(wt, "rev-parse", "HEAD^{tree}") == verified[0]
