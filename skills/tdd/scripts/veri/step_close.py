"""step-close.sh's computation, run in-process: a step's close-out after a passing or skipped verify-refactor
(SKILL.md *Refactor loop*, sub-step 6's PASS branch), made in one call after a clean refactor-half.sh (PRD 027.8)."""
if __name__ == "__main__": __import__("runpy").run_path(__import__("sys").path[0] + "/pycache_prefix.py")
import collections
import contextlib
import os
import pathlib
import re
import sys
import time

import fused
import fused_step
import github
import github_queue
import plan_publish
import run_dir
import tunables
from frozen_record import body_record
from ledger import PENDING_MARK
from next_pending_refactor import refactor_pending
from refactor_half import first_budget

NAME = "step-close"
USAGE = "usage: step-close.sh <n>"
LEDGER = run_dir.ledger("", "%s")
SUBSTEP = "6"
HALF_STAGE = "refactor-half"
REFACTOR_HALF = run_dir.issue_file("", "%s", "-refactor-half")
SPEC = run_dir.issue_file("", "%s", "-spec.md")
TESTS_FROZEN = "tests-frozen.sh"
COMMENT = "comment.sh"

# The $S/ scripts this call makes, in the order each is first made (git and gh aside); unit/test_step_close.py fails
# when one is a script SKILL.md's Refactor loop section does not name (FC19).
CALLS = ("graded-changed.sh", TESTS_FROZEN, "stop-requested.sh", "detach-leaf.sh", "supervise.sh",
         "run-verdict.sh", "wait-leaf.sh", "refactor-budget.sh", "refactor-touched.sh", "clear-refactor-pending.sh",
         "push-branch.sh", "event.sh", COMMENT, "criterion-finished.sh", "ledger-steps.sh", "tick-issue-criterion.sh",
         "next-unchecked.sh", "run-affordable.sh")
Criterion = collections.namedtuple("Criterion", "wt n k")


def main(argv):
    return fused.entry(argv, NAME + ".sh", run)


def run(n):
    given = fused_step.inputs(NAME + ".sh", n, LEDGER)
    if given is None:
        return 2
    _, wt = given
    step = fused_step.first_step(wt, n, refactor_pending)
    if step is None:
        sys.stderr.write("step-close.sh: no refactor-pending step\n")
        return 2
    here = fused_step.StageRun(NAME, wt, n, step)
    if not record_verdict(here):
        return 1
    for uncovered in read_half(wt, n).get("uncovered_spec", []):
        raise fused.Stop(SUBSTEP, "uncovered_spec=" + uncovered, 1)
    green_sha = green_commit(here)
    fused_step.refresh(here, HALF_STAGE, {"green_sha": green_sha})
    checks(here, green_sha)
    # Past the checks the push may have landed: an unforeseen error names 6, so the conductor goes on from 6
    # rather than redoing the branch from its start, which would end the stage and post step-done twice.
    with unforeseen_stops(SUBSTEP):
        commit(here)
        mirror(wt, n, step)
        stop_check(wt)
        return fused.settle(wt, n, NAME, ["next=" + next_stop(wt, n)])


def green_commit(here):
    # The step's green commit is the last that changed its refactor-pending line's count: a later plan commit that
    # only inserted a step after it leaves that count alone (#4510). The checkbox's "] " anchors the text, so a
    # step whose text ends in this one's is not matched.
    wt, n, step = here.wt, here.n, here.step
    line = "] " + step + PENDING_MARK
    green_sha = fused.checked(SUBSTEP, "git", "log", "-1", "--format=%H", "-S", line, "--", LEDGER % n, cwd=wt).strip()
    if not green_sha:
        raise fused.Stop(SUBSTEP, "no green commit for %s in %s" % (step, LEDGER % n), 2)
    return green_sha


