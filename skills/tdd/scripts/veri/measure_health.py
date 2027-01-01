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
import pid_file
import preflight_baseline
import run_start
import tunables
from status_stack import ISO_UTC

NAME = "measure-health"
SCRIPT = NAME + ".sh"
STDERR_PREFIX = SCRIPT + ": "
USAGE = "usage: %s <n>" % SCRIPT
MEASUREMENT = "codebase-health.sh"
TOTAL_SECONDS = "600"
UNTRACKED = "untracked"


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


def old_one_ended(detach, name, wt):
    """Stop the measurement a dead conductor left with its process group; whether it is over."""
    code = fused.call(detach, "wait", name, "--total", "0", cwd=wt)[0]
    if code in (0, 1):
        return True
    recorded = os.path.join(wt, ".tdd", name + ".pid")
    pid = pid_file.alive_in(recorded)
    return (pid is None or (pid_file.ps_field("stat", pid) or "").startswith("Z")
            or not pid_file.start_matches(recorded, pid))


def untracked(wt):
    code, out, _ = fused.run_script("git", "ls-files", "-z", "--others", "--exclude-standard", cwd=wt)
    return code, out.split("\0")


def start_measurement(n, wt, name, left):
    detach = fused.script("detach-command.sh")
    if left is not None and not old_one_ended(detach, name, wt):
        with open(fused.wait_record(wt, n, NAME), "w") as f:
            f.write(left)
        sys.stderr.write(STDERR_PREFIX + "the measurement another conductor started could not be stopped\n")
        return False, None
    code, listed = untracked(wt)
    before = None if code != 0 else listed
    with contextlib.suppress(ValueError):
        before = json.loads(left or "")["values"][UNTRACKED]
    with contextlib.redirect_stderr(io.StringIO()):
        started = fused.call(detach, "start", name, fused.script(MEASUREMENT), cwd=wt,
                             env=tunables.with_values(VERI_DETACH_LIMIT=TOTAL_SECONDS))[0]
    if started != 0:
        sys.stderr.write(STDERR_PREFIX + "the measurement could not be started\n")
        return False, None
    fused.save_wait(wt, n, NAME, name, {UNTRACKED: before})
    return True, before


def start_or_resume(n, wt, name, record):
    left = None
    if os.path.exists(record):
        with open(record) as f:
            left = f.read()
    waiting = fused.load_wait(wt, n, NAME)
    if waiting is None:
        return start_measurement(n, wt, name, left)
    return True, waiting[1][UNTRACKED]


def run(n):
    settled = fused.read_settled(run_start.preflight_file(n))
    wt = settled["worktree"]
    head = fused.call("git", "rev-parse", "HEAD", cwd=wt)[1].strip()
    if any(event.get("commit") == head for event in event_log.events(wt, event_table.CODEBASE_HEALTH)):
        return 0
    name = "issue-%s-codebase-health" % n
    detach = fused.script("detach-command.sh")
    record = fused.wait_record(wt, n, NAME)
    started, before = start_or_resume(n, wt, name, record)
    if not started:
        return 0
    waited, code, _ = fused.call(detach, "wait", name, "--total", TOTAL_SECONDS, cwd=wt, err=".tdd/%s.wait.err" % name)
    fused.wait_over(waited, name, record)
    if waited == 2:
        sys.stderr.write(STDERR_PREFIX + "the measurement was given up\n")
    if waited == 1:
        sys.stderr.write(STDERR_PREFIX + "%s exited %s\n" % (MEASUREMENT, code.strip()))
    if waited == 0:
        record_figures(n, settled, name)
    if before is not None:
        for left_behind in set(untracked(wt)[1]) - set(before):
            os.remove(os.path.join(wt, left_behind))
    return 0


if __name__ == "__main__":
    entry.run(main, sys.argv[1:])
