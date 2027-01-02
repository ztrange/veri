"""veri's GitHub access through gh: every GitHub call starts here. github_issues, github_pulls, github_ready and
github_stack build on it and it imports none of them.

VERI_GH_DRIVER picks the route an operation with a GraphQL route takes (github_ready's gh_pr_ready, github_issues'
gh_issue_list, gh_issue_view, gh_list, gh_json with gh args): rest, the default when unset, runs only `gh api`; graphql
runs only the gh porcelain command, with no fallback; auto tries GraphQL, then REST. Set
but empty, or any other value, raises NoAnswer at call time with a stderr line naming the
variable and the value. Operations with no GraphQL route (issue edit and create,
gh_rest_list, gh_json and gh_json_page with no gh args) use REST under every value, and VERI_GH_JSON takes
precedence over it. A Claude Code cloud session, where GraphQL is refused, needs nothing set: the
tree-audit case in tests/py/test_gh_porcelain_guard.py holds that claim, refusing gh
issue, gh pr, gh label and gh auth porcelain off the graphql branch.
"""
import contextlib
import json
import os
import re
import subprocess
import sys
import time
import urllib.parse

from bounded_child import TimedOut as TimedOut
from bounded_child import bounded, bounded_group, wait_seconds
from github_adapters import (
    EMPTY_PAGE,
    LABEL_FIELD,
    GhCalls,
    GraphQLOnlyAdapter,
    RestOnlyAdapter,
    page_paths,
    select,
    stdout_or_no_answer,
)
from github_adapters import ISSUES as ISSUES
from github_adapters import PER_PAGE as PER_PAGE
from github_adapters import TOTAL_COUNT as TOTAL_COUNT
from github_adapters import ends_list as ends_list
from github_adapters import issue_path as issue_path
from github_pull import Pull as Pull
from github_pull import PullQuery as PullQuery
from github_pull import closed_issues as closed_issues
from github_pull import pulls_in as pulls_in
from github_refusal import RATE_LIMIT, NoAnswer, refusal_kind
from published_comment import PARKED_HEADING as PARKED_HEADING
from published_comment import VERI_COMMENT_PREFIXES as VERI_COMMENT_PREFIXES
from published_comment import published as published
from redaction import redact as redact


def _gh_api_said(path, reader=None):
    """gh api <path> with its stderr captured and still written to ours, so a caller can read why it failed."""
    run = (reader or gh_api)(path, stderr=subprocess.PIPE)
    sys.stderr.write(run.stderr or "")
    return run


def refusal_retries():
    """How many rate-limit refusals a read waits out (VERI_GH_REFUSAL_RETRIES)."""
    return wait_seconds("VERI_GH_REFUSAL_RETRIES", 0)


def run_gh(*args, stderr=None):
    first_miss = None
    while True:
        try:
            return bounded(["gh", *args], stdout=subprocess.PIPE, stderr=stderr, text=True)
        except FileNotFoundError as error:
            retry_sleep = wait_seconds("VERI_TOOL_RETRY_SLEEP", 1)
            fast_wait = wait_seconds("VERI_TOOL_FAST_WAIT", 0)
            slow_sleep = wait_seconds("VERI_TOOL_SLOW_SLEEP", 1)
            total_wait = wait_seconds("VERI_TOOL_WAIT", 0)
            now = time.monotonic()
            if first_miss is None:
                first_miss = now
            elapsed = now - first_miss
            if elapsed >= total_wait:
                print("gh: command not found; gave up after %gs" % elapsed, file=sys.stderr)
                raise NoAnswer("") from error
            if elapsed < fast_wait:
                wait = retry_sleep
            else:
                wait = slow_sleep
            print("gh: command not found; waiting %gs" % wait, file=sys.stderr)
            time.sleep(wait)


def gh_probe(*args):
    return bounded(["gh", *args], capture_output=True, text=True)


def rate_limit_reset(run=None):
    done = bounded(["gh", "api", "rate_limit", "--jq", ".resources.core.reset"], run=run,
                   stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, text=True)
    try:
        return int(done.stdout.strip())
    except ValueError:
        return None


def rate_limit_core():
    done = gh_api("rate_limit")
    try:
        return None if done.returncode else json.loads(done.stdout)["resources"]["core"]
    except ValueError:
        return None


