"""revise.sh's computation, run in-process: REVISE.md's revise loop for one rejected phase (sub-steps 1-5), sliced
like the fused halves of a step (PRD 038.9)."""
if __name__ == "__main__": __import__("runpy").run_path(__import__("sys").path[0] + "/pycache_prefix.py")
import os
import re
import shutil
import sys

import caller_breaks
import event_log
import fused
import fused_step
import ledger
import red_half
import revise_checks
import revise_verdict
import tunables
import wrong_test_route
from next_pending_refactor import refactor_pending

NAME = revise_verdict.NAME
USAGE = "usage: revise.sh <n> <phase>  (phase: red, green, refactor or diff)"
PHASES = ("red", "green", "refactor", "diff")
SKIPPED = revise_verdict.SKIPPED
STAGES = revise_verdict.STAGES
# The verifier line naming a case renamed and changed (#2594): the plan split is the conductor's, never an attempt.
RENAMED = "step renamed and changed test cases, so the step must be split"
SPEC = revise_verdict.SPEC
LEDGER = revise_checks.LEDGER

# The $S/ scripts this call makes, in the order each is first made.
CALLS = ("build-develop-prompt.sh", "comment.sh", "event.sh", "stop-requested.sh", "detach-leaf.sh", "supervise.sh",
         "run-leaf.sh", "wait-leaf.sh", "step-cost.sh", "step-budget.sh", "tests-frozen.sh", fused_step.COPIED_CODE,
         "run-verdict.sh", "same-reject.sh", "restore-production.sh", "extract-result.sh", "red-divergence.sh",
         "preserve-attempt.sh", "red-setup.sh")


def main(argv):
    if len(argv) != 2 or not argv[0].isdigit() or argv[1] not in PHASES:
        sys.stderr.write(USAGE + "\n")
        return 2
    try:
        with fused.quiet():
            return run(*argv)
    except fused.Stop as stop:
        return fused.stopped(stop)
    except fused.Waiting as waiting:
        sys.stdout.write("waiting on %s\n" % waiting.name)
        return 3


def run(n, phase):
    given = fused_step.inputs(NAME + ".sh", n, LEDGER, SPEC)
    if given is None:
        return 2
    settled, wt = given
    # A red reroute inside a refactor loop is revised on the step run-step.sh works on,
    # never the next unchecked (#4734).
    step = fused_step.first_step(wt, n, refactor_pending) if phase == "refactor" else fused_step.open_step(wt, n)
    resumed = fused.load_wait(wt, n, NAME)
    if resumed is None:
        opened = fused_step.StepRun(n, wt, step, {})
        k = spent(wt, step, phase) + 1
        judged = start(opened, phase, k)
        if judged is None:
            return 1
        ctx = opened._replace(values=dict(judged, phase=phase, k=k))
        at = attempt(ctx, settled)
    else:
        at, values = resumed
        ctx = fused_step.StepRun(n, wt, step, values)
    return revise_until_passed(ctx, at, settled)


def revise_until_passed(ctx, at, settled):
    """From the wait <at> on: each attempt's re-verify, then the next attempt, until a PASS is finished."""
    while True:
        at = launched_verify(ctx, at, settled)
        if at is not None:
            if reverified(ctx, at):
                return revise_verdict.finish(ctx, at)
        ctx = ctx._replace(values=dict(ctx.values, k=ctx.values["k"] + 1))
        at = attempt(ctx, settled)


def launched_verify(ctx, at, settled):
    """The re-verify that the wait <at> leads to, launched once the revise leaf's checks and its caller breaks pass;
    None when one of them spends the attempt."""
    n, wt, step, values = ctx
    if at.startswith("revise-"):
        code = fused.wait(wt, n, NAME, at)
        if code != 0:
            raise fused.Stop("3", "wait-leaf.sh %s exit %d" % (at, code), code)
        if values["phase"] not in ("refactor", "diff"):  # REVISE.md *The diff phase*: no step-cost line
            fused_step.cost_check(wt, step)
        at = revise_checks.checks(ctx, settled)
    if at == caller_breaks.LOOK:
        at = revise_checks.after_caller_breaks(ctx, settled)
    return at


def reverified(ctx, at):
    """The re-verify <at>'s answer: True on a recorded PASS; False on a REJECT that spends the attempt; a green REJECT
    reroute.sh takes, or any other exit, stops."""
    n, wt, step, values = ctx
    code = 0 if at == SKIPPED else fused.wait(wt, n, NAME, at)
    if code not in (0, 1):
        raise fused.Stop("5", "wait-leaf.sh %s exit %d" % (at, code), code)
    if code == 0 and revise_verdict.recorded(ctx, at):
        return True
    if code == 1 and at == red_half.VERDICT_PIN:
        red_half.carry_pin_reason(wt)
    if code == 1 and values["phase"] == "green":
        try:
            reason = revise_verdict.read(wt, VERIFY_GREEN_REASON)
        except OSError:
            reason = ""
        if re.search(r"^TEST_TEXT:", reason, re.M) and not wrong_test_route.production_finding(reason):
            raise fused.Stop("5", "TEST_TEXT: " + VERIFY_GREEN_REASON, 1)
    return False


VERIFY_GREEN_REASON = ".tdd/verify-green.reason"


