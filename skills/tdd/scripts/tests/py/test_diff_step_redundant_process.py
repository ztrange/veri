"""Cases for diff-step.sh on a ⟦redundant-case⟧ removal step (PRD 060.5, #6104) that start a real process."""
import ast
import importlib
import os
import re
import subprocess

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
    repo_builder.git(wt, "config", "user.name", "veri")
    repo_builder.git(wt, "config", "user.email", "veri@example.test")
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
    status = subprocess.run(["git", "-C", str(wt), "status", "--porcelain", "--untracked-files=no"],
                            capture_output=True, text=True, check=True)
    return (wt / SUITE).read_text(), repo_builder.git(wt, "rev-parse", "HEAD"), status.stdout.strip()


@pytest.mark.process("diff-step's git calls in a repository built by repo_builder, and mutation-parity.sh running real pytest")
def test_6104_a_proven_removal_step_runs_mutation_parity_on_the_base_case_file_and_keeps_the_deletion(
        tmp_path, monkeypatch, run_cli):
    fused = importlib.import_module("veri.fused")
    diff_step = importlib.import_module("veri.diff_step")
    real = fused.run_script
    wt, base = removal_repo(tmp_path, **{
        "calc.py": "def add(a, b):\n    return a + b\n",
        "tests/test_sum.py": "from calc import add\n\n\ndef test_adds():\n    assert add(1, 1) == 2\n"})
    calls, proofs, left = [], [], {}

    def leaf():
        (wt / PATCH).write_text(BREAK)
        (wt / ".tdd" / "develop-diff.out").write_text(REPORT)
        left["sha"] = repo_builder.commit_all(wt, "test: delete the redundant case (#12)", **{SUITE: STAYS})

    def answer(name, *args, cwd=None, env=None, **kw):
        script = os.path.basename(name)
        if script == "git":
            return real(name, *args, cwd=cwd, env=env, **kw)
        calls.append((script, args[1] if script == "detach-leaf.sh" else None))
        if script == "mutation-parity.sh":
            with open(os.path.join(cwd, args[0]), encoding="utf-8") as table:
                rows = table.read().splitlines()
            case_file = (wt / SUITE).read_text()
            answered = real(name, *args, cwd=cwd, env=env, **kw)
            proofs.append((rows, case_file, answered[0]))
            return answered
        if script == "detach-leaf.sh" and args[1] == "develop-diff":
            leaf()
        if script == "step-tick.sh":
            left["at_tick"] = tree_state(wt)
        return {"extract-result.sh": (0, REPORT), "stop-requested.sh": (3, ""),
                "diff-leaf-deviation.sh": (3, "")}.get(script, (0, "")) + ("",)

    monkeypatch.setattr(fused, "run_script", answer)
    code, out, err = run_cli(diff_step, ["12"], cwd=str(tmp_path))

    assert code == 0, out + err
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
    fused = importlib.import_module("veri.fused")
    diff_step = importlib.import_module("veri.diff_step")
    real = fused.run_script
    wt, base = removal_repo(tmp_path)
    launched, at_tick = [], []

    def answer(name, *args, cwd=None, env=None, **kw):
        script = os.path.basename(name)
        if script == "git":
            return real(name, *args, cwd=cwd, env=env, **kw)
        if script == "detach-leaf.sh":
            launched.append(args[1])
            if args[1] == "develop-diff":
                (wt / ".tdd" / "develop-diff.out").write_text(REPORT)
                repo_builder.commit_all(wt, "test: delete the redundant case (#12)", **{SUITE: STAYS})
        if script == "step-tick.sh":
            at_tick.append(tree_state(wt))
        return {"extract-result.sh": (0, REPORT), "stop-requested.sh": (3, ""), "diff-leaf-deviation.sh": (3, ""),
                "mutation-parity.sh": (parity_exit, "")}.get(script, (0, "")) + ("",)

    monkeypatch.setattr(fused, "run_script", answer)
    code, out, err = run_cli(diff_step, ["12"], cwd=str(tmp_path))

    assert code == 0, out + err
    assert launched == ["develop-diff"]
    assert at_tick == [(STAYS + REDUNDANT, base, "")]


@pytest.mark.process("diff-step's git calls in a repository built by repo_builder")
def test_6104_a_rejected_proven_removal_step_is_reset_and_ticked_with_nothing_deleted_and_no_rejected_record(
        tmp_path, monkeypatch, run_cli):
    fused = importlib.import_module("veri.fused")
    diff_step = importlib.import_module("veri.diff_step")
    real = fused.run_script
    wt, base = removal_repo(tmp_path)
    launched, at_tick = [], []

    def answer(name, *args, cwd=None, env=None, **kw):
        script = os.path.basename(name)
        if script == "git":
            return real(name, *args, cwd=cwd, env=env, **kw)
        if script == "detach-leaf.sh":
            launched.append(args[1])
            if args[1] == "develop-diff":
                (wt / ".tdd" / "develop-diff.out").write_text(REPORT)
                repo_builder.commit_all(wt, "test: delete the redundant case (#12)", **{SUITE: STAYS})
        if script == "step-tick.sh":
            at_tick.append(tree_state(wt))
        if script == "wait-leaf.sh" and args[0] == "verdict-diff":
            return 1, "", ""
        return {"extract-result.sh": (0, REPORT), "stop-requested.sh": (3, ""),
                "diff-leaf-deviation.sh": (3, "")}.get(script, (0, "")) + ("",)

    monkeypatch.setattr(fused, "run_script", answer)
    code, out, err = run_cli(diff_step, ["12"], cwd=str(tmp_path))

    assert code == 0, out + err
    assert launched == ["develop-diff", "verdict-diff"]
    assert at_tick == [(STAYS + REDUNDANT, base, "")]
    assert not (wt / ".tdd" / "issue-12-diff-step-rejected-wait").exists()


@pytest.mark.process("diff-step's git calls in a repository built by repo_builder")
def test_6104_a_removal_step_that_changes_another_file_is_reset_with_no_parity_run_and_no_verifier(
        tmp_path, monkeypatch, run_cli):
    fused = importlib.import_module("veri.fused")
    diff_step = importlib.import_module("veri.diff_step")
    real = fused.run_script
    wt, base = removal_repo(tmp_path, **{"calc.py": "def add(a, b):\n    return a + b\n"})
    launched, parity_runs, at_tick = [], [], []

    def answer(name, *args, cwd=None, env=None, **kw):
        script = os.path.basename(name)
        if script == "git":
            return real(name, *args, cwd=cwd, env=env, **kw)
        if script == "mutation-parity.sh":
            parity_runs.append(args)
        if script == "detach-leaf.sh":
            launched.append(args[1])
            if args[1] == "develop-diff":
                (wt / ".tdd" / "develop-diff.out").write_text(REPORT)
                repo_builder.commit_all(wt, "test: delete the redundant case (#12)", **{
                    SUITE: STAYS, "calc.py": "def add(a, b):\n    return b + a\n"})
        if script == "step-tick.sh":
            at_tick.append(tree_state(wt))
        return {"extract-result.sh": (0, REPORT), "stop-requested.sh": (3, ""),
                "diff-leaf-deviation.sh": (3, "")}.get(script, (0, "")) + ("",)

    monkeypatch.setattr(fused, "run_script", answer)
    code, out, err = run_cli(diff_step, ["12"], cwd=str(tmp_path))

    assert code == 0, out + err
    assert parity_runs == []
    assert launched == ["develop-diff"]
    assert at_tick == [(STAYS + REDUNDANT, base, "")]