def record_verdict(here):
    """The verdict logged in the refactor-half record, with the flags a new log adds; False when no record is made."""
    settled_after = settled_verdict(here.wt, here.n)
    verdict_log, uncovered = fused_step.verdict(here.wt)
    if fused_step.record(here, here.step, (("verdict_log", verdict_log),)) is None:
        return False
    if settled_after != verdict_log:
        # The log is the flags' committed source: a record settled after another verdict (or none) gains them, so a
        # revised PASS's uncovered behaviour is never skipped (#4029); a log the record was settled after adds nothing.
        fused_step.gain(here, HALF_STAGE, "uncovered_spec", uncovered)
    return True


@contextlib.contextmanager
def unforeseen_stops(at):
    """Within it, an error that is neither a Stop nor a Waiting becomes a Stop at <at> with exit 2."""
    try:
        yield
    except (fused.Stop, fused.Waiting):
        raise
    except Exception as error:
        raise fused.Stop(at, "%s %s" % (type(error).__name__, error), 2) from error


def ledger_text(wt, n):
    with open(os.path.join(wt, LEDGER % n), encoding="utf-8", errors="surrogateescape") as f:
        return f.read()


def mirror(wt, n, step):
    """6's mirror (CO7): the step-done comment, each `⟦criterion k⟧` of the step asked whether it is finished (0 ticks
    criterion k's first line in the issue body, 3 ticks nothing), then the step-done mark. While GitHub is down
    (#4803) a finished criterion is queued as a `tick` for `github-queue.sh replay` instead, reading no issue body:
    GitHub is asked once per step, up front at the first finished criterion (`.tdd/github-outage` in the main working
    tree, else github-status.sh's read), and an incident begun after that is caught by a body read or tick that got no
    answer while github-status reports one, which queues that criterion and every later one. A body read or tick a
    rate limit refused queues them the same way and starts the queue's hold; while that hold is on, every finished
    criterion is queued with no GitHub call."""
    fused.checked(SUBSTEP, fused.script(COMMENT), n, "step-done", cwd=wt)
    top = github_queue.root(wt)
    queuing = None
    for k in re.findall(r"⟦criterion (\d+)⟧", step):
        if asked(fused.script("criterion-finished.sh"), k, cwd=wt, stdin=ledger_text(wt, n),
                 err=run_dir.run_file("", "criterion-finished.err")) == 0:
            if queuing is None:
                queuing = top is not None and (github_queue.on_hold(top) or github_queue.down(top))
            if queuing:
                github_queue.queue_tick(top, n, k)
            else:
                queuing = tick_or_queue(top, Criterion(wt, n, k))
    done = fused.checked(SUBSTEP, fused.script("ledger-steps.sh"), "last-done", cwd=wt, stdin=ledger_text(wt, n))
    fused.mark(SUBSTEP, wt, n, done.strip(), "step-done")


def tick_or_queue(top, criterion):
    """Criterion k ticked (False), or queued after a refusal the queue takes (True); any other refusal stops."""
    try:
        tick(criterion)
    except fused.Stop as stop:
        limited = github.refusal_kind(stop.stderr) == github.RATE_LIMIT
        if top is None or not (limited or stop.code == 2 and github_queue.incident()):
            raise
        github_queue.queue_tick(top, criterion.n, criterion.k)
        if limited:
            github_queue.hold_queue(top)
        return True
    return False


def tick(criterion):
    """Criterion k's first line in the issue body, ticked with tick-issue-criterion.sh, whose 3 goes on like its 0."""
    wt, n, k = criterion
    body = plan_publish.gh(SUBSTEP, "api", "repos/{owner}/{repo}/issues/%s" % n, "-q", ".body", wt=wt)
    line = fused.checked(SUBSTEP, fused.script("ledger-steps.sh"), "criterion", k, cwd=wt, stdin=body).strip()
    fused.checked(SUBSTEP, fused.script("tick-issue-criterion.sh"), n, line, ok=(0, 3), cwd=wt)


def next_stop(wt, n):
    """Where the run goes next (CO8): `draft-pr` when next-unchecked.sh exits 3, else `cycle` when run-affordable.sh,
    given the count of open steps a cycle closes, exits 0 or 3; any other answer stops it."""
    if asked(fused.script("next-unchecked.sh"), cwd=wt, stdin=ledger_text(wt, n)) == 3:
        return "draft-pr"
    rows = fused.checked(SUBSTEP, fused.script("ledger-steps.sh"), cwd=wt, stdin=ledger_text(wt, n)).splitlines()
    open_steps = sum(1 for row in rows if row.split("\t")[1:3] == ["open", "step"])
    asked(fused.script("run-affordable.sh"), str(open_steps), cwd=wt)
    return "cycle"


