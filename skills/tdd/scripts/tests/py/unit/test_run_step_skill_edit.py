"""In-process cases for veri/run_step.py: a skill-edit step and its half's exits (#4450)."""
import importlib
import os
import types

import pytest
from run_step_support import LEDGER, SKILL_EDIT_STEP, STEP, make_step


@pytest.fixture
def step(monkeypatch, run_cli, tmp_path):
    return make_step(monkeypatch, run_cli, tmp_path)


def test_4450_a_skill_edit_step_runs_skill_edit_half_as_its_one_stage_never_passing_change(step):
    code, out, err, stages = step(ledger=LEDGER % SKILL_EDIT_STEP,
                                  answers={"skill-edit-half.sh": (0, "step-tick.sh 12 exit 0\nnext=cycle\n")})

    assert (code, [(c[0], c[1]) for c in stages.calls], out.splitlines()[-1]) == (
        0, [("skill-edit-half.sh", ("12",))], "next=cycle"), err


def test_4450_hand_skill_edit_half_stops_before_it_on_a_skill_edit_step_never_calling_it(step):
    code, out, err, stages = step(ledger=LEDGER % SKILL_EDIT_STEP, argv=("12", "--hand", "skill-edit-half"))

    assert (code, stages.names(), out.splitlines()[-1]) == (
        1, [], "seam=skill-edit-half code=1 reason=hand next=SKILL-EDIT.md#The skill-edit step"), err


def test_4450_from_skill_edit_half_on_a_skill_edit_step_starts_at_it_and_calls_it(step):
    code, out, err, stages = step(ledger=LEDGER % SKILL_EDIT_STEP, argv=("12", "--from", "skill-edit-half"),
                                  answers={"skill-edit-half.sh": (0, "step-tick.sh 12 exit 0\nnext=cycle\n")})

    assert (code, [(c[0], c[1]) for c in stages.calls], out.splitlines()[-1]) == (
        0, [("skill-edit-half.sh", ("12",))], "next=cycle"), err


def test_4450_a_skill_edit_half_exit_1_ends_on_its_seam_exiting_1_and_calling_no_revise(step):
    code, out, err, stages = step(ledger=LEDGER % SKILL_EDIT_STEP,
                                  answers={"skill-edit-half.sh": (1, "skill-edit-step.sh exit 1\n")})

    assert (code, stages.names(), out.splitlines()[-1]) == (
        1, ["skill-edit-half.sh"], "seam=skill-edit-half code=1 next=SKILL-EDIT.md#The skill-edit step"), err


def out_line_then_seam(out, refusal):
    """(whether the line before the last starts `out=.tdd/skill-edit-12.out refusal=<refusal>` and ends there or goes
    on after a space, the last line): a further field may follow `refusal=`."""
    *_, line, seam = out.splitlines()
    head = "out=.tdd/skill-edit-12.out refusal=" + refusal
    return line == head or line.startswith(head + " "), seam


def test_4450_a_skill_edit_half_exit_2_names_its_out_file_with_refusal_yes_on_the_line_before_its_seam(step):
    (step.wt / ".tdd" / "skill-edit-12.out").write_text(
        "Requirements heading names no existing unit: skills/tdd/NOPE.md\n")

    code, out, err, stages = step(ledger=LEDGER % SKILL_EDIT_STEP,
                                  answers={"skill-edit-half.sh": (2, "stopped at 2 skill-edit-step.sh exit 2\n")})

    assert (code, *out_line_then_seam(out, "yes")) == (
        2, True, "seam=skill-edit-half code=2 next=SKILL-EDIT.md#The skill-edit step"), err


def test_5439_a_skill_edit_half_exit_2_with_an_out_file_holding_a_safeguard_stop_line_prints_safeguard_yes(step):
    (step.wt / ".tdd" / "skill-edit-12.out").write_text(
        "grade-prose.sh: safeguard stop: a model safeguard stopped the grader's reply\n")

    code, out, err, stages = step(ledger=LEDGER % SKILL_EDIT_STEP,
                                  answers={"skill-edit-half.sh": (2, "stopped at 2 skill-edit-step.sh exit 2\n")})

    assert (code, out.splitlines()[-2:]) == (
        2, ["out=.tdd/skill-edit-12.out refusal=no safeguard=yes",
            "seam=skill-edit-half code=2 next=SKILL-EDIT.md#The skill-edit step"]), err


