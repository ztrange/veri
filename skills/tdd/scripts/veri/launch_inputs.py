"""Whether the inputs a leaf was launched with are usable."""
import os

import stop_requested
import tunables


def unusable(argv, step):
    """None for usable inputs; `argv` is the leaf's name and command, `step` the value of VERI_STEP."""
    if "VERI_STEP" in tunables.environment() and not step:
        return "VERI_STEP is set but empty"
    if "--step" in argv and argv[argv.index("--step") + 1:][:1] == [""]:
        return "--step is empty"
    if os.path.basename(argv[1]) == "run-leaf.sh":
        if len(argv) < 3:
            return "run-leaf.sh was given no prompt argument"
        if not os.path.exists(argv[2]):
            return f"the prompt file {argv[2]} does not exist"
        if os.path.isfile(argv[2]) and not os.path.getsize(argv[2]):
            return f"the prompt file {argv[2]} is empty"
    if os.path.isfile(stop_requested.FILE):
        with open(stop_requested.FILE) as requested:
            mode = requested.read().strip()
        if mode in ("at-leaf", "now"):
            return f"a stop ({mode}) is pending"
    return None
