"""In-process cases for veri/run_step.py: the stages a step's kind sends it to (refactor spec, diff-checked, go-red,
replaced and quoting steps)."""
import importlib
import os

import pytest
from run_step_support import DIFF, DIFF_STEPS, GO_RED_STEP, GREEN, LEDGER, STAGES, STEP, Stages, make_step


@pytest.fixture
def step(monkeypatch, run_cli, tmp_path):
    return make_step(monkeypatch, run_cli, tmp_path)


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