def gh_api(path, stderr=None):
    return run_gh("api", path, stderr=stderr)


_TAGGED = {}
_KEPT_TAGS = None


@contextlib.contextmanager
def conditional_reads(record):
    """Within it, every read through gh_api_tagged, which rest_items then uses, keeps its answers and their tags in the
    file <record> instead of in the process."""
    global _KEPT_TAGS
    tags = {}
    if os.path.exists(record):
        with contextlib.suppress(ValueError), open(record) as kept:
            tags = json.load(kept)
    _KEPT_TAGS = tags
    yield
    with open(record, "w") as kept:
        json.dump(tags, kept)
    _KEPT_TAGS = None


def gh_api_tagged(path, stderr=None):
    tagged = _TAGGED if _KEPT_TAGS is None else _KEPT_TAGS
    kept = tagged.get(path)
    conditional = ["-H", "If-None-Match: " + kept[0]] if kept else []
    run = run_gh("api", "-i", *conditional, path, stderr=subprocess.PIPE)
    if kept and "HTTP 304" in run.stderr:
        return subprocess.CompletedProcess(run.args, 0, kept[1])
    run.stderr = run.stderr.replace(" ".join(["api", "-i", *conditional]), "api")
    if stderr is None:
        sys.stderr.write(run.stderr)
        run.stderr = None
    head, run.stdout = (re.split(r"\r?\n\r?\n", run.stdout, maxsplit=1) + [""])[:2]
    etag_match = re.search(r"^Etag: (.+)$", head, re.MULTILINE)
    if etag_match:
        tagged[path] = (etag_match.group(1), run.stdout)
    else:
        tagged.pop(path, None)
    return run


def gh_run_rerun_failed(run_id):
    """`gh run rerun <run_id> --failed`: re-runs a CI run's failed jobs; the CompletedProcess, stderr captured."""
    return run_gh("run", "rerun", run_id, "--failed", stderr=subprocess.PIPE)


def gh_api_delete(path):
    return run_gh("api", "-X", "DELETE", path, stderr=subprocess.PIPE)


def gh_label_create(name):
    return run_gh("api", "-X", "POST", "-f", "name=%s" % name, "-f", "color=ededed",
                  "-f", "description=Claimed by a veri run", "repos/{owner}/{repo}/labels", stderr=subprocess.PIPE)


def gh_api_add_label(path, name):
    return run_gh("api", "-X", "POST", "-f", LABEL_FIELD % name, path, stderr=subprocess.PIPE)


def pages(path, reader=None):
    for paged in page_paths(path):
        yield _gh_api_said(paged, reader)


def _comments(number):
    path = "%s/comments" % issue_path(number)
    bodies = ""
    for run in pages(path):
        if run.returncode != 0:
            raise NoAnswer("", run.stderr)
        comments = json.loads(run.stdout)
        bodies += "".join(c["body"] + "\n" for c in comments)
        if ends_list(path, comments):
            return bodies


def rest_items(path):
    """The items of every page of the REST list <path>, read with gh's stderr captured and not echoed; NoAnswer whose
    detail is that stderr when a page fails."""
    items = []
    for paged in page_paths(path):
        run = (gh_api if _KEPT_TAGS is None else gh_api_tagged)(paged, stderr=subprocess.PIPE)
        if run.returncode != 0:
            raise NoAnswer("", run.stderr or "")
        found = json.loads(run.stdout or "[]")
        items += found
        if ends_list(path, found):
            return items


def issue_comments(number):
    """Issue <number>'s comments as REST records (`id`, `body`, ...), oldest first; NoAnswer as rest_items."""
    return rest_items("%s/comments" % issue_path(number))


def quiet_write(*args):
    run = run_gh("api", *args, stderr=subprocess.PIPE)
    if run.returncode != 0:
        raise NoAnswer("", run.stderr or "")
    return run.stdout


def gh_comment_post(number, body):
    """Post <body> as a new comment on issue <number>, returning gh's answer; NoAnswer whose detail is gh's stderr,
    not echoed."""
    return quiet_write("-X", "POST", "%s/comments" % issue_path(number), "-f", "body=%s" % body)


