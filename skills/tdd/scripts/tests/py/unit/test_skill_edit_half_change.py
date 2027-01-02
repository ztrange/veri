"""In-process cases for the --added and --change veri/skill_edit_half.py passes to skill-edit-step (#4450, #6527)."""
import importlib
import os

from skill_edit_half_support import BODY, _fake_calls, _skill_edit_worktree


def test_4450_on_a_step_carrying_added_it_passes_added_and_the_step_first_to_skill_edit_step(
        monkeypatch, run_cli, tmp_path):
    """Criterion 1: --added "<step>" is the first argument skill-edit-step.sh gets when the line carries ⟦added⟧."""
    fused = importlib.import_module("veri.fused")
    skill_edit_half = importlib.import_module("veri.skill_edit_half")
    wt = tmp_path / ".tdd" / "wt" / "12"
    (wt / ".tdd").mkdir(parents=True)
    (wt / ".tdd" / "issue-12-preflight").write_text("worktree=%s\nfast_cmd=make unit\n" % wt)
    (wt / ".tdd" / "issue-12.md").write_text(
        "# Plan for #12\n\n- [ ] reword the prompt in `skills/tdd/SKILL.md` ⟦skill-edit⟧ ⟦added⟧\n")
    calls = []

    def fake(name, *args, cwd=None, env=None, **kw):
        calls.append((os.path.basename(name), args))
        return 0, BODY if os.path.basename(name) == "gh" else "", ""

    monkeypatch.setattr(fused, "run_script", fake)

    run_cli(skill_edit_half, ["12"], cwd=str(tmp_path))

    start = [args for name, args in calls if name == "detach-command.sh" and args[:1] == ("start",)]
    assert len(start) == 1, calls
    passed = start[0][3:]
    assert passed[:2] == ("--added", "reword the prompt in `skills/tdd/SKILL.md` ⟦skill-edit⟧ ⟦added⟧"), start


def test_4450_given_change_it_passes_change_after_added_and_before_the_body_file(
        monkeypatch, run_cli, tmp_path):
    """Criterion 1: --change "<change>" follows --added "<step>" and precedes the issue body file."""
    fused = importlib.import_module("veri.fused")
    skill_edit_half = importlib.import_module("veri.skill_edit_half")
    wt = tmp_path / ".tdd" / "wt" / "12"
    (wt / ".tdd").mkdir(parents=True)
    (wt / ".tdd" / "issue-12-preflight").write_text("worktree=%s\nfast_cmd=make unit\n" % wt)
    (wt / ".tdd" / "issue-12.md").write_text(
        "# Plan for #12\n\n- [ ] reword the prompt in `skills/tdd/SKILL.md` ⟦skill-edit⟧ ⟦added⟧\n")
    calls = []

    def fake(name, *args, cwd=None, env=None, **kw):
        calls.append((os.path.basename(name), args))
        return 0, BODY if os.path.basename(name) == "gh" else "", ""

    monkeypatch.setattr(fused, "run_script", fake)

    run_cli(skill_edit_half, ["12", "--change", "tighten the wording"], cwd=str(tmp_path))

    start = [args for name, args in calls if name == "detach-command.sh" and args[:1] == ("start",)]
    assert len(start) == 1, calls
    passed = start[0][3:]
    assert passed[0] == "--added", start
    assert passed[2:5] == ("--change", "tighten the wording", ".tdd/issue-12-body"), start


def test_6527_given_no_change_it_passes_the_steps_change_text_without_its_marks_after_added_and_before_scope(
        monkeypatch, run_cli, tmp_path):
    wt = _skill_edit_worktree(tmp_path)
    step = ("reword `skills/tdd/SKILL.md` beside `BUDGETS`; change: drop the second sentence "
            "⟦skill-edit⟧ ⟦added⟧ ⟦criterion 1⟧")
    (wt / ".tdd" / "issue-12.md").write_text("# Plan for #12\n\n- [ ] %s\n" % step)
    calls = []
    _fake_calls(monkeypatch, calls, [(0, "", "")])

    run_cli(importlib.import_module("veri.skill_edit_half"), ["12"], cwd=str(tmp_path))

    start = [args for name, args in calls if name == "detach-command.sh" and args[:1] == ("start",)]
    assert len(start) == 1, calls
    assert start[0][3:] == ("--added", step, "--change", "drop the second sentence", "--scope", "BUDGETS",
                            ".tdd/issue-12-body", "skills/tdd/SKILL.md"), start


