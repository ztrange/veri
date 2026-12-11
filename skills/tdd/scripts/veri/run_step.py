"""run-step.sh's computation, run in-process: a cycle step's four fused stages in one call, stopping at the first seam
(PRD 038.2)."""
if __name__ == "__main__": __import__("runpy").run_path(__import__("sys").path[0] + "/pycache_prefix.py")
import contextlib
import os
import re
import sys
import time

import fused
import fused_step
import ledger
import red_half
import replaces_case
import reroute as reroute_stage
import revise as revise_stage
import run_dir
import tunables
from next_pending_refactor import refactor_pending

NAME = "run-step"
SLEEP = time.sleep  # the leaf-owner poll's wait, swapped by the in-process cases
LEAF_POLL = 5
USAGE = "usage: run-step.sh <n> [--from <stage>] [--hand <stage>]…"
LEDGER = run_dir.ledger("", "%s")
RED = "SKILL.md#Red — one failing test (developer leaf), then verify-red (blind)"
GREEN = "SKILL.md#Green — minimum implementation (developer leaf), then verify-green (blind)"
REVISE = "REVISE.md#Revising on a REJECT"
REFACTOR = "SKILL.md#Refactor loop — one leaf applies the step's transforms, then verify-refactor (blind, once)"
DIFF = "DIFF-CHECKED.md#A `⟦diff-checked⟧` step — develop-diff, then verify-diff (blind)"
GO_RED = "GO-RED.md#A `⟦go-red⟧` step — a mutation probe on its named case"
# A refactor-kind run's procedure: the whole file, which has no heading of its own (#4621).
REFACTOR_KIND = "REFACTOR-KIND.md"
SPEC = ".tdd/issue-%s-spec.md"
GREEN_HALF = "green-half"

# The stages in the order they run -> (the heading anchor, `<file>#<heading>` under the skill's directory, of the
# section whose prose takes over at a stop there (S4); the marks of the step kinds it does not handle (S3, RN6): it
# stops before such a stage without calling it). green-half's reason is specs/prd-027.md GH1.
STAGES = {"red-half": (RED, ()), GREEN_HALF: (GREEN, ("⟦ci-repair⟧", "⟦replaces-case⟧")),
          "refactor-half": (REFACTOR, ()), "step-close": (REFACTOR, ()), "revise": (REVISE, ()),
          "diff-step": (DIFF, ()), "reroute": (GREEN, ()), "go-red-step": (GO_RED, ()),
          "skill-edit-half": ("SKILL-EDIT.md#The skill-edit step", ())}
# The stages run in series; revise runs only on a half's REJECT and reroute only on a Green route, each a stage only
# so `--hand` can name it; diff-step and go-red-step each run a kind's step in place of the series.
SERIES = tuple(stage for stage in STAGES
               if stage not in ("revise", "diff-step", "reroute", "go-red-step", "skill-edit-half"))
