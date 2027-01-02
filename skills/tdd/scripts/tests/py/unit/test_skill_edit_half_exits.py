"""In-process cases for veri/skill_edit_half.py's exit on each answer of skill-edit-step, its wait and gh (#4450)."""
import importlib
import os

from skill_edit_half_support import BODY, _fake_calls, _skill_edit_worktree


def test_4450_when_the_detached_wait_slice_runs_out_it_exits_3_and_calls_no_step_tick(
        monkeypatch, run_cli, tmp_path):
    """SKH33: detach-command.sh wait exiting 3 (its slice ran out) is the stage's exit 3, before step-tick.sh."""
    fused = importlib.import_module("veri.fused")
    skill_edit_half = importlib.import_module("veri.skill_edit_half")
    wt = tmp_path / ".tdd" / "wt" / "12"
    (wt / ".tdd").mkdir(parents=True)
    (wt / ".tdd" / "issue-12-preflight").write_text("worktree=%s\nfast_cmd=make unit\n" % wt)
    (wt / ".tdd" / "issue-12.md").write_text(
        "# Plan for #12\n\n- [ ] reword the prompt in `skills/tdd/SKILL.md` ⟦skill-edit⟧ ⟦criterion 1⟧\n")
    calls = []

    def fake(name, *args, cwd=None, env=None, **kw):
        base = os.path.basename(name)
        calls.append((base, args))
        if base == "detach-command.sh" and args[:1] == ("wait",):
            return 3, "", ""
        return 0, BODY if base == "gh" else "", ""

    monkeypatch.setattr(fused, "run_script", fake)

    code, _, _ = run_cli(skill_edit_half, ["12"], cwd=str(tmp_path))

    assert (code, [c for c in calls if c[0] == "step-tick.sh"]) == (3, []), calls


def test_4450_when_skill_edit_step_exits_3_it_calls_step_tick_as_on_exit_0_and_does_not_exit_3(
        monkeypatch, run_cli, tmp_path):
    """SKH3: skill-edit-step.sh's exit 3 (wait reports exit 1, printing 3) is ticked as on 0, not the stage's exit 3."""
    fused = importlib.import_module("veri.fused")
    skill_edit_half = importlib.import_module("veri.skill_edit_half")
    wt = tmp_path / ".tdd" / "wt" / "12"
    (wt / ".tdd").mkdir(parents=True)
    (wt / ".tdd" / "issue-12-preflight").write_text("worktree=%s\nfast_cmd=make unit\n" % wt)
    (wt / ".tdd" / "issue-12.md").write_text(
        "# Plan for #12\n\n- [ ] reword the prompt in `skills/tdd/SKILL.md` ⟦skill-edit⟧ ⟦criterion 1⟧\n")
    calls = []

    def fake(name, *args, cwd=None, env=None, **kw):
        base = os.path.basename(name)
        calls.append((base, args))
        if base == "detach-command.sh" and args[:1] == ("wait",):
            return 1, "3\n", ""
        return 0, BODY if base == "gh" else "", ""

    monkeypatch.setattr(fused, "run_script", fake)

    code, _, _ = run_cli(skill_edit_half, ["12"], cwd=str(tmp_path))

    assert (code, [c for c in calls if c[0] == "step-tick.sh"]) == (0, [("step-tick.sh", ("12",))]), (code, calls)


def test_4450_skill_edit_step_exit_1_stops_with_1_before_step_tick(
        monkeypatch, run_cli, tmp_path):
    """SKH7: skill-edit-step.sh's exit 1 (wait reports exit 1, printing 1) stops the stage with 1, before step-tick.sh."""
    fused = importlib.import_module("veri.fused")
    skill_edit_half = importlib.import_module("veri.skill_edit_half")
    wt = tmp_path / ".tdd" / "wt" / "12"
    (wt / ".tdd").mkdir(parents=True)
    (wt / ".tdd" / "issue-12-preflight").write_text("worktree=%s\nfast_cmd=make unit\n" % wt)
    (wt / ".tdd" / "issue-12.md").write_text(
        "# Plan for #12\n\n- [ ] reword the prompt in `skills/tdd/SKILL.md` ⟦skill-edit⟧ ⟦criterion 1⟧\n")
    calls = []

    def fake(name, *args, cwd=None, env=None, **kw):
        base = os.path.basename(name)
        calls.append((base, args))
        if base == "detach-command.sh" and args[:1] == ("wait",):
            return 1, "1\n", ""
        return 0, BODY if base == "gh" else "", ""

    monkeypatch.setattr(fused, "run_script", fake)

    code, _, _ = run_cli(skill_edit_half, ["12"], cwd=str(tmp_path))

    starts = [c for c in calls if c[0] == "detach-command.sh" and c[1][:1] == ("start",)]
    ticks = [c for c in calls if c[0] == "step-tick.sh"]
    assert (code, len(starts), len(ticks)) == (1, 1, 0), (code, calls)


