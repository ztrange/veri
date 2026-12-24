"""wait-ci.sh's logic, run in-process."""
if __name__ == "__main__": __import__("runpy").run_path(__import__("sys").path[0] + "/pycache_prefix.py")
import base64
import calendar
import json
import os
import re
import subprocess
import sys
import time
from dataclasses import dataclass, replace
from datetime import datetime

import ci_flake
import ci_marks
import event
import event_log
import github
import tunables
from ci_decision import (
    CANCELLED,
    UNREAD_LIMIT,
    Crash,
    Exit,
    Loop,
    Need,
    Observation,
    Options,
    Record,
    Sleep,
    decide,
    decimal,
    retry_sleep,
)
from ci_on_pr import (
    WORKFLOW_LOOKUP_REFUSAL,
    WORKFLOW_SUFFIXES,
    WORKFLOWS,
    declared,
    pull_request_trigger,
    trigger_lines,
    triggers_on_pull_request,
    workflow_files,
    workflow_reference,
)
from github import NoAnswer, gh_api, gh_rest_list, pull, run_gh
from json_documents import documents

USAGE = "usage: wait-ci.sh <pr-url> [slice-seconds] [total-seconds] [head-sha] | --fresh-window <head-sha>"
PASSING = ("success", "neutral", "skipped")
SLICE_CAP = 540
CEILING = 600
REREADY_BOUND = 2
SKIPPED_GRACE = 60
DEADLINE = "deadline"
RUN = ""


def print_crash():
    import traceback
    traceback.print_exc()


def warn(message):
    print("wait-ci.sh: %s" % message, file=sys.stderr)


class WorkflowNotFound(Exception):
    pass


class ArithError(ValueError):
    pass


def arith(text, scope):
    word = str(text).strip()
    if not word:
        return 0
    sign = -1 if word[0] == "-" else 1
    body = word[1:] if word[0] == "-" else word
    if re.fullmatch(r"[A-Za-z_][A-Za-z_0-9]*", body):
        if body not in scope:
            raise NameError("%s: unbound variable" % body)
        value = arith(scope[body], scope)
    elif re.fullmatch(r"0[xX][0-9a-fA-F]+", body):
        value = int(body, 16)
    elif re.fullmatch(r"0[0-7]*", body):
        value = int(body, 8)
    elif re.fullmatch(r"0[0-9]+", body):
        raise ArithError('%s: value too great for base (error token is "%s")' % (word, body))
    elif re.fullmatch(r"[1-9][0-9]*", body):
        value = int(body)
    else:
        raise ArithError('%s: syntax error: invalid arithmetic operator (error token is "%s")' % (word, body))
    return sign * value


def capped(value, cap, scope):
    return cap if arith(value, scope) > cap else value


def fall_back(why, ceiling=CEILING):
    bound = SLICE_CAP if ceiling == CEILING else ceiling
    warn("%s; bounding the wait at %s s" % (why, bound))
    return str(bound)


def pull_request_workflow_name():
    """The one workflow triggered on pull_request, as `gh run list --workflow` names it; WorkflowNotFound when none or
    more than one is, since the mean of another workflow's runs would bound this one's wait."""
    named = []
    for file in workflow_files("."):
        with open(os.path.join(WORKFLOWS, file)) as workflow:
            text = workflow.read()
        if pull_request_trigger(text):
            named.append((file, workflow_reference(text, file)))
    if len(named) != 1:
        raise WorkflowNotFound("%d workflows are triggered on pull_request (%s), not one"
                               % (len(named), ", ".join(file for file, _ in named) or "none"))
    return named[0][1]


def ci_bound(repo, ceiling=CEILING, n=5):
    if not triggers_on_pull_request():
        return fall_back("no workflow is triggered on pull_request", ceiling)
    workflow = pull_request_workflow_name()
    pages = ""
    for c in ("success", "failure"):
        run = run_gh("run", "list", "--repo", repo, "--workflow", workflow, "--status", c,
                  "--limit", str(n), "--json", "databaseId,conclusion,startedAt,updatedAt", stderr=subprocess.PIPE)
        if run.returncode != 0:
            if "could not find any workflows named" in (run.stderr or ""):
                raise WorkflowNotFound(run.stderr.strip())
            sys.stderr.write(run.stderr or "")
            return fall_back("gh run list could not answer", ceiling)
        pages += run.stdout.rstrip("\n")
    def at(s):
        return datetime.strptime(s, "%Y-%m-%dT%H:%M:%SZ").timestamp()
    runs = sorted((r for page in documents(pages) for r in page),
                  key=lambda r: r["databaseId"], reverse=True)[:n]
    if len(runs) < n:
        return fall_back("fewer than %d success or failure runs of workflow %s found" % (n, workflow), ceiling)
    twice_mean = round(2 * sum(at(r["updatedAt"]) - at(r["startedAt"]) for r in runs) / len(runs))
    return str(twice_mean)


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


