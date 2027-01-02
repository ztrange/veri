"""Cases for resume-start.sh (#6476) that start a real process: what a revise-rebase leaf leaves is committed
before the next verify."""
import importlib
import os
import subprocess

import pytest

from repo_builder import commit_all, git, new_repo, origin_head_at
from resume_start_process_support import IDENTITY, LEDGER, PLAN, STEP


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
