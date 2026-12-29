"""leaf-timeout.sh's derivation, run in-process."""
if __name__ == "__main__": __import__("runpy").run_path(__import__("sys").path[0] + "/pycache_prefix.py")
import os
import pathlib
import sys

import ceiling
import entry
import paths
import run_pins
import tunables

USAGE = "usage: leaf-timeout.sh <baseline-seconds> [refactor | --full <full-seconds> [--reused]]"
Malformed = run_pins.MalformedTimeout
settled = run_pins.settled_timeout


def is_whole(text):
    return entry.whole_number(text, 0) is not None


def require_seconds(name, value):
    if not is_whole(value):
        return entry.refuse(f"leaf-timeout: {name} must be a whole number >= 0: {value}", usage=USAGE)
    return 0


def record(timeout):
    issue = tunables.read("VERI_ISSUE")
    if not issue:
        return
    here = pathlib.Path.cwd()
    root = next((d for d in (here, *here.parents) if (d / ".git").exists()), here)
    os.makedirs(os.path.join(root, ".tdd"), exist_ok=True)
    try:
        with open(run_pins.timeout_pin_path(root, issue), "x") as settled:
            settled.write(f"{timeout}\n")
    except FileExistsError:
        pass


def idle_full_tier(fallback):
    """The full tier's idle seconds the test-ceiling record holds, else `fallback`."""
    idle = ceiling.read_idle("all")
    return fallback if idle is None else idle


def main(argv):
    override = tunables.read("VERI_TIMEOUT")
    if override:
        if not is_whole(override) or int(override) < 1:
            return entry.refuse(f"leaf-timeout: VERI_TIMEOUT must be a whole number >= 1: {override}")
        print(int(override))
        return 0
    baseline = argv[0] if argv else ""
    code = require_seconds("<baseline-seconds>", baseline)
    if code:
        return code
    if argv[1:2] == ["--full"]:
        full = argv[2] if len(argv) > 2 else ""
        code = require_seconds("<full-seconds>", full)
        if code:
            return code
        reused = argv[3:4] == ["--reused"]
        baseline = idle_full_tier(full) if reused and int(baseline) == 0 else full
    derived = max(900, int(baseline) * 6)
    if argv[1:2] == ["refactor"]:
        budget = tunables.get("VERI_REFACTOR_BUDGET", unless_empty=True)
        if not is_whole(budget):
            return entry.refuse(f"leaf-timeout: VERI_REFACTOR_BUDGET must be a whole number >= 0: {budget}")
        derived = derived * max(1, int(budget))
    if tunables.read("VERI_ISSUE") and paths.inside_scripts(__file__):
        return entry.refuse("leaf-timeout.sh: type this from the run's worktree,"
                            " not from the skill's own scripts directory")
    record(derived)
    print(derived)
    return 0


if __name__ == "__main__":
    entry.run(main, sys.argv[1:])