def asked(name, *args, **kw):
    """A question whose exit 0 or 3 is the answer: that code; any other stops it at 6."""
    code, _, _ = fused.call(name, *args, **kw)
    if code not in (0, 3):
        raise fused.Stop(SUBSTEP, fused.shown(name, *args, **kw) + " exit %d" % code, code)
    return code


def checks(here, green_sha):
    """6's checks before the clear (CO2, CO3): graded units, the refactored re-record."""
    wt, n = here.wt, here.n
    fused.checked(SUBSTEP, fused.script("graded-changed.sh"), green_sha, cwd=wt)
    rerecord = (fused.script(TESTS_FROZEN), "rerecord-refactored", LEDGER % n, green_sha)
    code, refused, said = fused.call(*rerecord, cwd=wt)
    if code == 0:
        return
    skipped = skipped_cases(wt, refused, said) if code == 1 else ()
    if not skipped:
        raise fused.Stop(SUBSTEP, fused.shown(*rerecord) + " exit %d" % code, code)
    verdict = judge(here, skipped)
    if verdict == 1:
        leave_rejected(here, green_sha, skipped)
    if verdict:
        raise fused.Stop(SUBSTEP, "verdict-test-change exit %d" % verdict, verdict)
    approve(wt, n, skipped)
    fused.checked(SUBSTEP, *rerecord, cwd=wt)


def leave_rejected(here, green_sha, cases):
    """refactor-half's rejected record and verify-refactor reason, which `revise.sh <n> refactor` starts from."""
    wt, n, step = here.wt, here.n, here.step
    reason = ""
    with contextlib.suppress(FileNotFoundError):
        reason = test_change_reason(wt)
    reason += "".join("\nTEST_CHANGE: %s" % case for case in cases)
    with open(run_dir.run_file(wt, "verify-refactor.reason"), "w") as f:
        f.write(reason)
    half = fused.read_settled(os.path.join(wt, REFACTOR_HALF % n))
    if "count" not in half:
        half = done_by_hand(wt, green_sha)
    green = fused_step.record(fused_step.StageRun(HALF_STAGE, wt, n), step)
    values = {"green_sha": green_sha, "step_green": green_sha, "test_path": green["test_path"],
              "count": int(half["count"]), "budget": int(half["budget"]), "stopped": half["stopped"],
              "touched": half["touched"], "ran": False, "candidates": [], "flags": []}
    fused.save_wait(wt, n, HALF_STAGE + "-rejected", "verdict-refactor", values, step)


def done_by_hand(wt, green_sha):
    """The count, budget, stop reason and files a refactor done by hand leaves out of its record, from git and the
    budget script: seam-settle.sh writes only the keys of a clean close."""
    count = int(fused.checked(SUBSTEP, "git", "rev-list", "--count", green_sha + "..HEAD", cwd=wt).strip())
    touched = fused.checked(SUBSTEP, fused.script("refactor-touched.sh"), green_sha, cwd=wt, ok=(0, 3)).strip()
    return {"count": count, "budget": first_budget(wt)[1], "touched": touched, "stopped": "nothing-left"}


def skipped_cases(wt, refused, said):
    """`<file>::<case>` of each frozen case a `skipped:` line of <said> names and a line of <refused> names."""
    cases = set()
    for path in pathlib.Path(run_dir.run_file(wt, "")).glob("tests-frozen-*.record"):
        for name, case, _ in filter(None, map(body_record, path.read_text().splitlines())):
            if (any(line.startswith("skipped: %s %s (" % (name, case)) for line in said.splitlines())
                    and any(line.startswith(case + " (") for line in refused.splitlines())):
                cases.add(name + "::" + case)
    return cases


