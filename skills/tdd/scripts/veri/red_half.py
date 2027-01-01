"""red-half.sh's computation, run in-process: a step's Red half on the FAILS path (SKILL.md *Red*, sub-steps 1-3),
made in one call (PRD 027.4)."""
if __name__ == "__main__": __import__("runpy").run_path(__import__("sys").path[0] + "/pycache_prefix.py")
import contextlib
import os
import shutil
import sys
from typing import NamedTuple

import case_history
import case_reader
import covering_tests
import fused
import fused_step
import ledger
import replaces_case
import report as leaf_report
import run_dir
from discard_passing import DISCARDED
from ledger import handed_out

NAME = "red-half"
RED_1, RED_2, RED_3 = "1", "2", "3"
USAGE = "usage: red-half.sh <n>"
SPEC = run_dir.spec("", "%s")
# The step's start: the HEAD its Red leaf launched on, holds-step.sh's <step-start-sha> on a HOLDS (PRD 044 D9).
STEP_START = ".tdd/issue-%s-step-start"
LEDGER = run_dir.ledger("", "%s")
RED_REASON = ".tdd/verify-red.reason"
LEAF = "develop-red"
LEAF_OUT = ".tdd/develop-red.out"
PREDICTION = ".tdd/red-prediction.md"
RUN_OUTPUT = ".tdd/red-run-output.txt"
VERDICT_RED = "verdict-red"
VERDICT_PIN = "verdict-pin"
PASSES = "PASSES"
HOLDS = "HOLDS"
PIN_SKIPPED = "skipped-pin"  # revise.sh's switched-off pin re-verify
# The step kinds whose Red is not this one (RH1): they run from their own files or need a route's --except.
REFUSED = (ledger.DIFF_CHECKED_MARK, ledger.GO_RED_MARK, "⟦phases:", "⟦skill-edit⟧", "⟦fixture-repair⟧")


def refused(step):
    """The REFUSED kinds <step> is, in REFUSED's order; ⟦go-red⟧ by ledger.is_go_red, the others by ledger.has_kind:
    the trailing marker run or a leading ⟦skill-edit⟧; a mark quoted anywhere else, or leading any other step, is
    no kind (#4709)."""
    return [kind for kind in REFUSED if (ledger.is_go_red(step) if kind == ledger.GO_RED_MARK
                                         else ledger.has_kind(step, kind))]

# The $S/ scripts this call makes, in the order each is first made (git aside); unit/test_red_half.py fails when one
# is a script SKILL.md's Red section does not name, save those it exempts by name (FC19).
CALLS = ("refresh-spec.sh", "build-develop-prompt.sh", "stop-requested.sh", "detach-leaf.sh", "supervise.sh",
         "run-leaf.sh", "wait-leaf.sh", "step-cost.sh", "step-budget.sh", "extract-result.sh", "red-divergence.sh",
         "fails-at-base.sh",
         "unreplaced-cases.sh", "tests-frozen.sh", "event.sh", "run-verdict.sh", "discard-passing.sh",
         "red-setup.sh", "comment.sh")


def main(argv):
    return fused.entry(argv, NAME + ".sh", run)


def run(n):
    given = fused_step.inputs(NAME + ".sh", n, LEDGER, SPEC)
    if given is None:
        return 2
    settled, wt = given
    step = fused_step.first_step(wt, n, handed_out)
    if step is None or refused(step):
        sys.stderr.write("red-half.sh: %s\n" % ("no open step" if step is None else "a step its prose runs: " + step))
        return 2
    record = read(wt, DISCARDED % n).split("\n") if os.path.exists(os.path.join(wt, DISCARDED % n)) else [""]
    if record[0] == step:
        discard(n, wt, record[1])
        raise pin_passed({"target_test": ""})
    resumed = fused.load_wait(wt, n, NAME, step)
    at, values = resumed if resumed is not None else (LEAF, develop(n, wt, settled, step))
    ctx = fused_step.StepRun(n, wt, step, values)
    if at == LEAF:
        waited(ctx, RED_1, LEAF)
        values.update(red_report(ctx))
        at = pin(ctx, settled) if values.get("against") == PASSES else verify(ctx, settled)
    if at == VERDICT_PIN:
        waited(ctx, RED_2, VERDICT_PIN)
    retires = at in (VERDICT_PIN, PIN_SKIPPED) and not green_follows(step, values)
    if retires and values["test_path"] is not None and not replaces_case.is_replaces_case_step(step):
        discard(n, wt, values["target_test"])
    if retires:
        raise pin_passed(values)
    if at == VERDICT_RED:
        waited(ctx, RED_2, VERDICT_RED)
    return finish(ctx)


