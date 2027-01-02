"""pointer-comment.sh's logic: the one `### 📍 Run state` comment on an issue, posted when it has none and edited in
place otherwise, saying where the issue's run is."""
if __name__ == "__main__": __import__("runpy").run_path(__import__("sys").path[0] + "/pycache_prefix.py")
import datetime
import json
import os
import sys

import author_trust
import entry
import event_log
import git
import github
import ledger
import run_dir
import tunables

HEADING = "### 📍 Run state"
USAGE = "usage: pointer-comment.sh <issue-number>"
LAST_PUSH = "Last push: "
SESSION = "session: "
NONE = "none"
UNNAMED = "unnamed machine"  # shown for an unset or empty VERI_MACHINE_NAME; not a default of the knob


def branch():
    try:
        return git.out("rev-parse", "--abbrev-ref", "HEAD") or NONE
    except git.GitFailed:
        return NONE


def pr_url(name):
    if name == NONE:
        return NONE
    pulls = github.rest_items(github.head_pulls_path(name, "state=all&per_page=100&"))
    return next((p.get("html_url") or p.get("url") for p in pulls if (p.get("head") or {}).get("ref") == name), NONE)


def step(issue):
    try:
        with open(run_dir.ledger(".", issue), encoding="utf-8") as f:
            steps = ledger.ledger_steps(f.read())
    except FileNotFoundError:
        return NONE
    # A step ticked green whose refactor is still pending is not finished: it is the one the run is on.
    current = next((s.number for s in steps if s.state == "open" or s.pending == "1"), str(len(steps)))
    return "%s/%d" % (current, len(steps))


def phase(issue):
    named = [e["phase"] for e in event_log.events(".", skip_unreadable=True)
             if str(e.get("issue", "")) == issue and e.get("phase")]
    return named[-1] if named else NONE


def now():
    """The current local time, ISO-8601 to the second with its UTC offset."""
    return datetime.datetime.now().astimezone().isoformat(timespec="seconds")


def last_push(previous):
    return next((line.removeprefix(LAST_PUSH) for line in previous.splitlines() if line.startswith(LAST_PUSH)), NONE)


def machine():
    """VERI_MACHINE_NAME, or `unnamed machine` when that is unset or empty: the host name is never published."""
    named = tunables.get("VERI_MACHINE_NAME")
    return named if named else UNNAMED


def remote_session_id(env):
    return env.get("CLAUDE_CODE_REMOTE_SESSION_ID")


def session_id():
    return (remote_session_id(os.environ)
            or tunables.read("VERI_DEV_SESSION")
            or os.environ.get("CLAUDE_CODE_SESSION_ID"))


def held_comments(issue):
    login = author_trust.login_once_per_run()
    return [c for c in github.issue_comments(issue)
            if (c.get("body") or "").startswith(HEADING) and (c.get("user") or {}).get("login") == login]


def say_no_answer(issue, failed):
    said = " ".join(failed.detail.split())
    sys.stderr.write("pointer-comment: no answer from gh writing #%s's pointer comment%s\n"
                     % (issue, ": " + said if said else ""))


def name_session(issue):
    """Have the held comment's `session:` line name this session; nothing when the environment names none."""
    session = session_id()
    if not session:
        return
    try:
        for comment in held_comments(issue)[:1]:
            body = "\n".join(SESSION + session if line.startswith(SESSION) else line
                             for line in comment["body"].split("\n"))
            github.gh_comment_edit(comment["id"], github.published(body))
    except github.NoAnswer as failed:
        say_no_answer(issue, failed)


def render(issue, pushed_at):
    name = branch()
    session = session_id()
    return "\n".join([
        HEADING,
        "",
        "Branch: %s" % name,
        "PR: %s" % pr_url(name),
        "Step: %s" % step(issue),
        "Phase: %s" % phase(issue),
        LAST_PUSH + pushed_at,
        "Machine: %s" % machine(),
        *([SESSION + session] if session else []),
        "Resume: $S/run-conductor.sh %s" % issue,
    ]) + "\n"


def edit_remembered(issue, pushed_at, remembered):
    """True when the comment whose id <remembered> holds was edited; False when that edit was answered 404."""
    with open(remembered) as f:
        held_id = f.read()
    try:
        github.gh_comment_edit(held_id, github.published(render(issue, pushed_at)))
    except github.NoAnswer as refused:
        if "HTTP 404" not in refused.detail:
            raise
        return False
    return True


def remember(remembered, comment_id):
    if os.path.isdir(os.path.dirname(remembered)):
        with open(remembered, "w") as f:
            f.write(str(comment_id))


def write(issue, pushed_at=None):
    """Post or edit issue <issue>'s pointer comment; <pushed_at> is the push just made, else the comment keeps its own.
    0 written; 2 when gh gave no answer, said in one stderr line naming the issue."""
    remembered = run_dir.issue_file(".", issue, "-pointer-comment")
    try:
        if pushed_at and os.path.exists(remembered) and edit_remembered(issue, pushed_at, remembered):
            return 0
        held = held_comments(issue)
        body = render(issue, pushed_at or last_push(held[0]["body"] if held else ""))
        if held:
            written_id = held[0]["id"]
            github.gh_comment_edit(written_id, github.published(body))
        else:
            answer = github.gh_comment_post(issue, github.published(body))
            try:
                written_id = json.loads(answer).get("id")
            except ValueError:
                return 0
        remember(remembered, written_id)
    except github.NoAnswer as failed:
        say_no_answer(issue, failed)
        return 2
    return 0


def mirror(issue, pushed_at=None):
    """write, for a caller whose own exit code the pointer comment never changes: any exception it raises (a malformed
    gh answer, a ledger it cannot parse) is one stderr line naming the issue; SystemExit and KeyboardInterrupt, not
    Exceptions, still propagate."""
    try:
        write(issue, pushed_at)
    except Exception as error:
        sys.stderr.write("pointer-comment: #%s's pointer comment not written: %s: %s\n"
                         % (issue, type(error).__name__, " ".join(str(error).split())))


def after_push():
    """The pointer comment of the issue the current branch names, stamped with this push; nothing on another branch."""
    issue = run_dir.branch_issue(branch())
    if issue:
        mirror(issue, pushed_at=now())


def main(argv):
    if len(argv) != 1 or not argv[0].isdecimal():
        return entry.refuse(usage=USAGE)
    return write(argv[0])


if __name__ == "__main__":
    entry.run(main, sys.argv[1:])
