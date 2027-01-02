"""In-process cases for veri/skill_edit_half.py, the module skill-edit-half.sh is a shim over (PRD 038.4, #4450)."""
import importlib
import os

from skill_edit_half_support import BODY, STEP, _fake_calls, _skill_edit_worktree


def test_run_with_no_argument_prints_its_usage_line_on_stderr_and_exits_2(run_cli):
    skill_edit_half = importlib.import_module("veri.skill_edit_half")

    code, out, err = run_cli(skill_edit_half, [])

    assert (code, out, err.strip()) == (
        2, "", 'usage: skill-edit-half.sh <n> [--change "<change>"]'), (code, out, err)


def test_4450_on_an_open_skill_edit_step_it_first_reads_the_issue_body_into_the_body_file(
        monkeypatch, run_cli, tmp_path):
    """SKH1: the first call is gh api for the issue's .body, its output the step's .tdd/issue-<n>-body."""
    fused = importlib.import_module("veri.fused")
    skill_edit_half = importlib.import_module("veri.skill_edit_half")
    wt = tmp_path / ".tdd" / "wt" / "12"
    (wt / ".tdd").mkdir(parents=True)
    (wt / ".tdd" / "issue-12-preflight").write_text("worktree=%s\nfast_cmd=make unit\n" % wt)
    (wt / ".tdd" / "issue-12.md").write_text("# Plan for #12\n\n- [ ] %s\n" % STEP)
    calls = []

    def fake(name, *args, cwd=None, env=None, **kw):
        calls.append((os.path.basename(name), args))
        return 0, BODY if os.path.basename(name) == "gh" else "", ""

    monkeypatch.setattr(fused, "run_script", fake)

    run_cli(skill_edit_half, ["12"], cwd=str(tmp_path))

    assert calls[:1] == [("git", ("log", "-1", "--format=%H", "--", ".tdd/issue-12.md"))], calls
    assert calls[1:2] == [("gh", ("api", "repos/{owner}/{repo}/issues/12", "-q", ".body"))], calls
    assert (wt / ".tdd" / "issue-12-body").read_text() == BODY


def test_4450_the_detached_start_is_given_skill_edit_step_then_the_body_file_then_the_steps_unit(
        monkeypatch, run_cli, tmp_path):
    """SKH2: detach-command.sh start skill-edit-<n> runs skill-edit-step.sh on the body file and the step's unit."""
    fused = importlib.import_module("veri.fused")
    skill_edit_half = importlib.import_module("veri.skill_edit_half")
    wt = tmp_path / ".tdd" / "wt" / "12"
    (wt / ".tdd").mkdir(parents=True)
    (wt / ".tdd" / "issue-12-preflight").write_text("worktree=%s\nfast_cmd=make unit\n" % wt)
    (wt / ".tdd" / "issue-12.md").write_text(
        "# Plan for #12\n\n- [ ] reword the prompt in `skills/tdd/SKILL.md` ⟦skill-edit⟧ ⟦criterion 1⟧\n")
    calls = []

    def fake(name, *args, cwd=None, env=None, **kw):
        calls.append((os.path.basename(name), args))
        return 0, BODY if os.path.basename(name) == "gh" else "", ""

    monkeypatch.setattr(fused, "run_script", fake)

    run_cli(skill_edit_half, ["12"], cwd=str(tmp_path))

    start = [args for name, args in calls if name == "detach-command.sh" and args[:1] == ("start",)]
    assert len(start) == 1, calls
    _, label, script, body_file, unit = start[0]
    assert (label, os.path.basename(script), body_file, unit) == (
        "skill-edit-12", "skill-edit-step.sh", ".tdd/issue-12-body", "skills/tdd/SKILL.md"), start


