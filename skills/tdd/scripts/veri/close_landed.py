"""The `### ✅ Landed` comments of `github-queue.sh close-landed <tip-sha>`, which `github_queue` queues and replays.

`close-landed <tip-sha>` queues, then replays, one `### ✅ Landed` comment per issue an offline join landed: it fetches
origin, reads `<tip-sha>..origin/<default>`, the commits the stack landed as, and credits each run, the commit carrying
a `Veri-Joined: <pr-url> <branch>` or `Veri-Joined: issue#<n> <branch>` trailer, only the landed copies of
`<onto>..<join>`, `<onto>` being its `Veri-Joined-Onto: <sha>` trailer, so a subject needs no `(#<n>)` suffix and an
online join, a repair or a held pull request is credited to no run. A run whose join has not landed gets no comment,
and a join without one full-sha `Veri-Joined-Onto` exits 2. Only a run whose pull request reads as merged gets its
comment, and an `issue#<n>` run, which has no pull request to read, gets its comment; the comment's key is derived from
the issue and the landed commits, not the tip, so a second run over the same landed commits posts nothing, whatever
tip it is given, and a later landing of more of an issue's commits posts it a second comment."""
import hashlib
import json
import re
import subprocess
import sys

import entry
import git
import github
import run_dir

JOINED = re.compile(r"https://[^/\s]+/([^/\s]+/[^/\s]+)/pull/(\d+) (\S+)")
ISSUE_JOINED = re.compile(r"issue#(\d+) (\S+)")
AUTHORED = "%an%x1f%ae%x1f%at%x1f%B"


def _authored(*revs):
    """[(author, email, author time, message, sha, short sha, subject)] of the commits <revs> name, oldest first: the
    first four are what a rebase or a cherry-pick keeps, so they find a commit's landed copy."""
    log = git.out("log", "--reverse", "--format=%x1e" + AUTHORED + "%x1f%H%x1f%h%x1f%s", *revs, "--")
    return [tuple(record.rstrip("\n").split("\x1f")) for record in log.split("\x1e")[1:]]


def _trailer(key):
    return "%%(trailers:key=%s,valueonly,unfold,separator=%%x1d)" % key


def _joined_by(values, short, subject, trailers):
    """(issue, pull request url, api path) of a commit's Veri-Joined <values>, the last two None for an `issue#<n>`
    join; ValueError naming the commit when they are not one run's."""
    found = JOINED.fullmatch(values[0].strip())
    offline = ISSUE_JOINED.fullmatch(values[0].strip())
    issue = (found and run_dir.branch_issue(found[3])) or (
        offline and run_dir.branch_issue(offline[2]) == offline[1] and offline[1])
    if len(values) > 1 or not issue:
        raise ValueError("%s %s: Veri-Joined %r is not one `<pr-url> tdd/<n>-<slug>`" % (short, subject, trailers))
    if not found:
        return issue, None, None
    return issue, found[0].split(" ")[0], "repos/%s/pulls/%s" % (found[1], found[2])


