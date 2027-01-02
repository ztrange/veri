"""The calls veri's stack commands make, each answer checked for its shape before it is trusted: the tracking pull
request, a commit's check runs, a branch's workflow runs and a run's failed log; it imports `github`."""
import json
import re
import subprocess

import github
from github import PER_PAGE, PULLS, TOTAL_COUNT, NoAnswer, Pull

PULL_PAGES = 10
_PULL_URL = re.compile(r"https://github\.com/[^/\s]+/[^/\s]+/pull/\d+")


def _json_answer(run, what):
    """The JSON <run> printed; NoAnswer naming <what> when the call failed or printed something that is not JSON."""
    if run.returncode != 0:
        raise NoAnswer("", "%s: %s" % (what, " ".join((run.stderr or "").split())[:200] or "exit %d" % run.returncode))
    try:
        return json.loads(run.stdout or "")
    except ValueError:
        raise NoAnswer("", "%s: the answer is not JSON (%r)" % (what, (run.stdout or "")[:80])) from None


def _same_repository(raw, head):
    """Whether pull request record <raw>'s head branch lives in its base repository: head.repo.full_name is the base
    repository's and head.label is `<its owner>:<head>`. A fork's, or a deleted fork's (head.repo null), is not."""
    def full_name(side):
        repo = raw[side].get("repo")
        name = repo.get("full_name") if isinstance(repo, dict) else None
        return name if isinstance(name, str) and "/" in name else None
    base_repo = full_name("base")
    return (base_repo is not None and full_name("head") == base_repo
            and raw["head"].get("label") == "%s:%s" % (base_repo.split("/", 1)[0], head))


def stack_pulls(head, base):
    """The open pull requests from <head> to <base> as Pull records, read over REST 100 to a page, a page short of 100
    being the last, at most PULL_PAGES pages; kept only when the answer itself names <head> as the head ref and <base>
    as the base ref, since the query's own filter is not trusted. NoAnswer, its detail naming why, when a read fails,
    a page is not a JSON list of objects, or the pages run past the bound."""
    found = []
    for page in range(1, PULL_PAGES + 1):
        path = "%s?state=open&head={owner}:%s&base=%s&%s&page=%d" % (PULLS, head, base, PER_PAGE, page)
        items = _json_answer(github.gh_api(path, stderr=subprocess.PIPE),
                             "reading the open pull requests from %s" % head)
        if not isinstance(items, list) or not all(isinstance(raw, dict) for raw in items):
            raise NoAnswer("", "the open pull requests from %s: the answer is not a list of objects" % head)
        for raw in items:
            if not all(isinstance(raw.get(side), dict) for side in ("head", "base")):
                raise NoAnswer("", "the open pull requests from %s: a record without head and base objects" % head)
        kept = [Pull.from_record(raw) for raw in items
                if raw["head"].get("ref") == head and raw["base"].get("ref") == base and _same_repository(raw, head)]
        for pr in kept:
            if not isinstance(pr.html_url, str) or not _PULL_URL.fullmatch(pr.html_url):
                raise NoAnswer("", "the open pull requests from %s: a record names no pull request url (%r)" % (
                    head, repr(pr.html_url)[:80]))
        found += kept
        if len(items) < 100:
            return found
    raise NoAnswer("", "the open pull requests from %s ran past %d pages of 100" % (head, PULL_PAGES))


def pr_open(head, base, title, body):
    """Open a pull request from <head> to <base>, ready (not a draft), over REST; its html url. NoAnswer, its detail
    naming why, when the call fails or the answer names no pull request url."""
    run = github.run_gh("api", "-X", "POST", PULLS, "-f", "head=" + head, "-f", "base=" + base, "-f", "title=" + title,
                        "-f", "body=" + body, "-F", "draft=false", stderr=subprocess.PIPE)
    answer = _json_answer(run, "opening a pull request from %s to %s" % (head, base))
    url = answer.get("html_url") if isinstance(answer, dict) else None
    if not isinstance(url, str) or not _PULL_URL.fullmatch(url):
        raise NoAnswer("", "opening a pull request from %s: the answer names no pull request url (%r)" % (
            head, repr(url)[:80]))
    return url


CHECK_RUN_PAGES = 10


def _check_run(raw, sha):
    status = raw.get("status") if isinstance(raw, dict) else None
    conclusion = raw.get("conclusion") if isinstance(raw, dict) else None
    if not isinstance(status, str) or not (conclusion is None or isinstance(conclusion, str)):
        raise NoAnswer("", "the check runs of %s: a check run without a status or with a garbled conclusion" % sha)
    return status, conclusion


def check_runs(sha):
    """The check runs of commit <sha>, read by sha, as [(status, conclusion)] (conclusion None until completed):
    GitHub's `filter=latest`, so a check re-run counts by its latest attempt only, an older one never listed. Read 100
    to a page until the answer's total_count is read, at most CHECK_RUN_PAGES pages. ValueError for a <sha> that is not
    7 to 40 hex digits, before any read; NoAnswer, its detail naming why, for a failed read, an answer not of that
    shape, a page that ends short of the total, or a total past the bound."""
    if not re.fullmatch(r"[0-9a-f]{7,40}", sha or ""):
        raise ValueError("not a commit sha: %r" % (sha,))
    found, total = [], None
    for page in range(1, CHECK_RUN_PAGES + 1):
        path = "repos/{owner}/{repo}/commits/%s/check-runs?filter=latest&%s&page=%d" % (sha, PER_PAGE, page)
        answer = _json_answer(github.gh_api(path, stderr=subprocess.PIPE), "reading the check runs of %s" % sha)
        runs = answer.get("check_runs") if isinstance(answer, dict) else None
        count = answer.get(TOTAL_COUNT) if isinstance(answer, dict) else None
        if not isinstance(runs, list) or not isinstance(count, int) or isinstance(count, bool) or count < 0:
            raise NoAnswer("", "the check runs of %s: the answer is not {total_count, check_runs}" % sha)
        if count > CHECK_RUN_PAGES * 100:
            raise NoAnswer("", "the check runs of %s: %d of them, past the %d this reads"
                           % (sha, count, CHECK_RUN_PAGES * 100))
        total = count if total is None else total
        found.extend(_check_run(raw, sha) for raw in runs)
        if len(found) >= total:
            return found
        if not runs:
            break
    raise NoAnswer("", "the check runs of %s: the answer ended at %d of the %d it counts" % (sha, len(found), total))


