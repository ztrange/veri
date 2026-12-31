"""revise.sh's checks on what a revise leaf left, before the re-verify (REVISE.md sub-step 4)."""
import os
import re

import caller_breaks
import diff_step
import extra_code
import fused
import fused_step
import green_half
import ledger
import red_half
import replaces_case
import report as leaf_report
import retire_pins
import revise_verdict
import run_dir

LEDGER = run_dir.ledger("", "%s")
CHECKS = "4"
REVISE_RED_OUT = ".tdd/revise-red-%d.out"
SHA = re.compile(r"^[0-9a-f]{7,40}$")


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
    against_key = "AGAINST_UNMODIFIED"
    got = fused.report(CHECKS, wt, REVISE_RED_OUT % values["k"], against_key, "COVERING_TESTS",
                       "TEST_PATH", "TARGET_TEST")
    against = (got[against_key] or "").split(WHY)[0]
    if revise_verdict.wrote_no_test(values) and against != red_half.HOLDS:
        values.update(written(wt, values["k"]))
    elif all(got[key] and got[key] != "NONE" for key in ("TEST_PATH", "TARGET_TEST")):
        values.update(test_path=got["TEST_PATH"], target_test=got["TARGET_TEST"])  # the leaf moved the case
    if against == red_half.PASSES:
        return revised_passes(ctx, settled)
    if against == red_half.HOLDS:
        ids = red_half.covering(CHECKS, wt, got["COVERING_TESTS"])
        replacement = ledger.has_kind(step, ledger.REPLACEMENT_MARK)
        unadded = red_half.unadded_by_replacements(wt, n, ids) if replacement else []
        if unadded:
            return spend(wt, "a ⟦replacement⟧ step's case is held by cases no earlier ⟦replacement⟧ step added: "
                         + " | ".join(unadded))
        if not holds(ctx, ids):
            return None
        if not red_half.green_follows(step, revise_verdict.rerouted_red(wt, n, step)):  # which keeps its own test
            values.update(test_path=None, target_test=" | ".join(ids))
        return revise_verdict.verify(ctx, settled, "pin", ids)
    return red_checks(ctx, settled)


def revised_passes(ctx, settled):
    """revised_red's PASSES: the re-verify as a pin, unless the step's case had to fail first (None)."""
    n, wt, step, values = ctx
    if ledger.has_kind(step, ledger.REPLACEMENT_MARK):
        return spend(wt, "a ⟦replacement⟧ step's case passes before the code it asks for exists")
    if red_half.red_green_repair(step):
        return spend(wt, "a red/green ⟦branch-repair⟧ step's case passes before the code it asks for exists")
    if red_half.plain(step):
        case_id = leaf_report.red_test_id(values["test_path"], values["target_test"])
        fused.call(fused.script("fails-at-base.sh"), n, case_id, cwd=wt)
    return revise_verdict.verify(ctx, settled, "pin")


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


class Refused(Exception):
    pass


def refuse(step_run, where, reason):
    with open(os.path.join(step_run.wt, caller_breaks.DIFF_REASON), "w") as f:
        f.write(reason)
    raise Refused


def unless_refused(check):
    """<check>, its answer None when it ended in refuse()."""
    def answer(ctx, settled):
        try:
            return check(ctx, settled)
        except Refused:
            return None
    return answer


@unless_refused
def diff_checks(ctx, settled):
    """The diff phase's sub-step 4 (REVISE.md *The diff phase*): the revise leaf's SUITE: line (exit 2 stops for the
    conductor's adjudication) and its deviation recorded (0 or 3 go on), then the re-verify. A ⟦retire-pins⟧ step
    that fails retire_pins.start_checks on the revise leaf's report spends the attempt instead (None), and one with
    caller breaks started waits on them (caller_breaks.LOOK)."""
    n, wt, step, values = ctx
    leaf = "revise-diff-%d" % values["k"]
    fused.checked(CHECKS, fused.script("suite-reported.sh"), leaf, cwd=wt, err=".tdd/suite-reported.err")
    fused.checked(CHECKS, fused.script("diff-leaf-deviation.sh"), leaf, values["step_base"], LEDGER % n, cwd=wt,
                  ok=(0, 3))
    revised = ctx._replace(values=dict(values, leaf=leaf))
    if extra_code.recognises(step):
        diff_step.reject_unjudged(revised, refuse)
        ctx = ctx._replace(values=dict(values, judged=diff_step.judged_text(revised)))
    if ledger.has_kind(step, ledger.RETIRE_PINS_MARK):
        if retire_pins.start_checks(revised, refuse):
            fused.save_wait(wt, n, revise_verdict.NAME, caller_breaks.LOOK, values)
            return caller_breaks.LOOK
    return revise_verdict.verify(ctx, settled)


@unless_refused
def after_caller_breaks(ctx, settled):
    """The caller breaks' wait, then the re-verify; an unnoticed break spends the attempt (None)."""
    caller_breaks.reject_unnoticed(ctx, refuse, fused.wait_record(ctx.wt, ctx.n, revise_verdict.NAME))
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