@pytest.mark.process("diff-step's git calls in a repository built by repo_builder")
@pytest.mark.parametrize("report", [
    "SUITE: make unit 2 passed\n",
    REPORT.replace(KEPT, "tests/test_sum.py::test_other"),
], ids=["no-removed-line", "another-kept-case"])
def test_6104_a_removal_step_with_no_readable_removed_line_is_reset_to_the_step_base_and_ticked_with_nothing_deleted(
        report, tmp_path, monkeypatch, run_cli):
    fused = importlib.import_module("veri.fused")
    diff_step = importlib.import_module("veri.diff_step")
    real = fused.run_script
    wt, base = removal_repo(tmp_path)
    launched, at_tick = [], []

    def answer(name, *args, cwd=None, env=None, **kw):
        script = os.path.basename(name)
        if script == "git":
            return real(name, *args, cwd=cwd, env=env, **kw)
        if script == "detach-leaf.sh":
            launched.append(args[1])
            if args[1] == "develop-diff":
                (wt / ".tdd" / "develop-diff.out").write_text(report)
                repo_builder.commit_all(wt, "test: delete the redundant case (#12)", **{SUITE: STAYS})
        if script == "step-tick.sh":
            at_tick.append(tree_state(wt))
        return {"extract-result.sh": (0, report), "stop-requested.sh": (3, ""),
                "diff-leaf-deviation.sh": (3, "")}.get(script, (0, "")) + ("",)

    monkeypatch.setattr(fused, "run_script", answer)
    code, out, err = run_cli(diff_step, ["12"], cwd=str(tmp_path))

    assert code == 0, out + err
    assert launched == ["develop-diff"]
    assert at_tick == [(STAYS + REDUNDANT, base, "")]


@pytest.mark.process("diff-step's git calls in a repository built by repo_builder")
@pytest.mark.parametrize("suite", ["`%s`" % SUITE, DELETED, "tests/test_gone.py"],
                         ids=["backticked", "node-id", "missing-path"])
def test_6104_a_removal_step_whose_removed_suite_is_not_the_deleted_cases_file_is_reset_and_ticked_with_no_bail(
        suite, tmp_path, monkeypatch, run_cli):
    fused = importlib.import_module("veri.fused")
    diff_step = importlib.import_module("veri.diff_step")
    real = fused.run_script
    wt, base = removal_repo(tmp_path)
    report = REPORT.replace("REMOVED: %s |" % SUITE, "REMOVED: %s |" % suite)
    launched, at_tick = [], []

    def answer(name, *args, cwd=None, env=None, **kw):
        script = os.path.basename(name)
        if script == "git":
            return real(name, *args, cwd=cwd, env=env, **kw)
        if script == "detach-leaf.sh":
            launched.append(args[1])
            if args[1] == "develop-diff":
                (wt / ".tdd" / "develop-diff.out").write_text(report)
                repo_builder.commit_all(wt, "test: delete the redundant case (#12)", **{SUITE: STAYS})
        if script == "step-tick.sh":
            at_tick.append(tree_state(wt))
        return {"extract-result.sh": (0, report), "stop-requested.sh": (3, ""),
                "diff-leaf-deviation.sh": (3, "")}.get(script, (0, "")) + ("",)

    monkeypatch.setattr(fused, "run_script", answer)
    code, out, err = run_cli(diff_step, ["12"], cwd=str(tmp_path))

    assert code == 0, out + err
    assert launched == ["develop-diff"]
    assert at_tick == [(STAYS + REDUNDANT, base, "")]


@pytest.mark.process("diff-step's git calls in a repository built by repo_builder")
@pytest.mark.parametrize("deleted,kept", [
    (DELETED + "[1+2]", KEPT),
    (DELETED + "[a b]", KEPT),
    (DELETED, KEPT + "[a/b]"),
], ids=["deleted-with-plus", "deleted-with-space", "kept-with-slash"])
def test_6104_a_removal_step_reads_a_parametrized_case_id_whole_and_keeps_the_proven_deletion(
        deleted, kept, tmp_path, monkeypatch, run_cli):
    fused = importlib.import_module("veri.fused")
    diff_step = importlib.import_module("veri.diff_step")
    real = fused.run_script
    wt, base = removal_repo(tmp_path)
    ledger = wt / ".tdd" / "issue-12.md"
    ledger.write_text(ledger.read_text().replace(DELETED, deleted).replace(KEPT, kept))
    repo_builder.commit_all(wt, "plan: name the parametrized case")
    report = "SUITE: make unit 2 passed\nREMOVED: %s | %s | %s | %s\n" % (SUITE, deleted, kept, PATCH)
    rows, left = [], {}

    def answer(name, *args, cwd=None, env=None, **kw):
        script = os.path.basename(name)
        if script == "git":
            return real(name, *args, cwd=cwd, env=env, **kw)
        if script == "mutation-parity.sh":
            with open(os.path.join(cwd, args[0]), encoding="utf-8") as table:
                rows.extend(table.read().splitlines())
        if script == "detach-leaf.sh" and args[1] == "develop-diff":
            (wt / ".tdd" / "develop-diff.out").write_text(report)
            left["sha"] = repo_builder.commit_all(wt, "test: delete the redundant case (#12)", **{SUITE: STAYS})
        if script == "step-tick.sh":
            left["at_tick"] = tree_state(wt)
        return {"extract-result.sh": (0, report), "stop-requested.sh": (3, ""),
                "diff-leaf-deviation.sh": (3, "")}.get(script, (0, "")) + ("",)

    monkeypatch.setattr(fused, "run_script", answer)
    code, out, err = run_cli(diff_step, ["12"], cwd=str(tmp_path))

    assert code == 0, out + err
    assert rows == ["\t".join([SUITE, deleted, "covered", kept, PATCH])]
    assert left["at_tick"] == (STAYS, left["sha"], "")


@pytest.mark.process("diff-step's git calls in a repository built by repo_builder")
def test_6104_a_proven_removal_that_deletes_the_cases_whole_file_is_kept_and_ticked_with_no_bail(
        tmp_path, monkeypatch, run_cli):
    fused = importlib.import_module("veri.fused")
    diff_step = importlib.import_module("veri.diff_step")
    real = fused.run_script
    wt, base = removal_repo(tmp_path)
    left = {}

    def answer(name, *args, cwd=None, env=None, **kw):
        script = os.path.basename(name)
        if script == "git":
            return real(name, *args, cwd=cwd, env=env, **kw)
        if script == "detach-leaf.sh" and args[1] == "develop-diff":
            (wt / ".tdd" / "develop-diff.out").write_text(REPORT)
            (wt / SUITE).unlink()
            left["sha"] = repo_builder.commit_all(wt, "test: delete the redundant case (#12)")
        if script == "step-tick.sh":
            left["at_tick"] = ((wt / SUITE).exists(), repo_builder.git(wt, "rev-parse", "HEAD"),
                               repo_builder.git(wt, "status", "--porcelain", "--untracked-files=no"))
        return {"extract-result.sh": (0, REPORT), "stop-requested.sh": (3, ""),
                "diff-leaf-deviation.sh": (3, "")}.get(script, (0, "")) + ("",)

    monkeypatch.setattr(fused, "run_script", answer)
    code, out, err = run_cli(diff_step, ["12"], cwd=str(tmp_path))

    assert code == 0, out + err
    assert left["at_tick"] == (False, left["sha"], "")


