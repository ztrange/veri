"""In-process cases for veri/verify_branch.py, the module verify-branch.sh is a shim over (PRD 040.1, #4472)."""
import importlib
import json
import os
import re
import subprocess

import pytest

BASE = "abc1234def5678"


def open_repairs(wt):
    return [line for line in (wt / ".tdd" / "issue-12.md").read_text().split("\n")
            if line.startswith("- [ ] ") and "⟦branch-repair⟧" in line]


def named(steps, *texts):
    return [any(text in step for step in steps) for text in texts]


def test_4472_it_launches_the_verdict_branch_leaf_through_fused_launch_with_run_verdict_and_its_stderr_file(
        monkeypatch, run_cli, tmp_path):
    fused = importlib.import_module("veri.fused")
    verify_branch = importlib.import_module("veri.verify_branch")
    wt = tmp_path / ".tdd" / "wt" / "12"
    (wt / ".tdd").mkdir(parents=True)
    (tmp_path / ".git").mkdir()
    (wt / ".tdd" / "issue-12-preflight").write_text("worktree=%s\nfast_cmd=make unit\n" % wt)
    (wt / ".tdd" / "issue-12-spec.md").write_text("spec\n")
    (tmp_path / ".tdd" / "issue-12-branch-base").write_text(BASE + "\n")
    launches = []

    def launch(where, wt_, name, command, *args, env, out, err, clear=()):
        launches.append((name, command, args, err))

    monkeypatch.setattr(fused, "launch", launch)
    monkeypatch.setattr(fused, "call", lambda *a, **kw: (0, "", ""))
    monkeypatch.setattr(fused, "run_script", lambda *a, **kw: (0, "", ""))
    run_cli(verify_branch, ["12"], cwd=str(tmp_path))
    assert launches == [("verdict-branch", "run-verdict.sh",
                         ("--fast-cmd", "make unit", "--branch-base", BASE, "branch", ".tdd/issue-12-spec.md"),
                         ".tdd/verify-branch.err")]


def test_4472_the_verdict_branch_leaf_runs_with_veri_test_cmd_the_fast_command_and_veri_issue_the_issue_number(
        monkeypatch, run_cli, tmp_path):
    fused = importlib.import_module("veri.fused")
    verify_branch = importlib.import_module("veri.verify_branch")
    wt = tmp_path / ".tdd" / "wt" / "12"
    (wt / ".tdd").mkdir(parents=True)
    (tmp_path / ".git").mkdir()
    (wt / ".tdd" / "issue-12-preflight").write_text("worktree=%s\nfast_cmd=make unit\n" % wt)
    (wt / ".tdd" / "issue-12-spec.md").write_text("spec\n")
    (tmp_path / ".tdd" / "issue-12-branch-base").write_text(BASE + "\n")
    envs = []

    def launch(where, wt_, name, command, *args, env, out, err, clear=()):
        envs.append((env.get("VERI_TEST_CMD"), env.get("VERI_ISSUE")))

    monkeypatch.setattr(fused, "launch", launch)
    monkeypatch.setattr(fused, "call", lambda *a, **kw: (0, "", ""))
    monkeypatch.setattr(fused, "run_script", lambda *a, **kw: (0, "", ""))
    monkeypatch.delenv("VERI_TEST_CMD", raising=False)
    monkeypatch.delenv("VERI_ISSUE", raising=False)
    run_cli(verify_branch, ["12"], cwd=str(tmp_path))
    assert envs == [("make unit", "12")]


def test_4472_a_stop_requested_before_the_launch_ends_verify_branch_with_that_stops_code_and_launches_no_leaf(
        monkeypatch, run_cli, tmp_path):
    fused = importlib.import_module("veri.fused")
    verify_branch = importlib.import_module("veri.verify_branch")
    wt = tmp_path / ".tdd" / "wt" / "12"
    (wt / ".tdd").mkdir(parents=True)
    (tmp_path / ".git").mkdir()
    (wt / ".tdd" / "issue-12-preflight").write_text("worktree=%s\nfast_cmd=make unit\n" % wt)
    (wt / ".tdd" / "issue-12-spec.md").write_text("spec\n")
    (tmp_path / ".tdd" / "issue-12-branch-base").write_text(BASE + "\n")
    named = []

    def call(name, *args, **kw):
        named.append(name.rsplit("/", 1)[-1])
        return (1, "", "") if name.endswith("stop-requested.sh") else (0, "", "")

    monkeypatch.setattr(fused, "call", call)
    monkeypatch.setattr(fused, "run_script", lambda *a, **kw: (0, "", ""))
    code, _, _ = run_cli(verify_branch, ["12"], cwd=str(tmp_path))
    assert (code, "detach-leaf.sh" in named) == (1, False)


def test_4472_called_again_while_the_verdict_branch_leaf_still_runs_it_launches_no_second_leaf_and_exits_3(
        monkeypatch, run_cli, tmp_path):
    fused = importlib.import_module("veri.fused")
    verify_branch = importlib.import_module("veri.verify_branch")
    wt = tmp_path / ".tdd" / "wt" / "12"
    (wt / ".tdd").mkdir(parents=True)
    (tmp_path / ".git").mkdir()
    (wt / ".tdd" / "issue-12-preflight").write_text("worktree=%s\nfast_cmd=make unit\n" % wt)
    (wt / ".tdd" / "issue-12-spec.md").write_text("spec\n")
    (tmp_path / ".tdd" / "issue-12-branch-base").write_text(BASE + "\n")
    launches = []

    def launch(where, wt_, name, command, *args, env, out, err, clear=()):
        launches.append(name)

    def call(name, *args, **kw):
        return (3, "", "") if name.endswith("wait-leaf.sh") else (0, "", "")

    monkeypatch.setattr(fused, "launch", launch)
    monkeypatch.setattr(fused, "call", call)
    monkeypatch.setattr(fused, "run_script", lambda *a, **kw: (0, "", ""))
    run_cli(verify_branch, ["12"], cwd=str(tmp_path))
    launches.clear()
    code, _, _ = run_cli(verify_branch, ["12"], cwd=str(tmp_path))
    assert (code, launches) == (3, [])


def test_4472_when_the_verdict_branch_leaf_passes_it_exits_0_and_adds_no_step_to_the_ledger(
        monkeypatch, run_cli, tmp_path):
    fused = importlib.import_module("veri.fused")
    verify_branch = importlib.import_module("veri.verify_branch")
    wt = tmp_path / ".tdd" / "wt" / "12"
    (wt / ".tdd").mkdir(parents=True)
    (tmp_path / ".git").mkdir()
    (wt / ".tdd" / "issue-12-preflight").write_text("worktree=%s\nfast_cmd=make unit\n" % wt)
    (wt / ".tdd" / "issue-12-spec.md").write_text("spec\n")
    (tmp_path / ".tdd" / "issue-12-branch-base").write_text(BASE + "\n")
    (wt / ".tdd" / "issue-12.md").write_text("- [x] a gear meshes ⟦criterion 1⟧\n")
    monkeypatch.setattr(fused, "launch", lambda *a, **kw: None)
    monkeypatch.setattr(fused, "call", lambda *a, **kw: (0, "", ""))
    monkeypatch.setattr(fused, "run_script", lambda *a, **kw: (0, "", ""))
    code, _, _ = run_cli(verify_branch, ["12"], cwd=str(tmp_path))
    ledger = (wt / ".tdd" / "issue-12.md").read_text()
    assert (code, ledger) == (0, "- [x] a gear meshes ⟦criterion 1⟧\n")


def test_4472_with_head_equal_to_the_sha_in_the_issues_branch_verified_file_it_launches_no_leaf_and_exits_0(
        monkeypatch, run_cli, tmp_path):
    fused = importlib.import_module("veri.fused")
    verify_branch = importlib.import_module("veri.verify_branch")
    wt = tmp_path / ".tdd" / "wt" / "12"
    (wt / ".tdd").mkdir(parents=True)
    (tmp_path / ".git").mkdir()
    (wt / ".tdd" / "issue-12-preflight").write_text("worktree=%s\nfast_cmd=make unit\n" % wt)
    (wt / ".tdd" / "issue-12-spec.md").write_text("spec\n")
    (tmp_path / ".tdd" / "issue-12-branch-base").write_text(BASE + "\n")
    tip = "f" * 40
    (wt / ".tdd" / "issue-12-branch-verified").write_text(tip + "\n")
    (tmp_path / ".tdd" / "issue-12-branch-verified").write_text(tip + "\n")
    launches = []

    def call(name, *args, **kw):
        if name == "git" and "rev-parse" in args:
            return (0, tip + "\n", "")
        return (0, "", "")

    monkeypatch.setattr(fused, "launch", lambda *a, **kw: launches.append(a[2]))
    monkeypatch.setattr(fused, "call", call)
    monkeypatch.setattr(fused, "run_script", lambda *a, **kw: (0, tip + "\n", "") if a[:2] == ("git", "rev-parse")
                        else (0, "", ""))
    code, _, _ = run_cli(verify_branch, ["12"], cwd=str(tmp_path))
    assert (code, launches) == (0, [])


def test_4472_with_head_differing_from_the_sha_in_the_issues_branch_verified_file_it_launches_the_verdict_branch_leaf(
        monkeypatch, run_cli, tmp_path):
    fused = importlib.import_module("veri.fused")
    verify_branch = importlib.import_module("veri.verify_branch")
    wt = tmp_path / ".tdd" / "wt" / "12"
    (wt / ".tdd").mkdir(parents=True)
    (tmp_path / ".git").mkdir()
    (wt / ".tdd" / "issue-12-preflight").write_text("worktree=%s\nfast_cmd=make unit\n" % wt)
    (wt / ".tdd" / "issue-12-spec.md").write_text("spec\n")
    (tmp_path / ".tdd" / "issue-12-branch-base").write_text(BASE + "\n")
    tip = "f" * 40
    (wt / ".tdd" / "issue-12-branch-verified").write_text("e" * 40 + "\n")
    (tmp_path / ".tdd" / "issue-12-branch-verified").write_text("e" * 40 + "\n")
    launches = []

    def call(name, *args, **kw):
        if name == "git" and "rev-parse" in args:
            return (0, tip + "\n", "")
        return (0, "", "")

    monkeypatch.setattr(fused, "launch", lambda *a, **kw: launches.append(a[2]))
    monkeypatch.setattr(fused, "call", call)
    monkeypatch.setattr(fused, "run_script", lambda *a, **kw: (0, tip + "\n", "") if a[:2] == ("git", "rev-parse")
                        else (0, "", ""))
    run_cli(verify_branch, ["12"], cwd=str(tmp_path))
    assert launches == ["verdict-branch"]


def test_4472_the_branch_rejected_bail_hands_bail_the_verifiers_reason_file_as_its_note_file(
        monkeypatch, run_cli, tmp_path):
    fused = importlib.import_module("veri.fused")
    verify_branch = importlib.import_module("veri.verify_branch")
    wt = tmp_path / ".tdd" / "wt" / "12"
    (wt / ".tdd").mkdir(parents=True)
    (tmp_path / ".git").mkdir()
    (wt / ".tdd" / "issue-12-preflight").write_text("worktree=%s\nfast_cmd=make unit\n" % wt)
    (wt / ".tdd" / "issue-12-spec.md").write_text("spec\n")
    (tmp_path / ".tdd" / "issue-12-branch-base").write_text(BASE + "\n")
    (wt / ".tdd" / "issue-12.md").write_text(
        "- [x] a gear meshes ⟦criterion 1⟧\n"
        "- [ ] fix the branch: z ⟦diff-checked⟧ ⟦branch-repair⟧ ⟦criterion 1⟧\n")
    monkeypatch.delenv("VERI_BRANCH_REPAIRS", raising=False)
    calls = []

    def call(name, *args, **kw):
        calls.append((name.rsplit("/", 1)[-1], list(args)))
        return (1, "", "") if name.endswith("wait-leaf.sh") else (0, "", "")

    monkeypatch.setattr(fused, "launch", lambda *a, **kw: None)
    monkeypatch.setattr(fused, "call", call)
    monkeypatch.setattr(fused, "run_script", lambda *a, **kw: (0, "plan: verify-branch repair step\n" * 4, "")
                        if a[:2] == ("git", "log") and BASE + "..HEAD" in a else (0, "", ""))
    code, _, _ = run_cli(verify_branch, ["12"], cwd=str(tmp_path))
    bails = [args for name, args in calls if name == "bail.sh"]
    assert code == 1 and len(bails) == 1
    args = bails[0]
    assert args[:2] == ["12", "branch-rejected"]
    assert args[args.index("--note-file") + 1:][:1] == [".tdd/verify-branch.reason"]


def test_4472_a_reject_commits_the_appended_repair_step_as_one_plan_commit_holding_the_ledger_and_its_added_file(
        monkeypatch, run_cli, tmp_path):
    fused = importlib.import_module("veri.fused")
    verify_branch = importlib.import_module("veri.verify_branch")
    wt = tmp_path / ".tdd" / "wt" / "12"
    (wt / ".tdd").mkdir(parents=True)
    (tmp_path / ".git").mkdir()
    (wt / ".tdd" / "issue-12-preflight").write_text("worktree=%s\nfast_cmd=make unit\n" % wt)
    (wt / ".tdd" / "issue-12-spec.md").write_text("spec\n")
    (tmp_path / ".tdd" / "issue-12-branch-base").write_text(BASE + "\n")
    (wt / ".tdd" / "issue-12.md").write_text("- [x] a gear meshes ⟦criterion 1⟧\n")
    monkeypatch.delenv("VERI_BRANCH_REPAIRS", raising=False)
    gits = []

    def run_script(name, *args, **kw):
        if name == "git":
            gits.append(list(args))
        return (1, "", "") if name.endswith("wait-leaf.sh") else (0, "", "")

    monkeypatch.setattr(fused, "launch", lambda *a, **kw: None)
    monkeypatch.setattr(fused, "run_script", run_script)
    run_cli(verify_branch, ["12"], cwd=str(tmp_path))
    commits = [a for a in gits if "commit" in a]
    named = {p.rsplit("/", 1)[-1] for a in gits if a[:1] in (["add"], ["commit"]) for p in a}
    messages = [a[a.index("-m") + 1] for a in commits if "-m" in a]
    assert (len(commits), [m.startswith("plan:") for m in messages],
            {"issue-12.md", "issue-12-added.md"} <= named) == (1, [True], True)


def test_4472_a_verdict_branch_leaf_ending_with_no_verdict_exits_2_appends_no_step_and_records_no_branch_rejected_bail(
        monkeypatch, run_cli, tmp_path):
    fused = importlib.import_module("veri.fused")
    verify_branch = importlib.import_module("veri.verify_branch")
    wt = tmp_path / ".tdd" / "wt" / "12"
    (wt / ".tdd").mkdir(parents=True)
    (tmp_path / ".git").mkdir()
    (wt / ".tdd" / "issue-12-preflight").write_text("worktree=%s\nfast_cmd=make unit\n" % wt)
    (wt / ".tdd" / "issue-12-spec.md").write_text("spec\n")
    (tmp_path / ".tdd" / "issue-12-branch-base").write_text(BASE + "\n")
    (wt / ".tdd" / "issue-12.md").write_text("- [x] a gear meshes ⟦criterion 1⟧\n")
    monkeypatch.delenv("VERI_BRANCH_REPAIRS", raising=False)
    calls = []

    def call(name, *args, **kw):
        calls.append(name.rsplit("/", 1)[-1])
        return (2, "", "") if name.endswith("wait-leaf.sh") else (0, "", "")

    monkeypatch.setattr(fused, "launch", lambda *a, **kw: None)
    monkeypatch.setattr(fused, "call", call)
    monkeypatch.setattr(fused, "run_script", lambda *a, **kw: (0, "", ""))
    code, _, _ = run_cli(verify_branch, ["12"], cwd=str(tmp_path))
    ledger = (wt / ".tdd" / "issue-12.md").read_text()
    assert (code, "bail.sh" in calls, "add-ledger-step.sh" in calls, ledger.count("⟦branch-repair⟧")) == (
        2, False, False, 0)


def test_4472_with_branch_in_the_pinned_skip_verify_it_launches_no_leaf_and_records_verify_branch_skipped_switched_off(
        monkeypatch, run_cli, tmp_path):
    fused = importlib.import_module("veri.fused")
    verify_branch = importlib.import_module("veri.verify_branch")
    wt = tmp_path / ".tdd" / "wt" / "12"
    (wt / ".tdd").mkdir(parents=True)
    (tmp_path / ".git").mkdir()
    (wt / ".tdd" / "issue-12-preflight").write_text("worktree=%s\nfast_cmd=make unit\n" % wt)
    (wt / ".tdd" / "issue-12-spec.md").write_text("spec\n")
    (wt / ".tdd" / "issue-12-skip-verify").write_text("branch\n")
    (tmp_path / ".tdd" / "issue-12-branch-base").write_text(BASE + "\n")
    launches = []
    marks = []

    monkeypatch.setattr(fused, "launch", lambda *a, **kw: launches.append(a[2]))
    monkeypatch.setattr(fused, "mark", lambda where, wt_, n, step, *fields, **more: marks.append(fields))
    monkeypatch.setattr(fused, "call", lambda *a, **kw: (0, "", ""))
    monkeypatch.setattr(fused, "run_script", lambda *a, **kw: (0, "f" * 40 + "\n", "")
                        if a[:2] == ("git", "rev-parse") else (0, "", ""))
    run_cli(verify_branch, ["12"], cwd=str(tmp_path))
    assert (launches, marks) == ([], [("verify-branch-skipped", "reason=switched-off")])


def test_6441_a_switched_off_verify_branch_records_its_skip_event_with_an_empty_step(monkeypatch, run_cli, tmp_path):
    fused = importlib.import_module("veri.fused")
    verify_branch = importlib.import_module("veri.verify_branch")
    wt = tmp_path / ".tdd" / "wt" / "12"
    (wt / ".tdd").mkdir(parents=True)
    (tmp_path / ".git").mkdir()
    (wt / ".tdd" / "issue-12-preflight").write_text("worktree=%s\nfast_cmd=make unit\n" % wt)
    (wt / ".tdd" / "issue-12-spec.md").write_text("spec\n")
    (wt / ".tdd" / "issue-12-skip-verify").write_text("branch\n")
    steps = []

    monkeypatch.setattr(fused, "mark", lambda where, wt_, n, step, *fields, **more: steps.append(step))
    run_cli(verify_branch, ["12"], cwd=str(tmp_path))
    assert steps == [""]


def test_4472_with_branch_in_the_pinned_skip_verify_it_writes_skipped_to_the_verdict_branch_exit_file_and_exits_0(
        monkeypatch, run_cli, tmp_path):
    fused = importlib.import_module("veri.fused")
    verify_branch = importlib.import_module("veri.verify_branch")
    wt = tmp_path / ".tdd" / "wt" / "12"
    (wt / ".tdd").mkdir(parents=True)
    (tmp_path / ".git").mkdir()
    (wt / ".tdd" / "issue-12-preflight").write_text("worktree=%s\nfast_cmd=make unit\n" % wt)
    (wt / ".tdd" / "issue-12-spec.md").write_text("spec\n")
    (wt / ".tdd" / "issue-12-skip-verify").write_text("branch\n")
    (tmp_path / ".tdd" / "issue-12-branch-base").write_text(BASE + "\n")

    monkeypatch.setattr(fused, "launch", lambda *a, **kw: None)
    monkeypatch.setattr(fused, "mark", lambda *a, **kw: None)
    monkeypatch.setattr(fused, "call", lambda *a, **kw: (0, "", ""))
    monkeypatch.setattr(fused, "run_script", lambda *a, **kw: (0, "f" * 40 + "\n", "")
                        if a[:2] == ("git", "rev-parse") else (0, "", ""))
    code, _, _ = run_cli(verify_branch, ["12"], cwd=str(tmp_path))
    exit_file = wt / ".tdd" / "verdict-branch.exit"
    assert (code, exit_file.read_text().strip() if exit_file.exists() else None) == (0, "skipped")


def test_4707_a_reject_whose_reason_holds_no_missing_test_line_still_appends_a_diff_checked_branch_repair_step_carrying_the_reason_committed_as_a_plan_commit(
        monkeypatch, run_cli, tmp_path):
    fused = importlib.import_module("veri.fused")
    verify_branch = importlib.import_module("veri.verify_branch")
    wt = tmp_path / ".tdd" / "wt" / "12"
    (wt / ".tdd").mkdir(parents=True)
    (tmp_path / ".git").mkdir()
    (wt / ".tdd" / "issue-12-preflight").write_text("worktree=%s\nfast_cmd=make unit\n" % wt)
    (wt / ".tdd" / "issue-12-spec.md").write_text("spec\n")
    (wt / ".tdd" / "verify-branch.reason").write_text(
        "the usage string omits the flag\nVERDICT: REJECT\n")
    (tmp_path / ".tdd" / "issue-12-branch-base").write_text(BASE + "\n")
    (wt / ".tdd" / "issue-12.md").write_text("- [x] a gear meshes ⟦criterion 1⟧\n")
    monkeypatch.delenv("VERI_BRANCH_REPAIRS", raising=False)
    gits = []

    def run_script(name, *args, **kw):
        if name == "git":
            gits.append(list(args))
        return (1, "", "") if name.endswith("wait-leaf.sh") else (0, "", "")

    monkeypatch.setattr(fused, "launch", lambda *a, **kw: None)
    monkeypatch.setattr(fused, "run_script", run_script)
    run_cli(verify_branch, ["12"], cwd=str(tmp_path))
    repairs = [line for line in (wt / ".tdd" / "issue-12.md").read_text().split("\n") if "⟦branch-repair⟧" in line]
    messages = [a[a.index("-m") + 1] for a in gits if "commit" in a and "-m" in a]
    assert ([("⟦diff-checked⟧" in line, "usage string omits the flag" in line) for line in repairs],
            [m.startswith("plan:") for m in messages]) == ([(True, True)], [True])


@pytest.mark.parametrize("line", ["   UNPINNED: a gear meshes", "- `UNPINNED: a gear meshes`"])
def test_4707_an_unpinned_line_indented_or_written_as_a_backticked_bullet_is_still_named_by_a_branch_repair_step(
        monkeypatch, run_cli, tmp_path, line):
    fused = importlib.import_module("veri.fused")
    verify_branch = importlib.import_module("veri.verify_branch")
    wt = tmp_path / ".tdd" / "wt" / "12"
    (wt / ".tdd").mkdir(parents=True)
    (tmp_path / ".git").mkdir()
    (wt / ".tdd" / "issue-12-preflight").write_text("worktree=%s\nfast_cmd=make unit\n" % wt)
    (wt / ".tdd" / "issue-12-spec.md").write_text("spec\n")
    (wt / ".tdd" / "verify-branch.reason").write_text("criterion 3 has no case\n%s\nVERDICT: REJECT\n" % line)
    (tmp_path / ".tdd" / "issue-12-branch-base").write_text(BASE + "\n")
    (wt / ".tdd" / "issue-12.md").write_text("- [x] a gear meshes ⟦criterion 1⟧\n")
    monkeypatch.delenv("VERI_BRANCH_REPAIRS", raising=False)
    monkeypatch.setattr(fused, "launch", lambda *a, **kw: None)
    monkeypatch.setattr(fused, "call", lambda name, *a, **kw: (
        (1, "", "") if name.endswith("wait-leaf.sh") else (0, "", "")))
    monkeypatch.setattr(fused, "run_script",
                        lambda name, *a, **kw: (1, "", "") if name.endswith("wait-leaf.sh") else (0, "", ""))
    run_cli(verify_branch, ["12"], cwd=str(tmp_path))
    removal = "delete the extra code of what verify-branch rejected: " + line.lstrip(" -")
    assert named(open_repairs(wt), removal) == [True]


def test_5346_a_reject_whose_reason_holds_only_a_missing_test_line_appends_the_one_diff_checked_branch_repair_step_carrying_it(
        monkeypatch, run_cli, tmp_path):
    fused = importlib.import_module("veri.fused")
    verify_branch = importlib.import_module("veri.verify_branch")
    wt = tmp_path / ".tdd" / "wt" / "12"
    (wt / ".tdd").mkdir(parents=True)
    (tmp_path / ".git").mkdir()
    (wt / ".tdd" / "issue-12-preflight").write_text("worktree=%s\nfast_cmd=make unit\n" % wt)
    (wt / ".tdd" / "issue-12-spec.md").write_text("spec\n")
    (wt / ".tdd" / "verify-branch.reason").write_text("MISSING_TEST: a gear meshes\nVERDICT: REJECT\n")
    (tmp_path / ".tdd" / "issue-12-branch-base").write_text(BASE + "\n")
    (wt / ".tdd" / "issue-12.md").write_text("- [x] a gear meshes ⟦criterion 1⟧\n")
    monkeypatch.delenv("VERI_BRANCH_REPAIRS", raising=False)
    monkeypatch.setattr(fused, "launch", lambda *a, **kw: None)
    monkeypatch.setattr(fused, "run_script",
                        lambda name, *a, **kw: (1, "", "") if name.endswith("wait-leaf.sh") else (0, "", ""))
    run_cli(verify_branch, ["12"], cwd=str(tmp_path))
    repairs = [line for line in (wt / ".tdd" / "issue-12.md").read_text().split("\n") if "⟦branch-repair⟧" in line]
    assert [("⟦diff-checked⟧" in line, "MISSING_TEST: a gear meshes" in line) for line in repairs] == [(True, True)]


def test_4760_a_reject_whose_repair_step_add_ledger_step_refuses_exits_2_not_1(monkeypatch, run_cli, tmp_path):
    """A refused append is no answer (exit 2), never the clean REJECT exit 1 that would read as a committed repair."""
    fused = importlib.import_module("veri.fused")
    verify_branch = importlib.import_module("veri.verify_branch")
    add_ledger_step = importlib.import_module("veri.add_ledger_step")
    wt = tmp_path / ".tdd" / "wt" / "12"
    (wt / ".tdd").mkdir(parents=True)
    (tmp_path / ".git").mkdir()
    (wt / ".tdd" / "issue-12-preflight").write_text("worktree=%s\nfast_cmd=make unit\n" % wt)
    (wt / ".tdd" / "issue-12-spec.md").write_text("spec\n")
    (tmp_path / ".tdd" / "issue-12-branch-base").write_text(BASE + "\n")
    (wt / ".tdd" / "issue-12.md").write_text("- [x] a gear meshes ⟦criterion 1⟧\n")
    monkeypatch.delenv("VERI_BRANCH_REPAIRS", raising=False)
    commits = []

    monkeypatch.setattr(fused, "launch", lambda *a, **kw: None)
    monkeypatch.setattr(fused, "run_script",
                        lambda name, *a, **kw: (1, "", "") if name.endswith("wait-leaf.sh")
                        else (commits.append(a) or (0, "", "")) if a[:1] == ("commit",) else (0, "", ""))
    monkeypatch.setattr(add_ledger_step, "add", lambda *a, **kw: 2)
    code, _, _ = run_cli(verify_branch, ["12"], cwd=str(tmp_path))

    assert (code, commits) == (2, [])
    assert "⟦branch-repair⟧" not in (wt / ".tdd" / "issue-12.md").read_text()


def test_5343_a_reject_whose_reason_holds_two_unpinned_lines_appends_branch_repair_steps_naming_each_behaviour(
        monkeypatch, run_cli, tmp_path):
    fused = importlib.import_module("veri.fused")
    verify_branch = importlib.import_module("veri.verify_branch")
    wt = tmp_path / ".tdd" / "wt" / "12"
    (wt / ".tdd").mkdir(parents=True)
    (tmp_path / ".git").mkdir()
    (wt / ".tdd" / "issue-12-preflight").write_text("worktree=%s\nfast_cmd=make unit\n" % wt)
    (wt / ".tdd" / "issue-12-spec.md").write_text("spec\n")
    (wt / ".tdd" / "verify-branch.reason").write_text(
        "two guards went missing\nUNPINNED: a gear meshes\nUNPINNED: a spring recoils\nVERDICT: REJECT\n")
    (tmp_path / ".tdd" / "issue-12-branch-base").write_text(BASE + "\n")
    (wt / ".tdd" / "issue-12.md").write_text("- [x] a gear turns ⟦criterion 1⟧\n")
    monkeypatch.delenv("VERI_BRANCH_REPAIRS", raising=False)
    monkeypatch.setattr(fused, "launch", lambda *a, **kw: None)
    monkeypatch.setattr(fused, "call", lambda name, *a, **kw: (
        (1, "", "") if name.endswith("wait-leaf.sh") else (0, "", "")))
    monkeypatch.setattr(fused, "run_script",
                        lambda name, *a, **kw: (1, "", "") if name.endswith("wait-leaf.sh") else (0, "", ""))
    run_cli(verify_branch, ["12"], cwd=str(tmp_path))
    assert named(open_repairs(wt), "a gear meshes", "a spring recoils") == [True, True]


