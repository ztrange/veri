"""The process helpers, pending wait and carried state preflight's modules share."""
import json
import os
import pathlib
import subprocess
import sys
import tempfile
from dataclasses import dataclass

import fused
import github
import run_dir

SCRIPTS = os.path.normpath(os.path.join(os.path.dirname(os.path.realpath(__file__)), ".."))


def script(name):
    return os.path.join(SCRIPTS, name)


def run_script(name, *args, cwd=None, env=None):
    run = github.bounded if name == "gh" else subprocess.run
    proc = run([name, *args], capture_output=True, text=True, cwd=cwd, env=env)
    return proc.returncode, proc.stdout, proc.stderr


def label(name, *args):
    return " ".join([os.path.basename(name), *args])


def call(name, *args, cwd=None, env=None):
    code, out, err = run_script(name, *args, cwd=cwd, env=env)
    sys.stdout.write(label(name, *args) + " exit " + str(code) + "\n" + out)
    sys.stderr.write(err)
    return code, out, err


class Stop(Exception):
    def __init__(self, step, what, code):
        self.step, self.what, self.code = step, what, code


def checked(step, name, *args, ok=(0,), **kw):
    code, out, _ = call(name, *args, **kw)
    if code not in ok:
        raise Stop(step, label(name, *args), code)
    return out


DETACH = script("detach-command.sh")


@dataclass(frozen=True)
class Job:
    wt: str
    env: dict
    alone: str = None


def wait_on(name, wt, env, alone=None):
    extra = ("--alone", alone) if alone else ()
    return call(DETACH, "wait", name, *extra, cwd=wt, env=env)[0]


def detached(name, cmd, job, started=lambda: None):
    checked(3, DETACH, "start", name, "sh", "-c", cmd, cwd=job.wt, env=job.env)
    started()
    return wait_on(name, job.wt, job.env, job.alone)


def issue_body(n, wt):
    body = checked(3, "gh", "api", "repos/{owner}/{repo}/issues/%s" % n, "-q", ".body", cwd=wt)
    fd, body_file = tempfile.mkstemp(prefix="veri-preflight-body-")
    with os.fdopen(fd, "w") as f:
        f.write(body)
    return body_file


def pending_in(wt, n):
    return run_dir.issue_file(wt, n, "-preflight-wait")


def save_pending(wt, n, *fields):
    """Record the wait preflight exits 3 on: its <fields>, the conductor it ran under (FC7), and what step 3 settled
    before it (CARRIED), so a second call neither repeats nor loses it (RP8)."""
    with open(pending_in(wt, n), "w") as f:
        json.dump({"conductor": fused.conductor(wt), "fields": list(fields), "carried": CARRIED}, f)


def drop_pending(wt, n):
    pathlib.Path(pending_in(wt, n)).unlink(missing_ok=True)


def load_pending(wt, n):
    """The fields of the wait a first call recorded, CARRIED restored from it; None when there is no usable record. A
    record another conductor wrote is removed: its wait would hand back a dead run's code (FC7)."""
    try:
        with open(pending_in(wt, n)) as f:
            record = json.load(f)
        fields, carried = record["fields"], record["carried"]
        theirs = record.get("conductor")
    except (OSError, ValueError, KeyError, TypeError, AttributeError):
        return None
    if theirs != fused.conductor(wt):
        os.remove(pending_in(wt, n))
        return None
    CARRIED.update(carried)
    return fields


def carried_lines():
    """The `stray=` and `rebased_from=` lines a handed-back worktree carries (RP6, RP7)."""
    return (["stray=" + path for path in CARRIED.get("stray", [])]
            + (["rebased_from=" + CARRIED["rebased_from"]] if CARRIED.get("rebased_from") else [])
            + ["conflict=" + path for path in CARRIED.get("conflict", [])]
            + (["pre_rebase_sha=" + CARRIED["pre_rebase_sha"]] if CARRIED.get("pre_rebase_sha") else []))


def stopped(step, what, code):
    sys.stdout.write("".join(line + "\n" for line in carried_lines()) + "stopped at %d %s\n" % (step, what))
    return code


# What step 3 settles for the rest of the run (RP6, RP7): "run", resume or fresh; and for a handed-back worktree the
# paths resume-clean.sh printed under "stray", and under "rebased_from" the pre-rebase sha when the rebase moved the
# branch. Filled by one run of main().
CARRIED = {}


def leased_push(wt, pre):
    """Publish a resume rebase that moved the branch, once the fast tier is green: push-branch.sh leases on origin's
    tracking ref only when the pre-rebase sha holds it, never a bare force, and only from a clean tree (RP5, RP10)."""
    if checked(3, "git", "status", "--porcelain", cwd=wt).strip():
        raise Stop(3, "tree-check", 1)
    checked(3, script("push-branch.sh"), "--rebased-from=%s" % pre, cwd=wt)
