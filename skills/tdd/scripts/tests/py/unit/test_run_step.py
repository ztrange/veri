"""In-process cases for veri/run_step.py, the module run-step.sh is a shim over (PRD 038.2, #4343): each stage is
spied on in-process through fused.run_script, so no stage script runs."""
import contextlib
import hashlib
import importlib
import io
import json
import os
import types

import pytest

STEP = "one thing works ⟦criterion 1⟧"
LEDGER = "# Plan for #12\n\n- [x] zero ⟦criterion 1⟧\n- [ ] %s\n- [ ] two ⟦criterion 2⟧\n"
STAGES = ("red-half.sh", "green-half.sh", "refactor-half.sh", "step-close.sh")
RED_TEST_PATH = "tests/test_a.py"


class Stages:
    """A run_script stand-in for the four stages: records (basename, args, cwd) and answers from <answers>, keyed by
    basename -> (code, stdout); a stage not named answers 0 with a line of its own, step-close a `next=` line."""

    def __init__(self, answers=None):
        self.answers, self.calls = dict(answers or {}), []

    def __call__(self, name, *args, cwd=None, env=None, **kw):
        base = os.path.basename(name)
        self.calls.append((base, args, cwd, name))
        if base in self.answers:
            code, out = self.answers[base]
            return code, out, ""
        if base == "step-close.sh":
            return 0, "next=cycle\nowed_pin=none\n", ""
        return 0, "%s settled\n" % base, ""

    def names(self):
        return [c[0] for c in self.calls]


@pytest.fixture
def step(monkeypatch, run_cli, tmp_path):
    """step(answers=None, argv=None, ledger=LEDGER % STEP, stages=None) runs run-step for issue 12 from the main tree,
    the run's worktree at .tdd/wt/12; returns (code, stdout, stderr, stages)."""
    fused = importlib.import_module("veri.fused")
    run_step = importlib.import_module("veri.run_step")
    wt = tmp_path / ".tdd" / "wt" / "12"
    (wt / ".tdd").mkdir(parents=True)
    (tmp_path / ".tdd" / "issue-12-preflight").write_text("worktree=%s\nfast_cmd=make unit\n" % wt)

    def go(answers=None, argv=None, ledger=LEDGER % STEP, stages=None):
        (wt / ".tdd" / "issue-12.md").write_text(ledger)
        stages = stages or Stages(answers)
        monkeypatch.setattr(fused, "run_script", stages)
        code, out, err = run_cli(run_step, list(argv if argv is not None else ("12",)), cwd=str(tmp_path))
        return code, out, err, stages

    go.wt = wt
    return go


def test_4343_a_cycle_step_runs_the_four_stages_in_order_and_ends_on_step_closes_next_line(step):
    code, out, err, stages = step()

    assert code == 0, err
    assert stages.names() == list(STAGES)
    scripts = os.path.dirname(os.path.realpath(importlib.import_module("veri.fused").__file__))
    assert [os.path.dirname(c[3]) for c in stages.calls] == [os.path.normpath(os.path.join(scripts, ".."))] * 4
    assert [c[1] for c in stages.calls] == [("12",)] * 4
    assert out.splitlines()[-1] == "next=cycle"


RED = importlib.import_module("veri.run_step").RED
GREEN = "GREEN.md"


@pytest.mark.parametrize("code, next_", [(1, GREEN), (2, GREEN), (3, "run-step.sh 12")])
def test_4343_the_first_stage_exiting_nonzero_stops_it_on_a_seam_line_with_that_code(step, code, next_):
    code_, out, err, stages = step(answers={"green-half.sh": (code, "stopped at 2 something\n")})

    assert stages.names() == ["red-half.sh", "green-half.sh"]
    assert out.splitlines()[-1] == "seam=green-half code=%d next=%s" % (code, next_)
    assert code_ == code


def test_4343_called_again_it_resumes_at_the_seam_recorded_in_the_step_file_never_rerunning_red_half(step):
    step(answers={"green-half.sh": (1, "stopped at 2 REJECT\n")})
    recorded = (step.wt / ".tdd" / "issue-12-step").read_text()

    code, out, err, stages = step()

    assert ("stage=green-half" in recorded.splitlines(), code) == (True, 0), err
    assert stages.names() == ["green-half.sh", "refactor-half.sh", "step-close.sh"]


PENDING = "# Plan for #12\n\n- [x] %s ⟂ refactor pending\n- [ ] two ⟦criterion 2⟧\n" % STEP


def test_4343_a_refactor_pending_step_with_no_seam_record_starts_at_refactor_half_not_the_next_steps_red(step):
    code, out, err, stages = step(ledger=PENDING)

    assert code == 0, err
    assert stages.names() == ["refactor-half.sh", "step-close.sh"]


def test_4510_a_planned_diff_checked_step_right_after_the_refactor_pending_step_leaves_it_to_refactor_half(step):
    """A ⟦diff-checked⟧ step of the plan waits for the refactor-pending step's close."""
    ledger = "# Plan for #12\n\n- [x] %s ⟂ refactor pending\n- [ ] the prompt says so ⟦diff-checked⟧ ⟦criterion 2⟧\n" % STEP

    code, out, err, stages = step(ledger=ledger)

    assert (code, stages.names()) == (0, ["refactor-half.sh", "step-close.sh"]), err


@pytest.mark.parametrize("argv, code, called", [
    (("12", "--from", "refactor-half"), 0, ["refactor-half.sh", "step-close.sh"]),
    (("12", "--from", "green-half"), 0, ["green-half.sh", "refactor-half.sh", "step-close.sh"]),
    (("12", "--from", "blue-half"), 2, []),
    (("12", "--from"), 2, []),
    (("12", "--from", "red-half", "--from", "green-half"), 2, []),
    (("12", "--sideways"), 2, []),
    (("x",), 2, []),
])
def test_4343_from_starts_at_the_named_stage_and_an_unknown_stage_or_bad_argument_is_exit_2_with_no_call(
        step, argv, code, called):
    code_, out, err, stages = step(argv=argv)

    assert (code_, stages.names()) == (code, called), err
    assert ("usage: run-step.sh <n> [--from <stage>] [--hand <stage>]…" in err) == (code == 2)


@pytest.mark.parametrize("argv, called, last", [
    (("12", "--hand", "green-half", "--hand", "step-close"), ["red-half.sh"],
     "seam=green-half code=1 reason=hand next=" + GREEN),
    (("12", "--hand", "step-close", "--from", "refactor-half", "--hand", "green-half"), ["refactor-half.sh"],
     "seam=step-close code=1 reason=hand next=" + "REFACTOR-LOOP.md"),
    (("12", "--hand", "red-half"), [], "seam=red-half code=1 reason=hand next=RED.md"),
])
def test_4343_hand_repeated_stops_before_each_named_stage_without_calling_it_exit_1(step, argv, called, last):
    code, out, err, stages = step(argv=argv)

    assert (code, stages.names(), out.splitlines()[-1]) == (1, called, last), err


@pytest.mark.parametrize("text", ["port: replaces 'a' in tests/py/test_x.py ⟦replaces-case⟧ ⟦criterion 1⟧",
                                  "CI's job passes again ⟦ci-repair⟧"])
def test_4343_a_step_green_half_does_not_handle_stops_before_it_unmodelled_without_calling_it(step, text):
    code, out, err, stages = step(ledger=LEDGER % text)

    assert (code, stages.names()) == (1, ["red-half.sh"]), err
    assert out.splitlines()[-1] == "seam=green-half code=1 reason=unmodelled next=" + GREEN


DIFF = "DIFF-CHECKED.md#A `⟦diff-checked⟧` step — develop-diff, then verify-diff (blind)"


@pytest.mark.parametrize("text, next_", [
    ("repairs the fixture 'f' in tests/test_a.py ⟦fixture-repair⟧ ⟦criterion 1⟧", "RED.md"),
    ("the interface moves ⟦phases: expand, migrate⟧ ⟦criterion 1⟧",
     "SKILL.md#A `⟦phases: …⟧` step — each listed phase, a developer leaf then a blind verifier"),
])
def test_4343_a_step_that_is_not_a_cycle_step_exits_1_on_a_kind_seam_calling_no_stage(step, text, next_):
    code, out, err, stages = step(ledger=LEDGER % text)

    assert (code, stages.names(), out) == (1, [], "seam=none code=1 reason=kind next=%s\n" % next_), err
    assert not (step.wt / ".tdd" / "issue-12-step").exists()


def test_4621_a_special_kind_step_under_a_refactor_spec_keeps_its_own_kind_route_not_the_refactor_kind_seam(step):
    text = "repairs the fixture 'f' in tests/test_a.py ⟦fixture-repair⟧ ⟦criterion 1⟧"
    (step.wt / ".tdd" / "issue-12-spec.md").write_text("## Refactor\n\nExtract Function loadPlanInputs.\n")

    code, out, err, stages = step(ledger=LEDGER % text)

    assert (code, stages.names(), out) == (1, [], "seam=none code=1 reason=kind next=RED.md\n"), err


def test_4621_an_ordinary_open_step_under_a_refactor_spec_calls_no_stage_and_stops_on_the_refactor_kind_seam(step):
    (step.wt / ".tdd" / "issue-12-spec.md").write_text("Split runPlan.\n\n## Refactor\n\nRun kind: refactor.\n")

    code, out, err, stages = step()

    assert (code, stages.names(), out) == (1, [], "seam=none code=1 reason=kind next=REFACTOR-KIND.md\n"), err


def test_5280_a_phases_step_under_a_refactor_spec_prints_the_phased_next_not_refactor_kind(step):
    (step.wt / ".tdd" / "issue-12-spec.md").write_text("Split runPlan.\n\n## Refactor\n\nRun kind: refactor.\n")

    code, out, err, stages = step(ledger=LEDGER % "the interface moves ⟦phases: expand, migrate⟧ ⟦criterion 1⟧")

    assert (code, stages.names(), out) == (1, [], "seam=none code=1 reason=kind next=SKILL.md#A `⟦phases: …⟧` step — each listed phase, a developer leaf then a blind verifier\n"), err


def test_5053_a_ci_repair_step_under_a_refactor_spec_runs_the_cycle_from_red_half_not_the_refactor_kind_seam(step):
    (step.wt / ".tdd" / "issue-12-spec.md").write_text("Split runPlan.\n\n## Refactor\n\nRun kind: refactor.\n")

    code, out, err, stages = step(ledger=LEDGER % "CI's job passes again ⟦ci-repair⟧")

    assert "reason=kind" not in out, out + err
    assert (code, stages.names(), out.splitlines()[-1]) == (1, ["red-half.sh"], "seam=green-half code=1 reason=unmodelled next=" + GREEN), out + err


def test_6323_a_replacement_step_under_a_refactor_spec_runs_the_cycle_from_red_half_not_the_refactor_kind_seam(step):
    (step.wt / ".tdd" / "issue-12-spec.md").write_text("Split runPlan.\n\n## Refactor\n\nRun kind: refactor.\n")

    code, out, err, stages = step(ledger=LEDGER % "the new component parses a plan ⟦replacement⟧ ⟦criterion 1⟧")

    assert (code, stages.names()) == (0, list(STAGES)), out + err


