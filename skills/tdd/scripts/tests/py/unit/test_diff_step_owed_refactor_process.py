"""Cases for diff-step.sh on an ⟦owed-refactor⟧ step (PRD 061.1, #6234) that start a real process."""
import importlib
import os

import pytest

import repo_builder

CANDIDATE = ("Duplicated Code: the sum is written twice — `src/calc.py` and `total.py` each loop over `items`, "
             "so a `Summer` class would also do")
NAMED = "Duplicated Code: the sum is written twice — in src/calc.py, total.py"
STEP = ("apply the refactoring the structural pass left: %s; behaviour stays unchanged and no test assertion changes "
        "⟦owed-refactor⟧ ⟦diff-checked⟧ ⟦criterion 2⟧")


@pytest.mark.process("diff-step's git calls in a repository built by repo_builder, and refactor-owed.sh")
def test_6234_an_owed_refactor_step_names_its_own_candidate_when_a_shorter_owed_row_comes_first(
        tmp_path, monkeypatch, run_cli):
    fused = importlib.import_module("veri.fused")
    diff_step = importlib.import_module("veri.diff_step")
    real = fused.run_script
    wt = repo_builder.new_repo(tmp_path / ".tdd" / "wt" / "12")
    repo_builder.git(wt, "config", "user.name", "veri")
    repo_builder.git(wt, "config", "user.email", "veri@example.test")
    rule = importlib.import_module("veri.ensure_run_state_ignored").RULE
    (wt / ".tdd").mkdir()
    (wt / "src").mkdir()
    (wt / ".tdd" / "issue-12.md").write_text("# Plan for #12\n\n- [ ] %s\n" % (STEP % CANDIDATE))
    shorter = CANDIDATE.partition(" — ")[0]
    (wt / ".tdd" / "issue-12-refactor-owed.md").write_text(
        "not-done | transform-rejected | %s\nnot-done | transform-rejected | %s\n" % (shorter, CANDIDATE))
    base = repo_builder.commit_all(wt, "plan", **{"src__calc.py": "A = 1\n", "src__total.py": "B = 2\n",
                                                  ".gitignore": "".join(line + "\n" for line in rule)})
    (wt / ".tdd" / "issue-12-preflight").write_text("worktree=%s\nfast_cmd=make unit\n" % wt)
    (wt / ".tdd" / "issue-12-branch-base").write_text(base + "\n")
    (wt / ".tdd" / "issue-12-spec.md").write_text("# spec\n")
    handed = []

    def answer(name, *args, cwd=None, env=None, **kw):
        script = os.path.basename(name)
        if script in ("git", "refactor-owed.sh"):
            return real(name, *args, cwd=cwd, env=env, **kw)
        if script == "detach-leaf.sh" and args[1] == "develop-diff":
            (wt / ".tdd" / "develop-diff.out").write_text("SUITE: make unit 1 passed\n")
            repo_builder.commit_all(wt, "refactor: sum once (#12)", **{"src__calc.py": "A = 2\n"})
        if script == "detach-leaf.sh" and args[1] == "verdict-diff":
            handed.append(args[args.index("--step") + 1])
        if script == "wait-leaf.sh" and args[0] == "verdict-diff":
            return 3, "", ""
        return {"stop-requested.sh": (3, ""), "diff-leaf-deviation.sh": (3, "")}.get(script, (0, "")) + ("",)

    monkeypatch.setattr(fused, "run_script", answer)
    code, out, err = run_cli(diff_step, ["12"], cwd=str(tmp_path))

    assert code == 3, out + err
    assert handed == [STEP % NAMED]


@pytest.mark.process("diff-step's and step-tick's git calls in a repository built by repo_builder, refactor-owed.sh "
                     "and tick-ledger.sh")
