"""wait-ci.sh's logic, run in-process."""
if __name__ == "__main__": __import__("runpy").run_path(__import__("sys").path[0] + "/pycache_prefix.py")
import base64
import json
import re
import subprocess
import sys
import time
from dataclasses import dataclass, replace

import ci_checks
import ci_flake
import ci_marks
import ci_wait_bound
import event
import github
import tunables
from ci_checks import RUN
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
from ci_on_pr import WORKFLOW_SUFFIXES, declared, pull_request_trigger, trigger_lines
from ci_wait_bound import CEILING, SLICE_CAP, print_crash, warn
from github import NoAnswer, gh_api

USAGE = "usage: wait-ci.sh <pr-url> [slice-seconds] [total-seconds] [head-sha] | --fresh-window <head-sha>"
REREADY_BOUND = 2
SKIPPED_GRACE = 60
LIMITED_GAP = 60
DEADLINE = "deadline"
AWAITED = "awaited"
LIMITED = "limited"
SKIPPED = "skipped"
PERMANENT = "permanent"
SLICE = "slice"


@dataclass(frozen=True)
class ResetWindow:
    total: str
    bound: dict
    slice_end: object = None
    held: str = ""


@dataclass(frozen=True)
class Answered:
    repo: str
    observation: Observation
    loop: Loop
    options: Options


def pause(gap, window):
    """Sleeps <gap> s in place of the caller's backoff (bound["paused"]); a sleep the slice end cuts records when
    it was to end and raises NoAnswer("slice")."""
    now = epoch()
    left = window.slice_end - now
    time.sleep(max(0, min(gap, left)))
    if left <= gap:
        ci_marks.record(RUN, "until", window.held, now + gap)
        raise NoAnswer(SLICE)
    window.bound["paused"] = True


def hold_past_deadline(reset, limit, key, window):
    """wait_for_reset's sleep for a <reset> at or past the deadline <limit>: 60 s in place of the caller's backoff
    (bound["paused"]), or once the deadline has passed until a reset at most an hour away, moving the deadline mark
    later by the time from the first such refusal to that reset, or 60 s while a reset is less than five minutes
    past, raising NoAnswer("permanent") for any other."""
    gap, now = LIMITED_GAP, epoch()
    since = ci_marks.seconds(RUN, LIMITED, key)
    if since is None:
        since = now
        ci_marks.record(RUN, LIMITED, key, since)
    if now >= limit:
        gap = reset - now
        if 0 < gap <= 3600:
            ci_marks.record(RUN, DEADLINE, key, limit + reset - since)
            window.bound["moved"] = True
        elif -300 < gap <= 0:
            gap = LIMITED_GAP
        else:
            warn("GitHub rate limit resets at %s, past the CI deadline %s" % (reset, limit))
            raise NoAnswer(PERMANENT)
        ci_marks.record(RUN, AWAITED, key, reset)
        window.bound[AWAITED] = reset
    pause(gap, window)


def hold_after_reset(awaited, key, window):
    """wait_for_reset's sleep once the <awaited> reset is past: 60 s whatever reset is stated, raising
    NoAnswer("permanent") from five minutes after it."""
    if epoch() >= awaited + 300:
        warn("GitHub rate limit reset at %s is past and reads are still refused; CI deadline %s"
             % (awaited, ci_marks.seconds(RUN, DEADLINE, key)))
        raise NoAnswer(PERMANENT)
    limit, since = (ci_marks.seconds(RUN, kind, key) for kind in (DEADLINE, LIMITED))
    if limit is not None and since is not None and awaited > since:
        ci_marks.record(RUN, DEADLINE, key, limit + LIMITED_GAP)
    pause(LIMITED_GAP, window)


def wait_for_reset(stderr, key, draft, window):
    """On a rate-limit refusal in <stderr>, sleeps until GitHub's reset when it falls before the CI deadline
    (the key's mark, else the one made now and recorded unless a draft); else hold_past_deadline's sleep, and
    hold_after_reset's once a reset has been waited for or found past, by this call or an earlier one (the key's
    awaited mark).
    A sleep the slice end cuts raises NoAnswer("slice"). An unknown reset, or any other refusal, returns for the
    caller's backoff retry."""
    if github.refusal_kind(stderr) != github.RATE_LIMIT:
        return
    awaited = window.bound.get(AWAITED, ci_marks.seconds(RUN, AWAITED, key))
    if awaited is not None and epoch() >= awaited:
        hold_after_reset(awaited, key, window)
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
        hold_past_deadline(reset, limit, key, window)
        return
    if window.slice_end is not None and reset > window.slice_end:
        time.sleep(max(0, window.slice_end - epoch()))
        raise NoAnswer(SLICE)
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
    ci_marks.remove(RUN, SKIPPED, head)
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
        if str(error) == PERMANENT:
            return unreadable(what)
        if str(error) == SLICE:
            return 3
    except Exception:
        print_crash()
    return unanswered