def test_5343_the_branch_repair_steps_of_two_unpinned_lines_land_in_one_plan_verify_branch_repair_step_commit(
        monkeypatch, run_cli, tmp_path):
    fused = importlib.import_module("veri.fused")
    verify_branch = importlib.import_module("veri.verify_branch")
    wt = tmp_path / ".tdd" / "wt" / "12"
    (wt / ".tdd").mkdir(parents=True)
    (tmp_path / ".git").mkdir()
    (wt / ".tdd" / "issue-12-preflight").write_text("worktree=%s\nfast_cmd=make unit\n" % wt)
    (wt / ".tdd" / "issue-12-spec.md").write_text("spec\n")
    (wt / ".tdd" / "verify-branch.reason").write_text(
        "two guards went missing\nUNPINNED: a gear meshes\nUNPINNED: a spring recoils\nVERDICT: REJECT\n")
    (tmp_path / ".tdd" / "issue-12-branch-base").write_text(BASE + "\n")
    (wt / ".tdd" / "issue-12.md").write_text("- [x] a gear turns ⟦criterion 1⟧\n")
    monkeypatch.delenv("VERI_BRANCH_REPAIRS", raising=False)
    gits = []

    def run_script(name, *args, **kw):
        if name == "git":
            gits.append(list(args))
        return (1, "", "") if name.endswith("wait-leaf.sh") else (0, "", "")

    monkeypatch.setattr(fused, "launch", lambda *a, **kw: None)
    monkeypatch.setattr(fused, "run_script", run_script)
    run_cli(verify_branch, ["12"], cwd=str(tmp_path))
    messages = [a[a.index("-m") + 1] for a in gits if "commit" in a and "-m" in a]
    assert (named(open_repairs(wt), "a gear meshes", "a spring recoils"), messages) == (
        [True, True], ["plan: verify-branch repair step"])


def test_5343_with_veri_branch_repairs_repair_commits_since_the_branch_base_a_reject_bails_branch_rejected_though_the_ledger_holds_no_branch_repair_step(
        monkeypatch, run_cli, tmp_path):
    fused = importlib.import_module("veri.fused")
    verify_branch = importlib.import_module("veri.verify_branch")
    wt = tmp_path / ".tdd" / "wt" / "12"
    (wt / ".tdd").mkdir(parents=True)
    (tmp_path / ".git").mkdir()
    (wt / ".tdd" / "issue-12-preflight").write_text("worktree=%s\nfast_cmd=make unit\n" % wt)
    (wt / ".tdd" / "issue-12-spec.md").write_text("spec\n")
    (wt / ".tdd" / "verify-branch.reason").write_text("MISSING_TEST: a spring recoils\nVERDICT: REJECT\n")
    (tmp_path / ".tdd" / "issue-12-branch-base").write_text(BASE + "\n")
    (wt / ".tdd" / "issue-12.md").write_text("- [x] a gear meshes ⟦criterion 1⟧\n")
    monkeypatch.delenv("VERI_BRANCH_REPAIRS", raising=False)
    calls = []

    def call(name, *args, **kw):
        calls.append((name.rsplit("/", 1)[-1], args))
        return (1, "", "") if name.endswith("wait-leaf.sh") else (0, "", "")

    monkeypatch.setattr(fused, "launch", lambda *a, **kw: None)
    monkeypatch.setattr(fused, "call", call)
    monkeypatch.setattr(fused, "run_script", lambda *a, **kw: (0, "plan: verify-branch repair step\n" * 4, "")
                        if a[:2] == ("git", "log") and BASE + "..HEAD" in a else (0, "", ""))
    code, _, _ = run_cli(verify_branch, ["12"], cwd=str(tmp_path))
    bails = [args[:2] for name, args in calls if name == "bail.sh"]
    repairs = (wt / ".tdd" / "issue-12.md").read_text().count("⟦branch-repair⟧")
    assert (code, bails, repairs) == (1, [("12", "branch-rejected")], 0)


def test_5343_with_fewer_repair_commits_than_veri_branch_repairs_a_reject_appends_its_steps_though_one_earlier_round_left_more_branch_repair_steps(
        monkeypatch, run_cli, tmp_path):
    fused = importlib.import_module("veri.fused")
    verify_branch = importlib.import_module("veri.verify_branch")
    wt = tmp_path / ".tdd" / "wt" / "12"
    (wt / ".tdd").mkdir(parents=True)
    (tmp_path / ".git").mkdir()
    (wt / ".tdd" / "issue-12-preflight").write_text("worktree=%s\nfast_cmd=make unit\n" % wt)
    (wt / ".tdd" / "issue-12-spec.md").write_text("spec\n")
    (wt / ".tdd" / "verify-branch.reason").write_text("UNPINNED: a spring recoils\nVERDICT: REJECT\n")
    (tmp_path / ".tdd" / "issue-12-branch-base").write_text(BASE + "\n")
    (wt / ".tdd" / "issue-12.md").write_text(
        "- [x] a gear meshes ⟦criterion 1⟧\n"
        "- [x] fix what verify-branch rejected: a gear turns ⟦branch-repair⟧\n"
        "- [x] fix what verify-branch rejected: a pawl clicks ⟦branch-repair⟧\n")
    monkeypatch.setenv("VERI_BRANCH_REPAIRS", "2")
    calls = []

    def call(name, *args, **kw):
        calls.append((name.rsplit("/", 1)[-1], args))
        return (1, "", "") if name.endswith("wait-leaf.sh") else (0, "", "")

    monkeypatch.setattr(fused, "launch", lambda *a, **kw: None)
    monkeypatch.setattr(fused, "call", call)
    log = ("test: a pawl clicks (#12)\nfeat: a gear turns (#12)\ntest: a gear turns (#12)\n"
           "plan: verify-branch repair step\nfeat: a gear meshes (#12)\ntest: a gear meshes (#12)\n")
    monkeypatch.setattr(fused, "run_script", lambda *a, **kw: (0, log, "")
                        if a[:2] == ("git", "log") and BASE + "..HEAD" in a else (0, "", ""))
    code, _, _ = run_cli(verify_branch, ["12"], cwd=str(tmp_path))
    bails = [args[:2] for name, args in calls if name == "bail.sh"]
    assert (code, bails, named(open_repairs(wt), "a spring recoils")) == (1, [], [True])


def test_5400_repairs_spent_counts_the_subject_lines_equal_to_the_repair_subject_in_a_git_log_run_in_the_worktree(
        monkeypatch, run_cli, tmp_path):
    fused = importlib.import_module("veri.fused")
    verify_branch = importlib.import_module("veri.verify_branch")
    wt = tmp_path / ".tdd" / "wt" / "12"
    (wt / ".tdd").mkdir(parents=True)
    (tmp_path / ".git").mkdir()
    (wt / ".tdd" / "issue-12-preflight").write_text("worktree=%s\nfast_cmd=make unit\n" % wt)
    (wt / ".tdd" / "issue-12-spec.md").write_text("spec\n")
    (wt / ".tdd" / "verify-branch.reason").write_text("UNPINNED: a spring recoils\nVERDICT: REJECT\n")
    (tmp_path / ".tdd" / "issue-12-branch-base").write_text(BASE + "\n")
    (wt / ".tdd" / "issue-12.md").write_text("- [x] a gear meshes ⟦criterion 1⟧\n")
    subjects = ("plan: verify-branch repair step\nfeat: a gear turns (#12)\n"
                "plan: verify-branch repair step for a pawl\nplan: verify-branch repair step\n")
    calls = []

    def call(name, *args, **kw):
        calls.append((name.rsplit("/", 1)[-1], args))
        return (1, "", "") if name.endswith("wait-leaf.sh") else (0, "", "")

    def run_script(name, *args, cwd=None, **kw):
        if (name, args) == ("git", ("log", "--format=%s", BASE + "..HEAD")) and str(cwd) == str(wt):
            return 0, subjects, ""
        return 0, "", ""

    monkeypatch.setattr(fused, "launch", lambda *a, **kw: None)
    monkeypatch.setattr(fused, "call", call)
    monkeypatch.setattr(fused, "run_script", run_script)
    bails = {}
    for rounds in ("2", "3"):
        monkeypatch.setenv("VERI_BRANCH_REPAIRS", rounds)
        calls.clear()
        run_cli(verify_branch, ["12"], cwd=str(tmp_path))
        bails[rounds] = [args[:2] for name, args in calls if name == "bail.sh"]
    assert bails == {"2": [("12", "branch-rejected")], "3": []}


def test_6164_a_reject_with_no_unpinned_line_appends_one_diff_checked_branch_repair_step_without_passes_at_base(
        monkeypatch, run_cli, tmp_path):
    fused = importlib.import_module("veri.fused")
    verify_branch = importlib.import_module("veri.verify_branch")
    ledger = importlib.import_module("veri.ledger")
    wt = tmp_path / ".tdd" / "wt" / "12"
    (wt / ".tdd").mkdir(parents=True)
    (tmp_path / ".git").mkdir()
    (wt / ".tdd" / "issue-12-preflight").write_text("worktree=%s\nfast_cmd=make unit\n" % wt)
    (wt / ".tdd" / "issue-12-spec.md").write_text("spec\n")
    (wt / ".tdd" / "verify-branch.reason").write_text("the usage string omits the flag\nVERDICT: REJECT\n")
    (tmp_path / ".tdd" / "issue-12-branch-base").write_text(BASE + "\n")
    (wt / ".tdd" / "issue-12.md").write_text("- [x] a gear turns ⟦criterion 1⟧\n")
    monkeypatch.delenv("VERI_BRANCH_REPAIRS", raising=False)
    monkeypatch.setattr(fused, "launch", lambda *a, **kw: None)
    monkeypatch.setattr(fused, "run_script",
                        lambda name, *a, **kw: (1, "", "") if name.endswith("wait-leaf.sh") else (0, "", ""))
    run_cli(verify_branch, ["12"], cwd=str(tmp_path))
    marks = [ledger.trailing_markers(line) for line in (wt / ".tdd" / "issue-12.md").read_text().split("\n")
             if "⟦branch-repair⟧" in line]
    assert [("⟦diff-checked⟧" in m, "⟦branch-repair⟧" in m, "⟦passes-at-base⟧" in m) for m in marks] == [
        (True, True, False)]


def test_6172_an_unpinned_line_quoting_no_mark_is_appended_with_its_text_kept_character_for_character(
        monkeypatch, run_cli, tmp_path):
    fused = importlib.import_module("veri.fused")
    verify_branch = importlib.import_module("veri.verify_branch")
    wt = tmp_path / ".tdd" / "wt" / "12"
    (wt / ".tdd").mkdir(parents=True)
    (tmp_path / ".git").mkdir()
    (wt / ".tdd" / "issue-12-preflight").write_text("worktree=%s\nfast_cmd=make unit\n" % wt)
    (wt / ".tdd" / "issue-12-spec.md").write_text("spec\n")
    (wt / ".tdd" / "verify-branch.reason").write_text("UNPINNED: a gear  meshes\nVERDICT: REJECT\n")
    (tmp_path / ".tdd" / "issue-12-branch-base").write_text(BASE + "\n")
    (wt / ".tdd" / "issue-12.md").write_text("- [x] a gear turns ⟦criterion 1⟧\n")
    monkeypatch.delenv("VERI_BRANCH_REPAIRS", raising=False)
    monkeypatch.setattr(fused, "launch", lambda *a, **kw: None)
    monkeypatch.setattr(fused, "run_script",
                        lambda name, *a, **kw: (1, "", "") if name.endswith("wait-leaf.sh") else (0, "", ""))
    run_cli(verify_branch, ["12"], cwd=str(tmp_path))
    assert named(open_repairs(wt), "UNPINNED: a gear  meshes") == [True]


def test_6172_an_unpinned_line_quoting_the_three_ledger_marks_is_appended_with_them_neutralized(
        monkeypatch, run_cli, tmp_path):
    fused = importlib.import_module("veri.fused")
    verify_branch = importlib.import_module("veri.verify_branch")
    wt = tmp_path / ".tdd" / "wt" / "12"
    (wt / ".tdd").mkdir(parents=True)
    (tmp_path / ".git").mkdir()
    (wt / ".tdd" / "issue-12-preflight").write_text("worktree=%s\nfast_cmd=make unit\n" % wt)
    (wt / ".tdd" / "issue-12-spec.md").write_text("spec\n")
    (wt / ".tdd" / "verify-branch.reason").write_text(
        "UNPINNED: a `⟦human-owed⟧` line with no `⟦criterion k⟧` before ` ⟂ ` is refused\nVERDICT: REJECT\n")
    (tmp_path / ".tdd" / "issue-12-branch-base").write_text(BASE + "\n")
    (wt / ".tdd" / "issue-12.md").write_text("- [x] a gear turns ⟦criterion 1⟧\n")
    monkeypatch.delenv("VERI_BRANCH_REPAIRS", raising=False)
    monkeypatch.setattr(fused, "launch", lambda *a, **kw: None)
    monkeypatch.setattr(fused, "run_script",
                        lambda name, *a, **kw: (1, "", "") if name.endswith("wait-leaf.sh") else (0, "", ""))
    run_cli(verify_branch, ["12"], cwd=str(tmp_path))
    repairs = open_repairs(wt)
    assert [("[human-owed]" in line, "[criterion k]" in line, "⟂" in line,
             "⟦human-owed⟧" in line, "⟦criterion k⟧" in line)
            for line in repairs] == [(True, True, False, False, False)]


def test_6607_with_veri_branch_repairs_unset_and_three_repair_rounds_since_the_branch_base_a_reject_appends_its_step_and_does_not_bail(
        monkeypatch, run_cli, tmp_path):
    fused = importlib.import_module("veri.fused")
    verify_branch = importlib.import_module("veri.verify_branch")
    wt = tmp_path / ".tdd" / "wt" / "12"
    (wt / ".tdd").mkdir(parents=True)
    (tmp_path / ".git").mkdir()
    (wt / ".tdd" / "issue-12-preflight").write_text("worktree=%s\nfast_cmd=make unit\n" % wt)
    (wt / ".tdd" / "issue-12-spec.md").write_text("spec\n")
    (wt / ".tdd" / "verify-branch.reason").write_text("UNPINNED: a spring recoils\nVERDICT: REJECT\n")
    (tmp_path / ".tdd" / "issue-12-branch-base").write_text(BASE + "\n")
    (wt / ".tdd" / "issue-12.md").write_text("- [x] a gear meshes ⟦criterion 1⟧\n")
    monkeypatch.delenv("VERI_BRANCH_REPAIRS", raising=False)
    calls = []

    def call(name, *args, **kw):
        calls.append(name.rsplit("/", 1)[-1])
        return (1, "", "") if name.endswith("wait-leaf.sh") else (0, "", "")

    monkeypatch.setattr(fused, "launch", lambda *a, **kw: None)
    monkeypatch.setattr(fused, "call", call)
    monkeypatch.setattr(fused, "run_script", lambda *a, **kw: (0, "plan: verify-branch repair step\n" * 3, "")
                        if a[:2] == ("git", "log") and BASE + "..HEAD" in a else (0, "", ""))
    code, _, _ = run_cli(verify_branch, ["12"], cwd=str(tmp_path))
    assert (code, "bail.sh" in calls, named(open_repairs(wt), "a spring recoils")) == (1, False, [True])


def test_6324_in_a_run_with_a_replacement_step_every_unpinned_behaviour_is_appended_in_one_commit(
        monkeypatch, run_cli, tmp_path):
    fused = importlib.import_module("veri.fused")
    verify_branch = importlib.import_module("veri.verify_branch")
    wt = tmp_path / ".tdd" / "wt" / "12"
    (wt / ".tdd").mkdir(parents=True)
    (tmp_path / ".git").mkdir()
    (wt / ".tdd" / "issue-12-preflight").write_text("worktree=%s\nfast_cmd=make unit\n" % wt)
    (wt / ".tdd" / "issue-12-spec.md").write_text("spec\n")
    (wt / ".tdd" / "verify-branch.reason").write_text(
        "two guards went missing\nUNPINNED: a gear meshes\nUNPINNED: a spring recoils\nVERDICT: REJECT\n")
    (tmp_path / ".tdd" / "issue-12-branch-base").write_text(BASE + "\n")
    (wt / ".tdd" / "issue-12.md").write_text("- [x] build the gear again ⟦replacement⟧ ⟦criterion 1⟧\n")
    monkeypatch.delenv("VERI_BRANCH_REPAIRS", raising=False)
    gits = []

    def run_script(name, *args, **kw):
        if name == "git":
            gits.append(list(args))
        return (1, "", "") if name.endswith("wait-leaf.sh") else (0, "", "")

    monkeypatch.setattr(fused, "launch", lambda *a, **kw: None)
    monkeypatch.setattr(fused, "run_script", run_script)
    run_cli(verify_branch, ["12"], cwd=str(tmp_path))
    messages = [a[a.index("-m") + 1] for a in gits if "commit" in a and "-m" in a]
    assert (named(open_repairs(wt), "a gear meshes", "a spring recoils"), messages) == (
        [True, True], ["plan: verify-branch repair step"])


def test_6660_in_a_run_with_a_replacement_step_a_reject_appends_one_diff_checked_step_naming_every_unpinned_behaviour(
        monkeypatch, run_cli, tmp_path):
    fused = importlib.import_module("veri.fused")
    ledger = importlib.import_module("ledger")
    verify_branch = importlib.import_module("veri.verify_branch")
    wt = tmp_path / ".tdd" / "wt" / "12"
    (wt / ".tdd").mkdir(parents=True)
    (tmp_path / ".git").mkdir()
    (wt / ".tdd" / "issue-12-preflight").write_text("worktree=%s\nfast_cmd=make unit\n" % wt)
    (wt / ".tdd" / "issue-12-spec.md").write_text("spec\n")
    (wt / ".tdd" / "verify-branch.reason").write_text(
        "UNPINNED: a gear meshes\nUNPINNED: a spring recoils\nVERDICT: REJECT\n")
    (tmp_path / ".tdd" / "issue-12-branch-base").write_text(BASE + "\n")
    (wt / ".tdd" / "issue-12.md").write_text("- [x] build the gear again ⟦replacement⟧ ⟦criterion 1⟧\n")
    monkeypatch.delenv("VERI_BRANCH_REPAIRS", raising=False)
    monkeypatch.setattr(fused, "launch", lambda *a, **kw: None)
    monkeypatch.setattr(fused, "run_script",
                        lambda name, *a, **kw: (1, "", "") if name.endswith("wait-leaf.sh") else (0, "", ""))
    run_cli(verify_branch, ["12"], cwd=str(tmp_path))
    assert [("a gear meshes" in step, "a spring recoils" in step,
             "⟦diff-checked⟧" in ledger.trailing_markers(step), "⟦replacement⟧" in ledger.trailing_markers(step))
            for step in open_repairs(wt)] == [(True, True, True, False)]


def test_6569_a_reject_whose_reason_holds_an_unpinned_line_and_a_moved_gap_line_appends_a_step_for_the_unpinned_line_alone(
        monkeypatch, run_cli, tmp_path):
    fused = importlib.import_module("veri.fused")
    verify_branch = importlib.import_module("veri.verify_branch")
    wt = tmp_path / ".tdd" / "wt" / "12"
    (wt / ".tdd").mkdir(parents=True)
    (tmp_path / ".git").mkdir()
    (wt / ".tdd" / "issue-12-preflight").write_text("worktree=%s\nfast_cmd=make unit\n" % wt)
    (wt / ".tdd" / "issue-12-spec.md").write_text("spec\n")
    (wt / ".tdd" / "verify-branch.reason").write_text(
        "MOVED_GAP: lib/gears.py | mesh | an empty train raises\nUNPINNED: a spring recoils\nVERDICT: REJECT\n")
    (tmp_path / ".tdd" / "issue-12-branch-base").write_text(BASE + "\n")
    (wt / ".tdd" / "issue-12.md").write_text("- [x] a gear turns ⟦criterion 1⟧\n")
    monkeypatch.delenv("VERI_BRANCH_REPAIRS", raising=False)
    monkeypatch.setattr(fused, "launch", lambda *a, **kw: None)
    monkeypatch.setattr(fused, "call", lambda name, *a, **kw: (
        (1, "", "") if name.endswith("wait-leaf.sh") else (0, "", "")))
    monkeypatch.setattr(fused, "run_script",
                        lambda name, *a, **kw: (1, "", "") if name.endswith("wait-leaf.sh") else (0, "", ""))
    code, _, _ = run_cli(verify_branch, ["12"], cwd=str(tmp_path))
    removal = "delete the extra code of what verify-branch rejected: UNPINNED: a spring recoils"
    assert (code, named(open_repairs(wt), removal, "an empty train raises")) == (1, [True, False])


def test_6569_a_reject_whose_reason_holds_a_plain_reason_and_moved_gap_lines_appends_one_diff_checked_step_without_them(
        monkeypatch, run_cli, tmp_path):
    fused = importlib.import_module("veri.fused")
    verify_branch = importlib.import_module("veri.verify_branch")
    wt = tmp_path / ".tdd" / "wt" / "12"
    (wt / ".tdd").mkdir(parents=True)
    (tmp_path / ".git").mkdir()
    (wt / ".tdd" / "issue-12-preflight").write_text("worktree=%s\nfast_cmd=make unit\n" % wt)
    (wt / ".tdd" / "issue-12-spec.md").write_text("spec\n")
    (wt / ".tdd" / "verify-branch.reason").write_text(
        "MOVED_GAP: lib/gears.py | mesh | an empty train raises\nthe usage string omits the flag\n"
        "MOVED_GAP: lib/springs.py | recoil | a slack spring is refused\nVERDICT: REJECT\n")
    (tmp_path / ".tdd" / "issue-12-branch-base").write_text(BASE + "\n")
    (wt / ".tdd" / "issue-12.md").write_text("- [x] a gear turns ⟦criterion 1⟧\n")
    monkeypatch.delenv("VERI_BRANCH_REPAIRS", raising=False)
    monkeypatch.setattr(fused, "launch", lambda *a, **kw: None)
    monkeypatch.setattr(fused, "call", lambda name, *a, **kw: (
        (1, "", "") if name.endswith("wait-leaf.sh") else (0, "", "")))
    monkeypatch.setattr(fused, "run_script",
                        lambda name, *a, **kw: (1, "", "") if name.endswith("wait-leaf.sh") else (0, "", ""))
    code, _, _ = run_cli(verify_branch, ["12"], cwd=str(tmp_path))
    repairs = [line for line in (wt / ".tdd" / "issue-12.md").read_text().split("\n") if "⟦branch-repair⟧" in line]
    carried = [("⟦diff-checked⟧" in line, "the usage string omits the flag" in line,
                [gap for gap in ("MOVED_GAP", "an empty train raises", "a slack spring is refused") if gap in line])
               for line in repairs]
    assert (code, carried) == (1, [(True, True, [])])


def test_6655_a_reject_whose_reason_holds_a_plain_reason_and_unchecked_lines_appends_one_diff_checked_step_without_them(
        monkeypatch, run_cli, tmp_path):
    fused = importlib.import_module("veri.fused")
    verify_branch = importlib.import_module("veri.verify_branch")
    wt = tmp_path / ".tdd" / "wt" / "12"
    (wt / ".tdd").mkdir(parents=True)
    (tmp_path / ".git").mkdir()
    (wt / ".tdd" / "issue-12-preflight").write_text("worktree=%s\nfast_cmd=make unit\n" % wt)
    (wt / ".tdd" / "issue-12-spec.md").write_text("spec\n")
    (wt / ".tdd" / "verify-branch.reason").write_text(
        "UNCHECKED: an empty train raises\nthe usage string omits the flag\n"
        "UNCHECKED: a slack spring is refused\nVERDICT: REJECT\n")
    (tmp_path / ".tdd" / "issue-12-branch-base").write_text(BASE + "\n")
    (wt / ".tdd" / "issue-12.md").write_text("- [x] a gear turns ⟦criterion 1⟧\n")
    monkeypatch.delenv("VERI_BRANCH_REPAIRS", raising=False)
    monkeypatch.setattr(fused, "launch", lambda *a, **kw: None)
    monkeypatch.setattr(fused, "call", lambda name, *a, **kw: (
        (1, "", "") if name.endswith("wait-leaf.sh") else (0, "", "")))
    monkeypatch.setattr(fused, "run_script",
                        lambda name, *a, **kw: (1, "", "") if name.endswith("wait-leaf.sh") else (0, "", ""))
    code, _, _ = run_cli(verify_branch, ["12"], cwd=str(tmp_path))
    repairs = [line for line in (wt / ".tdd" / "issue-12.md").read_text().split("\n") if "⟦branch-repair⟧" in line]
    carried = [("⟦diff-checked⟧" in line, "the usage string omits the flag" in line,
                [left for left in ("UNCHECKED", "an empty train raises", "a slack spring is refused") if left in line])
               for line in repairs]
    assert (code, carried) == (1, [(True, True, [])])


def test_6655_a_reject_whose_reason_holds_unpinned_lines_and_unchecked_lines_appends_steps_naming_the_unpinned_behaviours_alone(
        monkeypatch, run_cli, tmp_path):
    fused = importlib.import_module("veri.fused")
    verify_branch = importlib.import_module("veri.verify_branch")
    wt = tmp_path / ".tdd" / "wt" / "12"
    (wt / ".tdd").mkdir(parents=True)
    (tmp_path / ".git").mkdir()
    (wt / ".tdd" / "issue-12-preflight").write_text("worktree=%s\nfast_cmd=make unit\n" % wt)
    (wt / ".tdd" / "issue-12-spec.md").write_text("spec\n")
    (wt / ".tdd" / "verify-branch.reason").write_text(
        "UNCHECKED: an empty train raises\nUNPINNED: a gear meshes\nUNPINNED: a spring recoils\n"
        "UNCHECKED: a slack spring is refused\nVERDICT: REJECT\n")
    (tmp_path / ".tdd" / "issue-12-branch-base").write_text(BASE + "\n")
    (wt / ".tdd" / "issue-12.md").write_text("- [x] a gear turns ⟦criterion 1⟧\n")
    monkeypatch.delenv("VERI_BRANCH_REPAIRS", raising=False)
    monkeypatch.setattr(fused, "launch", lambda *a, **kw: None)
    monkeypatch.setattr(fused, "call", lambda name, *a, **kw: (
        (1, "", "") if name.endswith("wait-leaf.sh") else (0, "", "")))
    monkeypatch.setattr(fused, "run_script",
                        lambda name, *a, **kw: (1, "", "") if name.endswith("wait-leaf.sh") else (0, "", ""))
    code, _, _ = run_cli(verify_branch, ["12"], cwd=str(tmp_path))
    removal = ("delete the extra code of what verify-branch rejected: "
               "UNPINNED: a gear meshes; UNPINNED: a spring recoils")
    assert (code, named(open_repairs(wt), removal,
                        "UNCHECKED", "an empty train raises", "a slack spring is refused")) == (
        1, [True, False, False, False])


@pytest.mark.parametrize("gap_line", [
    "Moved_Gap: lib/gears.py | mesh | an empty train raises",
    "   MOVED_GAP: lib/gears.py | mesh | an empty train raises",
    "- MOVED_GAP: lib/gears.py | mesh | an empty train raises",
    "`MOVED_GAP: lib/gears.py | mesh | an empty train raises`",
])
def test_6569_a_reject_with_a_plain_reason_and_a_leniently_written_moved_gap_line_appends_a_step_without_it(
        monkeypatch, run_cli, tmp_path, gap_line):
    fused = importlib.import_module("veri.fused")
    verify_branch = importlib.import_module("veri.verify_branch")
    wt = tmp_path / ".tdd" / "wt" / "12"
    (wt / ".tdd").mkdir(parents=True)
    (tmp_path / ".git").mkdir()
    (wt / ".tdd" / "issue-12-preflight").write_text("worktree=%s\nfast_cmd=make unit\n" % wt)
    (wt / ".tdd" / "issue-12-spec.md").write_text("spec\n")
    (wt / ".tdd" / "verify-branch.reason").write_text(
        "the usage string omits the flag\n%s\nVERDICT: REJECT\n" % gap_line)
    (tmp_path / ".tdd" / "issue-12-branch-base").write_text(BASE + "\n")
    (wt / ".tdd" / "issue-12.md").write_text("- [x] a gear turns ⟦criterion 1⟧\n")
    monkeypatch.delenv("VERI_BRANCH_REPAIRS", raising=False)
    monkeypatch.setattr(fused, "launch", lambda *a, **kw: None)
    monkeypatch.setattr(fused, "call", lambda name, *a, **kw: (
        (1, "", "") if name.endswith("wait-leaf.sh") else (0, "", "")))
    monkeypatch.setattr(fused, "run_script",
                        lambda name, *a, **kw: (1, "", "") if name.endswith("wait-leaf.sh") else (0, "", ""))
    code, _, _ = run_cli(verify_branch, ["12"], cwd=str(tmp_path))
    repairs = [line for line in (wt / ".tdd" / "issue-12.md").read_text().split("\n") if "⟦branch-repair⟧" in line]
    carried = [("the usage string omits the flag" in line, "an empty train raises" in line) for line in repairs]
    assert (code, carried) == (1, [(True, False)])


def test_6569_a_reject_with_moved_gap_lines_writes_no_moved_gaps_file_and_files_no_issue(
        monkeypatch, run_cli, tmp_path):
    fused = importlib.import_module("veri.fused")
    github = importlib.import_module("github")
    github_queue = importlib.import_module("github_queue")
    verify_branch = importlib.import_module("veri.verify_branch")
    wt = tmp_path / ".tdd" / "wt" / "12"
    (wt / ".tdd").mkdir(parents=True)
    (tmp_path / ".git").mkdir()
    (wt / ".tdd" / "issue-12-preflight").write_text("worktree=%s\nfast_cmd=make unit\n" % wt)
    (wt / ".tdd" / "issue-12-spec.md").write_text("spec\n")
    (wt / ".tdd" / "verify-branch.reason").write_text(
        "MOVED_GAP: lib/gears.py | mesh | an empty train raises\nUNPINNED: a spring recoils\nVERDICT: REJECT\n")
    (tmp_path / ".tdd" / "issue-12-branch-base").write_text(BASE + "\n")
    (wt / ".tdd" / "issue-12.md").write_text("- [x] a gear turns ⟦criterion 1⟧\n")
    monkeypatch.delenv("VERI_BRANCH_REPAIRS", raising=False)
    filed = []
    monkeypatch.setattr(github, "gh_issue_create", lambda *a: filed.append(a) or "/issues/99")
    monkeypatch.setattr(github_queue, "queue_issue", lambda *a: filed.append(a))
    monkeypatch.setattr(github, "run_gh", lambda *a, **kw: pytest.fail("gh %s" % (a,)))
    monkeypatch.setattr(fused, "launch", lambda *a, **kw: None)
    monkeypatch.setattr(fused, "call", lambda name, *a, **kw: (
        (1, "", "") if name.endswith("wait-leaf.sh") else (0, "", "")))
    monkeypatch.setattr(fused, "run_script",
                        lambda name, *a, **kw: (1, "", "") if name.endswith("wait-leaf.sh") else (0, "", ""))
    code, _, _ = run_cli(verify_branch, ["12"], cwd=str(tmp_path))
    assert (code, list(tmp_path.rglob("issue-12-moved-gaps.md")), filed) == (1, [], [])