@pytest.mark.parametrize("held", [None, "author notes\nnot a grade-prose.sh: safeguard stop: line\n"])
def test_5439_a_skill_edit_half_exit_2_with_no_safeguard_stop_line_in_its_out_file_ends_the_out_line_with_safeguard_no(
        step, held):
    if held is not None:
        (step.wt / ".tdd" / "skill-edit-12.out").write_text(held)

    code, out, err, stages = step(ledger=LEDGER % SKILL_EDIT_STEP,
                                  answers={"skill-edit-half.sh": (2, "stopped at 2 skill-edit-step.sh exit 2\n")})

    assert (code, out.splitlines()[-2:]) == (
        2, ["out=.tdd/skill-edit-12.out refusal=no safeguard=no",
            "seam=skill-edit-half code=2 next=SKILL-EDIT.md#The skill-edit step"]), err


def test_4450_a_skill_edit_half_exit_2_with_an_out_file_holding_no_refusal_line_prints_refusal_no(step):
    (step.wt / ".tdd" / "skill-edit-12.out").write_text("author notes\nnot a Requirements heading names no existing unit: x\n")

    code, out, err, stages = step(ledger=LEDGER % SKILL_EDIT_STEP,
                                  answers={"skill-edit-half.sh": (2, "stopped at 2 skill-edit-step.sh exit 2\n")})

    assert (code, *out_line_then_seam(out, "no")) == (
        2, True, "seam=skill-edit-half code=2 next=SKILL-EDIT.md#The skill-edit step"), err


def test_4450_a_skill_edit_half_exit_2_with_an_out_file_holding_another_requirements_refusal_prints_refusal_yes(step):
    (step.wt / ".tdd" / "skill-edit-12.out").write_text("a ## Requirements row is under no ### unit heading\n")

    code, out, err, stages = step(ledger=LEDGER % SKILL_EDIT_STEP,
                                  answers={"skill-edit-half.sh": (2, "stopped at 2 skill-edit-step.sh exit 2\n")})

    assert (code, *out_line_then_seam(out, "yes")) == (
        2, True, "seam=skill-edit-half code=2 next=SKILL-EDIT.md#The skill-edit step"), err


@pytest.mark.parametrize("refusal", [
    "rows for skills/tdd/SKILL.md are not under ## Requirements",
    "## Requirements has no ### heading for unit: skills/tdd/SKILL.md",
    "## Requirements table for skills/tdd/SKILL.md lacks its header: | ID |",
])
def test_4450_a_skill_edit_half_exit_2_with_an_out_file_holding_a_remaining_requirements_refusal_prints_refusal_yes(step, refusal):
    (step.wt / ".tdd" / "skill-edit-12.out").write_text(refusal + "\n")

    code, out, err, stages = step(ledger=LEDGER % SKILL_EDIT_STEP,
                                  answers={"skill-edit-half.sh": (2, "stopped at 2 skill-edit-step.sh exit 2\n")})

    assert (code, *out_line_then_seam(out, "yes")) == (
        2, True, "seam=skill-edit-half code=2 next=SKILL-EDIT.md#The skill-edit step"), err


@pytest.mark.parametrize("refusal", [
    "Requirement row SC1 splits into 4 cells, not ID, Requirement and Why: escape an unescaped | as \\|",
    "Requirement row SC1 splits into 2 cells, not ID, Requirement and Why",
    "Requirement row SC2<reword> states the full text the unit already holds under SC1",
])
def test_4752_a_skill_edit_half_exit_2_with_an_out_file_holding_a_requirement_row_refusal_prints_refusal_yes(step, refusal):
    (step.wt / ".tdd" / "skill-edit-12.out").write_text(refusal + "\n")

    code, out, err, stages = step(ledger=LEDGER % SKILL_EDIT_STEP,
                                  answers={"skill-edit-half.sh": (2, "stopped at 2 skill-edit-step.sh exit 2\n")})

    assert (code, *out_line_then_seam(out, "yes")) == (
        2, True, "seam=skill-edit-half code=2 next=SKILL-EDIT.md#The skill-edit step"), err


