"""Marking a draft pull request ready for review, on the routes VERI_GH_DRIVER opens (see `github`): the one home of
gh_pr_ready. It imports `github`."""
import subprocess
import sys
import time

import github
import tunables
from github import PULLS, RATE_LIMIT, NoAnswer, refusal_kind

_READY_MUTATION = ("mutation($id: ID!) { markPullRequestReadyForReview(input: {pullRequestId: $id})"
                   " { pullRequest { isDraft } } }")
_DRAFT_MUTATION = ("mutation($id: ID!) { convertPullRequestToDraft(input: {pullRequestId: $id})"
                   " { pullRequest { isDraft } } }")


def _route_open(driver, route):
    if route == "graphql":
        return driver in ("auto", "graphql")
    return driver != "graphql"


def _poll_sleep():
    raw = tunables.read("VERI_POLL", "10", unless_empty="10")
    try:
        time.sleep(float(raw))
    except ValueError:
        print("sleep: invalid time interval '%s'" % raw, file=sys.stderr)


def _api_graphql_ready(number):
    node = github.run_gh("api", "%s/%s" % (PULLS, number), "-q", ".node_id")
    if node.returncode != 0:
        return False
    return github.run_gh("api", "graphql", "-f", "query=" + _READY_MUTATION,
                      "-f", "id=" + node.stdout.rstrip("\n")).returncode == 0


def _refuse_unpushed(number, head_sha):
    ref = github.run_gh("api", "%s/%s" % (PULLS, number), "--jq", ".head.ref")
    branch = ref.stdout.rstrip("\n")
    listed = github.ls_remote_branch(branch)
    fields = listed.stdout.split()
    if not fields or fields[0] == head_sha:
        return
    print("gh_pr_ready: remote branch %s holds %s, not %s" % (branch, fields[0], head_sha), file=sys.stderr)
    raise NoAnswer("")


def gh_pr_reready(number):
    """Turn PR <number> back to draft over the GraphQL API, then gh_pr_ready it, so GitHub sends a fresh
    ready_for_review event (#4992). A PR the draft call fails on is left ready, untouched; a ready that gets
    no answer is named on stderr and left to the caller's next poll, which reads the draft."""
    node = github.run_gh("api", "%s/%s" % (PULLS, number), "-q", ".node_id")
    if node.returncode != 0 or github.run_gh("api", "graphql", "-f", "query=" + _DRAFT_MUTATION,
                                             "-f", "id=" + node.stdout.rstrip("\n")).returncode != 0:
        print("gh_pr_reready: PR %s could not be turned back to draft" % number, file=sys.stderr)
        return
    try:
        gh_pr_ready(number)
    except NoAnswer:
        print("gh_pr_reready: PR %s is a draft again and got no answer marking it ready" % number, file=sys.stderr)


def gh_pr_ready(number, head_sha=""):
    """Mark draft PR <number> ready for review; given <head_sha>, only once pulls/<number> reports it
    as the head, reading it again every VERI_POLL seconds (default 10), at most 30 times. NoAnswer
    when GitHub gave no answer on any open route, or the head never matched."""
    driver = tunables.get("VERI_GH_DRIVER")
    if driver not in ("auto", "rest", "graphql"):
        print("VERI_GH_DRIVER is '%s': expected auto, rest or graphql" % driver, file=sys.stderr)
        raise NoAnswer("")
    tries = 0
    while head_sha:
        read = github.run_gh("api", "%s/%s" % (PULLS, number), "--jq", ".head.sha")
        if read.returncode != 0:
            raise NoAnswer("")
        head = read.stdout.rstrip("\n")
        if head == head_sha:
            break
        if tries == 0:
            _refuse_unpushed(number, head_sha)
        tries += 1
        if tries >= 30:
            print("gh_pr_ready: PR %s head is %s after %d reads, expected %s" % (number, head, tries, head_sha),
                  file=sys.stderr)
            raise NoAnswer("")
        _poll_sleep()
    gql_err = ccr_err = ""
    if _route_open(driver, "graphql"):
        ready = github.retry_refused(lambda: github.run_gh("pr", "ready", number, stderr=subprocess.PIPE), "stderr")
        sys.stdout.write(ready.stdout)
        if ready.returncode == 0:
            return
        gql_err = ready.stderr.rstrip("\n")
    if _route_open(driver, "rest"):
        ccr = github.retry_refused(
            lambda: github.run_gh("api", "-X", "POST", "%s/%s/ccr/ready_for_review" % (PULLS, number),
                                  stderr=subprocess.STDOUT), "stdout")
        if ccr.returncode == 0:
            return
        ccr_err = ccr.stdout.rstrip("\n")
        if _api_graphql_ready(number):
            return
    for err in sorted((gql_err, ccr_err), key=lambda err: refusal_kind(err) == RATE_LIMIT):
        if err:
            print(err, file=sys.stderr)
    raise NoAnswer("")
