"""Which proof a leaf lacks before it may launch."""
import launch_evidence


def missing(name, step, text_of_step, repairs_ci):
    if name.startswith("develop-green") and step and launch_evidence.red_unpassed(step) and not repairs_ci():
        return f"step {step} has no verify-red PASS after its latest red leaf"
    return None