def sha_state(repo, sha, on_limit=None, cancelled=None):
    """(state, the comma-joined names of the non-passing check runs of a `red` or `cancelled` state, else empty, and
    whether a `pending` state has checks queued and none in progress, else False) of <sha>; raises NoAnswer when a
    read fails. Check runs are those since_rerun keeps; when it says the re-run has no check listed yet, a state
    neither `red` nor `cancelled` is `pending`, with False. The state is `cancelled` when every check run completed,
    no commit status is pending, and the only non-passing outcome is `cancelled` (the cancelled check runs are then
    added to the <cancelled> list, when given); `red` when a check run or status failed with any other outcome; else
    `none`, `skipped`, `pending` or `green`."""
    try:
        runs = gh_rest_list("repos/%s/commits/%s/check-runs" % (repo, sha), r'"check_runs": *\[ *\]')
    except NoAnswer as error:
        if on_limit:
            on_limit(error.detail or "")
        raise
    status = gh_api("repos/%s/commits/%s/status" % (repo, sha), stderr=subprocess.PIPE)
    if status.returncode != 0:
        sys.stderr.write(status.stderr or "")
        refused = re.search(r"HTTP (4\d\d)", status.stderr or "")
        if on_limit:
            on_limit(status.stderr or "")
        raise NoAnswer("permanent" if refused and refused.group(1) not in ("403", "429") else "")
    return classify_checks(sha, documents(runs + status.stdout), cancelled)


def classify_checks(sha, docs, cancelled):
    """sha_state's answer from <docs>, the check-run pages of <sha> followed by its commit status."""
    states = [s["state"] for s in docs[-1].get("statuses") or []]
    check_runs, emptied = since_rerun(sha, [r for p in docs[:-1] for r in p.get("check_runs") or []])
    outcomes = [r.get("conclusion") if r.get("status") == "completed" else None for r in check_runs]
    failed = [r.get("name", "") for r in check_runs
              if r.get("conclusion") and r["conclusion"].lower() not in PASSING]
    unpassed = {o for o in outcomes if o not in PASSING} | {s for s in states if s in ("failure", "error")}
    if unpassed == {CANCELLED} and "pending" not in states:
        if cancelled is not None:
            cancelled.extend(r for r in check_runs if r.get("conclusion") == CANCELLED)
        return CANCELLED, ",".join(failed), False
    if unpassed - {None, CANCELLED}:
        return "red", ",".join(failed), False
    if emptied:
        return "pending", "", False
    if not check_runs and not states:
        return "none", "", False
    only_skipped = all(o == "skipped" for o in outcomes)
    if only_skipped and not states:
        return "skipped", "", False
    if None in outcomes or only_skipped or "pending" in states:
        statuses_of = [r.get("status") for r in check_runs]
        return "pending", "", "queued" in statuses_of and "in_progress" not in statuses_of
    return "green", "", False


@dataclass(frozen=True)
class ResetWindow:
    total: str
    bound: dict
    slice_end: object = None


def wait_for_reset(stderr, key, draft, window):
    """On a rate-limit refusal in <stderr>, sleeps until GitHub's reset when it falls before the CI deadline
    (the key's mark, else the one made now and recorded unless a draft); raises NoAnswer("permanent") when it
    falls at or past it. An unknown reset, or any other refusal, returns for the caller's backoff retry."""
    if github.refusal_kind(stderr) != github.RATE_LIMIT:
        return
    reset = github.rate_limit_reset(subprocess.run)
    if reset is None:
        return
    limit = ci_marks.seconds(RUN, DEADLINE, key) if key else None
    if limit is None:
        if "limit" not in window.bound:
            window.bound["limit"] = epoch() + int(window.total)
        limit = window.bound["limit"]
        if key and not draft and not ci_marks.exists(RUN, DEADLINE, key):
            ci_marks.record(RUN, DEADLINE, key, limit)
    if reset >= limit:
        warn("GitHub rate limit resets at %s, past the CI deadline %s" % (reset, limit))
        raise NoAnswer("permanent")
    if window.slice_end is not None and reset > window.slice_end:
        time.sleep(max(0, window.slice_end - epoch()))
        raise NoAnswer("slice")
    time.sleep(max(0, reset - epoch()))


