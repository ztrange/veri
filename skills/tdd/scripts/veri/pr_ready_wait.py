"""pr-ready-wait.sh's computation, run in-process: DRAFT-PR.md sub-step 2's first block on its clean path, the PR
url read, the run's record closed and pushed (pr_finish.close, #4332), readying the PR and its first CI wait, made in
one call (PRD 027.10)."""
if __name__ == "__main__": __import__("runpy").run_path(__import__("sys").path[0] + "/pycache_prefix.py")
import os
import sys

import fused
import fused_step
import pr_finish

NAME = "pr-ready-wait"
USAGE = "usage: pr-ready-wait.sh <n>"
WHERE = "2"
NO_CHECKS = "has no checks"
WAIT = "wait-ci.sh"  # the `waiting on` name of the CI wait
CONFLICT = "conflicts with its base branch"  # what a wait-ci.sh exit 2 that is not a ci-timeout names

# The $S/ scripts this call makes, in the order each is first made (git and gh aside); unit/test_pr_ready_wait.py fails
# when one is a script DRAFT-PR.md sub-step 2's first block does not name (FC19).
CALLS = ("branch-suite.sh", "tick-ledger.sh", "ledger-steps.sh", "tick-issue-criterion.sh", "event.sh", "metrics.sh",
         "push-branch.sh", "pr-ready.sh", "wait-ci.sh")


def main(argv):
    return fused.entry(argv, NAME + ".sh", run)


def run(n):
    given = fused_step.inputs(NAME + ".sh", n, pr_finish.LEDGER)
    if given is None:
        return 2
    _, wt = given
    if pr_finish.stacked(NAME, wt, n):
        return 2
    resumed = fused.load_wait(wt, n, NAME)
    head = None
    if resumed is not None:
        head = pr_finish.answered(WHERE, "git", "rev-parse", "HEAD", cwd=wt).strip()
        if resumed[1].get("head") != head:
            # A head moved since the record (a ⟦ci-repair⟧ step after a kept ci-timeout record): close afresh (#5411).
            os.remove(fused.wait_record(wt, n, NAME))
            resumed, head = None, None
    if resumed is not None:
        values = resumed[1]
    else:
        values = ready(wt, n)
        fused.save_wait(wt, n, NAME, WAIT, values)
    ci_wait(wt, n, NAME, values["pr_url"], head)
    lines = ["pr_url=" + values["pr_url"], "pr_number=" + values["pr_number"], "ci=green"]
    lines += ["metrics=%d" % values["metrics"]] if values["metrics"] else []
    return fused.settle(wt, n, NAME, lines + (["no_checks=1"] if NO_CHECKS in said(wt, ".tdd/wait-ci.err") else []))


def ci_wait(wt, n, owner, url, head=None):
    """`wait-ci.sh <pr-url> 540 "" <head>` into .tdd/wait-ci.out and .tdd/wait-ci.err (RC3, MC4): exit 3 raises
    Waiting, <owner>'s wait record kept, as an exit 2 naming no conflict (a ci-timeout, #5411) does, so a call made
    again after its adjudicated retry waits on the same head and pushes nothing that restarts CI; else the record is
    removed; 1 and 2 stop it, and an exit 0 with a non-empty .tdd/ci-flake.out stops it with exit 1, so the block
    writes the `ci-flake` event."""
    head = head or pr_finish.answered(WHERE, "git", "rev-parse", "HEAD", cwd=wt).strip()
    waited = (fused.script("wait-ci.sh"), url, "540", "", head)
    files = {"out": ".tdd/wait-ci.out", "err": ".tdd/wait-ci.err"}
    code = fused.call(*waited, cwd=wt, **files)[0]
    if code == 3:
        raise fused.Waiting(WAIT)
    if code != 2 or CONFLICT in said(wt, files["err"]):
        os.remove(fused.wait_record(wt, n, owner))
    if code != 0:
        raise fused.Stop(WHERE, fused.shown(*waited, **files) + " exit %d" % code, code)
    if said(wt, ".tdd/ci-flake.out").strip():
        raise fused.Stop(WHERE, "wait-ci.sh exit 0 with .tdd/ci-flake.out non-empty", 1)


def ready(wt, n):
    """The PR url (RC1), the run's record closed and pushed with its tree check (pr_finish.close; RC4, D10), then
    pr-ready.sh on the head (RC2): {"pr_url", "pr_number", "metrics", "head"}, the head the one a resumed call's
    HEAD must still be for its record to stand."""
    url = pr_finish.pr_url(wt)
    metrics = pr_finish.close(wt, n, url)
    number = url.rstrip("/").rsplit("/", 1)[-1]
    head = pr_finish.answered(WHERE, "git", "rev-parse", "HEAD", cwd=wt).strip()
    fused.checked(WHERE, fused.script("pr-ready.sh"), number, head, cwd=wt, err=".tdd/pr-ready.err")
    return {"pr_url": url, "pr_number": number, "metrics": metrics, "head": head}


def said(wt, path, absent=""):
    """The text of <path> under the worktree; <absent> when it cannot be read."""
    try:
        with open(os.path.join(wt, path), encoding="utf-8", errors="replace") as f:
            return f.read()
    except OSError:
        return absent


if __name__ == "__main__":
    import entry
    entry.run(main, sys.argv[1:])