def verify(ctx, settled):
    """Red 2 up to the verifier: the prediction gate (RH6), on a ⟦replaces-case⟧ step the replaced-case check (RH7),
    the earlier steps' records (RH8), then verdict-red (RH9), or its recorded skip when `red` is switched off. The
    leaf it launched, or None."""
    n, wt, step, values = ctx
    gate = fused.call(fused.script("red-divergence.sh"), PREDICTION, RUN_OUTPUT, cwd=wt,
                      stdin=read(wt, LEAF_OUT), out=RED_REASON)[0]
    if gate != 3:
        raise fused.Stop(RED_2, fused.label("red-divergence.sh", PREDICTION, RUN_OUTPUT)
                         + " exit %d" % gate, gate)
    excepted = ()
    if replaces_case.is_replaces_case_step(step):
        fused.checked(RED_2, fused.script("unreplaced-cases.sh"), step, LEAF_OUT, cwd=wt,
                      err=".tdd/unreplaced-cases.err")
        excepted = (replaces_case.parse(step) or ([], ""))[0]
    fused.checked(RED_2, fused.script("tests-frozen.sh"), "check-earlier", LEDGER % n, "--step", step,
                  *[arg for case in excepted for arg in ("--except", case)], cwd=wt)
    if fused_step.verify_switched_off(wt, n, "red"):
        fused_step.skip_verdict(RED_2, ctx, "red")
        return None
    launch_verdict(RED_2, ctx, settled)
    return awaiting(ctx, VERDICT_RED)


def awaiting(ctx, leaf):
    """Save the wait on <leaf>, the verdict just launched; returns <leaf>."""
    n, wt, step, values = ctx
    fused.save_wait(wt, n, NAME, leaf, values, step)
    return leaf


def launch_verdict(where, ctx, settled):
    """verdict-red's launch, stopping at <where>: the one set of run-verdict.sh arguments red-half.sh and revise.sh's
    re-verify share (PRD 038.9 RVS13)."""
    values = ctx.values
    judge(where, ctx, settled, Verdict("red", (values["test_path"], values["target_test"])))


class Verdict(NamedTuple):
    """What a verifier is asked: its phase, and the subjects it judges against the spec."""
    phase: str
    subjects: tuple


def judge(where, ctx, settled, verdict):
    """verdict-<phase>'s launch over the spec and <verdict>'s subjects."""
    n, wt, step, _ = ctx
    phase, subjects = verdict
    fused.launch(where, wt, "verdict-" + phase, "run-verdict.sh", "--step", step, "--fast-cmd", settled["fast_cmd"],
                 "--branch-base", fused_step.branch_base(where, wt, n), phase, SPEC % n, *subjects,
                 env=fused.step_env(n, step, VERI_TEST_CMD=settled["fast_cmd"]), out=".tdd/verify-%s.reason" % phase,
                 err=".tdd/verify-%s.err" % phase)


def pin_passed(values):
    return fused.Stop(RED_2, "verify-pin PASS: " + values["target_test"], 1)


def discard(n, wt, target):
    """discard-passing.sh, stopping on the early-code line when it says it inserted that step."""
    said = fused.checked(RED_2, fused.script("discard-passing.sh"), n, cwd=wt)
    if "early-code step inserted" in said:
        with contextlib.suppress(FileNotFoundError):
            os.remove(fused.wait_record(wt, n, NAME))
        raise fused.Stop(RED_2, "verify-pin PASS, early-code step inserted: " + target, 1)


