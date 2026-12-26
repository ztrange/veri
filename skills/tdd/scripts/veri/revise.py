"""revise.sh's computation, run in-process: REVISE.md's revise loop for one rejected phase (sub-steps 1-5), sliced
like the fused halves of a step (PRD 038.9)."""
if __name__ == "__main__": __import__("runpy").run_path(__import__("sys").path[0] + "/pycache_prefix.py")
import os
import re
import shutil
import sys

import event_log
import fused
import fused_step
import green_half
import ledger
import red_half
import replaces_case
import retire_pins
import revise_verdict
import run_dir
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
LEDGER = run_dir.ledger("", "%s")
CHECKS = "4"
REVISE_RED_OUT = ".tdd/revise-red-%d.out"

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
    while True:
        if at.startswith("revise-"):
            code = fused.wait(wt, n, NAME, at)
            if code != 0:
                raise fused.Stop("3", "wait-leaf.sh %s exit %d" % (at, code), code)
            if ctx.values["phase"] not in ("refactor", "diff"):  # REVISE.md *The diff phase*: no step-cost line
                fused_step.cost_check(wt, step)
            at = checks(ctx, settled)
        if at is not None:
            if reverified(ctx, at):
                return revise_verdict.finish(ctx, at)
        ctx = ctx._replace(values=dict(ctx.values, k=ctx.values["k"] + 1))
        at = attempt(ctx, settled)


def reverified(ctx, at):
    """The re-verify <at>'s answer: True on a recorded PASS; False on a REJECT that spends the attempt; a green REJECT
    reroute.sh takes, or any other exit, stops."""
    n, wt, step, values = ctx
    code = 0 if at == SKIPPED else fused.wait(wt, n, NAME, at)
    if code not in (0, 1):
        raise fused.Stop("5", "wait-leaf.sh %s exit %d" % (at, code), code)
    if code == 0 and revise_verdict.recorded(ctx):
        return True
    if code == 1 and at == "verdict-pin":
        carry_pin_reason(wt)
    if code == 1 and values["phase"] == "green":
        try:
            reason = revise_verdict.read(wt, VERIFY_GREEN_REASON)
        except OSError:
            reason = ""
        if re.search(r"^TEST_TEXT:", reason, re.M) and not wrong_test_route.production_finding(reason):
            raise fused.Stop("5", "TEST_TEXT: " + VERIFY_GREEN_REASON, 1)
    return False


VERIFY_GREEN_REASON = ".tdd/verify-green.reason"


def carry_pin_reason(wt):
    """REVISE.md sub-step 5, a red revise's verify-pin REJECT: the pin's reason becomes the one attempt k+1 compares
    and revises (PRD 044.2)."""
    shutil.copyfile(os.path.join(wt, ".tdd", "verify-pin.reason"), os.path.join(wt, red_half.RED_REASON))


def start(ctx, phase, k):
    """The values the rejected verifier judged: red's from the report it judged (`.tdd/develop-red.out`, at every
    attempt; `checks` takes a revise report's TEST_PATH: and TARGET_TEST: when it names both), since red-half writes
    its record only after a PASS; green's from
    red-half's record, and refactor's from refactor-half's rejected record, the only place its wait values survive
    (exit 2 without one).
    Green and refactor return None, the seam line printed, when no red-half record names the step (PRD 038.1 SC4)."""
    n, wt, step, _ = ctx
    if phase == "red":
        return judged(wt, ".tdd/develop-red.out")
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


SHA = re.compile(r"^[0-9a-f]{7,40}$")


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
    if phase == "diff" and RENAMED in revise_verdict.read(wt, ".tdd/verify-diff.reason"):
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


def checks(ctx, settled):
    """REVISE.md sub-step 4: red's prediction gate, green's tests-frozen.sh check, a ⟦replacement⟧ step's
    copied-code.sh on green and refactor, before any verifier. A check that
    spends attempt k as a REJECT does leaves its reason in the reason file and launches no verifier (None); otherwise
    the re-verify is launched (its leaf, or SKIPPED)."""
    n, wt, step, values = ctx
    routed(wt, values)
    if values["phase"] == "red":
        return revised_red(ctx, settled)
    if values["phase"] == "refactor":
        if fused.changed_paths(CHECKS, wt):
            fused.checked(CHECKS, "git", "add", "-A", cwd=wt)
            fused.checked(CHECKS, "git", "commit", "-m", "refactor: %s (#%s)" % (fused_step.summary(step), n), cwd=wt)
        return verify_uncopied(ctx, settled)
    if values["phase"] == "diff":
        return diff_checks(ctx, settled)
    code, said, _ = fused.call(fused.script("tests-frozen.sh"), "check", "--step", step, cwd=wt)
    if code not in (0, 1):
        raise fused.Stop(CHECKS, fused.label("tests-frozen.sh", "check", "--step", step) + " exit %d" % code, code)
    if code == 1:
        with open(os.path.join(wt, ".tdd", "verify-%s.reason" % values["phase"]), "w") as f:
            f.write("REASON: the revise changed a frozen test file, reverted to its frozen content: %s\n"
                    % " ".join(said.split()))
        fused.checked(CHECKS, fused.script("tests-frozen.sh"), "restore", "--step", step, cwd=wt)
        return None
    check_earlier(ctx, list(dict.fromkeys(green_half.rerouted_cases(wt, step)
                                                  + (replaces_case.parse(step) or ([], ""))[0])))
    return verify_uncopied(ctx, settled)