@pytest.mark.process("diff-step's git calls in a repository built by repo_builder")
def test_6105_a_removal_step_of_two_cases_in_two_files_proves_each_row_alone_and_keeps_both_deletions(
        tmp_path, monkeypatch, run_cli):
    fused = importlib.import_module("veri.fused")
    diff_step = importlib.import_module("veri.diff_step")
    real = fused.run_script
    other, other_patch = "tests/test_more.py", ".tdd/redundant-2.patch"
    other_deleted, other_kept = other + "::test_adds_once_more", "tests/test_sum.py::test_adds_twice"
    other_stays = "def test_nothing():\n    pass\n"
    other_redundant = "\n\ndef test_adds_once_more():\n    pass\n"
    step = ("delete the redundant cases %s, covered by kept %s: both add two numbers; %s, covered by kept %s: "
            "both add twice; delete only those cases, no production code "
            "⟦redundant-case⟧ ⟦diff-checked⟧ ⟦criterion 1⟧" % (DELETED, KEPT, other_deleted, other_kept))
    report = REPORT + "REMOVED: %s | %s | %s | %s\n" % (other, other_deleted, other_kept, other_patch)
    wt, base = removal_repo(tmp_path, **{other: other_stays + other_redundant})
    (wt / ".tdd" / "issue-12.md").write_text("# Plan for #12\n\n- [ ] %s\n" % step)
    repo_builder.commit_all(wt, "plan: one removal step for two cases")
    proofs, verified, left = [], [], {}

    def files():
        return (wt / SUITE).read_text(), (wt / other).read_text()

    def answer(name, *args, cwd=None, env=None, **kw):
        script = os.path.basename(name)
        if script == "git":
            return real(name, *args, cwd=cwd, env=env, **kw)
        if script == "mutation-parity.sh":
            with open(os.path.join(cwd, args[0]), encoding="utf-8") as table:
                proofs.append((table.read().splitlines(), files()))
        if script == "detach-leaf.sh" and args[1] == "develop-diff":
            (wt / ".tdd" / "develop-diff.out").write_text(report)
            left["sha"] = repo_builder.commit_all(wt, "test: delete the redundant cases (#12)",
                                                  **{SUITE: STAYS, other: other_stays})
        if script == "detach-leaf.sh" and args[1] == "verdict-diff":
            verified.append(args[args.index("--step") + 1])
        if script == "step-tick.sh":
            left["at_tick"] = (files(), tree_state(wt)[1:])
        return {"extract-result.sh": (0, report), "stop-requested.sh": (3, ""),
                "diff-leaf-deviation.sh": (3, "")}.get(script, (0, "")) + ("",)

    monkeypatch.setattr(fused, "run_script", answer)
    code, out, err = run_cli(diff_step, ["12"], cwd=str(tmp_path))

    assert code == 0, out + err
    before = (STAYS + REDUNDANT, other_stays + other_redundant)
    assert proofs == [(["\t".join([SUITE, DELETED, "covered", KEPT, PATCH])], before),
                      (["\t".join([other, other_deleted, "covered", other_kept, other_patch])], before)]
    assert len(verified) == 1 and DELETED in verified[0] and other_deleted in verified[0]
    assert left["at_tick"] == ((STAYS, other_stays), (left["sha"], ""))


@pytest.mark.process("diff-step's git calls in a repository built by repo_builder")
@pytest.mark.parametrize("parity_exit", [1, 2, None], ids=["parity-exit-1", "parity-exit-2", "no-removed-line"])
def test_6105_a_removal_step_keeps_the_proven_deletion_and_restores_the_unproven_case_in_a_test_commit(
        parity_exit, tmp_path, monkeypatch, run_cli):
    fused = importlib.import_module("veri.fused")
    diff_step = importlib.import_module("veri.diff_step")
    real = fused.run_script
    proven, proven_kept = SUITE + "::test_adds_once_more", "tests/test_sum.py::test_adds_twice"
    proven_redundant = "\n\ndef test_adds_once_more():\n    assert add(3, 3) == 6\n"
    step = ("delete the redundant cases %s, covered by kept %s: both add two numbers; %s, covered by kept %s: "
            "both add twice; delete only those cases, no production code "
            "⟦redundant-case⟧ ⟦diff-checked⟧ ⟦criterion 1⟧" % (DELETED, KEPT, proven, proven_kept))
    unproven_line = "REMOVED: %s | %s | %s | %s\n" % (SUITE, DELETED, KEPT, PATCH)
    proven_line = "REMOVED: %s | %s | %s | .tdd/redundant-2.patch\n" % (SUITE, proven, proven_kept)
    report = "SUITE: make unit 2 passed\n" + ("" if parity_exit is None else unproven_line) + proven_line
    wt, base = removal_repo(tmp_path, **{SUITE: STAYS + REDUNDANT + proven_redundant})
    (wt / ".tdd" / "issue-12.md").write_text("# Plan for #12\n\n- [ ] %s\n" % step)
    repo_builder.commit_all(wt, "plan: one removal step for two cases")
    launched, verified, left = [], [], {}

    def answer(name, *args, cwd=None, env=None, **kw):
        script = os.path.basename(name)
        if script == "git":
            return real(name, *args, cwd=cwd, env=env, **kw)
        if script == "mutation-parity.sh":
            with open(os.path.join(cwd, args[0]), encoding="utf-8") as table:
                unproven = DELETED in table.read()
            return (parity_exit if unproven else 0), "", ""
        if script == "detach-leaf.sh":
            launched.append(args[1])
            if args[1] == "develop-diff":
                (wt / ".tdd" / "develop-diff.out").write_text(report)
                left["sha"] = repo_builder.commit_all(wt, "test: delete the redundant cases (#12)", **{SUITE: STAYS})
            if args[1] == "verdict-diff":
                verified.append(tree_state(wt))
        if script == "step-tick.sh":
            left["at_tick"] = tree_state(wt)
        return {"extract-result.sh": (0, report), "stop-requested.sh": (3, ""),
                "diff-leaf-deviation.sh": (3, "")}.get(script, (0, "")) + ("",)

    monkeypatch.setattr(fused, "run_script", answer)
    code, out, err = run_cli(diff_step, ["12"], cwd=str(tmp_path))

    assert code == 0, out + err
    assert launched == ["develop-diff", "verdict-diff"]
    text, head, changes = left["at_tick"]
    assert (text, changes) == (STAYS + REDUNDANT, "")
    assert verified == [left["at_tick"]]
    assert repo_builder.git(wt, "rev-parse", head + "^") == left["sha"]
    assert repo_builder.git(wt, "log", "-1", "--format=%s", head).startswith("test:")


@pytest.mark.process("diff-step's git calls in a repository built by repo_builder")
def test_6105_the_verifier_step_text_of_a_partly_proven_removal_names_the_proven_case_and_not_the_restored_one(
        tmp_path, monkeypatch, run_cli):
    fused = importlib.import_module("veri.fused")
    diff_step = importlib.import_module("veri.diff_step")
    real = fused.run_script
    proven, proven_kept = SUITE + "::test_adds_once_more", "tests/test_sum.py::test_adds_twice"
    step = ("delete the redundant cases %s, covered by kept %s: both add two numbers; %s, covered by kept %s: "
            "both add twice; delete only those cases, no production code "
            "⟦redundant-case⟧ ⟦diff-checked⟧ ⟦criterion 1⟧" % (DELETED, KEPT, proven, proven_kept))
    report = REPORT + "REMOVED: %s | %s | %s | .tdd/redundant-2.patch\n" % (SUITE, proven, proven_kept)
    wt, _ = removal_repo(tmp_path, **{
        SUITE: STAYS + REDUNDANT + "\n\ndef test_adds_once_more():\n    assert add(3, 3) == 6\n"})
    ledger = wt / ".tdd" / "issue-12.md"
    ledger.write_text("# Plan for #12\n\n- [ ] %s\n" % step)
    repo_builder.commit_all(wt, "plan: one removal step for two cases")
    verified, left = [], {}

    def answer(name, *args, cwd=None, env=None, **kw):
        script = os.path.basename(name)
        if script == "git":
            return real(name, *args, cwd=cwd, env=env, **kw)
        if script == "mutation-parity.sh":
            with open(os.path.join(cwd, args[0]), encoding="utf-8") as table:
                return (1 if DELETED in table.read() else 0), "", ""
        if script == "detach-leaf.sh":
            if args[1] == "develop-diff":
                (wt / ".tdd" / "develop-diff.out").write_text(report)
                repo_builder.commit_all(wt, "test: delete the redundant cases (#12)", **{SUITE: STAYS})
            if args[1] == "verdict-diff":
                verified.append(args[args.index("--step") + 1])
        if script == "step-tick.sh":
            left["ledger"] = ledger.read_text()
        return {"extract-result.sh": (0, report), "stop-requested.sh": (3, ""),
                "diff-leaf-deviation.sh": (3, "")}.get(script, (0, "")) + ("",)

    monkeypatch.setattr(fused, "run_script", answer)
    code, out, err = run_cli(diff_step, ["12"], cwd=str(tmp_path))

    assert code == 0, out + err
    assert len(verified) == 1
    assert "%s, covered by kept %s: both add twice" % (proven, proven_kept) in verified[0]
    assert DELETED not in verified[0] and "both add two numbers" not in verified[0]
    assert left["ledger"] == "# Plan for #12\n\n- [ ] %s\n" % step


