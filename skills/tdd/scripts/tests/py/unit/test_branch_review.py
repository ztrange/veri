"""In-process cases for veri/branch_review.py, the branch verifier's review of a run's branch."""
import importlib
import os

import pytest


def test_6600_start_reviewer_stops_stage_1_with_exit_2_naming_the_branch_base_record_the_main_tree_lacks(
        monkeypatch, tmp_path):
    fused = importlib.import_module("veri.fused")
    branch_review = importlib.import_module("veri.branch_review")
    verify_branch = importlib.import_module("veri.verify_branch")
    wt = tmp_path / ".tdd" / "wt" / "12"
    (wt / ".tdd").mkdir(parents=True)
    (tmp_path / ".git").mkdir()
    (wt / ".tdd" / "issue-12-branch-base").write_text("abc1234def5678\n")
    launches = []
    monkeypatch.setattr(fused, "launch", lambda *a, **kw: launches.append(a))
    run = verify_branch.BranchRun("12", str(wt), {"fast_cmd": "make unit"})

    with pytest.raises(fused.Stop) as stopped:
        branch_review.start_reviewer(run, "verdict-branch", ".tdd/verify-branch.reason")

    assert (stopped.value.where, stopped.value.code, stopped.value.what, launches) == (
        "1", 2, "branch-base record of issue 12", [])


def test_6600_start_reviewer_starts_the_named_leaf_on_run_verdict_in_the_runs_worktree(monkeypatch, tmp_path):
    fused = importlib.import_module("veri.fused")
    branch_review = importlib.import_module("veri.branch_review")
    verify_branch = importlib.import_module("veri.verify_branch")
    wt = tmp_path / ".tdd" / "wt" / "12"
    (wt / ".tdd").mkdir(parents=True)
    (tmp_path / ".git").mkdir()
    (tmp_path / ".tdd" / "issue-12-branch-base").write_text("abc1234def5678\n")
    elsewhere =tmp_path / "elsewhere"
    elsewhere.mkdir()
    monkeypatch.chdir(elsewhere)
    starts = []

    def fake_run_script(name, *args, cwd=None, out=None, err=None, **_):
        if os.path.basename(name) == "detach-leaf.sh":
            starts.append(([os.path.basename(arg) for arg in args[:3]], cwd, out, err))
        return (3 if os.path.basename(name) == "stop-requested.sh" else 0), "", ""

    monkeypatch.setattr(fused, "run_script", fake_run_script)
    run = verify_branch.BranchRun("12", str(wt), {"fast_cmd": "make unit"})

    branch_review.start_reviewer(run, "verdict-other", ".tdd/other.reason")

    assert starts == [(["supervise.sh", "verdict-other", "run-verdict.sh"], str(wt), ".tdd/other.reason",
                       ".tdd/verify-branch.err")]


def test_6600_start_reviewer_hands_run_verdict_the_fast_command_the_recorded_base_and_the_issues_spec(
        monkeypatch, tmp_path):
    fused = importlib.import_module("veri.fused")
    branch_review = importlib.import_module("veri.branch_review")
    verify_branch = importlib.import_module("veri.verify_branch")
    wt = tmp_path / ".tdd" / "wt" / "12"
    (wt / ".tdd").mkdir(parents=True)
    (tmp_path / ".git").mkdir()
    (tmp_path / ".tdd" / "issue-12-branch-base").write_text("abc1234def5678\n")
    handed = []

    def fake_run_script(name, *args, **_):
        if os.path.basename(name) == "detach-leaf.sh":
            handed.append(list(args[3:]))
        return (3 if os.path.basename(name) == "stop-requested.sh" else 0), "", ""

    monkeypatch.setattr(fused, "run_script", fake_run_script)
    run = verify_branch.BranchRun("12", str(wt), {"fast_cmd": "make unit"})

    branch_review.start_reviewer(run, "verdict-branch", ".tdd/verify-branch.reason")

    assert handed == [["--fast-cmd", "make unit", "--branch-base", "abc1234def5678", "branch",
                       ".tdd/issue-12-spec.md"]]


