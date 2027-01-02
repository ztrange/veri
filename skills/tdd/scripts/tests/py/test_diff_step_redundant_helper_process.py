"""Cases for diff-step.sh on a ⟦redundant-case⟧ removal step whose deleted cases used a helper (PRD 060.5, #6105) that start a real process."""
import ast
import importlib
import os
import subprocess

import pytest

import repo_builder
from diff_step_redundant_process_support import DELETED, KEPT, REDUNDANT, REPORT, STAYS, SUITE, removal_repo


def tree_state(wt):
    """(SUITE's text, HEAD sha, tracked changes) of <wt>."""
    status = subprocess.run(["git", "-C", str(wt), "status", "--porcelain", "--untracked-files=no"],
                            capture_output=True, text=True, check=True)
    return (wt / SUITE).read_text(), repo_builder.git(wt, "rev-parse", "HEAD"), status.stdout.strip()


@pytest.mark.process("diff-step's git calls in a repository built by repo_builder")
def test_6105_a_helper_the_leaf_deleted_with_an_unproven_case_is_put_back_and_the_proven_case_stays_deleted(
        tmp_path, monkeypatch, run_cli):
    fused = importlib.import_module("veri.fused")
    diff_step = importlib.import_module("veri.diff_step")
    real = fused.run_script
    proven, proven_kept = SUITE + "::test_adds_once_more", "tests/test_sum.py::test_adds_twice"
    helper = "\n\ndef two_and_three():\n    return add(2, 3)\n"
    unproven_redundant = "\n\ndef test_adds_again():\n    assert two_and_three() == 5\n"
    proven_redundant = "\n\ndef test_adds_once_more():\n    assert add(3, 3) == 6\n"
    step = ("delete the redundant cases %s, covered by kept %s: both add two numbers; %s, covered by kept %s: "
            "both add twice; delete only those cases, no production code "
            "⟦redundant-case⟧ ⟦diff-checked⟧ ⟦criterion 1⟧" % (DELETED, KEPT, proven, proven_kept))
    report = REPORT + "REMOVED: %s | %s | %s | .tdd/redundant-2.patch\n" % (SUITE, proven, proven_kept)
    wt, _ = removal_repo(tmp_path, **{SUITE: STAYS + helper + unproven_redundant + proven_redundant})
    (wt / ".tdd" / "issue-12.md").write_text("# Plan for #12\n\n- [ ] %s\n" % step)
    repo_builder.commit_all(wt, "plan: one removal step for two cases")
    launched, left = [], {}

    def answer(name, *args, cwd=None, env=None, **kw):
        script = os.path.basename(name)
        if script == "git":
            return real(name, *args, cwd=cwd, env=env, **kw)
        if script == "mutation-parity.sh":
            with open(os.path.join(cwd, args[0]), encoding="utf-8") as table:
                return (1 if DELETED in table.read() else 0), "", ""
        if script == "detach-leaf.sh":
            launched.append(args[1])
            if args[1] == "develop-diff":
                (wt / ".tdd" / "develop-diff.out").write_text(report)
                repo_builder.commit_all(wt, "test: delete the redundant cases (#12)", **{SUITE: STAYS})
        if script == "step-tick.sh":
            left["at_tick"] = tree_state(wt)
        return {"extract-result.sh": (0, report), "stop-requested.sh": (3, ""),
                "diff-leaf-deviation.sh": (3, "")}.get(script, (0, "")) + ("",)

    monkeypatch.setattr(fused, "run_script", answer)
    code, out, err = run_cli(diff_step, ["12"], cwd=str(tmp_path))

    assert code == 0, out + err
    assert launched == ["develop-diff", "verdict-diff"]
    text, _, changes = left["at_tick"]
    assert (text, changes) == (STAYS + helper + unproven_redundant, "")