def test_6324_an_unproven_replacement_groups_migrate_step_stops_on_the_unproven_seam_calling_no_stage(step):
    ledger = ("# Plan for #12\n\n"
              "- [x] pin the parser ⟦phases: seam,surround⟧ ⟦criterion 1⟧ ⟂ seam done ⟂ surround done\n"
              "- [x] the new component parses a plan ⟦replacement⟧ ⟦criterion 1⟧\n"
              "- [ ] move the callers ⟦phases: migrate, contract-b⟧ ⟦criterion 1⟧\n")

    code, out, err, stages = step(ledger=ledger)

    assert (code, stages.names(), out) == (1, [], "seam=none code=1 reason=unproven next=LEGACY.md\n"), err


@pytest.mark.parametrize("before", [
    "- [x] pin the parser ⟦phases: seam,surround⟧ ⟦criterion 1⟧ ⟂ seam done ⟂ surround done\n"
    "- [x] the new component parses a plan ⟦replacement⟧ ⟦criterion 1⟧\n"
    "- [ ] move the callers ⟦phases: migrate, contract-b⟧ ⟦criterion 1⟧ ⟂ proof done\n",
    "- [x] the new component parses a plan ⟦replacement⟧ ⟦criterion 1⟧\n"
    "- [x] pin the lexer ⟦phases: seam,surround⟧ ⟦criterion 1⟧ ⟂ seam done ⟂ surround done\n"
    "- [ ] move the callers ⟦phases: migrate, contract-b⟧ ⟦criterion 1⟧\n",
], ids=["proven", "no-replacement-group"])
def test_6324_a_proven_or_ungrouped_migrate_step_is_handed_over_on_the_phased_kind_seam(step, before):
    code, out, err, stages = step(ledger="# Plan for #12\n\n" + before)

    assert (code, stages.names(), out) == (1, [], "seam=none code=1 reason=kind next=SKILL.md#A `⟦phases: …⟧` step — each listed phase, a developer leaf then a blind verifier\n"), err


def test_6324_a_later_migrate_step_after_a_finished_replacement_group_is_handed_over_without_a_proof(step):
    ledger = ("# Plan for #12\n\n"
              "- [x] pin the parser ⟦phases: seam,surround⟧ ⟦criterion 1⟧ ⟂ seam done ⟂ surround done\n"
              "- [x] the new component parses a plan ⟦replacement⟧ ⟦criterion 1⟧\n"
              "- [x] move the callers ⟦phases: migrate, contract-b⟧ ⟦criterion 1⟧ ⟂ proof done ⟂ migrate done ⟂ contract-b done\n"
              "- [ ] widen the loader ⟦phases: expand, migrate⟧ ⟦criterion 1⟧ ⟂ expand done\n")

    code, out, err, stages = step(ledger=ledger)

    assert (code, stages.names(), out) == (1, [], "seam=none code=1 reason=kind next=SKILL.md#A `⟦phases: …⟧` step — each listed phase, a developer leaf then a blind verifier\n"), err


def test_6324_replacement_steps_with_no_seam_step_before_the_migrate_step_form_no_group_to_gate_or_prove(step, run_cli):
    ledger = ("# Plan for #12\n\n"
              "- [x] the new component parses a plan ⟦replacement⟧ ⟦criterion 1⟧\n"
              "- [ ] move the callers ⟦phases: migrate, contract-b⟧ ⟦criterion 1⟧\n")

    code, out, err, stages = step(ledger=ledger)
    proof = run_cli(importlib.import_module("veri.replacement_proof"), ["12"], cwd=str(step.wt))

    assert (code, stages.names(), out) == (1, [], "seam=none code=1 reason=kind next=SKILL.md#A `⟦phases: …⟧` step — each listed phase, a developer leaf then a blind verifier\n"), err
    assert proof == (2, "", "replacement-proof.sh: no group is ready to prove\n")


def test_4621_a_spec_heading_that_only_starts_with_refactor_is_no_refactor_section_so_the_cycle_still_runs(step):
    (step.wt / ".tdd" / "issue-12-spec.md").write_text("Fix the parser.\n\n## Refactoring notes\n\nNone.\n\n### Refactor\n\nNone.\n")

    code, out, err, stages = step()

    assert (code, stages.names()) == (0, list(STAGES)), out + err


RECORD ="seam=green-half code=1 reason=record next=seam-settle.sh 12 red-half test_path=… target_test=…"


@pytest.mark.parametrize("reason, kw, last", [
    ("hand", {"argv": ("12", "--hand", "refactor-half")}, "seam=refactor-half code=1 reason=hand next=REFACTOR-LOOP.md"),
    ("unmodelled", {"ledger": LEDGER % "CI passes ⟦ci-repair⟧"},
     "seam=green-half code=1 reason=unmodelled next=" + GREEN),
    ("record", {"answers": {"green-half.sh": (1, RECORD + "\n")}}, RECORD),
    ("kind", {"ledger": LEDGER % "repairs the fixture 'f' in tests/test_a.py ⟦fixture-repair⟧"},
     "seam=none code=1 reason=kind next=RED.md"),
])
def test_4343_every_designed_stop_hand_unmodelled_record_kind_exits_1_never_2(step, reason, kw, last):
    code, out, err, stages = step(**kw)

    assert (code, out.splitlines()[-1]) == (1, last), err
    assert " reason=%s " % reason in last


@pytest.mark.parametrize("answers", [{}, {"refactor-half.sh": (2, "stopped at 5 wait-leaf.sh verdict-refactor exit 2\n")}])
def test_4343_it_prints_each_stages_call_line_with_its_exit_code_and_never_a_leaf_or_suite_output_file(step, answers):
    for name in ("develop-red.out", "develop-green.out", "verify-refactor.log", "test-runs/make-unit.out"):
        (step.wt / ".tdd" / name).parent.mkdir(exist_ok=True)
        (step.wt / ".tdd" / name).write_text("MARKER-4343 leaf output\n")

    code, out, err, stages = step(answers=answers)

    assert "MARKER-4343" not in out + err
    lines = out.splitlines()
    assert [line for line in lines if line.split(" ")[0] in STAGES and " exit " in line] == ["%s 12 exit %d" % (name, (answers.get(name) or (0,))[0])
                                                           for name in stages.names()]


def headings(path):
    """The text of each heading line of <path>, after its #s, fenced blocks skipped."""
    found, fenced = set(), False
    for line in path.read_text(encoding="utf-8").splitlines():
        if line.startswith("```"):
            fenced = not fenced
        elif not fenced and line.startswith("#"):
            found.add(line.lstrip("#").strip())
    return found


def test_4343_every_next_value_run_step_can_print_is_a_script_or_an_anchor_naming_a_heading_in_its_file(step):
    run_step = importlib.import_module("veri.run_step")
    skill = os.path.normpath(os.path.join(os.path.dirname(os.path.realpath(run_step.__file__)), "..", ".."))
    anchors, scripts = [], []
    for stage in STAGES:
        for code in (2, 3):
            code_, out, err, _ = step(answers={stage: (code, "stopped at 2 something\n")})
            assert code_ == code, err
            (scripts if code == 3 else anchors).append(out.splitlines()[-1].rsplit(" next=", 1)[1])
    for text, hand in ((DIFF_STEPS[0], "diff-step"), (GO_RED_STEP, "go-red-step"), (SKILL_EDIT_STEP, "skill-edit-half"),
                       ("the interface moves ⟦phases: expand, migrate⟧ ⟦criterion 1⟧", None),
                       ("repairs the fixture 'f' in tests/test_a.py ⟦fixture-repair⟧ ⟦criterion 1⟧", None)):
        argv = ("12", "--hand", hand) if hand else ("12",)
        code, out, err, _ = step(ledger=LEDGER % text, argv=argv)
        assert code == 1, err
        anchors.append(out.splitlines()[-1].rsplit(" next=", 1)[1])
    from pathlib import Path

    missing = [a for a in anchors if "#" in a and a.split("#", 1)[1] not in headings(Path(skill, a.split("#", 1)[0]))]
    absent = [a for a in anchors if "#" not in a and not Path(skill, a).is_file()]

    assert missing == [] and absent == []
    assert "REFACTOR-LOOP.md" in anchors and not [a for a in anchors if a.startswith("SKILL.md#Refactor loop")]
    assert scripts and all(os.path.isfile(os.path.join(skill, "scripts", s.split(" ")[0])) for s in scripts)


def test_4343_its_calls_are_the_four_stage_scripts_and_never_a_leaf_launcher(step):
    run_step = importlib.import_module("veri.run_step")
    _, _, _, stages = step()

    assert run_step.CALLS == STAGES == tuple(stages.names())
    assert not {"run-leaf.sh", "detach-leaf.sh", "supervise.sh"} & set(run_step.CALLS)


def test_4343_a_step_close_exit_0_with_no_next_line_is_exit_2_named_on_stderr(step):
    code, out, err, stages = step(answers={"step-close.sh": (0, "owed_pin=none\n")})

    assert (code, err) == (2, "run-step.sh: step-close.sh exited 0 with no next= line\n")
    assert "stage=step-close" in (step.wt / ".tdd" / "issue-12-step").read_text().splitlines()


def test_4343_a_ledger_with_no_open_or_refactor_pending_step_exits_3_with_no_call(step):
    code, out, err, stages = step(ledger="# Plan for #12\n\n- [x] zero ⟦criterion 1⟧\n")

    assert (code, stages.names(), out) == (3, [], "")
    assert err == "run-step.sh: no open step in .tdd/issue-12.md\n"


def test_4343_a_clean_run_from_a_seam_removes_the_seam_record(step):
    (step.wt / ".tdd" / "issue-12-step").write_text("stage=green-half\nstep=%s\n" % STEP)

    code, out, err, stages = step()

    assert (code, stages.names()[0]) == (0, "green-half.sh"), err
    assert not (step.wt / ".tdd" / "issue-12-step").exists()


def test_4343_a_missing_preflight_file_is_exit_2_before_any_call(step, tmp_path):
    (tmp_path / ".tdd" / "issue-12-preflight").unlink()

    code, out, err, stages = step()

    assert (code, stages.names()) == (2, [])
    assert ".tdd/issue-12-preflight" in err


def test_4343_a_seam_record_naming_another_step_is_not_resumed(step):
    (step.wt / ".tdd" / "issue-12-step").write_text("stage=step-close\nstep=zero ⟦criterion 1⟧\n")

    code, out, err, stages = step()

    assert (code, stages.names()) == (0, list(STAGES)), err


@pytest.mark.parametrize("raw", [127, -9, 4])
def test_4343_a_stage_exit_outside_0_to_3_is_exit_2_naming_the_stage_and_its_code_on_stderr(step, raw):
    code, out, err, stages = step(answers={"green-half.sh": (raw, "")})

    assert stages.names() == ["red-half.sh", "green-half.sh"]
    assert (code, err) == (2, "run-step.sh: green-half.sh exited %d\n" % raw)
    assert out.splitlines()[-1] == "seam=green-half code=2 next=%s" % GREEN
    assert "stage=green-half" in (step.wt / ".tdd" / "issue-12-step").read_text().splitlines()


REVISE = "REVISE.md#Revising on a REJECT"
REJECTED = '{"conductor": null, "at": "verdict-green", "values": {}, "step": "%s"}' % STEP


@pytest.mark.parametrize("revised, names, last", [
    (0, ["red-half.sh", "green-half.sh", "reroute.sh", "revise.sh", "green-half.sh", "refactor-half.sh",
         "step-close.sh"], "next=cycle"),
    (1, ["red-half.sh", "green-half.sh", "reroute.sh", "revise.sh"], "seam=revise code=1 next=" + REVISE),
    (2, ["red-half.sh", "green-half.sh", "reroute.sh", "revise.sh"], "seam=revise code=2 next=" + REVISE)])