def no_pull_request_workflow(repo, head):
    root = "repos/%s/contents/.github/workflows" % repo
    listing = gh_api("%s?ref=%s" % (root, head), stderr=subprocess.PIPE)
    if "HTTP 404" in (listing.stderr or ""):
        return True
    try:
        entries = json.loads(listing.stdout)
    except ValueError:
        return False
    for entry in entries:
        if not entry["name"].endswith(WORKFLOW_SUFFIXES):
            continue
        run = gh_api("%s/%s?ref=%s" % (root, entry["name"], head), stderr=subprocess.PIPE)
        if run.returncode != 0:
            return False
        text = base64.b64decode(json.loads(run.stdout)["content"]).decode()
        if pull_request_trigger(text) is not False:
            return False
    return True


def unreadable(what):
    warn("could not read the checks of %s" % what)
    return 2


def reready(head, count, now, options):
    """Re-ready <options>' pr (draft, then ready), counting it on <head>'s reready mark, now <count> + 1, and give the
    run it starts a fresh wait: a deadline its total after <now>, and no first skipped-only sighting."""
    ci_marks.record(RUN, "reready", head, count + 1)
    ci_marks.record(RUN, DEADLINE, options.want or head, now + options.total)
    ci_marks.remove(RUN, "skipped", head)
    github.gh_pr_reready(options.pr.rsplit("/", 1)[1])


def epoch():
    return int(subprocess.run(["date", "+%s"], stdout=subprocess.PIPE, text=True).stdout)


def before_deadline(key):
    limit = ci_marks.seconds(RUN, DEADLINE, key)
    return limit is not None and epoch() < limit


def main(argv):
    if len(argv) == 2 and argv[0] == "--fresh-window":
        ci_marks.fresh_window(RUN, argv[1])
        return 0
    if not argv or not argv[0]:
        print(USAGE, file=sys.stderr)
        return 2
    # The arguments are refused before the stage starts: a call refused for its arguments is not a wait.
    want = argv[3] if len(argv) > 3 else ""
    if want and not re.fullmatch(r"[0-9a-f]{40}", want):
        warn("head-sha '%s' is not a full 40-hex sha; a full 40-hex sha is required" % want)
        return 2
    numbers = []
    for which, given in zip(("slice-seconds", "total-seconds"), (argv[1:3] + ["", ""])[:2], strict=True):
        value = decimal(given) if given else ""
        if value is None:
            warn("%s '%s' is not a non-negative whole number" % (which, given))
            return 2
        numbers.append(value)
    return event.stage("ci-wait", lambda: wait(argv[0], want, *numbers), event.RunPlace("", None, True))


def whole_number_tunables(*names):
    values = []
    for name in names:
        value = tunables.get(name, unless_empty=True)
        if not re.fullmatch(r"[0-9]+", value):
            warn("%s '%s' is not a non-negative whole number" % (name, value))
            return None
        values.append(int(value))
    return values


def rerun_cancelled(head, checks, budget):
    """Re-runs the failed or cancelled jobs of the one Actions run <checks> belong to, when the run's issue is known
    and it has a re-run of <head> left; True when gh accepted the re-run and its `ci-rerun` event was written.
    An attempt writes that event."""
    found = [re.search(r"/actions/runs/([0-9]+)/", c.get("details_url") or "") for c in checks]
    runs = {match and match.group(1) for match in found}
    n = tunables.read("VERI_ISSUE") or tunables.read("VERI_STATE_LABEL_ISSUE")
    if len(runs) != 1 or None in runs or not n or ci_flake.no_rerun_left(n, head, budget):
        return False
    run_id = runs.pop()
    rerun, written = ci_flake.rerun_failed(n, head, run_id, [c.get("name", "") for c in checks])
    if rerun.returncode != 0:
        ci_marks.record(RUN, "refused", head, 1)
    if written:
        warn("a re-run of run %s was attempted but its ci-rerun event was not written" % run_id)
    return rerun.returncode == 0 and not written


