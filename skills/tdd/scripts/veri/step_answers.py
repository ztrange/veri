"""What run-step.sh answers a REJECT or a Green route with, and the seam and stage call its series loop shares
with that."""
import os
import re
import sys

import fused
import reroute as reroute_stage
import revise as revise_stage

GREEN = "GREEN.md"
REVISE = "REVISE.md#Revising on a REJECT"
GREEN_HALF = "green-half"
REFACTOR_HALF = "refactor-half"
# The phase stages -> the phase a verifier judges: a REJECT there (`.tdd/verdict-<phase>.exit` holding 1)
# is revise.sh's.
PHASES = {"red-half": "red", GREEN_HALF: "green", REFACTOR_HALF: "refactor", "diff-step": "diff"}
# A green-half stop on a report line wrong-test-route.sh answers (two of green_half.ROUTES; SPLIT and TIDY_FIRST keep
# their seam), and the green report reroute.sh is then handed (PRD 038.10 RRT8).
ROUTED = re.compile(r"stopped at \d+ (WRONG_TEST|SUPERSEDED): ")
# revise.sh green's stop on a re-verify REJECT of frozen test text: reroute.sh routes its reason.
REVISE_ROUTED = re.compile(r"stopped at \d+ TEST_TEXT: ")
# The reason a verify-green REJECT leaves, which reroute.sh routes before any revise (PRD 038.9 RVS9).
VERIFY_GREEN_REASON = ".tdd/verify-green.reason"
REVISE_GREEN_REPORT = ".tdd/revise-green-%d.out"
# reroute()'s answer that sends the step back to red-half (a verify-red REJECT of a rerouted case, PRD 038.10 RRT5).
RESTART = ("restart",)
# The scripts a `next=` it prints may name, every other `next=` being a skill anchor (S4, RN10): itself, called again
# on a stage's 3, and seam-settle.sh, which a stage's own record seam names.
NEXT_SCRIPTS = ("run-step.sh", "seam-settle.sh")


def reroute(at, hand, report):
    """reroute.sh <n> <report> for a Green route (PRD 038.10 RRT8): the next action, green-half again on its 0 (the
    answered REJECT's exit file and green-half's rejected record cleared, so the relaunched green is not read as a
    second REJECT), revise.sh <n> green on its `route=revise phase=green`; with `reroute` handed, the hand seam and 1,
    never calling it; else the seam's exit."""
    wt, n, step = at
    if "reroute" in hand:
        record(wt, n, GREEN_HALF, step)
        sys.stdout.write("seam=reroute code=1 reason=hand next=%s\n" % GREEN)
        return 1
    code, out = run_stage("reroute.sh", n, report)
    said = (out.splitlines() or [""])[-1]
    if code == 0:
        reroute_stage.answered(wt, n)
        return ("stage",)
    if code == 1 and said == "route=revise phase=green":
        return ("revise",)
    if code == 1 and said == "route=revise phase=red":
        # A verify-red REJECT of the rerouted case: red-half's rejected record sends red-half to revise.sh <n> red,
        # and green-half then starts afresh.
        reroute_stage.answered(wt, n)
        return RESTART
    record(wt, n, GREEN_HALF, step)
    sys.stdout.write("seam=reroute code=%d next=%s\n" % (code, NEXT_SCRIPTS[0] + " " + n if code == 3 else GREEN))
    return code


def run_stage(script, n, *more):
    """(code, stdout) of one stage call; a code outside the API's four is no answer (2), named on stderr."""
    code, out, _ = fused.call(fused.script(script), n, *more)
    if code not in (0, 1, 2, 3):
        # The exit-code API has four codes: a 127, a signal's negative code or any other is no answer (2).
        sys.stderr.write("run-step.sh: %s exited %d\n" % (script, code))
        code = 2
    return code, out


def verdict(wt, phase):
    """What `.tdd/verdict-<phase>.exit` holds, stripped; "" without one."""
    try:
        with open(os.path.join(wt, ".tdd", "verdict-%s.exit" % phase)) as f:
            return f.read().strip()
    except OSError:
        return ""


def revise(at, stage, hand):
    """revise.sh <n> <phase> for a REJECT of <stage> (PRD 038.9 criterion 9): the next action, the stage called
    again on its 0, reroute.sh on a revise-green route (PRD 038.10 RRT8); with `revise` handed, the hand seam and 1,
    never calling it; else the seam's exit, `next=run-step.sh <n>` on its 3 (the seam recorded at <stage>, whose
    rejected record sends the next call back here), REVISE.md's anchor on any other code."""
    wt, n, step = at
    if "revise" in hand:
        record(wt, n, stage, step)
        sys.stdout.write("seam=revise code=1 reason=hand next=%s\n" % REVISE)
        return 1
    code, out = run_stage("revise.sh", n, PHASES[stage])
    if code == 0:
        return ("stage",)
    if code == 1 and stage == GREEN_HALF and ROUTED.match((out.splitlines() or [""])[-1]):
        # A revise-green route (PRD 038.9 RVS7) is reroute.sh's, on the report of the attempt that stopped.
        return ("reroute", REVISE_GREEN_REPORT % revise_stage.spent(wt, step, "green"))
    if code == 1 and stage == GREEN_HALF and REVISE_ROUTED.match((out.splitlines() or [""])[-1]):
        return ("reroute", VERIFY_GREEN_REASON)
    record(wt, n, stage, step)
    sys.stdout.write("seam=revise code=%d next=%s\n" % (code, NEXT_SCRIPTS[0] + " " + n if code == 3 else REVISE))
    return code


def seam(at, stage, code, next_, reason=None, line=None):
    """A stop at <stage>: the seam recorded in .tdd/issue-<n>-step (RN3), then the last line, <line> when given (a
    stage's own record seam), else `seam=<stage> code=<code> [reason=<reason>] next=<next_>`; <code>, the exit."""
    wt, n, step = at
    record(wt, n, stage, step)
    if line is None:
        line = "seam=%s code=%d%s next=%s" % (stage, code, " reason=" + reason if reason else "", next_)
    sys.stdout.write(line + "\n")
    return code


def record(wt, n, stage, step):
    """The seam at <stage> of <step>, in .tdd/issue-<n>-step (RN3)."""
    with open(fused.settled_file(wt, n, "step"), "w", encoding="utf-8", errors="surrogateescape") as f:
        f.write("stage=%s\nstep=%s\n" % (stage, step))
