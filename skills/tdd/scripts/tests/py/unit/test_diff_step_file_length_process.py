"""Cases for diff-step.sh on a ⟦file-length⟧ step (PRD 072.1, #6766) that start a real process."""
import importlib
import os

import pytest

import repo_builder

STEP = ("split `%s`, %d lines over the limit of %d, by moving code or cases into other files; no behaviour and no "
        "test case changes ⟦file-length⟧ ⟦diff-checked⟧ ⟦criterion 3⟧")
IMPORT = "from src.calc import add_up\n"
TWO = "\n\ndef test_total_of_two():\n    got = add_up([1, 2])\n    assert got == 3\n"
ONE = "\n\ndef test_total_of_one():\n    got = add_up([1])\n    assert got == 1\n"
NONE = "\n\ndef test_total_of_none():\n    got = add_up([])\n    assert got == 0\n"
SUITE = IMPORT + TWO + ONE + NONE
REORDERED = IMPORT + ONE + TWO + NONE
RECORDED_IN, MOVED_TO = "tests/test_calc.py", "tests/test_more.py"


@pytest.mark.process("diff-step's and step-tick's git calls in a repository built by repo_builder, and tick-ledger.sh")
@pytest.mark.parametrize("kept, moved", [
    (ONE + TWO, ""),
    (ONE + TWO, NONE + "\n\ndef test_total_of_three():\n    assert add_up([3]) == 3\n"),
    (ONE + TWO, NONE.replace("test_total_of_none", "test_total_of_nothing")),
    (ONE + TWO, NONE.replace("add_up([])", "add_up(())")),
], ids=["case_lost", "case_added", "case_renamed", "non_assertion_line_changed"])
def test_6766_a_file_length_step_that_leaves_other_test_cases_is_undone_unverified_and_ticked(
        tmp_path, monkeypatch, run_cli, kept, moved):
    fused = importlib.import_module("veri.fused")
    diff_step = importlib.import_module("veri.diff_step")
    step_tick = importlib.import_module("veri.step_tick")
    real = fused.run_script
    wt = repo_builder.new_repo(tmp_path / ".tdd" / "wt" / "12")
    repo_builder.git(wt, "config", "user.name", "veri")
    repo_builder.git(wt, "config", "user.email", "veri@example.test")
    rule = importlib.import_module("veri.ensure_run_state_ignored").RULE
    (wt / ".tdd").mkdir()
    same_cases, other_cases = STEP % ("src/calc.py", 301, 300), STEP % ("tests/test_calc.py", 501, 500)
    (wt / ".tdd" / "issue-12.md").write_text("# Plan for #12\n\n- [ ] %s\n- [ ] %s\n" % (same_cases, other_cases))
    base = repo_builder.commit_all(wt, "plan", **{"src__calc.py": "def add_up(items):\n    return sum(items)\n",
                                                  "tests__test_calc.py": SUITE,
                                                  ".gitignore": "".join(line + "\n" for line in rule)})
    (wt / ".tdd" / "issue-12-preflight").write_text("worktree=%s\nfast_cmd=make unit\n" % wt)
    (wt / ".tdd" / "issue-12-branch-base").write_text(base + "\n")
    (wt / ".tdd" / "issue-12-spec.md").write_text("# spec\n")
    events, launched = [], []
    split = {"tests__test_calc.py": REORDERED}

    def answer(name, *args, cwd=None, env=None, **kw):
        script = os.path.basename(name)
        if script in ("git", "tick-ledger.sh"):
            return real(name, *args, cwd=cwd, env=env, **kw)
        if script == "step-tick.sh":
            return step_tick.main(list(args)), "", ""
        if script == "event.sh":
            events.append(args[0])
        if script == "detach-leaf.sh":
            launched.append(args[1])
        if script == "detach-leaf.sh" and args[1] == "develop-diff":
            (wt / ".tdd" / "develop-diff.out").write_text("SUITE: make unit 1 passed\n")
            repo_builder.commit_all(wt, "refactor: split (#12)", **split)
        nothing = ("stop-requested.sh", "diff-leaf-deviation.sh", "criterion-finished.sh", "next-unchecked.sh")
        return 3 if script in nothing else 0, "", ""

    monkeypatch.setattr(fused, "run_script", answer)
    code, out, err = run_cli(diff_step, ["12"], cwd=str(tmp_path))

    assert code == 0, out + err
    assert launched == ["develop-diff", "verdict-diff"]
    assert (wt / "tests" / "test_calc.py").read_text() == REORDERED

    step_base = repo_builder.git(wt, "rev-parse", "HEAD")
    launched.clear()
    split.clear()
    split.update({"tests__test_calc.py": IMPORT + kept, "tests__test_more.py": IMPORT + moved})
    code, out, err = run_cli(diff_step, ["12"], cwd=str(tmp_path))

    assert code == 0, out + err
    assert launched == ["develop-diff"]
    assert (wt / "tests" / "test_calc.py").read_text() == REORDERED
    assert not (wt / "tests" / "test_more.py").exists()
    assert repo_builder.git(wt, "rev-parse", "HEAD~1") == step_base
    assert "- [x] %s" % other_cases in repo_builder.git(wt, "show", "HEAD:.tdd/issue-12.md")
    assert not (wt / ".tdd" / "issue-12-diff-step-rejected-wait").exists()
    assert not {"revise", "bail"} & set(events), events


