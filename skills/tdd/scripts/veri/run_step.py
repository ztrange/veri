"""run-step.sh's computation, run in-process: a cycle step's four fused stages in one call, stopping at the first seam
(PRD 038.2)."""
if __name__ == "__main__": __import__("runpy").run_path(__import__("sys").path[0] + "/pycache_prefix.py")
import collections
import contextlib
import os
import re
import sys
import time

import fused
import fused_step
import ledger
import red_half
import replacement_proof
import replaces_case
import reroute as reroute_stage
import revise as revise_stage
import run_dir
import tunables
from next_pending_refactor import refactor_pending
from step_answers import (
    GREEN,
    GREEN_HALF,
    NEXT_SCRIPTS,
    PHASES,
    REFACTOR_HALF,
    RESTART,
    REVISE,
    ROUTED,
    VERIFY_GREEN_REASON,
    record,
    reroute,
    revise,
    run_stage,
    seam,
    verdict,
)

NAME = "run-step"
SLEEP = time.sleep  # the leaf-owner poll's wait, swapped by the in-process cases
LEAF_POLL = 5
USAGE = "usage: run-step.sh <n> [--from <stage>] [--hand <stage>]…"
LEDGER = run_dir.ledger("", "%s")
RED = "RED.md"
REFACTOR = "REFACTOR-LOOP.md"
DIFF = "DIFF-CHECKED.md#A `⟦diff-checked⟧` step — develop-diff, then verify-diff (blind)"
GO_RED = "GO-RED.md#A `⟦go-red⟧` step — a mutation probe on its named case"
# A refactor-kind run's procedure: the whole file, which has no heading of its own (#4621).
REFACTOR_KIND = "REFACTOR-KIND.md"
SPEC = run_dir.spec("", "%s")
StagePlan = collections.namedtuple("StagePlan", "order start")
RED_HALF = "red-half"

# The stages in the order they run -> (the heading anchor, `<file>#<heading>` under the skill's directory, of the
# section whose prose takes over at a stop there (S4); the marks of the step kinds it does not handle (S3, RN6): it
# stops before such a stage without calling it). green-half's reason is specs/prd-027.md GH1.
STAGES = {RED_HALF: (RED, ()), GREEN_HALF: (GREEN, ("⟦ci-repair⟧", "⟦replaces-case⟧")),
          REFACTOR_HALF: (REFACTOR, ()), "step-close": (REFACTOR, ()), revise_stage.NAME: (REVISE, ()),
          "diff-step": (DIFF, ()), "reroute": (GREEN, ()), "go-red-step": (GO_RED, ()),
          "skill-edit-half": ("SKILL-EDIT.md#The skill-edit step", ())}
# The stages run in series; revise runs only on a half's REJECT and reroute only on a Green route, each a stage only
# so `--hand` can name it; diff-step and go-red-step each run a kind's step in place of the series.
SERIES = tuple(stage for stage in STAGES
               if stage not in (revise_stage.NAME, "diff-step", "reroute", "go-red-step", "skill-edit-half"))
