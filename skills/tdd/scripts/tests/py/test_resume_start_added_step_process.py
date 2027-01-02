"""Cases for resume-start.sh (#6484) that start a real process: the step a reject adds, and cases that pass
check-earlier after a rebase."""
import importlib
import os
import subprocess

import pytest

from repo_builder import commit_all, git, new_repo, origin_head_at
from resume_start_process_support import IDENTITY, LEDGER, PLAN, STEP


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