def gh_comment_edit(comment_id, body):
    """Replace the body of the issue comment <comment_id>; NoAnswer whose detail is gh's stderr, not echoed."""
    quiet_write("-X", "PATCH", "%s/comments/%s" % (ISSUES, comment_id), "-f", "body=%s" % body)


def _echoed_api(*args):
    run = run_gh("api", *args, stderr=subprocess.PIPE)
    sys.stderr.write(run.stderr or "")
    return stdout_or_no_answer(run)


def _calls():
    return GhCalls(run_gh=run_gh, gh_api_tagged=gh_api_tagged, api_said=_gh_api_said, pages=pages,
                   echoed_api=_echoed_api, retry_refused=retry_refused, comments=_comments)


def rest_only(operation):
    """Whether <operation> takes the REST-only route under the VERI_GH_DRIVER and VERI_GH_JSON set."""
    return type(select(operation, _calls())) is RestOnlyAdapter


def graphql_only(operation):
    """Whether <operation> takes the GraphQL-only route under the VERI_GH_DRIVER and VERI_GH_JSON set."""
    return type(select(operation, _calls())) is GraphQLOnlyAdapter


def gh_rest_list(path, empty=EMPTY_PAGE, reader=None):
    return select("rest_list", _calls()).rest_list(path, empty, reader)


def gh_list(path, *args):
    return select("list", _calls()).list(path, *args)


def gh_json(fixture, path, *args):
    return select("json", _calls()).json(fixture, path, *args)


def gh_json_page(fixture, path, *args):
    return select("json", _calls()).page(fixture, path, *args)


PULLS = "repos/{owner}/{repo}/pulls"


def gh_issue_view(number, field):
    return select("issue_view", _calls()).issue_view(number, field)


def gh_issue_edit(number, body_file):
    select("issue_edit", _calls()).issue_edit(number, body_file)


def gh_issue_create(title, body, *labels):
    return select("issue_create", _calls()).issue_create(title, body, *labels)


def gh_issue_comment(number, body):
    return select("issue_comment", _calls()).issue_comment(number, body)


def gh_issue_add_label(number, label):
    _echoed_api(issue_path(number) + "/labels", "-f", LABEL_FIELD % label)


def gh_issue_remove_label(number, label):
    run = gh_api_delete(issue_path(number) + "/labels/" + label)
    if run.returncode != 0 and "HTTP 404" not in run.stderr:
        raise NoAnswer("")


def gh_label_exists(label):
    """Whether the repository has label <label>: False on a 404, NoAnswer on any other failure."""
    run = run_gh("api", "repos/{owner}/{repo}/labels/" + urllib.parse.quote(label, safe=""), stderr=subprocess.PIPE)
    if run.returncode == 0:
        return True
    if "HTTP 404" in run.stderr:
        return False
    raise NoAnswer(" ".join(run.stderr.split()))


def gh_label_ensure(label):
    run = run_gh("api", "repos/{owner}/{repo}/labels", "-f", "name=%s" % label, stderr=subprocess.PIPE)
    if run.returncode != 0 and "HTTP 422" not in run.stderr and "already_exists" not in run.stderr:
        sys.stderr.write(run.stderr)
        raise NoAnswer(" ".join(run.stderr.split()))


def retry_refused(call, stream):
    refusals = 0
    while True:
        done = call()
        text = getattr(done, stream) or ""
        marked = refusal_kind(text) == RATE_LIMIT
        if done.returncode == 0 or not marked:
            return done
        if refusals >= refusal_retries():
            return done
        refusals += 1
        time.sleep(wait_seconds("VERI_GH_REFUSAL_SLEEP", 0))


def push_dry_run(refspec, env):
    """`git push --dry-run --no-verify origin <refspec>` under <env>, bounded like every other call to origin: at
    VERI_GH_TIMEOUT its process group is killed and it answers exit 124 with a line naming the limit on stderr."""
    return bounded_group(["git", "push", "--dry-run", "--no-verify", "origin", refspec],
                         stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True, env=env)


def ls_remote_branch(branch):
    """`git ls-remote origin refs/heads/<branch>`, its stderr dropped, bounded as push_dry_run is."""
    return bounded_group(["git", "ls-remote", "origin", "refs/heads/" + branch],
                         stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, text=True)


