"""What a head's checks say: wait-ci.sh's reading of them."""
import calendar
import re
import subprocess
import sys
import time
from dataclasses import dataclass, field

import ci_flake
import ci_marks
import event_log
from ci_decision import CANCELLED, PENDING
from github import NoAnswer, gh_api_tagged, gh_rest_list
from github_pulls import pull
from json_documents import documents

RUN = ""


@dataclass
class Collected:
    cancelled: list = field(default_factory=list)
    messages: list = field(default_factory=list)


def pr_head(repo, pr, on_limit=None):
    try:
        found = pull(pr, repo)
    except NoAnswer as refused:
        sys.stderr.write(refused.detail)
        if on_limit:
            on_limit(refused.detail, False)
        return None, "", False
    if found.head_sha is None:
        raise KeyError("head.sha")
    return found.mergeable, found.head_sha, found.draft is True


def since_rerun(sha, check_runs):
    """(<check_runs> less every one of the re-run's own CI run that completed before the last `ci-rerun` event of <sha>,
    whether it dropped one and left none of that run: the re-run has no check listed yet, so only a red or
    cancelled-only state elsewhere may answer). A check run is the re-run's when its `details_url` holds
    `/actions/runs/<run>/`, <run> the event's; any other run's checks, of another workflow or app, are kept, so their
    red is still read. A completed run of the re-run whose completion time cannot be read counts as before.
    With no such event, or when gh refused that re-run: (<check_runs>, False)."""
    reruns = [e for e in event_log.events(RUN, ci_flake.RERUN_EVENT) if e.get("head") == sha]
    if not reruns or ci_marks.exists(RUN, "refused", sha):
        return check_runs, False
    at, marker = int(reruns[-1]["ts"]), "/actions/runs/%s/" % reruns[-1].get("run")

    def stale(run):
        if run.get("status") != "completed" or marker not in (run.get("details_url") or ""):
            return False
        try:
            return calendar.timegm(time.strptime(run.get("completed_at") or "", "%Y-%m-%dT%H:%M:%SZ")) < at
        except ValueError:
            return True

    kept = [r for r in check_runs if not stale(r)]
    dropped = len(kept) < len(check_runs)
    return kept, dropped and not any(marker in (r.get("details_url") or "") for r in kept)


def read_or_no_answer(path, on_limit):
    read = gh_api_tagged(path, stderr=subprocess.PIPE)
    if read.returncode != 0:
        sys.stderr.write(read.stderr or "")
        refused = re.search(r"HTTP (4\d\d)", read.stderr or "")
        if on_limit:
            on_limit(read.stderr or "")
        raise NoAnswer("permanent" if refused and refused.group(1) not in ("403", "429") else "")
    return read


def never_started(repo, run, on_limit):
    prefix = "The job was not started because"
    if not (run.get("output") or {}).get("annotations_count"):
        return ""
    read = read_or_no_answer("repos/%s/check-runs/%s/annotations" % (repo, run.get("id")), on_limit)
    messages = (a.get("message") or "" for page in documents(read.stdout) for a in page)
    return next((m for m in messages if m.startswith(prefix)), "")


def sha_state(repo, sha, on_limit=None, collected=None):
    """(state, the comma-joined names of the non-passing check runs of a `red`, `cancelled` or `unstarted` state, else
    empty, and whether a `pending` state has checks queued and none in progress, else False) of <sha>; raises NoAnswer
    when a read fails. Check runs are those since_rerun keeps; when it says the re-run has no check listed yet, a
    state none of `red`, `cancelled` and `unstarted` is `pending`, with False. The state is `cancelled` when every
    check run completed, no commit status is pending, and the only non-passing outcome is `cancelled` (the cancelled
    check runs are then added to <collected>.cancelled, when given). A check run GitHub never started is one concluded
    `failure` with an annotation never_started returns. The state is `unstarted` when there is at least one, every
    other non-passing check run is `cancelled`, every check run completed and every commit status is `success`; with
    a check run not completed or a status `pending` such a head is `pending`. It is `red` when a check run or status
    failed otherwise; else `none`, `skipped`, `pending` or `green`. GitHub's message for each never-started check run
    looked at is added to <collected>.messages, when given, whatever the state turns out to be."""
    collected = collected or Collected()
    try:
        runs = gh_rest_list("repos/%s/commits/%s/check-runs" % (repo, sha), r'"check_runs": *\[ *\]',
                            gh_api_tagged)
    except NoAnswer as error:
        if on_limit:
            on_limit(error.detail or "")
        raise
    status = read_or_no_answer("repos/%s/commits/%s/status" % (repo, sha), on_limit)

    def unstarted(run):
        message = never_started(repo, run, on_limit)
        if message:
            collected.messages.append(message)
        return message

    return classify_checks(sha, documents(runs + status.stdout), collected.cancelled, unstarted)


def classify_checks(sha, docs, cancelled, unstarted=lambda run: False):
    """sha_state's answer from <docs>, the check-run pages of <sha> followed by its commit status."""
    passing = ("success", "neutral", "skipped")
    states = [s["state"] for s in docs[-1].get("statuses") or []]
    check_runs, emptied = since_rerun(sha, [r for p in docs[:-1] for r in p.get("check_runs") or []])
    outcomes = [r.get("conclusion") if r.get("status") == "completed" else None for r in check_runs]
    failed = [r.get("name", "") for r in check_runs
              if r.get("conclusion") and r["conclusion"].lower() not in passing]
    unpassed = {o for o in outcomes if o not in passing} | {s for s in states if s in ("failure", "error")}
    if unpassed == {CANCELLED} and PENDING not in states:
        if cancelled is not None:
            cancelled.extend(r for r in check_runs if r.get("conclusion") == CANCELLED)
        return CANCELLED, ",".join(failed), False
    only_unstarted = (unpassed - {None, CANCELLED} == {"failure"}
                      and all(s in ("success", PENDING) for s in states)
                      and all(unstarted(r) for r in check_runs
                              if r.get("conclusion") not in passing + (None, CANCELLED)))
    if only_unstarted and None not in outcomes and PENDING not in states:
        return "unstarted", ",".join(failed), False
    if unpassed - {None, CANCELLED} and not only_unstarted:
        return "red", ",".join(failed), False
    if emptied:
        return PENDING, "", False
    if not check_runs and not states:
        return "none", "", False
    only_skipped = all(o == "skipped" for o in outcomes)
    if only_skipped and not states:
        return "skipped", "", False
    if None in outcomes or only_skipped or PENDING in states:
        statuses_of = [r.get("status") for r in check_runs]
        return PENDING, "", "queued" in statuses_of and "in_progress" not in statuses_of
    return "green", "", False
