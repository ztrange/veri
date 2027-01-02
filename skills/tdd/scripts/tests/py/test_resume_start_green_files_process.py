"""Cases for resume-start.sh (#6577) that start a real process: a repair of a file the green commit created,
modified or deleted."""
import importlib
import os
import subprocess

import pytest

from repo_builder import commit_all, git, new_repo, origin_head_at
from resume_start_process_support import IDENTITY, LEDGER, STEP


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