def test_4450_after_skill_edit_step_exits_0_it_calls_step_tick_with_n_and_exits_0(
        monkeypatch, run_cli, tmp_path):
    """SKH1, criterion 1: step-tick.sh <n> is called through fused.script() after the detached wait, exit 0."""
    fused = importlib.import_module("veri.fused")
    skill_edit_half = importlib.import_module("veri.skill_edit_half")
    wt = tmp_path / ".tdd" / "wt" / "12"
    (wt / ".tdd").mkdir(parents=True)
    (wt / ".tdd" / "issue-12-preflight").write_text("worktree=%s\nfast_cmd=make unit\n" % wt)
    (wt / ".tdd" / "issue-12.md").write_text(
        "# Plan for #12\n\n- [ ] reword the prompt in `skills/tdd/SKILL.md` ⟦skill-edit⟧ ⟦criterion 1⟧\n")
    calls = []

    def fake(name, *args, cwd=None, env=None, **kw):
        calls.append((os.path.basename(name), args))
        return 0, BODY if os.path.basename(name) == "gh" else "", ""

    monkeypatch.setattr(fused, "run_script", fake)

    code, _, _ = run_cli(skill_edit_half, ["12"], cwd=str(tmp_path))

    assert [c for c in calls if c[0] == "step-tick.sh"] == [("step-tick.sh", ("12",))], calls
    assert calls[-1][0] == "step-tick.sh", calls
    assert code == 0


def test_4450_it_prints_one_line_per_call_it_makes_naming_the_call_and_its_exit_code(
        monkeypatch, run_cli, tmp_path):
    """Criterion 13: stdout holds one line per call, naming it and its exit code, and never a call's own output."""
    fused = importlib.import_module("veri.fused")
    skill_edit_half = importlib.import_module("veri.skill_edit_half")
    wt = tmp_path / ".tdd" / "wt" / "12"
    (wt / ".tdd").mkdir(parents=True)
    (wt / ".tdd" / "issue-12-preflight").write_text("worktree=%s\nfast_cmd=make unit\n" % wt)
    (wt / ".tdd" / "issue-12.md").write_text(
        "# Plan for #12\n\n- [ ] reword the prompt in `skills/tdd/SKILL.md` ⟦skill-edit⟧ ⟦criterion 1⟧\n")

    def fake(name, *args, cwd=None, env=None, **kw):
        base = os.path.basename(name)
        if base == "gh":
            return 0, BODY, ""
        if base == "step-tick.sh":
            return 7, "", ""
        return 0, ("leaf transcript\n" if args[:1] == ("wait",) else ""), ""

    monkeypatch.setattr(fused, "run_script", fake)

    _, out, _ = run_cli(skill_edit_half, ["12"], cwd=str(tmp_path))

    lines = out.splitlines()
    assert [line.rsplit(" exit ", 1)[-1] for line in lines] == ["0", "0", "0", "0", "7"], out
    assert [line.split(" ", 1)[0] for line in lines] == [
        "git", "gh", "detach-command.sh", "detach-command.sh", "step-tick.sh"], out


def test_4450_it_exits_2_before_any_call_when_the_open_step_does_not_carry_the_skill_edit_mark(
        monkeypatch, run_cli, tmp_path):
    """SKH42: an open step without ⟦skill-edit⟧ is refused with exit 2 before gh, skill-edit-step.sh or step-tick.sh."""
    fused = importlib.import_module("veri.fused")
    skill_edit_half = importlib.import_module("veri.skill_edit_half")
    wt = tmp_path / ".tdd" / "wt" / "12"
    (wt / ".tdd").mkdir(parents=True)
    (wt / ".tdd" / "issue-12-preflight").write_text("worktree=%s\nfast_cmd=make unit\n" % wt)
    (wt / ".tdd" / "issue-12.md").write_text(
        "# Plan for #12\n\n- [ ] reword the prompt in `skills/tdd/SKILL.md` ⟦criterion 1⟧\n")
    calls = []

    def fake(name, *args, cwd=None, env=None, **kw):
        calls.append((os.path.basename(name), args))
        return 0, "", ""

    monkeypatch.setattr(fused, "run_script", fake)

    code, _, _ = run_cli(skill_edit_half, ["12"], cwd=str(tmp_path))

    assert (code, calls) == (2, []), (code, calls)


