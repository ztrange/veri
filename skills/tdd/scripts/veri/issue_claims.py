"""Who holds an issue, asked of origin and GitHub, and the refusal of a run whose issue another holds."""
import re
import subprocess
import sys

import entry
import github
import github_pulls
import tunables
from git import git
from github import NoAnswer
from worktree_git import HEADS, PREFIX, issue_of


def remote_issue_branches(issue):
    answer = git("ls-remote", "--heads", "origin", HEADS + "%s-*" % issue,
                 stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, text=True)
    if answer.returncode != 0:
        return None
    return [name for line in answer.stdout.split("\n") if (name := line.partition("\t" + HEADS)[2])]


def remote_issue_branch(issue):
    names = remote_issue_branches(issue)
    return None if names is None else next(iter(names), "")


def github_origin(url):
    """Whether GitHub can be asked about origin's pull requests:
    a fixture directory is set, or <url> is a remote URL."""
    return bool(tunables.read("VERI_GH_JSON") or re.match(r"^(\w+://(?!/)|[^/@]+@[^/]+:)", url.strip()))


def claiming_pr(issue, url):
    if not github_origin(url):
        return ""
    try:
        prs = github_pulls.open_pulls(github.PullQuery("body,state,url,isCrossRepository"))
    except (NoAnswer, OSError):
        return None
    for pr in prs:
        if pr.state == "OPEN" and not pr.cross_repository and issue in github.closed_issues(pr.body):
            return pr.url or "an open PR"
    return ""


def joined_claim(issue, url, stack):
    """True when a pull request merged into <stack> closes <issue> (its run joined the stack), False when none does or
    origin is not one GitHub can be asked about, None when GitHub gave no answer."""
    if not github_origin(url):
        return False
    try:
        return int(issue) in github_pulls.joined_issues(stack)
    except (NoAnswer, OSError, ValueError):
        return None


def outage_held_refusal(held):
    """During a Git Operations outage: None when <held>, the issue's branches this clone tracks, is empty, else the
    refusal's code."""
    if held:
        return entry.refuse("GitHub reports a Git Operations outage and this clone already tracks origin/%s"
                            " — another run holds the issue; origin cannot be asked until the outage ends"
                            % held[0], prefix=PREFIX)
    return None


def held_refusal(branch):
    """None when origin does not hold the issue of <branch>, a branch this clone tracks, else the refusal's code."""
    if remote_issue_branch("tdd/" + issue_of(branch)):
        sys.stderr.write("issue-worktree: %s is already on origin — another run holds it;"
                         " to take it over run: issue-worktree.sh --take-over %s\n"
                         % (branch, " ".join(branch.removeprefix("tdd/").split("-", 1))))
        return 2
    return None


def claim_refusal(claim, lookup, claimed):
    """None when <lookup> found no <claim> (""), else the refusal's code: <claimed> for a claim, no answer for None."""
    if claim is None:
        return entry.refuse("%s got no answer — cannot tell whether another run claimed the issue" % lookup,
                            prefix=PREFIX)
    return entry.refuse("%s %s" % (claim, claimed), prefix=PREFIX) if claim else None


def several_branches_refusal(names, requested):
    return entry.refuse("%s exist for the issue — cannot pick one for the requested %s"
                        % (", ".join(names), requested), prefix=PREFIX)


def branch_claim_refusal(issue, requested=""):
    """None when origin holds no branch of the issue, else the refusal's code."""
    names = remote_issue_branches("tdd/" + issue)
    if names and len(names) > 1:
        return several_branches_refusal(names, requested)
    return claim_refusal(names and names[0], "git ls-remote origin",
                         "is already on origin — another run claimed the issue")


def pr_claim_refusal(issue, url):
    """None when no open pull request closes the issue, else the refusal's code."""
    return claim_refusal(claiming_pr(issue, url), "the open-PR lookup", "claims the issue (Closes #%s)" % issue)


def join_refusal(branch, url, stack):
    """None when no pull request merged into <stack> claims the issue, else the refusal's code."""
    joined = joined_claim(issue_of(branch), url, stack)
    if joined is None:
        return entry.refuse("the lookup of pull requests merged into %s got no answer"
                            " — cannot tell whether a joined run claims the issue" % stack, prefix=PREFIX)
    if joined:
        return entry.refuse("a pull request merged into the stack branch %s claims the issue (Closes #%s):"
                            " its run has joined and the issue stays claimed until it lands"
                            % (stack, issue_of(branch)), prefix=PREFIX)
    return None
