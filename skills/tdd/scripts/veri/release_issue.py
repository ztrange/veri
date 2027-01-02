"""release-issue.sh's work, run in-process."""
if __name__ == "__main__": __import__("runpy").run_path(__import__("sys").path[0] + "/pycache_prefix.py")
import os
import re
import sys

import author_trust
import event
import github
import pointer_comment
import run_dir
import run_records
import tunables

USAGE = "usage: release-issue.sh [--session <id>] <issue-number>\n"
MARKERS = ("parked", "bailed")


def _comments(number):
    """The issue's comments as a list; None when gh gives no answer or an answer that is not a list."""
    try:
        comments = github.issue_comments(number)
    except (github.NoAnswer, ValueError):
        return None
    return comments if isinstance(comments, list) else None


def _preflight_refused(number, labels, opt_in):
    """Whether the issue is preflight-refused: claimed, not opted in, and bearing veri's own refusal comment, one
    author_trust.trusted_comment trusts (a running issue carries the same labels, so a stranger's comment cannot count)
    and the heading starts. None when the comments cannot be read (no answer, or an answer that is not a list)."""
    if opt_in in labels or not any(name.startswith("taken:") for name in labels):
        return False
    comments = _comments(number)
    if comments is None:
        return None
    return any(author_trust.trusted_comment(c) and (c.get("body") or "").startswith("### ⛔ Preflight refused")
               for c in comments)


def accept_unwired(run, number):
    """The files an `unwired` bail recorded as pending become accepted: appended to the run's accepted record, which
    `unwired.sh --accepted` reads, and the pending record removed. Only a successful release calls it."""
    pending = run_dir.issue_file(run, number, "-unwired-pending")
    if not os.path.isfile(pending):
        return
    with open(pending, errors="surrogateescape") as listed:
        files = listed.read()
    with open(run_dir.issue_file(run, number, "-unwired-accepted"), "a", errors="surrogateescape") as accepted:
        accepted.write(files)
    os.unlink(pending)


def main(argv):
    session = None
    if len(argv) == 3 and argv[0] == "--session":
        session, argv = argv[1], argv[2:]
    if len(argv) != 1 or not re.fullmatch(r"[1-9][0-9]*", argv[0]):
        sys.stderr.write(USAGE)
        return 2
    return released(argv[0], session)


def _one_prefix(line):
    return line.replace(pointer_comment.SESSION + "session_", pointer_comment.SESSION + "cse_")


def _pointer_names(number, session):
    """Whether a trusted `### 📍 Run state` comment on the issue has a `session: <session>` line."""
    comments = _comments(number)
    if comments is None:
        return False
    return any(author_trust.trusted_comment(c) and (c.get("body") or "").startswith("### 📍 Run state")
               and _one_prefix(pointer_comment.SESSION + session)
               in map(_one_prefix, (c.get("body") or "").splitlines())
               for c in comments)


def released(number, session=None):
    """release(<number>) run as stage `release` carrying the issue: the exit code release-issue.sh <number> gives."""
    return event.stage("release", lambda: release(number, session),
                       event.RunPlace("", event.context(tunables.with_values(VERI_ISSUE=number)), True))


def _owe_delete(number):
    github.gh_comment_post(number, github.published("veri-owed: delete %s" % run_records.ref(number)))
    github.gh_label_ensure("veri-owed")
    github.gh_issue_add_label(number, "veri-owed")


def _write_labels(number, opt_in, claim_writes):
    """Whether every label write of the release got an answer, `claim_writes` made in the order given; the first that
    gets none is reported and ends them."""
    # The marker comes off last: a write that gets no answer leaves the issue parked or bailed, so a
    # re-run finds it again, and every earlier write is safe to repeat.
    writes = [lambda: github.gh_label_ensure(opt_in), *claim_writes]
    writes += [lambda marker=marker: github.gh_issue_remove_label(number, marker) for marker in MARKERS]
    for write in writes:
        try:
            write()
        except github.NoAnswer:
            sys.stderr.write("release-issue.sh: no answer from gh releasing #%s; re-run it\n" % number)
            return False
    return True


def _delete_records(number):
    # A released run's carried pin must not be honoured on another machine: its records go with the claim.
    failed = run_records.delete(number, event.toplevel() or ".")
    if failed and os.environ.get("CLAUDE_CODE_REMOTE") == "true":
        _owe_delete(number)
        sys.stderr.write("release-issue.sh: %s owed, recorded on #%s: %s\n" % (run_records.ref(number), number, failed))
    elif failed:
        sys.stderr.write("release-issue.sh: %s not deleted on origin: %s\n" % (run_records.ref(number), failed))


def release(number, session=None):
    opt_in = tunables.get("VERI_LABEL")
    taken = tunables.taken_label(opt_in)
    try:
        labels = github.gh_issue_view(number, "labels").split("\n")
    except github.NoAnswer:
        sys.stderr.write("release-issue.sh: no answer from gh reading the labels of #%s\n" % number)
        return 2
    marked = any(marker in labels for marker in MARKERS)
    refused = False if marked else _preflight_refused(number, labels, opt_in)
    if session and not marked and not refused and opt_in not in labels and taken in labels:
        refused = _pointer_names(number, session)
        if not refused:
            return 1
    if refused is None:
        sys.stderr.write("release-issue.sh: no answer from gh reading the comments of #%s\n" % number)
        return 2
    if not marked and not refused:
        sys.stderr.write(
            "release-issue.sh: #%s is neither parked, bailed nor preflight-refused; nothing to release\n" % number)
        return 3
    foreign = [name for name in labels if name.startswith("taken:") and name != taken]
    if foreign:
        sys.stderr.write("release-issue.sh: #%s carries %s, another lane's claim; not released\n"
                         % (number, ", ".join(foreign)))
        return 2
    def add_opt_in():
        return github.gh_issue_add_label(number, opt_in)
    def remove_claim():
        return github.gh_issue_remove_label(number, taken)
    claim_writes = [add_opt_in, remove_claim] if marked else [remove_claim, add_opt_in]
    if not _write_labels(number, opt_in, claim_writes):
        return 2
    open(run_dir.issue_file(event.toplevel(), number, "-released"), "w").close()
    accept_unwired(run_dir.worktree(run_dir.main_tree_from_files(), number), number)
    _delete_records(number)
    return 0


if __name__ == "__main__":
    import entry
    entry.run(main, sys.argv[1:])
