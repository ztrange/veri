"""In-process cases for veri/branch_review.py, the branch verifier's review of a run's branch."""
import importlib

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
