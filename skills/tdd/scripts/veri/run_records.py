"""A run's local records carried on origin's `refs/veri/runs/<n>`: a commit on no branch holding the issue's lines of
`.tdd/events.jsonl` (and those naming no issue), its `.tdd/issue-<n>-skill-commit`, its `.tdd/issue-<n>-timeout` and
its `.tdd/issue-<n>-branch-base`, so another machine's metrics and resume read them, and `.tdd/metrics.json`, the
`metrics.sh <n> --json` object of those events (left out, with one stderr line, when it cannot be built); nothing else
travels. Never committed on the run's branch: rebase-merge would carry them into main's history."""
import json
import os
import subprocess
import sys
import tempfile
import time

import event_log
import git
import redaction
import run_dir
from paths import SCRIPTS
from redaction import _redact, _redact_text, _redactions

redact_local = redaction.redact_local
IDENTITY = {"GIT_AUTHOR_NAME": "veri", "GIT_AUTHOR_EMAIL": "veri@localhost",
            "GIT_COMMITTER_NAME": "veri", "GIT_COMMITTER_EMAIL": "veri@localhost"}
EVENTS = ".tdd/events.jsonl"
# What a first launch restores: run-conductor.sh the skill and timeout pins, preflight the branch base.
PINS = ("-skill-commit", "-timeout", "-branch-base")
# Seconds metrics.sh may take to fold the carried events before the run record goes without .tdd/metrics.json.
METRICS_TIMEOUT = 120


def ref(issue):
    return "refs/veri/runs/%s" % issue



def _issue_lines(path, issue, redactions):
    try:
        records = event_log.read_events(path, skip_unreadable=True)
    except OSError:
        return b""
    kept = []
    for record in records:
        # A line naming no issue was written without run context and is this run's own, as metrics counts it.
        if isinstance(record, dict) and str(record.get("issue") or issue) == str(issue):
            kept.append(json.dumps(_redact(record, redactions), ensure_ascii=False).encode() + b"\n")
    return b"".join(kept)


def _first_file(roots, issue, suffix):
    for root in roots:
        try:
            with open(run_dir.issue_file(root, issue, suffix), "rb") as f:
                return f.read()
        except OSError:
            continue
    return None


def records(run, issue):
    """{name under .tdd/: bytes} for the run at <run>: its journal lines for <issue>, and the skill pin, the timeout
    pin and the branch base, each read from the run, else from the main tree it sits under; a file the run lacks is
    left out."""
    roots = [run] + [m for m in [run_dir.main_of_worktree(os.path.abspath(run))] if m]
    found = {}
    redactions = _redactions(run)
    lines = _issue_lines(os.path.join(run, EVENTS), issue, redactions)
    if lines:
        found["events.jsonl"] = lines
    for suffix in PINS:
        pin = _first_file(roots, issue, suffix)
        if pin is not None:
            found["issue-%s%s" % (issue, suffix)] = _redact_text(os.fsdecode(pin), redactions).encode()
    return found


def _metrics_json(found, run, issue):
    """The `metrics.sh <issue> --json` object of the events in <found>, as bytes: `metrics.sh` run, as its own process
    since the operator's metrics are no module this one may import, in a directory whose `.tdd/` holds those events and
    the run's ledger. Raises when it does not answer exit 0 with a JSON object."""
    with tempfile.TemporaryDirectory() as elsewhere:
        os.mkdir(os.path.join(elsewhere, ".tdd"))
        event_log.append_bytes(os.path.join(elsewhere, EVENTS), found.get("events.jsonl", b""))
        try:
            with open(run_dir.ledger(run, issue), "rb") as f:
                event_log.append_bytes(run_dir.ledger(elsewhere, issue), f.read())
        except FileNotFoundError:
            pass
        done = subprocess.run([os.path.join(SCRIPTS, "metrics.sh"), str(issue), "--json"], cwd=elsewhere,
                              capture_output=True, timeout=METRICS_TIMEOUT)
    if done.returncode != 0:
        said = " ".join(os.fsdecode(done.stderr or b"").split())
        raise RuntimeError("metrics.sh %s --json exited %d%s" % (issue, done.returncode, ": " + said if said else ""))
    figures = json.loads(done.stdout)
    if not isinstance(figures, dict):
        raise ValueError("metrics.sh %s --json printed no JSON object" % issue)
    return json.dumps(figures).encode()


def _out(*args, cwd, data=None, env=None):
    done = git.git(*args, cwd=cwd, input=data, capture_output=True,
                   env=None if env is None else {**os.environ, **env})
    if done.returncode != 0:
        raise git.GitFailed(args, done.returncode, os.fsdecode(done.stderr))
    return os.fsdecode(done.stdout).strip()


def commit(run, issue):
    """The commit (no parent, on no branch) holding <run>'s records for <issue> under `.tdd/`; GitFailed on a git
    error."""
    entries = []
    found = records(run, issue)
    try:
        found["metrics.json"] = _metrics_json(found, run, issue)
    except Exception as e:
        sys.stderr.write("metrics.json left out of the run record of #%s: %s\n" % (issue, str(e)))
    for name, content in sorted(found.items()):
        blob = _out("hash-object", "-w", "--stdin", cwd=run, data=content)
        entries.append("100644 blob %s\t%s\n" % (blob, name))
    inner = _out("mktree", cwd=run, data="".join(entries).encode())
    outer = _out("mktree", cwd=run, data=("040000 tree %s\t.tdd\n" % inner).encode())
    # The dates are UTC, so the local time zone does not travel with the records.
    stamp = "%d +0000" % int(time.time())
    return _out("commit-tree", outer, "-m", "veri: run records of #%s" % issue, cwd=run,
                env={**IDENTITY, "GIT_AUTHOR_DATE": stamp, "GIT_COMMITTER_DATE": stamp})


