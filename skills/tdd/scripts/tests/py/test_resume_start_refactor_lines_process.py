"""Cases for resume-start.sh (#6577) that start a real process: a repair of a line a refactor commit also changed."""
import importlib
import os
import subprocess

import pytest

from repo_builder import commit_all, git, new_repo, origin_head_at
from resume_start_process_support import IDENTITY, LEDGER, STEP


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
