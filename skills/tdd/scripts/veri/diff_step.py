"""diff-step.sh's computation, run in-process: a ⟦diff-checked⟧ step's clean path (DIFF-CHECKED.md), sliced like the
fused halves of a step, ending on step-tick.sh (PRD 038.3)."""
if __name__ == "__main__": __import__("runpy").run_path(__import__("sys").path[0] + "/pycache_prefix.py")
import os
import re
import sys

import add_ledger_step
import assertion_change
import caller_breaks
import extra_code
import fused
import fused_step
import ledger
import quality_step
import refactor_owed
import removal_proof
import retire_pins
import run_dir
import run_line
import run_start
from ledger import (
    DIFF_CHECKED_MARK,
    FILE_LENGTH_MARK,
    OWED_REFACTOR_MARK,
    RETIRE_PINS_MARK,
    handed_out,
    has_kind,
    read_ledger,
)

NAME = "diff-step"
USAGE = "usage: diff-step.sh <n>"
SPEC = run_dir.spec("", "%s")
LEDGER = run_dir.ledger("", "%s")
OWED = run_dir.refactor_owed("", "%s")
OWED_SCRIPT = "refactor-owed.sh"
DEVELOP = "develop"
DEVELOP_DIFF = "develop-diff"
DEVELOP_DIFF_KILLED = DEVELOP_DIFF + "-killed"
VERDICT_DIFF = "verdict-diff"
UNDONE = "undone"
REPORT = ".tdd/%s.out"
# The step owed_regrade appends per unit a ⟦branch-repair⟧ left owing a grade.
REGRADE = "regrade `%s` ⟦skill-edit⟧"

# The $S/ scripts this call makes, in the order each is first made (git aside).
CALLS = ("build-develop-prompt.sh", "stop-requested.sh", "detach-leaf.sh", "supervise.sh", "run-leaf.sh",
         "wait-leaf.sh", "suite-reported.sh", "diff-leaf-deviation.sh", "extract-result.sh", "mutation-parity.sh",
         OWED_SCRIPT, "prose-owed.sh", "timed-test-run.sh", "run-verdict.sh", "step-tick.sh")


def main(argv):
    return fused.entry(argv, NAME + ".sh", run)


def run(n):
    given = fused_step.inputs(NAME + ".sh", n, LEDGER, SPEC)
    if given is None:
        return 2
    settled, wt = given
    step = fused_step.first_step(wt, n, handed_out)
    if step is None or not has_kind(step, DIFF_CHECKED_MARK):
        sys.stderr.write("diff-step.sh: no open %s step in %s\n" % (DIFF_CHECKED_MARK, LEDGER % n))
        return 2
    at, values = resume(n, wt, settled, step)
    if at == DEVELOP_DIFF:
        code = fused.wait(wt, n, NAME, DEVELOP_DIFF)
        if code != 0:
            fused.save_wait(wt, n, NAME, DEVELOP_DIFF_KILLED, values)
            raise fused.Stop(DEVELOP, "wait-leaf.sh %s exit %d" % (DEVELOP_DIFF, code), code)
        try:
            fused.checked(DEVELOP, fused.script("suite-reported.sh"), values["leaf"], cwd=wt,
                          err=".tdd/suite-reported.err")
            check_deviation(n, wt, values)
        finally:
            stop_on_needs_value(wt, values["leaf"])
        at = verify(fused_step.StepRun(n, wt, step, values), settled)
    if at == caller_breaks.LOOK:
        at = after_caller_breaks(fused_step.StepRun(n, wt, step, values), settled)
    undone = at == UNDONE or at == VERDICT_DIFF and await_verdict(fused_step.StepRun(n, wt, step, values))
    record_verdict(fused_step.StepRun(n, wt, step, values), undone)
    fused.checked("tick", fused.script("step-tick.sh"), n, cwd=wt)
    return 0


