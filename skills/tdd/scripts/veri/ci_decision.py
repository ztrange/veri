"""What a pull request head's CI state means for wait-ci.sh: values in, a decision out, no I/O.

`decide(observation, marks, now, loop, options)` maps one answered read of the head, the marks kept on disk for
it, the clock (None until a `Need("now")` asks for it) and what earlier polls of this call carried (`Loop`) to a
`Decision`: the marks to write or remove,
then the outcome (`Exit`, `Sleep`, a `Need` to answer first, or a `Crash`) and the `Loop` for the next poll.
Reading GitHub, the marks and the clock, and sleeping, are wait_ci's, ci_checks's, ci_rate_limit's, ci_wait_bound's
and ci_marks's."""
import re
from collections import namedtuple
from dataclasses import dataclass, replace

RETRY_CAP = 60
UNREAD_LIMIT = 3
NO_ANSWER = 2
CANCELLED = "cancelled"
PENDING = "pending"


@dataclass(frozen=True)
class Options:
    """What the arguments and tunables fix for the whole call."""
    pr: str
    want: str
    explicit: bool
    on_pr: str
    no_run_wait: int
    queue_wait: str
    poll: str
    span: int
    total: int
    head_wait: int = 600
    ci_poll: str = ""


@dataclass(frozen=True)
class Observation:
    """One read of the head that answered: <state> is none, skipped, pending, green, red, cancelled (the only
    non-passing checks are cancelled ones) or unstarted (the only failures are jobs GitHub never started, any
    cancelled checks beside them, and nothing is unfinished); <state> is None, and this no answer, when the check
    read failed.
    <failed> is the comma-joined names of the non-passing check runs of a red, cancelled or unstarted state, else
    empty, <cancelled> the cancelled check runs of a cancelled state, else empty, and <message> GitHub's message
    for the first never-started job the read looked at, else empty; a red or pending state can carry one too, and
    only an unstarted one uses it.
    <no_workflow> is None until the probe for a pull_request workflow was made."""
    state: str
    head: str
    failed: str = ""
    queued: bool = False
    mergeable: object = None
    draft: bool = False
    no_workflow: object = None
    cancelled: tuple = ()
    message: str = ""


@dataclass(frozen=True)
class Loop:
    """What polls of one call carry: the deadline (a decimal string) with the key and whether it was inherited,
    the end of the slice, and the first none sighting with the head it was for."""
    deadline: str = ""
    key: str = ""
    inherited: bool = False
    slice_end: object = None
    first_none: object = None
    none_head: object = None


@dataclass(frozen=True)
class Exit:
    code: int
    out: str = ""
    err: str = ""


@dataclass(frozen=True)
class Sleep:
    seconds: str


@dataclass(frozen=True)
class Need:
    """A fact decide asks for before it can answer: decide again with it supplied. <what> is `workflow` (set
    `no_workflow` on the observation: whether nothing under .github/workflows triggers on pull_request) or `now`
    (pass the clock). A fact is asked for only on the paths that use it, so a caller reads it only then."""
    what: str


@dataclass(frozen=True)
class Crash:
    """An unreadable tunable met mid-decision: apply the effects, then raise <error>."""
    error: Exception


@dataclass(frozen=True)
class Record:
    kind: str
    key: str
    value: str


@dataclass(frozen=True)
class Remove:
    kind: str
    key: str


@dataclass(frozen=True)
class Decision:
    outcome: object
    effects: tuple
    loop: Loop


class Reading(namedtuple("Reading", "obs marks now opts")):
    """What one poll judges: the read of the head, the marks kept for it, the clock and the call's options.
    A wait maps a Reading and the Loop to the marks to write, the outcome that ends the poll, else None, and the
    Loop to go on with."""
    __slots__ = ()


def decimal(text):
    return str(int(text)) if re.fullmatch(r"[0-9]+", text) else None


def retry_sleep(poll, unread, backoff):
    if backoff != "1":
        return poll
    try:
        return "%g" % min(RETRY_CAP, float(poll) * 2 ** (unread - 1))
    except ValueError:
        return poll


def _warn(message):
    return "wait-ci.sh: %s\n" % message


def _first_sighting(mark, kind, key, now):
    """When <mark> was first seen, else now, and the marks to write."""
    if mark is None:
        return now, (Record(kind, key, str(now)),)
    return mark, ()


def _queued_wait(reading, loop):
    """The wait on checks still queued."""
    now, opts = reading.now, reading.opts
    first, effects = _first_sighting(reading.marks.queued, "queued", opts.want or reading.obs.head, now)
    try:
        patience = int(opts.queue_wait)
    except ValueError as error:
        return effects, Crash(error), loop
    if now - first > patience:
        return effects, Exit(NO_ANSWER, "", _warn("checks of %s never started: queued since %s"
                                                  % (opts.pr, first))), loop
    return effects, None, loop


def _mismatch_wait(reading, loop):
    """The wait on a head still not the expected one."""
    now, opts = reading.now, reading.opts
    first, effects = _first_sighting(reading.marks.head, "head", opts.want, now)
    if now - first >= opts.head_wait:
        return effects, Exit(NO_ANSWER, "", _warn("%s still reports head %s, not the expected %s, "
                                                  "%d s after it was first seen differing"
                                                  % (opts.pr, reading.obs.head, opts.want, now - first))), loop
    return effects, None, loop


def _no_run_wait(reading, loop):
    """The wait on a head with no CI run; the Loop holds the first sighting."""
    head, now = reading.obs.head, reading.now
    effects = ()
    if loop.none_head != head:
        first, effects = _first_sighting(reading.marks.none, "none", head, now)
        loop = replace(loop, none_head=head, first_none=first)
    if now - loop.first_none >= reading.opts.no_run_wait:
        return effects, Exit(NO_ANSWER, "", _warn("no CI run for %s" % head)), loop
    return effects, None, loop


