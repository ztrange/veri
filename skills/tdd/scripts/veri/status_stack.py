"""The stack and Waiting readers behind `status.sh --report`."""
import calendar
import json
import os
import subprocess
import sys
import time

import decision_log
import github
import paths
import run_dir
import stack_branch
import stack_green
from event import journals, run_name
from status_snapshot import printed_field, status_last_time

ISO_UTC = "%Y-%m-%dT%H:%M:%SZ"


def main_subjects(ref="main"):
    return subject_log(ref).stdout.splitlines()


def subject_log(ref):
    """`git log <ref>` in the main tree, each commit's subject then its `Veri-Joined` trailers, as the
    CompletedProcess."""
    return subprocess.run(["git", "-C", run_dir.main_tree(missing=""), "log", ref,
                           "--format=%s%n%(trailers:key=Veri-Joined)"],
                          capture_output=True, text=True)


SLICE_WINDOW = 24 * 3600  # the landed count's window: slices merged in the last 24 hours


def stack_script(root, name):
    """(exit code, stdout) of the sibling script <name> run in <root>, bounded by VERI_GIT_NETWORK_TIMEOUT (exit 2
    when it is killed there); its stderr is passed on when it exits 2, so a figure it leaves unread says why."""
    ran = github.bounded_group([os.path.join(paths.SCRIPTS, name)], limit_name="VERI_GIT_NETWORK_TIMEOUT", cwd=root,
                               stdin=subprocess.DEVNULL, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)
    code = 2 if isinstance(ran, github.TimedOut) else ran.returncode
    if code == 2:
        sys.stderr.write(ran.stderr or "status.sh: %s gave no answer\n" % name)
    return code, ran.stdout or ""


def tracking_pull(stack, default):
    """The url of the one open pull request from <stack> to <default>, None when none is open; github.NoAnswer when
    GitHub gave none or two or more are open. Read only: unlike stack-pr.sh, it never opens one."""
    pulls = github.stack_pulls(stack, default)
    if len(pulls) > 1:
        raise github.NoAnswer("", "%d open pull requests track %s" % (len(pulls), stack))
    return pulls[0].html_url if pulls else None


def landed_slices(stack, default, since):
    """The issue numbers (strings) named by `Closes #<n>` in the slice pull requests (head `<stack>-slice-*`, in this
    repository) merged into <default> at or after epoch <since>: the closed pull requests onto <default>, newest
    updated first, read 100 to a page until a page ends updated before <since> (a merge updates its pull request, so
    none after it merged later), at most github.PULL_PAGES pages. github.NoAnswer for a failed read, an answer not a
    list of pull requests, or pages past the bound."""
    found = set()
    for page in range(1, github.PULL_PAGES + 1):
        run = github.gh_api("repos/{owner}/{repo}/pulls?state=closed&base=%s&sort=updated&direction=desc"
                            "&per_page=100&page=%d" % (default, page), stderr=subprocess.PIPE)
        if run.returncode:
            raise github.NoAnswer("", "reading the slices merged into %s: %s" % (
                default, " ".join((run.stderr or "").split())[:200] or "exit %d" % run.returncode))
        try:
            items = json.loads(run.stdout or "")
        except ValueError:
            items = None
        if not isinstance(items, list) or not all(isinstance(raw, dict) for raw in items):
            raise github.NoAnswer("", "the slices merged into %s: the answer is not a list of pull requests" % default)
        found.update(n for raw in items if landed_slice(raw, stack, default, since)
                     for n in github.closed_issues(raw.get("body") or ""))
        if len(items) < 100 or (items and epoch_of(items[-1].get("updated_at"), since) < since):
            return found
    raise github.NoAnswer("", "the slices merged into %s ran past %d pages of 100" % (default, github.PULL_PAGES))


FIGURES = ("branch", "joined", "tested", "landed", "tracking_pr", "frozen")


def stack_figures(root, span):
    """The stack's figures for <span> (stack_span's answer, None when the stack could not be read), keyed by FIGURES:
    None for a figure that could not be read; tracking_pr the open tracking pull request's url, False when none is
    open; frozen {sha, run_url} when stack-red.sh exits 0, False when it exits 3."""
    if span is None:
        return dict.fromkeys(FIGURES)
    stack, default, commits = span
    issues = [stack_green.named(subject) for _, subject in commits]
    code, said = stack_script(root, "stack-green.sh")
    shas = [sha for sha, _ in commits]
    cut = said.split()[0] if code == 0 and said.split() else None
    figures = {"branch": stack, "joined": len(set().union(*issues)),
               "tested": 0 if code == 3 else len(set().union(*issues[:shas.index(cut) + 1])) if cut in shas else None}
    try:
        figures["landed"] = len(landed_slices(stack, default, time.time() - SLICE_WINDOW))
    except (github.NoAnswer, ValueError) as no:
        figures["landed"] = unread_figure("landed", no)
    try:
        figures["tracking_pr"] = tracking_pull(stack, default) or False
    except github.NoAnswer as no:
        figures["tracking_pr"] = unread_figure("tracking", no)
    code, said = stack_script(root, "stack-red.sh")
    red = said.split()
    figures["frozen"] = ({"sha": red[0], "run_url": red[1]} if code == 0 and len(red) > 1
                         else False if code == 3 else None)
    return figures


