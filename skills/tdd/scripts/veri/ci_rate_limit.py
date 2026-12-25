"""How wait-ci.sh waits out a rate-limit refusal, and a wait an earlier call's slice end cut."""
import subprocess
import time
from dataclasses import dataclass

import ci_marks
import github
from ci_checks import RUN
from ci_wait_bound import warn
from github import NoAnswer

LIMITED_GAP = 60
DEADLINE = "deadline"
AWAITED = "awaited"
LIMITED = "limited"
PERMANENT = "permanent"
SLICE = "slice"


@dataclass(frozen=True)
class ResetWindow:
    total: str
    bound: dict
    slice_end: object = None
    held: str = ""


def epoch():
    return int(subprocess.run(["date", "+%s"], stdout=subprocess.PIPE, text=True).stdout)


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
    (bound["paused"]), or, once the deadline has passed or when the reset is at most 60 s away, until a reset at most
    an hour away, moving the deadline mark
    later by the time from the first such refusal to that reset, or 60 s while a reset is less than five minutes
    past, raising NoAnswer("permanent") for any other."""
    gap, now = LIMITED_GAP, epoch()
    since = ci_marks.seconds(RUN, LIMITED, key)
    if since is None:
        since = now
        ci_marks.record(RUN, LIMITED, key, since)
    if now >= limit or reset <= now + LIMITED_GAP:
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


def held_off(key, slice_end):
    """Sleeps until the time an earlier call for <key> was waiting for when its slice ended; True when <slice_end>
    comes first."""
    until = ci_marks.seconds(RUN, "until", key)
    if until is None:
        return False
    time.sleep(max(0, min(until, slice_end) - epoch()))
    return until >= slice_end