@pytest.mark.process("diff-step's git calls in a repository built by repo_builder")
def test_6105_a_helper_only_the_proven_case_used_stays_deleted_when_the_unproven_case_is_put_back(
        tmp_path, monkeypatch, run_cli):
    fused = importlib.import_module("veri.fused")
    diff_step = importlib.import_module("veri.diff_step")
    real = fused.run_script
    proven, proven_kept = SUITE + "::test_adds_once_more", "tests/test_sum.py::test_adds_twice"
    helper = "\n\ndef three_and_three():\n    return add(3, 3)\n"
    proven_redundant = "\n\ndef test_adds_once_more():\n    assert three_and_three() == 6\n"
    step = ("delete the redundant cases %s, covered by kept %s: both add two numbers; %s, covered by kept %s: "
            "both add twice; delete only those cases, no production code "
            "⟦redundant-case⟧ ⟦diff-checked⟧ ⟦criterion 1⟧" % (DELETED, KEPT, proven, proven_kept))
    report = REPORT + "REMOVED: %s | %s | %s | .tdd/redundant-2.patch\n" % (SUITE, proven, proven_kept)
    wt, _ = removal_repo(tmp_path, **{SUITE: STAYS + REDUNDANT + helper + proven_redundant})
    (wt / ".tdd" / "issue-12.md").write_text("# Plan for #12\n\n- [ ] %s\n" % step)
    repo_builder.commit_all(wt, "plan: one removal step for two cases")
    launched, left = [], {}

    def answer(name, *args, cwd=None, env=None, **kw):
        script = os.path.basename(name)
        if script == "git":
            return real(name, *args, cwd=cwd, env=env, **kw)
        if script == "mutation-parity.sh":
            with open(os.path.join(cwd, args[0]), encoding="utf-8") as table:
                return (1 if DELETED in table.read() else 0), "", ""
        if script == "detach-leaf.sh":
            launched.append(args[1])
            if args[1] == "develop-diff":
                (wt / ".tdd" / "develop-diff.out").write_text(report)
                repo_builder.commit_all(wt, "test: delete the redundant cases (#12)", **{SUITE: STAYS})
        if script == "step-tick.sh":
            left["at_tick"] = tree_state(wt)
        return {"extract-result.sh": (0, report), "stop-requested.sh": (3, ""),
                "diff-leaf-deviation.sh": (3, "")}.get(script, (0, "")) + ("",)

    monkeypatch.setattr(fused, "run_script", answer)
    code, out, err = run_cli(diff_step, ["12"], cwd=str(tmp_path))

    assert code == 0, out + err
    assert launched == ["develop-diff", "verdict-diff"]
    text, _, changes = left["at_tick"]
    assert ast.unparse(ast.parse(text)) == ast.unparse(ast.parse(STAYS + REDUNDANT))
    assert changes == ""


@pytest.mark.process("diff-step's git calls in a repository built by repo_builder")
@pytest.mark.parametrize("proven_only", [
    "\n\ndef three():\n    return 3\n\n\ndef three_and_three():\n    return add(three(), three())\n"
    "\n\ndef test_adds_once_more():\n    assert three_and_three() == 6\n",
    "\n\nSIX = 6\n\n\ndef test_adds_once_more():\n    assert add(3, 3) == SIX\n",
], ids=["helper-of-a-helper", "module-constant"])
def test_6105_what_only_the_proven_case_needs_stays_deleted_when_the_unproven_case_is_put_back(
        proven_only, tmp_path, monkeypatch, run_cli):
    fused = importlib.import_module("veri.fused")
    diff_step = importlib.import_module("veri.diff_step")
    real = fused.run_script
    proven, proven_kept = SUITE + "::test_adds_once_more", "tests/test_sum.py::test_adds_twice"
    step = ("delete the redundant cases %s, covered by kept %s: both add two numbers; %s, covered by kept %s: "
            "both add twice; delete only those cases, no production code "
            "⟦redundant-case⟧ ⟦diff-checked⟧ ⟦criterion 1⟧" % (DELETED, KEPT, proven, proven_kept))
    report = REPORT + "REMOVED: %s | %s | %s | .tdd/redundant-2.patch\n" % (SUITE, proven, proven_kept)
    wt, _ = removal_repo(tmp_path, **{SUITE: STAYS + REDUNDANT + proven_only})
    (wt / ".tdd" / "issue-12.md").write_text("# Plan for #12\n\n- [ ] %s\n" % step)
    repo_builder.commit_all(wt, "plan: one removal step for two cases")
    launched, left = [], {}

    def answer(name, *args, cwd=None, env=None, **kw):
        script = os.path.basename(name)
        if script == "git":
            return real(name, *args, cwd=cwd, env=env, **kw)
        if script == "mutation-parity.sh":
            with open(os.path.join(cwd, args[0]), encoding="utf-8") as table:
                return (1 if DELETED in table.read() else 0), "", ""
        if script == "detach-leaf.sh":
            launched.append(args[1])
            if args[1] == "develop-diff":
                (wt / ".tdd" / "develop-diff.out").write_text(report)
                repo_builder.commit_all(wt, "test: delete the redundant cases (#12)", **{SUITE: STAYS})
        if script == "step-tick.sh":
            left["at_tick"] = tree_state(wt)
        return {"extract-result.sh": (0, report), "stop-requested.sh": (3, ""),
                "diff-leaf-deviation.sh": (3, "")}.get(script, (0, "")) + ("",)

    monkeypatch.setattr(fused, "run_script", answer)
    code, out, err = run_cli(diff_step, ["12"], cwd=str(tmp_path))

    assert code == 0, out + err
    assert launched == ["develop-diff", "verdict-diff"]
    text, _, changes = left["at_tick"]
    assert ast.unparse(ast.parse(text)) == ast.unparse(ast.parse(STAYS + REDUNDANT))
    assert changes == ""
