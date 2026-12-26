"""The issue's comment thread and journal as the conductor reads them after a run: whether the run closed, whether a
trusted Done or Parked comment was posted since the last resume, and when."""
import calendar
import json
import time

import author_trust
import event
import event_log
import github
import run_dir
import run_end


def closed(issue):
    try:
        return bool(run_end.run_end(run_worktree(issue))[2])
    except (OSError, ValueError):
        return False


def verdict_posted(issue):
    """Whether a trusted (author_trust.trusted_comment) `### ✅ Done` or `### ⏸ Parked` comment was posted since
    the last resume; None when GitHub gave no answer. An untrusted one counts as absent: a stranger's comment cannot
    silence the bail."""
    since = last_resume(issue)
    number = 1
    while True:
        try:
            thread = json.loads(github.gh_json_page(
                "", "repos/{owner}/{repo}/issues/%s/comments?per_page=100&page=%d" % (issue, number)))
        except (github.NoAnswer, ValueError):
            return None
        bodies = thread.get("comments", []) if isinstance(thread, dict) else thread
        if not isinstance(bodies, list):
            return None
        if any(author_trust.trusted_comment(c)
               and str(c.get("body", "")).startswith(("### ✅ Done", github.PARKED_HEADING))
               and posted_at(c) >= since for c in bodies):
            return True
        if len(bodies) < 100:
            return False
        number += 1


def last_resume(issue):
    try:
        events = event_log.events(run_worktree(issue), "resume", skip_unreadable=True)
    except OSError:
        return 0
    return max([e.get("ts", 0) for e in events if e.get("event") == "resume" and isinstance(e.get("ts"), int)] or [0])


def posted_at(comment):
    try:
        return calendar.timegm(time.strptime(comment["created_at"], "%Y-%m-%dT%H:%M:%SZ"))
    except (KeyError, TypeError, ValueError):
        return float("inf")


def run_worktree(issue):
    return run_dir.worktree(event.toplevel(), issue)