def verify_uncopied(ctx, settled):
    """The re-verify, unless copied_spends spends the attempt (None)."""
    if copied_spends(ctx):
        return None
    return revise_verdict.verify(ctx, settled)


def copied_spends(ctx):
    """On a `⟦replacement⟧` step, copied-code.sh's exit 1 spends the attempt, the lines it printed the reason (True)."""
    n, wt, step, values = ctx
    if not ledger.has_kind(step, ledger.REPLACEMENT_MARK):
        return False
    code, copied = fused_step.copied_code(CHECKS, wt, n)
    if code != 1:
        return False
    with open(os.path.join(wt, ".tdd", "verify-%s.reason" % values["phase"]), "w") as f:
        f.write(copied)
    return True


def revised_red(ctx, settled):
    """Red's sub-step 4, routed on the revise report's AGAINST_UNMODIFIED: PASSES and HOLDS re-verify as a pin (a HOLDS
    past its empty-diff gate), anything else takes the prediction gate. A ⟦replacement⟧ step's PASSES, or HOLDS naming
    a case no earlier ⟦replacement⟧ step added, spends the attempt instead (None)."""
    n, wt, step, values = ctx
    got = fused.report(CHECKS, wt, REVISE_RED_OUT % values["k"], "AGAINST_UNMODIFIED", "COVERING_TESTS",
                       "TEST_PATH", "TARGET_TEST")
    if revise_verdict.wrote_no_test(values) and got["AGAINST_UNMODIFIED"] != "HOLDS":
        values.update(written(wt, values["k"]))
    elif all(got[key] and got[key] != "NONE" for key in ("TEST_PATH", "TARGET_TEST")):
        values.update(test_path=got["TEST_PATH"], target_test=got["TARGET_TEST"])  # the leaf moved the case
    if passes_unmodified(got["AGAINST_UNMODIFIED"]):
        if ledger.has_kind(step, ledger.REPLACEMENT_MARK):
            return spend(wt, "a ⟦replacement⟧ step's case passes before the code it asks for exists")
        return revise_verdict.verify(ctx, settled, "pin")
    if got["AGAINST_UNMODIFIED"] == "HOLDS":
        ids = red_half.covering(CHECKS, wt, got["COVERING_TESTS"])
        replacement = ledger.has_kind(step, ledger.REPLACEMENT_MARK)
        unadded = red_half.unadded_by_replacements(wt, n, ids) if replacement else []
        if unadded:
            return spend(wt, "a ⟦replacement⟧ step's case is held by cases no earlier ⟦replacement⟧ step added: "
                         + " | ".join(unadded))
        if not holds(ctx, ids):
            return None
        return revise_verdict.verify(ctx, settled, "pin", ids)
    return red_checks(ctx, settled)


def spend(wt, reason):
    """Spend the red attempt as a REJECT does: <reason> in the reason file, and no verifier (None)."""
    with open(os.path.join(wt, red_half.RED_REASON), "w") as f:
        f.write("REASON: %s\n" % reason)


def written(wt, k):
    """The test a HOLDS step's revise leaf wrote, from its report's TEST_PATH: and TARGET_TEST: lines, which a revise
    report carries on a red revise (REVISE.md RV114): the step's own develop-red.out names none. A missing line stops
    with exit 2, no test to verify."""
    out = REVISE_RED_OUT % k
    got = fused.report(CHECKS, wt, out, "TEST_PATH", "TARGET_TEST")
    for key in ("TEST_PATH", "TARGET_TEST"):
        if not got[key]:
            raise fused.Stop(CHECKS, "%s names no %s: and develop-red.out none (a HOLDS step)" % (out, key), 2)
    return {"test_path": got["TEST_PATH"], "target_test": got["TARGET_TEST"]}


def passes_unmodified(got):
    """A revised red whose report says `AGAINST_UNMODIFIED: PASSES`, bare or followed by its why, is a pin."""
    return got is not None and (got == "PASSES" or got.startswith("PASSES" + WHY))


def holds(ctx, ids):
    """A revised HOLDS's empty-diff gate, the first-try HOLDS's own (CY425, PRD 044 D9): holds-step.sh over the step's
    start, the HEAD its Red leaf launched on (red_half.STEP_START), and <ids>, so a test an earlier attempt committed
    is a diff it refuses. True on exit 0; on exit 1 (a named case fails) the attempt is spent, the reason written to
    `.tdd/verify-red.reason` (False); any other exit, or no start recorded for <step>, stops with exit 2."""
    n, wt, step, _ = ctx
    start = red_half.step_start(wt, n, step)
    if not SHA.match(start):
        raise fused.Stop(CHECKS, "no step start recorded in %s for holds-step.sh: %r"
                         % (red_half.STEP_START % n, start), 2)
    code, said, _ = fused.call(fused.script("holds-step.sh"), n, start, *ids, cwd=wt)
    if code == 1:
        spend(wt, "holds-step.sh: a named covering case fails: %s" % " ".join(ids))
        return False
    if code != 0:
        raise fused.Stop(CHECKS, fused.label("holds-step.sh", n, start, *ids) + " exit %d" % code, 2)
    return True