def test_a_half_stopped_by_a_verdict_reject_calls_revise_then_the_stage_again_on_its_0_4433(step, revised, names, last):
    """PRD 038.9 criterion 9: `.tdd/verdict-<phase>.exit` holding 1 is a REJECT revise.sh takes; on green, after
    reroute.sh answers `route=revise phase=green` (PRD 038.10 RRT8)."""
    (step.wt / ".tdd" / "verdict-green.exit").write_text("1\n")

    class Rejected(Stages):
        def __call__(self, name, *args, **kw):
            code, out, err = super().__call__(name, *args, **kw)
            if os.path.basename(name) == "green-half.sh" and self.names().count("green-half.sh") == 1:
                return 1, "stopped at 2 wait-leaf.sh verdict-green exit 1\n", ""
            return code, out, err

    code, out, err, stages = step(stages=Rejected({"revise.sh": (revised, ""),
                                                   "reroute.sh": (1, "route=revise phase=green\n")}))

    assert (code, stages.names(), out.splitlines()[-1]) == (revised, names, last)
    assert stages.calls[3][1] == ("12", "green")


def test_a_half_stopping_with_1_without_a_verdict_reject_calls_no_revise_4433(step):
    (step.wt / ".tdd" / "verdict-green.exit").write_text("0\n")
    code, out, err, stages = step(answers={"green-half.sh": (1, "stopped at 1 tree-check\n")})

    assert (code, stages.names()) == (1, ["red-half.sh", "green-half.sh"])
    assert out.splitlines()[-1] == "seam=green-half code=1 next=" + GREEN


def test_6323_a_red_half_stop_leaving_its_rejected_record_with_no_verdict_reject_calls_revise_red_then_red_half(step):
    rejected = step.wt / ".tdd" / "issue-12-red-half-rejected-wait"

    class RejectedRed(Stages):
        def __call__(self, name, *args, **kw):
            code, out, err = super().__call__(name, *args, **kw)
            base = os.path.basename(name)
            if base == "revise.sh":
                rejected.unlink()
            if base == "red-half.sh" and self.names().count(base) == 1:
                rejected.write_text(REJECTED.replace("verdict-green", "develop-red"))
                return 1, "stopped at 2 AGAINST_UNMODIFIED: PASSES\n", ""
            return code, out, err

    code, out, err, stages = step(stages=RejectedRed())

    assert (code, stages.names(), out.splitlines()[-1]) == (
        0, ["red-half.sh", "revise.sh"] + list(STAGES), "next=cycle"), err
    assert stages.calls[1][1] == ("12", "red")


def test_6441_a_red_half_stop_on_verify_pin_pass_is_its_seam_to_pin_md_never_a_revise_over_a_stale_red_reject(step):
    (step.wt / ".tdd" / "verdict-red.exit").write_text("1\n")

    code, out, err, stages = step(answers={"red-half.sh": (1, "stopped at 2 verify-pin PASS: test_one\n"),
                                           "revise.sh": (1, "stopped at 2 IMPOSSIBLE\n")})

    assert (code, stages.names(), out.splitlines()[-1]) == (
        1, ["red-half.sh"], "seam=red-half code=1 next=PIN.md"), err


def test_6741_a_red_half_stop_on_an_inserted_early_code_step_is_its_seam_to_pin_md_never_a_revise(step):
    (step.wt / ".tdd" / "verdict-red.exit").write_text("1\n")

    code, out, err, stages = step(answers={
        "red-half.sh": (1, "stopped at 2 verify-pin PASS, early-code step inserted: test_one\n"),
        "revise.sh": (1, "stopped at 2 IMPOSSIBLE\n")})

    assert (code, stages.names(), out.splitlines()[-1]) == (
        1, ["red-half.sh"], "seam=red-half code=1 next=PIN.md"), err


def test_a_revise_exit_3_is_called_again_through_run_step_which_resumes_at_revise_while_the_rejected_record_stands_4433(
        step):
    """revise.sh is sliced: its 3 means call again, and run-step.sh called again goes back to it, not to the half
    (whose wait record fused.wait moved to `<stage>-rejected`)."""
    (step.wt / ".tdd" / "verdict-green.exit").write_text("1\n")
    (step.wt / ".tdd" / "issue-12-green-half-rejected-wait").write_text(REJECTED)
    first = step(answers={"green-half.sh": (1, "stopped at 2 wait-leaf.sh verdict-green exit 1\n"),
                          "revise.sh": (3, "waiting on revise-green-1\n")})
    (step.wt / ".tdd" / "issue-12-green-half-rejected-wait").write_text(REJECTED)
    code, out, err, stages = step(answers={"revise.sh": (3, "waiting on verdict-green\n")})

    assert (first[0], first[1].splitlines()[-1]) == (3, "seam=revise code=3 next=run-step.sh 12")
    assert (code, stages.names(), out.splitlines()[-1]) == (3, ["revise.sh"], "seam=revise code=3 next=run-step.sh 12")


def test_hand_revise_stops_at_the_reject_never_calling_revise_and_revise_is_a_stage_outside_the_series_4433(step):
    """PRD 038.9 criterion 10: `--hand revise` leaves the REJECT to REVISE.md's prose; `--from revise` is no start."""
    run_step = importlib.import_module("veri.run_step")
    (step.wt / ".tdd" / "verdict-green.exit").write_text("1\n")
    code, out, err, stages = step(answers={"green-half.sh": (1, "stopped at 2 wait-leaf.sh verdict-green exit 1\n"),
                                           "reroute.sh": (1, "route=revise phase=green\n")},
                                  argv=("12", "--hand", "revise"))

    assert (code, stages.names(), out.splitlines()[-1]) == (
        1, ["red-half.sh", "green-half.sh", "reroute.sh"], "seam=revise code=1 reason=hand next=" + REVISE)
    assert ("revise" in run_step.STAGES, run_step.CALLS) == (True, STAGES)
    assert step(argv=("12", "--from", "revise"))[0] == 2


def test_a_rejected_record_naming_another_step_sends_no_call_to_revise_and_is_dropped_4433(step):
    """Records are caches (S1): a `<stage>-rejected` record a revise that stopped left behind names its step, so on a
    later step the half runs, not revise.sh, and the stale record is removed."""
    stale = step.wt / ".tdd" / "issue-12-green-half-rejected-wait"
    stale.write_text('{"conductor": null, "at": "verdict-green", "values": {}, "step": "%s"}' % STEP)
    ledger = "# Plan for #12\n\n- [x] zero ⟦criterion 1⟧\n- [x] %s\n- [ ] two ⟦criterion 2⟧\n" % STEP

    code, out, err, stages = step(ledger=ledger)

    assert (code, stages.names()) == (0, list(STAGES)), err
    assert not stale.exists()


@pytest.mark.parametrize("text", ['{"conductor": null, "at": "verdict-green", "values": {}}', '{"conductor": nu'])
def test_a_rejected_record_naming_no_step_or_unreadable_sends_no_call_to_revise_and_is_dropped_4433(step, text):
    """Records are caches (S1): a record with no `step` (an older one) or one that is not JSON names no open step, so
    the half runs and the record is removed, with no traceback."""
    stale = step.wt / ".tdd" / "issue-12-green-half-rejected-wait"
    stale.write_text(text)

    code, out, err, stages = step()

    assert (code, stages.names(), err) == (0, list(STAGES), "")
    assert not stale.exists()


DIFF_STEPS = ["the prompt says so ⟦diff-checked⟧ ⟦criterion 1⟧",
              "lint passes ⟦lint-repair⟧ ⟦diff-checked⟧ ⟦criterion 1⟧",
              "a weak test is strengthened ⟦test-quality⟧ ⟦diff-checked⟧ ⟦criterion 1⟧"]


@pytest.mark.parametrize("text", DIFF_STEPS)
def test_4435_a_diff_checked_step_runs_diff_step_as_its_one_stage_and_ends_on_its_next_line(step, text):
    """DST8: in place of `seam=none … reason=kind`."""
    code, out, err, stages = step(ledger=LEDGER % text, answers={"diff-step.sh": (0, "step-tick.sh 12 exit 0\nnext=cycle\n")})

    assert (code, stages.names(), out.splitlines()[-1]) == (0, ["diff-step.sh"], "next=cycle"), err
    assert stages.calls[0][1] == ("12",)
    scripts = os.path.dirname(os.path.dirname(os.path.realpath(importlib.import_module("veri.fused").__file__)))
    assert stages.calls[0][3] == os.path.join(scripts, "diff-step.sh")


def test_4435_hand_diff_step_stops_before_it_on_the_diff_checked_anchor(step):
    """DST8: `--hand diff-step` keeps the prose path, its next= the anchor KINDS names for ⟦diff-checked⟧."""
    code, out, err, stages = step(ledger=LEDGER % DIFF_STEPS[0], argv=("12", "--hand", "diff-step"))

    assert (code, stages.names(), out.splitlines()[-1]) == (1, [], "seam=diff-step code=1 reason=hand next=" + DIFF)


@pytest.mark.parametrize("code_, last", [(3, "seam=diff-step code=3 next=run-step.sh 12"),
                                         (2, "seam=diff-step code=2 next=" + DIFF)])
def test_4435_a_diff_step_exit_other_than_0_ends_on_its_seam(step, code_, last):
    code, out, err, stages = step(ledger=LEDGER % DIFF_STEPS[0], answers={"diff-step.sh": (code_, "")})

    assert (code, out.splitlines()[-1]) == (code_, last)


def test_4435_a_diff_step_reject_calls_revise_with_phase_diff_then_diff_step_again(step):
    """DST7: the rejected record diff-step leaves sends its exit 1 to revise.sh <n> diff."""
    import json
    record = step.wt / ".tdd" / "issue-12-diff-step-rejected-wait"

    class Rejecting(Stages):
        def __call__(self, name, *args, **kw):
            if os.path.basename(name) == "diff-step.sh" and "diff-step.sh" not in self.names():
                self.calls.append(("diff-step.sh", args, None, name))
                record.write_text(json.dumps({"conductor": None, "at": "verdict-diff", "values": {},
                                              "step": DIFF_STEPS[0]}))
                return 1, "stopped at verify wait-leaf.sh verdict-diff exit 1\n", ""
            if os.path.basename(name) == "revise.sh":
                record.unlink()
            return super().__call__(name, *args, **kw)

    code, out, err, stages = step(ledger=LEDGER % DIFF_STEPS[0], stages=Rejecting(
        {"diff-step.sh": (0, "next=cycle\n")}))

    assert (code, [(c[0], c[1]) for c in stages.calls]) == (0, [("diff-step.sh", ("12",)), ("revise.sh", ("12", "diff")),
                                                                ("diff-step.sh", ("12",))]), err


def test_4435_from_a_cycle_stage_on_a_diff_checked_step_is_exit_2_calling_nothing(step):
    code, out, err, stages = step(ledger=LEDGER % DIFF_STEPS[0], argv=("12", "--from", "green-half"))

    assert (code, stages.names(), err) == (2, [], "run-step.sh: --from green-half: not a stage of this step\n")


@pytest.mark.parametrize("text, code_, names", [(DIFF_STEPS[0], 0, ["diff-step.sh"]), (STEP, 2, [])])
def test_4435_from_diff_step_runs_it_on_a_diff_checked_step_and_is_exit_2_on_a_cycle_step(step, text, code_, names):
    code, out, err, stages = step(ledger=LEDGER % text, argv=("12", "--from", "diff-step"),
                                  answers={"diff-step.sh": (0, "next=cycle\n")})

    assert (code, stages.names()) == (code_, names), err