def test_6600_start_reviewer_gives_the_leaf_the_callers_environment_with_the_fast_command_and_the_issue_number(
        monkeypatch, tmp_path):
    fused = importlib.import_module("veri.fused")
    branch_review = importlib.import_module("veri.branch_review")
    verify_branch = importlib.import_module("veri.verify_branch")
    wt = tmp_path / ".tdd" / "wt" / "12"
    (wt / ".tdd").mkdir(parents=True)
    (tmp_path / ".git").mkdir()
    (tmp_path / ".tdd" / "issue-12-branch-base").write_text("abc1234def5678\n")
    monkeypatch.setattr(os, "environ", {"CALLERS_OWN": "kept"})
    environments = []

    def fake_run_script(name, *args, env=None, **_):
        if os.path.basename(name) == "detach-leaf.sh":
            environments.append(env)
        return (3 if os.path.basename(name) == "stop-requested.sh" else 0), "", ""

    monkeypatch.setattr(fused, "run_script", fake_run_script)
    run = verify_branch.BranchRun("12", str(wt), {"fast_cmd": "make unit"})

    branch_review.start_reviewer(run, "verdict-branch", ".tdd/verify-branch.reason")

    assert environments == [{"CALLERS_OWN": "kept", "VERI_TEST_CMD": "make unit", "VERI_ISSUE": "12"}]


def test_6600_passed_tip_returns_the_tip_the_worktrees_passed_file_holds_with_no_review_and_no_repair(
        monkeypatch, tmp_path):
    branch_review = importlib.import_module("veri.branch_review")
    verify_branch = importlib.import_module("veri.verify_branch")
    wt = tmp_path / ".tdd" / "wt" / "12"
    (wt / ".tdd").mkdir(parents=True)
    (wt / ".tdd" / "issue-12-branch-passed").write_text("abc1234def5678\n")
    elsewhere = tmp_path / "elsewhere"
    elsewhere.mkdir()
    monkeypatch.chdir(elsewhere)
    calls = []
    run = verify_branch.BranchRun("12", str(wt), {"fast_cmd": "make unit"})

    result = branch_review.passed_tip(run, "abc1234def5678", lambda *a: calls.append(("review", a)),
                                      lambda *a: calls.append(("repair", a)))

    assert (result, calls) == (("abc1234def5678", None), [])


def test_6600_passed_tip_returns_the_reviews_stage_exit_when_the_passed_file_holds_another_tip(tmp_path):
    branch_review = importlib.import_module("veri.branch_review")
    verify_branch = importlib.import_module("veri.verify_branch")
    wt = tmp_path / ".tdd" / "wt" / "12"
    (wt / ".tdd").mkdir(parents=True)
    (wt / ".tdd" / "issue-12-branch-passed").write_text("0000000aaaaaaa\n")
    run = verify_branch.BranchRun("12", str(wt), {"fast_cmd": "make unit"})
    reviewed = []

    def review(handed):
        reviewed.append(handed)
        return None, 3

    result = branch_review.passed_tip(run, "abc1234def5678", review, lambda n, wt: 0)

    assert (result, reviewed) == ((None, 3), [run])


def test_6600_passed_tip_returns_exit_2_with_no_repair_when_there_is_no_passed_file_and_the_review_answers_leaf_code_2(
        tmp_path):
    branch_review = importlib.import_module("veri.branch_review")
    verify_branch = importlib.import_module("veri.verify_branch")
    wt = tmp_path / ".tdd" / "wt" / "12"
    (wt / ".tdd").mkdir(parents=True)
    run = verify_branch.BranchRun("12", str(wt), {"fast_cmd": "make unit"})
    repairs = []

    result = branch_review.passed_tip(run, "abc1234def5678", lambda handed: (2, None),
                                      lambda *a: repairs.append(a))

    assert (result, repairs) == ((None, 2), [])


def test_6600_passed_tip_returns_what_repair_answers_for_the_run_when_the_review_answers_leaf_code_1(tmp_path):
    branch_review = importlib.import_module("veri.branch_review")
    verify_branch = importlib.import_module("veri.verify_branch")
    wt = tmp_path / ".tdd" / "wt" / "12"
    (wt / ".tdd").mkdir(parents=True)
    run = verify_branch.BranchRun("12", str(wt), {"fast_cmd": "make unit"})
    repairs = []

    def repair(n, worktree):
        repairs.append((n, worktree))
        return 0

    result = branch_review.passed_tip(run, "abc1234def5678", lambda handed: (1, None), repair)

    assert (result, repairs) == ((None, 0), [("12", str(wt))])


def test_6600_passed_tip_stops_stage_1_with_gits_exit_code_and_writes_no_passed_file_when_the_head_read_fails(
        monkeypatch, tmp_path):
    fused = importlib.import_module("veri.fused")
    branch_review = importlib.import_module("veri.branch_review")
    verify_branch = importlib.import_module("veri.verify_branch")
    wt = tmp_path / ".tdd" / "wt" / "12"
    (wt / ".tdd").mkdir(parents=True)

    def fake_run_script(name, *args, **_):
        return (128 if (name, *args) == ("git", "rev-parse", "HEAD") else 0), "", ""

    monkeypatch.setattr(fused, "run_script", fake_run_script)
    run = verify_branch.BranchRun("12", str(wt), {"fast_cmd": "make unit"})

    with pytest.raises(fused.Stop) as stopped:
        branch_review.passed_tip(run, "abc1234def5678", lambda handed: (0, None), lambda *a: 0)

    assert (stopped.value.where, stopped.value.code, (wt / ".tdd" / "issue-12-branch-passed").exists()) == (
        "1", 128, False)