@pytest.mark.process("diff-step's git calls in a repository built by repo_builder")
def test_6105_an_unproven_case_the_leaf_never_deleted_gets_no_commit_and_the_step_goes_on_to_the_verifier(
        tmp_path, monkeypatch, run_cli):
    fused = importlib.import_module("veri.fused")
    diff_step = importlib.import_module("veri.diff_step")
    real = fused.run_script
    proven, proven_kept = SUITE + "::test_adds_once_more", "tests/test_sum.py::test_adds_twice"
    step = ("delete the redundant cases %s, covered by kept %s: both add two numbers; %s, covered by kept %s: "
            "both add twice; delete only those cases, no production code "
            "⟦redundant-case⟧ ⟦diff-checked⟧ ⟦criterion 1⟧" % (DELETED, KEPT, proven, proven_kept))
    report = "SUITE: make unit 2 passed\nREMOVED: %s | %s | %s | .tdd/redundant-2.patch\n" % (
        SUITE, proven, proven_kept)
    wt, _ = removal_repo(tmp_path, **{
        SUITE: STAYS + REDUNDANT + "\n\ndef test_adds_once_more():\n    assert add(3, 3) == 6\n"})
    (wt / ".tdd" / "issue-12.md").write_text("# Plan for #12\n\n- [ ] %s\n" % step)
    repo_builder.commit_all(wt, "plan: one removal step for two cases")
    launched, left = [], {}

    def answer(name, *args, cwd=None, env=None, **kw):
        script = os.path.basename(name)
        if script == "git":
            return real(name, *args, cwd=cwd, env=env, **kw)
        if script == "detach-leaf.sh":
            launched.append(args[1])
            if args[1] == "develop-diff":
                (wt / ".tdd" / "develop-diff.out").write_text(report)
                left["sha"] = repo_builder.commit_all(wt, "test: delete the redundant case (#12)",
                                                      **{SUITE: STAYS + REDUNDANT})
        if script == "step-tick.sh":
            left["at_tick"] = tree_state(wt)
        return {"extract-result.sh": (0, report), "stop-requested.sh": (3, ""),
                "diff-leaf-deviation.sh": (3, "")}.get(script, (0, "")) + ("",)

    monkeypatch.setattr(fused, "run_script", answer)
    code, out, err = run_cli(diff_step, ["12"], cwd=str(tmp_path))

    assert code == 0, out + err
    assert launched == ["develop-diff", "verdict-diff"]
    assert left["at_tick"] == (STAYS + REDUNDANT, left["sha"], "")


ONCE_MORE = "    def test_adds_once_more(self):\n        assert add(3, 3) == 6\n"
NEGATIVES = "    def test_adds_negatives(self):\n        assert add(-1, -1) == -2\n"


@pytest.mark.process("diff-step's git calls in a repository built by repo_builder")
@pytest.mark.parametrize("node,proven_redundant,kept_class", [
    ("test_adds_once_more", "\n\nasync def test_adds_once_more():\n    assert add(3, 3) == 6\n", ""),
    ("TestAdd::test_adds_once_more", "\n\nclass TestAdd:\n" + ONCE_MORE + "\n" + NEGATIVES,
     "\n\nclass TestAdd:\n" + NEGATIVES),
    ("TestAdd::test_adds_once_more", "\n\nclass TestAdd:\n" + ONCE_MORE, ""),
    ("TestAdd::test_adds_once_more", '\n\nclass TestAdd:\n    """Addition."""\n\n' + ONCE_MORE, ""),
], ids=["async-def", "method-of-a-class-with-other-cases", "only-method-of-a-class",
        "only-method-of-a-class-with-a-docstring"])
def test_6105_a_proven_case_of_any_form_stays_deleted_when_an_unproven_case_of_its_file_is_restored(
        node, proven_redundant, kept_class, tmp_path, monkeypatch, run_cli):
    fused = importlib.import_module("veri.fused")
    diff_step = importlib.import_module("veri.diff_step")
    real = fused.run_script
    proven, proven_kept = SUITE + "::" + node, "tests/test_sum.py::test_adds_twice"
    step = ("delete the redundant cases %s, covered by kept %s: both add two numbers; %s, covered by kept %s: "
            "both add twice; delete only those cases, no production code "
            "⟦redundant-case⟧ ⟦diff-checked⟧ ⟦criterion 1⟧" % (DELETED, KEPT, proven, proven_kept))
    report = REPORT + "REMOVED: %s | %s | %s | .tdd/redundant-2.patch\n" % (SUITE, proven, proven_kept)
    wt, base = removal_repo(tmp_path, **{SUITE: STAYS + REDUNDANT + proven_redundant})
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
                left["sha"] = repo_builder.commit_all(wt, "test: delete the redundant cases (#12)",
                                                      **{SUITE: STAYS + kept_class})
        if script == "step-tick.sh":
            left["at_tick"] = tree_state(wt)
        return {"extract-result.sh": (0, report), "stop-requested.sh": (3, ""),
                "diff-leaf-deviation.sh": (3, "")}.get(script, (0, "")) + ("",)

    monkeypatch.setattr(fused, "run_script", answer)
    code, out, err = run_cli(diff_step, ["12"], cwd=str(tmp_path))

    assert code == 0, out + err
    assert launched == ["develop-diff", "verdict-diff"]
    text, head, changes = left["at_tick"]
    assert [line for line in text.splitlines() if line] == [
        line for line in (STAYS + REDUNDANT + kept_class).splitlines() if line]
    assert changes == ""
    assert repo_builder.git(wt, "rev-parse", head + "^") == left["sha"]


@pytest.mark.process("diff-step's git calls in a repository built by repo_builder")
def test_6105_two_unproven_cases_of_one_file_are_each_restored_in_a_test_commit_of_their_own(
        tmp_path, monkeypatch, run_cli):
    fused = importlib.import_module("veri.fused")
    diff_step = importlib.import_module("veri.diff_step")
    real = fused.run_script
    second, proven = SUITE + "::test_adds_twice_over", SUITE + "::test_adds_once_more"
    second_redundant = "\n\ndef test_adds_twice_over():\n    assert add(4, 4) == 8\n"
    proven_redundant = "\n\ndef test_adds_once_more():\n    assert add(3, 3) == 6\n"
    second_kept, proven_kept = "tests/test_sum.py::test_adds_twice", "tests/test_sum.py::test_adds_thrice"
    step = ("delete the redundant cases %s, covered by kept %s: both add two numbers; %s, covered by kept %s: "
            "both add twice; %s, covered by kept %s: both add thrice; delete only those cases, no production code "
            "⟦redundant-case⟧ ⟦diff-checked⟧ ⟦criterion 1⟧"
            % (DELETED, KEPT, second, second_kept, proven, proven_kept))
    report = REPORT + "".join(
        "REMOVED: %s | %s | %s | %s\n" % (SUITE, deleted, kept, patch) for deleted, kept, patch in
        [(second, second_kept, ".tdd/redundant-2.patch"), (proven, proven_kept, ".tdd/redundant-3.patch")])
    wt, base = removal_repo(tmp_path, **{SUITE: STAYS + REDUNDANT + second_redundant + proven_redundant})
    (wt / ".tdd" / "issue-12.md").write_text("# Plan for #12\n\n- [ ] %s\n" % step)
    repo_builder.commit_all(wt, "plan: one removal step for three cases")
    launched, left = [], {}

    def answer(name, *args, cwd=None, env=None, **kw):
        script = os.path.basename(name)
        if script == "git":
            return real(name, *args, cwd=cwd, env=env, **kw)
        if script == "mutation-parity.sh":
            with open(os.path.join(cwd, args[0]), encoding="utf-8") as table:
                return (0 if proven in table.read() else 1), "", ""
        if script == "detach-leaf.sh":
            launched.append(args[1])
            if args[1] == "develop-diff":
                (wt / ".tdd" / "develop-diff.out").write_text(report)
                left["sha"] = repo_builder.commit_all(wt, "test: delete the redundant cases (#12)", **{SUITE: STAYS})
        if script == "step-tick.sh":
            left["at_tick"] = tree_state(wt)
        return {"extract-result.sh": (0, report), "stop-requested.sh": (3, ""),
                "diff-leaf-deviation.sh": (3, "")}.get(script, (0, "")) + ("",)

    monkeypatch.setattr(fused, "run_script", answer)
    code, out, err = run_cli(diff_step, ["12"], cwd=str(tmp_path))

    assert code == 0, out + err
    assert launched == ["develop-diff", "verdict-diff"]
    text, head, changes = left["at_tick"]
    assert (text, changes) == (STAYS + REDUNDANT + second_redundant, "")
    commits = repo_builder.git(wt, "rev-list", "--reverse", left["sha"] + ".." + head).split()
    assert len(commits) == 2
    assert all(repo_builder.git(wt, "log", "-1", "--format=%s", sha).startswith("test:") for sha in commits)
    back = [{node for node in (DELETED, second, proven)
             if "def %s(" % node.rpartition("::")[2] in repo_builder.git(wt, "show", "%s:%s" % (sha, SUITE))}
            for sha in commits]
    assert len(back[0]) == 1 and back[1] == {DELETED, second}


