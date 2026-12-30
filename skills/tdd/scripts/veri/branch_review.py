"""The branch verifier's review of a run's branch."""
import fused
import fused_step

STAGE = "1"


def start_reviewer(run, leaf, reason):
    fused_step.branch_base(STAGE, run.wt, run.n)
    fused.launch(STAGE, run.wt, leaf, "run-verdict.sh", env=None, out=reason, err=".tdd/verify-branch.err")
