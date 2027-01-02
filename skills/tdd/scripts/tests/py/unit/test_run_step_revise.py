"""In-process cases for veri/run_step.py: a stage's reject and the revise call it leads to (#4433, #6483)."""
import contextlib
import hashlib
import importlib
import io
import json
import os

import pytest
from run_step_support import DIFF, DIFF_STEPS, GREEN, LEDGER, PENDING, REJECTED, REVISE, STAGES, STEP, Stages, make_step


@pytest.fixture
def step(monkeypatch, run_cli, tmp_path):
    return make_step(monkeypatch, run_cli, tmp_path)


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