@pytest.mark.process("diff-step's git calls in a repository built by repo_builder")
def test_6105_an_unproven_instance_of_a_parametrized_test_is_put_back_without_its_proven_sibling(
        tmp_path, monkeypatch, run_cli):
    fused = importlib.import_module("veri.fused")
    diff_step = importlib.import_module("veri.diff_step")
    real = fused.run_script
    test = SUITE + "::test_adds_value"
    proven, unproven, kept = test + "[1]", test + "[2]", test + "[3]"
    suite = ("import pytest\n" + STAYS + '\n\n@pytest.mark.parametrize("value", [1, 2, 3])\n'
             "def test_adds_value(value):\n    assert add(value, 0) == value\n")
    step = ("delete the redundant cases %s, covered by kept %s: both add zero; %s, covered by kept %s: "
            "both add zero; delete only those cases, no production code "
            "⟦redundant-case⟧ ⟦diff-checked⟧ ⟦criterion 1⟧" % (proven, kept, unproven, kept))
    report = "SUITE: make unit 2 passed\n" + "".join(
        "REMOVED: %s | %s | %s | %s\n" % (SUITE, deleted, kept, patch) for deleted, patch in
        [(proven, PATCH), (unproven, ".tdd/redundant-2.patch")])
    wt, base = removal_repo(tmp_path, **{SUITE: suite})
    (wt / ".tdd" / "issue-12.md").write_text("# Plan for #12\n\n- [ ] %s\n" % step)
    repo_builder.commit_all(wt, "plan: one removal step for two instances")
    launched, left = [], {}

    def answer(name, *args, cwd=None, env=None, **kw):
        script = os.path.basename(name)
        if script == "git":
            return real(name, *args, cwd=cwd, env=env, **kw)
        if script == "mutation-parity.sh":
            with open(os.path.join(cwd, args[0]), encoding="utf-8") as table:
                return (1 if unproven in table.read() else 0), "", ""
        if script == "detach-leaf.sh":
            launched.append(args[1])
            if args[1] == "develop-diff":
                (wt / ".tdd" / "develop-diff.out").write_text(report)
                repo_builder.commit_all(wt, "test: delete the redundant cases (#12)",
                                        **{SUITE: suite.replace("[1, 2, 3]", "[3]")})
        if script == "step-tick.sh":
            left["at_tick"] = tree_state(wt)
        return {"extract-result.sh": (0, report), "stop-requested.sh": (3, ""),
                "diff-leaf-deviation.sh": (3, "")}.get(script, (0, "")) + ("",)

    monkeypatch.setattr(fused, "run_script", answer)
    code, out, err = run_cli(diff_step, ["12"], cwd=str(tmp_path))

    assert code == 0, out + err
    assert launched == ["develop-diff", "verdict-diff"]
    text, _, changes = left["at_tick"]
    values = [ast.literal_eval(decorator.args[1]) for node in ast.parse(text).body
              if isinstance(node, ast.FunctionDef) and node.name == "test_adds_value"
              for decorator in node.decorator_list]
    assert ["%s[%s]" % (test, value) for found in values for value in found] == [unproven, kept]

    def outside_the_values(source):
        return re.sub(r'(parametrize\("value", )\[[^\]]*\]', r"\1[]", source)

    assert outside_the_values(text) == outside_the_values(suite)
    assert changes == ""


@pytest.mark.process("diff-step's git calls in a repository built by repo_builder")
def test_6105_a_proven_parametrized_instance_stays_deleted_when_an_unproven_case_of_another_file_is_restored(
        tmp_path, monkeypatch, run_cli):
    fused = importlib.import_module("veri.fused")
    diff_step = importlib.import_module("veri.diff_step")
    real = fused.run_script
    test = SUITE + "::test_adds_value"
    proven, proven_kept = test + "[1]", test + "[2]"
    other, other_patch = "tests/test_more.py", ".tdd/redundant-2.patch"
    unproven, unproven_kept = other + "::test_adds_once_more", "tests/test_sum.py::test_adds_twice"
    suite = ("import pytest\n" + STAYS + '\n\n@pytest.mark.parametrize("value", [1, 2])\n'
             "def test_adds_value(value):\n    assert add(value, 0) == value\n")
    deleted_suite = suite.replace("[1, 2]", "[2]")
    other_stays = "def test_nothing():\n    pass\n"
    other_redundant = "\n\ndef test_adds_once_more():\n    pass\n"
    step = ("delete the redundant cases %s, covered by kept %s: both add zero; %s, covered by kept %s: "
            "both add twice; delete only those cases, no production code "
            "⟦redundant-case⟧ ⟦diff-checked⟧ ⟦criterion 1⟧" % (proven, proven_kept, unproven, unproven_kept))
    report = "SUITE: make unit 2 passed\nREMOVED: %s | %s | %s | %s\nREMOVED: %s | %s | %s | %s\n" % (
        SUITE, proven, proven_kept, PATCH, other, unproven, unproven_kept, other_patch)
    wt, base = removal_repo(tmp_path, **{SUITE: suite, other: other_stays + other_redundant})
    (wt / ".tdd" / "issue-12.md").write_text("# Plan for #12\n\n- [ ] %s\n" % step)
    repo_builder.commit_all(wt, "plan: one removal step for two cases")
    launched, left = [], {}

    def answer(name, *args, cwd=None, env=None, **kw):
        script = os.path.basename(name)
        if script == "git":
            return real(name, *args, cwd=cwd, env=env, **kw)
        if script == "mutation-parity.sh":
            with open(os.path.join(cwd, args[0]), encoding="utf-8") as table:
                return (1 if unproven in table.read() else 0), "", ""
        if script == "detach-leaf.sh":
            launched.append(args[1])
            if args[1] == "develop-diff":
                (wt / ".tdd" / "develop-diff.out").write_text(report)
                repo_builder.commit_all(wt, "test: delete the redundant cases (#12)",
                                        **{SUITE: deleted_suite, other: other_stays})
        if script == "step-tick.sh":
            left["at_tick"] = ((wt / SUITE).read_text(), (wt / other).read_text(), tree_state(wt)[2])
        return {"extract-result.sh": (0, report), "stop-requested.sh": (3, ""),
                "diff-leaf-deviation.sh": (3, "")}.get(script, (0, "")) + ("",)

    monkeypatch.setattr(fused, "run_script", answer)
    code, out, err = run_cli(diff_step, ["12"], cwd=str(tmp_path))

    assert code == 0, out + err
    assert launched == ["develop-diff", "verdict-diff"]
    assert left["at_tick"] == (deleted_suite, other_stays + other_redundant, "")