def joined_runs(tip, default):
    """The offline joins `<tip>..origin/<default>` landed, oldest first: (issue, pull request url, api path,
    [(sha, short sha, subject)]) each. A run is a commit of <tip>'s history outside origin's carrying a Veri-Joined
    trailer, and its commits are only those its own join added: the landed copies of `<onto>..<that commit>`, <onto>
    being its Veri-Joined-Onto trailer, the stack's tip the join was made onto. So a run joined online before the
    outage, a repair committed between two joins and a held pull request merged first are no run's. A run whose
    Veri-Joined commit did not land is left out. ValueError naming the commit when its Veri-Joined or Veri-Joined-Onto
    trailer cannot be read as one run's."""
    landed = {record[:4]: record[4:] for record in _authored("%s..refs/remotes/origin/%s" % (tip, default))}
    log = git.out("log", "--reverse", "--format=%x1e%H%x1f%h%x1f%s%x1f" + _trailer("Veri-Joined") + "%x1f"
                  + _trailer("Veri-Joined-Onto"), tip, "^refs/remotes/origin/%s" % default, "--")
    runs = []
    for record in log.split("\x1e")[1:]:
        sha, short, subject, trailers, ontos = record.rstrip("\n").split("\x1f")
        values = [value for value in trailers.split("\x1d") if value]
        if not values:
            continue
        joined = _joined_by(values, short, subject, trailers)
        bases = [value.strip() for value in ontos.split("\x1d") if value.strip()]
        if len(bases) != 1 or not re.fullmatch(r"[0-9a-f]{40}", bases[0]):
            raise ValueError("%s %s: Veri-Joined-Onto %r is not the one commit sha the join was made onto"
                             % (short, subject, ontos))
        try:
            own = _authored("%s..%s" % (bases[0], sha))
        except git.GitFailed as error:
            raise ValueError("%s %s: cannot read %s..%s from its Veri-Joined-Onto trailer (%s)"
                             % (short, subject, bases[0][:12], short, (error.stderr or "").strip())) from error
        if own and own[-1][:4] in landed:
            commits = [landed[record[:4]] for record in own if record[:4] in landed]
            runs.append((*joined, commits))
    return runs


def merged(path):
    """Whether the pull request at api <path> reads as merged; None when the read gets no answer."""
    try:
        done = github.gh_api(path, stderr=subprocess.PIPE)
        return json.loads(done.stdout).get("merged") is True if done.returncode == 0 else None
    except (github.NoAnswer, ValueError, AttributeError):
        return None


def _merged_commits(runs):
    """({issue: commits} of the runs that may get a Landed comment, whether a pull request read got no answer)."""
    landed, failed = {}, False
    for issue, url, path, commits in runs:
        answer = merged(path) if path else True
        if answer is None:
            failed = True
            print("github-queue.sh: no answer reading #%s's pull request %s; no Landed comment for it"
                  % (issue, url), file=sys.stderr)
        elif not answer:
            print("github-queue.sh: #%s's pull request %s is not merged; no Landed comment for it" % (issue, url),
                  file=sys.stderr)
        else:
            landed.setdefault(issue, []).extend(commits)
    return landed, failed


def close_landed(top, tip, queue_and_replay):
    """Hand <queue_and_replay> one `### ✅ Landed` comment per issue whose offline join landed between stack tip <tip>
    and origin's default branch, listing its commits there, as (issue, body, key); exit 2 when origin, the range or a
    pull request gets no answer or a Veri-Joined trailer is garbled, else the replay's code (3: nothing queued)."""
    fetched = git.network("fetch", "origin", cwd=top)
    if fetched.returncode != 0:
        return entry.refuse("github-queue.sh: git fetch origin failed; no Landed comment queued",
                            fetched.stderr.strip())
    default = git.default_branch(top)
    if not default:
        return entry.refuse("github-queue.sh: cannot tell origin's default branch; no Landed comment queued")
    try:
        runs = joined_runs(tip, default)
    except git.GitFailed as error:
        return entry.refuse("github-queue.sh: cannot read %s..origin/%s; no Landed comment queued" % (tip, default),
                            (error.stderr or "").strip())
    except ValueError as error:
        return entry.refuse("github-queue.sh: %s; no Landed comment queued" % error)
    if not runs:
        print("github-queue.sh: no Veri-Joined commit in %s..origin/%s" % (tip, default), file=sys.stderr)
        return 3
    landed, failed = _merged_commits(runs)
    comments = []
    for issue, commits in landed.items():
        shas = " ".join(sha for sha, _, _ in commits)
        k = hashlib.sha256(("%s %s" % (issue, shas)).encode()).hexdigest()[:16]
        body = "### ✅ Landed\n\n%s" % "\n".join("- %s %s" % (short, subject) for _, short, subject in commits)
        comments.append((issue, body, k))
    code = queue_and_replay(top, comments)
    return 2 if failed else code