def test_6234_a_passed_owed_refactor_step_commits_the_candidate_recorded_applied_with_the_leafs_commit_in_the_tick(
        tmp_path, monkeypatch, run_cli):
    fused = importlib.import_module("veri.fused")
    diff_step = importlib.import_module("veri.diff_step")
    step_tick = importlib.import_module("veri.step_tick")
    real = fused.run_script
    wt = repo_builder.new_repo(tmp_path / ".tdd" / "wt" / "12")
    repo_builder.git(wt, "config", "user.name", "veri")
    repo_builder.git(wt, "config", "user.email", "veri@example.test")
    rule = importlib.import_module("veri.ensure_run_state_ignored").RULE
    (wt / ".tdd").mkdir()
    (wt / "src").mkdir()
    (wt / ".tdd" / "issue-12.md").write_text("# Plan for #12\n\n- [ ] %s\n" % (STEP % CANDIDATE))
    (wt / ".tdd" / "issue-12-refactor-owed.md").write_text("not-done | transform-rejected | %s\n" % CANDIDATE)
    base = repo_builder.commit_all(wt, "plan", **{"src__calc.py": "A = 1\n", "src__total.py": "B = 2\n",
                                                  ".gitignore": "".join(line + "\n" for line in rule)})
    (wt / ".tdd" / "issue-12-preflight").write_text("worktree=%s\nfast_cmd=make unit\n" % wt)
    (wt / ".tdd" / "issue-12-branch-base").write_text(base + "\n")
    (wt / ".tdd" / "issue-12-spec.md").write_text("# spec\n")
    leaf = []

    def answer(name, *args, cwd=None, env=None, **kw):
        script = os.path.basename(name)
        if script in ("git", "refactor-owed.sh", "tick-ledger.sh"):
            return real(name, *args, cwd=cwd, env=env, **kw)
        if script == "step-tick.sh":
            return step_tick.main(list(args)), "", ""
        if script == "detach-leaf.sh" and args[1] == "develop-diff":
            (wt / ".tdd" / "develop-diff.out").write_text("SUITE: make unit 1 passed\n")
            leaf.append(repo_builder.commit_all(wt, "refactor: sum once (#12)", **{"src__calc.py": "A = 2\n"}))
        nothing = ("stop-requested.sh", "diff-leaf-deviation.sh", "criterion-finished.sh", "next-unchecked.sh")
        return 3 if script in nothing else 0, "", ""

    monkeypatch.setattr(fused, "run_script", answer)
    code, out, err = run_cli(diff_step, ["12"], cwd=str(tmp_path))

    assert code == 0, out + err
    owed = repo_builder.git(wt, "show", "HEAD:.tdd/issue-12-refactor-owed.md").strip()
    sha = repo_builder.git(wt, "log", "-1", "--format=%h", leaf[0]).strip()
    mark, recorded, row = (owed.split(" | ", 2) + ["", ""])[:3]
    assert (mark, leaf[0].startswith(recorded), recorded.startswith(sha), row) == (
        "applied", True, True, CANDIDATE + "\trefactor: sum once (#12)"), owed
    assert repo_builder.git(wt, "rev-parse", "HEAD~1").strip() == leaf[0]
    assert repo_builder.git(wt, "diff", "--name-only", "HEAD~1", "HEAD").split() == [
        ".tdd/issue-12-refactor-owed.md", ".tdd/issue-12.md"]
    assert "- [x] apply the refactoring" in repo_builder.git(wt, "show", "HEAD:.tdd/issue-12.md")


@pytest.mark.process("diff-step's and step-tick's git calls in a repository built by repo_builder, refactor-owed.sh "
                     "and tick-ledger.sh")