def test_6569_a_pass_with_no_moved_gap_line_writes_no_moved_gaps_file_and_makes_no_github_call(
        monkeypatch, run_cli, tmp_path):
    fused = importlib.import_module("veri.fused")
    github = importlib.import_module("github")
    github_queue = importlib.import_module("github_queue")
    verify_branch = importlib.import_module("veri.verify_branch")
    wt = tmp_path / ".tdd" / "wt" / "12"
    (wt / ".tdd").mkdir(parents=True)
    (tmp_path / ".git").mkdir()
    (wt / ".tdd" / "issue-12-preflight").write_text("worktree=%s\nfast_cmd=make unit\n" % wt)
    (wt / ".tdd" / "issue-12-spec.md").write_text("spec\n")
    (wt / ".tdd" / "verify-branch.reason").write_text("every criterion is pinned\nVERDICT: PASS\n")
    (tmp_path / ".tdd" / "issue-12-branch-base").write_text(BASE + "\n")
    (wt / ".tdd" / "issue-12.md").write_text("- [x] a gear turns ⟦criterion 1⟧\n")
    github_calls = []
    monkeypatch.setattr(github, "bounded", lambda *a, **kw: github_calls.append(a))
    monkeypatch.setattr(github, "gh_issue_create", lambda *a: github_calls.append(a) or "/issues/99")
    monkeypatch.setattr(github_queue, "queue_issue", lambda *a: github_calls.append(a))
    monkeypatch.setattr(fused, "launch", lambda *a, **kw: None)
    monkeypatch.setattr(fused, "call", lambda *a, **kw: (0, "", ""))
    monkeypatch.setattr(fused, "run_script", lambda *a, **kw: (0, "", ""))
    code, _, _ = run_cli(verify_branch, ["12"], cwd=str(tmp_path))
    assert (code, list(tmp_path.rglob("issue-12-moved-gaps.md")), github_calls) == (0, [], [])


def test_6569_a_pass_with_moved_gap_lines_writes_each_gaps_file_symbol_and_behaviour_to_the_moved_gaps_file_and_exits_0(
        monkeypatch, run_cli, tmp_path):
    fused = importlib.import_module("veri.fused")
    github = importlib.import_module("github")
    github_queue = importlib.import_module("github_queue")
    verify_branch = importlib.import_module("veri.verify_branch")
    wt = tmp_path / ".tdd" / "wt" / "12"
    (wt / ".tdd").mkdir(parents=True)
    (tmp_path / ".git").mkdir()
    (wt / ".tdd" / "issue-12-preflight").write_text("worktree=%s\nfast_cmd=make unit\n" % wt)
    (wt / ".tdd" / "issue-12-spec.md").write_text("spec\n")
    (wt / ".tdd" / "verify-branch.reason").write_text(
        "MOVED_GAP: lib/gears.py | mesh | an empty train raises\n"
        "MOVED_GAP: lib/springs.py | recoil | a slack spring is refused\nVERDICT: PASS\n")
    (tmp_path / ".tdd" / "issue-12-branch-base").write_text(BASE + "\n")
    (wt / ".tdd" / "issue-12.md").write_text("- [x] a gear turns ⟦criterion 1⟧\n")
    monkeypatch.setattr(github, "run_gh", lambda *a, **kw: pytest.fail("gh %s" % (a,)))
    monkeypatch.setattr(github, "gh_issue_list", lambda *a, **kw: "[]")
    monkeypatch.setattr(github, "gh_label_ensure", lambda *a: None)
    monkeypatch.setattr(github, "gh_issue_add_label", lambda *a: None)
    monkeypatch.setattr(github, "gh_issue_create", lambda *a: "/issues/99")
    monkeypatch.setattr(github_queue, "open_titled", lambda *a: [])
    monkeypatch.setattr(github_queue, "queue_issue", lambda *a: None)
    monkeypatch.setattr(fused, "launch", lambda *a, **kw: None)
    monkeypatch.setattr(fused, "call", lambda *a, **kw: (0, "", ""))
    monkeypatch.setattr(fused, "run_script", lambda *a, **kw: (0, "", ""))
    code, _, _ = run_cli(verify_branch, ["12"], cwd=str(tmp_path))
    gaps = wt / ".tdd" / "issue-12-moved-gaps.md"
    written = gaps.read_text() if gaps.exists() else ""
    held = [[part in written for part in gap] for gap in (
        ("lib/gears.py", "mesh", "an empty train raises"),
        ("lib/springs.py", "recoil", "a slack spring is refused"))]
    assert (code, held) == (0, [[True, True, True], [True, True, True]])


@pytest.mark.parametrize("gap_line", [
    "Moved_Gap: lib/gears.py | mesh | an empty train raises",
    "   MOVED_GAP: lib/gears.py | mesh | an empty train raises",
    "- MOVED_GAP: lib/gears.py | mesh | an empty train raises",
    "`MOVED_GAP: lib/gears.py | mesh | an empty train raises`",
], ids=["other-case", "leading-space", "list-bullet", "opening-backtick"])
def test_6569_a_pass_with_a_leniently_written_moved_gap_line_writes_that_gap_to_the_moved_gaps_file(
        monkeypatch, run_cli, tmp_path, gap_line):
    fused = importlib.import_module("veri.fused")
    github = importlib.import_module("github")
    github_queue = importlib.import_module("github_queue")
    verify_branch = importlib.import_module("veri.verify_branch")
    wt = tmp_path / ".tdd" / "wt" / "12"
    (wt / ".tdd").mkdir(parents=True)
    (tmp_path / ".git").mkdir()
    (wt / ".tdd" / "issue-12-preflight").write_text("worktree=%s\nfast_cmd=make unit\n" % wt)
    (wt / ".tdd" / "issue-12-spec.md").write_text("spec\n")
    (wt / ".tdd" / "verify-branch.reason").write_text("%s\nVERDICT: PASS\n" % gap_line)
    (tmp_path / ".tdd" / "issue-12-branch-base").write_text(BASE + "\n")
    (wt / ".tdd" / "issue-12.md").write_text("- [x] a gear turns ⟦criterion 1⟧\n")
    monkeypatch.setattr(github, "run_gh", lambda *a, **kw: pytest.fail("gh %s" % (a,)))
    monkeypatch.setattr(github, "gh_issue_list", lambda *a, **kw: "[]")
    monkeypatch.setattr(github, "gh_label_ensure", lambda *a: None)
    monkeypatch.setattr(github, "gh_issue_add_label", lambda *a: None)
    monkeypatch.setattr(github, "gh_issue_create", lambda *a: "/issues/99")
    monkeypatch.setattr(github_queue, "open_titled", lambda *a: [])
    monkeypatch.setattr(github_queue, "queue_issue", lambda *a: None)
    monkeypatch.setattr(fused, "launch", lambda *a, **kw: None)
    monkeypatch.setattr(fused, "call", lambda *a, **kw: (0, "", ""))
    monkeypatch.setattr(fused, "run_script", lambda *a, **kw: (0, "", ""))
    code, _, _ = run_cli(verify_branch, ["12"], cwd=str(tmp_path))
    gaps = wt / ".tdd" / "issue-12-moved-gaps.md"
    written = gaps.read_text() if gaps.exists() else ""
    held = [part in written for part in ("lib/gears.py", "mesh", "an empty train raises")]
    assert (code, held) == (0, [True, True, True])


def test_6569_a_pass_with_moved_gap_lines_under_a_lane_files_one_issue_titled_and_labelled_for_that_lane(
        monkeypatch, run_cli, tmp_path):
    fused = importlib.import_module("veri.fused")
    github = importlib.import_module("github")
    github_queue = importlib.import_module("github_queue")
    verify_branch = importlib.import_module("veri.verify_branch")
    wt = tmp_path / ".tdd" / "wt" / "12"
    (wt / ".tdd").mkdir(parents=True)
    (tmp_path / ".git").mkdir()
    (wt / ".tdd" / "issue-12-preflight").write_text("worktree=%s\nfast_cmd=make unit\n" % wt)
    (wt / ".tdd" / "issue-12-spec.md").write_text("spec\n")
    (wt / ".tdd" / "verify-branch.reason").write_text(
        "MOVED_GAP: lib/gears.py | mesh | an empty train raises\n"
        "MOVED_GAP: lib/springs.py | recoil | a slack spring is refused\nVERDICT: PASS\n")
    (tmp_path / ".tdd" / "issue-12-branch-base").write_text(BASE + "\n")
    (wt / ".tdd" / "issue-12.md").write_text("- [x] a gear turns ⟦criterion 1⟧\n")
    monkeypatch.setenv("VERI_LABEL", "ready-for-agent:mu")
    titles, labels = [], []
    monkeypatch.setattr(github, "run_gh", lambda *a, **kw: pytest.fail("gh %s" % (a,)))
    monkeypatch.setattr(github, "gh_issue_list", lambda *a, **kw: "[]")
    monkeypatch.setattr(github, "gh_label_ensure", lambda *a: None)
    monkeypatch.setattr(github, "gh_issue_add_label", lambda number, label: labels.append(label))
    monkeypatch.setattr(github, "gh_issue_create",
                        lambda title, body, *given: titles.append(title) or labels.extend(given) or "/issues/99")
    monkeypatch.setattr(github_queue, "open_titled", lambda *a: [])
    monkeypatch.setattr(github_queue, "queue_issue", lambda *a: pytest.fail("queued %s" % (a,)))
    monkeypatch.setattr(fused, "launch", lambda *a, **kw: None)
    monkeypatch.setattr(fused, "call", lambda *a, **kw: (0, "", ""))
    monkeypatch.setattr(fused, "run_script", lambda *a, **kw: (0, "", ""))
    run_cli(verify_branch, ["12"], cwd=str(tmp_path))
    assert (titles, sorted(set(labels))) == (
        ["Replace the untested code #12 moved"], ["candidate", "filed-by:mu", "legacy"])


def test_6569_a_pass_with_moved_gap_lines_creates_the_legacy_label_the_repository_lacks_before_filing_the_issue(
        monkeypatch, run_cli, tmp_path):
    fused = importlib.import_module("veri.fused")
    github = importlib.import_module("github")
    github_queue = importlib.import_module("github_queue")
    verify_branch = importlib.import_module("veri.verify_branch")
    wt = tmp_path / ".tdd" / "wt" / "12"
    (wt / ".tdd").mkdir(parents=True)
    (tmp_path / ".git").mkdir()
    (wt / ".tdd" / "issue-12-preflight").write_text("worktree=%s\nfast_cmd=make unit\n" % wt)
    (wt / ".tdd" / "issue-12-spec.md").write_text("spec\n")
    (wt / ".tdd" / "verify-branch.reason").write_text(
        "MOVED_GAP: lib/gears.py | mesh | an empty train raises\nVERDICT: PASS\n")
    (tmp_path / ".tdd" / "issue-12-branch-base").write_text(BASE + "\n")
    (wt / ".tdd" / "issue-12.md").write_text("- [x] a gear turns ⟦criterion 1⟧\n")
    monkeypatch.setenv("VERI_LABEL", "ready-for-agent:mu")
    repository = {"candidate", "filed-by:mu"}
    legacy_there_at_filing = []

    def gh(*args, **kwargs):
        name = next((a[len("name="):] for a in args if a.startswith("name=")), None)
        if name is not None:
            if name in repository:
                return subprocess.CompletedProcess(args, 1, "", "HTTP 422 already_exists")
            repository.add(name)
            return subprocess.CompletedProcess(args, 0, "", "")
        if args[-1].rsplit("/", 1)[-1] in repository:
            return subprocess.CompletedProcess(args, 0, "", "")
        return subprocess.CompletedProcess(args, 1, "", "HTTP 404")

    monkeypatch.setattr(github, "run_gh", gh)
    monkeypatch.setattr(github, "gh_issue_list", lambda *a, **kw: "[]")
    monkeypatch.setattr(github, "gh_issue_add_label", lambda *a: None)
    monkeypatch.setattr(github, "gh_issue_create",
                        lambda *a: legacy_there_at_filing.append("legacy" in repository) or "/issues/99")
    monkeypatch.setattr(github_queue, "open_titled", lambda *a: [])
    monkeypatch.setattr(github_queue, "queue_issue", lambda *a: pytest.fail("queued %s" % (a,)))
    monkeypatch.setattr(fused, "launch", lambda *a, **kw: None)
    monkeypatch.setattr(fused, "call", lambda *a, **kw: (0, "", ""))
    monkeypatch.setattr(fused, "run_script", lambda *a, **kw: (0, "", ""))
    run_cli(verify_branch, ["12"], cwd=str(tmp_path))
    assert legacy_there_at_filing == [True]


def test_6569_a_pass_with_moved_gap_lines_files_an_issue_whose_body_lists_the_gaps_its_criterion_and_its_blocker(
        monkeypatch, run_cli, tmp_path):
    fused = importlib.import_module("veri.fused")
    github = importlib.import_module("github")
    github_queue = importlib.import_module("github_queue")
    verify_branch = importlib.import_module("veri.verify_branch")
    wt = tmp_path / ".tdd" / "wt" / "12"
    (wt / ".tdd").mkdir(parents=True)
    (tmp_path / ".git").mkdir()
    for root in (tmp_path, wt):
        (root / "CLAUDE.md").write_text("veri: fast tests: `make unit`\nveri: all tests: `make everything`\n")
    (wt / ".tdd" / "issue-12-preflight").write_text("worktree=%s\nfast_cmd=make unit\n" % wt)
    (wt / ".tdd" / "issue-12-spec.md").write_text("spec\n")
    (wt / ".tdd" / "verify-branch.reason").write_text(
        "MOVED_GAP: lib/gears.py | mesh | an empty train raises\n"
        "MOVED_GAP: lib/springs.py | recoil | a slack spring is refused\nVERDICT: PASS\n")
    (tmp_path / ".tdd" / "issue-12-branch-base").write_text(BASE + "\n")
    (wt / ".tdd" / "issue-12.md").write_text("- [x] a gear turns ⟦criterion 1⟧\n")
    bodies = []
    monkeypatch.setattr(github, "run_gh", lambda *a, **kw: pytest.fail("gh %s" % (a,)))
    monkeypatch.setattr(github, "gh_issue_list", lambda *a, **kw: "[]")
    monkeypatch.setattr(github, "gh_label_ensure", lambda *a: None)
    monkeypatch.setattr(github, "gh_issue_add_label", lambda *a: None)
    monkeypatch.setattr(github, "gh_issue_create", lambda title, body, *given: bodies.append(body) or "/issues/99")
    monkeypatch.setattr(github_queue, "open_titled", lambda *a: [])
    monkeypatch.setattr(github_queue, "queue_issue", lambda *a: pytest.fail("queued %s" % (a,)))
    monkeypatch.setattr(fused, "launch", lambda *a, **kw: None)
    monkeypatch.setattr(fused, "call", lambda *a, **kw: (0, "", ""))
    monkeypatch.setattr(fused, "run_script", lambda *a, **kw: (0, "", ""))
    run_cli(verify_branch, ["12"], cwd=str(tmp_path))
    body = "".join(bodies)
    sections = {}
    heading = ""
    for line in body.split("\n"):
        if line.startswith("## "):
            heading = line[3:].strip()
        else:
            sections.setdefault(heading, []).append(line.strip())
    listed = [any(all(part in line for part in gap) for line in body.split("\n")) for gap in (
        ("lib/gears.py", "mesh", "an empty train raises"),
        ("lib/springs.py", "recoil", "a slack spring is refused"))]
    criteria = [line for line in sections.get("Acceptance criteria", []) if line.startswith("- [ ] ")]
    named = [[word in line for word in ("TDD", "delete", "pins")] for line in criteria]
    assert (listed, named, "- #12" in sections.get("Blocked by", []),
            "Test command: make everything" in body.split("\n")) == ([True, True], [[True, True, True]], True, True)


def test_6569_a_pass_with_moved_gap_lines_and_no_all_tests_command_files_the_issue_without_a_test_command_line(
        monkeypatch, run_cli, tmp_path):
    fused = importlib.import_module("veri.fused")
    github = importlib.import_module("github")
    github_queue = importlib.import_module("github_queue")
    verify_branch = importlib.import_module("veri.verify_branch")
    wt = tmp_path / ".tdd" / "wt" / "12"
    (wt / ".tdd").mkdir(parents=True)
    (tmp_path / ".git").mkdir()
    for root in (tmp_path, wt):
        (root / "CLAUDE.md").write_text("veri: fast tests: `make unit`\n")
    (wt / ".tdd" / "issue-12-preflight").write_text("worktree=%s\nfast_cmd=make unit\n" % wt)
    (wt / ".tdd" / "issue-12-spec.md").write_text("spec\n")
    (wt / ".tdd" / "verify-branch.reason").write_text(
        "MOVED_GAP: lib/gears.py | mesh | an empty train raises\nVERDICT: PASS\n")
    (tmp_path / ".tdd" / "issue-12-branch-base").write_text(BASE + "\n")
    (wt / ".tdd" / "issue-12.md").write_text("- [x] a gear turns ⟦criterion 1⟧\n")
    bodies = []
    monkeypatch.setattr(github, "run_gh", lambda *a, **kw: pytest.fail("gh %s" % (a,)))
    monkeypatch.setattr(github, "gh_issue_list", lambda *a, **kw: "[]")
    monkeypatch.setattr(github, "gh_label_ensure", lambda *a: None)
    monkeypatch.setattr(github, "gh_issue_add_label", lambda *a: None)
    monkeypatch.setattr(github, "gh_issue_create", lambda title, body, *given: bodies.append(body) or "/issues/99")
    monkeypatch.setattr(github_queue, "open_titled", lambda *a: [])
    monkeypatch.setattr(github_queue, "queue_issue", lambda *a: pytest.fail("queued %s" % (a,)))
    monkeypatch.setattr(fused, "launch", lambda *a, **kw: None)
    monkeypatch.setattr(fused, "call", lambda *a, **kw: (0, "", ""))
    monkeypatch.setattr(fused, "run_script", lambda *a, **kw: (0, "", ""))
    run_cli(verify_branch, ["12"], cwd=str(tmp_path))
    assert ["Test command:" in body for body in bodies] == [False]


def test_6569_the_filed_issues_body_carries_no_local_path_of_the_run_or_the_home_directory_of_a_moved_gap_line(
        monkeypatch, run_cli, tmp_path):
    fused = importlib.import_module("veri.fused")
    github = importlib.import_module("github")
    github_queue = importlib.import_module("github_queue")
    verify_branch = importlib.import_module("veri.verify_branch")
    wt = tmp_path / ".tdd" / "wt" / "12"
    (wt / ".tdd").mkdir(parents=True)
    (tmp_path / ".git").mkdir()
    home = os.path.expanduser("~")
    (wt / ".tdd" / "issue-12-preflight").write_text("worktree=%s\nfast_cmd=make unit\n" % wt)
    (wt / ".tdd" / "issue-12-spec.md").write_text("spec\n")
    (wt / ".tdd" / "verify-branch.reason").write_text(
        "MOVED_GAP: lib/gears.py | mesh | a train read from %s/trains.txt raises\n"
        "MOVED_GAP: lib/springs.py | recoil | a spring listed in %s/springs.txt is refused\n"
        "VERDICT: PASS\n" % (tmp_path, home))
    (tmp_path / ".tdd" / "issue-12-branch-base").write_text(BASE + "\n")
    (wt / ".tdd" / "issue-12.md").write_text("- [x] a gear turns ⟦criterion 1⟧\n")
    bodies = []
    monkeypatch.setattr(github, "run_gh", lambda *a, **kw: pytest.fail("gh %s" % (a,)))
    monkeypatch.setattr(github, "gh_issue_list", lambda *a, **kw: "[]")
    monkeypatch.setattr(github, "gh_label_ensure", lambda *a: None)
    monkeypatch.setattr(github, "gh_issue_add_label", lambda *a: None)
    monkeypatch.setattr(github, "gh_issue_create", lambda title, body, *given: bodies.append(body) or "/issues/99")
    monkeypatch.setattr(github_queue, "open_titled", lambda *a: [])
    monkeypatch.setattr(github_queue, "queue_issue", lambda *a: pytest.fail("queued %s" % (a,)))
    monkeypatch.setattr(fused, "launch", lambda *a, **kw: None)
    monkeypatch.setattr(fused, "call", lambda *a, **kw: (0, "", ""))
    monkeypatch.setattr(fused, "run_script", lambda *a, **kw: (0, "", ""))
    run_cli(verify_branch, ["12"], cwd=str(tmp_path))
    body = "".join(bodies)
    assert (len(bodies), str(tmp_path) in body, home in body,
            "lib/gears.py | mesh" in body, "lib/springs.py | recoil" in body) == (1, False, False, True, True)


def test_6569_a_gap_whose_file_and_symbol_another_open_legacy_issue_names_is_left_out_of_the_filed_issues_body(
        monkeypatch, run_cli, tmp_path):
    fused = importlib.import_module("veri.fused")
    github = importlib.import_module("github")
    github_queue = importlib.import_module("github_queue")
    verify_branch = importlib.import_module("veri.verify_branch")
    wt = tmp_path / ".tdd" / "wt" / "12"
    (wt / ".tdd").mkdir(parents=True)
    (tmp_path / ".git").mkdir()
    (wt / ".tdd" / "issue-12-preflight").write_text("worktree=%s\nfast_cmd=make unit\n" % wt)
    (wt / ".tdd" / "issue-12-spec.md").write_text("spec\n")
    (wt / ".tdd" / "verify-branch.reason").write_text(
        "MOVED_GAP: lib/gears.py | mesh | an empty train raises\n"
        "MOVED_GAP: lib/springs.py | recoil | a slack spring is refused\nVERDICT: PASS\n")
    (tmp_path / ".tdd" / "issue-12-branch-base").write_text(BASE + "\n")
    (wt / ".tdd" / "issue-12.md").write_text("- [x] a gear turns ⟦criterion 1⟧\n")
    naming_mesh = "Replace `mesh` in `lib/gears.py` by a component built with TDD.\n"
    naming_recoil = "Replace `recoil` in `lib/springs.py` by a component built with TDD.\n"
    issues = [{"number": 40, "title": "Replace the untested gear code", "state": "OPEN",
               "labels": [{"name": "legacy"}], "body": naming_mesh},
              {"number": 41, "title": "Replaced the untested spring code", "state": "CLOSED",
               "labels": [{"name": "legacy"}], "body": naming_recoil},
              {"number": 42, "title": "A slack spring", "state": "OPEN", "labels": [], "body": naming_recoil}]

    def listing(*args, **kw):
        asked = dict(zip(args[::2], args[1::2], strict=True))
        by_label = asked.get("--label") == "legacy" or "label:legacy" in asked.get("--search", "")
        return json.dumps([issue for issue in issues
                           if (asked.get("--state") != "open" or issue["state"] == "OPEN")
                           and (not by_label or {"name": "legacy"} in issue["labels"])])

    bodies = []
    monkeypatch.setattr(github, "run_gh", lambda *a, **kw: pytest.fail("gh %s" % (a,)))
    monkeypatch.setattr(github, "gh_issue_list", listing)
    monkeypatch.setattr(github, "gh_label_ensure", lambda *a: None)
    monkeypatch.setattr(github, "gh_issue_add_label", lambda *a: None)
    monkeypatch.setattr(github, "gh_issue_create", lambda title, body, *given: bodies.append(body) or "/issues/99")
    monkeypatch.setattr(github_queue, "open_titled", lambda *a: [])
    monkeypatch.setattr(github_queue, "queue_issue", lambda *a: pytest.fail("queued %s" % (a,)))
    monkeypatch.setattr(fused, "launch", lambda *a, **kw: None)
    monkeypatch.setattr(fused, "call", lambda *a, **kw: (0, "", ""))
    monkeypatch.setattr(fused, "run_script", lambda *a, **kw: (0, "", ""))
    run_cli(verify_branch, ["12"], cwd=str(tmp_path))
    listed = [[part in body for part in ("lib/gears.py | mesh", "lib/springs.py | recoil")] for body in bodies]
    assert listed == [[False, True]]


def test_6569_a_gap_named_by_an_open_legacy_issue_past_the_default_page_of_the_listing_is_left_out_of_the_filed_issues_body(
        monkeypatch, run_cli, tmp_path):
    fused = importlib.import_module("veri.fused")
    github = importlib.import_module("github")
    github_queue = importlib.import_module("github_queue")
    verify_branch = importlib.import_module("veri.verify_branch")
    wt = tmp_path / ".tdd" / "wt" / "12"
    (wt / ".tdd").mkdir(parents=True)
    (tmp_path / ".git").mkdir()
    (wt / ".tdd" / "issue-12-preflight").write_text("worktree=%s\nfast_cmd=make unit\n" % wt)
    (wt / ".tdd" / "issue-12-spec.md").write_text("spec\n")
    (wt / ".tdd" / "verify-branch.reason").write_text(
        "MOVED_GAP: lib/gears.py | mesh | an empty train raises\n"
        "MOVED_GAP: lib/springs.py | recoil | a slack spring is refused\nVERDICT: PASS\n")
    (tmp_path / ".tdd" / "issue-12-branch-base").write_text(BASE + "\n")
    (wt / ".tdd" / "issue-12.md").write_text("- [x] a gear turns ⟦criterion 1⟧\n")
    issues = [{"number": number, "title": "Replace other code %d" % number, "body": "Replace `other`.\n"}
              for number in range(40, 70)]
    issues.append({"number": 70, "title": "Replace the untested gear code",
                   "body": "Replace `mesh` in `lib/gears.py` by a component built with TDD.\n"})

    def listing(*args, **kw):
        asked = dict(zip(args[::2], args[1::2], strict=True))
        return json.dumps(issues[:int(asked.get("--limit", "30"))])

    bodies = []
    monkeypatch.setattr(github, "run_gh", lambda *a, **kw: pytest.fail("gh %s" % (a,)))
    monkeypatch.setattr(github, "gh_issue_list", listing)
    monkeypatch.setattr(github, "gh_label_ensure", lambda *a: None)
    monkeypatch.setattr(github, "gh_issue_add_label", lambda *a: None)
    monkeypatch.setattr(github, "gh_issue_create", lambda title, body, *given: bodies.append(body) or "/issues/99")
    monkeypatch.setattr(github_queue, "open_titled", lambda *a: [])
    monkeypatch.setattr(github_queue, "queue_issue", lambda *a: pytest.fail("queued %s" % (a,)))
    monkeypatch.setattr(fused, "launch", lambda *a, **kw: None)
    monkeypatch.setattr(fused, "call", lambda *a, **kw: (0, "", ""))
    monkeypatch.setattr(fused, "run_script", lambda *a, **kw: (0, "", ""))
    run_cli(verify_branch, ["12"], cwd=str(tmp_path))
    listed = [[part in body for part in ("lib/gears.py | mesh", "lib/springs.py | recoil")] for body in bodies]
    assert listed == [[False, True]]


@pytest.mark.parametrize("other_body", [
    "Replace `run_pr` in `lib/gears.py` by a component built with TDD.\n",
    "Replace `run` in `lib/gears.pyi` by a component built with TDD.\n",
], ids=["symbol", "file"])
def test_6569_a_gap_whose_symbol_or_file_is_only_part_of_a_longer_name_in_another_open_legacy_issue_stays_in_the_filed_issues_body(
        monkeypatch, run_cli, tmp_path, other_body):
    fused = importlib.import_module("veri.fused")
    github = importlib.import_module("github")
    github_queue = importlib.import_module("github_queue")
    verify_branch = importlib.import_module("veri.verify_branch")
    wt = tmp_path / ".tdd" / "wt" / "12"
    (wt / ".tdd").mkdir(parents=True)
    (tmp_path / ".git").mkdir()
    (wt / ".tdd" / "issue-12-preflight").write_text("worktree=%s\nfast_cmd=make unit\n" % wt)
    (wt / ".tdd" / "issue-12-spec.md").write_text("spec\n")
    (wt / ".tdd" / "verify-branch.reason").write_text(
        "MOVED_GAP: lib/gears.py | run | an empty train raises\nVERDICT: PASS\n")
    (tmp_path / ".tdd" / "issue-12-branch-base").write_text(BASE + "\n")
    (wt / ".tdd" / "issue-12.md").write_text("- [x] a gear turns ⟦criterion 1⟧\n")
    others = json.dumps([{"number": 40, "title": "Replace the untested gear code", "labels": [{"name": "legacy"}],
                          "body": other_body}])
    bodies = []
    monkeypatch.setattr(github, "run_gh", lambda *a, **kw: pytest.fail("gh %s" % (a,)))
    monkeypatch.setattr(github, "gh_issue_list", lambda *a, **kw: others)
    monkeypatch.setattr(github, "gh_label_ensure", lambda *a: None)
    monkeypatch.setattr(github, "gh_issue_add_label", lambda *a: None)
    monkeypatch.setattr(github, "gh_issue_create", lambda title, body, *given: bodies.append(body) or "/issues/99")
    monkeypatch.setattr(github_queue, "open_titled", lambda *a: [])
    monkeypatch.setattr(github_queue, "queue_issue", lambda *a: pytest.fail("queued %s" % (a,)))
    monkeypatch.setattr(fused, "launch", lambda *a, **kw: None)
    monkeypatch.setattr(fused, "call", lambda *a, **kw: (0, "", ""))
    monkeypatch.setattr(fused, "run_script", lambda *a, **kw: (0, "", ""))
    run_cli(verify_branch, ["12"], cwd=str(tmp_path))
    assert ["lib/gears.py | run" in body for body in bodies] == [True]


