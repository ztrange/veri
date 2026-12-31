"""measure-health.sh's stage of the Draft PR step, run in-process."""
if __name__ == "__main__": __import__("runpy").run_path(__import__("sys").path[0] + "/pycache_prefix.py")
import calendar
import contextlib
import io
import json
import os
import sys
import time

import entry
import event_log
import event_table
import fused
import github
import preflight_baseline
import run_start
import tunables
from status_stack import ISO_UTC

NAME = "measure-health"
SCRIPT = NAME + ".sh"
STDERR_PREFIX = SCRIPT + ": "
USAGE = "usage: %s <n>" % SCRIPT
MEASUREMENT = "codebase-health.sh"


def main(argv):
    return fused.entry(argv, SCRIPT, measure)


def measure(n):
    try:
        return run(n)
    except fused.Waiting:
        raise
    except Exception as error:
        sys.stderr.write(entry.refusal(main, error))
        return 0


def seconds_between(start, end):
    first, last = (calendar.timegm(time.strptime(at, ISO_UTC)) for at in (start, end))
    return last - first


def ci_seconds(wt, settled):
    """The seconds of each step named as the all-tests command in the newest green push run of CI's workflow."""
    workflow = preflight_baseline.push_workflow_name(wt)
    if workflow is None:
        return []
    code, out, _ = fused.run_script(
        "gh", "run", "list", "--workflow", workflow, "--event", "push", "--branch", settled["default_branch"],
        "--status", "success", "--json", "databaseId", run=github.bounded)
    listed = json.loads(out) if code == 0 else []
    if not listed:
        return []
    path = "repos/{owner}/{repo}/actions/runs/%s/jobs" % listed[0]["databaseId"]
    code, out, _ = fused.run_script("gh", "api", path, run=github.bounded)
    if code != 0:
        return []
    return [seconds_between(step["started_at"], step["completed_at"])
            for job in json.loads(out)["jobs"] for step in job["steps"]
            if step["name"] == settled["full_cmd"] and step["conclusion"] == "success"]


def full_time_figures(wt, settled):
    full = [run["seconds"] for run in event_log.events(wt, "test-run")
            if run["tier"] == "all" and not run.get("reused")]
    source = "run"
    if not full:
        with contextlib.suppress(ValueError, KeyError, TypeError, FileNotFoundError):
            full, source = ci_seconds(wt, settled), "ci"
    return {"full_seconds": full[-1], "full_source": source} if full else {}


def record_figures(n, settled, name):
    wt = settled["worktree"]
    output = os.path.join(wt, ".tdd", name + ".out")
    figures = None
    if os.path.exists(output):
        with open(output) as f, contextlib.suppress(ValueError):
            figures = next((json.loads(line) for line in f if line.startswith("{")), None)
    if figures is None:
        sys.stderr.write(STDERR_PREFIX + "%s gave no figures\n" % MEASUREMENT)
    else:
        figures.update(full_time_figures(wt, settled))
        fused.call(fused.script("event.sh"), event_table.CODEBASE_HEALTH, *("%s=%s" % item for item in figures.items()),
                   cwd=wt, env=tunables.with_values(VERI_ISSUE=n))


def run(n):
    settled = fused.read_settled(run_start.preflight_file(n))
    wt = settled["worktree"]
    name = "issue-%s-codebase-health" % n
    detach = fused.script("detach-command.sh")
    total_seconds = "600"
    if fused.load_wait(wt, n, NAME) is None:
        with contextlib.redirect_stderr(io.StringIO()):
            started = fused.call(detach, "start", name, fused.script(MEASUREMENT), cwd=wt)[0]
        if started != 0:
            sys.stderr.write(STDERR_PREFIX + "the measurement could not be started\n")
            return 0
        fused.save_wait(wt, n, NAME, name, {})
    waited, code, _ = fused.call(detach, "wait", name, "--total", total_seconds, cwd=wt, err=".tdd/%s.wait.err" % name)
    fused.wait_over(waited, name, fused.wait_record(wt, n, NAME))
    if waited == 2:
        sys.stderr.write(STDERR_PREFIX + "the measurement was given up\n")
    if waited == 1:
        sys.stderr.write(STDERR_PREFIX + "%s exited %s\n" % (MEASUREMENT, code.strip()))
    if waited == 0:
        record_figures(n, settled, name)
    return 0


if __name__ == "__main__":
    entry.run(main, sys.argv[1:])