# The phase stages -> the phase a verifier judges: a REJECT there (`.tdd/verdict-<phase>.exit` holding 1)
# is revise.sh's.
PHASES = {"red-half": "red", GREEN_HALF: "green", "refactor-half": "refactor", "diff-step": "diff"}
# A green-half stop on a report line wrong-test-route.sh answers (two of green_half.ROUTES; SPLIT and TIDY_FIRST keep
# their seam), and the green report reroute.sh is then handed (PRD 038.10 RRT8).
ROUTED = re.compile(r"stopped at \d+ (WRONG_TEST|SUPERSEDED): ")
# revise.sh green's stop on a re-verify REJECT of frozen test text or a missing test: reroute.sh routes its reason.
REVISE_ROUTED = re.compile(r"stopped at \d+ (TEST_TEXT|MISSING_TEST): ")
GREEN_REPORT = ".tdd/develop-green.out"
# The reason a verify-green REJECT leaves, which reroute.sh routes before any revise (PRD 038.9 RVS9).
VERIFY_GREEN_REASON = ".tdd/verify-green.reason"
REVISE_GREEN_REPORT = ".tdd/revise-green-%d.out"
# reroute()'s answer that sends the step back to red-half (a verify-red REJECT of a rerouted case, PRD 038.10 RRT5).
RESTART = ("restart",)
# The scripts a `next=` it prints may name, every other `next=` being an anchor above (S4, RN10): itself, called again
# on a stage's 3, and seam-settle.sh, which a stage's own record seam names.
NEXT_SCRIPTS = ("run-step.sh", "seam-settle.sh")
# The line fused_step.record prints for a stage whose record is missing or names another step (PRD 038.1 SC4).
RECORD_SEAM = "seam=%s code=1 reason=record next="
# The $S/ scripts this call makes, in order: the stages, each of which launches its own leaves through supervise.sh;
# it launches none itself (RN12).
CALLS = tuple(stage + ".sh" for stage in SERIES)
# The kinds that are not a cycle step, red_half.REFUSED's (RN7) -> (the anchor of the prose that runs them, the stage
# that runs them as the step's one stage in place of the series, or None): a step of a kind no stage runs stops
# before any stage on `seam=none` (038.3 DST8; 038.4 adds ⟦skill-edit⟧'s).
KINDS = {"⟦diff-checked⟧": (DIFF, "diff-step"), ledger.GO_RED_MARK: (GO_RED, "go-red-step"),
         "⟦phases:": ("SKILL.md#A `⟦phases: …⟧` step — each listed phase, a developer leaf then a blind verifier",
                      None),
         "⟦skill-edit⟧": ("SKILL-EDIT.md#The skill-edit step", "skill-edit-half"), "⟦fixture-repair⟧": (RED, None)}
# The stages a kind runs in place of the series.
KIND_STAGES = tuple(stage for _, stage in KINDS.values() if stage)


REFUSAL = re.compile(
    r"Requirements heading names no existing unit: "
    r"|rows for .* are not under ## Requirements"
    r"|a ## Requirements row is under no ### unit heading"
    r"|## Requirements has no ### heading for unit: "
    r"|## Requirements table for .* lacks its header: "
    r"|Requirement row .* splits into \d+ cells, not ID, Requirement and Why"
    r"|Requirement row .*<reword> states the full text the unit already holds under "
    r"|Requirement row ID is none of <prefix><digits>, "
    r"|Requirement rows resolve to the same ID twice: "
    r"|Requirement row ID already held with different text: "
    r"|Requirement row ID new to the unit but already held by another section: "
    r"|VERI_SKILL_EDIT_BUDGET must be a whole number >= 1: "
    r"|added step names a unit no requirements list claims, so nothing would change: "
    r"|added step graded PASS before any author ran, so no prose would change: "
    r"|skill-edit-step.sh: stray path: "
    r"|skill-edit-guard.sh: ")


SAFEGUARD_STOP = "grade-prose.sh: safeguard stop:"


def refactor_kind(wt, n):
    """Whether the run's spec carries the `## Refactor` section capture-spec.sh writes for the `refactor` label."""
    try:
        with open(os.path.join(wt, SPEC % n), encoding="utf-8", errors="surrogateescape") as f:
            return re.search(r"^## Refactor$", f.read(), re.M) is not None
    except FileNotFoundError:
        return False


def out_holds(wt, n, wanted):
    """Whether a line of .tdd/skill-edit-<n>.out satisfies `wanted`; False when there is no such file."""
    try:
        with open(os.path.join(wt, ".tdd", "skill-edit-%s.out" % n)) as f:
            return any(wanted(line) for line in f)
    except FileNotFoundError:
        return False


def refused(wt, n):
    """Whether .tdd/skill-edit-<n>.out holds a line starting with one of skill-edit-step.sh's refusals."""
    return out_holds(wt, n, REFUSAL.match)


def safeguard_stopped(wt, n):
    """Whether .tdd/skill-edit-<n>.out holds a line starting with grade-prose.sh's safeguard-stop prefix."""
    return out_holds(wt, n, lambda line: line.startswith(SAFEGUARD_STOP))


def parse(argv):
    """(n, the --from stage or None, the --hand stages); None for arguments it does not take."""
    if not argv or not argv[0].isdigit():
        return None
    start, hand, rest = None, set(), list(argv[1:])
    while rest:
        option, value = rest.pop(0), rest.pop(0) if rest else None
        if option not in ("--from", "--hand") or value not in STAGES or option == "--from" and (
                start is not None or value not in SERIES + KIND_STAGES):
            return None
        if option == "--hand":
            hand.add(value)
        else:
            start = value
    return argv[0], start, hand


