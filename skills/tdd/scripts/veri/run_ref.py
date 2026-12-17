"""The ref a run's records travel on, and reading a file from it."""
import os
import sys

import git


def ref(issue):
    return "refs/veri/runs/%s" % issue


def read(issue, name, cwd, fetch=True):
    """The text of `.tdd/<name>` in origin's `refs/veri/runs/<issue>`, fetched into the clone at <cwd> under the same
    ref; None when origin has no such ref or file, or cannot be reached. A fetch ended at VERI_GIT_NETWORK_TIMEOUT is
    no answer too, said in one stderr line. With <fetch> false nothing is fetched: the clone's ref is read as it
    stands, None without one."""
    if not git.ok("remote", "get-url", "origin", cwd=cwd):
        return None
    held = [ref(issue)]
    if fetch:
        held = []
        branch_ref = "refs/veri/runs-branch/%s" % issue
        fetched = git.network("fetch", "-q", "origin", "+%s:%s" % (ref(issue), ref(issue)), cwd=cwd)
        if isinstance(fetched, git.TimedOut):
            sys.stderr.write("%s not read: %s\n" % (ref(issue), " ".join((fetched.stderr or "").split())))
        if not fetched.returncode:
            held.append(ref(issue))
        fetched = git.network("fetch", "-q", "origin", "+refs/heads/veri-runs/%s:%s" % (issue, branch_ref), cwd=cwd)
        if not fetched.returncode:
            held.append(branch_ref)
        if not held:
            return None
    best = held[0]
    if len(held) > 1:
        dates = {}
        for each in held:
            said = git.git("log", "-1", "--format=%ct", each, cwd=cwd, capture_output=True)
            dates[each] = int(os.fsdecode(said.stdout).strip() or 0) if said.returncode == 0 else 0
        best = max(held, key=lambda each: dates[each])
    shown = git.git("show", "%s:.tdd/%s" % (best, name), cwd=cwd, capture_output=True)
    return os.fsdecode(shown.stdout) if shown.returncode == 0 else None