def test_6527_given_a_typed_change_on_a_step_holding_change_text_it_passes_one_change_the_typed_one(
        monkeypatch, run_cli, tmp_path):
    wt = _skill_edit_worktree(tmp_path)
    (wt / ".tdd" / "issue-12.md").write_text(
        "# Plan for #12\n\n- [ ] reword `skills/tdd/SKILL.md`; change: drop the second sentence "
        "⟦skill-edit⟧ ⟦criterion 1⟧\n")
    calls = []
    _fake_calls(monkeypatch, calls, [(0, "", "")])

    run_cli(importlib.import_module("veri.skill_edit_half"), ["12", "--change", "tighten the wording"],
            cwd=str(tmp_path))

    start = [args for name, args in calls if name == "detach-command.sh" and args[:1] == ("start",)]
    assert len(start) == 1, calls
    assert start[0][3:] == ("--change", "tighten the wording", ".tdd/issue-12-body", "skills/tdd/SKILL.md"), start


def test_6527_given_no_change_on_a_reopened_step_it_passes_the_text_it_was_reopened_with(
        monkeypatch, run_cli, tmp_path):
    wt = _skill_edit_worktree(tmp_path)
    ledger_file = wt / ".tdd" / "issue-12.md"
    ledger_file.write_text("# Plan for #12\n\n- [x] reword `skills/tdd/SKILL.md` ⟦skill-edit⟧ ⟦criterion 1⟧\n")
    reopened = run_cli(importlib.import_module("veri.ledger_growth"),
                       ["reopen", str(ledger_file), "reword", "drop the second sentence"])[0]
    step = ledger_file.read_text().splitlines()[-1].removeprefix("- [ ] ")
    calls = []
    _fake_calls(monkeypatch, calls, [(0, "", "")])

    run_cli(importlib.import_module("veri.skill_edit_half"), ["12"], cwd=str(tmp_path))

    start = [args for name, args in calls if name == "detach-command.sh" and args[:1] == ("start",)]
    assert (reopened, len(start)) == (0, 1), calls
    assert start[0][3:] == ("--added", step, "--change", "drop the second sentence",
                            ".tdd/issue-12-body", "skills/tdd/SKILL.md"), start


def test_6527_given_no_change_on_a_reopened_step_holding_an_earlier_change_it_passes_only_the_reopened_text(
        monkeypatch, run_cli, tmp_path):
    wt = _skill_edit_worktree(tmp_path)
    ledger_file = wt / ".tdd" / "issue-12.md"
    ledger_file.write_text("# Plan for #12\n\n- [x] reword `skills/tdd/SKILL.md`; change: drop the second sentence "
                           "⟦skill-edit⟧ ⟦criterion 1⟧\n")
    reopened = run_cli(importlib.import_module("veri.ledger_growth"),
                       ["reopen", str(ledger_file), "reword", "tighten the wording"])[0]
    step = ledger_file.read_text().splitlines()[-1].removeprefix("- [ ] ")
    calls = []
    _fake_calls(monkeypatch, calls, [(0, "", "")])

    run_cli(importlib.import_module("veri.skill_edit_half"), ["12"], cwd=str(tmp_path))

    start = [args for name, args in calls if name == "detach-command.sh" and args[:1] == ("start",)]
    assert (reopened, len(start)) == (0, 1), calls
    assert start[0][3:] == ("--added", step, "--change", "tighten the wording",
                            ".tdd/issue-12-body", "skills/tdd/SKILL.md"), start


def test_6527_given_no_change_it_passes_whole_a_change_text_that_quotes_change_in_a_backticked_span(
        monkeypatch, run_cli, tmp_path):
    wt = _skill_edit_worktree(tmp_path)
    text = "state the form as `; change: <text>` ahead of its marks"
    (wt / ".tdd" / "issue-12.md").write_text(
        "# Plan for #12\n\n- [ ] reword `skills/tdd/SKILL.md`; change: %s ⟦skill-edit⟧ ⟦criterion 1⟧\n" % text)
    calls = []
    _fake_calls(monkeypatch, calls, [(0, "", "")])

    run_cli(importlib.import_module("veri.skill_edit_half"), ["12"], cwd=str(tmp_path))

    start = [args for name, args in calls if name == "detach-command.sh" and args[:1] == ("start",)]
    assert len(start) == 1, calls
    passed = start[0][3:]
    assert passed[passed.index("--change") + 1] == text, start