class Sequenced(Stages):
    """Stages whose <script> answers come from a list, one per call, the last repeated; others as Stages."""

    def __init__(self, answers=None, sequence=None):
        super().__init__(answers)
        self.sequence = {k: list(v) for k, v in (sequence or {}).items()}

    def __call__(self, name, *args, cwd=None, env=None, **kw):
        base = os.path.basename(name)
        if base in self.sequence:
            self.calls.append((base, args, cwd, name))
            got = self.sequence[base]
            code, out = got.pop(0) if len(got) > 1 else got[0]
            return code, out, ""
        return super().__call__(name, *args, cwd=cwd, env=env, **kw)


@pytest.mark.parametrize("line", ["stopped at 1 WRONG_TEST: the case asserts the old rule",
                                  "stopped at 1 SUPERSEDED: tests/test_c.py::test_x"])
def test_a_green_half_stop_on_a_wrong_test_or_superseded_line_calls_reroute_on_the_green_report_then_green_half_4434(
        step, line):
    """PRD 038.10 RRT8: two of green_half.ROUTES; after reroute's 0, green-half relaunches develop-green."""
    stages = Sequenced(sequence={"green-half.sh": [(1, line + "\n"), (0, "green-half settled\n")]})
    code, out, err, stages = step(stages=stages)

    assert (code, out.splitlines()[-1]) == (0, "next=cycle"), err
    assert stages.names() == ["red-half.sh", "green-half.sh", "reroute.sh", "green-half.sh", "refactor-half.sh",
                              "step-close.sh"]
    assert stages.calls[2][1] == ("12", ".tdd/develop-green.out")


@pytest.mark.parametrize("line", ["stopped at 1 SPLIT: two steps", "stopped at 1 TIDY_FIRST: a seam first"])
def test_a_green_half_stop_on_split_or_tidy_first_keeps_its_existing_seam_with_no_reroute_4434(step, line):
    code, out, err, stages = step(answers={"green-half.sh": (1, line + "\n")})

    assert (code, stages.names(), out.splitlines()[-1]) == (
        1, ["red-half.sh", "green-half.sh"], "seam=green-half code=1 next=" + GREEN)


REJECTED_GREEN = ("stopped at 2 wait-leaf.sh verdict-green exit 1\n")


def test_a_verify_green_reject_goes_to_reroute_on_its_reason_first_and_on_its_0_green_half_runs_afresh_4434(step):
    """PRD 038.10 RRT8, PRD 038.9 RVS9 ("on green, 038.10's reroute goes first"): the answered REJECT's exit file
    and green-half's rejected record are cleared, so the relaunched green is not taken for a second REJECT."""
    (step.wt / ".tdd" / "verdict-green.exit").write_text("1\n")
    rejected = step.wt / ".tdd" / "issue-12-green-half-rejected-wait"
    stages = Sequenced(sequence={"green-half.sh": [(1, REJECTED_GREEN), (0, "green-half settled\n")]})

    class Answered(Sequenced):
        def __call__(self, name, *args, **kw):
            if os.path.basename(name) == "green-half.sh" and not self.names().count("green-half.sh"):
                rejected.write_text(REJECTED)
            return super().__call__(name, *args, **kw)

    stages.__class__ = Answered
    code, out, err, stages = step(stages=stages)

    assert (code, out.splitlines()[-1]) == (0, "next=cycle"), err
    assert stages.names() == ["red-half.sh", "green-half.sh", "reroute.sh", "green-half.sh", "refactor-half.sh",
                              "step-close.sh"]
    assert stages.calls[2][1] == ("12", ".tdd/verify-green.reason")
    assert not (step.wt / ".tdd" / "verdict-green.exit").exists() and not rejected.exists()


@pytest.mark.parametrize("skipped", [None, "green\n"], ids=["green verified", "green switched off"])
def test_a_copied_code_reject_of_green_goes_straight_to_revise_green_never_reroute_then_green_half_6325(step, skipped):
    """PRD 063.1: green-half's rejected record with `at` holding `copied-code.sh` is no verifier's reason to route."""
    (step.wt / ".tdd" / "verdict-green.exit").write_text("1\n")
    if skipped:
        (step.wt / ".tdd" / "issue-12-skip-verify").write_text(skipped)
    rejected = step.wt / ".tdd" / "issue-12-green-half-rejected-wait"

    class Copied(Sequenced):
        def __call__(self, name, *args, **kw):
            if os.path.basename(name) == "green-half.sh" and not self.names().count("green-half.sh"):
                rejected.write_text(REJECTED.replace("verdict-green", "copied-code.sh"))
            return super().__call__(name, *args, **kw)

    stages = Copied({"revise.sh": (0, "")}, sequence={
        "green-half.sh": [(1, "stopped at 2 copied-code.sh 12 exit 1\n"), (0, "green-half settled\n")]})
    code, out, err, stages = step(stages=stages)

    assert stages.names() == ["red-half.sh", "green-half.sh", "revise.sh", "green-half.sh", "refactor-half.sh",
                              "step-close.sh"]
    assert stages.calls[2][1] == ("12", "green")
    assert (code, out.splitlines()[-1]) == (0, "next=cycle"), err


@pytest.mark.parametrize("code", [1, 2, 3])
def test_any_other_reroute_exit_is_its_seam_recorded_at_green_half_4434(step, code):
    """PRD 038.10 RRT4, RRT6: a stop naming an answer (1), no answer (2), a wait (3, call again)."""
    (step.wt / ".tdd" / "verdict-green.exit").write_text("1\n")
    code_, out, err, stages = step(answers={"green-half.sh": (1, REJECTED_GREEN),
                                            "reroute.sh": (code, "stopped at route later two\n")})

    assert (code_, stages.names()) == (code, ["red-half.sh", "green-half.sh", "reroute.sh"])
    assert out.splitlines()[-1] == "seam=reroute code=%d next=%s" % (code, "run-step.sh 12" if code == 3 else GREEN)
    assert "stage=green-half" in (step.wt / ".tdd" / "issue-12-step").read_text().splitlines()


@pytest.mark.parametrize("line", ["stopped at 3 WRONG_TEST: still the old rule", "stopped at 3 SUPERSEDED: t::x"])
def test_a_revise_green_stop_on_a_revise_green_route_calls_reroute_on_that_attempts_report_4434(step, line):
    """PRD 038.10 RRT8, PRD 038.9 RVS7: the report is `.tdd/revise-green-<k>.out`, k the step's green revise marks."""
    import json
    (step.wt / ".tdd" / "verdict-green.exit").write_text("1\n")
    marks = [{"event": "revise", "actor": "conductor", "step": STEP, "phase": "green", "attempt": str(k),
              "budget": "2"} for k in (1, 2)]
    other = {"event": "revise", "actor": "conductor", "step": STEP, "phase": "red", "attempt": "1", "budget": "2"}
    (step.wt / ".tdd" / "events.jsonl").write_text("".join(json.dumps(e) + "\n" for e in marks + [other]))
    stages = Sequenced({"revise.sh": (1, line + "\n")},
                       sequence={"green-half.sh": [(1, REJECTED_GREEN), (0, "green-half settled\n")],
                                 "reroute.sh": [(1, "route=revise phase=green\n"), (0, "")]})
    code, out, err, stages = step(stages=stages)

    assert (code, out.splitlines()[-1]) == (0, "next=cycle"), err
    assert stages.names() == ["red-half.sh", "green-half.sh", "reroute.sh", "revise.sh", "reroute.sh",
                              "green-half.sh", "refactor-half.sh", "step-close.sh"]
    assert stages.calls[4][1] == ("12", ".tdd/revise-green-2.out")


def test_a_revise_green_stop_on_impossible_keeps_the_revise_seam_with_no_reroute_4434(step):
    (step.wt / ".tdd" / "verdict-green.exit").write_text("1\n")
    code, out, err, stages = step(answers={"green-half.sh": (1, REJECTED_GREEN),
                                           "reroute.sh": (1, "route=revise phase=green\n"),
                                           "revise.sh": (1, "stopped at 3 OUTCOME: IMPOSSIBLE\n")})

    assert (code, stages.names(), out.splitlines()[-1]) == (
        1, ["red-half.sh", "green-half.sh", "reroute.sh", "revise.sh"], "seam=revise code=1 next=" + REVISE)


def test_5346_a_revise_green_stop_on_missing_test_stops_on_the_revise_seam_with_no_second_reroute(step):
    (step.wt / ".tdd" / "verdict-green.exit").write_text("1\n")
    stages = Sequenced({"revise.sh": (1, "stopped at 5 MISSING_TEST: .tdd/verify-green.reason\n")},
                       sequence={"green-half.sh": [(1, REJECTED_GREEN), (0, "green-half settled\n")],
                                 "reroute.sh": [(1, "route=revise phase=green\n"), (0, "")]})
    code, out, err, stages = step(stages=stages)

    assert (code, stages.names(), out.splitlines()[-1]) == (
        1, ["red-half.sh", "green-half.sh", "reroute.sh", "revise.sh"], "seam=revise code=1 next=" + REVISE), err


def test_a_reroutes_route_revise_red_goes_back_to_red_half_whose_rejected_record_sends_it_to_revise_red_4434(step):
    """PRD 038.10 RRT5: a verify-red REJECT of a rerouted case is revise.sh <n> red's; its 0 finishes red-half, and
    green-half then starts afresh, the green REJECT the reroute answered cleared."""
    rejected = step.wt / ".tdd" / "issue-12-red-half-rejected-wait"
    (step.wt / ".tdd" / "verdict-green.exit").write_text("1\n")

    class RedRevise(Sequenced):
        def __call__(self, name, *args, **kw):
            base = os.path.basename(name)
            if base == "reroute.sh":
                rejected.write_text(REJECTED.replace("verdict-green", "verdict-red"))
            if base == "revise.sh":
                rejected.unlink()
            return super().__call__(name, *args, **kw)

    stages = RedRevise({"reroute.sh": (1, "route=revise phase=red\n")},
                       sequence={"green-half.sh": [(1, REJECTED_GREEN), (0, "green-half settled\n")]})
    code, out, err, stages = step(stages=stages)

    assert (code, out.splitlines()[-1]) == (0, "next=cycle"), err
    assert stages.names() == ["red-half.sh", "green-half.sh", "reroute.sh", "revise.sh", "red-half.sh",
                              "green-half.sh", "refactor-half.sh", "step-close.sh"]
    assert stages.calls[3][1] == ("12", "red")
    assert not (step.wt / ".tdd" / "verdict-green.exit").exists()


def test_a_call_after_a_reroute_to_red_recorded_at_green_half_calls_revise_red_first_never_starting_at_green_4613(
        step):
    """#4613 criterion 2: reroute.sh's `route=revise phase=red` outside this call left red-half's rejected record
    naming the step while the step seam still says green-half; red is revised first, never skipped."""
    rejected = step.wt / ".tdd" / "issue-12-red-half-rejected-wait"
    rejected.write_text(REJECTED.replace("verdict-green", "verdict-red"))
    (step.wt / ".tdd" / "issue-12-step").write_text("stage=green-half\nstep=%s\n" % STEP)

    class RedRevise(Stages):
        def __call__(self, name, *args, **kw):
            if os.path.basename(name) == "revise.sh":
                rejected.unlink()
            return super().__call__(name, *args, **kw)

    code, out, err, stages = step(stages=RedRevise())

    assert (code, out.splitlines()[-1]) == (0, "next=cycle"), err
    assert stages.names() == ["revise.sh"] + list(STAGES)
    assert stages.calls[0][1] == ("12", "red")