def main(argv):
    parsed = parse(argv)
    if parsed is None:
        sys.stderr.write(USAGE + "\n")
        return 2
    n, start_at, hand = parsed
    raw_slice = tunables.get("VERI_RUN_STEP_SLICE")
    if not tunables.parses("VERI_RUN_STEP_SLICE", raw_slice):
        sys.stderr.write("run-step.sh: VERI_RUN_STEP_SLICE must be a whole number >= 1, got '%s'\n" % raw_slice)
        return 2
    given = fused_step.inputs(NAME + ".sh", n, LEDGER)
    if given is None:
        return 2
    wt = given[1]
    step = fused_step.open_step(wt, n)
    if step is None:
        sys.stderr.write("run-step.sh: no open step in %s\n" % (LEDGER % n))
        return 3
    kinds = red_half.refused(step)
    if (not kinds and not ledger.has_kind(step, "⟦ci-repair⟧") and not ledger.has_kind(step, "⟦branch-repair⟧")
            and refactor_kind(wt, n)):
        # A refactor-kind run's step takes REFACTOR-KIND.md's Cover → Transform → Verify, never Red/Green (#4621);
        # a special kind keeps its own route there, ⟦diff-checked⟧'s diff-step included.
        sys.stdout.write("seam=none code=1 reason=kind next=%s\n" % REFACTOR_KIND)
        return 1
    for kind in kinds:
        if KINDS[kind][1] is None:
            sys.stdout.write("seam=none code=1 reason=kind next=%s\n" % KINDS[kind][0])
            return 1
    order = [KINDS[kinds[0]][1]] if kinds else list(SERIES)
    if start_at is not None and start_at not in order:
        sys.stderr.write("run-step.sh: --from %s: not a stage of this step\n" % start_at)
        return 2
    if start_at is not None:
        start = order.index(start_at)
    else:
        start = 0 if kinds else series_start(wt, n, step, order)
    if not resumes(wt, n, order[start]):
        wait_for_leaf(wt)
    return run_stages((wt, n, step), order, start, hand, int(raw_slice))


def resumes(wt, n, stage):
    """Whether a wait record of this conductor resumes <stage>, its revise or its reroute: that record waits on the
    live leaf itself."""
    return any(fused.load_wait(wt, n, owner) is not None for owner in (stage, revise_stage.NAME, reroute_stage.NAME))


def wait_for_leaf(wt):
    """Wait until no live leaf owns <wt>, as `.tdd/leaf.owner` names it, saying `waited for leaf <name> (pid <p>)` on
    stdout when one was: a leaf an earlier call left running keeps its outputs, never truncated by a relaunch
    (#5044)."""
    from supervise import still_alive_owner
    ownerfile = os.path.join(wt, ".tdd", "leaf.owner")
    owner = still_alive_owner(ownerfile, wt)
    if owner is None:
        return
    while still_alive_owner(ownerfile, wt) is not None:
        SLEEP(LEAF_POLL)
    sys.stdout.write("waited for leaf %s (pid %s)\n" % (owner[1] or "?", owner[0]))
    sys.stdout.flush()


def series_start(wt, n, step, order):
    """The index in <order>, the series, of the stage a call with no --from starts at."""
    pending = fused_step.first_step(wt, n, refactor_pending)
    if pending is None and fused_step.rejected(wt, n, "red-half", step) is not None:
        # A reroute's `route=revise phase=red` outside this call (#4613): red is revised first, whatever stage the
        # step seam recorded, and a green-half REJECT from before it is answered, so green-half then starts afresh.
        reroute_stage.answered(wt, n)
        return order.index("red-half")
    if fused.load_wait(wt, n, "green-half") is not None:
        return order.index("green-half")
    return max(order.index("refactor-half" if pending is not None else "red-half"), resumed(wt, n, step, order))


