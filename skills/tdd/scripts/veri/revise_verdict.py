"""revise.sh's re-verify launch and the recording a revised verdict's PASS makes (REVISE.md sub-step 5)."""
import contextlib
import os

import diff_step
import fused
import fused_step
import green_half
import red_half
import refactor_half
import report as leaf_report

NAME = "revise"
SPEC = ".tdd/issue-%s-spec.md"


def launch_red(where, ctx, settled):
    red_half.launch_verdict(where, ctx.n, ctx.wt, settled, ctx.step, ctx.values)


def launch_diff(where, ctx, settled):
    diff_step.launch_verdict(where, ctx.n, ctx.wt, settled, ctx.step, ctx.values)


LAUNCH = {"red": launch_red, "green": green_half.launch_verdict,
          "refactor": refactor_half.launch_verdict, "diff": launch_diff}
SKIPPED = "skipped"  # a re-verify the run switched off
STAGES = {"red": "red-half", "green": "green-half", "refactor": "refactor-half", "diff": "diff-step"}


def read(wt, path):
    with open(os.path.join(wt, path), encoding="utf-8", errors="replace") as f:
        return f.read()


def launch_pin(where, ctx, settled, ids=None):
    """verdict-pin over <ids>; else the step's own Red case as one id, a pin step's included (#3324)."""
    n, wt, step, values = ctx
    fused.launch(where, wt, "verdict-pin", "run-verdict.sh", "--step", step, "--fast-cmd", settled["fast_cmd"],
                 "--branch-base", fused_step.branch_base(where, wt, n), "pin",
                 SPEC % n, *(ids or [leaf_report.red_test_id(values["test_path"], values["target_test"])]),
                 env=fused.step_env(n, step, VERI_TEST_CMD=settled["fast_cmd"]), out=".tdd/verify-pin.reason",
                 err=".tdd/verify-pin.err")


def verify(ctx, settled, as_phase=None, ids=None):
    """REVISE.md sub-step 5's re-verify: verdict-<phase> launched by the phase stage's own launch, so it takes exactly
    that stage's run-verdict.sh arguments and the run's recorded branch base (RVS13). The leaf launched, or SKIPPED
    with the phase switched off (ADR-0033): its skip marked and `skipped` written to its exit file, as the stage
    does."""
    n, wt, step, values = ctx
    phase = as_phase or values["phase"]
    if fused_step.verify_switched_off(wt, n, phase):
        fused.mark("5", wt, n, step, "verify-%s-skipped" % phase, "reason=switched-off")
        with open(os.path.join(wt, ".tdd", "verdict-%s.exit" % phase), "w") as f:
            f.write("skipped\n")
        return SKIPPED
    if as_phase:
        launch_pin("5", ctx, settled, ids)
    else:
        LAUNCH[phase]("5", ctx, settled)
    fused.save_wait(wt, n, NAME, "verdict-" + phase, values)
    return "verdict-" + phase


def recorded(ctx):
    """A revised red's PASS records the step's frozen tests and red-setup (REVISE.md sub-step 5); tests-frozen.sh exit
    1 is a REJECT that spends the attempt, its stdout the reason (False). A HOLDS step's (no test_path) wrote no test,
    so only red-setup is recorded (PRD 044.2). True for every other phase."""
    n, wt, step, values = ctx
    if values["phase"] != "red":
        return True
    if wrote_no_test(values) or frozen(ctx):
        fused.checked("5", fused.script("red-setup.sh"), "record", n, cwd=wt, ok=(0, 2, 3),
                      stdin=read(wt, ".tdd/revise-red-%d.out" % values["k"]))
        return True
    return False


def wrote_no_test(values):
    """A step whose own develop-red.out says `AGAINST_UNMODIFIED: HOLDS` names no TEST_PATH: it wrote no test, so its
    red revise restores and freezes none (PRD 044.2)."""
    return values["test_path"] is None


def frozen(ctx):
    """tests-frozen.sh record of the step's Red case: True recorded; False its exit 1, its stdout the reason."""
    n, wt, step, values = ctx
    red_test_id = leaf_report.red_test_id(values["test_path"], values["target_test"])
    paths = [values["test_path"]]
    rerouted = rerouted_red(wt, n, step)
    if rerouted is not None:
        paths = list(dict.fromkeys(rerouted["rerouted"] + paths))
        if rewrote_rerouted_case(values, rerouted):
            red_test_id = leaf_report.red_test_id(rerouted["test_path"], rerouted["target_test"])
    code, said, _ = fused.call(fused.script("tests-frozen.sh"), "record", "--step", step, "--red-case", red_test_id,
                               *paths, cwd=wt)
    if code == 1:
        with open(os.path.join(wt, ".tdd", "verify-red.reason"), "w") as f:
            f.write(said)
        return False
    if code != 0:
        raise fused.Stop("5", fused.label("tests-frozen.sh", "record", "--step", step) + " exit %d" % code, code)
    return True


def rewrote_rerouted_case(values, rerouted):
    """True when a rerouted step's red revise rewrote a rerouted case in place: its revised TARGET_TEST is a case the
    route named (the record's `cases`), so the step's own Red case (PRD 038.10) was left where it was. A revised
    TEST_PATH among the rerouted paths proves nothing: the own case moved into one of them is a new case (#5441)."""
    return values["target_test"] in rerouted.get("cases", [])


def rerouted_red(wt, n, step):
    """red-half's rejected record when reroute.sh left it for a REJECT of a rerouted case (its `rerouted` test paths,
    PRD 038.10 RRT5): the step's own test_path and target_test, and those paths; else None."""
    rejected = fused_step.rejected(wt, n, "red-half", step)
    return rejected[1] if rejected is not None and "rerouted" in rejected[1] else None


def finish(ctx, at):
    """REVISE.md sub-step 5 on a PASS: the revised verdict's comment, then the phase stage's wait record re-saved at
    <at>, so the stage called again finishes as after its own PASS: at its verdict, or at SKIPPED past a switched-off
    one with its verify comment `posted`, which no stage step names, so the stage goes straight to its finish. The
    values are the stage's rejected record's, red's and green's test replaced by the revised one; the rejected record
    is removed."""
    n, wt, step, values = ctx
    phase = values["phase"]
    stage = STAGES[phase]
    fused.checked("5", fused.script("comment.sh"), n, "verify-revised", phase, cwd=wt)
    rejected = fused_step.rejected(wt, n, stage, step)
    kept = dict(rejected[1] if rejected else {})
    if phase == "diff":
        kept["leaf"] = "revise-diff-%d" % values["k"]  # the leaf that made the step's last commit, for the flip
    elif phase != "refactor" and not ("rerouted" in kept and rewrote_rerouted_case(values, kept)):
        kept.update(test_path=values["test_path"], target_test=values["target_test"])
    kept["revised"] = True
    if at == SKIPPED:
        kept["posted"] = True
    fused.save_wait(wt, n, stage, at, kept, step)
    with contextlib.suppress(FileNotFoundError):
        os.remove(fused.wait_record(wt, n, stage + "-rejected"))
    return 0
