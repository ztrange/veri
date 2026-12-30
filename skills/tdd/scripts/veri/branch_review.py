"""The branch verifier's review of a run's branch."""
import os

import fused
import fused_step
import run_dir
import tunables

STAGE = "1"


def start_reviewer(run, leaf, reason):
    base = fused_step.branch_base(STAGE, run.wt, run.n)
    fused.launch(STAGE, run.wt, leaf, "run-verdict.sh", "--fast-cmd", run.settled["fast_cmd"], "--branch-base",
                 base, "branch", run_dir.spec("", run.n),
                 env=tunables.with_values(VERI_TEST_CMD=run.settled["fast_cmd"], VERI_ISSUE=run.n),
                 out=reason, err=".tdd/verify-branch.err")


def passed_tip(run, tip, review, repair):
    passed = os.path.join(run.wt, ".tdd/issue-%s-branch-passed" % run.n)
    if os.path.exists(passed) and open(passed).read().strip() == tip:
        return tip, None
    code, halted = review(run)
    if code == 1:
        return None, repair(run.n, run.wt)
    if code is None:
        return None, halted
    if code != 0:
        return None, code
    tip = fused.checked(STAGE, "git", "rev-parse", "HEAD", cwd=run.wt).strip()
    with open(passed, "w") as f:
        f.write(tip + "\n")
    return tip, None