@pytest.mark.parametrize("other_body", [
    "Replace `run` in `vendor/lib/gears.py` by a component built with TDD.\n",
    "Replace `run-pr` in `lib/gears.py` by a component built with TDD.\n",
], ids=["file", "symbol"])
def test_6569_a_gap_whose_symbol_or_file_another_open_legacy_issue_names_only_inside_a_name_continued_by_punctuation_stays_in_the_filed_issues_body(
        monkeypatch, run_cli, tmp_path, other_body):
    fused = importlib.import_module("veri.fused")
    github = importlib.import_module("github")
    github_queue = importlib.import_module("github_queue")
    verify_branch = importlib.import_module("veri.verify_branch")
    wt = tmp_path / ".tdd" / "wt" / "12"
    (wt / ".tdd").mkdir(parents=True)
    (tmp_path / ".git").mkdir()
    (wt / ".tdd" / "issue-12-preflight").write_text("worktree=%s\nfast_cmd=make unit\n" % wt)
    (wt / ".tdd" / "issue-12-spec.md").write_text("spec\n")
    (wt / ".tdd" / "verify-branch.reason").write_text(
        "MOVED_GAP: lib/gears.py | run | an empty train raises\nVERDICT: PASS\n")
    (tmp_path / ".tdd" / "issue-12-branch-base").write_text(BASE + "\n")
    (wt / ".tdd" / "issue-12.md").write_text("- [x] a gear turns ⟦criterion 1⟧\n")
    others = json.dumps([{"number": 40, "title": "Replace the untested gear code", "labels": [{"name": "legacy"}],
                          "body": other_body}])
    bodies = []
    monkeypatch.setattr(github, "run_gh", lambda *a, **kw: pytest.fail("gh %s" % (a,)))
    monkeypatch.setattr(github, "gh_issue_list", lambda *a, **kw: others)
    monkeypatch.setattr(github, "gh_label_ensure", lambda *a: None)
    monkeypatch.setattr(github, "gh_issue_add_label", lambda *a: None)
    monkeypatch.setattr(github, "gh_issue_create", lambda title, body, *given: bodies.append(body) or "/issues/99")
    monkeypatch.setattr(github_queue, "open_titled", lambda *a: [])
    monkeypatch.setattr(github_queue, "queue_issue", lambda *a: pytest.fail("queued %s" % (a,)))
    monkeypatch.setattr(fused, "launch", lambda *a, **kw: None)
    monkeypatch.setattr(fused, "call", lambda *a, **kw: (0, "", ""))
    monkeypatch.setattr(fused, "run_script", lambda *a, **kw: (0, "", ""))
    run_cli(verify_branch, ["12"], cwd=str(tmp_path))
    assert ["lib/gears.py | run" in body for body in bodies] == [True]


def test_6569_a_gap_whose_file_or_symbol_another_open_legacy_issue_holds_only_after_a_hyphen_stays_in_the_filed_issues_body(
        monkeypatch, run_cli, tmp_path):
    fused = importlib.import_module("veri.fused")
    github = importlib.import_module("github")
    github_queue = importlib.import_module("github_queue")
    verify_branch = importlib.import_module("veri.verify_branch")
    wt = tmp_path / ".tdd" / "wt" / "12"
    (wt / ".tdd").mkdir(parents=True)
    (tmp_path / ".git").mkdir()
    (wt / ".tdd" / "issue-12-preflight").write_text("worktree=%s\nfast_cmd=make unit\n" % wt)
    (wt / ".tdd" / "issue-12-spec.md").write_text("spec\n")
    (wt / ".tdd" / "verify-branch.reason").write_text(
        "MOVED_GAP: lib/gears.py | run | an empty train raises\n"
        "MOVED_GAP: lib/springs.py | recoil | a slack spring is refused\nVERDICT: PASS\n")
    (tmp_path / ".tdd" / "issue-12-branch-base").write_text(BASE + "\n")
    (wt / ".tdd" / "issue-12.md").write_text("- [x] a gear turns ⟦criterion 1⟧\n")
    others = json.dumps([{"number": 40, "title": "Replace the untested gear code", "labels": [{"name": "legacy"}],
                          "body": "Replace `dry-run` in `lib/gears.py` by a component built with TDD.\n"
                                  "Replace `recoil` in `old-lib/springs.py` by a component built with TDD.\n"}])
    bodies = []
    monkeypatch.setattr(github, "run_gh", lambda *a, **kw: pytest.fail("gh %s" % (a,)))
    monkeypatch.setattr(github, "gh_issue_list", lambda *a, **kw: others)
    monkeypatch.setattr(github, "gh_label_ensure", lambda *a: None)
    monkeypatch.setattr(github, "gh_issue_add_label", lambda *a: None)
    monkeypatch.setattr(github, "gh_issue_create", lambda title, body, *given: bodies.append(body) or "/issues/99")
    monkeypatch.setattr(github_queue, "open_titled", lambda *a: [])
    monkeypatch.setattr(github_queue, "queue_issue", lambda *a: pytest.fail("queued %s" % (a,)))
    monkeypatch.setattr(fused, "launch", lambda *a, **kw: None)
    monkeypatch.setattr(fused, "call", lambda *a, **kw: (0, "", ""))
    monkeypatch.setattr(fused, "run_script", lambda *a, **kw: (0, "", ""))
    run_cli(verify_branch, ["12"], cwd=str(tmp_path))
    listed = [[part in body for part in ("lib/gears.py | run", "lib/springs.py | recoil")] for body in bodies]
    assert listed == [[True, True]]


def test_6569_a_gap_whose_file_or_symbol_another_open_legacy_issue_holds_only_after_a_dot_stays_in_the_filed_issues_body(
        monkeypatch, run_cli, tmp_path):
    fused = importlib.import_module("veri.fused")
    github = importlib.import_module("github")
    github_queue = importlib.import_module("github_queue")
    verify_branch = importlib.import_module("veri.verify_branch")
    wt = tmp_path / ".tdd" / "wt" / "12"
    (wt / ".tdd").mkdir(parents=True)
    (tmp_path / ".git").mkdir()
    (wt / ".tdd" / "issue-12-preflight").write_text("worktree=%s\nfast_cmd=make unit\n" % wt)
    (wt / ".tdd" / "issue-12-spec.md").write_text("spec\n")
    (wt / ".tdd" / "verify-branch.reason").write_text(
        "MOVED_GAP: lib/gears.py | run | an empty train raises\n"
        "MOVED_GAP: lib/springs.py | recoil | a slack spring is refused\nVERDICT: PASS\n")
    (tmp_path / ".tdd" / "issue-12-branch-base").write_text(BASE + "\n")
    (wt / ".tdd" / "issue-12.md").write_text("- [x] a gear turns ⟦criterion 1⟧\n")
    others = json.dumps([{"number": 40, "title": "Replace the untested gear code", "labels": [{"name": "legacy"}],
                          "body": "Replace `obj.run` in `lib/gears.py` by a component built with TDD.\n"
                                  "Replace `recoil` in `old.lib/springs.py` by a component built with TDD.\n"}])
    bodies = []
    monkeypatch.setattr(github, "run_gh", lambda *a, **kw: pytest.fail("gh %s" % (a,)))
    monkeypatch.setattr(github, "gh_issue_list", lambda *a, **kw: others)
    monkeypatch.setattr(github, "gh_label_ensure", lambda *a: None)
    monkeypatch.setattr(github, "gh_issue_add_label", lambda *a: None)
    monkeypatch.setattr(github, "gh_issue_create", lambda title, body, *given: bodies.append(body) or "/issues/99")
    monkeypatch.setattr(github_queue, "open_titled", lambda *a: [])
    monkeypatch.setattr(github_queue, "queue_issue", lambda *a: pytest.fail("queued %s" % (a,)))
    monkeypatch.setattr(fused, "launch", lambda *a, **kw: None)
    monkeypatch.setattr(fused, "call", lambda *a, **kw: (0, "", ""))
    monkeypatch.setattr(fused, "run_script", lambda *a, **kw: (0, "", ""))
    run_cli(verify_branch, ["12"], cwd=str(tmp_path))
    listed = [[part in body for part in ("lib/gears.py | run", "lib/springs.py | recoil")] for body in bodies]
    assert listed == [[True, True]]


def test_6569_a_gap_whose_file_or_symbol_another_open_legacy_issue_holds_only_as_the_tail_of_a_longer_word_stays_in_the_filed_issues_body(
        monkeypatch, run_cli, tmp_path):
    fused = importlib.import_module("veri.fused")
    github = importlib.import_module("github")
    github_queue = importlib.import_module("github_queue")
    verify_branch = importlib.import_module("veri.verify_branch")
    wt = tmp_path / ".tdd" / "wt" / "12"
    (wt / ".tdd").mkdir(parents=True)
    (tmp_path / ".git").mkdir()
    (wt / ".tdd" / "issue-12-preflight").write_text("worktree=%s\nfast_cmd=make unit\n" % wt)
    (wt / ".tdd" / "issue-12-spec.md").write_text("spec\n")
    (wt / ".tdd" / "verify-branch.reason").write_text(
        "MOVED_GAP: lib/gears.py | run | an empty train raises\n"
        "MOVED_GAP: lib/springs.py | recoil | a slack spring is refused\nVERDICT: PASS\n")
    (tmp_path / ".tdd" / "issue-12-branch-base").write_text(BASE + "\n")
    (wt / ".tdd" / "issue-12.md").write_text("- [x] a gear turns ⟦criterion 1⟧\n")
    others = json.dumps([{"number": 40, "title": "Replace the untested gear code", "labels": [{"name": "legacy"}],
                          "body": "Replace `overrun` in `lib/gears.py` by a component built with TDD.\n"
                                  "Replace `recoil` in `zlib/springs.py` by a component built with TDD.\n"}])
    bodies = []
    monkeypatch.setattr(github, "run_gh", lambda *a, **kw: pytest.fail("gh %s" % (a,)))
    monkeypatch.setattr(github, "gh_issue_list", lambda *a, **kw: others)
    monkeypatch.setattr(github, "gh_label_ensure", lambda *a: None)
    monkeypatch.setattr(github, "gh_issue_add_label", lambda *a: None)
    monkeypatch.setattr(github, "gh_issue_create", lambda title, body, *given: bodies.append(body) or "/issues/99")
    monkeypatch.setattr(github_queue, "open_titled", lambda *a: [])
    monkeypatch.setattr(github_queue, "queue_issue", lambda *a: pytest.fail("queued %s" % (a,)))
    monkeypatch.setattr(fused, "launch", lambda *a, **kw: None)
    monkeypatch.setattr(fused, "call", lambda *a, **kw: (0, "", ""))
    monkeypatch.setattr(fused, "run_script", lambda *a, **kw: (0, "", ""))
    run_cli(verify_branch, ["12"], cwd=str(tmp_path))
    listed = [[part in body for part in ("lib/gears.py | run", "lib/springs.py | recoil")] for body in bodies]
    assert listed == [[True, True]]


def test_6569_a_gap_whose_file_or_symbol_another_open_legacy_issue_holds_only_followed_by_a_slash_and_more_name_stays_in_the_filed_issues_body(
        monkeypatch, run_cli, tmp_path):
    fused = importlib.import_module("veri.fused")
    github = importlib.import_module("github")
    github_queue = importlib.import_module("github_queue")
    verify_branch = importlib.import_module("veri.verify_branch")
    wt = tmp_path / ".tdd" / "wt" / "12"
    (wt / ".tdd").mkdir(parents=True)
    (tmp_path / ".git").mkdir()
    (wt / ".tdd" / "issue-12-preflight").write_text("worktree=%s\nfast_cmd=make unit\n" % wt)
    (wt / ".tdd" / "issue-12-spec.md").write_text("spec\n")
    (wt / ".tdd" / "verify-branch.reason").write_text(
        "MOVED_GAP: lib/gears.py | run | an empty train raises\n"
        "MOVED_GAP: lib/springs.py | recoil | a slack spring is refused\nVERDICT: PASS\n")
    (tmp_path / ".tdd" / "issue-12-branch-base").write_text(BASE + "\n")
    (wt / ".tdd" / "issue-12.md").write_text("- [x] a gear turns ⟦criterion 1⟧\n")
    others = json.dumps([{"number": 40, "title": "Replace the untested gear code", "labels": [{"name": "legacy"}],
                          "body": "Replace `run/all` in `lib/gears.py` by a component built with TDD.\n"
                                  "Replace `recoil` in `lib/springs.py/old` by a component built with TDD.\n"}])
    bodies = []
    monkeypatch.setattr(github, "run_gh", lambda *a, **kw: pytest.fail("gh %s" % (a,)))
    monkeypatch.setattr(github, "gh_issue_list", lambda *a, **kw: others)
    monkeypatch.setattr(github, "gh_label_ensure", lambda *a: None)
    monkeypatch.setattr(github, "gh_issue_add_label", lambda *a: None)
    monkeypatch.setattr(github, "gh_issue_create", lambda title, body, *given: bodies.append(body) or "/issues/99")
    monkeypatch.setattr(github_queue, "open_titled", lambda *a: [])
    monkeypatch.setattr(github_queue, "queue_issue", lambda *a: pytest.fail("queued %s" % (a,)))
    monkeypatch.setattr(fused, "launch", lambda *a, **kw: None)
    monkeypatch.setattr(fused, "call", lambda *a, **kw: (0, "", ""))
    monkeypatch.setattr(fused, "run_script", lambda *a, **kw: (0, "", ""))
    run_cli(verify_branch, ["12"], cwd=str(tmp_path))
    listed = [[part in body for part in ("lib/gears.py | run", "lib/springs.py | recoil")] for body in bodies]
    assert listed == [[True, True]]


def test_6569_a_gap_whose_file_or_symbol_another_open_legacy_issue_holds_only_followed_by_a_dot_and_more_name_stays_in_the_filed_issues_body(
        monkeypatch, run_cli, tmp_path):
    fused = importlib.import_module("veri.fused")
    github = importlib.import_module("github")
    github_queue = importlib.import_module("github_queue")
    verify_branch = importlib.import_module("veri.verify_branch")
    wt = tmp_path / ".tdd" / "wt" / "12"
    (wt / ".tdd").mkdir(parents=True)
    (tmp_path / ".git").mkdir()
    (wt / ".tdd" / "issue-12-preflight").write_text("worktree=%s\nfast_cmd=make unit\n" % wt)
    (wt / ".tdd" / "issue-12-spec.md").write_text("spec\n")
    (wt / ".tdd" / "verify-branch.reason").write_text(
        "MOVED_GAP: lib/gears.py | run | an empty train raises\n"
        "MOVED_GAP: lib/springs.py | recoil | a slack spring is refused\nVERDICT: PASS\n")
    (tmp_path / ".tdd" / "issue-12-branch-base").write_text(BASE + "\n")
    (wt / ".tdd" / "issue-12.md").write_text("- [x] a gear turns ⟦criterion 1⟧\n")
    others = json.dumps([{"number": 40, "title": "Replace the untested gear code", "labels": [{"name": "legacy"}],
                          "body": "Replace `run.all` in `lib/gears.py` by a component built with TDD.\n"
                                  "Replace `recoil` in `lib/springs.py.orig` by a component built with TDD.\n"}])
    bodies = []
    monkeypatch.setattr(github, "run_gh", lambda *a, **kw: pytest.fail("gh %s" % (a,)))
    monkeypatch.setattr(github, "gh_issue_list", lambda *a, **kw: others)
    monkeypatch.setattr(github, "gh_label_ensure", lambda *a: None)
    monkeypatch.setattr(github, "gh_issue_add_label", lambda *a: None)
    monkeypatch.setattr(github, "gh_issue_create", lambda title, body, *given: bodies.append(body) or "/issues/99")
    monkeypatch.setattr(github_queue, "open_titled", lambda *a: [])
    monkeypatch.setattr(github_queue, "queue_issue", lambda *a: pytest.fail("queued %s" % (a,)))
    monkeypatch.setattr(fused, "launch", lambda *a, **kw: None)
    monkeypatch.setattr(fused, "call", lambda *a, **kw: (0, "", ""))
    monkeypatch.setattr(fused, "run_script", lambda *a, **kw: (0, "", ""))
    run_cli(verify_branch, ["12"], cwd=str(tmp_path))
    listed = [[part in body for part in ("lib/gears.py | run", "lib/springs.py | recoil")] for body in bodies]
    assert listed == [[True, True]]


def test_6569_a_gap_whose_file_or_symbol_another_open_legacy_issue_holds_followed_by_a_dot_or_a_hyphen_and_no_further_name_is_left_out_of_the_filed_issues_body(
        monkeypatch, run_cli, tmp_path):
    fused = importlib.import_module("veri.fused")
    github = importlib.import_module("github")
    github_queue = importlib.import_module("github_queue")
    verify_branch = importlib.import_module("veri.verify_branch")
    wt = tmp_path / ".tdd" / "wt" / "12"
    (wt / ".tdd").mkdir(parents=True)
    (tmp_path / ".git").mkdir()
    (wt / ".tdd" / "issue-12-preflight").write_text("worktree=%s\nfast_cmd=make unit\n" % wt)
    (wt / ".tdd" / "issue-12-spec.md").write_text("spec\n")
    (wt / ".tdd" / "verify-branch.reason").write_text(
        "MOVED_GAP: lib/gears.py | run | an empty train raises\n"
        "MOVED_GAP: lib/springs.py | recoil | a slack spring is refused\n"
        "MOVED_GAP: lib/cams.py | lift | a flat cam is refused\nVERDICT: PASS\n")
    (tmp_path / ".tdd" / "issue-12-branch-base").write_text(BASE + "\n")
    (wt / ".tdd" / "issue-12.md").write_text("- [x] a gear turns ⟦criterion 1⟧\n")
    others = json.dumps([{"number": 40, "title": "Replace the untested gear code", "labels": [{"name": "legacy"}],
                          "body": "The gear train needs run- and wind-up work, all of it in lib/gears.py.\n"
                                  "The spring code is in lib/springs.py- the function to replace is recoil.\n"}])
    bodies = []
    monkeypatch.setattr(github, "run_gh", lambda *a, **kw: pytest.fail("gh %s" % (a,)))
    monkeypatch.setattr(github, "gh_issue_list", lambda *a, **kw: others)
    monkeypatch.setattr(github, "gh_label_ensure", lambda *a: None)
    monkeypatch.setattr(github, "gh_issue_add_label", lambda *a: None)
    monkeypatch.setattr(github, "gh_issue_create", lambda title, body, *given: bodies.append(body) or "/issues/99")
    monkeypatch.setattr(github_queue, "open_titled", lambda *a: [])
    monkeypatch.setattr(github_queue, "queue_issue", lambda *a: pytest.fail("queued %s" % (a,)))
    monkeypatch.setattr(fused, "launch", lambda *a, **kw: None)
    monkeypatch.setattr(fused, "call", lambda *a, **kw: (0, "", ""))
    monkeypatch.setattr(fused, "run_script", lambda *a, **kw: (0, "", ""))
    run_cli(verify_branch, ["12"], cwd=str(tmp_path))
    listed = [[part in body for part in ("lib/gears.py | run", "lib/springs.py | recoil", "lib/cams.py | lift")]
              for body in bodies]
    assert listed == [[False, False, True]]


def test_6569_a_dot_in_a_gaps_file_matches_only_a_dot_in_another_open_legacy_issues_body_so_the_gap_stays_in_the_filed_issue(
        monkeypatch, run_cli, tmp_path):
    fused = importlib.import_module("veri.fused")
    github = importlib.import_module("github")
    github_queue = importlib.import_module("github_queue")
    verify_branch = importlib.import_module("veri.verify_branch")
    wt = tmp_path / ".tdd" / "wt" / "12"
    (wt / ".tdd").mkdir(parents=True)
    (tmp_path / ".git").mkdir()
    (wt / ".tdd" / "issue-12-preflight").write_text("worktree=%s\nfast_cmd=make unit\n" % wt)
    (wt / ".tdd" / "issue-12-spec.md").write_text("spec\n")
    (wt / ".tdd" / "verify-branch.reason").write_text(
        "MOVED_GAP: lib/gears.py | mesh | an empty train raises\nVERDICT: PASS\n")
    (tmp_path / ".tdd" / "issue-12-branch-base").write_text(BASE + "\n")
    (wt / ".tdd" / "issue-12.md").write_text("- [x] a gear turns ⟦criterion 1⟧\n")
    others = json.dumps([{"number": 40, "title": "Replace the untested gear code", "labels": [{"name": "legacy"}],
                          "body": "Replace `mesh` in `lib/gears_py` by a component built with TDD.\n"}])
    bodies = []
    monkeypatch.setattr(github, "run_gh", lambda *a, **kw: pytest.fail("gh %s" % (a,)))
    monkeypatch.setattr(github, "gh_issue_list", lambda *a, **kw: others)
    monkeypatch.setattr(github, "gh_label_ensure", lambda *a: None)
    monkeypatch.setattr(github, "gh_issue_add_label", lambda *a: None)
    monkeypatch.setattr(github, "gh_issue_create", lambda title, body, *given: bodies.append(body) or "/issues/99")
    monkeypatch.setattr(github_queue, "open_titled", lambda *a: [])
    monkeypatch.setattr(github_queue, "queue_issue", lambda *a: pytest.fail("queued %s" % (a,)))
    monkeypatch.setattr(fused, "launch", lambda *a, **kw: None)
    monkeypatch.setattr(fused, "call", lambda *a, **kw: (0, "", ""))
    monkeypatch.setattr(fused, "run_script", lambda *a, **kw: (0, "", ""))
    run_cli(verify_branch, ["12"], cwd=str(tmp_path))
    assert ["lib/gears.py | mesh" in body for body in bodies] == [True]


def test_6569_a_moved_gap_line_without_its_three_parts_is_listed_whole_in_the_filed_issue_though_another_open_legacy_issue_names_its_parts(
        monkeypatch, run_cli, tmp_path):
    fused = importlib.import_module("veri.fused")
    github = importlib.import_module("github")
    github_queue = importlib.import_module("github_queue")
    verify_branch = importlib.import_module("veri.verify_branch")
    wt = tmp_path / ".tdd" / "wt" / "12"
    (wt / ".tdd").mkdir(parents=True)
    (tmp_path / ".git").mkdir()
    (wt / ".tdd" / "issue-12-preflight").write_text("worktree=%s\nfast_cmd=make unit\n" % wt)
    (wt / ".tdd" / "issue-12-spec.md").write_text("spec\n")
    (wt / ".tdd" / "verify-branch.reason").write_text("MOVED_GAP: lib/gears.py | mesh\nVERDICT: PASS\n")
    (tmp_path / ".tdd" / "issue-12-branch-base").write_text(BASE + "\n")
    (wt / ".tdd" / "issue-12.md").write_text("- [x] a gear turns ⟦criterion 1⟧\n")
    others = json.dumps([{"number": 40, "title": "Replace the untested gear code", "labels": [{"name": "legacy"}],
                          "body": "Replace `mesh` in `lib/gears.py` by a component built with TDD.\n"}])
    bodies = []
    monkeypatch.setattr(github, "run_gh", lambda *a, **kw: pytest.fail("gh %s" % (a,)))
    monkeypatch.setattr(github, "gh_issue_list", lambda *a, **kw: others)
    monkeypatch.setattr(github, "gh_label_ensure", lambda *a: None)
    monkeypatch.setattr(github, "gh_issue_add_label", lambda *a: None)
    monkeypatch.setattr(github, "gh_issue_create", lambda title, body, *given: bodies.append(body) or "/issues/99")
    monkeypatch.setattr(github_queue, "open_titled", lambda *a: [])
    monkeypatch.setattr(github_queue, "queue_issue", lambda *a: pytest.fail("queued %s" % (a,)))
    monkeypatch.setattr(fused, "launch", lambda *a, **kw: None)
    monkeypatch.setattr(fused, "call", lambda *a, **kw: (0, "", ""))
    monkeypatch.setattr(fused, "run_script", lambda *a, **kw: (0, "", ""))
    run_cli(verify_branch, ["12"], cwd=str(tmp_path))
    assert ["MOVED_GAP: lib/gears.py | mesh" in body.split("\n") for body in bodies] == [True]


def test_6569_when_other_open_legacy_issues_name_every_gap_no_issue_is_filed_and_the_stage_exits_0(
        monkeypatch, run_cli, tmp_path):
    fused = importlib.import_module("veri.fused")
    github = importlib.import_module("github")
    github_queue = importlib.import_module("github_queue")
    verify_branch = importlib.import_module("veri.verify_branch")
    wt = tmp_path / ".tdd" / "wt" / "12"
    (wt / ".tdd").mkdir(parents=True)
    (tmp_path / ".git").mkdir()
    (wt / ".tdd" / "issue-12-preflight").write_text("worktree=%s\nfast_cmd=make unit\n" % wt)
    (wt / ".tdd" / "issue-12-spec.md").write_text("spec\n")
    (wt / ".tdd" / "verify-branch.reason").write_text(
        "MOVED_GAP: lib/gears.py | mesh | an empty train raises\n"
        "MOVED_GAP: lib/springs.py | recoil | a slack spring is refused\nVERDICT: PASS\n")
    (tmp_path / ".tdd" / "issue-12-branch-base").write_text(BASE + "\n")
    (wt / ".tdd" / "issue-12.md").write_text("- [x] a gear turns ⟦criterion 1⟧\n")
    others = json.dumps([{"number": 40, "title": "Replace the untested gear code", "labels": [{"name": "legacy"}],
                          "body": "Replace `mesh` in `lib/gears.py` by a component built with TDD.\n"},
                         {"number": 41, "title": "Replace the untested spring code", "labels": [{"name": "legacy"}],
                          "body": "Replace `recoil` in `lib/springs.py` by a component built with TDD.\n"}])
    filed = []
    monkeypatch.setattr(github, "run_gh", lambda *a, **kw: pytest.fail("gh %s" % (a,)))
    monkeypatch.setattr(github, "gh_issue_list", lambda *a, **kw: others)
    monkeypatch.setattr(github, "gh_label_ensure", lambda *a: None)
    monkeypatch.setattr(github, "gh_issue_add_label", lambda *a: None)
    monkeypatch.setattr(github, "gh_issue_create", lambda title, body, *given: filed.append(title) or "/issues/99")
    monkeypatch.setattr(github_queue, "open_titled", lambda *a: [])
    monkeypatch.setattr(github_queue, "queue_issue", lambda *a: pytest.fail("queued %s" % (a,)))
    monkeypatch.setattr(fused, "launch", lambda *a, **kw: None)
    monkeypatch.setattr(fused, "call", lambda *a, **kw: (0, "", ""))
    monkeypatch.setattr(fused, "run_script", lambda *a, **kw: (0, "", ""))
    code = run_cli(verify_branch, ["12"], cwd=str(tmp_path))[0]
    lines = (wt / ".tdd" / "issue-12-moved-gaps.md").read_text().splitlines()
    named = [[re.findall(r"\d+", line) for line in lines if behaviour in line]
             for behaviour in ("an empty train raises", "a slack spring is refused")]
    assert (code, filed, named) == (0, [], [[["40"]], [["41"]]])


def test_6569_an_open_legacy_issue_with_a_null_body_names_no_gap_and_the_pass_files_the_issue_with_its_gaps(
        monkeypatch, run_cli, tmp_path):
    fused = importlib.import_module("veri.fused")
    github = importlib.import_module("github")
    github_queue = importlib.import_module("github_queue")
    verify_branch = importlib.import_module("veri.verify_branch")
    wt = tmp_path / ".tdd" / "wt" / "12"
    (wt / ".tdd").mkdir(parents=True)
    (tmp_path / ".git").mkdir()
    (wt / ".tdd" / "issue-12-preflight").write_text("worktree=%s\nfast_cmd=make unit\n" % wt)
    (wt / ".tdd" / "issue-12-spec.md").write_text("spec\n")
    (wt / ".tdd" / "verify-branch.reason").write_text(
        "MOVED_GAP: lib/gears.py | mesh | an empty train raises\nVERDICT: PASS\n")
    (tmp_path / ".tdd" / "issue-12-branch-base").write_text(BASE + "\n")
    (wt / ".tdd" / "issue-12.md").write_text("- [x] a gear turns ⟦criterion 1⟧\n")
    others = json.dumps([{"number": 40, "title": "Replace the untested gear code", "labels": [{"name": "legacy"}],
                          "body": None}])
    bodies = []
    monkeypatch.setattr(github, "run_gh", lambda *a, **kw: pytest.fail("gh %s" % (a,)))
    monkeypatch.setattr(github, "gh_issue_list", lambda *a, **kw: others)
    monkeypatch.setattr(github, "gh_label_ensure", lambda *a: None)
    monkeypatch.setattr(github, "gh_issue_add_label", lambda *a: None)
    monkeypatch.setattr(github, "gh_issue_create", lambda title, body, *given: bodies.append(body) or "/issues/99")
    monkeypatch.setattr(github_queue, "open_titled", lambda *a: [])
    monkeypatch.setattr(github_queue, "queue_issue", lambda *a: pytest.fail("queued %s" % (a,)))
    monkeypatch.setattr(fused, "launch", lambda *a, **kw: None)
    monkeypatch.setattr(fused, "call", lambda *a, **kw: (0, "", ""))
    monkeypatch.setattr(fused, "run_script", lambda *a, **kw: (0, "", ""))
    code = run_cli(verify_branch, ["12"], cwd=str(tmp_path))[0]
    listed = ["MOVED_GAP: lib/gears.py | mesh | an empty train raises" in body.split("\n") for body in bodies]
    assert (code, listed) == (0, [True])