@pytest.mark.process("diff-step's, step-tick's and tests-frozen's git calls in a repository built by repo_builder, and "
                     "tick-ledger.sh")
def test_6766_a_case_a_file_length_step_moves_to_a_new_file_is_re_recorded_there_for_the_step_that_froze_it(
        tmp_path, monkeypatch, run_cli):
    fused = importlib.import_module("veri.fused")
    diff_step = importlib.import_module("veri.diff_step")
    step_tick = importlib.import_module("veri.step_tick")
    tests_frozen = importlib.import_module("veri.tests_frozen")
    frozen_record = importlib.import_module("veri.frozen_record")
    case_reader = importlib.import_module("veri.case_reader")
    real = fused.run_script
    wt = repo_builder.new_repo(tmp_path / ".tdd" / "wt" / "12")
    repo_builder.git(wt, "config", "user.name", "veri")
    repo_builder.git(wt, "config", "user.email", "veri@example.test")
    rule = importlib.import_module("veri.ensure_run_state_ignored").RULE
    (wt / ".tdd").mkdir()
    earlier, later = "add_up sums its items ⟦criterion 1⟧", "add_up takes a tuple ⟦criterion 2⟧"
    split_step = STEP % ("tests/test_calc.py", 501, 500)
    ledger = wt / ".tdd" / "issue-12.md"
    ledger.write_text("# Plan for #12\n\n- [x] %s\n- [ ] %s\n- [ ] %s\n" % (earlier, split_step, later))
    base = repo_builder.commit_all(wt, "plan", **{"src__calc.py": "def add_up(items):\n    return sum(items)\n",
                                                  "tests__test_calc.py": SUITE,
                                                  ".gitignore": "".join(line + "\n" for line in rule)})
    (wt / ".tdd" / "issue-12-preflight").write_text("worktree=%s\nfast_cmd=make unit\n" % wt)
    (wt / ".tdd" / "issue-12-branch-base").write_text(base + "\n")
    (wt / ".tdd" / "issue-12-spec.md").write_text("# spec\n")
    case = "test_total_of_one"
    record = wt / frozen_record.record_path(earlier)
    record.write_text(frozen_record.format_line() + "".join(frozen_record.case_lines(
        RECORDED_IN, case, dict(case_reader.cut_cases(SUITE))[case])))
    launched = []

    def answer(name, *args, cwd=None, env=None, **kw):
        script = os.path.basename(name)
        if script in ("git", "tick-ledger.sh"):
            return real(name, *args, cwd=cwd, env=env, **kw)
        if script == "step-tick.sh":
            return step_tick.main(list(args)), "", ""
        if script == "detach-leaf.sh":
            launched.append(args[1])
        if script == "detach-leaf.sh" and args[1] == "develop-diff":
            (wt / ".tdd" / "develop-diff.out").write_text("SUITE: make unit 1 passed\n")
            repo_builder.commit_all(wt, "refactor: split (#12)", **{"tests__test_calc.py": IMPORT + TWO + NONE,
                                                                   "tests__test_more.py": IMPORT + ONE})
        nothing = ("stop-requested.sh", "diff-leaf-deviation.sh", "criterion-finished.sh", "next-unchecked.sh")
        return 3 if script in nothing else 0, "", ""

    monkeypatch.setattr(fused, "run_script", answer)
    monkeypatch.setenv("VERI_ISSUE", "12")
    code, out, err = run_cli(diff_step, ["12"], cwd=str(tmp_path))

    assert code == 0, out + err
    assert launched == ["develop-diff", "verdict-diff"]
    assert "- [x] %s" % split_step in repo_builder.git(wt, "show", "HEAD:.tdd/issue-12.md")
    moved = ("body: " + MOVED_TO + "\ttest_total_of_one\t"
             "2594c230b609f7335bf4ba1b8ba666db986ee059fc68b9c69bb2c928c10080e1")
    assert moved in record.read_text().splitlines()
    code, out, err = run_cli(tests_frozen, ["check-earlier", str(ledger), "--step", later], cwd=str(wt))
    assert code == 0, out + err