def pin(ctx, settled):
    """A plain step's PASSES: the branch-base check, whatever it answers, then verdict-pin over the target test,
    or its recorded skip when `pin` is switched off, which run() treats as its PASS."""
    n, wt, _, values = ctx
    case_id = leaf_report.red_test_id(values["test_path"], values["target_test"])
    fused.call(fused.script("fails-at-base.sh"), n, case_id, cwd=wt)
    if fused_step.verify_switched_off(wt, n, "pin"):
        fused_step.skip_verdict(RED_2, ctx, "pin")
        return PIN_SKIPPED
    launch_pin(RED_2, ctx, settled)
    return awaiting(ctx, VERDICT_PIN)


def launch_pin(where, ctx, settled, ids=None):
    """verdict-pin over <ids>; else the step's own Red case as one id, a pin step's included (#3324)."""
    values = ctx.values
    subjects = ids or [leaf_report.red_test_id(values["test_path"], values["target_test"])]
    judge(where, ctx, settled, Verdict("pin", tuple(subjects)))


def tree_check(where, wt):
    if [p for p in fused.changed_paths(where, wt) if not p.startswith(".tdd/") and not case_reader.is_test_path(p)]:
        raise fused.Stop(where, "tree-check", 1)


def finish(ctx):
    """Red 2's record and Red 3's comments on the PASS path (RH9-RH12): the frozen tests recorded with the Red case,
    red-setup.sh's record, the tree checked, the Red and verify-red comments, and the settled file."""
    n, wt, step, values = ctx
    target = values["target_test"]
    red_test_id = leaf_report.red_test_id(values["test_path"], target)
    revised = values.get("revised")  # revise.sh recorded both on the revised report and posted verify-revised
    if not revised:
        fused.checked(RED_2, fused.script("tests-frozen.sh"), "record", "--step", step, "--red-case", red_test_id,
                      values["test_path"], cwd=wt, out=RED_REASON)
        fused.checked(RED_2, fused.script("red-setup.sh"), "record", n, cwd=wt, ok=(0, 2, 3),
                      stdin=read(wt, LEAF_OUT))
    tree_check(RED_3, wt)
    note = ".tdd/red-half-note.md"
    with open(os.path.join(wt, note), "w") as f:
        f.write(REFRESHED.get(values.get("refresh"), "") + "Prediction matched: verify-red judged the test.\n")
    fused.checked(RED_3, fused.script("comment.sh"), n, "red", "--note-file", note, cwd=wt)
    if not revised:
        fused.checked(RED_3, fused.script("comment.sh"), n, "verify-red", cwd=wt)
    return fused.settle(wt, n, NAME, ["step=" + step, "test_path=" + values["test_path"], "target_test=" + target,
                                      "red_test_id=" + red_test_id, "against_unmodified=FAILS"])


# What the Red comment says of refresh-spec.sh's exit (Red 1): 0 a refreshed spec, 2 the capture kept.
REFRESHED = {0: "Spec refreshed from the issue before this step.\n",
             2: "Spec refresh failed; this step ran on the capture.\n"}


def read(wt, path):
    with open(os.path.join(wt, path), encoding="utf-8", errors="replace") as f:
        return f.read()


def waited(ctx, where, name):
    """A leaf's wait, then the step's cost check (RH4); a leaf's 1 or 2 stops it at <where> before that check, which
    the conductor's prose then makes."""
    n, wt, step, _ = ctx
    code = fused.wait(wt, n, NAME, name, rejected_step=step)
    if code == 1 and name == VERDICT_PIN:
        carry_pin_reason(wt)
    if code != 0:
        raise fused.Stop(where, "wait-leaf.sh %s exit %d" % (name, code), code)
    fused_step.cost_check(wt, step)


def carry_pin_reason(wt):
    """A red verify-pin REJECT: the pin's reason becomes verify-red's, the one a red revise compares and revises."""
    shutil.copyfile(os.path.join(wt, ".tdd", "verify-pin.reason"), os.path.join(wt, RED_REASON))


