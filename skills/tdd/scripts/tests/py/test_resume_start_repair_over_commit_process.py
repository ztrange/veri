"""Cases for resume-start.sh (#6371) that start a real process: the diff-checked step's diff when a verified
rebase repair lands over another commit."""
import importlib
import os
import subprocess

import pytest

from repo_builder import commit_all, git, new_repo, origin_head_at
from resume_start_process_support import IDENTITY, LEDGER, PLAN, STEP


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