def test_a_stale_green_half_rejected_record_after_a_reroute_to_red_never_revises_green_4613(step):
    """#4613 criterion 1: a reroute to red left red-half's rejected record naming the step beside an older green-half
    rejected record also naming it; red is revised, then green-half runs afresh, never revise.sh <n> green."""
    rejected = step.wt / ".tdd" / "issue-12-red-half-rejected-wait"
    rejected.write_text(REJECTED.replace("verdict-green", "verdict-red"))
    (step.wt / ".tdd" / "issue-12-green-half-rejected-wait").write_text(REJECTED)

    class RedRevise(Stages):
        def __call__(self, name, *args, **kw):
            if os.path.basename(name) == "revise.sh":
                rejected.unlink(missing_ok=True)
            return super().__call__(name, *args, **kw)

    code, out, err, stages = step(stages=RedRevise())

    assert (code, out.splitlines()[-1]) == (0, "next=cycle"), err
    assert stages.names() == ["revise.sh"] + list(STAGES)
    assert [call[1] for call in stages.calls if os.path.basename(call[0]) == "revise.sh"] == [("12", "red")]


def test_a_red_half_rejected_record_beside_a_refactor_pending_step_never_answers_green_or_restarts_at_red_4613(step):
    """#4613: the red-half override is for a step still being developed; a step waiting for its refactor keeps
    green's REJECT files and resumes at refactor-half, never back at red-half."""
    (step.wt / ".tdd" / "issue-12-red-half-rejected-wait").write_text(REJECTED.replace("verdict-green", "verdict-red"))
    green_rejected = step.wt / ".tdd" / "issue-12-green-half-rejected-wait"
    green_rejected.write_text(REJECTED)
    green_exit = step.wt / ".tdd" / "verdict-green.exit"
    green_exit.write_text("1\n")

    code, out, err, stages = step(ledger=PENDING)

    assert (code, stages.names()) == (0, ["refactor-half.sh", "step-close.sh"]), err
    assert (green_rejected.exists(), green_exit.exists()) == (True, True)


def _reroute_wait(step, text):
    (step.wt / ".tdd" / "issue-12-reroute-wait").write_text(
        '{"conductor": null, "at": "verdict-red", "values": {"report": ".tdd/revise-green-1.out", "step": "%s"}}'
        % text)
    (step.wt / ".tdd" / "issue-12-step").write_text("stage=green-half\nstep=%s\n" % STEP)


def test_a_reroute_exit_3_is_called_again_through_run_step_which_goes_back_to_reroute_on_the_same_report_4434(step):
    """PRD 038.10 RRT6: reroute.sh is sliced; its wait record names the report and the step."""
    _reroute_wait(step, STEP)
    code, out, err, stages = step(answers={"reroute.sh": (3, "waiting on verdict-red\n")})

    assert (code, stages.names(), out.splitlines()[-1]) == (3, ["reroute.sh"], "seam=reroute code=3 next=run-step.sh 12")
    assert stages.calls[0][1] == ("12", ".tdd/revise-green-1.out")


def test_a_reroute_wait_record_naming_another_step_is_not_resumed_4434(step):
    _reroute_wait(step, "zero ⟦criterion 1⟧")
    code, out, err, stages = step()

    assert (code, stages.names()) == (0, ["green-half.sh", "refactor-half.sh", "step-close.sh"]), err


@pytest.mark.parametrize("line", ["stopped at 1 WRONG_TEST: the case asserts the old rule", REJECTED_GREEN.strip()])
def test_hand_reroute_stops_where_reroute_would_run_never_calling_it_and_reroute_is_outside_the_series_4434(
        step, line):
    """PRD 038.10 RRT8, S2: `--hand reroute` keeps SKILL.md's Green prose path."""
    run_step = importlib.import_module("veri.run_step")
    (step.wt / ".tdd" / "verdict-green.exit").write_text("1\n")
    code, out, err, stages = step(answers={"green-half.sh": (1, line + "\n")}, argv=("12", "--hand", "reroute"))

    assert (code, stages.names(), out.splitlines()[-1]) == (
        1, ["red-half.sh", "green-half.sh"], "seam=reroute code=1 reason=hand next=" + GREEN)
    assert "stage=green-half" in (step.wt / ".tdd" / "issue-12-step").read_text().splitlines()
    assert ("reroute" in run_step.STAGES, run_step.CALLS) == (True, STAGES)
    assert step(argv=("12", "--from", "reroute"))[0] == 2


@pytest.mark.parametrize("said", ["route=revise phase=green", "route=revise phase=red"])
def test_a_route_revise_line_with_an_exit_other_than_1_is_the_reroute_seam_never_a_revise_4434(step, said):
    """Exit codes are the API: only reroute.sh's 1 carries a route; its 2 is no answer, whatever its last line."""
    (step.wt / ".tdd" / "verdict-green.exit").write_text("1\n")
    code, out, err, stages = step(answers={"green-half.sh": (1, REJECTED_GREEN), "reroute.sh": (2, said + "\n")})

    assert (code, stages.names(), out.splitlines()[-1]) == (
        2, ["red-half.sh", "green-half.sh", "reroute.sh"], "seam=reroute code=2 next=" + GREEN)


@pytest.mark.parametrize("argv, reroute, code, last", [
    (("12", "--hand", "reroute"), None, 1, "seam=reroute code=1 reason=hand next=" + GREEN),
    (("12",), (1, "route=revise phase=green\n"), 1, "seam=revise code=1 next=REVISE.md#Revising on a REJECT"),
    (("12",), (1, "stopped at route later two\n"), 1, "seam=reroute code=1 next=" + GREEN),
    (("12",), (2, "stopped at route no answer\n"), 2, "seam=reroute code=2 next=" + GREEN)],
    ids=["hand", "revise-green", "exit-1", "exit-2"])
def test_a_reroute_that_answered_no_reject_keeps_verdict_green_exit_and_green_halfs_rejected_record_4833(
        step, argv, reroute, code, last):
    """Only reroute.sh's 0 and its `route=revise phase=red` answer green's REJECT; the hand seam, `route=revise
    phase=green` and any other exit leave `.tdd/verdict-green.exit` and green-half's rejected record in place."""
    (step.wt / ".tdd" / "verdict-green.exit").write_text("1\n")
    rejected = step.wt / ".tdd" / "issue-12-green-half-rejected-wait"
    answers = {"green-half.sh": (1, REJECTED_GREEN), "revise.sh": (1, "")}
    if reroute is not None:
        answers["reroute.sh"] = reroute

    class Rejecting(Stages):
        def __call__(self, name, *args, **kw):
            if os.path.basename(name) == "green-half.sh":
                rejected.write_text(REJECTED)
            return super().__call__(name, *args, **kw)

    code_, out, err, stages = step(stages=Rejecting(answers), argv=argv)

    assert (code_, out.splitlines()[-1]) == (code, last), out + err
    assert stages.names()[:2] == ["red-half.sh", "green-half.sh"]
    assert ("reroute.sh" in stages.names()) == (reroute is not None)
    assert [(step.wt / ".tdd" / name).exists() for name in ("verdict-green.exit", rejected.name)] == [True, True]


GO_RED_STEP = "Go-red guard: probe `src/run.py` `if stacked:` → `if False:` on `t.py::c` ⟦go-red⟧ ⟦criterion 1⟧"


def test_4443_a_go_red_step_runs_go_red_step_as_its_one_stage_and_ends_on_its_next_line(step):
    code, out, err, stages = step(ledger=LEDGER % GO_RED_STEP,
                                  answers={"go-red-step.sh": (0, "step-tick.sh 12 exit 0\nnext=cycle\n")})

    assert (code, [(c[0], c[1]) for c in stages.calls], out.splitlines()[-1]) == (
        0, [("go-red-step.sh", ("12",))], "next=cycle"), err


GO_RED = "GO-RED.md#A `⟦go-red⟧` step — a mutation probe on its named case"


@pytest.mark.parametrize("argv, text, code_, names, last", [
    (("12", "--hand", "go-red-step"), GO_RED_STEP, 1, [], "seam=go-red-step code=1 reason=hand next=" + GO_RED),
    (("12", "--from", "go-red-step"), GO_RED_STEP, 0, ["go-red-step.sh"], "next=cycle"),
    (("12", "--from", "go-red-step"), STEP, 2, [], None),
    (("12", "--from", "red-half"), GO_RED_STEP, 2, [], None),
])
def test_4443_hand_and_from_go_red_step_and_a_from_across_kinds_is_exit_2(step, argv, text, code_, names, last):
    code, out, err, stages = step(ledger=LEDGER % text, argv=argv, answers={"go-red-step.sh": (0, "next=cycle\n")})

    assert (code, stages.names()) == (code_, names), err
    if last is not None:
        assert out.splitlines()[-1] == last


@pytest.mark.parametrize("code_, last", [(1, "seam=go-red-step code=1 next=" + GO_RED),
                                         (2, "seam=go-red-step code=2 next=" + GO_RED),
                                         (3, "seam=go-red-step code=3 next=run-step.sh 12")])
def test_4443_a_go_red_step_exit_other_than_0_ends_on_its_seam_calling_no_revise(step, code_, last):
    code, out, err, stages = step(ledger=LEDGER % GO_RED_STEP, answers={"go-red-step.sh": (code_, "")})

    assert (code, stages.names(), out.splitlines()[-1]) == (code_, ["go-red-step.sh"], last), err


@pytest.mark.parametrize("text", [
    "SKILL.md routes a `⟦go-red⟧` step to go-red-step.sh ⟦criterion 1⟧",
    "⟦go-red⟧ Go-red guard: probe `src/run.py` `if stacked:` → `if False:` on `t.py::c` ⟦criterion 1⟧",
], ids=["backticked-mention", "leading-marker-only"])
def test_4443_a_step_mentioning_go_red_without_the_trailing_marker_runs_as_a_cycle_step(step, text):
    code, out, err, stages = step(ledger=LEDGER % text)

    assert (code, tuple(stages.names())) == (0, STAGES), err


SKILL_EDIT_STEP = "Edit the unit `skills/tdd/SKILL-EDIT.md` ⟦skill-edit⟧ ⟦criterion 1⟧"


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


def test_4547_a_step_replaced_instead_of_by_a_same_text_added_step_runs_red_half_not_the_replaced_steps_revise(
        step, fake_processes):
    """#4547: ledger.same_step drops ⟦added⟧, so the step add-ledger-step.sh instead-of puts in place of a rejected one
    would read its `<stage>-rejected` record and go straight to the spent revise; the replacement starts fresh."""
    add_ledger_step = importlib.import_module("veri.add_ledger_step")
    ledger = step.wt / ".tdd" / "issue-12.md"
    ledger.write_text(LEDGER % STEP)
    fake_processes.answers({"git log --format=%H %s": (0, "beef plan: scope #12 into 3 steps (#12)\n", ""),
                            "git show beef:./": (0, LEDGER % STEP, "")})
    (step.wt / ".tdd" / "issue-12-green-half-rejected-wait").write_text(
        '{"conductor": null, "at": "verdict-green", "values": {}, "step": "%s"}' % STEP)

    assert add_ledger_step.add(add_ledger_step.Request(str(ledger), "instead-of", "one thing works", ("one thing works",))) == 0
    code, out, err, stages = step(ledger=ledger.read_text())

    assert "one thing works ⟦added⟧" in ledger.read_text()
    assert (code, stages.names()) == (0, list(STAGES)), err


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