def develop(n, wt, settled, step):
    """Red 1: refresh the spec (0, 2 and 3 go on), check the tree (a path neither a test file nor under .tdd/ stops it
    at `1 tree-check`, exit 1, before the prompt is built or any leaf launched, RH10, #5358), build the red prompt,
    launch develop-red and record the step's start (the HEAD the leaf launched on, STEP_START), so a launch refused
    for a live leaf leaves the record as it was (RH2, RH3, #5044)."""
    refreshed = fused.call(fused.script("refresh-spec.sh"), n, SPEC % n, cwd=wt)[0]
    if refreshed == 1:
        raise fused.Stop(RED_1, fused.label("refresh-spec.sh", n, SPEC % n) + " exit 1", 1)
    tree_check(RED_1, wt)
    fused.checked(RED_1, fused.script("build-develop-prompt.sh"), "red", SPEC % n, step, settled["fast_cmd"], cwd=wt,
                  out=".tdd/develop-red.prompt")
    with fused.quiet():
        head = fused.checked(RED_1, "git", "rev-parse", "HEAD", cwd=wt).strip()
    fused.launch(RED_1, wt, LEAF, "run-leaf.sh", ".tdd/develop-red.prompt", "--permission-mode",
                 "bypassPermissions", env=fused.step_env(n, step, VERI_TEST_CMD=settled["fast_cmd"]),
                 out=LEAF_OUT, err=".tdd/develop-red.err",
                 clear=(PREDICTION, RUN_OUTPUT))
    with open(os.path.join(wt, STEP_START % n), "w") as f:
        f.write("step=%s\nsha=%s\n" % (step, head))
    values = {"refresh": refreshed}
    fused.save_wait(wt, n, NAME, LEAF, values, step)
    return values


def step_start(wt, n, step):
    """The sha STEP_START records for <step>, the HEAD its Red leaf launched on; "" when the file is missing or
    records another step, so a revise never gates a step against an earlier step's start."""
    try:
        with open(os.path.join(wt, STEP_START % n)) as f:
            record = dict(line.split("=", 1) for line in f.read().splitlines() if "=" in line)
    except FileNotFoundError:
        return ""
    return record.get("sha", "") if record.get("step") == step else ""


def covering(where, wt, line):
    """The ids a red report's `COVERING_TESTS:` <line> names, each path one `git ls-files` lists; a line
    covering_tests refuses stops stage <where> with exit 2 (PRD 044.2)."""
    try:
        with fused.quiet():
            tracked = set(fused.checked(where, "git", "ls-files", cwd=wt).splitlines())
        return covering_tests.ids(line or "", tracked, wt)
    except ValueError as error:
        raise fused.Stop(where, str(error), 2) from error


def reject(ctx, reason):
    """Leave the Red as a rejected one, which revise.sh takes up."""
    n, wt, step, values = ctx
    with open(os.path.join(wt, RED_REASON), "w") as f:
        f.write("REASON: %s\n" % reason)
    fused.save_wait(wt, n, NAME + "-rejected", VERDICT_RED, values, step)


def unadded_by_replacements(wt, n, ids):
    """The <ids> naming a case that no commit of an earlier, done ⟦replacement⟧ step of the ledger added."""
    earlier = [record.text for record in ledger.ledger_steps(ledger.read_ledger(run_dir.ledger(wt, n)))
               if record.state == "done" and ledger.has_kind(record.text, ledger.REPLACEMENT_MARK)]
    named = []
    for test_id in ids:
        path, _, case = test_id.partition("::")
        named.append((test_id, (path, *covering_tests.split_case(covering_tests.case_kind(test_id), case)[1:])))
    with contextlib.chdir(wt):
        added = {key
                 for step in earlier for sha in case_history.step_commits(step, n)
                 for _, key in named
                 if holds(sha, *key) and not holds(sha + "~1", *key)}
    return [test_id for test_id, key in named if key not in added]


def holds(rev, path, classes, name):
    """True when the test file at <path> defines the case at <rev>, in the class chain <classes> when there is one."""
    if classes:
        return case_reader.class_defines(case_history.text_at(rev, path), classes, name)
    return name in case_history.cases_at(rev, path)