def test_4450_skill_edit_step_exit_2_stops_with_2_before_step_tick(
        monkeypatch, run_cli, tmp_path):
    """SKH16: skill-edit-step.sh's exit 2 (wait reports exit 1, printing 2) stops the stage with 2, before step-tick.sh:
    no step-tick.sh call and the ledger left unticked (#4682 criterion 2)."""
    fused = importlib.import_module("veri.fused")
    skill_edit_half = importlib.import_module("veri.skill_edit_half")
    wt = tmp_path / ".tdd" / "wt" / "12"
    (wt / ".tdd").mkdir(parents=True)
    (wt / ".tdd" / "issue-12-preflight").write_text("worktree=%s\nfast_cmd=make unit\n" % wt)
    (wt / ".tdd" / "issue-12.md").write_text(
        "# Plan for #12\n\n- [ ] reword the prompt in `skills/tdd/SKILL.md` ⟦skill-edit⟧ ⟦criterion 1⟧\n")
    calls = []

    def fake(name, *args, cwd=None, env=None, **kw):
        base = os.path.basename(name)
        calls.append((base, args))
        if base == "detach-command.sh" and args[:1] == ("wait",):
            return 1, "2\n", ""
        return 0, BODY if base == "gh" else "", ""

    monkeypatch.setattr(fused, "run_script", fake)

    ledger_before = (wt / ".tdd" / "issue-12.md").read_text()

    code, _, _ = run_cli(skill_edit_half, ["12"], cwd=str(tmp_path))

    assert (code, [c[0] for c in calls if c[0] in ("step-tick.sh", "skill-edit-step.sh")]) == (2, []), (code, calls)
    assert [c for c in calls if c[0] == "step-tick.sh"] == [], calls
    assert (wt / ".tdd" / "issue-12.md").read_text() == ledger_before


def test_4450_an_author_killed_with_137_exits_2_and_ticks_nothing(monkeypatch, run_cli, tmp_path):
    """SKH3, SKH7: only skill-edit-step.sh's 0 or 3 ticks; a killed author (wait exit 1 printing 137) obtained no
    answer, so the stage exits 2 before step-tick.sh."""
    skill_edit_half = importlib.import_module("veri.skill_edit_half")
    _skill_edit_worktree(tmp_path)
    calls = []
    _fake_calls(monkeypatch, calls, [(1, "137\n", "")])

    code, _, _ = run_cli(skill_edit_half, ["12"], cwd=str(tmp_path))

    assert (code, [c for c in calls if c[0] == "step-tick.sh"]) == (2, []), (code, calls)


def test_4450_a_wait_that_obtained_no_answer_exits_2_and_ticks_nothing(monkeypatch, run_cli, tmp_path):
    """SKH16: detach-command.sh wait's own exit 2 (the author died with no exit file, or a `now` stop) is the
    stage's exit 2, before step-tick.sh."""
    skill_edit_half = importlib.import_module("veri.skill_edit_half")
    _skill_edit_worktree(tmp_path)
    calls = []
    _fake_calls(monkeypatch, calls, [(2, "", "")])

    code, _, _ = run_cli(skill_edit_half, ["12"], cwd=str(tmp_path))

    assert (code, [c for c in calls if c[0] == "step-tick.sh"]) == (2, []), (code, calls)


def test_4450_a_failing_gh_api_exits_2_keeping_the_body_file_and_starting_no_author(monkeypatch, run_cli, tmp_path):
    """gh's own failure obtained no body: exit 2 before skill-edit-step.sh, never an empty .tdd/issue-<n>-body."""
    fused = importlib.import_module("veri.fused")
    skill_edit_half = importlib.import_module("veri.skill_edit_half")
    wt = _skill_edit_worktree(tmp_path)
    (wt / ".tdd" / "issue-12-body").write_text(BODY)
    calls = []

    def fake(name, *args, cwd=None, env=None, **kw):
        base = os.path.basename(name)
        calls.append((base, args))
        return (1, "", "") if base in ("git", "gh") else (0, "", "")

    monkeypatch.setattr(fused, "run_script", fake)

    code, _, _ = run_cli(skill_edit_half, ["12"], cwd=str(tmp_path))

    assert (code, (wt / ".tdd" / "issue-12-body").read_text(), [c[0] for c in calls if c[0] != "git"]) == (
        2, BODY, ["gh"]), calls