@pytest.mark.process("diff-step's and step-tick's git calls in a repository built by repo_builder, and tick-ledger.sh")
def test_6766_a_file_length_step_whose_leaf_commits_nothing_is_undone_unverified_and_ticked(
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
    split_step = STEP % ("src/calc.py", 301, 300)
    (wt / ".tdd" / "issue-12.md").write_text("# Plan for #12\n\n- [ ] %s\n" % split_step)
    source = "def add_up(items):\n    return sum(items)\n"
    base = repo_builder.commit_all(wt, "plan", **{"src__calc.py": source,
                                                  ".gitignore": "".join(line + "\n" for line in rule)})
    (wt / ".tdd" / "issue-12-preflight").write_text("worktree=%s\nfast_cmd=make unit\n" % wt)
    (wt / ".tdd" / "issue-12-branch-base").write_text(base + "\n")
    (wt / ".tdd" / "issue-12-spec.md").write_text("# spec\n")
    launched = []

    def answer(name, *args, cwd=None, env=None, **kw):
        script = os.path.basename(name)
        if script in ("git", "tick-ledger.sh"):
            return real(name, *args, cwd=cwd, env=env, **kw)
        if script == "step-tick.sh":
            return step_tick.main(list(args)), "", ""
        if script == "detach-leaf.sh":
            launched.append(args[1])
        if script == "detach-leaf.sh" and args[1] == "develop-diff":
            (wt / ".tdd" / "develop-diff.out").write_text("SUITE: make unit 1 passed\n")
            (wt / "src" / "calc.py").write_text("")
            (wt / "src" / "staged.py").write_text(source)
            repo_builder.git(wt, "add", "src/staged.py")
            (wt / "extra").mkdir()
            (wt / "extra" / "untracked.py").write_text(source)
        nothing = ("stop-requested.sh", "diff-leaf-deviation.sh", "criterion-finished.sh", "next-unchecked.sh")
        return 3 if script in nothing else 0, "", ""

    monkeypatch.setattr(fused, "run_script", answer)
    code, out, err = run_cli(diff_step, ["12"], cwd=str(tmp_path))

    assert launched == ["develop-diff"], out + err
    assert code == 0, out + err
    assert (wt / "src" / "calc.py").read_text() == source
    assert not (wt / "src" / "staged.py").exists()
    assert not (wt / "extra").exists()
    assert repo_builder.git(wt, "status", "--porcelain") == ""
    assert repo_builder.git(wt, "rev-parse", "HEAD~1") == base
    assert "- [x] %s" % split_step in repo_builder.git(wt, "show", "HEAD:.tdd/issue-12.md")


@pytest.mark.process("diff-step's and step-tick's git calls in a repository built by repo_builder, and tick-ledger.sh")
def test_6766_a_file_length_step_the_verifier_rejects_is_undone_and_ticked_with_no_revise_and_no_bail(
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
    split_step = STEP % ("src/calc.py", 301, 300)
    (wt / ".tdd" / "issue-12.md").write_text("# Plan for #12\n\n- [ ] %s\n" % split_step)
    source = "def add_up(items):\n    return sum(items)\n"
    base = repo_builder.commit_all(wt, "plan", **{"src__calc.py": source,
                                                  ".gitignore": "".join(line + "\n" for line in rule)})
    (wt / ".tdd" / "issue-12-preflight").write_text("worktree=%s\nfast_cmd=make unit\n" % wt)
    (wt / ".tdd" / "issue-12-branch-base").write_text(base + "\n")
    (wt / ".tdd" / "issue-12-spec.md").write_text("# spec\n")
    events, launched, verdict_exit = [], [], [2]

    def answer(name, *args, cwd=None, env=None, **kw):
        script = os.path.basename(name)
        if script in ("git", "tick-ledger.sh"):
            return real(name, *args, cwd=cwd, env=env, **kw)
        if script == "step-tick.sh":
            return step_tick.main(list(args)), "", ""
        if script == "event.sh":
            events.extend(args)
        if script == "detach-leaf.sh":
            launched.append(args[1])
        if script == "detach-leaf.sh" and args[1] == "develop-diff":
            (wt / ".tdd" / "develop-diff.out").write_text("SUITE: make unit 1 passed\n")
            repo_builder.commit_all(wt, "refactor: split (#12)", **{"src__calc.py": "from src.more import add_up\n",
                                                                   "src__more.py": source})
        if script == "wait-leaf.sh" and args[0] == "verdict-diff":
            return verdict_exit[0], "", ""
        nothing = ("stop-requested.sh", "diff-leaf-deviation.sh", "criterion-finished.sh", "next-unchecked.sh")
        return 3 if script in nothing else 0, "", ""

    monkeypatch.setattr(fused, "run_script", answer)
    code, out, err = run_cli(diff_step, ["12"], cwd=str(tmp_path))

    assert code == 2, out + err
    assert (wt / "src" / "more.py").read_text() == source
    assert "- [ ] %s" % split_step in (wt / ".tdd" / "issue-12.md").read_text()

    verdict_exit[0] = 1
    launched.clear()
    code, out, err = run_cli(diff_step, ["12"], cwd=str(tmp_path))

    assert code == 0, out + err
    assert launched == ["verdict-diff"]
    assert (wt / "src" / "calc.py").read_text() == source
    assert not (wt / "src" / "more.py").exists()
    assert repo_builder.git(wt, "status", "--porcelain") == ""
    assert repo_builder.git(wt, "rev-parse", "HEAD~1") == base
    assert "- [x] %s" % split_step in repo_builder.git(wt, "show", "HEAD:.tdd/issue-12.md")
    assert not (wt / ".tdd" / "issue-12-diff-step-rejected-wait").exists()
    assert not {"revise", "bail"} & set(events), events


@pytest.mark.process("diff-step's and step-tick's git calls in a repository built by repo_builder, and tick-ledger.sh")
def test_6766_a_file_length_step_that_loses_a_case_of_a_non_ascii_test_file_is_undone_unverified(
        tmp_path, monkeypatch, run_cli):
    fused = importlib.import_module("veri.fused")
    diff_step = importlib.import_module("veri.diff_step")
    step_tick = importlib.import_module("veri.step_tick")
    real = fused.run_script
    wt = repo_builder.new_repo(tmp_path / ".tdd" / "wt" / "12")
    repo_builder.git(wt, "config", "user.name", "veri")
    repo_builder.git(wt, "config", "user.email", "veri@example.test")
    repo_builder.git(wt, "config", "core.quotepath", "true")
    rule = importlib.import_module("veri.ensure_run_state_ignored").RULE
    (wt / ".tdd").mkdir()
    same_cases = STEP % ("src/calc.py", 301, 300)
    other_cases = STEP % ("tests/test_café.py", 501, 500)
    (wt / ".tdd" / "issue-12.md").write_text("# Plan for #12\n\n- [ ] %s\n- [ ] %s\n" % (same_cases, other_cases))
    base = repo_builder.commit_all(wt, "plan", **{"src__calc.py": "def add_up(items):\n    return sum(items)\n",
                                                  "tests__test_café.py": SUITE,
                                                  ".gitignore": "".join(line + "\n" for line in rule)})
    (wt / ".tdd" / "issue-12-preflight").write_text("worktree=%s\nfast_cmd=make unit\n" % wt)
    (wt / ".tdd" / "issue-12-branch-base").write_text(base + "\n")
    (wt / ".tdd" / "issue-12-spec.md").write_text("# spec\n")
    launched = []
    split = {"tests__test_café.py": REORDERED}

    def answer(name, *args, cwd=None, env=None, **kw):
        script = os.path.basename(name)
        if script in ("git", "tick-ledger.sh"):
            return real(name, *args, cwd=cwd, env=env, **kw)
        if script == "step-tick.sh":
            return step_tick.main(list(args)), "", ""
        if script == "detach-leaf.sh":
            launched.append(args[1])
        if script == "detach-leaf.sh" and args[1] == "develop-diff":
            (wt / ".tdd" / "develop-diff.out").write_text("SUITE: make unit 1 passed\n")
            repo_builder.commit_all(wt, "refactor: split (#12)", **split)
        nothing = ("stop-requested.sh", "diff-leaf-deviation.sh", "criterion-finished.sh", "next-unchecked.sh")
        return 3 if script in nothing else 0, "", ""

    monkeypatch.setattr(fused, "run_script", answer)
    code, out, err = run_cli(diff_step, ["12"], cwd=str(tmp_path))

    assert code == 0, out + err
    assert launched == ["develop-diff", "verdict-diff"]

    step_base = repo_builder.git(wt, "rev-parse", "HEAD")
    launched.clear()
    split["tests__test_café.py"] = IMPORT + ONE + TWO
    code, out, err = run_cli(diff_step, ["12"], cwd=str(tmp_path))

    assert code == 0, out + err
    assert launched == ["develop-diff"]
    assert (wt / "tests" / "test_café.py").read_text() == REORDERED
    assert repo_builder.git(wt, "rev-parse", "HEAD~1") == step_base
    assert "- [x] %s" % other_cases in repo_builder.git(wt, "show", "HEAD:.tdd/issue-12.md")


@pytest.mark.process("diff-step's and step-tick's git calls in a repository built by repo_builder, and tick-ledger.sh")
def test_6766_a_file_length_step_prints_no_line_of_the_test_files_it_compares(tmp_path, monkeypatch, run_cli):
    fused = importlib.import_module("veri.fused")
    diff_step = importlib.import_module("veri.diff_step")
    step_tick = importlib.import_module("veri.step_tick")
    real = fused.run_script
    wt = repo_builder.new_repo(tmp_path / ".tdd" / "wt" / "12")
    repo_builder.git(wt, "config", "user.name", "veri")
    repo_builder.git(wt, "config", "user.email", "veri@example.test")
    rule = importlib.import_module("veri.ensure_run_state_ignored").RULE
    (wt / ".tdd").mkdir()
    split_step = STEP % ("tests/test_calc.py", 501, 500)
    (wt / ".tdd" / "issue-12.md").write_text("# Plan for #12\n\n- [ ] %s\n" % split_step)
    base = repo_builder.commit_all(wt, "plan", **{"src__calc.py": "def add_up(items):\n    return sum(items)\n",
                                                  "tests__test_calc.py": SUITE,
                                                  ".gitignore": "".join(line + "\n" for line in rule)})
    (wt / ".tdd" / "issue-12-preflight").write_text("worktree=%s\nfast_cmd=make unit\n" % wt)
    (wt / ".tdd" / "issue-12-branch-base").write_text(base + "\n")
    (wt / ".tdd" / "issue-12-spec.md").write_text("# spec\n")
    launched = []

    def answer(name, *args, cwd=None, env=None, **kw):
        script = os.path.basename(name)
        if script in ("git", "tick-ledger.sh"):
            return real(name, *args, cwd=cwd, env=env, **kw)
        if script == "step-tick.sh":
            return step_tick.main(list(args)), "", ""
        if script == "detach-leaf.sh":
            launched.append(args[1])
        if script == "detach-leaf.sh" and args[1] == "develop-diff":
            (wt / ".tdd" / "develop-diff.out").write_text("SUITE: make unit 1 passed\n")
            repo_builder.commit_all(wt, "refactor: split (#12)", **{"tests__test_calc.py": IMPORT + TWO + NONE,
                                                                   "tests__test_more.py": IMPORT + ONE})
        nothing = ("stop-requested.sh", "diff-leaf-deviation.sh", "criterion-finished.sh", "next-unchecked.sh")
        return 3 if script in nothing else 0, "", ""

    monkeypatch.setattr(fused, "run_script", answer)
    code, out, err = run_cli(diff_step, ["12"], cwd=str(tmp_path))

    assert code == 0, out + err
    assert launched == ["develop-diff", "verdict-diff"]
    assert "next=draft-pr" in out.splitlines(), out
    assert [line for line in SUITE.splitlines() if line and line in out] == [], out


@pytest.mark.process("diff-step's and step-tick's git calls in a repository built by repo_builder, and tick-ledger.sh")
def test_6766_a_file_length_step_that_renames_a_test_file_counts_its_unchanged_cases_and_not_a_lost_one(
        tmp_path, monkeypatch, run_cli):
    fused = importlib.import_module("veri.fused")
    diff_step = importlib.import_module("veri.diff_step")
    step_tick = importlib.import_module("veri.step_tick")
    real = fused.run_script
    wt = repo_builder.new_repo(tmp_path / ".tdd" / "wt" / "12")
    repo_builder.git(wt, "config", "user.name", "veri")
    repo_builder.git(wt, "config", "user.email", "veri@example.test")
    repo_builder.git(wt, "config", "diff.renames", "true")
    rule = importlib.import_module("veri.ensure_run_state_ignored").RULE
    (wt / ".tdd").mkdir()
    unchanged = STEP % ("src/calc.py", 301, 300)
    losing = STEP % ("tests/test_sums.py", 501, 500)
    (wt / ".tdd" / "issue-12.md").write_text("# Plan for #12\n\n- [ ] %s\n- [ ] %s\n" % (unchanged, losing))
    base = repo_builder.commit_all(wt, "plan", **{"src__calc.py": "def add_up(items):\n    return sum(items)\n",
                                                  "tests__test_calc.py": SUITE,
                                                  ".gitignore": "".join(line + "\n" for line in rule)})
    (wt / ".tdd" / "issue-12-preflight").write_text("worktree=%s\nfast_cmd=make unit\n" % wt)
    (wt / ".tdd" / "issue-12-branch-base").write_text(base + "\n")
    (wt / ".tdd" / "issue-12-spec.md").write_text("# spec\n")
    launched = []
    rename = ["tests/test_calc.py", "tests/test_sums.py", SUITE]

    def answer(name, *args, cwd=None, env=None, **kw):
        script = os.path.basename(name)
        if script in ("git", "tick-ledger.sh"):
            return real(name, *args, cwd=cwd, env=env, **kw)
        if script == "step-tick.sh":
            return step_tick.main(list(args)), "", ""
        if script == "detach-leaf.sh":
            launched.append(args[1])
        if script == "detach-leaf.sh" and args[1] == "develop-diff":
            (wt / ".tdd" / "develop-diff.out").write_text("SUITE: make unit 1 passed\n")
            old, new, text = rename
            repo_builder.git(wt, "mv", old, new)
            (wt / new).write_text(text)
            repo_builder.commit_all(wt, "refactor: split (#12)")
        nothing = ("stop-requested.sh", "diff-leaf-deviation.sh", "criterion-finished.sh", "next-unchecked.sh")
        return 3 if script in nothing else 0, "", ""

    monkeypatch.setattr(fused, "run_script", answer)
    code, out, err = run_cli(diff_step, ["12"], cwd=str(tmp_path))

    assert code == 0, out + err
    assert launched == ["develop-diff", "verdict-diff"]
    assert (wt / "tests" / "test_sums.py").read_text() == SUITE

    step_base = repo_builder.git(wt, "rev-parse", "HEAD")
    launched.clear()
    rename[:] = ["tests/test_sums.py", "tests/test_totals.py", IMPORT + TWO + ONE]
    code, out, err = run_cli(diff_step, ["12"], cwd=str(tmp_path))

    assert code == 0, out + err
    assert launched == ["develop-diff"]
    assert (wt / "tests" / "test_sums.py").read_text() == SUITE
    assert not (wt / "tests" / "test_totals.py").exists()
    assert repo_builder.git(wt, "rev-parse", "HEAD~1") == step_base


@pytest.mark.process("diff-step's and step-tick's git calls in a repository built by repo_builder, and tick-ledger.sh")
@pytest.mark.parametrize("calc, more", [
    (TWO + ONE + NONE, ""),
    (TWO + ONE + NONE, ONE + ONE),
    (TWO + ONE + NONE + NONE, ""),
], ids=["copy_lost", "copy_added", "copy_traded_for_another"])
def test_6766_a_file_length_step_that_changes_how_many_copies_of_a_case_there_are_is_undone_unverified(
        tmp_path, monkeypatch, run_cli, calc, more):
    fused = importlib.import_module("veri.fused")
    diff_step = importlib.import_module("veri.diff_step")
    step_tick = importlib.import_module("veri.step_tick")
    real = fused.run_script
    wt = repo_builder.new_repo(tmp_path / ".tdd" / "wt" / "12")
    repo_builder.git(wt, "config", "user.name", "veri")
    repo_builder.git(wt, "config", "user.email", "veri@example.test")
    rule = importlib.import_module("veri.ensure_run_state_ignored").RULE
    (wt / ".tdd").mkdir()
    same_copies, other_copies = STEP % ("src/calc.py", 301, 300), STEP % ("tests/test_calc.py", 501, 500)
    (wt / ".tdd" / "issue-12.md").write_text("# Plan for #12\n\n- [ ] %s\n- [ ] %s\n" % (same_copies, other_copies))
    base = repo_builder.commit_all(wt, "plan", **{"src__calc.py": "def add_up(items):\n    return sum(items)\n",
                                                  "tests__test_calc.py": SUITE,
                                                  "tests__test_more.py": IMPORT + ONE,
                                                  ".gitignore": "".join(line + "\n" for line in rule)})
    (wt / ".tdd" / "issue-12-preflight").write_text("worktree=%s\nfast_cmd=make unit\n" % wt)
    (wt / ".tdd" / "issue-12-branch-base").write_text(base + "\n")
    (wt / ".tdd" / "issue-12-spec.md").write_text("# spec\n")
    launched = []
    split = {"tests__test_calc.py": REORDERED, "tests__test_more.py": "\n" + IMPORT + ONE}

    def answer(name, *args, cwd=None, env=None, **kw):
        script = os.path.basename(name)
        if script in ("git", "tick-ledger.sh"):
            return real(name, *args, cwd=cwd, env=env, **kw)
        if script == "step-tick.sh":
            return step_tick.main(list(args)), "", ""
        if script == "detach-leaf.sh":
            launched.append(args[1])
        if script == "detach-leaf.sh" and args[1] == "develop-diff":
            (wt / ".tdd" / "develop-diff.out").write_text("SUITE: make unit 1 passed\n")
            repo_builder.commit_all(wt, "refactor: split (#12)", **split)
        nothing = ("stop-requested.sh", "diff-leaf-deviation.sh", "criterion-finished.sh", "next-unchecked.sh")
        return 3 if script in nothing else 0, "", ""

    monkeypatch.setattr(fused, "run_script", answer)
    code, out, err = run_cli(diff_step, ["12"], cwd=str(tmp_path))

    assert code == 0, out + err
    assert launched == ["develop-diff", "verdict-diff"]

    step_base = repo_builder.git(wt, "rev-parse", "HEAD")
    launched.clear()
    split.update({"tests__test_calc.py": IMPORT + calc, "tests__test_more.py": IMPORT + more})
    code, out, err = run_cli(diff_step, ["12"], cwd=str(tmp_path))

    assert code == 0, out + err
    assert launched == ["develop-diff"]
    assert (wt / "tests" / "test_calc.py").read_text() == REORDERED
    assert (wt / "tests" / "test_more.py").read_text() == "\n" + IMPORT + ONE
    assert repo_builder.git(wt, "rev-parse", "HEAD~1") == step_base
    assert "- [x] %s" % other_copies in repo_builder.git(wt, "show", "HEAD:.tdd/issue-12.md")