GREEN_REPORT = ".tdd/develop-green.out"
PIN_PASSED = "stopped at 2 verify-pin PASS: "
# The line fused_step.record prints for a stage whose record is missing or names another step (PRD 038.1 SC4).
RECORD_SEAM = "seam=%s code=1 reason=record next="
# The $S/ scripts this call makes, in order: the stages, each of which launches its own leaves through supervise.sh;
# it launches none itself (RN12).
CALLS = tuple(stage + ".sh" for stage in SERIES)
# The kinds that are not a cycle step, red_half.REFUSED's (RN7) -> (the anchor of the prose that runs them, the stage
# that runs them as the step's one stage in place of the series, or None): a step of a kind no stage runs stops
# before any stage on `seam=none` (038.3 DST8; 038.4 adds ⟦skill-edit⟧'s).
KINDS = {ledger.DIFF_CHECKED_MARK: (DIFF, "diff-step"), ledger.GO_RED_MARK: (GO_RED, "go-red-step"),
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


def takes_refactor_kind(wt, n, step):
    """Whether <step> takes REFACTOR-KIND.md: a refactor_kind run's step that is no repair or replacement."""
    return (not any(ledger.has_kind(step, mark)
                    for mark in ("⟦ci-repair⟧", ledger.BRANCH_REPAIR_MARK, "⟦replacement⟧"))
            and refactor_kind(wt, n))


def unproven(wt, n):
    """Whether the open step is a replacement group's migrate step with no recorded proof."""
    migrate, group, _ = replacement_proof.ready_group(n, wt)
    return bool(group) and ledger.mark("proof", "done") not in migrate.text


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
    at = (wt, n, step)
    chosen = stage_plan(at, start_at)
    if isinstance(chosen, int):
        return chosen
    if not resumes(wt, n, chosen.order[chosen.start]):
        wait_for_leaf(wt)
    return run_stages(at, chosen, hand, int(raw_slice))


def stage_plan(at, start_at):
    """The StagePlan of <at>'s step, <at> being (wt, n, step): its stages in order and the index of the one to start at;
    or the exit code of a stop before any."""
    wt, n, step = at
    kinds = red_half.refused(step)
    if not kinds and takes_refactor_kind(wt, n, step):
        # A refactor-kind run's step takes REFACTOR-KIND.md's Cover → Transform → Verify, never Red/Green (#4621);
        # a special kind keeps its own route there, ⟦diff-checked⟧'s diff-step included.
        sys.stdout.write("seam=none code=1 reason=kind next=%s\n" % REFACTOR_KIND)
        return 1
    if "⟦phases:" in kinds and unproven(wt, n):
        sys.stdout.write("seam=none code=1 reason=unproven next=LEGACY.md\n")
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
        start = 0 if kinds else series_start(at, order)
    return StagePlan(order, start)


def resumes(wt, n, stage):
    """Whether a wait record of this conductor resumes <stage>, its revise or its reroute: that record waits on the
    live leaf itself."""
    return any(fused.load_wait(wt, n, owner) is not None for owner in (stage, revise_stage.NAME, reroute_stage.NAME))


def wait_for_leaf(wt):
    """Wait until no live leaf owns <wt>, as `.tdd/leaf.owner` names it, saying `waited for leaf <name> (pid <p>)` on
    stdout when one was: a leaf an earlier call left running keeps its outputs, never truncated by a relaunch
    (#5044)."""
    from leaf_alive import live_leaf
    ownerfile = os.path.join(wt, ".tdd", "leaf.owner")
    owner = live_leaf(ownerfile, wt)
    if owner is None:
        return
    while live_leaf(ownerfile, wt) is not None:
        SLEEP(LEAF_POLL)
    sys.stdout.write("waited for leaf %s (pid %s)\n" % (owner[1] or "?", owner[0]))
    sys.stdout.flush()


def outlast_leaf(wt):
    from leaf_alive import live_leaf
    ownerfile = os.path.join(wt, ".tdd", "leaf.owner")
    owner = live_leaf(ownerfile, wt)
    if owner is None:
        return
    pid, name = owner
    while live_leaf(ownerfile, wt) is not None:
        SLEEP(LEAF_POLL)
    sys.stdout.write("waited for leaf %s (pid %s)\n" % (name or "?", pid))
    sys.stdout.flush()


def series_start(at, order):
    """The index in <order>, the series, of the stage a call with no --from starts at."""
    wt, n, step = at
    pending = fused_step.first_step(wt, n, refactor_pending)
    if pending is None and fused_step.rejected(wt, n, RED_HALF, step) is not None:
        # A reroute's `route=revise phase=red` outside this call (#4613): red is revised first, whatever stage the
        # step seam recorded, and a green-half REJECT from before it is answered, so green-half then starts afresh.
        reroute_stage.answered(wt, n)
        return order.index(RED_HALF)
    if fused.load_wait(wt, n, GREEN_HALF) is not None:
        return order.index(GREEN_HALF)
    return max(order.index(REFACTOR_HALF if pending is not None else RED_HALF), resumed(at, order))


def run_stages(at, plan, hand, slice_seconds):
    """The stages of <plan> from its start for <at>, (wt, n, step), with their revises and reroutes: the exit of the
    first stop, else finished()'s."""
    step = at[2]
    order, i = plan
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
        elif kind == revise_stage.NAME:
            action = revise(at, stage, hand)
        else:
            i, action, out = call_stage(at, order, i, deadline)
        if isinstance(action, int):
            return action
        if action is RESTART:
            i, action = order.index(RED_HALF), None
    return finished(at, order[-1], out)


def call_stage(at, order, i, deadline):
    """Call <order>[<i>]: (the index to go on from, the action it asks next or the exit of a stop, its stdout)."""
    code, out = run_stage(order[i] + ".sh", at[1])
    if code == 1 and order[i] == "step-close" and fused_step.rejected(at[0], at[1], REFACTOR_HALF, at[2]) is not None:
        return order.index(REFACTOR_HALF), (revise_stage.NAME,), out
    action = stage_answer(at, order[i], code, out)
    if action is None:
        i += 1
        if i < len(order) and time.monotonic() >= deadline:
            action = seam(at, order[i], 3, None, line="waiting on " + order[i])
    return i, action, out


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
        return (revise_stage.NAME,)
    return ("stage",)


def stage_answer(at, stage, code, out):
    """What <stage>'s (<code>, <out>) asks next: None on its 0, a REJECT's next action, else the seam's exit."""
    wt, n, step = at
    if (out.splitlines() or [""])[-1].startswith(PIN_PASSED):
        return seam(at, stage, code, "PIN.md")
    if code == 1 and stage == GREEN_HALF and ROUTED.match((out.splitlines() or [""])[-1]):
        return ("reroute", GREEN_REPORT)
    if code == 1 and (fused_step.rejected(wt, n, stage, step) or ("",))[0] == "copied-code.sh":
        return ("revise",)
    if code == 1 and stage in PHASES and (verdict(wt, PHASES[stage]) == "1" or stage in (RED_HALF,) + KIND_STAGES
                                          and fused_step.rejected(wt, n, stage, step) is not None):
        # diff-step's flip REJECT leaves its rejected record with the verifier's PASS in place.
        return ("reroute", VERIFY_GREEN_REASON) if stage == GREEN_HALF else (revise_stage.NAME,)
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


def settled_record(wt, n, name):
    """{key: value} of .tdd/issue-<n>-<name>, or None when it cannot be read."""
    try:
        return fused.read_settled(fused.settled_file(wt, n, name))
    except OSError:
        return None


def resumed(at, order):
    """The index in <order> of the stage .tdd/issue-<n>-step recorded, when it names <at>'s step (ledger.same_step);
    else 0."""
    wt, n, step = at
    seam = settled_record(wt, n, "step")
    if seam is None:
        return 0
    if seam.get("stage") in order and ledger.same_step(seam.get("step", ""), step):
        if seam["stage"] == GREEN_HALF and red_test_discarded(wt, n):
            return 0
        return order.index(seam["stage"])
    return 0


def red_test_discarded(wt, n):
    """True when the file of the target test .tdd/issue-<n>-red-half names has no uncommitted change in <wt>."""
    red = settled_record(wt, n, RED_HALF)
    if red is None:
        return False
    return red.get("test_path") not in fused.changed_paths(RED_HALF, wt)


if __name__ == "__main__":
    import entry
    entry.run(main, sys.argv[1:])
