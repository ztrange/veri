"""What a run mirrors off the machine: origin's run record and the issue's state labels."""
import os
import sys

import tunables

DOT_GIT = ".git"


def branch_name(top):
    """The branch checked out at <top>, read from its HEAD file; a linked worktree's `.git` is a file
    naming its gitdir. "" when unreadable."""
    dot_git = os.path.join(top, DOT_GIT)
    try:
        if os.path.isfile(dot_git):
            with open(dot_git) as handle:
                dot_git = os.path.join(top, handle.read().strip().removeprefix("gitdir:").strip())
        with open(os.path.join(dot_git, "HEAD")) as handle:
            return handle.read().strip().removeprefix("ref: refs/heads/")
    except OSError:
        return ""


def run_record_interval():
    """VERI_RUN_RECORDS_INTERVAL's digits; "60", said on stderr, when it holds anything else."""
    interval = tunables.get("VERI_RUN_RECORDS_INTERVAL")
    if not interval.isdigit():
        print("event: VERI_RUN_RECORDS_INTERVAL=%s is not a whole number of at least 0; using 60" % interval,
              file=sys.stderr)
        return "60"
    return interval


def replace_run_record(top, issue, ts, event=b""):
    """Replace origin's run record on a `tdd/<issue>-<slug>` branch, recording the time in the worktree."""
    recorded = os.path.join(top, ".tdd", "issue-%s-run-record-replaced" % issue)
    if not branch_name(top).startswith("tdd/%s-" % issue):
        return
    interval = run_record_interval()
    if interval == "0":
        return
    import git
    import github_outage
    import run_dir
    if github_outage.git_operations_down(run_dir.main_tree_from_files(top)):
        return
    try:
        if event in (b"bail", b"done"):
            raise ValueError
        with open(recorded) as handle:
            if ts - int(handle.read().strip()) < int(interval):
                return
    except (OSError, ValueError):
        pass
    import run_records
    try:
        run_records.push(top, issue)
    except git.GitFailed:
        print("event: replacing refs/veri/runs/%s failed" % issue, file=sys.stderr)
    with open(recorded, "w") as handle:
        handle.write("%d\n" % ts)


def state_labels(event, issue):
    """Mirror a bail, a stop, a resume or a launch (start) onto issue <issue>'s labels; no issue, no call;
    a refusal is named, never fatal."""
    if not issue:
        return
    import github  # pulls run_records (about 20 ms), and only a labelled run state needs it
    try:
        if event == b"bail":
            add_state_label(issue, "bailed")
            github.gh_issue_remove_label(issue, "pr-ready")
        elif event == b"stop":
            add_state_label(issue, "stopped")
        elif event == b"resume":
            github.gh_issue_remove_label(issue, "bailed")
            github.gh_issue_remove_label(issue, "stopped")
            opt_in = tunables.get("VERI_LABEL")
            github.gh_issue_add_label(issue, tunables.taken_label(opt_in))
            github.gh_issue_remove_label(issue, opt_in)
        elif event == b"start":
            github.gh_issue_remove_label(issue, "bailed")
            github.gh_issue_remove_label(issue, "stopped")
            github.gh_issue_remove_label(issue, "pr-ready")
    except github.NoAnswer:
        sys.stderr.write("event: no answer from gh labelling #%s's run state\n" % issue)


def add_state_label(issue, label):
    """Label <issue> <label> only when the repository has that label: REST's add-labels call would create a missing
    one, and veri creates no state label (ready-check.sh reports it).
    A missing label is one stderr line, never fatal."""
    import github
    if not github.gh_label_exists(label):
        sys.stderr.write("event: the repository has no `%s` label, so #%s is not labelled %s "
                         "(ready-check.sh reports it)\n" % (label, issue, label))
        return
    github.gh_issue_add_label(issue, label)