def test_4709_a_step_that_only_quotes_diff_checked_in_its_prose_runs_the_cycle_series_not_diff_step(step):
    text = "appends a repair step carrying `⟦branch-repair⟧` and no `⟦diff-checked⟧` ⟦criterion 1⟧"
    code, out, err, stages = step(ledger=LEDGER % text)

    assert (code, stages.names()) == (0, list(STAGES)), err


def test_4709_a_step_only_quoting_a_green_half_unhandled_mark_in_its_prose_does_not_stop_unmodelled(step):
    code, out, err, stages = step(ledger=LEDGER % "document the `⟦ci-repair⟧` mark in `a.md` ⟦criterion 1⟧")

    assert (code, stages.names(), out.splitlines()[-1]) == (0, list(STAGES), "next=cycle"), out + err


def test_4707_a_branch_repair_step_without_diff_checked_runs_the_red_green_series_not_diff_step(step):
    text = "fix what verify-branch rejected: criterion 3 has no case MISSING_TEST: a gear meshes ⟦branch-repair⟧"
    code, out, err, stages = step(ledger=LEDGER % text)

    assert (code, stages.names()) == (0, list(STAGES)), out + err

    (step.wt / ".tdd" / "issue-12-spec.md").write_text("Split runPlan.\n\n## Refactor\n\nRun kind: refactor.\n")
    code, out, err, stages = step(ledger=LEDGER % text)

    assert (code, stages.names()) == (0, list(STAGES)), (stages.names(), out, err)


def test_4885_a_revise_green_stop_on_test_text_calls_reroute_on_verify_greens_reason_never_the_revise_report(step):
    """#4885: a re-verify REJECT naming only frozen test-file text is reroute.sh's, on the verifier's reason; the
    revise-green report holds Green's account, not the finding."""
    (step.wt / ".tdd" / "verdict-green.exit").write_text("1\n")
    stages = Sequenced({"revise.sh": (1, "stopped at 5 TEST_TEXT: .tdd/verify-green.reason\n")},
                       sequence={"green-half.sh": [(1, REJECTED_GREEN), (0, "green-half settled\n")],
                                 "reroute.sh": [(1, "route=revise phase=green\n"), (0, "")]})
    code, out, err, stages = step(stages=stages)

    assert (code, out.splitlines()[-1]) == (0, "next=cycle"), err
    assert stages.names() == ["red-half.sh", "green-half.sh", "reroute.sh", "revise.sh", "reroute.sh",
                              "green-half.sh", "refactor-half.sh", "step-close.sh"]
    assert stages.calls[4][1] == ("12", ".tdd/verify-green.reason")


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


def test_4966_a_resume_after_an_at_ledger_stop_following_a_redone_red_runs_develop_green_with_the_step_unticked(
        step, monkeypatch):
    """The real green_half runs in-process under run_step; only the process boundaries are faked (#4966 criterion 2)."""
    import contextlib
    import io
    import json
    green_half = importlib.import_module("veri.green_half")
    monkeypatch.setattr(importlib.import_module("veri.github_queue"), "incident", lambda: False)
    tdd = step.wt / ".tdd"
    values = {"test_path": "tests/test_a.py", "target_test": "tests/test_a.py::test_one"}
    (tdd / "issue-12-spec.md").write_text("# spec\n")
    (tdd / "issue-12-branch-base").write_text("abc1234\n")
    (tdd / "issue-12-red-half").write_text(
        "step=%s\ntest_path=tests/test_a.py\ntarget_test=tests/test_a.py::test_one\n"
        "red_test_id=tests/test_a.py::test_one\nagainst_unmodified=FAILS\n" % STEP)
    record = tdd / "issue-12-green-half-wait"
    record.write_text(json.dumps({"conductor": None, "at": "verdict-green", "values": values, "step": STEP}))
    (tdd / "verdict-green.exit").write_text("0\n")
    (tdd / "develop-green.exit").write_text("0\n")
    os.utime(record, (1796000000, 1796000000))
    (tdd / "events.jsonl").write_text(json.dumps(
        {"ts": 1796000100, "issue": "12", "step": STEP, "event": "red-setup", "count": "1", "what": ""}) + "\n")
    launched = []

    def boundary(name, *args, cwd=None, env=None, **kw):
        base = os.path.basename(name)
        if base == "green-half.sh":
            captured = io.StringIO()
            with contextlib.redirect_stdout(captured):
                code = green_half.main(list(args))
            return code, captured.getvalue(), ""
        if base == "detach-leaf.sh":
            launched.append(args[1])
        if base == "wait-leaf.sh" and args[:1] == ("develop-green",):
            return 3, "", ""
        if base == "tick-ledger.sh":
            path = os.path.join(cwd, args[1])
            with open(path) as f:
                text = f.read()
            with open(path, "w") as f:
                f.write(text.replace("- [ ] " + args[2], "- [x] " + args[2] + " ⟂ refactor pending", 1))
        if base == "git" and args[:1] == ("log",):
            return 0, "b" * 40 + "\n", ""
        if base == "git" and args == ("rev-parse", "HEAD"):
            return 0, "d" * 40 + "\n", ""
        if base == "stop-requested.sh":
            return 3, "", ""
        if base == "step-close.sh":
            return 0, "next=cycle\n", ""
        return 0, "", ""

    code, out, err, _ = step(stages=boundary)

    assert (launched, code) == (["develop-green"], 3), (out, err)
    assert "- [ ] " + STEP + "\n" in (tdd / "issue-12.md").read_text()


def test_5044_a_call_without_from_while_its_green_half_wait_names_a_live_leaf_calls_green_half_first_never_red_half(
        step):
    import json
    tdd = step.wt / ".tdd"
    (tdd / "conductor.pid").write_text("%d\nstarted\n" % os.getpid())
    (tdd / "issue-12-green-half-wait").write_text(json.dumps(
        {"conductor": {"pid": str(os.getpid()), "started": "started"}, "at": "verdict-green", "values": {},
         "step": STEP}))
    (tdd / "leaf.owner").write_text("%d verify-green\n" % os.getpid())

    code, out, err, stages = step()

    assert stages.names() == ["green-half.sh", "refactor-half.sh", "step-close.sh"], err


DEAD_PID = 2 ** 22 + 1  # above macOS's and Linux's default pid_max: no process answers `kill 0` on it


def test_5044_a_call_without_from_while_another_conductors_green_half_wait_names_a_live_leaf_starts_at_red_half(
        step, monkeypatch):
    import json
    run_step = importlib.import_module("veri.run_step")
    tdd = step.wt / ".tdd"
    (tdd / "conductor.pid").write_text("%d\nstarted\n" % os.getpid())
    (tdd / "issue-12-green-half-wait").write_text(json.dumps(
        {"conductor": {"pid": "1", "started": "earlier"}, "at": "verdict-green", "values": {}, "step": STEP}))
    owner = tdd / "leaf.owner"
    owner.write_text("%d verify-green\n" % os.getpid())
    monkeypatch.setattr(run_step, "SLEEP", lambda _: owner.write_text("%d verify-green\n" % DEAD_PID))

    code, out, err, stages = step()

    assert stages.names()[:1] == ["red-half.sh"], err


def test_5044_a_call_while_an_earlier_calls_leaf_is_alive_and_no_wait_record_resumes_it_waits_for_it_first(
        step, monkeypatch):
    run_step = importlib.import_module("veri.run_step")
    owner = step.wt / ".tdd" / "leaf.owner"
    owner.write_text("%d verify-green\n" % os.getpid())
    seen = []

    def sleep(_):
        seen.append(owner.read_text())
        owner.write_text("%d verify-green\n" % DEAD_PID)
    monkeypatch.setattr(run_step, "SLEEP", sleep, raising=False)

    code, out, err, stages = step()

    assert seen and out.startswith("waited for leaf verify-green (pid %d)\n" % os.getpid()), (out, err)
    assert stages.names() == list(STAGES), err


def test_5044_a_call_whose_leaf_owner_names_a_dead_pid_starts_at_once_and_says_nothing_of_waiting(step, monkeypatch):
    run_step = importlib.import_module("veri.run_step")
    (step.wt / ".tdd" / "leaf.owner").write_text("%d verify-green\n" % DEAD_PID)
    monkeypatch.setattr(run_step, "SLEEP", lambda _: pytest.fail("waited on a dead leaf"), raising=False)

    code, out, err, stages = step()

    assert "waited for leaf" not in out, out
    assert stages.names() == list(STAGES), err


def test_5415_an_elapsed_slice_after_a_stage_stops_with_3_on_waiting_on_the_next_stage_never_calling_it(
        step, monkeypatch):
    run_step = importlib.import_module("veri.run_step")
    now = [1000.0]

    class Slow(Stages):
        def __call__(self, name, *args, **kw):
            now[0] += 5000.0
            return super().__call__(name, *args, **kw)

    monkeypatch.setattr(run_step.time, "monotonic", lambda: now[0])
    monkeypatch.setenv("VERI_RUN_STEP_SLICE", "1")

    code, out, err, stages = step(stages=Slow())

    assert code == 3, err
    assert out.splitlines()[-1] == "waiting on green-half"
    assert stages.names() == ["red-half.sh"]


def test_5415_an_elapsed_slice_when_the_last_stage_finishes_ends_as_an_unelapsed_call_does_on_step_closes_next_line(
        step, monkeypatch):
    run_step = importlib.import_module("veri.run_step")
    now = [1000.0]

    class SlowClose(Stages):
        def __call__(self, name, *args, **kw):
            if os.path.basename(name) == "step-close.sh":
                now[0] += 5000.0
            return super().__call__(name, *args, **kw)

    monkeypatch.setattr(run_step.time, "monotonic", lambda: now[0])
    monkeypatch.setenv("VERI_RUN_STEP_SLICE", "1")

    code, out, err, stages = step(stages=SlowClose())

    assert code == 0, err
    assert out.splitlines()[-1] == "next=cycle"
    assert "waiting on" not in out
    assert stages.names() == list(STAGES)


def test_5415_a_bare_recall_after_the_slice_exit_3_resumes_at_the_stage_it_named_never_at_red_half(
        step, monkeypatch):
    run_step = importlib.import_module("veri.run_step")
    now = [1000.0]

    class Slow(Stages):
        def __call__(self, name, *args, **kw):
            now[0] += 5000.0
            return super().__call__(name, *args, **kw)

    monkeypatch.setattr(run_step.time, "monotonic", lambda: now[0])
    monkeypatch.setenv("VERI_RUN_STEP_SLICE", "1")
    first_code, first_out, _, _ = step(stages=Slow())

    code, out, err, stages = step(stages=Stages(), argv=("12",))

    assert first_code == 3
    assert first_out.splitlines()[-1] == "waiting on green-half"
    assert stages.names()[0] == "green-half.sh"
    assert "red-half.sh" not in stages.names()


@pytest.mark.parametrize("raw", ["0", "abc"])
def test_5415_a_slice_that_is_not_a_whole_number_of_1_or_more_is_exit_2_naming_it_calling_no_stage(
        step, monkeypatch, raw):
    monkeypatch.setenv("VERI_RUN_STEP_SLICE", raw)

    code, out, err, stages = step()

    assert code == 2
    assert "VERI_RUN_STEP_SLICE" in err
    assert stages.names() == []