@pytest.mark.parametrize("refusal", [
    "Requirement row ID is none of <prefix><digits>, <prefix><next> or <prefix><digits><letters><reword>: SC-1",
    "Requirement rows resolve to the same ID twice: SC1",
    "Requirement row ID already held with different text: SC1 (existing: a | b) (incoming: c | d)",
    "VERI_SKILL_EDIT_BUDGET must be a whole number >= 1: 0",
    "added step names a unit no requirements list claims, so nothing would change: reword the rows of `unit.md`",
    "added step graded PASS before any author ran, so no prose would change: reword the rows of `unit.md`",
    "Requirement row ID new to the unit but already held by another section: SC12 (section: skills/tdd/SKILL.md)",
])
def test_4839_a_skill_edit_half_exit_2_with_an_out_file_holding_a_prefixed_skill_edit_step_refusal_prints_refusal_yes(step, refusal):
    (step.wt / ".tdd" / "skill-edit-12.out").write_text(refusal + "\n")

    code, out, err, stages = step(ledger=LEDGER % SKILL_EDIT_STEP,
                                  answers={"skill-edit-half.sh": (2, "stopped at 2 skill-edit-step.sh exit 2\n")})

    assert (code, *out_line_then_seam(out, "yes")) == (
        2, True, "seam=skill-edit-half code=2 next=SKILL-EDIT.md#The skill-edit step"), err


@pytest.mark.parametrize("held, refusal", [
    ("skill-edit-step.sh: stray path: stray.txt\n", "yes"),
    ('Traceback (most recent call last):\n  File "/x/veri/skill_edit_step.py", line 1, in <module>\n', "no"),
    ("fatal: not a git repository (or any of the parent directories): .git\n", "no"),
    ("stray.txt\nsub/stray.md\n", "no"),
])
def test_4839_a_skill_edit_half_exit_2_reads_refusal_yes_only_for_the_prefixed_stray_path_line(step, held, refusal):
    (step.wt / ".tdd" / "skill-edit-12.out").write_text(held)

    code, out, err, stages = step(ledger=LEDGER % SKILL_EDIT_STEP,
                                  answers={"skill-edit-half.sh": (2, "stopped at 2 skill-edit-step.sh exit 2\n")})

    assert (code, out_line_then_seam(out, refusal)[0]) == (2, True), err


def test_4450_a_skill_edit_half_exit_2_with_an_out_file_holding_a_guard_refusal_line_prints_refusal_yes(step):
    (step.wt / ".tdd" / "skill-edit-12.out").write_text("skill-edit-guard.sh: refusing to edit skills/tdd/SKILL.md\n")

    code, out, err, stages = step(ledger=LEDGER % SKILL_EDIT_STEP,
                                  answers={"skill-edit-half.sh": (2, "stopped at 2 skill-edit-step.sh exit 2\n")})

    assert (code, *out_line_then_seam(out, "yes")) == (
        2, True, "seam=skill-edit-half code=2 next=SKILL-EDIT.md#The skill-edit step"), err


def test_4450_another_stages_exit_2_prints_no_skill_edit_out_line_before_its_seam(step):
    """SKH18: the `out=… refusal=` line belongs to skill-edit-half's exit 2 only; a cycle stage's 2 ends on its seam."""
    (step.wt / ".tdd" / "skill-edit-12.out").write_text("skill-edit-guard.sh: refusing to edit skills/tdd/SKILL.md\n")

    code, out, err, stages = step(ledger=LEDGER % STEP, answers={"red-half.sh": (2, "stopped at 1 x exit 2\n")})

    assert (code, stages.names(), [line for line in out.splitlines() if line.startswith("out=")]) == (
        2, ["red-half.sh"], []), (out, err)