def read_observation(repo, pr, want, on_limit):
    """The head of <pr> and its check state, the state None when no read answered; or the exit code ending the wait."""
    found = attempt_read(lambda: ci_checks.pr_head(repo, pr, lambda err, is_draft: on_limit(err, want, is_draft)),
                         want or pr, (None, "", False))
    if isinstance(found, int):
        return found
    mergeable, head, draft = found
    checks, cancelled = (None, "", False), []
    if head:
        checks = attempt_read(
            lambda: ci_checks.sha_state(repo, head, lambda err: on_limit(err, want or head, draft), cancelled),
            head, checks)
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
    if observation.state != SKIPPED:
        ci_marks.remove(RUN, SKIPPED, head)
    elif observation.mergeable and not observation.draft and re_readied < REREADY_BOUND and now is not None:
        first = ci_marks.seconds(RUN, SKIPPED, head)
        if first is None:
            ci_marks.record(RUN, SKIPPED, head, now)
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


def decide_and_apply(answered):
    """Decides on <answered>'s observation, reading what the decision needs, and applies its mark effects; returns the
    decision and the time read for it, None when it needed none."""
    observation, options = answered.observation, answered.options
    head = observation.head
    marks = ci_marks.load(RUN, options.want or head, head)
    now = None
    while True:
        decision = decide(observation, marks, now, answered.loop, options)
        if not isinstance(decision.outcome, Need):
            break
        if decision.outcome.what == "workflow":
            observation = replace(observation, no_workflow=no_pull_request_workflow(answered.repo, head))
        else:
            now = epoch()
    for effect in decision.effects:
        if isinstance(effect, Record):
            ci_marks.record(RUN, effect.kind, effect.key, effect.value)
        else:
            ci_marks.remove(RUN, effect.kind, effect.key)
    return decision, now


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


def held_off(key, slice_end):
    """Sleeps until the time an earlier call for <key> was waiting for when its slice ended; True when <slice_end>
    comes first."""
    until = ci_marks.seconds(RUN, "until", key)
    if until is None:
        return False
    time.sleep(max(0, min(until, slice_end) - epoch()))
    return until >= slice_end


def wait_setup(pr, want, slice_arg, total):
    """(repo, options, reset window, backoff) of a wait; else its exit code: 2, with a warning, when a tunable or
    lookup is refused, 3 when the slice ends before an earlier call's wait does."""
    try:
        stated = declared()
    except ValueError as refusal:
        warn(str(refusal))
        return 2
    checked = validated_tunables()
    if checked is None:
        return 2
    backoff, no_run_wait, head_wait, ceiling = checked
    repo =pr.removeprefix("https://github.com/").rsplit("/pull/", 1)[0]
    scope = {}
    slice_cap = SLICE_CAP if ceiling == CEILING else ceiling
    span = ci_wait_bound.capped(slice_arg or str(slice_cap), slice_cap, scope)
    slice_end = epoch() + ci_wait_bound.arith(span, scope)
    held = pr.rsplit("/", 1)[1]
    if held_off(held, slice_end):
        return 3
    total = ci_wait_bound.wait_total(repo, total, ceiling, span)
    if total is None:
        return 2
    options = wait_options(pr, want, stated, {"no_run_wait": no_run_wait, "head_wait": head_wait,
                                              "span": ci_wait_bound.arith(span, scope),
                                              "total": ci_wait_bound.arith(total, scope)})
    window = ResetWindow(total, {}, slice_end, held)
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


def act_on(answered):
    """Acts on <answered>'s observation; returns the loop to go on with and the exit code ending the wait, or None."""
    observation, loop, options = answered.observation, answered.loop, answered.options
    rerun = rerun_if_cancelled(observation, options.want)
    if rerun is None:
        return loop, 2
    if rerun:
        return replace(loop, deadline=""), None
    decision, now = decide_and_apply(answered)
    loop, restart = reready_stalled(observation, decision, now, options)
    return loop, None if restart else conclude(decision.outcome)


def next_answered(repo, options, window, backoff):
    """The first answered observation of <options>' pr, unanswered reads waited out; or the exit code ending the
    wait."""
    unread = 0
    while True:
        observation = read_observation(
            repo, options.pr, options.want, lambda err, key, is_draft: wait_for_reset(err, key, is_draft, window))
        if isinstance(observation, int) or observation.state is not None:
            return observation
        unread += 1
        if window.bound.pop("paused", False):
            continue
        code = retry_unread(observation, unread, options, backoff)
        if code is not None:
            return code


def poll_checks(repo, options, window, backoff):
    """Polls the checks of <options>' pr until one answer ends the wait; returns its exit code."""
    loop = Loop()
    while True:
        observation = next_answered(repo, options, window, backoff)
        if isinstance(observation, int):
            return observation
        if window.bound.pop("moved", False):
            loop = replace(loop, deadline="")
        window.bound.pop(AWAITED, None)
        for kind in ci_marks.REFUSED_READ_KINDS:
            ci_marks.remove(RUN, kind, options.want or observation.head)
        loop, code = act_on(Answered(repo, observation, loop, options))
        if code is not None:
            return code


def wait(pr, want, slice_arg, total):
    setup = wait_setup(pr, want, slice_arg, total)
    return setup if isinstance(setup, int) else poll_checks(*setup)


if __name__ == "__main__":
    import entry
    entry.run(main, sys.argv[1:])