def run_stages(at, order, i, hand, slice_seconds):
    """The stages of <order> from index <i> for <at>, (wt, n, step), with their revises and reroutes: the exit of the
    first stop, else finished()'s."""
    step = at[2]
    out, action = "", None
    deadline = time.monotonic() + slice_seconds
    while i < len(order):
        stage = order[i]
        if action is None:
            reason = left_to_prose(step, stage, hand)
            if reason is not None:
                return seam(at, stage, 1, STAGES[stage][0], reason)
            action = under_way(at, stage)
        (kind, *given), action = action, None
        if kind == "reroute":
            action = reroute(at, hand, *given)
        elif kind == "revise":
            action = revise(at, stage, hand)
        else:
            code, out = run_stage(stage + ".sh", at[1])
            action = stage_answer(at, stage, code, out)
            if action is None:
                i += 1
                if i < len(order) and time.monotonic() >= deadline:
                    return seam(at, order[i], 3, None, line="waiting on " + order[i])
        if isinstance(action, int):
            return action
        if action is RESTART:
            i, action = order.index("red-half"), None
    return finished(at, order[-1], out)


def left_to_prose(step, stage, hand):
    """Why <stage> stops before its call: "hand", "unmodelled" for a step kind it does not handle, else None."""
    if stage in hand:
        return "hand"
    if any(replaces_case.is_replaces_case_step(step) if mark == "⟦replaces-case⟧" else ledger.has_kind(step, mark)
           for mark in STAGES[stage][1]):
        return "unmodelled"
    return None


def under_way(at, stage):
    """The action <stage> opens with: the reroute or revise already under way, else the stage's own call."""
    wt, n, step = at
    report = reroute_stage.pending(wt, n, step) if stage == GREEN_HALF else None
    if report is not None:
        # A reroute under way (its 3 called run-step.sh again): back to it, on the report it was handed.
        return ("reroute", report[1]["report"])
    if stage in PHASES and fused_step.rejected(wt, n, stage, step) is not None:
        # A revise under way (its 3 called run-step.sh again): back to it, never to the half.
        return ("revise",)
    return ("stage",)


def stage_answer(at, stage, code, out):
    """What <stage>'s (<code>, <out>) asks next: None on its 0, a REJECT's next action, else the seam's exit."""
    wt, n, step = at
    if code == 1 and stage == GREEN_HALF and ROUTED.match((out.splitlines() or [""])[-1]):
        return ("reroute", GREEN_REPORT)
    if code == 1 and stage in PHASES and (verdict(wt, PHASES[stage]) == "1" or stage in KIND_STAGES and
                                          fused_step.rejected(wt, n, stage, step) is not None):
        # diff-step's flip REJECT leaves its rejected record with the verifier's PASS in place.
        return ("reroute", VERIFY_GREEN_REASON) if stage == GREEN_HALF else ("revise",)
    if code == 0:
        return None
    said = [line for line in out.splitlines() if line.startswith(RECORD_SEAM % stage)]
    if code == 1 and said:
        return seam(at, stage, code, None, line=said[-1])
    if code == 2 and stage == "skill-edit-half":
        sys.stdout.write("out=.tdd/skill-edit-%s.out refusal=%s safeguard=%s\n" % (
            n, "yes" if refused(wt, n) else "no", "yes" if safeguard_stopped(wt, n) else "no"))
    return seam(at, stage, code, NEXT_SCRIPTS[0] + " " + n if code == 3 else STAGES[stage][0])


def finished(at, stage, out):
    """The exit once <stage>, the last, exited 0: its last `next=` line printed and the step seam removed, 0; without
    one, the seam recorded, 2."""
    wt, n, step = at
    said = [line for line in out.splitlines() if line.startswith("next=")]
    if not said:
        record(wt, n, stage, step)
        sys.stderr.write("run-step.sh: %s.sh exited 0 with no next= line\n" % stage)
        return 2
    with contextlib.suppress(FileNotFoundError):
        os.remove(fused.settled_file(wt, n, "step"))
    sys.stdout.write(said[-1] + "\n")
    return 0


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


def resumed(wt, n, step, order):
    """The index in <order> of the stage .tdd/issue-<n>-step recorded, when it names <step> (ledger.same_step);
    else 0."""
    try:
        seam = fused.read_settled(fused.settled_file(wt, n, "step"))
    except OSError:
        return 0
    if seam.get("stage") in order and ledger.same_step(seam.get("step", ""), step):
        return order.index(seam["stage"])
    return 0


if __name__ == "__main__":
    import entry
    entry.run(main, sys.argv[1:])