def record_verdict(step_run, undone):
    """The bookkeeping after the verdict, ahead of the tick: what a ⟦retire-pins⟧, ⟦test-quality⟧, owed-refactor or
    extra-code step records."""
    n, wt, step, values = step_run.n, step_run.wt, step_run.step, step_run.values
    if has_kind(step, RETIRE_PINS_MARK):
        caller_breaks.append_rebuilds(step_run)
    if has_kind(step, "⟦test-quality⟧"):
        found = quality_step.possible_bug(wt, values["leaf"])
        if found:
            quality_step.route_possible_bug(n, wt, found)
        else:
            quality_step.flip(step_run, reject)
    if has_kind(step, OWED_REFACTOR_MARK):
        (record_failed if undone else record_applied)(step_run)
    if extra_code.recognises(step):
        append_needed(step_run)
        record_not_needed(step_run)


def await_verdict(step_run):
    """The verdict-diff wait: a removal, owed-refactor or ⟦file-length⟧ step's REJECT (exit 1) drops the leaf's
    commits, returns True and goes on; any other non-zero exit is a stop."""
    n, wt, step, values = step_run.n, step_run.wt, step_run.step, step_run.values
    undoable = any(has_kind(step, mark) for mark in ("⟦redundant-case⟧", OWED_REFACTOR_MARK, FILE_LENGTH_MARK))
    code = fused.wait(wt, n, NAME, VERDICT_DIFF, rejected_step=None if undoable else step)
    rejected = undoable and code == 1
    if rejected:
        undo_whole_leaf(wt, values)
    elif code != 0:
        raise fused.Stop("verify", "wait-leaf.sh %s exit %d" % (VERDICT_DIFF, code), code)
    return rejected


def resume(n, wt, settled, step):
    """(at, values) the call goes on from: the wait record's, else a killed develop-diff's; a killed one with a commit
    since its step base goes to verdict-diff, without one to a new develop-diff."""
    resumed = fused.load_wait(wt, n, NAME)
    at, values = resumed if resumed is not None else (DEVELOP_DIFF_KILLED, {"step_base": step_base(n, wt),
                                                                           "leaf": DEVELOP_DIFF})
    if at != DEVELOP_DIFF_KILLED:
        return at, values
    if assertion_change.committed_since(n, wt, values["step_base"]):
        check_deviation(n, wt, values)
        return verify(fused_step.StepRun(n, wt, step, values), settled), values
    return develop(fused_step.StepRun(n, wt, step, values), settled)


def reject(step_run, where, reason):
    """A verify-diff REJECT the stage itself finds (the flip, a pin left): <reason> written to
    .tdd/verify-diff.reason, the step's rejected record left as a verifier's REJECT leaves it, so revise.sh <n> diff
    takes the step up; then a stop with exit 1."""
    import json
    n, wt, step, values = step_run.n, step_run.wt, step_run.step, step_run.values
    with open(os.path.join(wt, caller_breaks.DIFF_REASON), "w") as f:
        f.write(reason)
    with open(fused.wait_record(wt, n, NAME + "-rejected"), "w") as f:
        json.dump({"conductor": fused.conductor(wt), "at": VERDICT_DIFF, "values": values, "step": step}, f)
    raise fused.Stop(where, reason.strip(), 1)


def step_base(n, wt):
    """The step base sha, a committed fact: the ledger's last commit (DIFF-CHECKED.md)."""
    return fused.checked(DEVELOP, "git", "log", "-1", "--format=%H", "--", LEDGER % n, cwd=wt).strip()