def test_6569_the_moved_gaps_file_records_beside_each_gap_the_filed_issues_number_or_that_of_the_legacy_issue_holding_it(
        monkeypatch, run_cli, tmp_path):
    fused = importlib.import_module("veri.fused")
    github = importlib.import_module("github")
    github_queue = importlib.import_module("github_queue")
    verify_branch = importlib.import_module("veri.verify_branch")
    wt = tmp_path / ".tdd" / "wt" / "12"
    (wt / ".tdd").mkdir(parents=True)
    (tmp_path / ".git").mkdir()
    (wt / ".tdd" / "issue-12-preflight").write_text("worktree=%s\nfast_cmd=make unit\n" % wt)
    (wt / ".tdd" / "issue-12-spec.md").write_text("spec\n")
    (wt / ".tdd" / "verify-branch.reason").write_text(
        "MOVED_GAP: lib/gears.py | mesh | an empty train raises\n"
        "MOVED_GAP: lib/springs.py | recoil | a slack spring is refused\nVERDICT: PASS\n")
    (tmp_path / ".tdd" / "issue-12-branch-base").write_text(BASE + "\n")
    (wt / ".tdd" / "issue-12.md").write_text("- [x] a gear turns ⟦criterion 1⟧\n")
    others = json.dumps([{"number": 40, "title": "Replace the untested gear code", "labels": [{"name": "legacy"}],
                          "body": "Replace `mesh` in `lib/gears.py` by a component built with TDD.\n"}])
    monkeypatch.setattr(github, "run_gh", lambda *a, **kw: pytest.fail("gh %s" % (a,)))
    monkeypatch.setattr(github, "gh_issue_list", lambda *a, **kw: others)
    monkeypatch.setattr(github, "gh_label_ensure", lambda *a: None)
    monkeypatch.setattr(github, "gh_issue_add_label", lambda *a: None)
    monkeypatch.setattr(github, "gh_issue_create", lambda *a: "https://github.com/o/r/issues/99\n")
    monkeypatch.setattr(github_queue, "open_titled", lambda *a: [])
    monkeypatch.setattr(github_queue, "queue_issue", lambda *a: pytest.fail("queued %s" % (a,)))
    monkeypatch.setattr(fused, "launch", lambda *a, **kw: None)
    monkeypatch.setattr(fused, "call", lambda *a, **kw: (0, "", ""))
    monkeypatch.setattr(fused, "run_script", lambda *a, **kw: (0, "", ""))
    code = run_cli(verify_branch, ["12"], cwd=str(tmp_path))[0]
    lines = (wt / ".tdd" / "issue-12-moved-gaps.md").read_text().splitlines()
    named = [[re.findall(r"\d+", line) for line in lines if behaviour in line]
             for behaviour in ("an empty train raises", "a slack spring is refused")]
    assert (code, named) == (0, [[["40"]], [["99"]]])


def test_6569_a_second_pass_on_a_new_tip_replaces_the_body_of_the_runs_open_moved_gaps_issue_and_files_no_other(
        monkeypatch, run_cli, tmp_path):
    fused = importlib.import_module("veri.fused")
    github = importlib.import_module("github")
    verify_branch = importlib.import_module("veri.verify_branch")
    wt = tmp_path / ".tdd" / "wt" / "12"
    (wt / ".tdd").mkdir(parents=True)
    (tmp_path / ".git").mkdir()
    (wt / ".tdd" / "issue-12-preflight").write_text("worktree=%s\nfast_cmd=make unit\n" % wt)
    (wt / ".tdd" / "issue-12-spec.md").write_text("spec\n")
    (wt / ".tdd" / "issue-12-branch-verified").write_text(BASE + "\n")
    (wt / ".tdd" / "verify-branch.reason").write_text(
        "MOVED_GAP: lib/gears.py | mesh | an empty train raises\n"
        "MOVED_GAP: lib/springs.py | recoil | a slack spring is refused\nVERDICT: PASS\n")
    (tmp_path / ".tdd" / "issue-12-branch-base").write_text(BASE + "\n")
    (wt / ".tdd" / "issue-12.md").write_text("- [x] a gear turns ⟦criterion 1⟧\n")
    own = json.dumps([{"number": 40, "title": "Replace the untested code #12 moved", "url": "/issues/40",
                       "labels": [{"name": "legacy"}],
                       "body": "## Untested code\n\nMOVED_GAP: lib/gears.py | mesh | an empty train raises\n"
                               "MOVED_GAP: lib/brakes.py | clamp | a worn pad is reported\n"}])
    created, replaced = [], []

    def edit(number, body_file):
        with open(body_file) as handle:
            body = handle.read()
        replaced.append((str(number), [part in body for part in (
            "lib/gears.py | mesh", "lib/springs.py | recoil", "lib/brakes.py | clamp")]))

    monkeypatch.setattr(github, "run_gh", lambda *a, **kw: pytest.fail("gh %s" % (a,)))
    monkeypatch.setattr(github, "gh_issue_list", lambda *a, **kw: own)
    monkeypatch.setattr(github, "gh_label_ensure", lambda *a: None)
    monkeypatch.setattr(github, "gh_issue_add_label", lambda *a: None)
    monkeypatch.setattr(github, "gh_issue_create", lambda title, *a: created.append(title) or "/issues/99")
    monkeypatch.setattr(github, "gh_issue_edit", edit)
    monkeypatch.setattr(fused, "launch", lambda *a, **kw: None)
    monkeypatch.setattr(fused, "call", lambda *a, **kw: (0, "", ""))
    monkeypatch.setattr(fused, "run_script", lambda *a, **kw: (0, "f" * 40 + "\n", "")
                        if a[:2] == ("git", "rev-parse") else (0, "", ""))
    code = run_cli(verify_branch, ["12"], cwd=str(tmp_path))[0]
    assert (code, created, replaced) == (0, [], [("40", [True, True, False])])


@pytest.mark.parametrize("reason", [
    "VERDICT: PASS\n",
    "MOVED_GAP: lib/gears.py | mesh | an empty train raises\nVERDICT: PASS\n",
], ids=["none-found", "all-held-by-another-issue"])
def test_6569_a_second_pass_with_no_gap_left_to_list_replaces_the_body_of_the_runs_open_issue_by_one_line(
        monkeypatch, run_cli, tmp_path, reason):
    fused = importlib.import_module("veri.fused")
    github = importlib.import_module("github")
    verify_branch = importlib.import_module("veri.verify_branch")
    wt = tmp_path / ".tdd" / "wt" / "12"
    (wt / ".tdd").mkdir(parents=True)
    (tmp_path / ".git").mkdir()
    (wt / ".tdd" / "issue-12-preflight").write_text("worktree=%s\nfast_cmd=make unit\n" % wt)
    (wt / ".tdd" / "issue-12-spec.md").write_text("spec\n")
    (wt / ".tdd" / "issue-12-branch-verified").write_text(BASE + "\n")
    (wt / ".tdd" / "issue-12-moved-gaps.md").write_text(
        "MOVED_GAP: lib/gears.py | mesh | an empty train raises | #40\n")
    (wt / ".tdd" / "verify-branch.reason").write_text(reason)
    (tmp_path / ".tdd" / "issue-12-branch-base").write_text(BASE + "\n")
    (wt / ".tdd" / "issue-12.md").write_text("- [x] a gear turns ⟦criterion 1⟧\n")
    listed = json.dumps([
        {"number": 40, "title": "Replace the untested code #12 moved", "url": "/issues/40",
         "labels": [{"name": "legacy"}],
         "body": "## Untested code\n\nMOVED_GAP: lib/gears.py | mesh | an empty train raises\n"},
        {"number": 41, "title": "Replace the untested gear code", "url": "/issues/41",
         "labels": [{"name": "legacy"}],
         "body": "Replace `mesh` in `lib/gears.py` by a component built with TDD.\n"}])
    created, replaced = [], []

    def edit(number, body_file):
        with open(body_file) as handle:
            body = handle.read()
        replaced.append((str(number), len([line for line in body.split("\n") if line.strip()]),
                         "an empty train raises" in body))

    monkeypatch.setattr(github, "run_gh", lambda *a, **kw: pytest.fail("gh %s" % (a,)))
    monkeypatch.setattr(github, "gh_issue_list", lambda *a, **kw: listed)
    monkeypatch.setattr(github, "gh_label_ensure", lambda *a: None)
    monkeypatch.setattr(github, "gh_issue_add_label", lambda *a: None)
    monkeypatch.setattr(github, "gh_issue_create", lambda title, *a: created.append(title) or "/issues/99")
    monkeypatch.setattr(github, "gh_issue_edit", edit)
    monkeypatch.setattr(fused, "launch", lambda *a, **kw: None)
    monkeypatch.setattr(fused, "call", lambda *a, **kw: (0, "", ""))
    monkeypatch.setattr(fused, "run_script", lambda *a, **kw: (0, "f" * 40 + "\n", "")
                        if a[:2] == ("git", "rev-parse") else (0, "", ""))
    code = run_cli(verify_branch, ["12"], cwd=str(tmp_path))[0]
    assert (code, created, replaced) == (0, [], [("40", 1, False)])


def test_6569_a_second_pass_with_no_moved_gap_line_removes_the_moved_gaps_file_an_earlier_pass_wrote(
        monkeypatch, run_cli, tmp_path):
    fused = importlib.import_module("veri.fused")
    github = importlib.import_module("github")
    verify_branch = importlib.import_module("veri.verify_branch")
    wt = tmp_path / ".tdd" / "wt" / "12"
    (wt / ".tdd").mkdir(parents=True)
    (tmp_path / ".git").mkdir()
    (wt / ".tdd" / "issue-12-preflight").write_text("worktree=%s\nfast_cmd=make unit\n" % wt)
    (wt / ".tdd" / "issue-12-spec.md").write_text("spec\n")
    (wt / ".tdd" / "issue-12-branch-verified").write_text(BASE + "\n")
    gaps = wt / ".tdd" / "issue-12-moved-gaps.md"
    gaps.write_text("MOVED_GAP: lib/gears.py | mesh | an empty train raises | #40\n")
    (wt / ".tdd" / "verify-branch.reason").write_text("every criterion is pinned\nVERDICT: PASS\n")
    (tmp_path / ".tdd" / "issue-12-branch-base").write_text(BASE + "\n")
    (wt / ".tdd" / "issue-12.md").write_text("- [x] a gear turns ⟦criterion 1⟧\n")
    listed = json.dumps([
        {"number": 40, "title": "Replace the untested code #12 moved", "url": "/issues/40",
         "labels": [{"name": "legacy"}],
         "body": "## Untested code\n\nMOVED_GAP: lib/gears.py | mesh | an empty train raises\n"}])
    monkeypatch.setattr(github, "run_gh", lambda *a, **kw: pytest.fail("gh %s" % (a,)))
    monkeypatch.setattr(github, "gh_issue_list", lambda *a, **kw: listed)
    monkeypatch.setattr(github, "gh_label_ensure", lambda *a: None)
    monkeypatch.setattr(github, "gh_issue_add_label", lambda *a: None)
    monkeypatch.setattr(github, "gh_issue_create", lambda *a: "/issues/99")
    monkeypatch.setattr(github, "gh_issue_edit", lambda *a: None)
    monkeypatch.setattr(fused, "launch", lambda *a, **kw: None)
    monkeypatch.setattr(fused, "call", lambda *a, **kw: (0, "", ""))
    monkeypatch.setattr(fused, "run_script", lambda *a, **kw: (0, "f" * 40 + "\n", "")
                        if a[:2] == ("git", "rev-parse") else (0, "", ""))
    code = run_cli(verify_branch, ["12"], cwd=str(tmp_path))[0]
    assert (code, gaps.exists()) == (0, False)


def test_6569_called_again_on_the_same_tip_after_github_gave_no_answer_the_stage_files_the_issue_without_the_reviewer(
        monkeypatch, run_cli, tmp_path):
    fused = importlib.import_module("veri.fused")
    github = importlib.import_module("github")
    github_queue = importlib.import_module("github_queue")
    verify_branch = importlib.import_module("veri.verify_branch")
    wt = tmp_path / ".tdd" / "wt" / "12"
    (wt / ".tdd").mkdir(parents=True)
    (tmp_path / ".git").mkdir()
    (wt / ".tdd" / "issue-12-preflight").write_text("worktree=%s\nfast_cmd=make unit\n" % wt)
    (wt / ".tdd" / "issue-12-spec.md").write_text("spec\n")
    (wt / ".tdd" / "verify-branch.reason").write_text(
        "MOVED_GAP: lib/gears.py | mesh | an empty train raises\nVERDICT: PASS\n")
    (tmp_path / ".tdd" / "issue-12-branch-base").write_text(BASE + "\n")
    (wt / ".tdd" / "issue-12.md").write_text("- [x] a gear turns ⟦criterion 1⟧\n")
    answering, filed, launched = [], [], []

    def create(title, *a):
        if not answering:
            raise github.NoAnswer("", "HTTP 502: Bad Gateway")
        filed.append(title)
        return "/issues/99"

    monkeypatch.setattr(github, "run_gh", lambda *a, **kw: pytest.fail("gh %s" % (a,)))
    monkeypatch.setattr(github, "gh_issue_list", lambda *a, **kw: "[]")
    monkeypatch.setattr(github, "gh_label_ensure", lambda *a: None)
    monkeypatch.setattr(github, "gh_issue_add_label", lambda *a: None)
    monkeypatch.setattr(github, "gh_issue_create", create)
    monkeypatch.setattr(github_queue, "open_titled", lambda *a: [])
    monkeypatch.setattr(github_queue, "queue_issue", lambda *a: pytest.fail("queued %s" % (a,)))
    monkeypatch.setattr(fused, "launch", lambda *a, **kw: launched.append(a))
    monkeypatch.setattr(fused, "call", lambda *a, **kw: (0, "", ""))
    monkeypatch.setattr(fused, "run_script", lambda *a, **kw: (0, "f" * 40 + "\n", "")
                        if a[:2] == ("git", "rev-parse") else (0, "", ""))
    first = run_cli(verify_branch, ["12"], cwd=str(tmp_path))[0]
    answering.append(True)
    again = run_cli(verify_branch, ["12"], cwd=str(tmp_path))[0]
    assert (first, again, len(launched), filed) == (2, 0, 1, ["Replace the untested code #12 moved"])


def test_6569_called_on_a_new_tip_after_github_gave_no_answer_the_stage_launches_the_reviewer_again(
        monkeypatch, run_cli, tmp_path):
    fused = importlib.import_module("veri.fused")
    github = importlib.import_module("github")
    github_queue = importlib.import_module("github_queue")
    verify_branch = importlib.import_module("veri.verify_branch")
    wt = tmp_path / ".tdd" / "wt" / "12"
    (wt / ".tdd").mkdir(parents=True)
    (tmp_path / ".git").mkdir()
    (wt / ".tdd" / "issue-12-preflight").write_text("worktree=%s\nfast_cmd=make unit\n" % wt)
    (wt / ".tdd" / "issue-12-spec.md").write_text("spec\n")
    (wt / ".tdd" / "verify-branch.reason").write_text(
        "MOVED_GAP: lib/gears.py | mesh | an empty train raises\nVERDICT: PASS\n")
    (tmp_path / ".tdd" / "issue-12-branch-base").write_text(BASE + "\n")
    (wt / ".tdd" / "issue-12.md").write_text("- [x] a gear turns ⟦criterion 1⟧\n")
    tip, launched = ["e" * 40], []

    def unanswered(*a):
        raise github.NoAnswer("", "HTTP 502: Bad Gateway")

    monkeypatch.setattr(github, "run_gh", lambda *a, **kw: pytest.fail("gh %s" % (a,)))
    monkeypatch.setattr(github, "gh_issue_list", lambda *a, **kw: "[]")
    monkeypatch.setattr(github, "gh_label_ensure", lambda *a: None)
    monkeypatch.setattr(github, "gh_issue_add_label", lambda *a: None)
    monkeypatch.setattr(github, "gh_issue_create", unanswered)
    monkeypatch.setattr(github_queue, "open_titled", lambda *a: [])
    monkeypatch.setattr(github_queue, "queue_issue", lambda *a: pytest.fail("queued %s" % (a,)))
    monkeypatch.setattr(fused, "launch", lambda *a, **kw: launched.append(tip[0]))
    monkeypatch.setattr(fused, "run_script", lambda *a, **kw: (0, tip[0] + "\n", "")
                        if a[:2] == ("git", "rev-parse") else (0, "", ""))
    run_cli(verify_branch, ["12"], cwd=str(tmp_path))
    tip[0] = "f" * 40
    run_cli(verify_branch, ["12"], cwd=str(tmp_path))
    assert launched == ["e" * 40, "f" * 40]


def test_6569_called_again_on_the_same_tip_once_the_issue_is_filed_it_launches_no_reviewer_and_writes_nothing_to_github(
        monkeypatch, run_cli, tmp_path):
    fused = importlib.import_module("veri.fused")
    github = importlib.import_module("github")
    github_queue = importlib.import_module("github_queue")
    verify_branch = importlib.import_module("veri.verify_branch")
    wt = tmp_path / ".tdd" / "wt" / "12"
    (wt / ".tdd").mkdir(parents=True)
    (tmp_path / ".git").mkdir()
    (wt / ".tdd" / "issue-12-preflight").write_text("worktree=%s\nfast_cmd=make unit\n" % wt)
    (wt / ".tdd" / "issue-12-spec.md").write_text("spec\n")
    (wt / ".tdd" / "verify-branch.reason").write_text(
        "MOVED_GAP: lib/gears.py | mesh | an empty train raises\nVERDICT: PASS\n")
    (tmp_path / ".tdd" / "issue-12-branch-base").write_text(BASE + "\n")
    (wt / ".tdd" / "issue-12.md").write_text("- [x] a gear turns ⟦criterion 1⟧\n")
    writes, launched = [], []

    def write(name, answer=None):
        return lambda *a, **kw: writes.append(name) or answer

    monkeypatch.setattr(github, "run_gh", lambda *a, **kw: pytest.fail("gh %s" % (a,)))
    monkeypatch.setattr(github, "gh_issue_list", lambda *a, **kw: "[]")
    monkeypatch.setattr(github, "gh_label_ensure", write("label-ensure"))
    monkeypatch.setattr(github, "gh_issue_add_label", write("add-label"))
    monkeypatch.setattr(github, "gh_issue_create", write("create", "/issues/99"))
    monkeypatch.setattr(github, "gh_issue_edit", write("edit"))
    monkeypatch.setattr(github_queue, "open_titled", lambda *a: [])
    monkeypatch.setattr(github_queue, "replace_body", write("replace-body"))
    monkeypatch.setattr(github_queue, "queue_issue", write("queue"))
    monkeypatch.setattr(fused, "launch", lambda *a, **kw: launched.append(a))
    monkeypatch.setattr(fused, "call", lambda *a, **kw: (0, "", ""))
    monkeypatch.setattr(fused, "run_script", lambda *a, **kw: (0, "f" * 40 + "\n", "")
                        if a[:2] == ("git", "rev-parse") else (0, "", ""))
    first = run_cli(verify_branch, ["12"], cwd=str(tmp_path))[0]
    assert (first, len(launched), writes.count("create")) == (0, 1, 1)
    writes.clear()
    launched.clear()
    again = run_cli(verify_branch, ["12"], cwd=str(tmp_path))[0]
    assert (again, launched, writes) == (0, [], [])


def test_6569_when_a_secondary_rate_limit_refuses_the_moved_gaps_issue_it_is_queued_and_the_stage_exits_0(
        monkeypatch, run_cli, tmp_path):
    fused = importlib.import_module("veri.fused")
    github = importlib.import_module("github")
    github_queue = importlib.import_module("github_queue")
    verify_branch = importlib.import_module("veri.verify_branch")
    wt = tmp_path / ".tdd" / "wt" / "12"
    (wt / ".tdd").mkdir(parents=True)
    (tmp_path / ".git").mkdir()
    (wt / ".tdd" / "issue-12-preflight").write_text("worktree=%s\nfast_cmd=make unit\n" % wt)
    (wt / ".tdd" / "issue-12-spec.md").write_text("spec\n")
    (wt / ".tdd" / "verify-branch.reason").write_text(
        "MOVED_GAP: lib/gears.py | mesh | an empty train raises\nVERDICT: PASS\n")
    (tmp_path / ".tdd" / "issue-12-branch-base").write_text(BASE + "\n")
    (wt / ".tdd" / "issue-12.md").write_text("- [x] a gear turns ⟦criterion 1⟧\n")
    monkeypatch.setenv("VERI_LABEL", "ready-for-agent")
    refused, queued = [], []

    def create(title, body, *labels):
        refused.append((title, body, sorted(labels)))
        raise github.NoAnswer("", "gh: You have exceeded a secondary rate limit (HTTP 403)")

    monkeypatch.setattr(github, "run_gh", lambda *a, **kw: pytest.fail("gh %s" % (a,)))
    monkeypatch.setattr(github, "gh_issue_list", lambda *a, **kw: "[]")
    monkeypatch.setattr(github, "gh_label_ensure", lambda *a: None)
    monkeypatch.setattr(github, "gh_issue_add_label", lambda *a: None)
    monkeypatch.setattr(github, "gh_issue_create", create)
    monkeypatch.setattr(github_queue, "open_titled", lambda *a: [])
    monkeypatch.setattr(github_queue, "queue_issue",
                        lambda top, title, body, labels: queued.append((title, body, sorted(labels))))
    monkeypatch.setattr(fused, "launch", lambda *a, **kw: None)
    monkeypatch.setattr(fused, "call", lambda *a, **kw: (0, "", ""))
    monkeypatch.setattr(fused, "run_script", lambda *a, **kw: (0, "", ""))
    code = run_cli(verify_branch, ["12"], cwd=str(tmp_path))[0]
    assert (code, queued) == (0, refused)
    assert [(title, labels) for title, _, labels in queued] == [
        ("Replace the untested code #12 moved", ["candidate", "filed-by:main", "legacy"])]


def test_6569_when_a_secondary_rate_limit_refuses_the_label_post_the_moved_gaps_issue_is_queued_and_the_stage_exits_0(
        monkeypatch, run_cli, tmp_path):
    fused = importlib.import_module("veri.fused")
    github = importlib.import_module("github")
    github_queue = importlib.import_module("github_queue")
    verify_branch = importlib.import_module("veri.verify_branch")
    wt = tmp_path / ".tdd" / "wt" / "12"
    (wt / ".tdd").mkdir(parents=True)
    (tmp_path / ".git").mkdir()
    (wt / ".tdd" / "issue-12-preflight").write_text("worktree=%s\nfast_cmd=make unit\n" % wt)
    (wt / ".tdd" / "issue-12-spec.md").write_text("spec\n")
    (wt / ".tdd" / "verify-branch.reason").write_text(
        "MOVED_GAP: lib/gears.py | mesh | an empty train raises\nVERDICT: PASS\n")
    (tmp_path / ".tdd" / "issue-12-branch-base").write_text(BASE + "\n")
    (wt / ".tdd" / "issue-12.md").write_text("- [x] a gear turns ⟦criterion 1⟧\n")
    monkeypatch.setenv("VERI_LABEL", "ready-for-agent")
    queued = []

    def gh(*args, **kwargs):
        if "repos/{owner}/{repo}/labels" not in args:
            pytest.fail("gh %s" % (args,))
        return subprocess.CompletedProcess(args, 1, "", "gh: You have exceeded a secondary rate limit (HTTP 403)\n")

    monkeypatch.setattr(github, "run_gh", gh)
    monkeypatch.setattr(github, "gh_issue_list", lambda *a, **kw: "[]")
    monkeypatch.setattr(github, "gh_issue_add_label", lambda *a: None)
    monkeypatch.setattr(github, "gh_issue_create", lambda *a: "/issues/99")
    monkeypatch.setattr(github_queue, "open_titled", lambda *a: [])
    monkeypatch.setattr(github_queue, "queue_issue",
                        lambda top, title, body, labels: queued.append((title, body, sorted(labels))))
    monkeypatch.setattr(fused, "launch", lambda *a, **kw: None)
    monkeypatch.setattr(fused, "call", lambda *a, **kw: (0, "", ""))
    monkeypatch.setattr(fused, "run_script", lambda *a, **kw: (0, "", ""))
    code = run_cli(verify_branch, ["12"], cwd=str(tmp_path))[0]
    assert (code, [(title, "lib/gears.py | mesh | an empty train raises" in body, labels)
                   for title, body, labels in queued]) == (
        0, [("Replace the untested code #12 moved", True, ["candidate", "filed-by:main", "legacy"])])


def test_6569_when_a_secondary_rate_limit_refuses_the_body_replacement_of_the_runs_open_issue_it_is_queued_and_the_stage_exits_0(
        monkeypatch, run_cli, tmp_path):
    fused = importlib.import_module("veri.fused")
    github = importlib.import_module("github")
    github_queue = importlib.import_module("github_queue")
    verify_branch = importlib.import_module("veri.verify_branch")
    wt = tmp_path / ".tdd" / "wt" / "12"
    (wt / ".tdd").mkdir(parents=True)
    (tmp_path / ".git").mkdir()
    (wt / ".tdd" / "issue-12-preflight").write_text("worktree=%s\nfast_cmd=make unit\n" % wt)
    (wt / ".tdd" / "issue-12-spec.md").write_text("spec\n")
    (wt / ".tdd" / "verify-branch.reason").write_text(
        "MOVED_GAP: lib/gears.py | mesh | an empty train raises\nVERDICT: PASS\n")
    (tmp_path / ".tdd" / "issue-12-branch-base").write_text(BASE + "\n")
    (wt / ".tdd" / "issue-12.md").write_text("- [x] a gear turns ⟦criterion 1⟧\n")
    monkeypatch.setenv("VERI_LABEL", "ready-for-agent")
    own = json.dumps([{"number": 40, "title": "Replace the untested code #12 moved", "url": "/issues/40",
                       "body": "## Untested code\n"}])
    queued = []

    def gh(*args, **kwargs):
        if "PATCH" not in args:
            pytest.fail("gh %s" % (args,))
        return subprocess.CompletedProcess(args, 1, "", "gh: You have exceeded a secondary rate limit (HTTP 403)\n")

    monkeypatch.setattr(github, "run_gh", gh)
    monkeypatch.setattr(github, "gh_issue_list", lambda *a, **kw: own)
    monkeypatch.setattr(github_queue, "queue_issue",
                        lambda top, title, body, labels: queued.append((title, body, sorted(labels))))
    monkeypatch.setattr(fused, "launch", lambda *a, **kw: None)
    monkeypatch.setattr(fused, "call", lambda *a, **kw: (0, "", ""))
    monkeypatch.setattr(fused, "run_script", lambda *a, **kw: (0, "", ""))
    code = run_cli(verify_branch, ["12"], cwd=str(tmp_path))[0]
    marker = wt / ".tdd" / "issue-12-branch-verified"
    assert (code, [(title, "lib/gears.py | mesh | an empty train raises" in body, labels)
                   for title, body, labels in queued], marker.exists()) == (
        0, [("Replace the untested code #12 moved", True, ["candidate", "filed-by:main", "legacy"])], True)


def test_6569_a_rate_limited_moved_gaps_issue_is_queued_in_the_main_tree_of_the_runs_worktree_not_of_the_current_directory(
        monkeypatch, run_cli, tmp_path):
    fused = importlib.import_module("veri.fused")
    github = importlib.import_module("github")
    github_queue = importlib.import_module("github_queue")
    verify_branch = importlib.import_module("veri.verify_branch")
    main, caller = tmp_path / "main", tmp_path / "caller"
    wt = main / ".tdd" / "wt" / "12"
    (wt / ".tdd").mkdir(parents=True)
    (main / ".git").mkdir()
    (caller / ".git").mkdir(parents=True)
    (caller / ".tdd" / "wt" / "12" / ".tdd").mkdir(parents=True)
    (caller / ".tdd" / "wt" / "12" / ".tdd" / "issue-12-preflight").write_text(
        "worktree=%s\nfast_cmd=make unit\n" % wt)
    (wt / ".tdd" / "issue-12-spec.md").write_text("spec\n")
    (wt / ".tdd" / "verify-branch.reason").write_text(
        "MOVED_GAP: lib/gears.py | mesh | an empty train raises\nVERDICT: PASS\n")
    (main / ".tdd" / "issue-12-branch-base").write_text(BASE + "\n")
    (wt / ".tdd" / "issue-12.md").write_text("- [x] a gear turns ⟦criterion 1⟧\n")
    monkeypatch.setenv("VERI_LABEL", "ready-for-agent")

    def refused(*a):
        raise github.NoAnswer("", "gh: You have exceeded a secondary rate limit (HTTP 403)")

    monkeypatch.setattr(github, "run_gh", lambda *a, **kw: pytest.fail("gh %s" % (a,)))
    monkeypatch.setattr(github, "gh_issue_list", lambda *a, **kw: "[]")
    monkeypatch.setattr(github, "gh_label_ensure", lambda *a: None)
    monkeypatch.setattr(github, "gh_issue_create", refused)
    monkeypatch.setattr(github_queue, "open_titled", lambda *a: [])
    monkeypatch.setattr(fused, "launch", lambda *a, **kw: None)
    monkeypatch.setattr(fused, "call", lambda *a, **kw: (0, "", ""))
    monkeypatch.setattr(fused, "run_script", lambda *a, **kw: (0, "", ""))
    code = run_cli(verify_branch, ["12"], cwd=str(caller))[0]
    queue = main / ".tdd" / "github-queue"
    titles = [json.loads(line)["title"] for line in queue.read_text().splitlines()] if queue.exists() else []
    assert (code, titles, (caller / ".tdd" / "github-queue").exists()) == (
        0, ["Replace the untested code #12 moved"], False)