def _target(issue):
    return "refs/heads/veri-runs/%s" % issue if os.environ.get("CLAUDE_CODE_REMOTE") == "true" else ref(issue)


def push(run, issue):
    """Replace origin's `refs/veri/runs/<issue>` with the commit of <run>'s records; GitFailed on a git error, a push
    ended at VERI_GIT_NETWORK_TIMEOUT included."""
    target = _target(issue)
    args = ("push", "-q", "--force", "origin", "%s:%s" % (commit(run, issue), target))
    done = git.network(*args, cwd=run)
    if done.returncode != 0:
        raise git.GitFailed(args, done.returncode, done.stderr or "")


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


def delete(issue, cwd):
    """Delete origin's `refs/veri/runs/<issue>` and branch `veri-runs/<issue>` from the clone at <cwd>, ended
    after VERI_GIT_NETWORK_TIMEOUT seconds; None when deleted, absent on origin, or there is no origin;
    else the reason, one line; a refused branch delete is recorded owed on the issue. Never raises."""
    failed = delete_ref(issue, cwd)
    refused = delete_branch(issue, cwd)
    if refused and os.environ.get("CLAUDE_CODE_REMOTE") == "true":
        import github
        github.gh_comment_post(issue, github.published("veri-owed: delete refs/heads/veri-runs/%s" % issue))
        github.gh_issue_add_label(issue, "veri-owed")
    elif refused:
        sys.stderr.write("run_records: refs/heads/veri-runs/%s not deleted on origin: %s\n" % (issue, refused))
    return failed


def delete_ref(issue, cwd):
    """delete, for `refs/veri/runs/<issue>` alone."""
    return _delete_ref(ref(issue), cwd)


def _delete_answer(done):
    if done.returncode == 0 or "remote ref does not exist" in (done.stderr or ""):
        return None
    return " ".join((done.stderr or "exit %d" % done.returncode).split())


def _delete_ref(target, cwd):
    if not git.ok("remote", "get-url", "origin", cwd=cwd):
        return None
    done = git.network("push", "origin", "--delete", target, cwd=cwd)
    return _delete_answer(done)


def delete_branch(issue, cwd, runner=None):
    """delete, for the branch `refs/heads/veri-runs/<issue>`; with a `runner(worktree, *args)`, its one push call."""
    target = "refs/heads/veri-runs/%s" % issue
    if runner is None:
        return _delete_ref(target, cwd)
    done = runner(cwd, "push", "origin", "--delete", target)
    return _delete_answer(done)


def move_closed(issue, cwd):
    """`move`, except a run record origin already holds is kept and only the branch is deleted."""
    held = git.network("ls-remote", "--exit-code", "origin", ref(issue), cwd=cwd)
    if held.returncode == 2:
        return delete_branch(issue, cwd)
    return move(issue, cwd)


def move(issue, cwd):
    """Fetch origin's branch `veri-runs/<issue>` into the clone's `refs/veri/runs/<issue>`, push that to origin's
    `refs/veri/runs/<issue>`, then delete the branch on origin; None when moved or origin no longer has the branch,
    else the failing step's stderr, one line. The branch is deleted only after the push landed."""
    branch = "refs/heads/veri-runs/%s" % issue
    fetched = git.network("fetch", "-q", "origin", "+%s:%s" % (branch, ref(issue)), cwd=cwd)
    if fetched.returncode != 0:
        if "couldn't find remote ref" in (fetched.stderr or ""):
            return None
        return " ".join((fetched.stderr or "fetch exit %d" % fetched.returncode).split())
    pushed = git.network("push", "origin", "+%s:%s" % (ref(issue), ref(issue)), cwd=cwd)
    if pushed.returncode != 0:
        return " ".join((pushed.stderr or "push exit %d" % pushed.returncode).split())
    return delete_branch(issue, cwd)


def _move_unanswered(issue):
    """Whether issue <issue>'s trusted comments hold a `veri-owed: move` line no later `veri-owed-done:` answers."""
    import github
    owed = "veri-owed: move refs/heads/veri-runs/%s %s" % (issue, ref(issue))
    done = owed.replace("veri-owed:", "veri-owed-done:", 1)
    unanswered = False
    for comment in github.issue_comments(issue):
        if not github.trusted_comment(comment):
            continue
        for line in (comment.get("body") or "").splitlines():
            if line.strip() == owed:
                unanswered = True
            elif line.strip() == done:
                unanswered = False
    return unanswered


def after_push():
    """push, for the issue the current branch `tdd/<n>-<slug>` names, from the working directory; nothing on another
    branch. A git failure is one stderr line and never an exit code: the records mirror the run."""
    issue = None
    try:
        issue = run_dir.branch_issue(git.out("rev-parse", "--abbrev-ref", "HEAD"))
        if issue:
            push(".", issue)
            marker = ".tdd/issue-%s-move-owed" % issue
            if os.environ.get("CLAUDE_CODE_REMOTE") == "true" and not _move_unanswered(issue):
                import github
                github.gh_comment_post(
                    issue, github.published("veri-owed: move refs/heads/veri-runs/%s %s" % (issue, ref(issue))))
                github.gh_issue_add_label(issue, "veri-owed")
                open(marker, "w").close()
    except git.GitFailed as failed:
        print("push-branch.sh: %s not pushed: %s"
              % (_target(issue or "<n>"), " ".join((failed.stderr or str(failed)).split())),
              file=sys.stderr)