def ci_repair(step):
    """A step whose test failed on CI and may pass here: it goes on to Green, never to the pin (RD16)."""
    return ledger.has_kind(step, "⟦ci-repair⟧")


def green_follows(step, rejected):
    """Whether a revised red goes on to Green past verify-pin's PASS: a ⟦ci-repair⟧ step's, or one <rejected>, the
    rejected record's values, says a route rewrote older cases of, the step's own Red case still asking for its code."""
    return ci_repair(step) or "rerouted" in (rejected or {})


def plain(step):
    return not (replaces_case.is_replaces_case_step(step) or ledger.has_kind(step, ledger.REPLACEMENT_MARK)
                or ci_repair(step))


def red_green_repair(step):
    return ledger.has_kind(step, ledger.BRANCH_REPAIR_MARK)


def held_stop(ctx, line):
    """A HOLDS report's stop, naming the ids of its `COVERING_TESTS:` <line>; a ⟦replacement⟧ step's naming a case
    no earlier ⟦replacement⟧ step added is first left as a rejected Red."""
    n, wt, step, _ = ctx
    held = covering(RED_2, wt, line)
    unadded = unadded_by_replacements(wt, n, held) if ledger.has_kind(step, ledger.REPLACEMENT_MARK) else []
    if unadded:
        reject(ctx, "a ⟦replacement⟧ step's case is held by cases no earlier ⟦replacement⟧ step added: "
               + " | ".join(unadded))
    return fused.Stop(RED_2, "COVERING_TESTS: " + " | ".join(held), 1)


def reject_early_pass(ctx):
    """A PASSES on a step whose case must fail first is left as a rejected Red; any other step's is left alone."""
    if ledger.has_kind(ctx.step, ledger.REPLACEMENT_MARK):
        reject(ctx, "a ⟦replacement⟧ step's case passes before the code it asks for exists")
    if red_green_repair(ctx.step):
        reject(ctx, "a red/green %s step's case passes before the code it asks for exists" % ledger.BRANCH_REPAIR_MARK)


def red_report(ctx):
    """Red 1's three report lines, printed (RH5): a missing one stops with exit 2, UNTESTABLE or a
    non-plain PASSES with 1, and HOLDS with 1 naming its COVERING_TESTS: ids joined with ` | `, so an id holding
    spaces stays whole (PRD 044.2, #4907). A ⟦replacement⟧ or red/green ⟦branch-repair⟧ step's PASSES, or a
    ⟦replacement⟧ step's HOLDS naming a case no earlier ⟦replacement⟧ step added, is first left as a rejected Red
    for revise.sh."""
    _, wt, step, _ = ctx
    against_key, needs_key = "AGAINST_UNMODIFIED", fused.NEEDS_VALUE
    got = fused.report(RED_1, wt, LEAF_OUT, "TEST_PATH", "TARGET_TEST", against_key, "COVERING_TESTS",
                       needs_key)
    if got[needs_key]:
        raise fused.Stop(RED_2, needs_key + ": " + got[needs_key], 1)
    for key in ("TEST_PATH", "TARGET_TEST", against_key):
        if got[key]:
            sys.stdout.write("%s=%s\n" % (key.lower(), got[key]))
    against = got[against_key]
    if against == HOLDS:
        raise held_stop(ctx, got["COVERING_TESTS"])
    if against == PASSES:
        reject_early_pass(ctx)
    if against == "UNTESTABLE" or against == PASSES and (red_green_repair(step) or not plain(step)):
        raise fused.Stop(RED_2, against_key + ": " + against, 1)
    for key in ("TEST_PATH", "TARGET_TEST", against_key):
        if not got[key] or key == against_key and against not in ("FAILS", PASSES):
            raise fused.Stop(RED_1, "no %s: line" % key, 2)
    return {"test_path": got["TEST_PATH"], "target_test": got["TARGET_TEST"], "against": against}


if __name__ == "__main__":
    import entry
    entry.run(main, sys.argv[1:])