def _open_slice(reading, loop):
    """Ends no poll: the Loop holds the slice end from here on."""
    if loop.slice_end is None:
        loop = replace(loop, slice_end=reading.now + reading.opts.span)
    return (), None, loop


def _slice_wait(reading, loop):
    """The wait of a poll that holds no deadline."""
    return (), _slice_outcome(loop, reading.now, reading.opts), loop


def _open_deadline(obs, marks, now, opts):
    """The marks to write, then the Exit that refuses a deadline or else None with the Loop fields that hold it."""
    key = opts.want or obs.head
    inherited = marks.deadline is not None
    effects = ()
    if inherited:
        deadline = decimal(marks.deadline.rstrip("\n"))
        if deadline is None:
            return effects, Exit(NO_ANSWER, "", _warn("deadline file %s is unreadable or not a non-negative "
                                                      "whole number" % marks.deadline_path)), None
    elif obs.draft:
        return effects, Exit(NO_ANSWER, "", _warn("%s is a draft; mark it ready before waiting on its checks"
                                                  % opts.pr)), None
    else:
        deadline = str(now + opts.total)
        effects = (Record("deadline", key, deadline),)
    return effects, None, {"deadline": deadline, "key": key, "inherited": inherited}


def _slice_outcome(loop, now, opts):
    left = loop.slice_end - now
    if left <= 0:
        return Exit(3)
    interval = opts.ci_poll or opts.poll
    try:
        return Sleep(str(left) if float(interval) > left else interval)
    except ValueError:
        return Sleep(interval)


def _deadline_wait(loop, now, opts):
    """The outcome of a poll of pending checks, once the deadline is held."""
    if now >= int(loop.deadline):
        if loop.inherited:
            return Exit(NO_ANSWER, "", _warn("checks of %s still pending past the deadline recorded for %s"
                                             % (opts.pr, loop.key)))
        return Exit(3)
    return _slice_outcome(loop, now, opts)


def _deadline_poll(reading, loop):
    """The wait on pending checks; the Loop holds the deadline."""
    effects = ()
    if not loop.deadline:
        effects, outcome, found = _open_deadline(reading.obs, reading.marks, reading.now, reading.opts)
        if outcome:
            return effects, outcome, loop
        loop = replace(loop, **found)
    return effects, _deadline_wait(loop, reading.now, reading.opts), loop


def _early_decision(reading, cleared, loop):
    """The Decision for a conflicting pull request or a head with no checks, else None."""
    obs, opts = reading.obs, reading.opts
    state = obs.state
    if state in ("none", "skipped") and obs.mergeable is False:
        return Decision(
            Exit(NO_ANSWER, "", _warn("%s conflicts with its base branch; no workflow will start until it is rebased"
                                      % opts.pr)), (), loop)
    mismatched = bool(opts.want and obs.head != opts.want)
    matched = () if mismatched else cleared
    if state == "none" and opts.on_pr == "0" and not mismatched:
        return Decision(Exit(0, "", _warn("%s has no checks and VERI_CI_ON_PR=0 says none will come" % opts.pr)),
                        matched, loop)
    if state == "none" and not opts.explicit:
        if obs.no_workflow is None:
            return Decision(Need("workflow"), (), loop)
        if obs.no_workflow:
            return Decision(
                Exit(0, "", _warn("%s has no checks and no workflow triggers on pull_request; no check will come"
                                  % opts.pr)), cleared, loop)
    return None


def _settled_answer(obs, opts):
    """The marks to drop and the Exit of a settled state, else no marks and None."""
    if obs.state == "green":
        return (), Exit(0)
    if obs.state == "red":
        return (), Exit(1, obs.failed + "\n" if obs.failed else "")
    if obs.state == CANCELLED:
        return (), Exit(NO_ANSWER, "", _warn("checks of %s were cancelled: %s" % (opts.pr, obs.failed)))
    if obs.state == "unstarted":
        dropped = tuple(Remove(kind, opts.want or obs.head) for kind in ("deadline", "queued"))
        return dropped, Exit(NO_ANSWER, "", _warn("checks of %s were never started by GitHub: %s: %s"
                                                  % (opts.pr, obs.failed, obs.message)))
    return (), None


def decide(obs, marks, now, loop, opts):
    mismatched = bool(opts.want and obs.head != opts.want)
    cleared = (Remove("head", opts.want),) if opts.want and marks.head is not None else ()
    matched = () if mismatched else cleared
    reading = Reading(obs, marks, now, opts)
    early = _early_decision(reading, cleared, loop)
    if early:
        return early
    none = obs.state == "none"
    effects = ([] if none else [Remove("none", obs.head)]) + list(matched)

    def done(outcome):
        return Decision(outcome, tuple(effects), loop)

    written, outcome = ((), None) if mismatched else _settled_answer(obs, opts)
    effects.extend(written)
    if outcome:
        return done(outcome)
    if now is None:
        return Decision(Need("now"), (), loop)
    waits = [_mismatch_wait] if mismatched else []
    if none and obs.mergeable:
        waits.append(_no_run_wait)
    waits.append(_open_slice)
    if obs.queued and not mismatched:
        waits.append(_queued_wait)
    waits.append(_slice_wait if mismatched or obs.queued else _deadline_poll)
    for wait in waits:
        written, outcome, loop = wait(reading, loop)
        effects.extend(written)
        if outcome:
            break
    return done(outcome)
