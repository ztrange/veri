"""In-process cases for veri/run_step.py: a green stop or reject that goes to reroute (#4434)."""
import importlib
import os

import pytest
from run_step_support import GREEN, PENDING, REJECTED, REVISE, STAGES, STEP, Stages, make_step


@pytest.fixture
def step(monkeypatch, run_cli, tmp_path):
    return make_step(monkeypatch, run_cli, tmp_path)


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