def test_6234_with_diff_switched_off_an_owed_refactor_step_whose_leaf_committed_is_recorded_applied_and_ticked(
        tmp_path, monkeypatch, run_cli):
    fused = importlib.import_module("veri.fused")
    diff_step = importlib.import_module("veri.diff_step")
    step_tick = importlib.import_module("veri.step_tick")
    real = fused.run_script
    wt = repo_builder.new_repo(tmp_path / ".tdd" / "wt" / "12")
    repo_builder.git(wt, "config", "user.name", "veri")
    repo_builder.git(wt, "config", "user.email", "veri@example.test")
    rule = importlib.import_module("veri.ensure_run_state_ignored").RULE
    (wt / ".tdd").mkdir()
    (wt / "src").mkdir()
    (wt / ".tdd" / "issue-12.md").write_text("# Plan for #12\n\n- [ ] %s\n" % (STEP % CANDIDATE))
    (wt / ".tdd" / "issue-12-refactor-owed.md").write_text("not-done | transform-rejected | %s\n" % CANDIDATE)
    base = repo_builder.commit_all(wt, "plan", **{"src__calc.py": "A = 1\n", "src__total.py": "B = 2\n",
                                                  ".gitignore": "".join(line + "\n" for line in rule)})
    (wt / ".tdd" / "issue-12-preflight").write_text("worktree=%s\nfast_cmd=make unit\n" % wt)
    (wt / ".tdd" / "issue-12-branch-base").write_text(base + "\n")
    (wt / ".tdd" / "issue-12-spec.md").write_text("# spec\n")
    (wt / ".tdd" / "issue-12-skip-verify").write_text("diff\n")
    leaf, launched = [], []

    def answer(name, *args, cwd=None, env=None, **kw):
        script = os.path.basename(name)
        if script in ("git", "refactor-owed.sh", "tick-ledger.sh"):
            return real(name, *args, cwd=cwd, env=env, **kw)
        if script == "step-tick.sh":
            return step_tick.main(list(args)), "", ""
        if script == "detach-leaf.sh":
            launched.append(args[1])
            (wt / ".tdd" / "develop-diff.out").write_text("SUITE: make unit 1 passed\n")
            leaf.append(repo_builder.commit_all(wt, "refactor: sum once (#12)", **{"src__calc.py": "A = 2\n"}))
        nothing = ("stop-requested.sh", "diff-leaf-deviation.sh", "criterion-finished.sh", "next-unchecked.sh")
        return 3 if script in nothing else 0, "", ""

    monkeypatch.setattr(fused, "run_script", answer)
    code, out, err = run_cli(diff_step, ["12"], cwd=str(tmp_path))

    assert code == 0, out + err
    assert launched == ["develop-diff"]
    owed = repo_builder.git(wt, "show", "HEAD:.tdd/issue-12-refactor-owed.md").strip()
    mark, recorded, row = (owed.split(" | ", 2) + ["", ""])[:3]
    assert (mark, bool(recorded) and leaf[0].startswith(recorded), row) == (
        "applied", True, CANDIDATE + "\trefactor: sum once (#12)"), owed
    assert "- [x] apply the refactoring" in repo_builder.git(wt, "show", "HEAD:.tdd/issue-12.md")


@pytest.mark.process("diff-step's and step-tick's git calls in a repository built by repo_builder, refactor-owed.sh "
                     "and tick-ledger.sh")
def test_6234_a_rejected_owed_refactor_step_is_undone_recorded_step_failed_and_ticked_with_no_revise(
        tmp_path, monkeypatch, run_cli):
    fused = importlib.import_module("veri.fused")
    diff_step = importlib.import_module("veri.diff_step")
    step_tick = importlib.import_module("veri.step_tick")
    real = fused.run_script
    wt = repo_builder.new_repo(tmp_path / ".tdd" / "wt" / "12")
    repo_builder.git(wt, "config", "user.name", "veri")
    repo_builder.git(wt, "config", "user.email", "veri@example.test")
    rule = importlib.import_module("veri.ensure_run_state_ignored").RULE
    (wt / ".tdd").mkdir()
    (wt / "src").mkdir()
    (wt / ".tdd" / "issue-12.md").write_text("# Plan for #12\n\n- [ ] %s\n" % (STEP % CANDIDATE))
    (wt / ".tdd" / "issue-12-refactor-owed.md").write_text("not-done | transform-rejected | %s\n" % CANDIDATE)
    base = repo_builder.commit_all(wt, "plan", **{"src__calc.py": "A = 1\n", "src__total.py": "B = 2\n",
                                                  ".gitignore": "".join(line + "\n" for line in rule)})
    (wt / ".tdd" / "issue-12-preflight").write_text("worktree=%s\nfast_cmd=make unit\n" % wt)
    (wt / ".tdd" / "issue-12-branch-base").write_text(base + "\n")
    (wt / ".tdd" / "issue-12-spec.md").write_text("# spec\n")
    events = []

    def answer(name, *args, cwd=None, env=None, **kw):
        script = os.path.basename(name)
        if script in ("git", "refactor-owed.sh", "tick-ledger.sh"):
            return real(name, *args, cwd=cwd, env=env, **kw)
        if script == "step-tick.sh":
            return step_tick.main(list(args)), "", ""
        if script == "event.sh":
            events.append(args[0])
        if script == "detach-leaf.sh" and args[1] == "develop-diff":
            (wt / ".tdd" / "develop-diff.out").write_text("SUITE: make unit 1 passed\n")
            repo_builder.commit_all(wt, "refactor: sum once (#12)", **{"src__calc.py": "A = 2\n"})
        if script == "wait-leaf.sh" and args[0] == "verdict-diff":
            return 1, "", ""
        nothing = ("stop-requested.sh", "diff-leaf-deviation.sh", "criterion-finished.sh", "next-unchecked.sh")
        return 3 if script in nothing else 0, "", ""

    monkeypatch.setattr(fused, "run_script", answer)
    code, out, err = run_cli(diff_step, ["12"], cwd=str(tmp_path))

    assert code == 0, out + err
    assert (wt / "src" / "calc.py").read_text() == "A = 1\n"
    assert repo_builder.git(wt, "rev-parse", "HEAD~1").strip() == base
    owed = repo_builder.git(wt, "show", "HEAD:.tdd/issue-12-refactor-owed.md").strip()
    assert owed == "not-done | step-failed | %s" % CANDIDATE
    assert "- [x] apply the refactoring" in repo_builder.git(wt, "show", "HEAD:.tdd/issue-12.md")
    assert not (wt / ".tdd" / "issue-12-diff-step-rejected-wait").exists()
    assert not {"revise", "bail"} & set(events), events


