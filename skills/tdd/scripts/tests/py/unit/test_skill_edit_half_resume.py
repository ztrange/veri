"""In-process cases for veri/skill_edit_half.py called again: the wait record, a graded commit, a leftover exit file."""
import importlib
import os

from skill_edit_half_support import BODY, _fake_calls, _skill_edit_worktree


def test_4450_a_graded_commit_after_the_ledger_calls_step_tick_directly(
        monkeypatch, run_cli, tmp_path):
    """SKH6, SKH38: a `docs: requirements for <unit>, graded` commit after the ledger's last commit skips gh and the step."""
    fused = importlib.import_module("veri.fused")
    skill_edit_half = importlib.import_module("veri.skill_edit_half")
    wt = tmp_path / ".tdd" / "wt" / "12"
    (wt / ".tdd").mkdir(parents=True)
    (wt / ".tdd" / "issue-12-preflight").write_text("worktree=%s\nfast_cmd=make unit\n" % wt)
    (wt / ".tdd" / "issue-12.md").write_text(
        "# Plan for #12\n\n- [ ] reword the prompt in `skills/tdd/SKILL.md` ⟦skill-edit⟧ ⟦criterion 1⟧\n")
    calls = []
    graded = "docs: requirements for skills/tdd/SKILL.md, graded"

    def fake(name, *args, cwd=None, env=None, **kw):
        base = os.path.basename(name)
        calls.append((base, args))
        if base == "git" and args[:1] == ("log",):
            if "--" in args and ".tdd/issue-12.md" in args:
                return 0, "aaaaaaa\n", ""
            return 0, "bbbbbbb %s\n%s\n" % (graded, graded), ""
        return 0, BODY if base == "gh" else "", ""

    monkeypatch.setattr(fused, "run_script", fake)

    code, _, _ = run_cli(skill_edit_half, ["12"], cwd=str(tmp_path))

    names = [c[0] for c in calls]
    assert (code, "gh" in names, [c for c in calls if c[0] == "detach-command.sh"],
            [c for c in calls if c[0] == "step-tick.sh"]) == (0, False, [], [("step-tick.sh", ("12",))]), calls


def test_4450_a_graded_commit_at_or_before_the_ledgers_last_commit_runs_the_step_from_its_start(
        monkeypatch, run_cli, tmp_path):
    """SKH6, SKH38: a graded commit not after the ledger's last commit does not skip gh and the step."""
    fused = importlib.import_module("veri.fused")
    skill_edit_half = importlib.import_module("veri.skill_edit_half")
    wt = tmp_path / ".tdd" / "wt" / "12"
    (wt / ".tdd").mkdir(parents=True)
    (wt / ".tdd" / "issue-12-preflight").write_text("worktree=%s\nfast_cmd=make unit\n" % wt)
    (wt / ".tdd" / "issue-12.md").write_text(
        "# Plan for #12\n\n- [ ] reword the prompt in `skills/tdd/SKILL.md` ⟦skill-edit⟧ ⟦criterion 1⟧\n")
    calls = []
    graded = "docs: requirements for skills/tdd/SKILL.md, graded"

    def fake(name, *args, cwd=None, env=None, **kw):
        base = os.path.basename(name)
        calls.append((base, args))
        if base == "git" and args[:1] == ("log",):
            if "--" in args and ".tdd/issue-12.md" in args:
                return 0, "aaaaaaa\n", ""
            if any(a.startswith("aaaaaaa..") for a in args):
                return 0, "", ""
            return 0, "%s\n" % graded, ""
        return 0, BODY if base == "gh" else "", ""

    monkeypatch.setattr(fused, "run_script", fake)

    code, _, _ = run_cli(skill_edit_half, ["12"], cwd=str(tmp_path))

    names = [c[0] for c in calls]
    assert (code, "gh" in names, [c[1][:2] for c in calls if c[0] == "detach-command.sh"],
            [c for c in calls if c[0] == "step-tick.sh"]) == (
        0, True, [("start", "skill-edit-12"), ("wait", "skill-edit-12")],
        [("step-tick.sh", ("12",))]), calls