def test_5415_a_slice_larger_than_the_elapsed_time_is_honoured_and_stops_no_stage(step, monkeypatch):
    run_step = importlib.import_module("veri.run_step")
    now = [1000.0]

    class Slow(Stages):
        def __call__(self, name, *args, **kw):
            now[0] += 5000.0
            return super().__call__(name, *args, **kw)

    monkeypatch.setattr(run_step.time, "monotonic", lambda: now[0])
    monkeypatch.setenv("VERI_RUN_STEP_SLICE", "60000")

    code, out, err, stages = step(stages=Slow())

    assert code == 0, err
    assert "waiting on" not in out
    assert stages.names() == list(STAGES)


@pytest.mark.parametrize("jump, stops", [(1019.0, False), (1020.0, True)])
def test_5415_an_unset_slice_defaults_to_1020_seconds(step, monkeypatch, jump, stops):
    run_step = importlib.import_module("veri.run_step")
    now = [1000.0]

    class Jump(Stages):
        def __call__(self, name, *args, **kw):
            now[0] += jump if os.path.basename(name) == "red-half.sh" else 0.0
            return super().__call__(name, *args, **kw)

    monkeypatch.setattr(run_step.time, "monotonic", lambda: now[0])
    monkeypatch.delenv("VERI_RUN_STEP_SLICE", raising=False)

    code, out, err, stages = step(stages=Jump())

    assert (code, out.splitlines()[-1] == "waiting on green-half") == ((3, True) if stops else (0, False)), (out, err)


def test_6458_a_green_half_resume_whose_red_target_test_is_still_in_its_file_starts_at_green_half(step):
    (step.wt / "tests").mkdir()
    (step.wt / "tests" / "test_a.py").write_text("def test_one():\n    assert False\n")
    (step.wt / ".tdd" / "issue-12-step").write_text("stage=green-half\nstep=%s\n" % STEP)
    (step.wt / ".tdd" / "issue-12-red-half").write_text(
        "step=%s\ntest_path=tests/test_a.py\ntarget_test=test_one\n"
        "red_test_id=tests/test_a.py::test_one\nagainst_unmodified=FAILS\n" % STEP)

    code, out, err, stages = step({"git": (0, " M tests/test_a.py\n")})

    assert (code, [name for name in stages.names() if name in STAGES]) == (
        0, ["green-half.sh", "refactor-half.sh", "step-close.sh"]), (out, err)


def test_6458_a_green_half_resume_whose_red_target_test_was_discarded_starts_at_red_half(step):
    (step.wt / "tests").mkdir()
    (step.wt / "tests" / "test_a.py").write_text("def test_zero():\n    assert True\n")
    (step.wt / ".tdd" / "issue-12-step").write_text("stage=green-half\nstep=%s\n" % STEP)
    (step.wt / ".tdd" / "issue-12-red-half").write_text(
        "step=%s\ntest_path=tests/test_a.py\ntarget_test=test_one\n"
        "red_test_id=tests/test_a.py::test_one\nagainst_unmodified=FAILS\n" % STEP)

    code, out, err, stages = step()

    assert (code, [name for name in stages.names() if name in STAGES]) == (0, list(STAGES)), (out, err)


def test_6458_a_green_half_resume_whose_generated_title_red_target_is_in_a_changed_test_file_starts_at_green_half(step):
    (step.wt / "tests").mkdir()
    (step.wt / "tests" / "a.test.js").write_text('it.each([1, 2])("adds %i", (n) => expect(n).toBe(0));\n')
    (step.wt / ".tdd" / "issue-12-step").write_text("stage=green-half\nstep=%s\n" % STEP)
    (step.wt / ".tdd" / "issue-12-red-half").write_text(
        "step=%s\ntest_path=tests/a.test.js\ntarget_test=adds 1\n"
        "red_test_id=tests/a.test.js::adds 1\nagainst_unmodified=FAILS\n" % STEP)

    code, out, err, stages = step({"git": (0, " M tests/a.test.js\n")})

    assert (code, [name for name in stages.names() if name in STAGES]) == (0, list(STAGES[1:])), (out, err)


def test_6458_a_step_close_resume_of_a_refactor_pending_step_whose_red_target_test_is_undefined_starts_at_step_close(
        step):
    (step.wt / "tests").mkdir()
    (step.wt / "tests" / "test_a.py").write_text("def test_zero():\n    assert True\n")
    (step.wt / ".tdd" / "issue-12-step").write_text("stage=step-close\nstep=%s\n" % STEP)
    (step.wt / ".tdd" / "issue-12-red-half").write_text(
        "step=%s\ntest_path=tests/test_a.py\ntarget_test=test_one\n"
        "red_test_id=tests/test_a.py::test_one\nagainst_unmodified=FAILS\n" % STEP)

    code, out, err, stages = step({"git": (0, "")}, ledger=PENDING)

    assert (code, [name for name in stages.names() if name in STAGES]) == (0, ["step-close.sh"]), (out, err)


@pytest.mark.parametrize("content", ["one() { false; }\n", None], ids=["present-unchanged", "absent"])
def test_6458_a_green_half_resume_whose_unreadable_kind_red_target_file_is_unchanged_starts_at_red_half(step, content):
    (step.wt / "tests").mkdir()
    if content is not None:
        (step.wt / "tests" / "t.sh").write_text(content)
    (step.wt / ".tdd" / "issue-12-step").write_text("stage=green-half\nstep=%s\n" % STEP)
    (step.wt / ".tdd" / "issue-12-red-half").write_text(
        "step=%s\ntest_path=tests/t.sh\ntarget_test=one\n"
        "red_test_id=tests/t.sh::one\nagainst_unmodified=FAILS\n" % STEP)

    code, out, err, stages = step({"git": (0, "")})

    assert (code, [name for name in stages.names() if name in STAGES]) == (0, list(STAGES)), (out, err)


def test_6458_a_green_half_resume_whose_unreadable_kind_red_target_file_is_changed_starts_at_green_half(step):
    (step.wt / "tests").mkdir()
    (step.wt / "tests" / "t.sh").write_text("one() { false; }\n")
    (step.wt / ".tdd" / "issue-12-step").write_text("stage=green-half\nstep=%s\n" % STEP)
    (step.wt / ".tdd" / "issue-12-red-half").write_text(
        "step=%s\ntest_path=tests/t.sh\ntarget_test=one\n"
        "red_test_id=tests/t.sh::one\nagainst_unmodified=FAILS\n" % STEP)

    code, out, err, stages = step({"git": (0, " M tests/t.sh\n")})

    assert (code, [name for name in stages.names() if name in STAGES]) == (0, list(STAGES[1:])), (out, err)


@pytest.mark.parametrize("path, content, target", [
    ("tests/test_a.py", "def test_one():\n    assert True\n", "test_one"),
    ("tests/test_a.py",
     "import pytest\n\n\n@pytest.mark.parametrize(\"n\", [1, 2])\ndef test_one(n):\n    assert n\n", "test_one[3]"),
    ("pkg/a_test.go",
     "package a\n\nimport \"testing\"\n\nfunc TestOne(t *testing.T) {\n\tt.Run(\"one\", func(t *testing.T) {})\n}\n",
     "TestOne/two"),
], ids=["edited-case", "new-parametrized-case", "new-go-subtest"])
def test_6458_a_green_half_resume_whose_red_target_test_file_is_unchanged_starts_at_red_half(
        step, path, content, target):
    (step.wt / path).parent.mkdir()
    (step.wt / path).write_text(content)
    (step.wt / ".tdd" / "issue-12-step").write_text("stage=green-half\nstep=%s\n" % STEP)
    (step.wt / ".tdd" / "issue-12-red-half").write_text(
        "step=%s\ntest_path=%s\ntarget_test=%s\nred_test_id=%s::%s\nagainst_unmodified=FAILS\n"
        % (STEP, path, target, path, target))

    code, out, err, stages = step({"git": (0, "")})

    assert (code, [name for name in stages.names() if name in STAGES]) == (0, list(STAGES)), (out, err)


def test_6458_a_green_half_resume_whose_class_qualified_red_target_is_in_a_changed_test_file_starts_at_green_half(step):
    (step.wt / "tests").mkdir()
    (step.wt / "tests" / "test_a.py").write_text("class TestA:\n    def test_one(self):\n        assert False\n")
    (step.wt / ".tdd" / "issue-12-step").write_text("stage=green-half\nstep=%s\n" % STEP)
    (step.wt / ".tdd" / "issue-12-red-half").write_text(
        "step=%s\ntest_path=tests/test_a.py\ntarget_test=TestA::test_one\n"
        "red_test_id=tests/test_a.py::TestA::test_one\nagainst_unmodified=FAILS\n" % STEP)

    code, out, err, stages = step({"git": (0, " M tests/test_a.py\n")})

    assert (code, [name for name in stages.names() if name in STAGES]) == (0, list(STAGES[1:])), (out, err)


def test_6458_a_green_half_resume_whose_red_test_id_names_no_file_takes_the_changed_file_from_test_path(step):
    report = importlib.import_module("veri.report")
    (step.wt / "tests").mkdir()
    (step.wt / "tests" / "test_a.py").write_text("class TestA:\n    def test_one(self):\n        assert False\n")
    (step.wt / ".tdd" / "issue-12-step").write_text("stage=green-half\nstep=%s\n" % STEP)
    (step.wt / ".tdd" / "issue-12-red-half").write_text(
        "step=%s\ntest_path=tests/test_a.py\ntarget_test=TestA::test_one\n"
        "red_test_id=%s\nagainst_unmodified=FAILS\n"
        % (STEP, report.red_test_id(RED_TEST_PATH, "TestA::test_one")))

    code, out, err, stages = step({"git": (0, " M tests/test_a.py\n")})

    assert (code, [name for name in stages.names() if name in STAGES]) == (0, list(STAGES[1:])), (out, err)


def test_6458_a_green_half_resume_whose_changed_red_target_file_git_lists_c_quoted_starts_at_green_half(step):
    (step.wt / "tests").mkdir()
    (step.wt / "tests" / "test_é.py").write_text("def test_one():\n    assert False\n", encoding="utf-8")
    (step.wt / ".tdd" / "issue-12-step").write_text("stage=green-half\nstep=%s\n" % STEP, encoding="utf-8")
    (step.wt / ".tdd" / "issue-12-red-half").write_text(
        "step=%s\ntest_path=tests/test_é.py\ntarget_test=test_one\n"
        "red_test_id=tests/test_é.py::test_one\nagainst_unmodified=FAILS\n" % STEP, encoding="utf-8")

    code, out, err, stages = step({"git": (0, ' M "tests/test_\\303\\251.py"\n')})

    assert (code, [name for name in stages.names() if name in STAGES]) == (0, list(STAGES[1:])), (out, err)


def test_6483_a_step_close_reject_leaving_a_refactor_half_rejected_record_calls_revise_refactor_then_both_again(step):
    rejected = step.wt / ".tdd" / "issue-12-refactor-half-rejected-wait"

    class RejectedAtClose(Stages):
        def __call__(self, name, *args, **kw):
            code, out, err = super().__call__(name, *args, **kw)
            base = os.path.basename(name)
            if base == "revise.sh":
                rejected.unlink()
            if base == "step-close.sh" and self.names().count(base) == 1:
                rejected.write_text(REJECTED.replace("verdict-green", "verdict-refactor"))
                return 1, "stopped at 6 verdict-test-change exit 1\n", ""
            return code, out, err

    code, out, err, stages = step(stages=RejectedAtClose())

    assert stages.names() == list(STAGES) + ["revise.sh", "refactor-half.sh", "step-close.sh"], (out, err)
    assert stages.calls[4][1] == ("12", "refactor")
    assert (code, out.splitlines()[-1]) == (0, "next=cycle")