@pytest.mark.process("diff-step's and step-tick's git calls in a repository built by repo_builder, refactor-owed.sh "
                     "and tick-ledger.sh")
def test_6234_an_owed_refactor_step_whose_leaf_commits_nothing_is_undone_unverified_recorded_step_failed_and_ticked(
        tmp_path, monkeypatch, run_cli):
    fused = importlib.import_module("veri.fused")
    diff_step = importlib.import_module("veri.diff_step")
    step_tick = importlib.import_module("veri.step_tick")
    real = fused.run_script
    wt = repo_builder.new_repo(tmp_path / ".tdd" / "wt" / "12")
    repo_builder.git(wt, "config", "user.name", "veri")
    repo_builder.git(wt, "config", "user.email", "veri@example.test")
    rule = importlib.import_module("veri.ensure_run_state_ignored").RULE
    (wt / ".tdd").mkdir()
    (wt / "src").mkdir()
    (wt / ".tdd" / "issue-12.md").write_text("# Plan for #12\n\n- [ ] %s\n" % (STEP % CANDIDATE))
    (wt / ".tdd" / "issue-12-refactor-owed.md").write_text("not-done | transform-rejected | %s\n" % CANDIDATE)
    base = repo_builder.commit_all(wt, "plan", **{"src__calc.py": "A = 1\n", "src__total.py": "B = 2\n",
                                                  ".gitignore": "".join(line + "\n" for line in (*rule, "*.log"))})
    (wt / ".tdd" / "issue-12-preflight").write_text("worktree=%s\nfast_cmd=make unit\n" % wt)
    (wt / ".tdd" / "issue-12-branch-base").write_text(base + "\n")
    (wt / ".tdd" / "issue-12-spec.md").write_text("# spec\n")
    events, launched = [], []

    def answer(name, *args, cwd=None, env=None, **kw):
        script = os.path.basename(name)
        if script in ("git", "refactor-owed.sh", "tick-ledger.sh"):
            return real(name, *args, cwd=cwd, env=env, **kw)
        if script == "step-tick.sh":
            return step_tick.main(list(args)), "", ""
        if script == "event.sh":
            events.append(args[0])
        if script == "detach-leaf.sh":
            launched.append(args[1])
        if script == "detach-leaf.sh" and args[1] == "develop-diff":
            (wt / ".tdd" / "develop-diff.out").write_text("SUITE: make unit 1 passed\n")
            (wt / "src" / "calc.py").write_text("A = 2\n")
            (wt / "src" / "summer.py").write_text("C = 3\n")
            (wt / "src" / "leaf.log").write_text("ignored\n")
        nothing = ("stop-requested.sh", "diff-leaf-deviation.sh", "criterion-finished.sh", "next-unchecked.sh")
        return 3 if script in nothing else 0, "", ""

    monkeypatch.setattr(fused, "run_script", answer)
    code, out, err = run_cli(diff_step, ["12"], cwd=str(tmp_path))

    assert code == 0, out + err
    assert launched == ["develop-diff"]
    assert (wt / "src" / "calc.py").read_text() == "A = 1\n"
    assert not (wt / "src" / "summer.py").exists()
    assert (wt / "src" / "leaf.log").read_text() == "ignored\n"
    assert repo_builder.git(wt, "rev-parse", "HEAD~1").strip() == base
    owed = repo_builder.git(wt, "show", "HEAD:.tdd/issue-12-refactor-owed.md").strip()
    assert owed == "not-done | step-failed | %s" % CANDIDATE
    assert "- [x] apply the refactoring" in repo_builder.git(wt, "show", "HEAD:.tdd/issue-12.md")
    assert not {"revise", "bail"} & set(events), events


