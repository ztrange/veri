"""Cases for diff-step.sh on a ⟦redundant-case⟧ removal step (PRD 060.5, #6104) that start a real process."""
import functools
import importlib
import os

import pytest

import repo_builder

SUITE = "tests/test_calc.py"
DELETED = SUITE + "::test_adds_again"
KEPT = "tests/test_sum.py::test_adds"
PATCH = ".tdd/redundant.patch"
STEP = ("delete the redundant case %s, covered by %s: both add two numbers "
        "⟦redundant-case⟧ ⟦diff-checked⟧ ⟦criterion 1⟧" % (DELETED, KEPT))
STAYS = "from calc import add\n\n\ndef test_adds_zero():\n    assert add(0, 0) == 0\n"
REDUNDANT = "\n\ndef test_adds_again():\n    assert add(2, 3) == 5\n"
BREAK = ("--- a/calc.py\n+++ b/calc.py\n@@ -1,2 +1,2 @@\n def add(a, b):\n-    return a + b\n"
         "+    return a - b\n")
REPORT = "SUITE: make unit 2 passed\nREMOVED: %s | %s | %s | %s\n" % (SUITE, DELETED, KEPT, PATCH)


def removal_repo(tmp_path, **files):
    """(worktree, step base sha) of a run whose one open step is STEP, the base holding SUITE and <files>."""
    wt = repo_builder.new_repo(tmp_path / ".tdd" / "wt" / "12")
    rule = importlib.import_module("veri.ensure_run_state_ignored").RULE
    (wt / ".tdd").mkdir()
    (wt / ".tdd" / "issue-12.md").write_text("# Plan for #12\n\n- [ ] %s\n" % STEP)
    base = repo_builder.commit_all(wt, "plan", **{SUITE: STAYS + REDUNDANT,
                                                  ".gitignore": "".join(line + "\n" for line in rule), **files})
    (wt / ".tdd" / "issue-12-preflight").write_text("worktree=%s\nfast_cmd=make unit\n" % wt)
    (wt / ".tdd" / "issue-12-branch-base").write_text(base + "\n")
    (wt / ".tdd" / "issue-12-spec.md").write_text("# spec\n")
    return wt, base


def tree_state(wt):
    """(SUITE's text, HEAD sha, tracked changes) of <wt>."""
    return ((wt / SUITE).read_text(), repo_builder.git(wt, "rev-parse", "HEAD"),
            repo_builder.git(wt, "status", "--porcelain", "--untracked-files=no"))


def run_step(tmp_path, monkeypatch, run_cli, fake):
    """diff-step.sh 12 in-process, to exit 0: git runs for real, any other script is fake(script, args, run_real)."""
    fused = importlib.import_module("veri.fused")
    real = fused.run_script

    def answer(name, *args, **kw):
        script = os.path.basename(name)
        run_real = functools.partial(real, name, *args, **kw)
        return run_real() if script == "git" else fake(script, args, run_real)

    monkeypatch.setattr(fused, "run_script", answer)
    code, out, err = run_cli(importlib.import_module("veri.diff_step"), ["12"], cwd=str(tmp_path))
    assert code == 0, out + err


@pytest.mark.process("diff-step's git calls in a repository built by repo_builder, and mutation-parity.sh running real pytest")
def test_6104_a_proven_removal_step_runs_mutation_parity_on_the_base_case_file_and_keeps_the_deletion(
        tmp_path, monkeypatch, run_cli):
    wt, base = removal_repo(tmp_path, **{
        "calc.py": "def add(a, b):\n    return a + b\n",
        "tests/test_sum.py": "from calc import add\n\n\ndef test_adds():\n    assert add(1, 1) == 2\n"})
    calls, proofs, left = [], [], {}

    def leaf():
        (wt / PATCH).write_text(BREAK)
        (wt / ".tdd" / "develop-diff.out").write_text(REPORT)
        left["sha"] = repo_builder.commit_all(wt, "test: delete the redundant case (#12)", **{SUITE: STAYS})

    def fake(script, args, run_real):
        calls.append((script, args[1] if script == "detach-leaf.sh" else None))
        if script == "mutation-parity.sh":
            with open(wt / args[0], encoding="utf-8") as table:
                rows = table.read().splitlines()
            case_file = (wt / SUITE).read_text()
            answered = run_real()
            proofs.append((rows, case_file, answered[0]))
            return answered
        if script == "detach-leaf.sh" and args[1] == "develop-diff":
            leaf()
        if script == "step-tick.sh":
            left["at_tick"] = tree_state(wt)
        return {"extract-result.sh": (0, REPORT), "stop-requested.sh": (3, ""),
                "diff-leaf-deviation.sh": (3, "")}.get(script, (0, "")) + ("",)

    run_step(tmp_path, monkeypatch, run_cli, fake)

    assert proofs == [(["\t".join([SUITE, DELETED, "covered", KEPT, PATCH])], STAYS + REDUNDANT, 0)]
    order = [call for call in calls if call[0] in ("diff-leaf-deviation.sh", "mutation-parity.sh", "step-tick.sh")
             or call == ("detach-leaf.sh", "verdict-diff")]
    assert order == [("diff-leaf-deviation.sh", None), ("mutation-parity.sh", None),
                     ("detach-leaf.sh", "verdict-diff"), ("step-tick.sh", None)]
    assert left["at_tick"] == (STAYS, left["sha"], "")


@pytest.mark.process("diff-step's git calls in a repository built by repo_builder")
@pytest.mark.parametrize("parity_exit", [1, 2])
def test_6104_an_unproven_removal_step_is_reset_to_the_step_base_and_ticked_with_nothing_deleted(
        parity_exit, tmp_path, monkeypatch, run_cli):
    wt, base = removal_repo(tmp_path)
    launched, at_tick = [], []

    def fake(script, args, run_real):
        if script == "detach-leaf.sh":
            launched.append(args[1])
            if args[1] == "develop-diff":
                (wt / ".tdd" / "develop-diff.out").write_text(REPORT)
                repo_builder.commit_all(wt, "test: delete the redundant case (#12)", **{SUITE: STAYS})
        if script == "step-tick.sh":
            at_tick.append(tree_state(wt))
        return {"extract-result.sh": (0, REPORT), "stop-requested.sh": (3, ""), "diff-leaf-deviation.sh": (3, ""),
                "mutation-parity.sh": (parity_exit, "")}.get(script, (0, "")) + ("",)

    run_step(tmp_path, monkeypatch, run_cli, fake)

    assert launched == ["develop-diff"]
    assert at_tick == [(STAYS + REDUNDANT, base, "")]
