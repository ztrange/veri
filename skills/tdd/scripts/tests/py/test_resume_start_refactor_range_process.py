"""Cases for resume-start.sh (#6577) that start a real process: the pending refactor's range after a carried rebase."""
import importlib
import os
import subprocess

import pytest

from repo_builder import commit_all, git, new_repo, origin_head_at
from resume_start_process_support import IDENTITY, LEDGER, STEP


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