@pytest.mark.process("diff-step's and step-tick's git calls in a repository built by repo_builder, refactor-owed.sh "
                     "and tick-ledger.sh")
def test_6234_a_rejected_owed_refactor_step_leaves_neither_the_leafs_uncommitted_edit_nor_its_untracked_file(
        tmp_path, monkeypatch, run_cli):
    fused = importlib.import_module("veri.fused")
    diff_step = importlib.import_module("veri.diff_step")
    step_tick = importlib.import_module("veri.step_tick")
    real = fused.run_script
    wt = repo_builder.new_repo(tmp_path / ".tdd" / "wt" / "12")
    repo_builder.git(wt, "config", "user.name", "veri")
    repo_builder.git(wt, "config", "user.email", "veri@example.test")
    rule = importlib.import_module("veri.ensure_run_state_ignored").RULE
    (wt / ".tdd").mkdir()
    (wt / "src").mkdir()
    (wt / ".tdd" / "issue-12.md").write_text("# Plan for #12\n\n- [ ] %s\n" % (STEP % CANDIDATE))
    (wt / ".tdd" / "issue-12-refactor-owed.md").write_text("not-done | transform-rejected | %s\n" % CANDIDATE)
    base = repo_builder.commit_all(wt, "plan", **{"src__calc.py": "A = 1\n", "src__total.py": "B = 2\n",
                                                  ".gitignore": "".join(line + "\n" for line in (*rule, "*.log"))})
    (wt / ".tdd" / "issue-12-preflight").write_text("worktree=%s\nfast_cmd=make unit\n" % wt)
    (wt / ".tdd" / "issue-12-branch-base").write_text(base + "\n")
    (wt / ".tdd" / "issue-12-spec.md").write_text("# spec\n")

    def answer(name, *args, cwd=None, env=None, **kw):
        script = os.path.basename(name)
        if script in ("git", "refactor-owed.sh", "tick-ledger.sh"):
            return real(name, *args, cwd=cwd, env=env, **kw)
        if script == "step-tick.sh":
            return step_tick.main(list(args)), "", ""
        if script == "detach-leaf.sh" and args[1] == "develop-diff":
            (wt / ".tdd" / "develop-diff.out").write_text("SUITE: make unit 1 passed\n")
            repo_builder.commit_all(wt, "refactor: sum once (#12)", **{"src__calc.py": "A = 2\n"})
            (wt / "src" / "total.py").write_text("B = 3\n")
            (wt / "src" / "summer.py").write_text("C = 3\n")
            (wt / "src" / "leaf.log").write_text("ignored\n")
        if script == "wait-leaf.sh" and args[0] == "verdict-diff":
            return 1, "", ""
        nothing = ("stop-requested.sh", "diff-leaf-deviation.sh", "criterion-finished.sh", "next-unchecked.sh")
        return 3 if script in nothing else 0, "", ""

    monkeypatch.setattr(fused, "run_script", answer)
    code, out, err = run_cli(diff_step, ["12"], cwd=str(tmp_path))

    assert code == 0, out + err
    assert (wt / "src" / "calc.py").read_text() == "A = 1\n"
    assert (wt / "src" / "total.py").read_text() == "B = 2\n"
    assert not (wt / "src" / "summer.py").exists()
    assert (wt / "src" / "leaf.log").read_text() == "ignored\n"
    owed = repo_builder.git(wt, "show", "HEAD:.tdd/issue-12-refactor-owed.md").strip()
    assert owed == "not-done | step-failed | %s" % CANDIDATE
    assert "- [x] apply the refactoring" in repo_builder.git(wt, "show", "HEAD:.tdd/issue-12.md")