def test_6600_passed_tip_returns_the_worktrees_stripped_head_after_a_review_that_answers_leaf_code_0(
        monkeypatch, tmp_path):
    fused = importlib.import_module("veri.fused")
    branch_review = importlib.import_module("veri.branch_review")
    verify_branch = importlib.import_module("veri.verify_branch")
    wt = tmp_path / ".tdd" / "wt" / "12"
    (wt / ".tdd").mkdir(parents=True)
    elsewhere = tmp_path / "elsewhere"
    elsewhere.mkdir()
    monkeypatch.chdir(elsewhere)

    def fake_run_script(name, *args, cwd=None, **_):
        if (name, *args) != ("git", "rev-parse", "HEAD"):
            return 0, "", ""
        return 0, ("fedcba9876543\n" if cwd == str(wt) else "9999999999999\n"), ""

    monkeypatch.setattr(fused, "run_script", fake_run_script)
    run = verify_branch.BranchRun("12", str(wt), {"fast_cmd": "make unit"})

    result = branch_review.passed_tip(run, "abc1234def5678", lambda handed: (0, None), lambda *a: 0)

    assert result == ("fedcba9876543", None)


def test_6600_passed_tip_leaves_the_tip_read_after_a_review_that_answers_leaf_code_0_in_the_worktrees_passed_file(
        monkeypatch, tmp_path):
    fused = importlib.import_module("veri.fused")
    branch_review = importlib.import_module("veri.branch_review")
    verify_branch = importlib.import_module("veri.verify_branch")
    wt = tmp_path / ".tdd" / "wt" / "12"
    (wt / ".tdd").mkdir(parents=True)
    elsewhere = tmp_path / "elsewhere"
    elsewhere.mkdir()
    monkeypatch.chdir(elsewhere)

    def fake_run_script(name, *args, **_):
        return 0, ("fedcba9876543\n" if (name, *args) == ("git", "rev-parse", "HEAD") else ""), ""

    monkeypatch.setattr(fused, "run_script", fake_run_script)
    run = verify_branch.BranchRun("12", str(wt), {"fast_cmd": "make unit"})

    branch_review.passed_tip(run, "abc1234def5678", lambda handed: (0, None), lambda *a: 0)

    passed = wt / ".tdd" / "issue-12-branch-passed"
    assert (passed.read_text() if passed.exists() else None) == "fedcba9876543\n"


def test_6600_passed_tip_returns_leaf_code_4_unchanged_as_the_stages_exit(monkeypatch, tmp_path):
    fused = importlib.import_module("veri.fused")
    branch_review = importlib.import_module("veri.branch_review")
    verify_branch = importlib.import_module("veri.verify_branch")
    wt = tmp_path / ".tdd" / "wt" / "12"
    (wt / ".tdd").mkdir(parents=True)
    monkeypatch.setattr(fused, "run_script", lambda *a, **kw: (0, "fedcba9876543\n", ""))
    run = verify_branch.BranchRun("12", str(wt), {"fast_cmd": "make unit"})

    result = branch_review.passed_tip(run, "abc1234def5678", lambda handed: (4, None), lambda *a: 0)

    assert result == (None, 4)


def test_6600_a_stop_pending_at_launch_ends_verify_branch_stopped_at_1_with_no_leaf_started(
        monkeypatch, capsys, tmp_path):
    fused = importlib.import_module("veri.fused")
    verify_branch = importlib.import_module("veri.verify_branch")
    wt = tmp_path / ".tdd" / "wt" / "12"
    (wt / ".tdd").mkdir(parents=True)
    (tmp_path / ".git").mkdir()
    (tmp_path / ".tdd" / "issue-12-branch-base").write_text("abc1234def5678\n")
    started = []

    def fake_run_script(name, *args, **_):
        if os.path.basename(name) == "detach-leaf.sh":
            started.append(args)
        return 0, ("now\n" if os.path.basename(name) == "stop-requested.sh" else ""), ""

    monkeypatch.setattr(fused, "run_script", fake_run_script)
    run = verify_branch.BranchRun("12", str(wt), {"fast_cmd": "make unit"})

    result = verify_branch.launch_and_wait(run)

    assert (result, capsys.readouterr().out.splitlines()[-1], started) == (
        (None, 1), "stopped at 1 stop-requested.sh exit 0 now", [])
