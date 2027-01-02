"""step-cost.sh's computation: what one step of the run has spent on leaves, read off the
run's `usage` events.

The figure is leaf spend only. The conductor's own `usage` lines are skipped, so its spending
is in no figure `step-cost.sh` prints — never quote one as "what this step cost" in full.
"""
if __name__ == "__main__": __import__("runpy").run_path(__import__("sys").path[0] + "/pycache_prefix.py")
import os
import sys

import entry
import event_log

RUN_MODE = "--run"
STEPS_MODE = "--steps"
USAGE = "usage: step-cost.sh <step-text> | %s | %s" % (RUN_MODE, STEPS_MODE)


def main(argv):
    if len(argv) != 1:
        return entry.refuse("step-cost.sh: expected exactly one argument, got %d" % len(argv), usage=USAGE)
    step = argv[0]
    if step.startswith("-") and step not in (RUN_MODE, STEPS_MODE):
        return entry.refuse("step-cost.sh: unknown option '%s'" % step, usage=USAGE)
    code, out = step_costs(step, logical_cwd())
    sys.stdout.write(out)
    return code


def cost(event):
    try:
        return float(event.get("total_cost_usd"))
    except (TypeError, ValueError):
        return 0.0


def logical_cwd():
    pwd = os.environ.get("PWD", "")
    try:
        if os.path.isabs(pwd) and os.path.samefile(pwd, "."):
            return pwd
    except OSError:
        pass
    return os.getcwd()


def _usage(cwd):
    log_path = event_log.path(cwd)
    if not os.access(log_path, os.R_OK):
        log = event_log.path("")
        sys.stderr.write("step-cost.sh: cannot read %s in %s — run from the run's worktree\n" % (log, cwd))
        return 2, []
    usage = event_log.events(cwd, "usage", skip_unreadable=True, errors="strict")
    usage = [e for e in usage if e.get("actor") != "conductor"]
    return 0 if usage else 3, usage


def step_rows(cwd):
    status, usage = _usage(cwd)
    rows = {}
    for e in usage:
        s = e.get("step", "")
        dollars, leaves = rows.get(s, (0.0, 0))
        rows[s] = dollars + cost(e), leaves + 1
    return status, rows


def step_costs(step, cwd):
    if step == STEPS_MODE:
        status, rows = step_rows(cwd)
        return status, "".join("%.2f %d\n" % row for row in rows.values())
    status, usage = _usage(cwd)
    if step != RUN_MODE:
        usage = [e for e in usage if e.get("step", "") == step]
    if not usage:
        return status or 3, ""
    return 0, "%.2f\n" % sum(cost(e) for e in usage)


if __name__ == "__main__":
    entry.run(main, sys.argv[1:])