def landed_slice(raw, stack, default, since):
    """Whether pull request record <raw> is a slice of <stack> (head `<stack>-slice-*` in the base repository) merged
    into <default> at or after epoch <since>."""
    head, base = raw.get("head") or {}, raw.get("base") or {}
    if not (isinstance(head, dict) and isinstance(base, dict)):
        return False
    return (base.get("ref") == default and str(head.get("ref") or "").startswith(stack + "-slice-")
            and ((head.get("repo") or {}).get("full_name") or None) == ((base.get("repo") or {}).get("full_name") or 0)
            and epoch_of(raw.get("merged_at"), since - 1) >= since)


def epoch_of(stamp, otherwise):
    """The epoch of GitHub's UTC time <stamp>, <otherwise> when it is not a string."""
    return calendar.timegm(time.strptime(stamp, ISO_UTC)) if isinstance(stamp, str) else otherwise


def stack_lines(figures):
    """The Stack section's lines for <figures> (stack_figures' answer): a figure that could not be read prints `?`,
    never 0."""
    lines = ["%s: joined %s, tested %s, landed %s in 24h" % tuple(shown(figures[key]) for key in FIGURES[:4])]
    if figures["tracking_pr"] is not False:
        lines.append("tracking: " + shown(figures["tracking_pr"]))
    if figures["frozen"] is not False:
        lines.append("frozen: " + ("?" if figures["frozen"] is None else "%(sha)s %(run_url)s" % figures["frozen"]))
    return lines


def shown(figure):
    """A stack figure as the report prints it: `?` for one that could not be read (None)."""
    return "?" if figure is None else str(figure)


def unread_figure(what, no):
    """None, the stack figure <what> that could not be read, said on stderr with GitHub's reason (<no>)."""
    detail = no.detail or no.answer if isinstance(no, github.NoAnswer) else str(no)
    print("status.sh: the stack's %s figure could not be read: %s" % (what, " ".join(str(detail).split())[:200]),
          file=sys.stderr)
    return None


def stack_absent(stack):
    """Whether origin holds no branch <stack> as the main tree last fetched it: `git rev-parse --verify` of its
    remote-tracking ref says it is absent (exit 1), not that it could not be read."""
    return subprocess.run(["git", "-C", run_dir.main_tree(missing=""), "rev-parse", "--verify", "--quiet",
                           "refs/remotes/origin/" + stack], capture_output=True, text=True).returncode == 1


def stack_span(root):
    """stack_branch.ahead(<root>): (stack, default, commits of origin/<default>..origin/<stack>), None when <root> is
    no main tree or its CLAUDE.md names no stack; stack_branch.Refused when the stack cannot be read."""
    return stack_branch.ahead(root) if root else None


def carries(subjects, numbers):
    """Whether any of <subjects> ends `(<n>)`, or is a `Veri-Joined: issue<n> <branch>` trailer, for any <n> of
    <numbers>."""
    return any(t.endswith("(%s)" % n) or t.split()[:2] == ["Veri-Joined:", "issue" + n]
               for t in subjects for n in numbers)


def waiting_lines(stack=None, unread=None):
    """Waiting: the bails since status-last, each run whose done pull request has no `(#n)` subject on local main
    (with <stack> named, as joined on origin/<stack>, else on the local <stack>, else not joined), and the decisions
    since. Where the
    stack's subjects could not be read (<unread> says why, or its git log fails), such a run is listed as merge state
    unknown, never as ready to merge and never left out."""
    since = status_last_time() or 0
    lines = []
    refs, unread = done_run_refs(stack, unread)
    for path, events in journals():
        for e in events:
            if e.get("event") == "bail" and e["ts"] > since:
                lines.append("%s %s" % (run_name(path), e["cause"]))
        line = done_run_line(run_name(path), events, refs, unread)
        if line:
            lines.append(line)
    for record in decision_log.read(run_dir.main_tree(missing="")):
        if decision_log.epoch(record) >= since:
            shown = {key: printed_field(record[key]) for key in ("question", "decision", "rule")}
            lines.append(("owner decided" if record["by"] == "owner" else "decided")
                         + ": %(question)s → %(decision)s (rule: %(rule)s)" % shown)
    return "\n".join(lines) or "none"


def done_run_refs(stack, unread):
    """The <refs> done_run_line reads, and <unread> with origin/<stack>'s failed git log named when it was None."""
    subjects = main_subjects()
    origin = []
    if stack and unread is None:
        log = subject_log("origin/" + stack)
        if log.returncode and not stack_absent(stack):
            unread = "git log origin/%s failed (exit %d)" % (stack, log.returncode)
        origin = log.stdout.splitlines()
    local = subject_log(stack).stdout.splitlines() if stack else []
    return {"stack": stack, "main": subjects, "origin": origin, "local": local}, unread


def done_run_line(name, events, refs, unread):
    """Waiting's line for run <name>'s done pull request in its journal <events>, None when it has none or its `(#n)`
    subject is on local main: <refs> holds the stack's name and the subjects of `main`, `origin` (origin/<stack>) and
    `local` (<stack>)."""
    pr = None
    for e in events:
        if e.get("event") == "done" and "pr" in e:
            pr = e["pr"]
        elif e.get("event") == "merged":
            pr = None
    numbers = {name, "#" + str(pr).rsplit("/", 1)[-1]}
    if pr is None or carries(refs["main"], numbers):
        return None
    stack = refs["stack"]
    return ("%s PR %s merge state unknown: %s" % (name, pr, unread) if unread
            else "%s %s joined on %s (origin)" % (name, pr, stack)
            if carries(refs["origin"], numbers)
            else "%s %s joined on %s (local)" % (name, pr, stack)
            if carries(refs["local"], numbers)
            else "%s %s done, not joined" % (name, pr) if stack
            else "%s PR %s ready to merge" % (name, pr))