def test_6594_a_direct_moved_gaps_write_drops_the_queued_entry_from_the_main_tree_of_the_runs_worktree_not_of_the_current_directory(
        monkeypatch, run_cli, tmp_path):
    fused = importlib.import_module("veri.fused")
    github = importlib.import_module("github")
    github_queue = importlib.import_module("github_queue")
    verify_branch = importlib.import_module("veri.verify_branch")
    main, caller = tmp_path / "main", tmp_path / "caller"
    wt = main / ".tdd" / "wt" / "12"
    (wt / ".tdd").mkdir(parents=True)
    (main / ".git").mkdir()
    (caller / ".git").mkdir(parents=True)
    (caller / ".tdd" / "wt" / "12" / ".tdd").mkdir(parents=True)
    (caller / ".tdd" / "wt" / "12" / ".tdd" / "issue-12-preflight").write_text(
        "worktree=%s\nfast_cmd=make unit\n" % wt)
    (wt / ".tdd" / "issue-12-spec.md").write_text("spec\n")
    (wt / ".tdd" / "verify-branch.reason").write_text(
        "MOVED_GAP: lib/gears.py | mesh | an empty train raises\nVERDICT: PASS\n")
    (main / ".tdd" / "issue-12-branch-base").write_text(BASE + "\n")
    (wt / ".tdd" / "issue-12.md").write_text("- [x] a gear turns ⟦criterion 1⟧\n")
    monkeypatch.setenv("VERI_LABEL", "ready-for-agent")
    monkeypatch.setattr(github, "run_gh", lambda *a, **kw: pytest.fail("gh %s" % (a,)))
    monkeypatch.setattr(github, "gh_issue_list", lambda *a, **kw: "[]")
    monkeypatch.setattr(github, "gh_label_ensure", lambda *a: None)
    monkeypatch.setattr(github, "gh_issue_create", lambda *a: "/issues/40")
    monkeypatch.setattr(github_queue, "open_titled", lambda *a: [])
    monkeypatch.setattr(fused, "launch", lambda *a, **kw: None)
    monkeypatch.setattr(fused, "call", lambda *a, **kw: (0, "", ""))
    monkeypatch.setattr(fused, "run_script", lambda *a, **kw: (0, "", ""))
    github_queue.queue_issue(str(main), "Replace the untested code #12 moved", "## queued\n", ["legacy"])

    code, _, err = run_cli(verify_branch, ["12"], cwd=str(caller))

    assert (code, (main / ".tdd" / "github-queue").exists()) == (0, False), err


def test_6569_when_the_moved_gaps_issue_is_queued_the_file_names_a_queued_issue_for_each_gap_no_other_issue_holds(
        monkeypatch, run_cli, tmp_path):
    fused = importlib.import_module("veri.fused")
    github = importlib.import_module("github")
    github_queue = importlib.import_module("github_queue")
    verify_branch = importlib.import_module("veri.verify_branch")
    wt = tmp_path / ".tdd" / "wt" / "12"
    (wt / ".tdd").mkdir(parents=True)
    (tmp_path / ".git").mkdir()
    (wt / ".tdd" / "issue-12-preflight").write_text("worktree=%s\nfast_cmd=make unit\n" % wt)
    (wt / ".tdd" / "issue-12-spec.md").write_text("spec\n")
    (wt / ".tdd" / "verify-branch.reason").write_text(
        "MOVED_GAP: lib/gears.py | mesh | an empty train raises\n"
        "MOVED_GAP: lib/springs.py | recoil | a slack spring is refused\n"
        "MOVED_GAP: lib/brakes.py | clamp | a worn pad is reported\nVERDICT: PASS\n")
    (tmp_path / ".tdd" / "issue-12-branch-base").write_text(BASE + "\n")
    (wt / ".tdd" / "issue-12.md").write_text("- [x] a gear turns ⟦criterion 1⟧\n")
    others = json.dumps([{"number": 40, "title": "Replace the untested gear code", "labels": [{"name": "legacy"}],
                          "body": "Replace `mesh` in `lib/gears.py` by a component built with TDD.\n"}])

    def refused(*a):
        raise github.NoAnswer("", "gh: You have exceeded a secondary rate limit (HTTP 403)")

    monkeypatch.setattr(github, "run_gh", lambda *a, **kw: pytest.fail("gh %s" % (a,)))
    monkeypatch.setattr(github, "gh_issue_list", lambda *a, **kw: others)
    monkeypatch.setattr(github, "gh_label_ensure", lambda *a: None)
    monkeypatch.setattr(github, "gh_issue_add_label", lambda *a: None)
    monkeypatch.setattr(github, "gh_issue_create", refused)
    monkeypatch.setattr(github_queue, "open_titled", lambda *a: [])
    monkeypatch.setattr(github_queue, "queue_issue", lambda *a: None)
    monkeypatch.setattr(fused, "launch", lambda *a, **kw: None)
    monkeypatch.setattr(fused, "call", lambda *a, **kw: (0, "", ""))
    monkeypatch.setattr(fused, "run_script", lambda *a, **kw: (0, "", ""))
    code = run_cli(verify_branch, ["12"], cwd=str(tmp_path))[0]
    lines = (wt / ".tdd" / "issue-12-moved-gaps.md").read_text().splitlines()
    named = [["#None" in line, "queued" in line.lower(), re.findall(r"#(\d+)", line)]
             for behaviour in ("an empty train raises", "a slack spring is refused", "a worn pad is reported")
             for line in lines if behaviour in line]
    assert (code, named) == (0, [[False, False, ["40"]], [False, True, []], [False, True, []]])


def test_6569_the_moved_gaps_file_names_the_filed_issue_by_the_number_that_ends_the_created_url(
        monkeypatch, run_cli, tmp_path):
    fused = importlib.import_module("veri.fused")
    github = importlib.import_module("github")
    github_queue = importlib.import_module("github_queue")
    verify_branch = importlib.import_module("veri.verify_branch")
    wt = tmp_path / ".tdd" / "wt" / "12"
    (wt / ".tdd").mkdir(parents=True)
    (tmp_path / ".git").mkdir()
    (wt / ".tdd" / "issue-12-preflight").write_text("worktree=%s\nfast_cmd=make unit\n" % wt)
    (wt / ".tdd" / "issue-12-spec.md").write_text("spec\n")
    (wt / ".tdd" / "verify-branch.reason").write_text(
        "MOVED_GAP: lib/gears.py | mesh | an empty train raises\nVERDICT: PASS\n")
    (tmp_path / ".tdd" / "issue-12-branch-base").write_text(BASE + "\n")
    (wt / ".tdd" / "issue-12.md").write_text("- [x] a gear turns ⟦criterion 1⟧\n")
    monkeypatch.setattr(github, "run_gh", lambda *a, **kw: pytest.fail("gh %s" % (a,)))
    monkeypatch.setattr(github, "gh_issue_list", lambda *a, **kw: "[]")
    monkeypatch.setattr(github, "gh_label_ensure", lambda *a: None)
    monkeypatch.setattr(github, "gh_issue_add_label", lambda *a: None)
    monkeypatch.setattr(github, "gh_issue_create",
                        lambda *a: "https://github.com/acme9/gears2/issues/57\n")
    monkeypatch.setattr(github_queue, "open_titled", lambda *a: [])
    monkeypatch.setattr(github_queue, "queue_issue", lambda *a: None)
    monkeypatch.setattr(fused, "launch", lambda *a, **kw: None)
    monkeypatch.setattr(fused, "call", lambda *a, **kw: (0, "", ""))
    monkeypatch.setattr(fused, "run_script", lambda *a, **kw: (0, "", ""))
    code = run_cli(verify_branch, ["12"], cwd=str(tmp_path))[0]
    written = (wt / ".tdd" / "issue-12-moved-gaps.md").read_text()
    assert (code, re.findall(r"#(\d+)", written)) == (0, ["57"])


def test_6569_a_reject_whose_reason_holds_bytes_that_are_not_utf8_appends_its_step_with_replacement_characters(
        monkeypatch, run_cli, tmp_path):
    fused = importlib.import_module("veri.fused")
    verify_branch = importlib.import_module("veri.verify_branch")
    wt = tmp_path / ".tdd" / "wt" / "12"
    (wt / ".tdd").mkdir(parents=True)
    (tmp_path / ".git").mkdir()
    (wt / ".tdd" / "issue-12-preflight").write_text("worktree=%s\nfast_cmd=make unit\n" % wt)
    (wt / ".tdd" / "issue-12-spec.md").write_text("spec\n")
    (wt / ".tdd" / "verify-branch.reason").write_bytes(b"UNPINNED: a spring \xff recoils\nVERDICT: REJECT\n")
    (tmp_path / ".tdd" / "issue-12-branch-base").write_text(BASE + "\n")
    (wt / ".tdd" / "issue-12.md").write_text("- [x] a gear turns ⟦criterion 1⟧\n")
    monkeypatch.delenv("VERI_BRANCH_REPAIRS", raising=False)
    monkeypatch.setattr(fused, "launch", lambda *a, **kw: None)
    monkeypatch.setattr(fused, "call", lambda name, *a, **kw: (
        (1, "", "") if name.endswith("wait-leaf.sh") else (0, "", "")))
    monkeypatch.setattr(fused, "run_script",
                        lambda name, *a, **kw: (1, "", "") if name.endswith("wait-leaf.sh") else (0, "", ""))
    code, _, _ = run_cli(verify_branch, ["12"], cwd=str(tmp_path))
    assert (code, named(open_repairs(wt), "a spring \ufffd recoils")) == (1, [True])


def test_6569_on_a_second_pass_the_moved_gaps_file_names_the_runs_open_issue_beside_each_gap_it_lists(
        monkeypatch, run_cli, tmp_path):
    fused = importlib.import_module("veri.fused")
    github = importlib.import_module("github")
    verify_branch = importlib.import_module("veri.verify_branch")
    wt = tmp_path / ".tdd" / "wt" / "12"
    (wt / ".tdd").mkdir(parents=True)
    (tmp_path / ".git").mkdir()
    (wt / ".tdd" / "issue-12-preflight").write_text("worktree=%s\nfast_cmd=make unit\n" % wt)
    (wt / ".tdd" / "issue-12-spec.md").write_text("spec\n")
    (wt / ".tdd" / "issue-12-branch-verified").write_text(BASE + "\n")
    (wt / ".tdd" / "verify-branch.reason").write_text(
        "MOVED_GAP: lib/gears.py | mesh | an empty train raises\n"
        "MOVED_GAP: lib/springs.py | recoil | a slack spring is refused\nVERDICT: PASS\n")
    (tmp_path / ".tdd" / "issue-12-branch-base").write_text(BASE + "\n")
    (wt / ".tdd" / "issue-12.md").write_text("- [x] a gear turns ⟦criterion 1⟧\n")
    own = json.dumps([{"number": 40, "title": "Replace the untested code #12 moved", "url": "/issues/40",
                       "labels": [{"name": "legacy"}],
                       "body": "## Untested code\n\nMOVED_GAP: lib/gears.py | mesh | an empty train raises\n"}])
    monkeypatch.setattr(github, "run_gh", lambda *a, **kw: pytest.fail("gh %s" % (a,)))
    monkeypatch.setattr(github, "gh_issue_list", lambda *a, **kw: own)
    monkeypatch.setattr(github, "gh_label_ensure", lambda *a: None)
    monkeypatch.setattr(github, "gh_issue_add_label", lambda *a: None)
    monkeypatch.setattr(github, "gh_issue_create", lambda *a: "/issues/99")
    monkeypatch.setattr(github, "gh_issue_edit", lambda *a: None)
    monkeypatch.setattr(fused, "launch", lambda *a, **kw: None)
    monkeypatch.setattr(fused, "call", lambda *a, **kw: (0, "", ""))
    monkeypatch.setattr(fused, "run_script", lambda *a, **kw: (0, "f" * 40 + "\n", "")
                        if a[:2] == ("git", "rev-parse") else (0, "", ""))
    code = run_cli(verify_branch, ["12"], cwd=str(tmp_path))[0]
    lines = (wt / ".tdd" / "issue-12-moved-gaps.md").read_text().splitlines()
    named = [[re.findall(r"#(\d+)", line) for line in lines if behaviour in line]
             for behaviour in ("an empty train raises", "a slack spring is refused")]
    assert (code, named) == (0, [[["40"]], [["40"]]])


def test_6569_on_a_pass_the_branch_passed_and_branch_verified_files_record_head_as_read_after_the_reviewer_ran(
        monkeypatch, run_cli, tmp_path):
    fused = importlib.import_module("veri.fused")
    verify_branch = importlib.import_module("veri.verify_branch")
    wt = tmp_path / ".tdd" / "wt" / "12"
    (wt / ".tdd").mkdir(parents=True)
    (tmp_path / ".git").mkdir()
    (wt / ".tdd" / "issue-12-preflight").write_text("worktree=%s\nfast_cmd=make unit\n" % wt)
    (wt / ".tdd" / "issue-12-spec.md").write_text("spec\n")
    (tmp_path / ".tdd" / "issue-12-branch-base").write_text(BASE + "\n")
    head = ["e" * 40]

    def reviewer_runs(*a, **kw):
        head[0] = "f" * 40

    def git(name, *args, **kw):
        return (0, head[0] + "\n", "") if name == "git" and "rev-parse" in args else (0, "", "")

    monkeypatch.setattr(fused, "launch", reviewer_runs)
    monkeypatch.setattr(fused, "call", git)
    monkeypatch.setattr(fused, "run_script", git)
    code = run_cli(verify_branch, ["12"], cwd=str(tmp_path))[0]
    written = [(wt / ".tdd" / name).read_text() for name in ("issue-12-branch-passed", "issue-12-branch-verified")]
    assert (code, written) == (0, ["f" * 40 + "\n"] * 2)


def test_6569_the_filed_issues_test_command_line_is_the_one_of_the_runs_worktree_not_of_the_current_directory(
        monkeypatch, run_cli, tmp_path):
    fused = importlib.import_module("veri.fused")
    github = importlib.import_module("github")
    github_queue = importlib.import_module("github_queue")
    verify_branch = importlib.import_module("veri.verify_branch")
    wt = tmp_path / ".tdd" / "wt" / "12"
    (wt / ".tdd").mkdir(parents=True)
    (tmp_path / ".git").mkdir()
    (tmp_path / "CLAUDE.md").write_text("veri: fast tests: `make unit`\nveri: all tests: `make elsewhere`\n")
    (wt / "CLAUDE.md").write_text("veri: fast tests: `make unit`\nveri: all tests: `make everything`\n")
    (wt / ".tdd" / "issue-12-preflight").write_text("worktree=%s\nfast_cmd=make unit\n" % wt)
    (wt / ".tdd" / "issue-12-spec.md").write_text("spec\n")
    (wt / ".tdd" / "verify-branch.reason").write_text(
        "MOVED_GAP: lib/gears.py | mesh | an empty train raises\nVERDICT: PASS\n")
    (tmp_path / ".tdd" / "issue-12-branch-base").write_text(BASE + "\n")
    (wt / ".tdd" / "issue-12.md").write_text("- [x] a gear turns ⟦criterion 1⟧\n")
    bodies = []
    monkeypatch.setattr(github, "run_gh", lambda *a, **kw: pytest.fail("gh %s" % (a,)))
    monkeypatch.setattr(github, "gh_issue_list", lambda *a, **kw: "[]")
    monkeypatch.setattr(github, "gh_label_ensure", lambda *a: None)
    monkeypatch.setattr(github, "gh_issue_add_label", lambda *a: None)
    monkeypatch.setattr(github, "gh_issue_create", lambda title, body, *given: bodies.append(body) or "/issues/99")
    monkeypatch.setattr(github_queue, "open_titled", lambda *a: [])
    monkeypatch.setattr(github_queue, "queue_issue", lambda *a: pytest.fail("queued %s" % (a,)))
    monkeypatch.setattr(fused, "launch", lambda *a, **kw: None)
    monkeypatch.setattr(fused, "call", lambda *a, **kw: (0, "", ""))
    monkeypatch.setattr(fused, "run_script", lambda *a, **kw: (0, "", ""))
    run_cli(verify_branch, ["12"], cwd=str(tmp_path))
    commands = [line for body in bodies for line in body.split("\n") if line.startswith("Test command:")]
    assert commands == ["Test command: make everything"]


@pytest.mark.parametrize("already_open", [False, True], ids=["create", "body_update"])
def test_6594_a_later_passs_direct_write_of_the_moved_gaps_issue_drops_the_rate_limit_queued_entry_so_a_replay_keeps_its_body(
        monkeypatch, run_cli, tmp_path, already_open):
    fused = importlib.import_module("veri.fused")
    github = importlib.import_module("github")
    github_queue = importlib.import_module("github_queue")
    verify_branch = importlib.import_module("veri.verify_branch")
    wt = tmp_path / ".tdd" / "wt" / "12"
    (wt / ".tdd").mkdir(parents=True)
    (tmp_path / ".git").mkdir()
    (wt / ".tdd" / "issue-12-preflight").write_text("worktree=%s\nfast_cmd=make unit\n" % wt)
    (wt / ".tdd" / "issue-12-spec.md").write_text("spec\n")
    (tmp_path / ".tdd" / "issue-12-branch-base").write_text(BASE + "\n")
    (wt / ".tdd" / "issue-12.md").write_text("- [x] a gear turns ⟦criterion 1⟧\n")
    monkeypatch.setenv("VERI_LABEL", "ready-for-agent")
    issues = [{"number": 40, "title": "Replace the untested code #12 moved", "url": "/issues/40",
               "body": "## Untested code\n"}] if already_open else []
    limited, tip = [True], ["a" * 40]

    def refuse_while_limited():
        if limited[0]:
            raise github.NoAnswer("", "gh: You have exceeded a secondary rate limit (HTTP 403)")

    def create(title, body, *labels):
        refuse_while_limited()
        issues.append({"number": 40, "title": title, "url": "/issues/40", "body": body})
        return "/issues/40"

    def edit(number, body_file):
        refuse_while_limited()
        with open(body_file) as handle:
            issues[0]["body"] = handle.read()

    monkeypatch.setattr(github, "run_gh", lambda *a, **kw: pytest.fail("gh %s" % (a,)))
    monkeypatch.setattr(github, "gh_issue_list", lambda *a, **kw: json.dumps(issues))
    monkeypatch.setattr(github, "gh_label_ensure", lambda *a: None)
    monkeypatch.setattr(github, "gh_issue_add_label", lambda *a: None)
    monkeypatch.setattr(github, "gh_issue_create", create)
    monkeypatch.setattr(github, "gh_issue_edit", edit)
    monkeypatch.setattr(fused, "launch", lambda *a, **kw: None)
    monkeypatch.setattr(fused, "run_script", lambda *a, **kw: (0, tip[0] + "\n", "")
                        if a[:2] == ("git", "rev-parse") else (0, "", ""))
    monkeypatch.setattr(fused, "call", fused.run_script)

    def review(gap):
        (wt / ".tdd" / "verify-branch.reason").write_text("MOVED_GAP: %s\nVERDICT: PASS\n" % gap)
        return run_cli(verify_branch, ["12"], cwd=str(tmp_path))[0]

    first = review("lib/gears.py | mesh | an empty train raises")
    limited[0], tip[0] = False, "b" * 40
    second = review("lib/springs.py | recoil | a slack spring is refused")
    github_queue.replay(str(tmp_path))
    assert (first, second, [("lib/gears.py" in issue["body"], "lib/springs.py" in issue["body"])
                            for issue in issues]) == (0, 0, [(False, True)])


def test_6594_a_later_pass_with_no_moved_gap_left_drops_the_rate_limit_queued_entry_so_a_replay_files_nothing(
        monkeypatch, run_cli, tmp_path):
    fused = importlib.import_module("veri.fused")
    github = importlib.import_module("github")
    github_queue = importlib.import_module("github_queue")
    verify_branch = importlib.import_module("veri.verify_branch")
    wt = tmp_path / ".tdd" / "wt" / "12"
    (wt / ".tdd").mkdir(parents=True)
    (tmp_path / ".git").mkdir()
    (wt / ".tdd" / "issue-12-preflight").write_text("worktree=%s\nfast_cmd=make unit\n" % wt)
    (wt / ".tdd" / "issue-12-spec.md").write_text("spec\n")
    (tmp_path / ".tdd" / "issue-12-branch-base").write_text(BASE + "\n")
    (wt / ".tdd" / "issue-12.md").write_text("- [x] a gear turns ⟦criterion 1⟧\n")
    monkeypatch.setenv("VERI_LABEL", "ready-for-agent")
    issues = []
    limited, tip = [True], ["a" * 40]

    def create(title, body, *labels):
        if limited[0]:
            raise github.NoAnswer("", "gh: You have exceeded a secondary rate limit (HTTP 403)")
        issues.append({"number": 40, "title": title, "url": "/issues/40", "body": body})
        return "/issues/40"

    monkeypatch.setattr(github, "run_gh", lambda *a, **kw: pytest.fail("gh %s" % (a,)))
    monkeypatch.setattr(github, "gh_issue_list", lambda *a, **kw: json.dumps(issues))
    monkeypatch.setattr(github, "gh_label_ensure", lambda *a: None)
    monkeypatch.setattr(github, "gh_issue_add_label", lambda *a: None)
    monkeypatch.setattr(github, "gh_issue_create", create)
    monkeypatch.setattr(fused, "launch", lambda *a, **kw: None)
    monkeypatch.setattr(fused, "run_script", lambda *a, **kw: (0, tip[0] + "\n", "")
                        if a[:2] == ("git", "rev-parse") else (0, "", ""))
    monkeypatch.setattr(fused, "call", fused.run_script)

    def review(reason):
        (wt / ".tdd" / "verify-branch.reason").write_text(reason + "VERDICT: PASS\n")
        return run_cli(verify_branch, ["12"], cwd=str(tmp_path))[0]

    first = review("MOVED_GAP: lib/gears.py | mesh | an empty train raises\n")
    limited[0], tip[0] = False, "b" * 40
    second = review("")
    github_queue.replay(str(tmp_path))
    assert (first, second, [issue["title"] for issue in issues]) == (0, 0, [])


@pytest.mark.parametrize("already_open", [False, True], ids=["create", "body_update"])
def test_6594_a_direct_moved_gaps_write_refused_for_another_reason_than_a_secondary_rate_limit_keeps_the_queued_entry(
        monkeypatch, run_cli, tmp_path, already_open):
    fused = importlib.import_module("veri.fused")
    github = importlib.import_module("github")
    github_queue = importlib.import_module("github_queue")
    verify_branch = importlib.import_module("veri.verify_branch")
    wt = tmp_path / ".tdd" / "wt" / "12"
    (wt / ".tdd").mkdir(parents=True)
    (tmp_path / ".git").mkdir()
    (wt / ".tdd" / "issue-12-preflight").write_text("worktree=%s\nfast_cmd=make unit\n" % wt)
    (wt / ".tdd" / "issue-12-spec.md").write_text("spec\n")
    (wt / ".tdd" / "verify-branch.reason").write_text(
        "MOVED_GAP: lib/gears.py | mesh | an empty train raises\nVERDICT: PASS\n")
    (tmp_path / ".tdd" / "issue-12-branch-base").write_text(BASE + "\n")
    (wt / ".tdd" / "issue-12.md").write_text("- [x] a gear turns ⟦criterion 1⟧\n")
    monkeypatch.setenv("VERI_LABEL", "ready-for-agent")
    title = "Replace the untested code #12 moved"
    found = [{"number": 40, "title": title, "url": "/issues/40", "body": "## Untested code\n"}] if already_open else []

    def refused(*args, **kwargs):
        raise github.NoAnswer("", "gh: Validation Failed (HTTP 422)")

    monkeypatch.setattr(github, "run_gh", lambda *a, **kw: pytest.fail("gh %s" % (a,)))
    monkeypatch.setattr(github, "gh_issue_list", lambda *a, **kw: json.dumps(found))
    monkeypatch.setattr(github, "gh_label_ensure", lambda *a: None)
    monkeypatch.setattr(github, "gh_issue_create", refused)
    monkeypatch.setattr(github, "gh_issue_edit", refused)
    monkeypatch.setattr(fused, "launch", lambda *a, **kw: None)
    monkeypatch.setattr(fused, "call", lambda *a, **kw: (0, "", ""))
    monkeypatch.setattr(fused, "run_script", lambda *a, **kw: (0, "", ""))
    github_queue.queue_issue(str(tmp_path), title, "## queued\n", ["legacy"])
    queue = tmp_path / ".tdd" / "github-queue"
    before = queue.read_text()

    code, _, err = run_cli(verify_branch, ["12"], cwd=str(tmp_path))

    assert (code, queue.read_text() if queue.exists() else None) == (2, before), err


def test_6593_a_gap_named_by_no_open_legacy_issue_but_the_runs_own_is_listed_in_the_filed_issue_not_held_by_it(
        monkeypatch, run_cli, tmp_path):
    fused = importlib.import_module("veri.fused")
    github = importlib.import_module("github")
    github_queue = importlib.import_module("github_queue")
    verify_branch = importlib.import_module("veri.verify_branch")
    wt = tmp_path / ".tdd" / "wt" / "12"
    (wt / ".tdd").mkdir(parents=True)
    (tmp_path / ".git").mkdir()
    (wt / ".tdd" / "issue-12-preflight").write_text("worktree=%s\nfast_cmd=make unit\n" % wt)
    (wt / ".tdd" / "issue-12-spec.md").write_text("spec\n")
    (wt / ".tdd" / "verify-branch.reason").write_text(
        "MOVED_GAP: lib/gears.py | mesh | an empty train raises\nVERDICT: PASS\n")
    (tmp_path / ".tdd" / "issue-12-branch-base").write_text(BASE + "\n")
    (wt / ".tdd" / "issue-12.md").write_text("- [x] a gear turns ⟦criterion 1⟧\n")
    others = json.dumps([{"number": 12, "title": "Move the gear code", "labels": [{"name": "legacy"}],
                          "body": "Replace mesh in lib/gears.py by a component built with TDD.\n"}])
    bodies = []
    monkeypatch.setattr(github, "run_gh", lambda *a, **kw: pytest.fail("gh %s" % (a,)))
    monkeypatch.setattr(github, "gh_issue_list", lambda *a, **kw: others)
    monkeypatch.setattr(github, "gh_label_ensure", lambda *a: None)
    monkeypatch.setattr(github, "gh_issue_add_label", lambda *a: None)
    monkeypatch.setattr(github, "gh_issue_create", lambda title, body, *given: bodies.append(body) or "/issues/99")
    monkeypatch.setattr(github_queue, "open_titled", lambda *a: [])
    monkeypatch.setattr(github_queue, "queue_issue", lambda *a: pytest.fail("queued %s" % (a,)))
    monkeypatch.setattr(fused, "launch", lambda *a, **kw: None)
    monkeypatch.setattr(fused, "call", lambda *a, **kw: (0, "", ""))
    monkeypatch.setattr(fused, "run_script", lambda *a, **kw: (0, "", ""))
    code, _, _ = run_cli(verify_branch, ["12"], cwd=str(tmp_path))
    gap = "MOVED_GAP: lib/gears.py | mesh | an empty train raises"
    gaps = wt / ".tdd" / "issue-12-moved-gaps.md"
    written = gaps.read_text() if gaps.exists() else ""
    assert (code, [gap in body for body in bodies], written) == (0, [True], gap + " | #99\n")


