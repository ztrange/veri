"""Cases for diff-step.sh on a ⟦redundant-case⟧ removal step of several cases, some unproven (PRD 060.5, #6105), that start a real process."""
import importlib
import os
import subprocess

import pytest

import repo_builder
from diff_step_redundant_process_support import DELETED, KEPT, PATCH, REDUNDANT, REPORT, STAYS, SUITE, removal_repo


def tree_state(wt):
    """(SUITE's text, HEAD sha, tracked changes) of <wt>."""
    status = subprocess.run(["git", "-C", str(wt), "status", "--porcelain", "--untracked-files=no"],
                            capture_output=True, text=True, check=True)
    return (wt / SUITE).read_text(), repo_builder.git(wt, "rev-parse", "HEAD"), status.stdout.strip()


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
