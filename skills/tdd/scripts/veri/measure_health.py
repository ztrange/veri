"""measure-health.sh's stage of the Draft PR step, run in-process."""
if __name__ == "__main__": __import__("runpy").run_path(__import__("sys").path[0] + "/pycache_prefix.py")
import json
import os
import sys

import fused
import run_start
import tunables

USAGE = "usage: measure-health.sh <n>"


def main(argv):
    if len(argv) != 1:
        print(USAGE, file=sys.stderr)
        return 2
    n = argv[0]
    wt = fused.read_settled(run_start.preflight_file(n))["worktree"]
    name = "issue-%s-codebase-health" % n
    detach = fused.script("detach-command.sh")
    fused.call(detach, "start", name, fused.script("codebase-health.sh"), cwd=wt)
    waited = fused.call(detach, "wait", name, cwd=wt)[0]
    output = os.path.join(wt, ".tdd", name + ".out")
    if waited == 0 and os.path.exists(output):
        with open(output) as f:
            figures = next(json.loads(line) for line in f if line.startswith("{"))
        fused.call(fused.script("event.sh"), "codebase-health", *("%s=%s" % item for item in figures.items()),
                   env=tunables.with_values(VERI_ISSUE=n))
    return 0


if __name__ == "__main__":
    import entry
    entry.run(main, sys.argv[1:])