@pytest.mark.parametrize("gap, other_body", [
    ("MOVED_GAP: a.py | | module-level code", "Replace the untested code in a.py by a component built with TDD.\n"),
    ("MOVED_GAP:  | mesh | an empty train raises", "Replace mesh by a component built with TDD.\n"),
], ids=["empty symbol", "empty file"])
def test_6593_a_gap_with_an_empty_file_or_symbol_is_not_held_by_a_legacy_issue_naming_its_other_part_and_is_listed_whole(
        monkeypatch, run_cli, tmp_path, gap, other_body):
    fused = importlib.import_module("veri.fused")
    github = importlib.import_module("github")
    github_queue = importlib.import_module("github_queue")
    verify_branch = importlib.import_module("veri.verify_branch")
    wt = tmp_path / ".tdd" / "wt" / "12"
    (wt / ".tdd").mkdir(parents=True)
    (tmp_path / ".git").mkdir()
    (wt / ".tdd" / "issue-12-preflight").write_text("worktree=%s\nfast_cmd=make unit\n" % wt)
    (wt / ".tdd" / "issue-12-spec.md").write_text("spec\n")
    (wt / ".tdd" / "verify-branch.reason").write_text(gap + "\nVERDICT: PASS\n")
    (tmp_path / ".tdd" / "issue-12-branch-base").write_text(BASE + "\n")
    (wt / ".tdd" / "issue-12.md").write_text("- [x] a gear turns ⟦criterion 1⟧\n")
    others = json.dumps([{"number": 40, "title": "Replace the untested gear code", "labels": [{"name": "legacy"}],
                          "body": other_body}])
    bodies = []
    monkeypatch.setattr(github, "run_gh", lambda *a, **kw: pytest.fail("gh %s" % (a,)))
    monkeypatch.setattr(github, "gh_issue_list", lambda *a, **kw: others)
    monkeypatch.setattr(github, "gh_label_ensure", lambda *a: None)
    monkeypatch.setattr(github, "gh_issue_add_label", lambda *a: None)
    monkeypatch.setattr(github, "gh_issue_create", lambda title, body, *given: bodies.append(body) or "/issues/99")
    monkeypatch.setattr(github_queue, "open_titled", lambda *a: [])
    monkeypatch.setattr(github_queue, "queue_issue", lambda *a: pytest.fail("queued %s" % (a,)))
    monkeypatch.setattr(fused, "launch", lambda *a, **kw: None)
    monkeypatch.setattr(fused, "call", lambda *a, **kw: (0, "", ""))
    monkeypatch.setattr(fused, "run_script", lambda *a, **kw: (0, "", ""))
    code, _, _ = run_cli(verify_branch, ["12"], cwd=str(tmp_path))
    gaps = wt / ".tdd" / "issue-12-moved-gaps.md"
    written = gaps.read_text() if gaps.exists() else ""
    assert (code, [gap in body.split("\n") for body in bodies], written) == (0, [True], gap + " | #99\n")


@pytest.mark.parametrize("line", [
    "1. UNPINNED: a gear meshes", "2) UNPINNED: a gear meshes", "- UNPINNED: a gear meshes",
    "* UNPINNED: a gear meshes",
])
def test_6593_a_numbered_or_bulleted_unpinned_line_appends_the_repair_step_the_plain_line_appends(
        monkeypatch, run_cli, tmp_path, line):
    fused = importlib.import_module("veri.fused")
    verify_branch = importlib.import_module("veri.verify_branch")
    wt = tmp_path / ".tdd" / "wt" / "12"
    (wt / ".tdd").mkdir(parents=True)
    (tmp_path / ".git").mkdir()
    (wt / ".tdd" / "issue-12-preflight").write_text("worktree=%s\nfast_cmd=make unit\n" % wt)
    (wt / ".tdd" / "issue-12-spec.md").write_text("spec\n")
    (wt / ".tdd" / "verify-branch.reason").write_text(line + "\nVERDICT: REJECT\n")
    (tmp_path / ".tdd" / "issue-12-branch-base").write_text(BASE + "\n")
    (wt / ".tdd" / "issue-12.md").write_text("- [x] a gear turns ⟦criterion 1⟧\n")
    monkeypatch.delenv("VERI_BRANCH_REPAIRS", raising=False)
    monkeypatch.setattr(fused, "launch", lambda *a, **kw: None)
    monkeypatch.setattr(fused, "run_script",
                        lambda name, *a, **kw: (1, "", "") if name.endswith("wait-leaf.sh") else (0, "", ""))
    run_cli(verify_branch, ["12"], cwd=str(tmp_path))
    assert named(open_repairs(wt), "UNPINNED: a gear meshes", line) == [True, False]


@pytest.mark.parametrize("line", [
    "1. MOVED_GAP: lib/gears.py | mesh | an empty train raises",
    "2) MOVED_GAP: lib/gears.py | mesh | an empty train raises",
    "- MOVED_GAP: lib/gears.py | mesh | an empty train raises",
    "* MOVED_GAP: lib/gears.py | mesh | an empty train raises",
])
def test_6593_a_numbered_or_bulleted_moved_gap_line_shows_with_one_bullet_in_the_pull_request_bodys_moved_section(
        monkeypatch, run_cli, tmp_path, line):
    fused = importlib.import_module("veri.fused")
    github = importlib.import_module("github")
    github_queue = importlib.import_module("github_queue")
    pr_body = importlib.import_module("veri.pr_body")
    verify_branch = importlib.import_module("veri.verify_branch")
    wt = tmp_path / ".tdd" / "wt" / "12"
    (wt / ".tdd").mkdir(parents=True)
    (tmp_path / ".git").mkdir()
    (wt / ".tdd" / "issue-12-preflight").write_text("worktree=%s\nfast_cmd=make unit\n" % wt)
    (wt / ".tdd" / "issue-12-spec.md").write_text("spec\n")
    (wt / ".tdd" / "verify-branch.reason").write_text(line + "\nVERDICT: PASS\n")
    (tmp_path / ".tdd" / "issue-12-branch-base").write_text(BASE + "\n")
    (wt / ".tdd" / "issue-12.md").write_text("- [x] a gear turns ⟦criterion 1⟧\n")
    monkeypatch.setattr(github, "run_gh", lambda *a, **kw: pytest.fail("gh %s" % (a,)))
    monkeypatch.setattr(github, "gh_issue_list", lambda *a, **kw: "[]")
    monkeypatch.setattr(github, "gh_label_ensure", lambda *a: None)
    monkeypatch.setattr(github, "gh_issue_add_label", lambda *a: None)
    monkeypatch.setattr(github, "gh_issue_create", lambda *a: "/issues/99")
    monkeypatch.setattr(github_queue, "open_titled", lambda *a: [])
    monkeypatch.setattr(github_queue, "queue_issue", lambda *a: pytest.fail("queued %s" % (a,)))
    monkeypatch.setattr(fused, "launch", lambda *a, **kw: None)
    monkeypatch.setattr(fused, "call", lambda *a, **kw: (0, "", ""))
    monkeypatch.setattr(fused, "run_script", lambda *a, **kw: (0, "", ""))
    run_cli(verify_branch, ["12"], cwd=str(tmp_path))
    section = pr_body.moved_section(str(wt / ".tdd" / "body.md"), "Closes #12")
    assert [row for row in section.split("\n") if "MOVED_GAP" in row] == [
        "- MOVED_GAP: lib/gears.py | mesh | an empty train raises | #99"]


@pytest.mark.parametrize("gap_line", [
    "MOVED_GAP: none",
    "Moved_Gap: None.",
    "- MOVED_GAP: NONE",
    "- MOVED_GAP: none.",
], ids=["plain", "other-case-full-stop", "bulleted", "bulleted-full-stop"])
def test_6593_a_pass_whose_only_moved_gap_line_is_none_writes_no_moved_gaps_file_and_files_no_issue(
        monkeypatch, run_cli, tmp_path, gap_line):
    fused = importlib.import_module("veri.fused")
    github = importlib.import_module("github")
    github_queue = importlib.import_module("github_queue")
    verify_branch = importlib.import_module("veri.verify_branch")
    wt = tmp_path / ".tdd" / "wt" / "12"
    (wt / ".tdd").mkdir(parents=True)
    (tmp_path / ".git").mkdir()
    (wt / ".tdd" / "issue-12-preflight").write_text("worktree=%s\nfast_cmd=make unit\n" % wt)
    (wt / ".tdd" / "issue-12-spec.md").write_text("spec\n")
    (wt / ".tdd" / "verify-branch.reason").write_text(gap_line + "\nVERDICT: PASS\n")
    (tmp_path / ".tdd" / "issue-12-branch-base").write_text(BASE + "\n")
    (wt / ".tdd" / "issue-12.md").write_text("- [x] a gear turns ⟦criterion 1⟧\n")
    filed = []
    monkeypatch.setattr(github, "run_gh", lambda *a, **kw: pytest.fail("gh %s" % (a,)))
    monkeypatch.setattr(github, "gh_issue_list", lambda *a, **kw: "[]")
    monkeypatch.setattr(github, "gh_label_ensure", lambda *a: None)
    monkeypatch.setattr(github, "gh_issue_add_label", lambda *a: None)
    monkeypatch.setattr(github, "gh_issue_create", lambda *a: filed.append(a) or "/issues/99")
    monkeypatch.setattr(github_queue, "open_titled", lambda *a: [])
    monkeypatch.setattr(github_queue, "queue_issue", lambda *a: filed.append(a))
    monkeypatch.setattr(fused, "launch", lambda *a, **kw: None)
    monkeypatch.setattr(fused, "call", lambda *a, **kw: (0, "", ""))
    monkeypatch.setattr(fused, "run_script", lambda *a, **kw: (0, "", ""))
    code, _, _ = run_cli(verify_branch, ["12"], cwd=str(tmp_path))
    assert (code, list(tmp_path.rglob("issue-12-moved-gaps.md")), len(filed)) == (0, [], 0)


def test_6593_a_pass_with_a_gap_whose_file_name_only_begins_with_none_lists_it_in_the_filed_issue(
        monkeypatch, run_cli, tmp_path):
    fused = importlib.import_module("veri.fused")
    github = importlib.import_module("github")
    github_queue = importlib.import_module("github_queue")
    verify_branch = importlib.import_module("veri.verify_branch")
    wt = tmp_path / ".tdd" / "wt" / "12"
    (wt / ".tdd").mkdir(parents=True)
    (tmp_path / ".git").mkdir()
    (wt / ".tdd" / "issue-12-preflight").write_text("worktree=%s\nfast_cmd=make unit\n" % wt)
    (wt / ".tdd" / "issue-12-spec.md").write_text("spec\n")
    gap = "MOVED_GAP: none.py | mesh | an empty train raises"
    (wt / ".tdd" / "verify-branch.reason").write_text(gap + "\nVERDICT: PASS\n")
    (tmp_path / ".tdd" / "issue-12-branch-base").write_text(BASE + "\n")
    (wt / ".tdd" / "issue-12.md").write_text("- [x] a gear turns ⟦criterion 1⟧\n")
    bodies = []
    monkeypatch.setattr(github, "run_gh", lambda *a, **kw: pytest.fail("gh %s" % (a,)))
    monkeypatch.setattr(github, "gh_issue_list", lambda *a, **kw: "[]")
    monkeypatch.setattr(github, "gh_label_ensure", lambda *a: None)
    monkeypatch.setattr(github, "gh_issue_add_label", lambda *a: None)
    monkeypatch.setattr(github, "gh_issue_create", lambda title, body, *given: bodies.append(body) or "/issues/99")
    monkeypatch.setattr(github_queue, "open_titled", lambda *a: [])
    monkeypatch.setattr(github_queue, "queue_issue", lambda *a: pytest.fail("queued %s" % (a,)))
    monkeypatch.setattr(fused, "launch", lambda *a, **kw: None)
    monkeypatch.setattr(fused, "call", lambda *a, **kw: (0, "", ""))
    monkeypatch.setattr(fused, "run_script", lambda *a, **kw: (0, "", ""))
    code, _, _ = run_cli(verify_branch, ["12"], cwd=str(tmp_path))
    assert (code, [gap in body.split("\n") for body in bodies]) == (0, [True])


def test_6593_a_line_with_a_multi_digit_list_number_is_read_as_the_plain_line_with_the_whole_number_stripped(
        monkeypatch, run_cli, tmp_path):
    fused = importlib.import_module("veri.fused")
    github = importlib.import_module("github")
    github_queue = importlib.import_module("github_queue")
    verify_branch = importlib.import_module("veri.verify_branch")
    wt = tmp_path / ".tdd" / "wt" / "12"
    (wt / ".tdd").mkdir(parents=True)
    (tmp_path / ".git").mkdir()
    (wt / ".tdd" / "issue-12-preflight").write_text("worktree=%s\nfast_cmd=make unit\n" % wt)
    (wt / ".tdd" / "issue-12-spec.md").write_text("spec\n")
    (tmp_path / ".tdd" / "issue-12-branch-base").write_text(BASE + "\n")
    (wt / ".tdd" / "issue-12.md").write_text("- [x] a gear turns ⟦criterion 1⟧\n")
    monkeypatch.delenv("VERI_BRANCH_REPAIRS", raising=False)
    monkeypatch.setattr(github, "run_gh", lambda *a, **kw: pytest.fail("gh %s" % (a,)))
    monkeypatch.setattr(github, "gh_issue_list", lambda *a, **kw: "[]")
    monkeypatch.setattr(github, "gh_label_ensure", lambda *a: None)
    monkeypatch.setattr(github, "gh_issue_add_label", lambda *a: None)
    monkeypatch.setattr(github, "gh_issue_create", lambda *a: "/issues/99")
    monkeypatch.setattr(github_queue, "open_titled", lambda *a: [])
    monkeypatch.setattr(github_queue, "queue_issue", lambda *a: pytest.fail("queued %s" % (a,)))
    monkeypatch.setattr(fused, "launch", lambda *a, **kw: None)
    monkeypatch.setattr(fused, "run_script",
                        lambda name, *a, **kw: (1, "", "") if name.endswith("wait-leaf.sh") else (0, "", ""))
    (wt / ".tdd" / "verify-branch.reason").write_text(
        "10. UNPINNED: a gear meshes\n10) UNPINNED: a spring recoils\nVERDICT: REJECT\n")
    run_cli(verify_branch, ["12"], cwd=str(tmp_path))
    steps = open_repairs(wt)
    monkeypatch.setattr(fused, "call", lambda *a, **kw: (0, "", ""))
    monkeypatch.setattr(fused, "run_script", lambda *a, **kw: (0, "", ""))
    (wt / ".tdd" / "verify-branch.reason").write_text(
        "10. MOVED_GAP: lib/gears.py | mesh | an empty train raises\n"
        "10) MOVED_GAP: lib/springs.py | recoil | a slack spring is refused\nVERDICT: PASS\n")
    run_cli(verify_branch, ["12"], cwd=str(tmp_path))
    gaps = wt / ".tdd" / "issue-12-moved-gaps.md"
    written = gaps.read_text() if gaps.exists() else ""
    assert (named(steps, "UNPINNED: a gear meshes", "UNPINNED: a spring recoils", "10. ", "10) "), written) == (
        [True, True, False, False],
        "MOVED_GAP: lib/gears.py | mesh | an empty train raises | #99\n"
        "MOVED_GAP: lib/springs.py | recoil | a slack spring is refused | #99\n")


@pytest.mark.parametrize("line", [
    "1. `UNPINNED: a gear meshes`", "- `UNPINNED: a gear meshes`",
], ids=["number", "bullet"])
def test_6593_a_numbered_or_bulleted_line_opening_with_a_backtick_loses_only_the_number_or_bullet(
        monkeypatch, run_cli, tmp_path, line):
    fused = importlib.import_module("veri.fused")
    verify_branch = importlib.import_module("veri.verify_branch")
    wt = tmp_path / ".tdd" / "wt" / "12"
    (wt / ".tdd").mkdir(parents=True)
    (tmp_path / ".git").mkdir()
    (wt / ".tdd" / "issue-12-preflight").write_text("worktree=%s\nfast_cmd=make unit\n" % wt)
    (wt / ".tdd" / "issue-12-spec.md").write_text("spec\n")
    (wt / ".tdd" / "verify-branch.reason").write_text(line + "\nVERDICT: REJECT\n")
    (tmp_path / ".tdd" / "issue-12-branch-base").write_text(BASE + "\n")
    (wt / ".tdd" / "issue-12.md").write_text("- [x] a gear turns ⟦criterion 1⟧\n")
    monkeypatch.delenv("VERI_BRANCH_REPAIRS", raising=False)
    monkeypatch.setattr(fused, "launch", lambda *a, **kw: None)
    monkeypatch.setattr(fused, "run_script",
                        lambda name, *a, **kw: (1, "", "") if name.endswith("wait-leaf.sh") else (0, "", ""))
    run_cli(verify_branch, ["12"], cwd=str(tmp_path))
    assert named(open_repairs(wt), "`UNPINNED: a gear meshes`", line) == [True, False]


def test_6593_a_pass_whose_none_moved_gap_lines_have_trailing_whitespace_writes_no_gaps_file_and_files_no_issue(
        monkeypatch, run_cli, tmp_path):
    fused = importlib.import_module("veri.fused")
    github = importlib.import_module("github")
    github_queue = importlib.import_module("github_queue")
    verify_branch = importlib.import_module("veri.verify_branch")
    wt = tmp_path / ".tdd" / "wt" / "12"
    (wt / ".tdd").mkdir(parents=True)
    (tmp_path / ".git").mkdir()
    (wt / ".tdd" / "issue-12-preflight").write_text("worktree=%s\nfast_cmd=make unit\n" % wt)
    (wt / ".tdd" / "issue-12-spec.md").write_text("spec\n")
    (wt / ".tdd" / "verify-branch.reason").write_text("MOVED_GAP: none \t\nMOVED_GAP: none.  \nVERDICT: PASS\n")
    (tmp_path / ".tdd" / "issue-12-branch-base").write_text(BASE + "\n")
    (wt / ".tdd" / "issue-12.md").write_text("- [x] a gear turns ⟦criterion 1⟧\n")
    filed = []
    monkeypatch.setattr(github, "run_gh", lambda *a, **kw: pytest.fail("gh %s" % (a,)))
    monkeypatch.setattr(github, "gh_issue_list", lambda *a, **kw: "[]")
    monkeypatch.setattr(github, "gh_label_ensure", lambda *a: None)
    monkeypatch.setattr(github, "gh_issue_add_label", lambda *a: None)
    monkeypatch.setattr(github, "gh_issue_create", lambda *a: filed.append(a) or "/issues/99")
    monkeypatch.setattr(github_queue, "open_titled", lambda *a: [])
    monkeypatch.setattr(github_queue, "queue_issue", lambda *a: filed.append(a))
    monkeypatch.setattr(fused, "launch", lambda *a, **kw: None)
    monkeypatch.setattr(fused, "call", lambda *a, **kw: (0, "", ""))
    monkeypatch.setattr(fused, "run_script", lambda *a, **kw: (0, "", ""))
    code, _, _ = run_cli(verify_branch, ["12"], cwd=str(tmp_path))
    assert (code, list(tmp_path.rglob("issue-12-moved-gaps.md")), len(filed)) == (0, [], 0)


@pytest.mark.parametrize("unpinned,held", [
    ("a spring recoils", [
        "- [x] fix what verify-branch rejected: a spring recoils ⟦passes-at-base⟧ ⟦branch-repair⟧ ⟦criterion 1⟧"]),
    ("the   ⟦added⟧ mark stays ⟂   put", [
        "- [x] fix what verify-branch rejected: the [added] mark stays  put"
        " ⟦passes-at-base⟧ ⟦branch-repair⟧ ⟦criterion 1⟧"]),
    ("a spring recoils", [
        "- [x] remove the code of what verify-branch rejected: a spring recoils"
        " ⟦diff-checked⟧ ⟦branch-repair⟧ ⟦criterion 1⟧",
        "- [x] build again what verify-branch rejected: a spring recoils"
        " ⟦replacement⟧ ⟦branch-repair⟧ ⟦criterion 1⟧"]),
], ids=["same-text", "spacing-and-marks", "rebuild-pair"])
def test_6607_a_reject_naming_a_behaviour_a_closed_branch_repair_step_already_repaired_bails_branch_rejected_at_once(
        monkeypatch, run_cli, tmp_path, unpinned, held):
    fused = importlib.import_module("veri.fused")
    verify_branch = importlib.import_module("veri.verify_branch")
    wt = tmp_path / ".tdd" / "wt" / "12"
    (wt / ".tdd").mkdir(parents=True)
    (tmp_path / ".git").mkdir()
    (wt / ".tdd" / "issue-12-preflight").write_text("worktree=%s\nfast_cmd=make unit\n" % wt)
    (wt / ".tdd" / "issue-12-spec.md").write_text("spec\n")
    (wt / ".tdd" / "verify-branch.reason").write_text("UNPINNED: %s\nVERDICT: REJECT\n" % unpinned)
    (tmp_path / ".tdd" / "issue-12-branch-base").write_text(BASE + "\n")
    before = "".join(line + "\n" for line in ["- [x] a gear meshes ⟦criterion 1⟧", *held])
    (wt / ".tdd" / "issue-12.md").write_text(before)
    monkeypatch.delenv("VERI_BRANCH_REPAIRS", raising=False)
    calls = []

    def call(name, *args, **kw):
        calls.append((name.rsplit("/", 1)[-1], args))
        return (1, "", "") if name.endswith("wait-leaf.sh") else (0, "", "")

    monkeypatch.setattr(fused, "launch", lambda *a, **kw: None)
    monkeypatch.setattr(fused, "call", call)
    monkeypatch.setattr(fused, "run_script", lambda *a, **kw: (0, "plan: verify-branch repair step\n", "")
                        if a[:2] == ("git", "log") and BASE + "..HEAD" in a else (0, "", ""))
    code, _, _ = run_cli(verify_branch, ["12"], cwd=str(tmp_path))
    bails = [args[:2] for name, args in calls if name == "bail.sh"]
    assert (code, bails, (wt / ".tdd" / "issue-12.md").read_text()) == (1, [("12", "branch-rejected")], before)


@pytest.mark.parametrize("line", ["unpinned: a spring recoils", "`UNPINNED: a spring recoils`"],
                         ids=["lower-case", "backticked"])
def test_6607_a_repeated_behaviour_bails_branch_rejected_however_the_verdict_accepted_unpinned_line_is_written(
        monkeypatch, run_cli, tmp_path, line):
    fused = importlib.import_module("veri.fused")
    verify_branch = importlib.import_module("veri.verify_branch")
    wt = tmp_path / ".tdd" / "wt" / "12"
    (wt / ".tdd").mkdir(parents=True)
    (tmp_path / ".git").mkdir()
    (wt / ".tdd" / "issue-12-preflight").write_text("worktree=%s\nfast_cmd=make unit\n" % wt)
    (wt / ".tdd" / "issue-12-spec.md").write_text("spec\n")
    (wt / ".tdd" / "verify-branch.reason").write_text("%s\nVERDICT: REJECT\n" % line)
    (tmp_path / ".tdd" / "issue-12-branch-base").write_text(BASE + "\n")
    before = ("- [x] a gear meshes ⟦criterion 1⟧\n"
              "- [x] fix what verify-branch rejected: UNPINNED: a spring recoils"
              " ⟦passes-at-base⟧ ⟦branch-repair⟧ ⟦criterion 1⟧\n")
    (wt / ".tdd" / "issue-12.md").write_text(before)
    monkeypatch.delenv("VERI_BRANCH_REPAIRS", raising=False)
    calls = []

    def call(name, *args, **kw):
        calls.append((name.rsplit("/", 1)[-1], args))
        return (1, "", "") if name.endswith("wait-leaf.sh") else (0, "", "")

    monkeypatch.setattr(fused, "launch", lambda *a, **kw: None)
    monkeypatch.setattr(fused, "call", call)
    monkeypatch.setattr(fused, "run_script", lambda *a, **kw: (0, "plan: verify-branch repair step\n", "")
                        if a[:2] == ("git", "log") and BASE + "..HEAD" in a else (0, "", ""))
    code, _, _ = run_cli(verify_branch, ["12"], cwd=str(tmp_path))
    bails = [args[:2] for name, args in calls if name == "bail.sh"]
    assert (code, bails, (wt / ".tdd" / "issue-12.md").read_text()) == (1, [("12", "branch-rejected")], before)


@pytest.mark.parametrize("held", [
    "- [ ] fix what verify-branch rejected: a spring recoils ⟦passes-at-base⟧ ⟦branch-repair⟧ ⟦criterion 1⟧",
    "- [x] document what verify-branch rejected: a spring recoils ⟦diff-checked⟧ ⟦criterion 1⟧",
], ids=["open-branch-repair", "closed-non-repair"])
def test_6607_a_reject_naming_a_behaviour_no_closed_branch_repair_step_holds_appends_its_step_and_does_not_bail(
        monkeypatch, run_cli, tmp_path, held):
    fused = importlib.import_module("veri.fused")
    verify_branch = importlib.import_module("veri.verify_branch")
    wt = tmp_path / ".tdd" / "wt" / "12"
    (wt / ".tdd").mkdir(parents=True)
    (tmp_path / ".git").mkdir()
    (wt / ".tdd" / "issue-12-preflight").write_text("worktree=%s\nfast_cmd=make unit\n" % wt)
    (wt / ".tdd" / "issue-12-spec.md").write_text("spec\n")
    (wt / ".tdd" / "verify-branch.reason").write_text("UNPINNED: a spring recoils\nVERDICT: REJECT\n")
    (tmp_path / ".tdd" / "issue-12-branch-base").write_text(BASE + "\n")
    before = "- [x] a gear meshes ⟦criterion 1⟧\n%s\n" % held
    (wt / ".tdd" / "issue-12.md").write_text(before)
    monkeypatch.delenv("VERI_BRANCH_REPAIRS", raising=False)
    calls = []

    def call(name, *args, **kw):
        calls.append(name.rsplit("/", 1)[-1])
        return (1, "", "") if name.endswith("wait-leaf.sh") else (0, "", "")

    monkeypatch.setattr(fused, "launch", lambda *a, **kw: None)
    monkeypatch.setattr(fused, "call", call)
    monkeypatch.setattr(fused, "run_script", lambda *a, **kw: (0, "plan: verify-branch repair step\n", "")
                        if a[:2] == ("git", "log") and BASE + "..HEAD" in a else (0, "", ""))
    code, _, _ = run_cli(verify_branch, ["12"], cwd=str(tmp_path))
    after = (wt / ".tdd" / "issue-12.md").read_text()
    appended = after.removeprefix(before).split("\n")[:-1]
    repairs = [line for line in appended if line.startswith("- [ ] ") and "⟦branch-repair⟧" in line]
    assert (code, "bail.sh" in calls, after.startswith(before), named(repairs, "a spring recoils")) == (
        1, False, True, [True])


def test_6607_a_reject_with_no_unpinned_line_whose_whole_reason_a_closed_diff_checked_repair_step_holds_bails_at_once(
        monkeypatch, run_cli, tmp_path):
    fused = importlib.import_module("veri.fused")
    verify_branch = importlib.import_module("veri.verify_branch")
    wt = tmp_path / ".tdd" / "wt" / "12"
    (wt / ".tdd").mkdir(parents=True)
    (tmp_path / ".git").mkdir()
    (wt / ".tdd" / "issue-12-preflight").write_text("worktree=%s\nfast_cmd=make unit\n" % wt)
    (wt / ".tdd" / "issue-12-spec.md").write_text("spec\n")
    (wt / ".tdd" / "verify-branch.reason").write_text(
        "the   usage ⟦added⟧ string\nomits the flag ⟂   here\nVERDICT: REJECT\n")
    (tmp_path / ".tdd" / "issue-12-branch-base").write_text(BASE + "\n")
    before = ("- [x] a gear meshes ⟦criterion 1⟧\n"
              "- [x] fix what verify-branch rejected: the usage [added] string omits the flag here VERDICT: REJECT"
              " ⟦diff-checked⟧ ⟦branch-repair⟧ ⟦criterion 1⟧\n")
    (wt / ".tdd" / "issue-12.md").write_text(before)
    monkeypatch.delenv("VERI_BRANCH_REPAIRS", raising=False)
    calls = []

    def call(name, *args, **kw):
        calls.append((name.rsplit("/", 1)[-1], args))
        return (1, "", "") if name.endswith("wait-leaf.sh") else (0, "", "")

    monkeypatch.setattr(fused, "launch", lambda *a, **kw: None)
    monkeypatch.setattr(fused, "call", call)
    monkeypatch.setattr(fused, "run_script", lambda *a, **kw: (0, "plan: verify-branch repair step\n", "")
                        if a[:2] == ("git", "log") and BASE + "..HEAD" in a else (0, "", ""))
    code, _, _ = run_cli(verify_branch, ["12"], cwd=str(tmp_path))
    bails = [args[:2] for name, args in calls if name == "bail.sh"]
    assert (code, bails, (wt / ".tdd" / "issue-12.md").read_text()) == (1, [("12", "branch-rejected")], before)


def test_6607_a_reject_with_no_unpinned_line_that_only_begins_with_a_repaired_reason_appends_its_step_and_does_not_bail(
        monkeypatch, run_cli, tmp_path):
    fused = importlib.import_module("veri.fused")
    verify_branch = importlib.import_module("veri.verify_branch")
    wt = tmp_path / ".tdd" / "wt" / "12"
    (wt / ".tdd").mkdir(parents=True)
    (tmp_path / ".git").mkdir()
    (wt / ".tdd" / "issue-12-preflight").write_text("worktree=%s\nfast_cmd=make unit\n" % wt)
    (wt / ".tdd" / "issue-12-spec.md").write_text("spec\n")
    (wt / ".tdd" / "verify-branch.reason").write_text(
        "the usage string omits the flag\nand the exit table omits code 3\n")
    (tmp_path / ".tdd" / "issue-12-branch-base").write_text(BASE + "\n")
    before = ("- [x] a gear meshes ⟦criterion 1⟧\n"
              "- [x] fix what verify-branch rejected: the usage string omits the flag"
              " ⟦diff-checked⟧ ⟦branch-repair⟧ ⟦criterion 1⟧\n")
    (wt / ".tdd" / "issue-12.md").write_text(before)
    monkeypatch.delenv("VERI_BRANCH_REPAIRS", raising=False)
    calls = []

    def call(name, *args, **kw):
        calls.append(name.rsplit("/", 1)[-1])
        return (1, "", "") if name.endswith("wait-leaf.sh") else (0, "", "")

    monkeypatch.setattr(fused, "launch", lambda *a, **kw: None)
    monkeypatch.setattr(fused, "call", call)
    monkeypatch.setattr(fused, "run_script", lambda *a, **kw: (0, "plan: verify-branch repair step\n", "")
                        if a[:2] == ("git", "log") and BASE + "..HEAD" in a else (0, "", ""))
    code, _, _ = run_cli(verify_branch, ["12"], cwd=str(tmp_path))
    after = (wt / ".tdd" / "issue-12.md").read_text()
    appended = after.removeprefix(before).split("\n")[:-1]
    assert (code, "bail.sh" in calls, after.startswith(before), appended) == (1, False, True, [
        "- [ ] fix what verify-branch rejected: the usage string omits the flag and the exit table omits code 3"
        " ⟦diff-checked⟧ ⟦branch-repair⟧ ⟦criterion 1⟧"])


