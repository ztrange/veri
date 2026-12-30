"""Which proof a leaf lacks before it may launch."""
import launch_evidence
from frozen_record import work_tree_hash


def missing(name, step, text_of_step, repairs_ci):
    if name.startswith("develop-green") and step and launch_evidence.red_unpassed(step) and not repairs_ci():
        return f"step {step} has no verify-red PASS after its latest red leaf"
    if name.startswith(("verify-red", "verify-green")) and not work_tree_hash():
        return "the work-tree hash could not be computed"
    return None
