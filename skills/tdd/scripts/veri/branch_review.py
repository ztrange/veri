"""The branch verifier's review of a run's branch."""
import fused_step

STAGE = "1"


def start_reviewer(run, leaf, reason):
    fused_step.branch_base(STAGE, run.wt, run.n)