def test_4450_a_run_out_slice_leaves_the_wait_record_so_the_next_call_starts_no_second_author(
        monkeypatch, run_cli, tmp_path):
    """SKH33, SKH34: the first call's run-out slice saves the wait record itself, so a second call by the same
    conductor makes no gh api call and starts no second skill-edit-step.sh."""
    skill_edit_half = importlib.import_module("veri.skill_edit_half")
    _skill_edit_worktree(tmp_path)
    calls = []
    _fake_calls(monkeypatch, calls, [(3, "", ""), (3, "", "")])

    first, _, _ = run_cli(skill_edit_half, ["12"], cwd=str(tmp_path))
    del calls[:]
    second, _, _ = run_cli(skill_edit_half, ["12"], cwd=str(tmp_path))

    assert (first, second, calls) == (3, 3, [("detach-command.sh", ("wait", "skill-edit-12"))]), calls


def test_4450_a_finished_author_removes_the_wait_record_so_the_next_step_starts_its_own_author(
        monkeypatch, run_cli, tmp_path):
    """SKH34: the wait record lives only while the author runs; once its wait answers, the next call starts afresh."""
    skill_edit_half = importlib.import_module("veri.skill_edit_half")
    wt = _skill_edit_worktree(tmp_path)
    calls = []
    _fake_calls(monkeypatch, calls, [(3, "", ""), (0, "", ""), (0, "", "")])

    run_cli(skill_edit_half, ["12"], cwd=str(tmp_path))
    run_cli(skill_edit_half, ["12"], cwd=str(tmp_path))
    del calls[:]
    code, _, _ = run_cli(skill_edit_half, ["12"], cwd=str(tmp_path))

    starts = [c for c in calls if c[0] == "detach-command.sh" and c[1][:1] == ("start",)]
    assert (code, len(starts), (wt / ".tdd" / "issue-12-skill-edit-half-wait").exists()) == (0, 1, False), calls


def test_4685_a_resumed_run_does_not_take_a_previous_runs_leftover_exit_file_as_its_author_answer(
        monkeypatch, run_cli, tmp_path):
    """A dead run's .exit (3), .out, .pid and wait record: the resumed conductor launches the author or exits 2, ticking nothing."""
    fused = importlib.import_module("veri.fused")
    skill_edit_half = importlib.import_module("veri.skill_edit_half")
    wt = tmp_path / ".tdd" / "wt" / "12"
    (wt / ".tdd").mkdir(parents=True)
    (wt / ".tdd" / "issue-12-preflight").write_text("worktree=%s\nfast_cmd=make unit\n" % wt)
    (wt / ".tdd" / "issue-12.md").write_text(
        "# Plan for #12\n\n- [ ] reword the prompt in `skills/tdd/SKILL.md` ⟦skill-edit⟧ ⟦criterion 1⟧\n")
    (wt / ".tdd" / "conductor.pid").write_text("4242\n1700000000\n")
    fused.save_wait(str(wt), "12", "skill-edit-half", "skill-edit-12", {})
    (wt / ".tdd" / "conductor.pid").write_text("9999\n1800000000\n")
    exit_file = wt / ".tdd" / "skill-edit-12.exit"
    exit_file.write_text("3")
    (wt / ".tdd" / "skill-edit-12.out").write_text("old\n")
    (wt / ".tdd" / "skill-edit-12.pid").write_text("1\n")
    calls = []

    def fake(name, *args, cwd=None, env=None, **kw):
        base = os.path.basename(name)
        calls.append((base, args[:2]))
        if base == "detach-command.sh" and args[:1] == ("start",):
            exit_file.unlink(missing_ok=True)
        if base == "detach-command.sh" and args[:1] == ("wait",):
            return (1, "3\n", "") if exit_file.exists() else (3, "", "")
        return 0, BODY if base == "gh" else "", ""

    monkeypatch.setattr(fused, "run_script", fake)

    code, _, _ = run_cli(skill_edit_half, ["12"], cwd=str(tmp_path))

    detached = [c[1][0] for c in calls if c[0] == "detach-command.sh"]
    ticked = [c for c in calls if c[0] == "step-tick.sh"]
    assert detached[:1] == ["start"], (code, calls)
    assert not ticked, (code, calls)