@pytest.mark.process("diff-step's, step-tick's and tests-frozen's git calls in a repository built by repo_builder, "
                     "refactor-owed.sh and tick-ledger.sh")
@pytest.mark.parametrize("suite_after", ["tests/test_calc.py", "tests/test_total.py"], ids=["in_place", "moved"])
def test_6235_a_passed_owed_refactor_step_whose_test_file_follows_a_rename_keeps_the_earlier_frozen_case_accepted(
        tmp_path, monkeypatch, run_cli, suite_after):
    fused = importlib.import_module("veri.fused")
    diff_step = importlib.import_module("veri.diff_step")
    step_tick = importlib.import_module("veri.step_tick")
    tests_frozen = importlib.import_module("veri.tests_frozen")
    real = fused.run_script
    wt = repo_builder.new_repo(tmp_path / ".tdd" / "wt" / "12")
    repo_builder.git(wt, "config", "user.name", "veri")
    repo_builder.git(wt, "config", "user.email", "veri@example.test")
    rule = importlib.import_module("veri.ensure_run_state_ignored").RULE
    earlier, owed_step = "add the total of a list ⟦criterion 1⟧", STEP % CANDIDATE
    suite = "tests/test_calc.py"
    case = "from src.calc import %s\n\n\ndef test_total_of_two():\n    got = %s([1, 2])\n    assert got == 3\n"
    repo_builder.commit_all(wt, "base", **{"src__calc.py": "def add_up(items):\n    return sum(items)\n",
                                           ".gitignore": "".join(line + "\n" for line in rule)})
    (wt / ".tdd").mkdir()
    (wt / "tests").mkdir()
    (wt / suite).write_text(case % ("add_up", "add_up"))
    recorded, out, err = run_cli(tests_frozen, ["record", "--step", earlier, suite], cwd=str(wt))
    assert recorded == 0, out + err
    (wt / ".tdd" / "issue-12.md").write_text("# Plan for #12\n\n- [x] %s\n- [ ] %s\n" % (earlier, owed_step))
    (wt / ".tdd" / "issue-12-refactor-owed.md").write_text("not-done | transform-rejected | %s\n" % CANDIDATE)
    base = repo_builder.commit_all(wt, "plan")
    (wt / ".tdd" / "issue-12-preflight").write_text("worktree=%s\nfast_cmd=make unit\n" % wt)
    (wt / ".tdd" / "issue-12-branch-base").write_text(base + "\n")
    (wt / ".tdd" / "issue-12-spec.md").write_text("# spec\n")
    launched = []

    def answer(name, *args, cwd=None, env=None, **kw):
        script = os.path.basename(name)
        if script in ("git", "refactor-owed.sh", "tick-ledger.sh"):
            return real(name, *args, cwd=cwd, env=env, **kw)
        if script == "step-tick.sh":
            return step_tick.main(list(args)), "", ""
        if script == "detach-leaf.sh":
            launched.append(args[1])
        if script == "detach-leaf.sh" and args[1] == "develop-diff":
            (wt / ".tdd" / "develop-diff.out").write_text("SUITE: make unit 1 passed\n")
            (wt / suite).unlink()
            repo_builder.commit_all(wt, "refactor: name the total (#12)", **{
                "src__calc.py": "def total(items):\n    return sum(items)\n",
                suite_after.replace("/", "__"): case % ("total", "total")})
        nothing = ("stop-requested.sh", "diff-leaf-deviation.sh", "criterion-finished.sh", "next-unchecked.sh")
        return 3 if script in nothing else 0, "", ""

    monkeypatch.setattr(fused, "run_script", answer)
    code, out, err = run_cli(diff_step, ["12"], cwd=str(tmp_path))

    assert code == 0, out + err
    assert launched == ["develop-diff", "verdict-diff"]
    assert repo_builder.git(wt, "show", "HEAD:.tdd/issue-12-refactor-owed.md").startswith("applied | ")
    assert "- [x] apply the refactoring" in repo_builder.git(wt, "show", "HEAD:.tdd/issue-12.md")
    accepted, out, err = run_cli(tests_frozen, ["check-earlier", ".tdd/issue-12.md", "--step", owed_step],
                                 cwd=str(wt))
    assert accepted == 0, out + err