def rerun_if_cancelled(observation, want):
    """True when <observation> is cancelled-only and its checks were re-run, the deadline and queued marks then
    removed; False when nothing was re-run; None, with a warning, when VERI_CI_FLAKE_RERUNS is refused."""
    if observation.state != CANCELLED:
        return False
    budget, refusal = ci_flake.rerun_budget()
    if refusal:
        warn(refusal)
        return None
    if not rerun_cancelled(observation.head, observation.cancelled, budget):
        return False
    for kind in (DEADLINE, "queued"):
        ci_marks.remove(RUN, kind, want or observation.head)
    return True


def attempt_read(read, what, unanswered):
    """<read>()'s answer, <unanswered> when it got none, or the exit code ending the wait."""
    try:
        return read()
    except NoAnswer as error:
        if str(error) == "permanent":
            return unreadable(what)
        if str(error) == "slice":
            return 3
    except Exception:
        print_crash()
    return unanswered


def read_observation(repo, pr, want, on_limit):
    """The head of <pr> and its check state, the state None when no read answered; or the exit code ending the wait."""
    found = attempt_read(lambda: pr_head(repo, pr, lambda err, is_draft: on_limit(err, want, is_draft)),
                         want or pr, (None, "", False))
    if isinstance(found, int):
        return found
    mergeable, head, draft = found
    checks, cancelled = (None, "", False), []
    if head:
        checks = attempt_read(
            lambda: sha_state(repo, head, lambda err: on_limit(err, want or head, draft), cancelled), head, checks)
        if isinstance(checks, int):
            return checks
    state, failed, queued = checks
    return Observation(state, head, failed, queued, mergeable, draft, cancelled=tuple(cancelled))


def reready_stalled(observation, decision, now, options):
    """Re-readies a PR whose head got no CI run, or only skipped checks, within REREADY_BOUND; returns the loop to go
    on with and whether to read the head again before acting on <decision>."""
    head, outcome, loop = observation.head, decision.outcome, decision.loop
    re_readied = ci_marks.seconds(RUN, "reready", head) or 0
    if (isinstance(outcome, Exit) and outcome.err == "wait-ci.sh: no CI run for %s\n" % head
            and not observation.draft and re_readied < REREADY_BOUND):
        reready(head, re_readied, now, options)
        ci_marks.remove(RUN, "none", head)
        return replace(loop, none_head=None, first_none=None, deadline=""), True
    if observation.state != "skipped":
        ci_marks.remove(RUN, "skipped", head)
    elif observation.mergeable and not observation.draft and re_readied < REREADY_BOUND and now is not None:
        first = ci_marks.seconds(RUN, "skipped", head)
        if first is None:
            ci_marks.record(RUN, "skipped", head, now)
        elif now - first >= SKIPPED_GRACE:
            reready(head, re_readied, now, options)
            loop = replace(loop, deadline="")
    return loop, False


def retry_unread(observation, unread, options, backoff):
    """Waits out the <unread>th unanswered read in a row, under the head's deadline; returns the exit code ending the
    wait when the reads and the deadline are spent, else None."""
    head = observation.head
    key = options.want or head
    if key and not observation.draft and not ci_marks.exists(RUN, DEADLINE, key):
        ci_marks.record(RUN, DEADLINE, key, epoch() + options.total)
    if unread >= UNREAD_LIMIT and not before_deadline(key):
        return unreadable(head or options.pr)
    subprocess.run(["sleep", retry_sleep(options.poll, unread, backoff)])
    return None


def decide_and_apply(repo, observation, loop, options):
    """Decides on <observation>, reading what the decision needs, and applies its mark effects; returns the decision
    and the time read for it, None when it needed none."""
    head = observation.head
    marks = ci_marks.load(RUN, options.want or head, head)
    now = None
    while True:
        decision = decide(observation, marks, now, loop, options)
        if not isinstance(decision.outcome, Need):
            break
        if decision.outcome.what == "workflow":
            observation = replace(observation, no_workflow=no_pull_request_workflow(repo, head))
        else:
            now = epoch()
    for effect in decision.effects:
        if isinstance(effect, Record):
            ci_marks.record(RUN, effect.kind, effect.key, effect.value)
        else:
            ci_marks.remove(RUN, effect.kind, effect.key)
    return decision, now


