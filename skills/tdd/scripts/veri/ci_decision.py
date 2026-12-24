"""What a pull request head's CI state means for wait-ci.sh: values in, a decision out, no I/O.

`decide(observation, marks, now, loop, options)` maps one answered read of the head, the marks kept on disk for
it, the clock (None until a `Need("now")` asks for it) and what earlier polls of this call carried (`Loop`) to a
`Decision`: the marks to write or remove,
then the outcome (`Exit`, `Sleep`, a `Need` to answer first, or a `Crash`) and the `Loop` for the next poll.
Reading GitHub, the marks and the clock, and sleeping, are wait_ci's and ci_marks's."""
import re
from dataclasses import dataclass, replace

RETRY_CAP = 60
UNREAD_LIMIT = 3
NO_ANSWER = 2
CANCELLED = "cancelled"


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
    """One read of the head that answered: <state> is none, skipped, pending, green, red or cancelled (the only
    non-passing checks are cancelled ones); <state> is None, and this no answer, when the check read failed.
    <failed> is the comma-joined names of the non-passing check runs of a red or cancelled state, else empty, and
    <cancelled> the cancelled check runs of a cancelled state, else empty.
    <no_workflow> is None until the probe for a pull_request workflow was made."""
    state: str
    head: str
    failed: str = ""
    queued: bool = False
    mergeable: object = None
    draft: bool = False
    no_workflow: object = None
    cancelled: tuple = ()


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


def _queued_wait(key, marks, now, opts):
    """The marks to write, and the outcome that ends the wait on checks still queued, else None."""
    first, effects = _first_sighting(marks.queued, "queued", key, now)
    try:
        patience = int(opts.queue_wait)
    except ValueError as error:
        return effects, Crash(error)
    if now - first > patience:
        return effects, Exit(NO_ANSWER, "", _warn("checks of %s never started: queued since %s"
                                                  % (opts.pr, first)))
    return effects, None


def _mismatch_wait(head, marks, now, opts):
    """The marks to write, and the outcome that ends the wait on a head still not the expected one, else None."""
    first, effects = _first_sighting(marks.head, "head", opts.want, now)
    if now - first >= opts.head_wait:
        return effects, Exit(NO_ANSWER, "", _warn("%s still reports head %s, not the expected %s, "
                                                  "%d s after it was first seen differing"
                                                  % (opts.pr, head, opts.want, now - first)))
    return effects, None


def _no_run_wait(head, marks, now, loop, opts):
    """The marks to write, the outcome that ends the wait on a head with no CI run, else None, and the Loop that
    holds the first sighting."""
    effects = ()
    if loop.none_head != head:
        first, effects = _first_sighting(marks.none, "none", head, now)
        loop = replace(loop, none_head=head, first_none=first)
    if now - loop.first_none >= opts.no_run_wait:
        return effects, Exit(NO_ANSWER, "", _warn("no CI run for %s" % head)), loop
    return effects, None, loop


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


def _deadline_wait(loop, now, opts):
    """The outcome of a poll of pending checks, once the deadline is held."""
    if now >= int(loop.deadline):
        if loop.inherited:
            return Exit(NO_ANSWER, "", _warn("checks of %s still pending past the deadline recorded for %s"
                                             % (opts.pr, loop.key)))
        return Exit(3)
    return Exit(3) if now >= loop.slice_end else Sleep(opts.ci_poll or opts.poll)


def _deadline_poll(obs, marks, now, loop, opts):
    """The marks to write, the outcome of a poll of pending checks, and the Loop that holds the deadline."""
    effects = ()
    if not loop.deadline:
        effects, outcome, found = _open_deadline(obs, marks, now, opts)
        if outcome:
            return effects, outcome, loop
        loop = replace(loop, **found)
    return effects, _deadline_wait(loop, now, opts), loop


def decide(obs, marks, now, loop, opts):
    state, head = obs.state, obs.head
    if state in ("none", "skipped") and obs.mergeable is False:
        return Decision(
            Exit(NO_ANSWER, "", _warn("%s conflicts with its base branch; no workflow will start until it is rebased"
                                      % opts.pr)), (), loop)
    mismatched = bool(opts.want and head != opts.want)
    cleared = (Remove("head", opts.want),) if opts.want and marks.head is not None else ()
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
    none = state == "none"
    effects = ([] if none else [Remove("none", head)]) + list(matched)
    if state == "skipped" or mismatched:
        state = "pending"

    def done(outcome):
        return Decision(outcome, tuple(effects), loop)

    if state == "green":
        return done(Exit(0))
    if state == "red":
        return done(Exit(1, obs.failed + "\n" if obs.failed else ""))
    if state == CANCELLED:
        return done(Exit(NO_ANSWER, "", _warn("checks of %s were cancelled: %s" % (opts.pr, obs.failed))))
    if now is None:
        return Decision(Need("now"), (), loop)
    if mismatched:
        head_effects, outcome = _mismatch_wait(head, marks, now, opts)
        effects.extend(head_effects)
        if outcome:
            return done(outcome)
    if none and obs.mergeable:
        none_effects, outcome, loop = _no_run_wait(head, marks, now, loop, opts)
        effects.extend(none_effects)
        if outcome:
            return done(outcome)
    if loop.slice_end is None:
        loop = replace(loop, slice_end=now + opts.span)
    if obs.queued and not mismatched:
        queued_effects, outcome = _queued_wait(opts.want or head, marks, now, opts)
        effects.extend(queued_effects)
        if outcome:
            return done(outcome)
    if mismatched or obs.queued:
        return done(Exit(3) if now >= loop.slice_end else Sleep(opts.ci_poll or opts.poll))
    deadline_effects, outcome, loop = _deadline_poll(obs, marks, now, loop, opts)
    effects.extend(deadline_effects)
    return done(outcome)