@pytest.mark.process("diff-step's git calls in a repository built by repo_builder")
@pytest.mark.parametrize("argnames,entries,ids,instances", [
    ("value", ["1", "2", "3"], ["one", "two", "three"], ["one", "two", "three"]),
    ("value", ['pytest.param(%d, id="%s")' % pair for pair in [(1, "one"), (2, "two"), (3, "three")]], None,
     ["one", "two", "three"]),
    ("value,zero", ["(1, 0)", "(2, 0)", "(3, 0)"], None, ["1-0", "2-0", "3-0"]),
    ("value", ["-1", "2", "3"], None, ["-1", "2", "3"]),
], ids=["ids-list", "pytest-param-id", "tuple-of-values", "negative-number"])
def test_6105_a_proven_instance_of_any_id_form_stays_deleted_when_its_unproven_sibling_is_put_back(
        argnames, entries, ids, instances, tmp_path, monkeypatch, run_cli):
    fused = importlib.import_module("veri.fused")
    diff_step = importlib.import_module("veri.diff_step")
    real = fused.run_script
    proven, unproven, kept = ["%s::test_adds_value[%s]" % (SUITE, instance) for instance in instances]

    def suite_of(first):
        listed = ", ".join(entries[index] for index in first)
        named = "" if ids is None else ", ids=[%s]" % ", ".join('"%s"' % ids[index] for index in first)
        return ('import pytest\n%s\n\n@pytest.mark.parametrize("%s", [%s]%s)\ndef test_adds_value(%s):\n'
                "    assert add(value, 0) == value\n" % (STAYS, argnames, listed, named, argnames.replace(",", ", ")))

    suite = suite_of([0, 1, 2])
    step = ("delete the redundant cases %s, covered by kept %s: both add zero; %s, covered by kept %s: "
            "both add zero; delete only those cases, no production code "
            "⟦redundant-case⟧ ⟦diff-checked⟧ ⟦criterion 1⟧" % (proven, kept, unproven, kept))
    report = "SUITE: make unit 2 passed\n" + "".join(
        "REMOVED: %s | %s | %s | %s\n" % (SUITE, deleted, kept, patch) for deleted, patch in
        [(proven, PATCH), (unproven, ".tdd/redundant-2.patch")])
    wt, base = removal_repo(tmp_path, **{SUITE: suite})
    (wt / ".tdd" / "issue-12.md").write_text("# Plan for #12\n\n- [ ] %s\n" % step)
    repo_builder.commit_all(wt, "plan: one removal step for two instances")
    launched, left = [], {}

    def answer(name, *args, cwd=None, env=None, **kw):
        script = os.path.basename(name)
        if script == "git":
            return real(name, *args, cwd=cwd, env=env, **kw)
        if script == "mutation-parity.sh":
            with open(os.path.join(cwd, args[0]), encoding="utf-8") as table:
                return (1 if unproven in table.read() else 0), "", ""
        if script == "detach-leaf.sh":
            launched.append(args[1])
            if args[1] == "develop-diff":
                (wt / ".tdd" / "develop-diff.out").write_text(report)
                repo_builder.commit_all(wt, "test: delete the redundant cases (#12)", **{SUITE: suite_of([2])})
        if script == "step-tick.sh":
            left["at_tick"] = tree_state(wt)
        return {"extract-result.sh": (0, report), "stop-requested.sh": (3, ""),
                "diff-leaf-deviation.sh": (3, "")}.get(script, (0, "")) + ("",)

    monkeypatch.setattr(fused, "run_script", answer)
    code, out, err = run_cli(diff_step, ["12"], cwd=str(tmp_path))

    assert code == 0, out + err
    assert launched == ["develop-diff", "verdict-diff"]
    text, _, changes = left["at_tick"]
    assert ast.dump(ast.parse(text)) == ast.dump(ast.parse(suite_of([1, 2])))
    assert changes == ""


@pytest.mark.process("diff-step's git calls in a repository built by repo_builder")
@pytest.mark.parametrize("declared,decorators,thinned,instance,kept_instance", [
    ("VALUES = [1, 2, 3]\n", '@pytest.mark.parametrize("value", VALUES)\ndef test_adds_value(value):\n',
     ("[1, 2, 3]", "[2, 3]"), "1", "3"),
    ("", '@pytest.mark.parametrize("zero", [0])\n@pytest.mark.parametrize("value", [1, 2, 3])\n'
     "def test_adds_value(value, zero):\n", ("[1, 2, 3]", "[2, 3]"), "1-0", "3-0"),
], ids=["value-list-is-a-name", "stacked-parametrize"])
def test_6105_a_proven_instance_the_decorator_cannot_single_out_is_put_back_with_its_unproven_neighbour(
        declared, decorators, thinned, instance, kept_instance, tmp_path, monkeypatch, run_cli):
    fused = importlib.import_module("veri.fused")
    diff_step = importlib.import_module("veri.diff_step")
    real = fused.run_script
    test = SUITE + "::test_adds_value"
    inseparable, kept = "%s[%s]" % (test, instance), "%s[%s]" % (test, kept_instance)
    proven, proven_kept = SUITE + "::test_adds_once_more", "tests/test_sum.py::test_adds_twice"
    proven_redundant = "\n\ndef test_adds_once_more():\n    assert add(3, 3) == 6\n"
    parametrized = "\n\n" + declared + decorators + "    assert add(value, 0) == value\n"
    suite = "import pytest\n" + STAYS + REDUNDANT + proven_redundant + parametrized
    deleted_suite = "import pytest\n" + STAYS + parametrized.replace(*thinned)
    step = ("delete the redundant cases %s, covered by kept %s: both add zero; %s, covered by kept %s: "
            "both add two numbers; %s, covered by kept %s: both add twice; delete only those cases, no production code "
            "⟦redundant-case⟧ ⟦diff-checked⟧ ⟦criterion 1⟧" % (inseparable, kept, DELETED, KEPT, proven, proven_kept))
    report = "SUITE: make unit 2 passed\n" + "".join(
        "REMOVED: %s | %s | %s | %s\n" % (SUITE, deleted, its_kept, patch) for deleted, its_kept, patch in
        [(inseparable, kept, PATCH), (DELETED, KEPT, ".tdd/redundant-2.patch"),
         (proven, proven_kept, ".tdd/redundant-3.patch")])
    wt, base = removal_repo(tmp_path, **{SUITE: suite})
    (wt / ".tdd" / "issue-12.md").write_text("# Plan for #12\n\n- [ ] %s\n" % step)
    repo_builder.commit_all(wt, "plan: one removal step for three cases")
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
                repo_builder.commit_all(wt, "test: delete the redundant cases (#12)", **{SUITE: deleted_suite})
        if script == "step-tick.sh":
            left["at_tick"] = tree_state(wt)
        return {"extract-result.sh": (0, report), "stop-requested.sh": (3, ""),
                "diff-leaf-deviation.sh": (3, "")}.get(script, (0, "")) + ("",)

    monkeypatch.setattr(fused, "run_script", answer)
    code, out, err = run_cli(diff_step, ["12"], cwd=str(tmp_path))

    assert code == 0, out + err
    assert launched == ["develop-diff", "verdict-diff"]
    text, _, changes = left["at_tick"]
    assert ast.dump(ast.parse(text)) == ast.dump(ast.parse("import pytest\n" + STAYS + REDUNDANT + parametrized))
    assert changes == ""