def check_earlier(ctx, excepted):
    n, wt, step, _ = ctx
    fused.checked(CHECKS, fused.script("tests-frozen.sh"), "check-earlier", LEDGER % n, "--step", step,
                  *[arg for case in excepted for arg in ("--except", case)], cwd=wt)


def diff_checks(ctx, settled):
    """The diff phase's sub-step 4 (REVISE.md *The diff phase*): the revise leaf's SUITE: line (exit 2 stops for the
    conductor's adjudication) and its deviation recorded (0 or 3 go on), then the re-verify. A ⟦retire-pins⟧ step
    with a pin left or another case gone spends the attempt instead (None)."""
    n, wt, step, values = ctx
    leaf = "revise-diff-%d" % values["k"]
    fused.checked(CHECKS, fused.script("suite-reported.sh"), leaf, cwd=wt, err=".tdd/suite-reported.err")
    fused.checked(CHECKS, fused.script("diff-leaf-deviation.sh"), leaf, values["step_base"], LEDGER % n, cwd=wt,
                  ok=(0, 3))
    if ledger.has_kind(step, ledger.RETIRE_PINS_MARK):
        reason = retire_pins.pins_left(wt, values["step_base"])
        if reason:
            with open(os.path.join(wt, ".tdd", "verify-diff.reason"), "w") as f:
                f.write(reason)
            return None
    return revise_verdict.verify(ctx, settled)


# The revise report's answers that route it elsewhere (RVS7), per phase: the conductor's routes, never an attempt.
ROUTES = {"red": (("OUTCOME", "IMPOSSIBLE"),),
          "green": (("OUTCOME", "IMPOSSIBLE"), ("WRONG_TEST", None), ("SUPERSEDED", None)),
          "refactor": (("OUTCOME", "IMPOSSIBLE"),), "diff": (("OUTCOME", "IMPOSSIBLE"),)}


# The revise prompts ask for `OUTCOME: REWRITTEN | IMPOSSIBLE — <why>` (develop-revise.md,
# develop-revise-diff.md): an OUTCOME route
# matches its value alone or followed by this.
WHY = " — "


def routed(wt, values):
    """REVISE.md sub-step 3's answers that end the loop: stop with exit 1 naming the report line."""
    routes = ROUTES[values["phase"]]
    got = fused.report("3", wt, ".tdd/revise-%s-%d.out" % (values["phase"], values["k"]), *dict(routes))
    for key, value in routes:
        if got[key] is not None and (value in (None, got[key])
                                     or key == "OUTCOME" and got[key].startswith(value + WHY)):
            raise fused.Stop("3", "%s: %s" % (key, got[key]), 1)


# Red's prediction gate (red-divergence.sh): the reason the exits that are not a match leave; exit 0's is the script's.
UNMATCHED = {1: "REASON: prediction not written before the run\n",
             2: "REASON: the revised red carries no readable PREDICTION: line\n"}


def red_checks(ctx, settled):
    """Red's sub-step 4: the revised report's prediction gated, the test kept from `.tdd/develop-red.out` unless the
    revise report names its own TEST_PATH: and TARGET_TEST:; exit 3 (matched) re-verifies, any other exit spends the
    attempt, exit 0 or 2 (a divergence, or no readable prediction) marked `prediction-diverged` with its tree
    preserved, best-effort (RVS4)."""
    n, wt, step, values = ctx
    out = REVISE_RED_OUT % values["k"]
    gate = fused.call(fused.script("red-divergence.sh"), ".tdd/red-prediction.md", ".tdd/red-run-output.txt", cwd=wt,
                      stdin=revise_verdict.read(wt, out), out=red_half.RED_REASON)[0]
    if gate == 3:
        rerouted = revise_verdict.rerouted_red(wt, n, step) or {}
        excepted = list(dict.fromkeys(rerouted.get("cases", []) + (replaces_case.parse(step) or ([], ""))[0]))
        check_earlier(ctx, excepted)
        return revise_verdict.verify(ctx, settled)
    if gate in UNMATCHED:
        with open(os.path.join(wt, red_half.RED_REASON), "w") as f:
            f.write(UNMATCHED[gate])
    if gate in (0, 2):
        fused.mark(CHECKS, wt, n, step, "prediction-diverged")
        fused.call(fused.script("preserve-attempt.sh"), n, step, "revise-red", str(values["k"]),
                   "prediction-diverged", cwd=wt)
    return None



if __name__ == "__main__":
    import entry
    entry.run(main, sys.argv[1:])