def test_4450_it_exits_2_before_any_call_when_ledger_unit_of_finds_no_unit_in_the_open_skill_edit_step(
        monkeypatch, run_cli, tmp_path):
    """SKH43: an open ⟦skill-edit⟧ step naming no unit is refused with exit 2 before gh, skill-edit-step.sh or step-tick.sh."""
    fused = importlib.import_module("veri.fused")
    skill_edit_half = importlib.import_module("veri.skill_edit_half")
    wt = tmp_path / ".tdd" / "wt" / "12"
    (wt / ".tdd").mkdir(parents=True)
    (wt / ".tdd" / "issue-12-preflight").write_text("worktree=%s\nfast_cmd=make unit\n" % wt)
    (wt / ".tdd" / "issue-12.md").write_text(
        "# Plan for #12\n\n- [ ] reword the prompt ⟦skill-edit⟧ ⟦criterion 1⟧\n")
    calls = []

    def fake(name, *args, cwd=None, env=None, **kw):
        calls.append((os.path.basename(name), args))
        return 0, "", ""

    monkeypatch.setattr(fused, "run_script", fake)

    code, _, _ = run_cli(skill_edit_half, ["12"], cwd=str(tmp_path))

    assert (code, calls) == (2, []), (code, calls)


def test_4450_it_exits_2_before_any_call_on_a_non_numeric_issue_an_unknown_option_or_change_with_no_value(
        monkeypatch, run_cli, tmp_path):
    """SKH42: bad arguments are refused with exit 2 before gh, skill-edit-step.sh or step-tick.sh."""
    fused = importlib.import_module("veri.fused")
    skill_edit_half = importlib.import_module("veri.skill_edit_half")
    for issue in ("12", "abc"):
        wt = tmp_path / ".tdd" / "wt" / issue
        (wt / ".tdd").mkdir(parents=True)
        (wt / ".tdd" / ("issue-%s-preflight" % issue)).write_text("worktree=%s\nfast_cmd=make unit\n" % wt)
        (wt / ".tdd" / ("issue-%s.md" % issue)).write_text(
            "# Plan for #%s\n\n- [ ] reword the prompt in `skills/tdd/SKILL.md` ⟦skill-edit⟧ ⟦criterion 1⟧\n" % issue)
    calls = []

    def fake(name, *args, cwd=None, env=None, **kw):
        calls.append((os.path.basename(name), args))
        return 0, "", ""

    monkeypatch.setattr(fused, "run_script", fake)

    for argv in (["abc"], ["12", "--bogus"], ["12", "--change"]):
        del calls[:]
        code, _, _ = run_cli(skill_edit_half, argv, cwd=str(tmp_path))
        assert (code, calls) == (2, []), (argv, code, calls)


def test_4450_it_exits_2_before_any_call_on_an_unknown_option_given_a_value(monkeypatch, run_cli, tmp_path):
    """SKH42: a three-argument call whose second argument is not --change is refused before any call."""
    fused = importlib.import_module("veri.fused")
    skill_edit_half = importlib.import_module("veri.skill_edit_half")
    wt = tmp_path / ".tdd" / "wt" / "12"
    (wt / ".tdd").mkdir(parents=True)
    (wt / ".tdd" / "issue-12-preflight").write_text("worktree=%s\nfast_cmd=make unit\n" % wt)
    (wt / ".tdd" / "issue-12.md").write_text(
        "# Plan for #12\n\n- [ ] reword the prompt in `skills/tdd/SKILL.md` ⟦skill-edit⟧ ⟦criterion 1⟧\n")
    calls = []

    def fake(name, *args, cwd=None, env=None, **kw):
        calls.append((os.path.basename(name), args))
        return 0, "", ""

    monkeypatch.setattr(fused, "run_script", fake)

    code, _, _ = run_cli(skill_edit_half, ["12", "--bogus", "x"], cwd=str(tmp_path))

    assert (code, calls) == (2, []), (code, calls)


def test_4450_it_exits_2_before_any_call_when_the_preflight_file_or_the_ledger_is_missing(
        monkeypatch, run_cli, tmp_path):
    """SKH42: a missing .tdd/issue-<n>-preflight or ledger is refused with exit 2 before any call."""
    fused = importlib.import_module("veri.fused")
    skill_edit_half = importlib.import_module("veri.skill_edit_half")
    calls = []

    def fake(name, *args, cwd=None, env=None, **kw):
        calls.append((os.path.basename(name), args))
        return 0, "", ""

    monkeypatch.setattr(fused, "run_script", fake)

    for missing in ("preflight", "ledger"):
        wt = tmp_path / missing / ".tdd" / "wt" / "12"
        (wt / ".tdd").mkdir(parents=True)
        if missing != "preflight":
            (wt / ".tdd" / "issue-12-preflight").write_text("worktree=%s\nfast_cmd=make unit\n" % wt)
        if missing != "ledger":
            (wt / ".tdd" / "issue-12.md").write_text(
                "# Plan for #12\n\n- [ ] reword the prompt in `skills/tdd/SKILL.md` ⟦skill-edit⟧ ⟦criterion 1⟧\n")
        del calls[:]
        code, _, _ = run_cli(skill_edit_half, ["12"], cwd=str(tmp_path / missing))
        assert (missing, code, calls) == (missing, 2, []), (missing, code, calls)