def develop(step_run, settled):
    """The develop-diff leaf's launch over <step_run>'s step base. (at, values) for the wait."""
    n, wt, step, base = step_run.n, step_run.wt, step_run.step, step_run.values["step_base"]
    fast = settled["fast_cmd"]
    fused.checked(DEVELOP, fused.script("build-develop-prompt.sh"), "diff", SPEC % n, step, fast, fast, cwd=wt,
                  out=".tdd/%s.prompt" % DEVELOP_DIFF)
    fused.launch(DEVELOP, wt, DEVELOP_DIFF, "run-leaf.sh", ".tdd/%s.prompt" % DEVELOP_DIFF, "--permission-mode",
                 "bypassPermissions", env=fused.step_env(n, step, VERI_TEST_CMD=fast), out=REPORT % DEVELOP_DIFF,
                 err=".tdd/%s.err" % DEVELOP_DIFF)
    values = {"step_base": base, "leaf": DEVELOP_DIFF}
    fused.save_wait(wt, n, NAME, DEVELOP_DIFF, values)
    return DEVELOP_DIFF, values


def check_deviation(n, wt, values):
    """diff-leaf-deviation.sh: 0 a deviation recorded, 3 none, both go on."""
    fused.checked(DEVELOP, fused.script("diff-leaf-deviation.sh"), values["leaf"], values["step_base"], LEDGER % n,
                  cwd=wt, ok=(0, 3))


def stop_on_needs_value(wt, leaf):
    """A NEEDS_VALUE: line in <leaf>'s report stops with exit 1, whatever suite-reported.sh answered."""
    needs_key = fused.NEEDS_VALUE
    needed = fused.report(DEVELOP, wt, REPORT % leaf, needs_key)[needs_key]
    if needed:
        raise fused.Stop(DEVELOP, needs_key + ": " + needed, 1)


def verify(step_run, settled):
    """The verifier: launch_judge(), or a ⟦retire-pins⟧ step's caller breaks started first; "undone": an owed-refactor
    step, nothing committed or an assertion or a case changed, or a ⟦file-length⟧ step, nothing committed or a test case
    changed."""
    n, wt, step, values = step_run.n, step_run.wt, step_run.step, step_run.values
    if leaf_spoiled(step_run):
        undo_whole_leaf(wt, values)
        return UNDONE
    if extra_code.recognises(step):
        reject_unjudged(step_run, reject)
    if has_kind(step, RETIRE_PINS_MARK):
        if retire_pins.start_checks(step_run, reject):
            fused.save_wait(wt, n, NAME, caller_breaks.LOOK, values)
            return caller_breaks.LOOK
    return launch_judge(step_run, settled)


def leaf_spoiled(step_run):
    n, wt, step, base = step_run.n, step_run.wt, step_run.step, step_run.values["step_base"]
    checks = ((OWED_REFACTOR_MARK, assertion_change.changed_assertions),
              (FILE_LENGTH_MARK, assertion_change.changed_cases))
    return any(has_kind(step, mark) and (not assertion_change.committed_since(n, wt, base) or changed(wt, base))
               for mark, changed in checks)


def judgement_lines(step_run):
    return fused.report("verify", step_run.wt, REPORT % step_run.values["leaf"], "NEEDED", "NOT_NEEDED",
                        every=True)


def reject_unjudged(step_run, reject):
    report = judgement_lines(step_run)
    missing = extra_code.unjudged(step_run.step, report["NEEDED"] + report["NOT_NEEDED"])
    if missing:
        reject(step_run, "verify", "".join(
            "not exactly one NEEDED: or NOT_NEEDED: line with a reason for: %s\n" % each for each in missing))


def append_needed(step_run):
    texts = extra_code.repairs(step_run.step, judgement_lines(step_run)["NEEDED"])
    fused_step.insert_at_tick(step_run, fused_step.last_step(step_run.wt, step_run.n), texts,
                              "plan: needed behaviour of the removed extra code")


def record_not_needed(step_run):
    bullets = ["- %s\n" % ledger.flat(value) for value in judgement_lines(step_run)["NOT_NEEDED"]]
    if not bullets:
        return
    path = run_dir.ledger(step_run.wt, step_run.n)
    opening = "" if extra_code.REMOVED_HEADING in read_ledger(path) else extra_code.REMOVED_HEADING + "\n"
    with open(path, "a") as f:
        f.write(opening + "".join(bullets))