@pytest.mark.process("diff-step's git calls in a repository built by repo_builder")
@pytest.mark.parametrize("parametrized,thinned,instance,kept_instance", [
    ('@pytest.mark.parametrize("value", [1, 2, 3], ids=str)\ndef test_adds_value(value):\n'
     "    assert add(value, 0) == value\n", ("[1, 2, 3]", "[2, 3]"), "test_adds_value[1]", "test_adds_value[3]"),
    ('@pytest.mark.parametrize("value", [1, 2, 3])\nclass TestAdds:\n    def test_adds_value(self, value):\n'
     "        assert add(value, 0) == value\n", ("[1, 2, 3]", "[2, 3]"),
     "TestAdds::test_adds_value[1]", "TestAdds::test_adds_value[3]"),
    ('@pytest.mark.parametrize("value", [pytest.param(1), pytest.param(2), pytest.param(3)])\n'
     "def test_adds_value(value):\n    assert add(value, 0) == value\n", ("pytest.param(1), ", ""),
     "test_adds_value[1]", "test_adds_value[3]"),
    ('@pytest.mark.parametrize("value", [[1], [2], [3]])\ndef test_adds_value(value):\n'
     "    assert add(value, []) == value\n", ("[[1], ", "["), "test_adds_value[value0]", "test_adds_value[value2]"),
    ('@pytest.mark.parametrize("value", [1, 1, 2])\ndef test_adds_value(value):\n'
     "    assert add(value, 0) == value\n", ("[1, 1, 2]", "[1, 2]"), "test_adds_value[1_0]", "test_adds_value[2]"),
], ids=["ids-function", "class-parametrize", "pytest-param-without-id", "non-literal-value", "equal-values"])
def test_6105_a_proven_instance_of_any_other_uncuttable_form_is_put_back_with_no_bail(
        parametrized, thinned, instance, kept_instance, tmp_path, monkeypatch, run_cli):
    fused = importlib.import_module("veri.fused")
    diff_step = importlib.import_module("veri.diff_step")
    real = fused.run_script
    inseparable, kept = "%s::%s" % (SUITE, instance), "%s::%s" % (SUITE, kept_instance)
    proven, proven_kept = SUITE + "::test_adds_once_more", "tests/test_sum.py::test_adds_twice"
    proven_redundant = "\n\ndef test_adds_once_more():\n    assert add(3, 3) == 6\n"
    head, parametrized = "import pytest\n" + STAYS, "\n\n" + parametrized
    suite = head + REDUNDANT + proven_redundant + parametrized
    deleted_suite = head + parametrized.replace(*thinned)
    step = ("delete the redundant cases %s, covered by kept %s: both add zero; %s, covered by kept %s: "
            "both add two numbers; %s, covered by kept %s: both add twice; delete only those cases, no production code "
            "⟦redundant-case⟧ ⟦diff-checked⟧ ⟦criterion 1⟧" % (inseparable, kept, DELETED, KEPT, proven, proven_kept))
    report = "SUITE: make unit 2 passed\n" + "".join(
        "REMOVED: %s | %s | %s | %s\n" % (SUITE, deleted, its_kept, patch) for deleted, its_kept, patch in
        [(inseparable, kept, PATCH), (DELETED, KEPT, ".tdd/redundant-2.patch"),
         (proven, proven_kept, ".tdd/redundant-3.patch")])
    wt, base = removal_repo(tmp_path, **{SUITE: suite})
    (wt / ".tdd" / "issue-12.md").write_text("# Plan for #12\n\n- [ ] %s\n" % step)
    repo_builder.commit_all(wt, "plan: one removal step for three cases")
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
                repo_builder.commit_all(wt, "test: delete the redundant cases (#12)", **{SUITE: deleted_suite})
        if script == "step-tick.sh":
            left["at_tick"] = tree_state(wt)
        return {"extract-result.sh": (0, report), "stop-requested.sh": (3, ""),
                "diff-leaf-deviation.sh": (3, "")}.get(script, (0, "")) + ("",)

    monkeypatch.setattr(fused, "run_script", answer)
    code, out, err = run_cli(diff_step, ["12"], cwd=str(tmp_path))

    assert code == 0, out + err
    assert launched == ["develop-diff", "verdict-diff"]
    text, _, changes = left["at_tick"]
    assert ast.dump(ast.parse(text)) == ast.dump(ast.parse(head + REDUNDANT + parametrized))
    assert changes == ""


@pytest.mark.process("diff-step's git calls in a repository built by repo_builder")
def test_6105_a_proven_instance_whose_value_list_is_passed_by_keyword_is_put_back_beside_a_proven_deletion(
        tmp_path, monkeypatch, run_cli):
    fused = importlib.import_module("veri.fused")
    diff_step = importlib.import_module("veri.diff_step")
    real = fused.run_script
    inseparable, kept = SUITE + "::test_adds_value[1]", SUITE + "::test_adds_value[2]"
    proven, proven_kept = SUITE + "::test_adds_once_more", "tests/test_sum.py::test_adds_twice"
    proven_redundant = "\n\ndef test_adds_once_more():\n    assert add(3, 3) == 6\n"
    head = "import pytest\n" + STAYS
    parametrized = ('\n\n@pytest.mark.parametrize("value", argvalues=[1, 2])\n'
                    "def test_adds_value(value):\n    assert add(value, 0) == value\n")
    step = ("delete the redundant cases %s, covered by kept %s: both add zero; %s, covered by kept %s: "
            "both add two numbers; %s, covered by kept %s: both add twice; delete only those cases, no production code "
            "⟦redundant-case⟧ ⟦diff-checked⟧ ⟦criterion 1⟧" % (inseparable, kept, DELETED, KEPT, proven, proven_kept))
    report = "SUITE: make unit 2 passed\n" + "".join(
        "REMOVED: %s | %s | %s | %s\n" % (SUITE, deleted, its_kept, patch) for deleted, its_kept, patch in
        [(inseparable, kept, PATCH), (DELETED, KEPT, ".tdd/redundant-2.patch"),
         (proven, proven_kept, ".tdd/redundant-3.patch")])
    wt, _ = removal_repo(tmp_path, **{SUITE: head + REDUNDANT + proven_redundant + parametrized})
    (wt / ".tdd" / "issue-12.md").write_text("# Plan for #12\n\n- [ ] %s\n" % step)
    repo_builder.commit_all(wt, "plan: one removal step for three cases")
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
                repo_builder.commit_all(wt, "test: delete the redundant cases (#12)",
                                        **{SUITE: head + parametrized.replace("[1, 2]", "[2]")})
        if script == "step-tick.sh":
            left["at_tick"] = tree_state(wt)
        return {"extract-result.sh": (0, report), "stop-requested.sh": (3, ""),
                "diff-leaf-deviation.sh": (3, "")}.get(script, (0, "")) + ("",)

    monkeypatch.setattr(fused, "run_script", answer)
    code, out, err = run_cli(diff_step, ["12"], cwd=str(tmp_path))

    assert code == 0, out + err
    assert launched == ["develop-diff", "verdict-diff"]
    text, _, changes = left["at_tick"]
    assert text == head + REDUNDANT + parametrized
    assert changes == ""


@pytest.mark.process("diff-step's git calls in a repository built by repo_builder")
@pytest.mark.parametrize("parametrized,thinned,instance,kept_instance", [
    ('@pytest.mark.parametrize("value", [pytest.param(1), pytest.param(2), pytest.param(3)])\n'
     "def test_adds_value(value):\n    assert add(value, 0) == value\n", ("pytest.param(1), ", ""),
     "test_adds_value[1]", "test_adds_value[3]"),
    ('@pytest.mark.parametrize("value", [[1], [2], [3]])\ndef test_adds_value(value):\n'
     "    assert add(value, []) == value\n", ("[[1], ", "["), "test_adds_value[value0]", "test_adds_value[value2]"),
    ('@pytest.mark.parametrize("value", [1, 1, 2])\ndef test_adds_value(value):\n'
     "    assert add(value, 0) == value\n", ("[1, 1, 2]", "[1, 2]"), "test_adds_value[1_0]", "test_adds_value[2]"),
], ids=["pytest-param-without-id", "non-literal-value", "equal-values"])
def test_6105_a_removal_step_whose_only_proven_instance_cannot_be_singled_out_is_ticked_with_nothing_deleted(
        parametrized, thinned, instance, kept_instance, tmp_path, monkeypatch, run_cli):
    fused = importlib.import_module("veri.fused")
    diff_step = importlib.import_module("veri.diff_step")
    real = fused.run_script
    inseparable, kept = "%s::%s" % (SUITE, instance), "%s::%s" % (SUITE, kept_instance)
    head, parametrized = "import pytest\n" + STAYS, "\n\n" + parametrized
    suite = head + REDUNDANT + parametrized
    step = ("delete the redundant cases %s, covered by kept %s: both add zero; %s, covered by kept %s: "
            "both add two numbers; delete only those cases, no production code "
            "⟦redundant-case⟧ ⟦diff-checked⟧ ⟦criterion 1⟧" % (inseparable, kept, DELETED, KEPT))
    report = "SUITE: make unit 2 passed\n" + "".join(
        "REMOVED: %s | %s | %s | %s\n" % (SUITE, deleted, its_kept, patch) for deleted, its_kept, patch in
        [(inseparable, kept, PATCH), (DELETED, KEPT, ".tdd/redundant-2.patch")])
    wt, _ = removal_repo(tmp_path, **{SUITE: suite})
    (wt / ".tdd" / "issue-12.md").write_text("# Plan for #12\n\n- [ ] %s\n" % step)
    base = repo_builder.commit_all(wt, "plan: one removal step for two cases")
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
                repo_builder.commit_all(wt, "test: delete the redundant cases (#12)",
                                        **{SUITE: head + parametrized.replace(*thinned)})
        if script == "step-tick.sh":
            left["at_tick"] = tree_state(wt)
        return {"extract-result.sh": (0, report), "stop-requested.sh": (3, ""),
                "diff-leaf-deviation.sh": (3, "")}.get(script, (0, "")) + ("",)

    monkeypatch.setattr(fused, "run_script", answer)
    code, out, err = run_cli(diff_step, ["12"], cwd=str(tmp_path))

    assert code == 0, out + err
    assert launched == ["develop-diff"]
    assert left["at_tick"] == (suite, base, "")