def test_4450_it_never_prints_what_skill_edit_step_wrote_to_its_out_file_leaf_output_or_grader_fail_reasons(
        monkeypatch, run_cli, tmp_path):
    """Criterion 13: .tdd/skill-edit-<n>.out's content, a leaf's output or the grader's FAIL reasons, reaches no stream."""
    fused = importlib.import_module("veri.fused")
    skill_edit_half = importlib.import_module("veri.skill_edit_half")
    wt = tmp_path / ".tdd" / "wt" / "12"
    (wt / ".tdd").mkdir(parents=True)
    (wt / ".tdd" / "issue-12-preflight").write_text("worktree=%s\nfast_cmd=make unit\n" % wt)
    (wt / ".tdd" / "issue-12.md").write_text(
        "# Plan for #12\n\n- [ ] reword the prompt in `skills/tdd/SKILL.md` ⟦skill-edit⟧ ⟦criterion 1⟧\n")
    secret = "LEAF-TRANSCRIPT-9d2f GRADER FAIL: row SE1 unmet"
    (wt / ".tdd" / "skill-edit-12.out").write_text(secret + "\n")

    def fake(name, *args, cwd=None, env=None, **kw):
        base = os.path.basename(name)
        if base == "gh":
            return 0, BODY, ""
        return (1, "1", "") if args[:1] == ("wait",) else (0, "", "")

    monkeypatch.setattr(fused, "run_script", fake)

    code, out, err = run_cli(skill_edit_half, ["12"], cwd=str(tmp_path))

    assert code == 1, (code, out, err)
    assert "LEAF-TRANSCRIPT-9d2f" not in out + err and "FAIL" not in out + err, (out, err)


def test_4498_an_open_step_leading_with_the_skill_edit_marker_starts_skill_edit_step_for_its_unit(
        monkeypatch, run_cli, tmp_path):
    """The kind check judges the step's text without its checkbox prefix, so a leading marker is recognised."""
    wt = _skill_edit_worktree(tmp_path)
    (wt / ".tdd" / "issue-12.md").write_text(
        "# Plan for #12\n\n- [ ] ⟦skill-edit⟧ reword the prompt in `skills/tdd/SKILL.md` ⟦criterion 1⟧\n")
    calls = []
    _fake_calls(monkeypatch, calls, [(0, "", "")])

    run_cli(importlib.import_module("veri.skill_edit_half"), ["12"], cwd=str(tmp_path))

    start = [args for name, args in calls if name == "detach-command.sh" and args[:1] == ("start",)]
    assert len(start) == 1, calls
    assert (os.path.basename(start[0][2]), start[0][4]) == ("skill-edit-step.sh", "skills/tdd/SKILL.md"), start


def test_4684_exiting_2_because_the_open_step_is_not_a_skill_edit_step_prints_one_stderr_line_naming_it(
        run_cli, tmp_path):
    skill_edit_half = importlib.import_module("veri.skill_edit_half")
    wt = tmp_path / ".tdd" / "wt" / "12"
    (wt / ".tdd").mkdir(parents=True)
    (wt / ".tdd" / "issue-12-preflight").write_text("worktree=%s\nfast_cmd=make unit\n" % wt)
    step = "reword the prompt in `skills/tdd/SKILL.md` ⟦criterion 1⟧"
    (wt / ".tdd" / "issue-12.md").write_text("# Plan for #12\n\n- [ ] %s\n" % step)

    code, _, err = run_cli(skill_edit_half, ["12"], cwd=str(tmp_path))

    assert code == 2 and len(err.strip().splitlines()) == 1 and step in err, (code, err)