def after_caller_breaks(step_run, settled):
    """The caller breaks' wait, then launch_judge()."""
    caller_breaks.await_answers(step_run, fused.wait_record(step_run.wt, step_run.n, NAME))
    return launch_judge(step_run, settled)


def launch_judge(step_run, settled):
    """verdict-diff over text_to_judge's text: the leaf launched, or None with none to judge."""
    n, wt, values = step_run.n, step_run.wt, step_run.values
    judged = text_to_judge(step_run)
    if judged is None:
        return None
    launch_verdict("verify", step_run._replace(values=dict(values, judged=judged)), settled)
    fused.save_wait(wt, n, NAME, VERDICT_DIFF, values)
    return VERDICT_DIFF


def text_to_judge(step_run):
    """The verifier's step text; None with no verdict-diff to launch: judged_text giving none, a regrade owed, a
    ⟦test-quality⟧ step's leaf reporting a POSSIBLE-BUG: line over no commit since the step base (over a commit it is
    no answer, exit 2: that claim is checked, never trusted), or its recorded skip with `diff` switched off
    (ADR-0033)."""
    n, wt, step, values = step_run.n, step_run.wt, step_run.step, step_run.values
    judged = judged_text(step_run)
    if judged is None:
        return None
    if has_kind(step, ledger.BRANCH_REPAIR_MARK) and owed_regrade(step_run):
        return None
    if has_kind(step, "⟦test-quality⟧") and quality_step.possible_bug(wt, values["leaf"]):
        committed = assertion_change.diff_names(wt, values["step_base"])
        if committed.strip():
            raise fused.Stop(DEVELOP, "POSSIBLE-BUG: reported over commits since the step base: %s"
                             % " ".join(committed.split()), 2)
        return None
    if fused_step.verify_switched_off(wt, n, "diff"):
        fused_step.skip_verdict("verify", step_run, "diff")
        return None
    return judged


def judged_text(step_run):
    """The verifier's step text, a removal or owed-refactor step's rewritten, an extra-code step's with its leaf's
    NEEDED: and NOT_NEEDED: lines; None as judged_removal."""
    judged = step_run.step
    if extra_code.recognises(judged):
        report = judgement_lines(step_run)
        judged = extra_code.judged(judged, ["%s: %s" % (key, value) for key in report for value in report[key]])
    if has_kind(step_run.step, "⟦redundant-case⟧"):
        judged = judged_removal(step_run)
    if judged is not None and has_kind(step_run.step, OWED_REFACTOR_MARK):
        judged = naming_refactoring(step_run)
    return judged


def judged_removal(step_run):
    """The removal step's text naming only its proven cases; None, the leaf's commits dropped, with none proven."""
    proven = removal_proof.prove_removal(step_run) if removal_proof.only_case_file(step_run) else []
    if not proven:
        drop_leaf_commits(step_run.wt, step_run.values)
        return None
    return removal_proof.naming_only(step_run.step, proven)


def naming_refactoring(step_run):
    """The owed-refactor step's text, its candidate as `refactor-owed.sh step` prints it."""
    candidate = owed_candidate(step_run)
    named = fused.checked("verify", fused.script(OWED_SCRIPT), "step", candidate, cwd=step_run.wt)
    return step_run.step.replace(candidate, named.rstrip("\n"))


def owed_candidate(step_run):
    """The longest not-done candidate of the owed file that the step's text holds."""
    rows = refactor_owed.not_done_records(refactor_owed.owed_lines(os.path.join(step_run.wt, OWED % step_run.n)))
    return max((text for _, _, text in rows if text in step_run.step), key=len)