@pytest.mark.process("diff-step's git calls in a repository built by repo_builder")
@pytest.mark.parametrize("parametrized,thinned,test", [
    ('@pytest.mark.parametrize("value", [1, 2, 3])\nclass TestAdds:\n    def test_adds_value(self, value):\n'
     "        assert add(value, 0) == value\n", ("[1, 2, 3]", "[3]"), "TestAdds::test_adds_value"),
    ('VALUES = [1, 2, 3]\n@pytest.mark.parametrize("value", VALUES)\ndef test_adds_value(value):\n'
     "    assert add(value, 0) == value\n", ("[1, 2, 3]\n", "[3]\n"), "test_adds_value"),
], ids=["class-parametrize", "value-list-is-a-name"])
def test_6105_two_unproven_instances_that_cannot_be_singled_out_are_both_put_back_beside_a_proven_deletion(
        parametrized, thinned, test, tmp_path, monkeypatch, run_cli):
    fused = importlib.import_module("veri.fused")
    diff_step = importlib.import_module("veri.diff_step")
    real = fused.run_script
    first, second, kept = ["%s::%s[%d]" % (SUITE, test, value) for value in (1, 2, 3)]
    head, parametrized = "import pytest\n" + STAYS, "\n\n" + parametrized
    suite = head + REDUNDANT + parametrized
    deleted_suite = head + parametrized.replace(*thinned)
    step = ("delete the redundant cases %s, covered by kept %s: both add zero; %s, covered by kept %s: "
            "both add zero; %s, covered by kept %s: both add two numbers; delete only those cases, no production code "
            "⟦redundant-case⟧ ⟦diff-checked⟧ ⟦criterion 1⟧" % (first, kept, second, kept, DELETED, KEPT))
    report = "SUITE: make unit 2 passed\n" + "".join(
        "REMOVED: %s | %s | %s | %s\n" % (SUITE, deleted, its_kept, patch) for deleted, its_kept, patch in
        [(first, kept, PATCH), (second, kept, ".tdd/redundant-2.patch"),
         (DELETED, KEPT, ".tdd/redundant-3.patch")])
    wt, _ = removal_repo(tmp_path, **{SUITE: suite})
    (wt / ".tdd" / "issue-12.md").write_text("# Plan for #12\n\n- [ ] %s\n" % step)
    repo_builder.commit_all(wt, "plan: one removal step for three cases")
    launched, left = [], {}

    def answer(name, *args, cwd=None, env=None, **kw):
        script = os.path.basename(name)
        if script == "git":
            return real(name, *args, cwd=cwd, env=env, **kw)
        if script == "mutation-parity.sh":
            with open(os.path.join(cwd, args[0]), encoding="utf-8") as table:
                return (0 if DELETED in table.read() else 1), "", ""
        if script == "detach-leaf.sh":
            launched.append(args[1])
            if args[1] == "develop-diff":
                (wt / ".tdd" / "develop-diff.out").write_text(report)
                left["sha"] = repo_builder.commit_all(wt, "test: delete the redundant cases (#12)",
                                                      **{SUITE: deleted_suite})
        if script == "step-tick.sh":
            left["at_tick"] = tree_state(wt)
        return {"extract-result.sh": (0, report), "stop-requested.sh": (3, ""),
                "diff-leaf-deviation.sh": (3, "")}.get(script, (0, "")) + ("",)

    monkeypatch.setattr(fused, "run_script", answer)
    code, out, err = run_cli(diff_step, ["12"], cwd=str(tmp_path))

    assert code == 0, out + err
    assert launched == ["develop-diff", "verdict-diff"]
    text, head_sha, changes = left["at_tick"]
    assert ast.dump(ast.parse(text)) == ast.dump(ast.parse(head + parametrized))
    assert changes == ""
    assert repo_builder.git(wt, "merge-base", left["sha"], head_sha) == left["sha"]


@pytest.mark.process("diff-step's git calls in a repository built by repo_builder")
def test_6105_a_proven_instance_whose_id_two_entries_match_is_put_back_beside_a_proven_deletion(
        tmp_path, monkeypatch, run_cli):
    fused = importlib.import_module("veri.fused")
    diff_step = importlib.import_module("veri.diff_step")
    real = fused.run_script
    ambiguous, kept = SUITE + "::test_is_set[x]", SUITE + "::test_is_set[1]"
    proven, proven_kept = SUITE + "::test_adds_once_more", "tests/test_sum.py::test_adds_twice"
    proven_redundant = "\n\ndef test_adds_once_more():\n    assert add(3, 3) == 6\n"
    head = "import pytest\n" + STAYS
    parametrized = ('\n\nx = 5\n\n\n@pytest.mark.parametrize("value", [x, "x", 1])\n'
                    "def test_is_set(value):\n    assert value\n")
    step = ("delete the redundant cases %s, covered by kept %s: both read a set value; %s, covered by kept %s: "
            "both add two numbers; %s, covered by kept %s: both add twice; delete only those cases, no production code "
            "⟦redundant-case⟧ ⟦diff-checked⟧ ⟦criterion 1⟧" % (ambiguous, kept, DELETED, KEPT, proven, proven_kept))
    report = "SUITE: make unit 2 passed\n" + "".join(
        "REMOVED: %s | %s | %s | %s\n" % (SUITE, deleted, its_kept, patch) for deleted, its_kept, patch in
        [(ambiguous, kept, PATCH), (DELETED, KEPT, ".tdd/redundant-2.patch"),
         (proven, proven_kept, ".tdd/redundant-3.patch")])
    wt, _ = removal_repo(tmp_path, **{SUITE: head + REDUNDANT + proven_redundant + parametrized})
    (wt / ".tdd" / "issue-12.md").write_text("# Plan for #12\n\n- [ ] %s\n" % step)
    repo_builder.commit_all(wt, "plan: one removal step for three cases")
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
                repo_builder.commit_all(wt, "test: delete the redundant cases (#12)",
                                        **{SUITE: head + parametrized.replace('[x, "x", 1]', "[x, 1]")})
        if script == "step-tick.sh":
            left["at_tick"] = tree_state(wt)
        return {"extract-result.sh": (0, report), "stop-requested.sh": (3, ""),
                "diff-leaf-deviation.sh": (3, "")}.get(script, (0, "")) + ("",)

    monkeypatch.setattr(fused, "run_script", answer)
    code, out, err = run_cli(diff_step, ["12"], cwd=str(tmp_path))

    assert code == 0, out + err
    assert launched == ["develop-diff", "verdict-diff"]
    text, _, changes = left["at_tick"]
    assert ast.unparse(ast.parse(text)) == ast.unparse(ast.parse(head + REDUNDANT + parametrized))
    assert changes == ""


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


@pytest.mark.process("git committing in a repository built by repo_builder")
def test_6105_the_removal_repo_commits_on_a_machine_with_no_global_git_identity(tmp_path, monkeypatch):
    wt, _ = removal_repo(tmp_path)
    home = tmp_path / "home"
    home.mkdir()
    (home / ".gitconfig").write_text("[user]\n\tuseConfigOnly = true\n")
    monkeypatch.setenv("HOME", str(home))
    for name in ("XDG_CONFIG_HOME", "GIT_CONFIG_GLOBAL", "EMAIL", "GIT_AUTHOR_NAME", "GIT_AUTHOR_EMAIL",
                 "GIT_COMMITTER_NAME", "GIT_COMMITTER_EMAIL"):
        monkeypatch.delenv(name, raising=False)
    monkeypatch.setenv("GIT_CONFIG_NOSYSTEM", "1")

    done = subprocess.run(["git", "-C", str(wt), "commit", "--allow-empty", "-m", "a commit of the step"],
                          capture_output=True, text=True)

    assert done.returncode == 0, done.stderr