_RUN_URL = re.compile(r"https://github\.com/[^/\s]+/[^/\s]+/actions/runs/\d+")
_CREATED = re.compile(r"\d{4}-\d\d-\d\dT\d\d:\d\d:\d\dZ")


def workflow_runs(branch):
    """The newest 100 workflow runs GitHub lists for <branch>, one read, as [(head_sha, html_url, status, conclusion,
    created_at, run_attempt, workflow_id)] (conclusion None until completed; run_attempt 1, or more once re-run), kept
    only when the run's head repository is the repository it ran in: a fork's branch of the same name lists under it
    too. NoAnswer, its detail naming why, for a failed read or an answer not of the workflow-runs shape."""
    what = "the workflow runs of %s" % branch
    answer = _json_answer(github.gh_api("repos/{owner}/{repo}/actions/runs?branch=%s&%s" % (branch, PER_PAGE),
                                        stderr=subprocess.PIPE), "reading " + what)
    runs = answer.get("workflow_runs") if isinstance(answer, dict) else None
    if not isinstance(runs, list) or not all(isinstance(raw, dict) for raw in runs):
        raise NoAnswer("", "%s: the answer is not {workflow_runs: [...]}" % what)
    found = []
    for raw in runs:
        head, url, status, conclusion, created, attempt, workflow = (raw.get(key) for key in (
            "head_sha", "html_url", "status", "conclusion", "created_at", "run_attempt", "workflow_id"))
        if not (isinstance(head, str) and re.fullmatch(r"[0-9a-f]{40}", head) and isinstance(url, str)
                and _RUN_URL.fullmatch(url) and isinstance(status, str)
                and (conclusion is None or isinstance(conclusion, str))
                and isinstance(created, str) and _CREATED.fullmatch(created) and _attempt(attempt)
                and isinstance(workflow, int) and not isinstance(workflow, bool)):
            raise NoAnswer("", "%s: a run without a head sha, url, status, creation time, attempt or workflow, or with "
                           "a garbled one" % what)
        repos = [(raw.get(side) or {}).get("full_name") if isinstance(raw.get(side) or {}, dict) else None
                 for side in ("repository", "head_repository")]
        if repos[0] and repos[0] == repos[1]:
            found.append((head, url, status, conclusion, created, attempt, workflow))
    return found


def _attempt(value):
    """Whether <value> is a run attempt as GitHub states one: a whole number of at least 1, not a bool."""
    return isinstance(value, int) and not isinstance(value, bool) and value >= 1


def run_attempt(run_id, attempt):
    """(status, conclusion) of attempt <attempt> of workflow run <run_id>
    (`repos/{owner}/{repo}/actions/runs/<run_id>/attempts/<attempt>`), conclusion None until completed. NoAnswer, its
    detail naming why, for a <run_id> not a whole number or an <attempt> below 1 (before any call), a failed read, or an
    answer that is not that attempt's record."""
    if not re.fullmatch(r"[0-9]+", str(run_id)) or not _attempt(attempt):
        raise NoAnswer("", "not a workflow run id and attempt: %r, %r" % (run_id, attempt))
    what = "attempt %d of run %s" % (attempt, run_id)
    answer = _json_answer(github.gh_api("repos/{owner}/{repo}/actions/runs/%s/attempts/%d" % (run_id, attempt),
                                        stderr=subprocess.PIPE), "reading " + what)
    status = answer.get("status") if isinstance(answer, dict) else None
    conclusion = answer.get("conclusion") if isinstance(answer, dict) else None
    if not (isinstance(status, str) and (conclusion is None or isinstance(conclusion, str))
            and answer.get("run_attempt") == attempt):
        raise NoAnswer("", "%s: the answer is not that attempt's record with a status" % what)
    return status, conclusion


def run_failed_log(run_id, attempt=None):
    """The failed-job log of workflow run <run_id> (`gh run view <run_id> --log-failed`, of attempt <attempt> when
    given: `--attempt <n>`), as gh prints it. NoAnswer, its detail naming why, for a <run_id> that is not a whole number
    or an <attempt> below 1 (before any call) or a call that fails."""
    if not re.fullmatch(r"[0-9]+", str(run_id)) or not (attempt is None or _attempt(attempt)):
        raise NoAnswer("", "not a workflow run id and attempt: %r, %r" % (run_id, attempt))
    run = github.run_gh("run", "view", str(run_id), "--log-failed", *(["--attempt", str(attempt)] if attempt else []),
                        stderr=subprocess.PIPE)
    if run.returncode != 0:
        raise NoAnswer("", "the failed log of run %s: %s" % (run_id, " ".join((run.stderr or "").split())[:200]
                                                              or "exit %d" % run.returncode))
    return run.stdout or ""