def test_4682_a_skill_edit_step_whose_reword_row_states_text_held_under_another_id_ends_on_exit_2_unticked_with_no_step_done(
        step, monkeypatch, fake_processes):
    """The real skill_edit_half and skill_edit_step run in-process under run_step; only the process boundaries (gh, git,
    detach-command.sh, step-tick.sh, the grader and the author) are faked (#4682 criterion 2)."""
    skill_edit_half = importlib.import_module("veri.skill_edit_half")
    skill_edit_step = importlib.import_module("veri.skill_edit_step")
    wt = step.wt
    listing = ("## unit.md\n\n| ID | Requirement | Why |\n|---|---|---|\n"
               "| X1 | The widget is blue. | because |\n| X2 | The widget is red. | since |\n")
    (wt / "unit.md").write_text("The widget is painted a deep blue.\n")
    (wt / "REQUIREMENTS.md").write_text(listing)
    (wt / "GRADED").write_text("")
    body = ("## Problem\n\nText.\n\n## Requirements\n\n### unit.md\n\n"
            "| ID | Requirement | Why |\n|---|---|---|\n| X2<reword> | The widget is blue. | because |\n")
    fake_processes.answers({}, default=lambda line, **_: (0, "abc1234\n", ""))
    monkeypatch.setattr(importlib.import_module("veri.leaf"), "launch",
                        lambda *a, **k: types.SimpleNamespace(returncode=0))
    monkeypatch.setattr(importlib.import_module("veri.grade_prose"), "grade_unit",
                        lambda *a: types.SimpleNamespace(code=0, out=""))
    detached, ticks = [], []

    def boundary(name, *args, cwd=None, env=None, **kw):
        base = os.path.basename(name)
        if base == "skill-edit-half.sh":
            return skill_edit_half.main(list(args)), "", ""
        if base == "gh":
            return 0, body, ""
        if base == "git":
            return (1 if "ls-files" in args else 0), "", ""
        if base == "detach-command.sh" and args[0] == "start":
            detached.append(list(args[3:]))
            return 0, "", ""
        if base == "detach-command.sh" and args[0] == "wait":
            here = os.getcwd()
            os.chdir(cwd)
            try:
                code = skill_edit_step.main(detached[-1])
            finally:
                os.chdir(here)
            return (0, "", "") if code == 0 else (1, "%d\n" % code, "")
        if base == "step-tick.sh":
            ticks.append(args)
            return 0, "", ""
        raise AssertionError("unexpected process: %s %s" % (name, args))

    ledger = LEDGER % "reword the rows of `unit.md` ⟦skill-edit⟧ ⟦criterion 1⟧"
    code, out, err, _ = step(ledger=ledger, stages=boundary)

    assert detached and detached[-1][-1] == "unit.md", detached
    assert (code, ticks) == (2, []), (code, ticks, out, err)
    assert "X2" in err and "X1" in err, err
    assert (wt / ".tdd" / "issue-12.md").read_text() == ledger
    assert (wt / "REQUIREMENTS.md").read_text() == listing
    events = [p for p in (wt, wt.parent.parent.parent) if (p / ".tdd" / "events.jsonl").exists()]
    assert not any("step-done" in (p / ".tdd" / "events.jsonl").read_text() for p in events), events


def test_skill_edit_step_whose_half_ticked_exits_0_with_its_next_line(step, monkeypatch):
    """The real skill_edit_half runs in-process under run_step with its quiet wrapper; only the process boundaries
    (git, step-tick.sh) are faked (#4919 criterion 2)."""
    import contextlib
    import io
    skill_edit_half = importlib.import_module("veri.skill_edit_half")

    def boundary(name, *args, cwd=None, env=None, **kw):
        base = os.path.basename(name)
        if base == "skill-edit-half.sh":
            captured = io.StringIO()
            with contextlib.redirect_stdout(captured):
                code = skill_edit_half.main(list(args))
            return code, captured.getvalue(), ""
        if base == "git":
            if "ls-files" in args:
                return 1, "", ""
            return 0, ("abc1234\n" if "--format=%H" in args else "docs: requirements for unit.md, graded\n"), ""
        if base == "step-tick.sh":
            return 0, "next=cycle\n", ""
        raise AssertionError("unexpected process: %s %s" % (name, args))

    ledger = LEDGER % "reword the rows of `unit.md` ⟦skill-edit⟧ ⟦criterion 1⟧"
    code, out, err, _ = step(ledger=ledger, stages=boundary)

    assert (code, out.splitlines()[-1:]) == (0, ["next=cycle"]), (code, out, err)