def test_6607_the_note_file_of_a_returned_problems_bail_names_the_repaired_behaviour_and_not_the_new_one(
        monkeypatch, run_cli, tmp_path):
    fused = importlib.import_module("veri.fused")
    verify_branch = importlib.import_module("veri.verify_branch")
    wt = tmp_path / ".tdd" / "wt" / "12"
    (wt / ".tdd").mkdir(parents=True)
    (tmp_path / ".git").mkdir()
    (wt / ".tdd" / "issue-12-preflight").write_text("worktree=%s\nfast_cmd=make unit\n" % wt)
    (wt / ".tdd" / "issue-12-spec.md").write_text("spec\n")
    reason = "UNPINNED: a gear meshes\nUNPINNED: a spring recoils\nVERDICT: REJECT\n"
    (wt / ".tdd" / "verify-branch.reason").write_text(reason)
    (tmp_path / ".tdd" / "issue-12-branch-base").write_text(BASE + "\n")
    (wt / ".tdd" / "issue-12.md").write_text(
        "- [x] a gear meshes ⟦criterion 1⟧\n"
        "- [x] fix what verify-branch rejected: a gear meshes ⟦passes-at-base⟧ ⟦branch-repair⟧ ⟦criterion 1⟧\n")
    monkeypatch.delenv("VERI_BRANCH_REPAIRS", raising=False)
    notes = []

    def call(name, *args, **kw):
        if name.endswith("bail.sh"):
            notes.append((wt / args[args.index("--note-file") + 1]).read_text())
        return (1, "", "") if name.endswith("wait-leaf.sh") else (0, "", "")

    monkeypatch.setattr(fused, "launch", lambda *a, **kw: None)
    monkeypatch.setattr(fused, "call", call)
    monkeypatch.setattr(fused, "run_script", lambda *a, **kw: (0, "plan: verify-branch repair step\n", "")
                        if a[:2] == ("git", "log") and BASE + "..HEAD" in a else (0, "", ""))
    run_cli(verify_branch, ["12"], cwd=str(tmp_path))
    assert len(notes) == 1
    beyond_the_reason = notes[0].replace(reason.strip(), "")
    assert (reason.strip() in notes[0], "a gear meshes" in beyond_the_reason,
            "a spring recoils" in beyond_the_reason) == (True, True, False)


def test_6607_a_reject_naming_a_behaviour_a_retired_branch_repair_step_already_repaired_bails_branch_rejected_at_once(
        monkeypatch, run_cli, tmp_path):
    fused = importlib.import_module("veri.fused")
    verify_branch = importlib.import_module("veri.verify_branch")
    wt = tmp_path / ".tdd" / "wt" / "12"
    (wt / ".tdd").mkdir(parents=True)
    (tmp_path / ".git").mkdir()
    (wt / ".tdd" / "issue-12-preflight").write_text("worktree=%s\nfast_cmd=make unit\n" % wt)
    (wt / ".tdd" / "issue-12-spec.md").write_text("spec\n")
    (wt / ".tdd" / "verify-branch.reason").write_text("UNPINNED: a spring recoils\nVERDICT: REJECT\n")
    (tmp_path / ".tdd" / "issue-12-branch-base").write_text(BASE + "\n")
    before = ("- [x] a gear meshes ⟦criterion 1⟧\n"
              "- [x] fix what verify-branch rejected: UNPINNED: a spring recoils"
              " ⟦passes-at-base⟧ ⟦branch-repair⟧ ⟦criterion 1⟧ ⟂ retired already holds\n")
    (wt / ".tdd" / "issue-12.md").write_text(before)
    monkeypatch.delenv("VERI_BRANCH_REPAIRS", raising=False)
    calls = []

    def call(name, *args, **kw):
        calls.append((name.rsplit("/", 1)[-1], args))
        return (1, "", "") if name.endswith("wait-leaf.sh") else (0, "", "")

    monkeypatch.setattr(fused, "launch", lambda *a, **kw: None)
    monkeypatch.setattr(fused, "call", call)
    monkeypatch.setattr(fused, "run_script", lambda *a, **kw: (0, "plan: verify-branch repair step\n", "")
                        if a[:2] == ("git", "log") and BASE + "..HEAD" in a else (0, "", ""))
    code, _, _ = run_cli(verify_branch, ["12"], cwd=str(tmp_path))
    bails = [args[:2] for name, args in calls if name == "bail.sh"]
    assert (code, bails, (wt / ".tdd" / "issue-12.md").read_text()) == (1, [("12", "branch-rejected")], before)


def test_6607_a_repaired_behaviour_on_a_later_unpinned_line_after_a_new_one_still_bails_branch_rejected(
        monkeypatch, run_cli, tmp_path):
    fused = importlib.import_module("veri.fused")
    verify_branch = importlib.import_module("veri.verify_branch")
    wt = tmp_path / ".tdd" / "wt" / "12"
    (wt / ".tdd").mkdir(parents=True)
    (tmp_path / ".git").mkdir()
    (wt / ".tdd" / "issue-12-preflight").write_text("worktree=%s\nfast_cmd=make unit\n" % wt)
    (wt / ".tdd" / "issue-12-spec.md").write_text("spec\n")
    (wt / ".tdd" / "verify-branch.reason").write_text(
        "UNPINNED: a gear meshes\nUNPINNED: a spring recoils\nVERDICT: REJECT\n")
    (tmp_path / ".tdd" / "issue-12-branch-base").write_text(BASE + "\n")
    before = ("- [x] a gear meshes ⟦criterion 1⟧\n"
              "- [x] fix what verify-branch rejected: UNPINNED: a spring recoils"
              " ⟦passes-at-base⟧ ⟦branch-repair⟧ ⟦criterion 1⟧\n")
    (wt / ".tdd" / "issue-12.md").write_text(before)
    monkeypatch.delenv("VERI_BRANCH_REPAIRS", raising=False)
    calls = []

    def call(name, *args, **kw):
        calls.append((name.rsplit("/", 1)[-1], args))
        return (1, "", "") if name.endswith("wait-leaf.sh") else (0, "", "")

    monkeypatch.setattr(fused, "launch", lambda *a, **kw: None)
    monkeypatch.setattr(fused, "call", call)
    monkeypatch.setattr(fused, "run_script", lambda *a, **kw: (0, "plan: verify-branch repair step\n", "")
                        if a[:2] == ("git", "log") and BASE + "..HEAD" in a else (0, "", ""))
    code, _, _ = run_cli(verify_branch, ["12"], cwd=str(tmp_path))
    bails = [args[:2] for name, args in calls if name == "bail.sh"]
    assert (code, bails, (wt / ".tdd" / "issue-12.md").read_text()) == (1, [("12", "branch-rejected")], before)


def test_6607_the_note_of_a_bail_with_several_returned_behaviours_names_each_of_them(
        monkeypatch, run_cli, tmp_path):
    fused = importlib.import_module("veri.fused")
    verify_branch = importlib.import_module("veri.verify_branch")
    wt = tmp_path / ".tdd" / "wt" / "12"
    (wt / ".tdd").mkdir(parents=True)
    (tmp_path / ".git").mkdir()
    (wt / ".tdd" / "issue-12-preflight").write_text("worktree=%s\nfast_cmd=make unit\n" % wt)
    (wt / ".tdd" / "issue-12-spec.md").write_text("spec\n")
    reason = "UNPINNED: a gear meshes\nUNPINNED: a spring recoils\nVERDICT: REJECT\n"
    (wt / ".tdd" / "verify-branch.reason").write_text(reason)
    (tmp_path / ".tdd" / "issue-12-branch-base").write_text(BASE + "\n")
    (wt / ".tdd" / "issue-12.md").write_text(
        "- [x] fix what verify-branch rejected: a gear meshes ⟦passes-at-base⟧ ⟦branch-repair⟧ ⟦criterion 1⟧\n"
        "- [x] fix what verify-branch rejected: a spring recoils ⟦passes-at-base⟧ ⟦branch-repair⟧ ⟦criterion 1⟧\n")
    monkeypatch.delenv("VERI_BRANCH_REPAIRS", raising=False)
    notes = []

    def call(name, *args, **kw):
        if name.endswith("bail.sh"):
            notes.append((wt / args[args.index("--note-file") + 1]).read_text())
        return (1, "", "") if name.endswith("wait-leaf.sh") else (0, "", "")

    monkeypatch.setattr(fused, "launch", lambda *a, **kw: None)
    monkeypatch.setattr(fused, "call", call)
    monkeypatch.setattr(fused, "run_script", lambda *a, **kw: (0, "plan: verify-branch repair step\n", "")
                        if a[:2] == ("git", "log") and BASE + "..HEAD" in a else (0, "", ""))
    run_cli(verify_branch, ["12"], cwd=str(tmp_path))
    assert len(notes) == 1
    beyond_the_reason = notes[0].replace(reason.strip(), "")
    assert (reason.strip() in notes[0], "a gear meshes" in beyond_the_reason,
            "a spring recoils" in beyond_the_reason) == (True, True, True)


@pytest.mark.parametrize("rounds, repaired", [
    (4, ""),
    (1, "- [x] fix what verify-branch rejected: a spring recoils ⟦passes-at-base⟧ ⟦branch-repair⟧ ⟦criterion 1⟧\n"),
], ids=["rounds_spent", "behaviour_returned"])
def test_6607_a_branch_rejected_bail_that_bail_sh_exits_2_on_ends_the_stage_with_exit_2(
        monkeypatch, run_cli, tmp_path, rounds, repaired):
    fused = importlib.import_module("veri.fused")
    verify_branch = importlib.import_module("veri.verify_branch")
    wt = tmp_path / ".tdd" / "wt" / "12"
    (wt / ".tdd").mkdir(parents=True)
    (tmp_path / ".git").mkdir()
    (wt / ".tdd" / "issue-12-preflight").write_text("worktree=%s\nfast_cmd=make unit\n" % wt)
    (wt / ".tdd" / "issue-12-spec.md").write_text("spec\n")
    (wt / ".tdd" / "verify-branch.reason").write_text("UNPINNED: a spring recoils\nVERDICT: REJECT\n")
    (tmp_path / ".tdd" / "issue-12-branch-base").write_text(BASE + "\n")
    (wt / ".tdd" / "issue-12.md").write_text("- [x] a gear meshes ⟦criterion 1⟧\n" + repaired)
    monkeypatch.delenv("VERI_BRANCH_REPAIRS", raising=False)
    bails = []

    def call(name, *args, **kw):
        if name.endswith("bail.sh"):
            bails.append(args[:2])
            return (2, "", "")
        return (1, "", "") if name.endswith("wait-leaf.sh") else (0, "", "")

    monkeypatch.setattr(fused, "launch", lambda *a, **kw: None)
    monkeypatch.setattr(fused, "call", call)
    monkeypatch.setattr(fused, "run_script", lambda *a, **kw: (0, "plan: verify-branch repair step\n" * rounds, "")
                        if a[:2] == ("git", "log") and BASE + "..HEAD" in a else (0, "", ""))
    code, _, _ = run_cli(verify_branch, ["12"], cwd=str(tmp_path))
    assert (code, bails) == (2, [("12", "branch-rejected")])


def test_6607_a_reject_with_no_unpinned_line_whose_reason_without_its_moved_gap_lines_was_already_repaired_bails_at_once(
        monkeypatch, run_cli, tmp_path):
    fused = importlib.import_module("veri.fused")
    verify_branch = importlib.import_module("veri.verify_branch")
    wt = tmp_path / ".tdd" / "wt" / "12"
    (wt / ".tdd").mkdir(parents=True)
    (tmp_path / ".git").mkdir()
    (wt / ".tdd" / "issue-12-preflight").write_text("worktree=%s\nfast_cmd=make unit\n" % wt)
    (wt / ".tdd" / "issue-12-spec.md").write_text("spec\n")
    (wt / ".tdd" / "verify-branch.reason").write_text(
        "MOVED_GAP: lib/gears.py | mesh | an empty train raises\nthe usage string omits the flag\n"
        "- `MOVED_GAP: lib/springs.py | recoil | a slack spring is refused`\nVERDICT: REJECT\n")
    (tmp_path / ".tdd" / "issue-12-branch-base").write_text(BASE + "\n")
    before = ("- [x] a gear meshes ⟦criterion 1⟧\n"
              "- [x] fix what verify-branch rejected: the usage string omits the flag VERDICT: REJECT"
              " ⟦diff-checked⟧ ⟦branch-repair⟧ ⟦criterion 1⟧\n")
    (wt / ".tdd" / "issue-12.md").write_text(before)
    monkeypatch.delenv("VERI_BRANCH_REPAIRS", raising=False)
    calls = []

    def call(name, *args, **kw):
        calls.append((name.rsplit("/", 1)[-1], args))
        return (1, "", "") if name.endswith("wait-leaf.sh") else (0, "", "")

    monkeypatch.setattr(fused, "launch", lambda *a, **kw: None)
    monkeypatch.setattr(fused, "call", call)
    monkeypatch.setattr(fused, "run_script", lambda *a, **kw: (0, "plan: verify-branch repair step\n", "")
                        if a[:2] == ("git", "log") and BASE + "..HEAD" in a else (0, "", ""))
    code, _, _ = run_cli(verify_branch, ["12"], cwd=str(tmp_path))
    bails = [args[:2] for name, args in calls if name == "bail.sh"]
    assert (code, bails, (wt / ".tdd" / "issue-12.md").read_text()) == (1, [("12", "branch-rejected")], before)


@pytest.mark.parametrize("reason, held", [
    ("the usage omits `--flag`\n",
     "- [x] fix what verify-branch rejected: the usage omits `--flag`"
     " ⟦diff-checked⟧ ⟦branch-repair⟧ ⟦criterion 1⟧"),
    ("the usage omits `--flag` ",
     "- [x] fix what verify-branch rejected: the usage omits `--flag`"
     " ⟦diff-checked⟧ ⟦branch-repair⟧ ⟦criterion 1⟧"),
    ("`UNPINNED: a spring recoils` \nVERDICT: REJECT\n",
     "- [x] fix what verify-branch rejected: `UNPINNED: a spring recoils`"
     " ⟦passes-at-base⟧ ⟦branch-repair⟧ ⟦criterion 1⟧"),
], ids=["whole-reason-line-break", "whole-reason-space", "unpinned-line-space"])
def test_6620_a_repaired_text_ending_in_a_backtick_before_a_space_or_line_break_bails_branch_rejected_at_once(
        monkeypatch, run_cli, tmp_path, reason, held):
    fused = importlib.import_module("veri.fused")
    verify_branch = importlib.import_module("veri.verify_branch")
    wt = tmp_path / ".tdd" / "wt" / "12"
    (wt / ".tdd").mkdir(parents=True)
    (tmp_path / ".git").mkdir()
    (wt / ".tdd" / "issue-12-preflight").write_text("worktree=%s\nfast_cmd=make unit\n" % wt)
    (wt / ".tdd" / "issue-12-spec.md").write_text("spec\n")
    (wt / ".tdd" / "verify-branch.reason").write_text(reason)
    (tmp_path / ".tdd" / "issue-12-branch-base").write_text(BASE + "\n")
    before = "- [x] a gear meshes ⟦criterion 1⟧\n%s\n" % held
    (wt / ".tdd" / "issue-12.md").write_text(before)
    monkeypatch.delenv("VERI_BRANCH_REPAIRS", raising=False)
    calls = []

    def call(name, *args, **kw):
        calls.append((name.rsplit("/", 1)[-1], args))
        return (1, "", "") if name.endswith("wait-leaf.sh") else (0, "", "")

    monkeypatch.setattr(fused, "launch", lambda *a, **kw: None)
    monkeypatch.setattr(fused, "call", call)
    monkeypatch.setattr(fused, "run_script", lambda *a, **kw: (0, "plan: verify-branch repair step\n", "")
                        if a[:2] == ("git", "log") and BASE + "..HEAD" in a else (0, "", ""))
    code, _, _ = run_cli(verify_branch, ["12"], cwd=str(tmp_path))
    bails = [args[:2] for name, args in calls if name == "bail.sh"]
    assert (code, bails, (wt / ".tdd" / "issue-12.md").read_text()) == (1, [("12", "branch-rejected")], before)


@pytest.mark.parametrize("reason, held, appended", [
    ("",
     "- [x] When x happens ⟦passes-at-base⟧ ⟦branch-repair⟧ ⟦criterion 1⟧",
     re.escape("- [ ] fix what verify-branch rejected: see .tdd/verify-branch.reason"
               " ⟦diff-checked⟧ ⟦branch-repair⟧ ⟦criterion 1⟧")),
    ("UNPINNED:\nVERDICT: REJECT\n",
     "- [x] When x happens ⟦passes-at-base⟧ ⟦branch-repair⟧ ⟦criterion 1⟧",
     r"- \[ \] .*⟦branch-repair⟧ ⟦criterion 1⟧"),
    ("UNPINNED:\nVERDICT: REJECT\n",
     "- [x] fix what verify-branch rejected: UNPINNED: ⟦passes-at-base⟧ ⟦branch-repair⟧ ⟦criterion 1⟧",
     r"- \[ \] .*⟦branch-repair⟧ ⟦criterion 1⟧"),
], ids=["empty-reason-hand-step", "empty-unpinned-hand-step", "empty-unpinned-repaired"])
def test_6620_a_reject_with_an_empty_text_is_never_a_returned_behaviour_and_appends_its_repair_step(
        monkeypatch, run_cli, tmp_path, reason, held, appended):
    fused = importlib.import_module("veri.fused")
    verify_branch = importlib.import_module("veri.verify_branch")
    wt = tmp_path / ".tdd" / "wt" / "12"
    (wt / ".tdd").mkdir(parents=True)
    (tmp_path / ".git").mkdir()
    (wt / ".tdd" / "issue-12-preflight").write_text("worktree=%s\nfast_cmd=make unit\n" % wt)
    (wt / ".tdd" / "issue-12-spec.md").write_text("spec\n")
    (wt / ".tdd" / "verify-branch.reason").write_text(reason)
    (tmp_path / ".tdd" / "issue-12-branch-base").write_text(BASE + "\n")
    before = "- [x] a gear meshes ⟦criterion 1⟧\n%s\n" % held
    (wt / ".tdd" / "issue-12.md").write_text(before)
    monkeypatch.delenv("VERI_BRANCH_REPAIRS", raising=False)
    calls = []

    def call(name, *args, **kw):
        calls.append(name.rsplit("/", 1)[-1])
        return (1, "", "") if name.endswith("wait-leaf.sh") else (0, "", "")

    monkeypatch.setattr(fused, "launch", lambda *a, **kw: None)
    monkeypatch.setattr(fused, "call", call)
    monkeypatch.setattr(fused, "run_script", lambda *a, **kw: (0, "plan: verify-branch repair step\n", "")
                        if a[:2] == ("git", "log") and BASE + "..HEAD" in a else (0, "", ""))
    code, _, _ = run_cli(verify_branch, ["12"], cwd=str(tmp_path))
    after = (wt / ".tdd" / "issue-12.md").read_text()
    assert (code, "bail.sh" in calls, after.startswith(before),
            bool(re.fullmatch(appended + "\n", after.removeprefix(before)))) == (1, False, True, True)


def test_6660_a_reject_with_two_unpinned_lines_appends_one_diff_checked_branch_repair_step_naming_both(
        monkeypatch, run_cli, tmp_path):
    fused = importlib.import_module("veri.fused")
    verify_branch = importlib.import_module("veri.verify_branch")
    ledger = importlib.import_module("veri.ledger")
    wt = tmp_path / ".tdd" / "wt" / "12"
    (wt / ".tdd").mkdir(parents=True)
    (tmp_path / ".git").mkdir()
    (wt / ".tdd" / "issue-12-preflight").write_text("worktree=%s\nfast_cmd=make unit\n" % wt)
    (wt / ".tdd" / "issue-12-spec.md").write_text("spec\n")
    (wt / ".tdd" / "verify-branch.reason").write_text(
        "UNPINNED: a gear meshes\nUNPINNED: a spring recoils\nVERDICT: REJECT\n")
    (tmp_path / ".tdd" / "issue-12-branch-base").write_text(BASE + "\n")
    (wt / ".tdd" / "issue-12.md").write_text("- [x] a gear turns ⟦criterion 1⟧\n")
    monkeypatch.delenv("VERI_BRANCH_REPAIRS", raising=False)
    monkeypatch.setattr(fused, "launch", lambda *a, **kw: None)
    monkeypatch.setattr(fused, "run_script",
                        lambda name, *a, **kw: (1, "", "") if name.endswith("wait-leaf.sh") else (0, "", ""))
    run_cli(verify_branch, ["12"], cwd=str(tmp_path))
    steps = open_repairs(wt)
    marks = [ledger.trailing_markers(step) for step in steps]
    other_openings = tuple("- [ ] %s what verify-branch rejected" % verb
                           for verb in ("fix", "remove the code of", "build again"))
    assert ([("⟦diff-checked⟧" in m, "⟦passes-at-base⟧" in m) for m in marks],
            named(steps, "a gear meshes", "a spring recoils"),
            [step.startswith(other_openings) for step in steps]) == ([(True, False)], [True, True], [False])


def test_6660_a_reject_whose_only_unpinned_line_names_no_behaviour_appends_the_fix_step_carrying_the_reason(
        monkeypatch, run_cli, tmp_path):
    fused = importlib.import_module("veri.fused")
    verify_branch = importlib.import_module("veri.verify_branch")
    wt = tmp_path / ".tdd" / "wt" / "12"
    (wt / ".tdd").mkdir(parents=True)
    (tmp_path / ".git").mkdir()
    (wt / ".tdd" / "issue-12-preflight").write_text("worktree=%s\nfast_cmd=make unit\n" % wt)
    (wt / ".tdd" / "issue-12-spec.md").write_text("spec\n")
    (wt / ".tdd" / "verify-branch.reason").write_text(
        "the usage string omits the flag\nUNPINNED:\nVERDICT: REJECT\n")
    (tmp_path / ".tdd" / "issue-12-branch-base").write_text(BASE + "\n")
    (wt / ".tdd" / "issue-12.md").write_text("- [x] a gear turns ⟦criterion 1⟧\n")
    monkeypatch.delenv("VERI_BRANCH_REPAIRS", raising=False)
    monkeypatch.setattr(fused, "launch", lambda *a, **kw: None)
    monkeypatch.setattr(fused, "run_script",
                        lambda name, *a, **kw: (1, "", "") if name.endswith("wait-leaf.sh") else (0, "", ""))
    run_cli(verify_branch, ["12"], cwd=str(tmp_path))
    assert [(step.startswith("- [ ] fix what verify-branch rejected: "), "the usage string omits the flag" in step)
            for step in open_repairs(wt)] == [(True, True)]


def test_6660_a_reject_naming_one_of_the_behaviours_a_closed_extra_code_step_names_bails_branch_rejected_at_once(
        monkeypatch, run_cli, tmp_path):
    fused = importlib.import_module("veri.fused")
    verify_branch = importlib.import_module("veri.verify_branch")
    wt = tmp_path / ".tdd" / "wt" / "12"
    (wt / ".tdd").mkdir(parents=True)
    (tmp_path / ".git").mkdir()
    (wt / ".tdd" / "issue-12-preflight").write_text("worktree=%s\nfast_cmd=make unit\n" % wt)
    (wt / ".tdd" / "issue-12-spec.md").write_text("spec\n")
    (wt / ".tdd" / "verify-branch.reason").write_text("UNPINNED: a spring recoils\nVERDICT: REJECT\n")
    (tmp_path / ".tdd" / "issue-12-branch-base").write_text(BASE + "\n")
    before = ("- [x] a gear meshes ⟦criterion 1⟧\n"
              "- [x] delete the extra code of what verify-branch rejected: a cam lifts; a spring recoils"
              " ⟦diff-checked⟧ ⟦branch-repair⟧ ⟦criterion 1⟧\n")
    (wt / ".tdd" / "issue-12.md").write_text(before)
    monkeypatch.delenv("VERI_BRANCH_REPAIRS", raising=False)
    calls = []

    def call(name, *args, **kw):
        calls.append((name.rsplit("/", 1)[-1], args))
        return (1, "", "") if name.endswith("wait-leaf.sh") else (0, "", "")

    monkeypatch.setattr(fused, "launch", lambda *a, **kw: None)
    monkeypatch.setattr(fused, "call", call)
    monkeypatch.setattr(fused, "run_script", lambda *a, **kw: (0, "plan: verify-branch repair step\n", "")
                        if a[:2] == ("git", "log") and BASE + "..HEAD" in a else (0, "", ""))
    code, _, _ = run_cli(verify_branch, ["12"], cwd=str(tmp_path))
    bails = [args[:2] for name, args in calls if name == "bail.sh"]
    assert (code, bails, (wt / ".tdd" / "issue-12.md").read_text()) == (1, [("12", "branch-rejected")], before)


def test_6660_a_reject_naming_a_behaviour_with_a_semicolon_in_its_text_that_a_closed_extra_code_step_names_bails(
        monkeypatch, run_cli, tmp_path):
    fused = importlib.import_module("veri.fused")
    verify_branch = importlib.import_module("veri.verify_branch")
    extra_code = importlib.import_module("veri.extra_code")
    wt = tmp_path / ".tdd" / "wt" / "12"
    (wt / ".tdd").mkdir(parents=True)
    (tmp_path / ".git").mkdir()
    (wt / ".tdd" / "issue-12-preflight").write_text("worktree=%s\nfast_cmd=make unit\n" % wt)
    (wt / ".tdd" / "issue-12-spec.md").write_text("spec\n")
    (wt / ".tdd" / "verify-branch.reason").write_text("UNPINNED: a spring recoils; then rests\nVERDICT: REJECT\n")
    (tmp_path / ".tdd" / "issue-12-branch-base").write_text(BASE + "\n")
    before = ("- [x] a gear meshes ⟦criterion 1⟧\n- [x] %s ⟦criterion 1⟧\n"
              % extra_code.step(["a cam lifts", "a spring recoils; then rests"]))
    (wt / ".tdd" / "issue-12.md").write_text(before)
    monkeypatch.delenv("VERI_BRANCH_REPAIRS", raising=False)
    calls = []

    def call(name, *args, **kw):
        calls.append((name.rsplit("/", 1)[-1], args))
        return (1, "", "") if name.endswith("wait-leaf.sh") else (0, "", "")

    monkeypatch.setattr(fused, "launch", lambda *a, **kw: None)
    monkeypatch.setattr(fused, "call", call)
    monkeypatch.setattr(fused, "run_script", lambda *a, **kw: (0, "plan: verify-branch repair step\n", "")
                        if a[:2] == ("git", "log") and BASE + "..HEAD" in a else (0, "", ""))
    code, _, _ = run_cli(verify_branch, ["12"], cwd=str(tmp_path))
    bails = [args[:2] for name, args in calls if name == "bail.sh"]
    assert (code, bails, (wt / ".tdd" / "issue-12.md").read_text()) == (1, [("12", "branch-rejected")], before)


def test_6715_a_reject_naming_a_needed_behaviour_no_extra_code_step_named_bails_once_its_repair_step_is_closed(
        monkeypatch, run_cli, tmp_path):
    extra_code = importlib.import_module("veri.extra_code")
    fused = importlib.import_module("veri.fused")
    verify_branch = importlib.import_module("veri.verify_branch")
    wt = tmp_path / ".tdd" / "wt" / "12"
    (wt / ".tdd").mkdir(parents=True)
    (tmp_path / ".git").mkdir()
    (wt / ".tdd" / "issue-12-preflight").write_text("worktree=%s\nfast_cmd=make unit\n" % wt)
    (wt / ".tdd" / "issue-12-spec.md").write_text("spec\n")
    (wt / ".tdd" / "verify-branch.reason").write_text("UNPINNED: a spring recoils\nVERDICT: REJECT\n")
    (tmp_path / ".tdd" / "issue-12-branch-base").write_text(BASE + "\n")
    extra = extra_code.step(["UNPINNED: a gear meshes"])
    held = extra_code.repairs(extra, ["a gear meshes | criterion 1 asks for it",
                                      "a spring recoils | a written rule asks for it"])
    before = "".join("- [x] %s\n" % step for step in ["a gear turns ⟦criterion 1⟧", extra, *held])
    (wt / ".tdd" / "issue-12.md").write_text(before)
    monkeypatch.delenv("VERI_BRANCH_REPAIRS", raising=False)
    calls = []

    def call(name, *args, **kw):
        calls.append((name.rsplit("/", 1)[-1], args))
        return (1, "", "") if name.endswith("wait-leaf.sh") else (0, "", "")

    monkeypatch.setattr(fused, "launch", lambda *a, **kw: None)
    monkeypatch.setattr(fused, "call", call)
    monkeypatch.setattr(fused, "run_script", lambda *a, **kw: (0, "plan: verify-branch repair step\n", "")
                        if a[:2] == ("git", "log") and BASE + "..HEAD" in a else (0, "", ""))
    code, _, _ = run_cli(verify_branch, ["12"], cwd=str(tmp_path))
    bails = [args[:2] for name, args in calls if name == "bail.sh"]
    assert (code, bails, (wt / ".tdd" / "issue-12.md").read_text()) == (1, [("12", "branch-rejected")], before)