def wait_total(repo, total, ceiling, span):
    """The wait's total seconds: <total> capped at <ceiling>, else ci_bound's, <span> when that crashes; None,
    with a warning, when the pull_request workflow cannot be looked up."""
    if total:
        total = capped(total, ceiling, {})
    else:
        try:
            total = ci_bound(repo, ceiling)
            if tunables.read("VERI_CI_CEILING"):
                total = str(min(ceiling, int(total)))
        except WorkflowNotFound as lookup:
            warn("%s: %s" % (WORKFLOW_LOOKUP_REFUSAL, lookup))
            return None
        except Exception:
            print_crash()
            total = span
    return total


def wait_options(pr, want, stated, limits):
    """The call's Options: <limits>, with what <stated> and the tunables fix."""
    poll = tunables.read("VERI_POLL", unless_empty="10")
    return Options(pr=pr, want=want, explicit=bool(stated), on_pr=stated or "1",
                   queue_wait=tunables.get("VERI_CI_QUEUE_WAIT", unless_empty=True),
                   poll=poll, ci_poll=tunables.read("VERI_CI_POLL",
                                                    unless_empty=tunables.read("VERI_POLL", unless_empty="60")),
                   **limits)


def validated_tunables():
    """(backoff, no_run_wait, head_wait, ceiling) of the call's tunables; None, with a warning, when one, or
    VERI_CI_POLL, is refused."""
    backoff = tunables.get("VERI_CI_RETRY_BACKOFF", unless_empty=True)
    if backoff not in ("0", "1"):
        warn("VERI_CI_RETRY_BACKOFF '%s' is not 0 or 1" % backoff)
        return None
    knobs = whole_number_tunables("VERI_CI_NO_RUN_WAIT", "VERI_CI_HEAD_WAIT", "VERI_CI_CEILING")
    if knobs is None:
        return None
    ci_poll = tunables.read("VERI_CI_POLL")
    try:
        tunables.non_negative_number(ci_poll or "0")
    except ValueError:
        warn("VERI_CI_POLL '%s' is not a non-negative number" % ci_poll)
        return None
    return (backoff, *knobs)


def wait_setup(pr, want, slice_arg, total):
    """(repo, options, reset window, backoff) of a wait; None, with a warning, when a tunable or lookup is
    refused."""
    try:
        stated = declared()
    except ValueError as refusal:
        warn(str(refusal))
        return None
    checked = validated_tunables()
    if checked is None:
        return None
    backoff, no_run_wait, head_wait, ceiling = checked
    repo =pr.removeprefix("https://github.com/").rsplit("/pull/", 1)[0]
    scope = {}
    slice_cap = SLICE_CAP if ceiling == CEILING else ceiling
    span = capped(slice_arg or str(slice_cap), slice_cap, scope)
    total = wait_total(repo, total, ceiling, span)
    if total is None:
        return None
    options = wait_options(pr, want, stated, {"no_run_wait": no_run_wait, "head_wait": head_wait,
                                              "span": arith(span, scope), "total": arith(total, scope)})
    window = ResetWindow(total, {}, epoch() + options.span)
    return repo, options, window, backoff


def conclude(outcome):
    """Acts on a decision's <outcome>: returns the exit code ending the wait, or None after a sleep."""
    if isinstance(outcome, Crash):
        raise outcome.error
    if isinstance(outcome, Sleep):
        subprocess.run(["sleep", outcome.seconds])
        return None
    sys.stdout.write(outcome.out)
    sys.stderr.write(outcome.err)
    return outcome.code


def poll_checks(repo, options, window, backoff):
    """Polls the checks of <options>' pr until one answer ends the wait; returns its exit code."""
    loop = Loop()
    unread = 0
    while True:
        observation = read_observation(
            repo, options.pr, options.want, lambda err, key, is_draft: wait_for_reset(err, key, is_draft, window))
        if isinstance(observation, int):
            return observation
        if observation.state is None:
            unread += 1
            code = retry_unread(observation, unread, options, backoff)
            if code is not None:
                return code
            continue
        unread = 0
        rerun = rerun_if_cancelled(observation, options.want)
        if rerun is None:
            return 2
        if rerun:
            loop = replace(loop, deadline="")
            continue
        decision, now = decide_and_apply(repo, observation, loop, options)
        loop, restart = reready_stalled(observation, decision, now, options)
        if restart:
            continue
        code = conclude(decision.outcome)
        if code is not None:
            return code


def wait(pr, want, slice_arg, total):
    setup = wait_setup(pr, want, slice_arg, total)
    return 2 if setup is None else poll_checks(*setup)


if __name__ == "__main__":
    import entry
    entry.run(main, sys.argv[1:])