def test_6483_a_step_close_exit_1_leaving_no_rejected_record_calls_no_revise_and_ends_on_its_seam(step):
    class RefusedOnce(Stages):
        def __call__(self, name, *args, **kw):
            code, out, err = super().__call__(name, *args, **kw)
            if os.path.basename(name) == "step-close.sh" and self.names().count("step-close.sh") == 1:
                return 1, "stopped at 6 rerecord-refactored exit 1\n", ""
            return code, out, err

    code, out, err, stages = step(stages=RefusedOnce())

    assert stages.names() == list(STAGES), (out, err)
    assert (code, out.splitlines()[-1]) == (1, "seam=step-close code=1 next=REFACTOR-LOOP.md")


def test_6483_run_step_called_again_while_step_closes_refactor_revise_waits_goes_back_to_revise_never_to_step_close(
        step):
    rejected = step.wt / ".tdd" / "issue-12-refactor-half-rejected-wait"

    class RejectedAtClose(Stages):
        def __call__(self, name, *args, **kw):
            code, out, err = super().__call__(name, *args, **kw)
            if os.path.basename(name) == "step-close.sh":
                rejected.write_text(REJECTED.replace("verdict-green", "verdict-refactor"))
                return 1, "stopped at 6 verdict-test-change exit 1\n", ""
            return code, out, err

    waiting = {"revise.sh": (3, "waiting on revise-refactor-1\n")}
    first = step(stages=RejectedAtClose(waiting), ledger=PENDING)

    code, out, err, stages = step(stages=RejectedAtClose(waiting), ledger=PENDING)

    assert first[3].names() == ["refactor-half.sh", "step-close.sh", "revise.sh"], first[1:3]
    assert (code, stages.names(), out.splitlines()[-1]) == (3, ["revise.sh"], "seam=revise code=3 next=run-step.sh 12")
    assert stages.calls[0][1] == ("12", "refactor")


def test_6483_a_test_change_reject_with_the_refactor_revise_budget_spent_stops_on_revises_budget_launching_no_revise(
        step, monkeypatch, tmp_path):
    monkeypatch.delenv("REVISE_BUDGET", raising=False)
    earlier = "zero works ⟦criterion 9⟧"
    tdd = step.wt / ".tdd"
    ledger = "# Plan for #12\n\n- [x] %s\n- [x] %s ⟂ refactor pending\n- [ ] two ⟦criterion 2⟧\n" % (earlier, STEP)
    key = hashlib.sha256(earlier.encode()).hexdigest()[:16]
    (tdd / ("tests-frozen-%s.record" % key)).write_text(
        "format: 2\ncase: test_a\nbody: tests/test_a.py\ttest_a\t%s\n" % ("0" * 64))
    (tdd / "verify-refactor.log").write_text("FLAGS: none\nVERDICT: PASS\n")
    (tdd / "issue-12-refactor-half").write_text(
        "step=%s\ngreen_sha=%s\ncount=1\nbudget=5\nstopped=nothing-left\ntouched=tests/test_a.py\n" % (STEP, "d" * 40))
    (tdd / "issue-12-red-half").write_text("step=%s\ntest_path=tests/test_a.py\ntarget_test=test_a\n" % STEP)
    (tdd / "issue-12-green-half").write_text("step=%s\ntest_path=tests/test_a.py\n" % STEP)
    (tdd / "issue-12-spec.md").write_text("# spec\n")
    (tmp_path / ".git").mkdir()
    (tmp_path / ".tdd" / "issue-12-branch-base").write_text("c" * 40 + "\n")
    (tdd / "verify-test-change.reason").write_text("test_a lost a check\nVERDICT: REJECT\n")
    (tdd / "events.jsonl").write_text("".join(
        json.dumps({"event": "revise", "actor": "conductor", "step": STEP, "phase": "refactor", "attempt": k,
                    "budget": "2"}) + "\n" for k in ("1", "2")))
    modules = {"step-close.sh": "veri.step_close", "revise.sh": "veri.revise"}
    answers = {"wait-leaf.sh": (1, ""), "same-reject.sh": (1, ""), "stop-requested.sh": (3, "")}

    class RealCloseAndRevise(Stages):
        def __call__(self, name, *args, cwd=None, env=None, **kw):
            base = os.path.basename(name)
            code, out, err = super().__call__(name, *args, cwd=cwd, env=env, **kw)
            if base in modules:
                said = io.StringIO()
                with contextlib.redirect_stdout(said):
                    code = importlib.import_module(modules[base]).main(list(args))
                return code, said.getvalue(), ""
            if base == "tests-frozen.sh":
                return 1, "test_a (%s)\n" % earlier, "skipped: tests/test_a.py test_a (an assertion changed)\n"
            if base == "git":
                return 0, "d" * 40 + "\n" if args[:2] == ("log", "-1") else "", ""
            return code, out, err

    code, out, err, stages = step(argv=("12", "--from", "step-close"), ledger=ledger,
                                  stages=RealCloseAndRevise(answers))

    assert (code, out.splitlines()[-1]) == (1, "seam=revise code=1 next=" + REVISE), (out, err)
    assert "stopped at budget REVISE_BUDGET=2 attempts spent" in out.splitlines()
    assert [c[1][1] for c in stages.calls if c[0] == "detach-leaf.sh"] == ["verdict-test-change"]


def test_6483_after_a_test_change_reject_and_a_passing_revise_refactor_half_finishes_from_step_closes_record(
        step, monkeypatch, tmp_path):
    monkeypatch.delenv("REVISE_BUDGET", raising=False)
    earlier = "zero works ⟦criterion 9⟧"
    tdd = step.wt / ".tdd"
    ledger = "# Plan for #12\n\n- [x] %s\n- [x] %s ⟂ refactor pending\n- [ ] two ⟦criterion 2⟧\n" % (earlier, STEP)
    key = hashlib.sha256(earlier.encode()).hexdigest()[:16]
    (tdd / ("tests-frozen-%s.record" % key)).write_text(
        "format: 2\ncase: test_a\nbody: tests/test_a.py\ttest_a\t%s\n" % ("0" * 64))
    (tdd / "verify-refactor.log").write_text("FLAGS: none\nVERDICT: PASS\n")
    (tdd / "issue-12-refactor-half").write_text(
        "step=%s\ngreen_sha=%s\ncount=1\nbudget=5\nstopped=nothing-left\ntouched=tests/test_a.py\n" % (STEP, "d" * 40))
    (tdd / "issue-12-red-half").write_text("step=%s\ntest_path=tests/test_a.py\ntarget_test=test_a\n" % STEP)
    (tdd / "issue-12-green-half").write_text("step=%s\ntest_path=tests/test_a.py\n" % STEP)
    (tdd / "issue-12-spec.md").write_text("# spec\n")
    (tmp_path / ".git").mkdir()
    (tmp_path / ".tdd" / "issue-12-branch-base").write_text("c" * 40 + "\n")
    (tdd / "verify-test-change.reason").write_text("test_a lost a check\nVERDICT: REJECT\n")
    modules = {"step-close.sh": "veri.step_close", "revise.sh": "veri.revise", "refactor-half.sh": "veri.refactor_half"}

    class RealStages(Stages):
        def __call__(self, name, *args, cwd=None, env=None, **kw):
            base = os.path.basename(name)
            code, out, err = super().__call__(name, *args, cwd=cwd, env=env, **kw)
            if base in modules and not (base == "step-close.sh" and self.names().count(base) > 1):
                said = io.StringIO()
                with contextlib.redirect_stdout(said):
                    code = importlib.import_module(modules[base]).main(list(args))
                return code, said.getvalue(), ""
            if base == "detach-leaf.sh" and args[1] == "revise-refactor-1":
                (tdd / "revise-refactor-1.out").write_text("RESULT: put the check back\n")
            if base == "wait-leaf.sh":
                return int(args[0] == "verdict-test-change"), "", ""
            if base == "extract-result.sh":
                return 0, "FLAGS: none\nVERDICT: PASS\n", ""
            if base == "tests-frozen.sh":
                return 1, "test_a (%s)\n" % earlier, "skipped: tests/test_a.py test_a (an assertion changed)\n"
            if base == "git":
                return 0, "d" * 40 + "\n" if args[:2] == ("log", "-1") else "", ""
            if base == "stop-requested.sh":
                return 3, "", ""
            return code, out, err

    code, out, err, stages = step(argv=("12", "--from", "step-close"), ledger=ledger, stages=RealStages())

    assert (code, out.splitlines()[-1]) == (0, "next=cycle"), (out, err)
    ran = [name for name in stages.names() if name in modules]
    assert ran == ["step-close.sh", "revise.sh", "refactor-half.sh", "step-close.sh"], (out, err)
    settled = (tdd / "issue-12-refactor-half").read_text().splitlines()
    assert {"step=" + STEP, "count=1", "budget=5", "stopped=nothing-left"} <= set(settled), settled
    assert not (tdd / "issue-12-refactor-half-rejected-wait").exists()
    assert not [line for line in settled if line.startswith("uncovered_spec=")], settled
    assert not [c[1] for c in stages.calls if c[0] == "comment.sh" and c[1][:2] == ("12", "refactor")], stages.calls
    assert (tdd / "refactor-half-note.md").read_text() == (
        "refactor 1/5\nStopped: nothing-left\nStructural (0):\nCosmetic (0):\n")


@pytest.mark.parametrize("closed, last", [(2, "seam=step-close code=2 next=REFACTOR-LOOP.md"),
                                          (3, "seam=step-close code=3 next=run-step.sh 12")])
def test_6483_a_step_close_exit_other_than_1_beside_a_refactor_half_rejected_record_calls_no_revise(step, closed, last):
    rejected = step.wt / ".tdd" / "issue-12-refactor-half-rejected-wait"

    class RejectedAtClose(Stages):
        def __call__(self, name, *args, **kw):
            code, out, err = super().__call__(name, *args, **kw)
            if os.path.basename(name) == "step-close.sh":
                rejected.write_text(REJECTED.replace("verdict-green", "verdict-refactor"))
                return closed, "stopped at 6 verdict-test-change exit %d\n" % closed, ""
            return code, out, err

    code, out, err, stages = step(stages=RejectedAtClose())

    assert stages.names() == list(STAGES), (out, err)
    assert (code, out.splitlines()[-1]) == (closed, last)


@pytest.mark.parametrize("stage, phase, text, before, next_", [
    ("red-half", "red", STEP, [], "RED.md"),
    ("green-half", "green", STEP, ["red-half.sh"], GREEN),
    ("diff-step", "diff", DIFF_STEPS[0], [], DIFF)])
def test_6735_a_needs_value_stop_over_an_earlier_verdict_reject_ends_on_the_stages_seam_with_no_revise_or_reroute(
        step, stage, phase, text, before, next_):
    (step.wt / ".tdd" / ("verdict-%s.exit" % phase)).write_text("1\n")
    stopped = "stopped at 1 NEEDS_VALUE: the release date of v2 | the repository does not hold it\n"

    code, out, err, stages = step(ledger=LEDGER % text, answers={
        stage + ".sh": (1, stopped), "revise.sh": (1, "stopped at 3 IMPOSSIBLE\n"),
        "reroute.sh": (1, "stopped at route later\n")})

    last = out.splitlines()[-1]
    assert (code, stages.names()) == (1, before + [stage + ".sh"]), err
    assert last.startswith("seam=%s code=1 " % stage) and last.endswith("next=" + next_), last