def record_applied(step_run):
    """The step's candidate recorded applied with HEAD, the leaf's last commit; step-tick.sh commits the owed file."""
    wt = step_run.wt
    sha, _, subject = fused.checked("tick", "git", "log", "-1", "--format=%h %s", cwd=wt).rstrip("\n").partition(" ")
    fused.checked("tick", fused.script(OWED_SCRIPT), "applied", OWED % step_run.n, owed_candidate(step_run),
                  sha, subject, cwd=wt)


def record_failed(step_run):
    fused.checked("tick", fused.script(OWED_SCRIPT), "not-done", OWED % step_run.n, owed_candidate(step_run),
                  "step-failed", cwd=step_run.wt)


def drop_leaf_commits(wt, values):
    fused.checked(DEVELOP, "git", "reset", "--hard", values["step_base"], cwd=wt)


def undo_whole_leaf(wt, values):
    drop_leaf_commits(wt, values)
    fused.checked(DEVELOP, "git", "clean", "-fdq", cwd=wt)


def owed_regrade(step_run):
    """True when `prose-owed.sh .` exits 1 listing only units whose files the step's diff changed, and the fast tier
    fails on nothing else: one ⟦skill-edit⟧ step per unit is added after <step>, committed as a plan: commit, in place
    of a verdict-diff."""
    n, wt, step, values = step_run.n, step_run.wt, step_run.step, step_run.values
    code, listing, _ = fused.call(fused.script("prose-owed.sh"), ".", cwd=wt)
    units = [line.strip() for line in listing.splitlines() if line.strip()]
    if code != 1 or not units:
        return False
    changed = set(assertion_change.diff_names(wt, values["step_base"]).split())
    if any(unit.partition("#")[0] not in changed for unit in units) or not fast_tier_clean(n, wt):
        return False
    path = run_dir.ledger(wt, n)
    texts = [REGRADE % unit for unit in units]
    request = add_ledger_step.Request(path, "after", step, tuple(texts))
    if add_ledger_step.add(request, add_ledger_step.Options(regrade=True)) != 0:
        raise fused.Stop("verify", "add-ledger-step.sh refused the regrade steps", 2)
    for command in fused_step.plan_commit_commands(path, "plan: regrade the prose the repair left owing"):
        fused.checked("verify", *command, cwd=wt)
    return True


def fast_tier_clean(n, wt):
    """True when the preflight's fast command, run through timed-test-run.sh, exits 0, or exits 1 or 2 (make's code
    for any failed recipe) with a bounded report naming no failed and no errored case: the owed prose is then the
    tier's only failure. No counts is False."""
    fast = fused.read_settled(run_start.preflight_file(n))["fast_cmd"]
    code, out, _ = fused.call(fused.script("timed-test-run.sh"), "fast", "", *run_line.argv(fast), cwd=wt)
    if code == 0:
        return True
    counts = re.search(r", (\d+) passed, (\d+) failed, (\d+) error$", out.split("\n", 1)[0])
    return code in (1, 2) and counts is not None and int(counts[1]) > 0 and counts.group(2, 3) == ("0", "0")


def launch_verdict(where, ctx, settled):
    """verdict-diff's launch, stopping at <where>: the one set of run-verdict.sh arguments diff-step.sh and revise.sh's
    re-verify share, against the step base taken before the develop-diff leaf ran (REVISE.md *The diff phase*).
    A `judged` value, when held, is the verifier's --step text in place of the step."""
    n, wt, step, values = ctx
    fast = settled["fast_cmd"]
    fused.launch(where, wt, VERDICT_DIFF, "run-verdict.sh", "--step", values.get("judged") or step, "--fast-cmd", fast,
                 "--branch-base", fused_step.branch_base(where, wt, n), "diff", SPEC % n, values["step_base"],
                 env=fused.step_env(n, step, VERI_TEST_CMD=fast), out=caller_breaks.DIFF_REASON,
                 err=".tdd/verify-diff.err")



if __name__ == "__main__":
    import entry
    entry.run(main, sys.argv[1:])