def judge(here, cases):
    """verdict-test-change over <cases>, launched unless this conductor already has, and waited on: its code."""
    wt, n, step = here.wt, here.n, here.step
    leaf = "verdict-test-change"
    if fused.load_wait(wt, n, NAME) is None:
        fused.launch(SUBSTEP, wt, leaf, "run-verdict.sh", "--branch-base", fused_step.branch_base(SUBSTEP, wt, n),
                     "test-change", SPEC % n, *cases, env=fused.step_env(n, step),
                     out=run_dir.run_file("", "verify-test-change.reason"),
                     err=run_dir.run_file("", "verify-test-change.err"))
        fused.save_wait(wt, n, NAME, leaf, {})
    return fused.wait(wt, n, NAME, leaf)


def approve(wt, n, cases):
    """<cases> re-recorded with the verify-test-change reason as the approval."""
    fused.checked(SUBSTEP, fused.script(TESTS_FROZEN), "rerecord-approved", LEDGER % n, "--approval",
                  test_change_reason(wt), *cases, cwd=wt)
    fused.checked(SUBSTEP, fused.script(COMMENT), n, "test-change", *cases, cwd=wt)


def test_change_reason(wt):
    with open(run_dir.run_file(wt, "verify-test-change.reason")) as f:
        return f.read()


def commit(here):
    """The tree check (CO4, D10), then the clear, the `chore: refactor verified` commit and its push (CO5), the
    stage's end."""
    wt, n, step = here.wt, here.n, here.step
    allowed = {LEDGER % n, run_dir.issue_file("", n, "-added.md"), run_dir.refactor_owed("", n)}
    if set(fused.changed_paths(SUBSTEP, wt)) - allowed:
        raise fused.Stop(SUBSTEP, "tree-check", 1)
    fused.checked(SUBSTEP, fused.script("clear-refactor-pending.sh"), LEDGER % n, step, cwd=wt)
    fused.checked(SUBSTEP, "git", "add", "-A", cwd=wt)
    subject = "chore: refactor verified for %s (#%s)" % (fused_step.summary(step), n)
    fused.checked(SUBSTEP, "git", "commit", "-m", subject, cwd=wt)
    fused.checked(SUBSTEP, fused.script("push-branch.sh"), cwd=wt)
    stage_end(wt, n)


def stop_check(wt, at=SUBSTEP):
    """The stop ask (CO6), after the mirror: any answer but 3 stops the call, leaving the step mirrored and marked
    step-done."""
    code, said, _ =fused.call(fused.script("stop-requested.sh"), cwd=wt)
    if code != 3:
        raise fused.Stop(at, "stop-requested.sh exit %d%s" % (code, " " + said.strip() if said.strip() else ""), code)


def stage_end(wt, n):
    """The refactor-loop stage ends with status 0 once the push exits 0, before the mirror and the stop check."""
    try:
        with open(run_dir.run_file(wt, "stage-rl.t")) as f:
            started = int(f.read().strip())
    except (OSError, ValueError) as error:
        raise fused.Stop(SUBSTEP, "no .tdd/stage-rl.t", 2) from error
    fused.checked(SUBSTEP, fused.script("event.sh"), "stage-end", "stage=refactor-loop", "status=0",
                  "secs=%d" % (int(time.time()) - started), cwd=wt, env=tunables.with_values(VERI_ISSUE=n))


def settled_verdict(wt, n):
    """The `verdict_log=` the refactor-half record was settled after, before any refresh; None without one."""
    try:
        return fused.read_settled(os.path.join(wt, REFACTOR_HALF % n)).get("verdict_log")
    except OSError:
        return None


def read_half(wt, n):
    """{key: [its values, in order]} of .tdd/issue-<n>-refactor-half, which may hold a key more than once."""
    values = {}
    with open(os.path.join(wt, REFACTOR_HALF % n), encoding="utf-8", errors="surrogateescape") as f:
        for line in f.read().splitlines():
            if "=" in line:
                key, value = line.split("=", 1)
                values.setdefault(key, []).append(value)
    return values


if __name__ == "__main__":
    import entry
    entry.run(main, sys.argv[1:])