def start(ctx, phase, k):
    """The values the rejected verifier judged: red's from the report it judged (`.tdd/develop-red.out`, at every
    attempt; `checks` takes a revise report's TEST_PATH: and TARGET_TEST: when it names both), since red-half writes
    its record only after a PASS, a rerouted step's from red-half's rejected record where that report names none;
    green's from red-half's record, and refactor's from refactor-half's rejected record, the only place its wait values
    survive (exit 2 without one).
    Green and refactor return None, the seam line printed, when no red-half record names the step (PRD 038.1 SC4)."""
    n, wt, step, _ = ctx
    if phase == "red":
        own = judged(wt, ".tdd/develop-red.out")
        rerouted = revise_verdict.rerouted_red(wt, n, step)
        if own["test_path"] is None and rerouted is not None:
            return {key: rerouted[key] for key in own}
        return own
    if phase == "diff":
        return rejected_values(ctx, phase)
    here = fused_step.StageRun(NAME, wt, n)
    red = fused_step.record(here, step)
    if red is None:
        return None
    if phase == "refactor":
        return rejected_values(ctx, phase)
    return {"test_path": red["test_path"], "target_test": red["target_test"]}


def rejected_values(ctx, phase):
    """The values the phase stage saved before its verifier's REJECT, from its rejected record naming <ctx>'s step: the
    only place refactor's wait values and diff's step base survive; exit 2 without one."""
    n, wt, step, _ = ctx
    rejected = fused_step.rejected(wt, n, STAGES[phase], step)
    if rejected is None:
        raise fused.Stop("1", "no " + os.path.relpath(fused.wait_record(wt, n, STAGES[phase] + "-rejected"), wt), 2)
    return rejected[1]


def judged(wt, report):
    got = fused.report("1", wt, report, "TEST_PATH", "TARGET_TEST")
    return {"test_path": got["TEST_PATH"], "target_test": got["TARGET_TEST"]}


def spent(wt, step, phase):
    """The attempts already spent on <phase> in the open step: the conductor's `revise` marks naming both."""
    marks = 0
    for e in event_log.events(wt, "revise", "step-added", "replanned", skip_unreadable=True):
        if e.get("event") == "replanned":
            if e.get("verdict") == "pass" and ledger.same_step(e.get("step", ""), step):
                marks = 0
        elif e.get("event") == "step-added":
            if e.get("actor") == "add-ledger-step" and ledger.same_step(e.get("step", "").removeprefix("- [ ] "), step):
                marks = 0
        elif (e.get("actor") == "conductor" and e.get("phase") == phase
              and ledger.same_step(e.get("step", ""), step)):
            marks += 1
    return marks


def attempt(ctx, settled):
    """REVISE.md sub-steps 2 and 3 for attempt k: the reason kept as `.tdd/verify-<phase>-<k>.reason`, the revise
    prompt, the Revise comment, the `revise` mark and the revise leaf's launch. The leaf launched."""
    n, wt, step, values = ctx
    phase, k = values["phase"], values["k"]
    if phase == "diff" and RENAMED in revise_verdict.read(wt, caller_breaks.DIFF_REASON):
        raise fused.Stop("1", RENAMED, 1)
    shutil.copyfile(os.path.join(wt, ".tdd", "verify-%s.reason" % phase),
                    os.path.join(wt, ".tdd", "verify-%s-%d.reason" % (phase, k)))
    if k > 1:
        fused.checked("1", fused.script("same-reject.sh"), ".tdd/verify-%s-%d.reason" % (phase, k - 1),
                      ".tdd/verify-%s.reason" % phase, cwd=wt, ok=(1, 2))
    budget = tunables.get("REVISE_BUDGET", unless_empty=True)
    if k > int(budget):
        raise fused.Stop("budget", "REVISE_BUDGET=%s attempts spent" % budget, 1)
    fast = settled["fast_cmd"]
    leaf = "revise-%s-%d" % (phase, k)
    fused.checked("2", fused.script("build-develop-prompt.sh"), "revise", phase, SPEC % n, step, fast,
                  ".tdd/verify-%s.reason" % phase, fast, cwd=wt, env=fused.step_env(n, step),
                  out=".tdd/%s.prompt" % leaf)
    fused.checked("2", fused.script("comment.sh"), n, "revise", phase, str(k), cwd=wt)
    fused.mark("2", wt, n, step, "revise", "budget=" + budget,
               VERI_PHASE=phase, VERI_ATTEMPT=str(k))
    if phase == "red" and not revise_verdict.wrote_no_test(values):
        # a rerouted case's revise keeps every path the reroute edited
        rerouted = revise_verdict.rerouted_red(wt, n, step)
        kept = list(dict.fromkeys((rerouted or {}).get("rerouted", []) + [values["test_path"]]))
        fused.checked("3", fused.script("restore-production.sh"), *kept, cwd=wt)
    fused.launch("3", wt, leaf, "run-leaf.sh", ".tdd/%s.prompt" % leaf, "--permission-mode", "bypassPermissions",
                 env=fused.step_env(n, step, VERI_TEST_CMD=fast), out=".tdd/%s.out" % leaf, err=".tdd/%s.err" % leaf,
                 clear=(".tdd/red-prediction.md", ".tdd/red-run-output.txt"))
    fused.save_wait(wt, n, NAME, leaf, values)
    return leaf


if __name__ == "__main__":
    import entry
    entry.run(main, sys.argv[1:])