ASSERTING_SUITE = """from src.calc import add_up


def checked(got):
    assert got is not None
    return got


def test_total_of_two():
    got = checked(add_up([1, 2]))
    assert got == 3
    assert got == sum(
        [1, 2])


def test_total_runs():
    add_up([])
"""


@pytest.mark.process("diff-step's and step-tick's git calls in a repository built by repo_builder, refactor-owed.sh "
                     "and tick-ledger.sh")
@pytest.mark.parametrize("old, new", [
    ("assert got == 3\n", "assert got == 4\n"),
    ("assert got == 3\n", "assert got == 3\n    assert got > 0\n"),
    ("    assert got == 3\n", ""),
    ("        [1, 2])\n", "        [2, 1])\n"),
    ("assert got is not None\n", "assert got\n"),
    ("    add_up([])\n", "    add_up([])\n\n\ndef test_total_of_one():\n    add_up([1])\n"),
    ("\n\ndef test_total_runs():\n    add_up([])\n", ""),
], ids=["assertion_changed", "assertion_added", "assertion_removed", "continuation_line_changed",
        "helper_assertion_changed", "case_added", "case_removed"])
def test_6235_an_owed_refactor_step_whose_commit_changes_an_assertion_or_a_case_is_undone_unverified(
        tmp_path, monkeypatch, run_cli, old, new):
    fused = importlib.import_module("veri.fused")
    diff_step = importlib.import_module("veri.diff_step")
    step_tick = importlib.import_module("veri.step_tick")
    real = fused.run_script
    wt = repo_builder.new_repo(tmp_path / ".tdd" / "wt" / "12")
    repo_builder.git(wt, "config", "user.name", "veri")
    repo_builder.git(wt, "config", "user.email", "veri@example.test")
    rule = importlib.import_module("veri.ensure_run_state_ignored").RULE
    (wt / ".tdd").mkdir()
    (wt / "src").mkdir()
    (wt / "tests").mkdir()
    (wt / ".tdd" / "issue-12.md").write_text("# Plan for #12\n\n- [ ] %s\n" % (STEP % CANDIDATE))
    (wt / ".tdd" / "issue-12-refactor-owed.md").write_text("not-done | transform-rejected | %s\n" % CANDIDATE)
    base = repo_builder.commit_all(wt, "plan", **{"src__calc.py": "A = 1\n", "src__total.py": "B = 2\n",
                                                  "tests__test_calc.py": ASSERTING_SUITE,
                                                  ".gitignore": "".join(line + "\n" for line in rule)})
    (wt / ".tdd" / "issue-12-preflight").write_text("worktree=%s\nfast_cmd=make unit\n" % wt)
    (wt / ".tdd" / "issue-12-branch-base").write_text(base + "\n")
    (wt / ".tdd" / "issue-12-spec.md").write_text("# spec\n")
    launched = []

    def answer(name, *args, cwd=None, env=None, **kw):
        script = os.path.basename(name)
        if script in ("git", "refactor-owed.sh", "tick-ledger.sh"):
            return real(name, *args, cwd=cwd, env=env, **kw)
        if script == "step-tick.sh":
            return step_tick.main(list(args)), "", ""
        if script == "detach-leaf.sh":
            launched.append(args[1])
        if script == "detach-leaf.sh" and args[1] == "develop-diff":
            (wt / ".tdd" / "develop-diff.out").write_text("SUITE: make unit 1 passed\n")
            repo_builder.commit_all(wt, "refactor: sum once (#12)", **{
                "src__calc.py": "A = 2\n", "tests__test_calc.py": ASSERTING_SUITE.replace(old, new, 1)})
        nothing = ("stop-requested.sh", "diff-leaf-deviation.sh", "criterion-finished.sh", "next-unchecked.sh")
        return 3 if script in nothing else 0, "", ""

    monkeypatch.setattr(fused, "run_script", answer)
    code, out, err = run_cli(diff_step, ["12"], cwd=str(tmp_path))

    assert code == 0, out + err
    assert launched == ["develop-diff"]
    assert (wt / "src" / "calc.py").read_text() == "A = 1\n"
    assert (wt / "tests" / "test_calc.py").read_text() == ASSERTING_SUITE
    assert repo_builder.git(wt, "rev-parse", "HEAD~1").strip() == base
    owed = repo_builder.git(wt, "show", "HEAD:.tdd/issue-12-refactor-owed.md").strip()
    assert owed == "not-done | step-failed | %s" % CANDIDATE
    assert "- [x] apply the refactoring" in repo_builder.git(wt, "show", "HEAD:.tdd/issue-12.md")


MODULE_READING_SUITE = """from src import kill_window, supervise


def test_total_of_two():
    assert supervise.total([1, 2]) == 3
"""


@pytest.mark.process("diff-step's and step-tick's git calls in a repository built by repo_builder, refactor-owed.sh "
                     "and tick-ledger.sh")
def test_6591_an_owed_refactor_step_whose_commit_changes_only_the_module_an_assertion_reads_from_is_undone_unverified(
        tmp_path, monkeypatch, run_cli):
    fused = importlib.import_module("veri.fused")
    diff_step = importlib.import_module("veri.diff_step")
    step_tick = importlib.import_module("veri.step_tick")
    real = fused.run_script
    wt = repo_builder.new_repo(tmp_path / ".tdd" / "wt" / "12")
    repo_builder.git(wt, "config", "user.name", "veri")
    repo_builder.git(wt, "config", "user.email", "veri@example.test")
    rule = importlib.import_module("veri.ensure_run_state_ignored").RULE
    (wt / ".tdd").mkdir()
    (wt / "src").mkdir()
    (wt / "tests").mkdir()
    (wt / ".tdd" / "issue-12.md").write_text("# Plan for #12\n\n- [ ] %s\n" % (STEP % CANDIDATE))
    (wt / ".tdd" / "issue-12-refactor-owed.md").write_text("not-done | transform-rejected | %s\n" % CANDIDATE)
    base = repo_builder.commit_all(wt, "plan", **{"src__calc.py": "A = 1\n", "src__total.py": "B = 2\n",
                                                  "tests__test_calc.py": MODULE_READING_SUITE,
                                                  ".gitignore": "".join(line + "\n" for line in rule)})
    (wt / ".tdd" / "issue-12-preflight").write_text("worktree=%s\nfast_cmd=make unit\n" % wt)
    (wt / ".tdd" / "issue-12-branch-base").write_text(base + "\n")
    (wt / ".tdd" / "issue-12-spec.md").write_text("# spec\n")
    launched = []

    def answer(name, *args, cwd=None, env=None, **kw):
        script = os.path.basename(name)
        if script in ("git", "refactor-owed.sh", "tick-ledger.sh"):
            return real(name, *args, cwd=cwd, env=env, **kw)
        if script == "step-tick.sh":
            return step_tick.main(list(args)), "", ""
        if script == "detach-leaf.sh":
            launched.append(args[1])
        if script == "detach-leaf.sh" and args[1] == "develop-diff":
            (wt / ".tdd" / "develop-diff.out").write_text("SUITE: make unit 1 passed\n")
            repo_builder.commit_all(wt, "refactor: sum once (#12)", **{
                "src__calc.py": "A = 2\n",
                "tests__test_calc.py": MODULE_READING_SUITE.replace("assert supervise.", "assert kill_window.")})
        nothing = ("stop-requested.sh", "diff-leaf-deviation.sh", "criterion-finished.sh", "next-unchecked.sh")
        return 3 if script in nothing else 0, "", ""

    monkeypatch.setattr(fused, "run_script", answer)
    code, out, err = run_cli(diff_step, ["12"], cwd=str(tmp_path))

    assert code == 0, out + err
    assert launched == ["develop-diff"]
    assert (wt / "tests" / "test_calc.py").read_text() == MODULE_READING_SUITE
    assert (wt / "src" / "calc.py").read_text() == "A = 1\n"
    assert repo_builder.git(wt, "rev-parse", "HEAD~1").strip() == base
    owed = repo_builder.git(wt, "show", "HEAD:.tdd/issue-12-refactor-owed.md").strip()
    assert owed == "not-done | step-failed | %s" % CANDIDATE
    assert "- [x] apply the refactoring" in repo_builder.git(wt, "show", "HEAD:.tdd/issue-12.md")
