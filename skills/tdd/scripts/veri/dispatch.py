"""dispatch.sh's computations, run in-process."""
if __name__ == "__main__": __import__("runpy").run_path(__import__("sys").path[0] + "/pycache_prefix.py")
# os, subprocess, event_log, github, paths, layout and budget_entries are test seams: tests reach them through dispatch
# (dispatch.layout, dispatch.github, ...) though the code reading them lives in dispatch_reads and dispatch_live.
import os
import subprocess
import sys
import time

import budget_entries
import dispatch_reads
import event_log
import github
import paths
import role_state
import run_dir as layout
import tunables
import watch_runs
from dispatch_advice import LOWERED_LINE, lowered, stretched  # noqa: F401
from dispatch_exits import exits, logged_runs, reported
from dispatch_live import World, lane, launch, now, occupants, release_ready_parks, restart_pending, run_dir, state_file
from dispatch_reads import (
    PR_URL,
    TRANSIENT_RETRY_BOUND,
    RateLimitPersists,
    answered,
    comment_bodies,
    exit_line,
    head_issue,
    issue_paths,
    issue_states,
    last_comment,
    launchable,
    overlap,
    overlap_poll,
    owner_repo,
    parked_issues,
    parse_args,
    pr_state,
    prioritize,
    queued_merges,
    run_pr_paths,
    run_prs,
    say,
    target_repo,
    transient,
)

USAGE = ("usage: dispatch.sh [--target <N>]  (N a whole number >= 0; --target 0 holds dispatch: keeps watching and "
         "reporting exits, launches nothing; with no --target, N and the launch order come from .tdd/role-dev.state in "
         "the main working tree (.tdd/role-dev-<lane>.state under a VERI_LABEL of ready-for-agent:<lane>): its last n= "
         "line (a whole number, or auto: floor((T - W_other)/d), at least 1, at most live + the launchable queue), "
         "overridden by an unexpired timed-n line, and each override line pulls the issue it names to the front; "
         "exit 2 if that file is unreadable, has no n= line, or has a malformed n=, timed-n or override line; "
         "at its first poll, then at most once per VERI_RELEASE_PARKS_INTERVAL seconds (default 300), it releases, as "
         "release-issue.sh does, each parked issue whose Blocked by: issues have all closed; a transient queue-read "
         "failure is retried until VERI_DISPATCH_TRANSIENT_BOUND seconds (default 300) of consecutive failed reads, "
         "any other failed queue read, save a rate limit, exits 2)")


solvable_issues = watch_runs.solvable_issues
wait = watch_runs.wait
live_conductors = watch_runs.live_conductors


clock = time.time


# The overlap reads one dispatch process has made, emptied as main() starts: issue bodies per issue,
# PR diffs per (PR url, head sha), and the open run draft PRs with the time they were listed.
_reads = {}


# The names a test patches here (last_comment, clock, _reads, ...) are looked up in this namespace by the moved reads.
dispatch_reads.bind(globals())


def stall_window():
    return tunables.get("VERI_DISPATCH_STALL")


class State:
    """What one poll hands the next: the target, the last launch, the runs under watch and why, the queued merges,
    the rate-limit pause, the skips already printed, when each silent exit was first seen, and when the queue was
    last found with nothing launchable."""

    def __init__(self, target, follows_role_state=False):
        self.target = target
        self.follows_role_state = follows_role_state  # re-read the target from the role state file each poll
        self.auto = False  # the role state's N is `auto`: the target follows what T has left (PRD 036.6)
        self.previous = None  # the last issue launched
        self.logged = None  # the runs dispatch.log names after the mark, folded into seen at the first poll
        self.seen = []  # the runs under watch: live, absent or pending
        self.absent = []  # gone with no worktree and no conductor process, for one poll so far
        self.pending = []  # gone but not yet reportable: in preflight, restarting, or a silent exit under 30 s
        self.merges = []  # the PR urls of the queued merges running at the last poll
        self.resume_at = 0  # no queue read before this clock() time: a rate limit's reset
        self.failing_since = None
        self.reported = set()  # the (issue, path, PR url) skips already printed
        self.missing = {}  # issue: the clock() time its silent exit was first seen
        self.holding = []  # the runs this poll holds for a silent-exit decision: never called stalled meanwhile
        self.held_at = None  # the clock() time the queue last had nothing launchable
        self.conductors = {}  # issue: the conductor identity last seen while the run was live
        self.parks_released_at = None  # the clock() time of the last release of ready parks; None before the first
        self.parks_held = set()  # the parks a release found claimed by another lane: never retried in this process


def _merge_failed(state, world):
    """merge-failed <url> for a queued merge that ended with its PR neither merged nor unresolved."""
    running = world.queued_merges()
    for pr_url in state.merges:
        if pr_url not in running and world.merge_state(pr_url) not in ("MERGED", "UNRESOLVED"):
            world.say(f"merge-failed {pr_url}\n")
            return 0
    state.merges = running
    return None


def _role_state_target(state, world):
    """The target from the role state file: its last n= line, unless an unexpired timed-n line overrides it; an n=auto
    line leaves state.auto set, the target then set by step from T (auto_target)."""
    lines = role_state.State(world.role_state())
    try:
        target = lines.last_n()
        for value, expiry in lines.timed_ns():
            if world.clock() < expiry:
                target = value
    except role_state.Malformed as why:
        said = {"n-missing": "no n= line",
                "n": f"malformed n line: {why.line}"}.get(why.kind, f"malformed {why.kind} line: {why.line}")
        world.complain(f"dispatch.sh: {said} in {world.role_state_file()}\n")
        return 2
    state.auto = target == role_state.AUTO_N
    if not state.auto:
        state.target = target
    return None


def auto_target(t, w_other, d, cap=None):
    """An `auto` lane's target (PRD 036.6 D20): floor((T - W_other) / d), at most <cap> (live + the launchable queue)
    when one is given, and at least 1 either way, since a target of 0 would hold dispatch."""
    target = (t - w_other) // d
    return max(1, target if cap is None else min(target, cap))


def _stalled(state, world):
    """stalled <n> for the first seen run silent for the stall window whose issue is not closed, save a run held for
    a silent-exit decision: its exit is the answer, and a stalled line would end the call before the hold does."""
    stall = int(stall_window())
    states = None
    for issue in state.seen:
        if issue in state.holding:
            continue
        last = world.last_activity(issue)
        if last is not None and world.clock() - max(last, state.started_at) >= stall:
            if states is None:
                try:
                    states = world.issue_states(state.seen)
                except watch_runs.QueueUnreadable as failure:
                    world.complain(str(failure))
                    return 2
            if states.get(issue) == "CLOSED":
                continue
            world.say(f"stalled {issue}\n")
            return 0
    return None


# The .tdd/dispatch-notified line the queue-blocked rule owns: the last line it printed, so a restarted dispatch.sh
# prints it again only for a different set of blocking PRs. A new line is a closing line: it ends the watch (exit 0),
# since vdev reads advice only when a closing line ends it,
# and a fully blocked queue with no live run ends no other way. It names only the PRs an overlap skip found: an issue
# skipped because its run worktree is occupied (#5027) blocks on no PR, so a queue every issue of which is occupied
# prints no queue-blocked line and keeps watching, retrying the launch at most once per VERI_DISPATCH_OVERLAP_POLL.
BLOCKED_LINE = "queue-blocked "


def _restarting(world, live):
    """The run worktrees whose conductor restart is in flight: not live, yet not gone."""
    return {i for i in world.run_worktrees() if i not in live and world.restarting(i)}


def _unoccupied(issue, reported, world):
    """Whether no process but dispatch's own or the Virtualization framework's VM works inside <issue>'s run worktree;
    a skip prints one line naming the issue and each occupying `<pid> <command>`, or the failed occupancy check, once
    per skip in <reported>."""
    pids = world.occupants(issue)
    if pids == []:
        return True
    skip = (issue, "occupancy check failed" if pids is None else "occupied by pid " + " ".join(pids))
    if skip not in reported:
        reported.add(skip)
        world.say(f"skip {skip[0]} {skip[1]}\n")
    return False


def _queue_unreadable(failure, state, world, live):
    """The exit code a failed queue read ends the watch with, None to keep watching: a first rate limit pauses queue
    reads until its reset, a failure with a message is 2, and a silent one with no run live or pending is
    queue-empty."""
    if failure.kind == "rate-limit" and not isinstance(failure, RateLimitPersists):
        reset = world.rate_limit_reset()
        if reset is None:
            pause = int(overlap_poll())
            world.complain(f"dispatch.sh: the queue read is rate-limited and its reset time could not be read; "
                           f"reading the queue again in {pause} seconds\n")
            reset = world.clock() + pause
        state.resume_at = reset
    elif str(failure):
        world.complain(str(failure))
        return 2
    elif not live and not state.pending and not _restarting(world, live):
        world.say("queue-empty\n")
        return 3
    return None


def _read_queue(state, world, live):
    """The queue and None; on a failed read, None and the exit code it ends the watch with, itself None while a
    transient failure is within its bound or the watch keeps going. The bound times consecutive polls whose read
    failed: a poll that reads no queue restarts it."""
    try:
        queue = world.solvable()
    except watch_runs.QueueUnreadable as failure:
        if failure.kind == "transient":
            if state.failing_since is None:
                state.failing_since = world.clock()
            if world.clock() - state.failing_since < int(tunables.get("VERI_DISPATCH_TRANSIENT_BOUND")):
                return None, None
        else:
            state.failing_since = None
        return None, _queue_unreadable(failure, state, world, live)
    state.failing_since = None
    return queue, None


def _free_issues(queue, state, world, live):
    """The open run PRs' paths with <queue>'s free issues in launch order, and None; on a failed read, None and the exit
    code it ends the watch with, itself None while the watch keeps going."""
    try:
        changed = world.run_pr_paths()
        free = [issue for issue in queue
                if launchable(issue, changed, state.reported, world) and _unoccupied(issue, state.reported, world)]
        return (changed, prioritize(free, world.role_state())), None
    except role_state.Malformed as why:
        world.complain(f"dispatch.sh: malformed override line in {world.role_state_file()}: {why.line}\n")
        return None, 2
    except watch_runs.QueueUnreadable as failure:
        return None, _queue_unreadable(failure, state, world, live)


def _launch_into_a_free_slot(state, world, live):
    """Launch the first launchable issue while fewer than the target runs hold a slot and nothing pauses launching."""
    ledger = state.previous and world.has_ledger(state.previous)
    held = len(live) + len(state.pending)
    if held < state.target:
        held = len(live) + len(set(state.pending) | _restarting(world, live))
    if not (held < state.target and (state.previous is None or ledger)
            and world.clock() >= state.resume_at
            and (state.held_at is None or world.clock() - state.held_at >= int(overlap_poll()))):
        state.failing_since = None
        return None
    queue, code = _read_queue(state, world, live)
    if queue is None:
        return code
    chosen, code = _free_issues(queue, state, world, live)
    if chosen is None:
        return code
    changed, free = chosen
    if state.auto:
        state.target = max(1, min(state.target, len(live) + len(free)))
    state.held_at = world.clock() if not free and (queue or live) else None
    blocking = sorted({found[1] for issue in queue if (found := world.overlap(issue, changed))})
    if blocking and not free and not live and not state.pending:
        line = BLOCKED_LINE + " ".join(blocking)
        lines = world.notified()
        if line not in lines:
            world.record_notified([kept for kept in lines if not kept.startswith(BLOCKED_LINE)] + [line])
            world.say(line + "\n")
            return 0
    if free and held < state.target:
        state.previous = free[0]
        world.launch(state.previous)
    return None


# The .tdd/dispatch-notified lines this rule owns: the live waiter entries counted at the last polls, oldest first, and
# the mark that the queueing line was printed for the queue those counts track. Every other line is another notice's.
QUEUE_LINE = "queue "
QUEUE_NOTIFIED = "queue-notified"


def queue_polls():
    """VERI_QUEUE_POLLS: how many polls' waiter counts the queueing rule reads;
    main refuses a bad one before any poll."""
    return int(tunables.get("VERI_QUEUE_POLLS", unless_empty=True))


def _queueing(state, world):
    """queueing <k> waiting for T=<t>, <w> workers in use: ... when the last polls' waiter counts are each above 0 and
    the newest exceeds the oldest (PRD 036.9), once per queue: not again until a poll counts no waiter. Advice only:
    it runs after the poll's launch decision and changes nothing that decision used."""
    waiting = world.waiting()
    polls = queue_polls()
    lines = world.notified()
    kept = next((line for line in lines if line.startswith(QUEUE_LINE)), "")
    counts = ([int(word) for word in kept.split()[1:] if word.isdigit()] + [waiting])[-polls:]
    notified = QUEUE_NOTIFIED in lines and waiting > 0
    growing = len(counts) == polls and min(counts) > 0 and counts[-1] > counts[0]
    others = [line for line in lines if not line.startswith(QUEUE_LINE) and line != QUEUE_NOTIFIED]
    queue = [QUEUE_LINE + " ".join(str(count) for count in counts)]
    world.record_notified(others + queue + ([QUEUE_NOTIFIED] if notified or growing else []))
    if growing and not notified:
        total, in_use = world.test_budget()
        world.say(f"queueing {waiting} waiting for T={total}, {in_use} workers in use: "
                  "a lower N would shorten the wait\n")


def _release_ready_parks(state, world):
    """Releases the parks whose blockers have all closed, so none waits on an agent step: at the first poll, then at
    most once per VERI_RELEASE_PARKS_INTERVAL seconds, since each release costs gh calls (1 + 3 per park) and dispatch
    polls every few seconds. A release that exits non-zero prints its one stderr line and is retried at the next
    release, save one another lane's claim refused: that park is held, never retried in this process, its line
    printed once."""
    if state.parks_released_at is not None and world.clock() - state.parks_released_at < release_parks_interval():
        return
    state.parks_released_at = world.clock()
    for issue, line, held in world.release_ready_parks(frozenset(state.parks_held)):
        if held:
            state.parks_held.add(issue)
        world.complain(line)


def release_parks_interval():
    return int(tunables.get("VERI_RELEASE_PARKS_INTERVAL", unless_empty=True))


def _budget_and_auto_target(state, world, live):
    """Write this poll's test budget, then set an `auto` lane's target from T."""
    d = int(tunables.get("VERI_CONDUCTOR_TEST_WORKERS"))
    # an auto lane's need is C: a need of N x d would make T = N x d, and N, read back from T, would never grow
    world.write_test_budget(world.capacity() if state.auto else max(state.target, len(live)) * d)
    if state.auto:
        state.target = auto_target(world.test_budget()[0], world.other_workers(), d)


def _note_live_runs(state, world, live):
    """Fold the logged runs into the watched ones at the first poll, and keep each live run's conductor identity."""
    if state.logged is None:
        # a run an earlier call already reported is neither watched nor called stalled
        state.logged = [issue for issue in logged_runs(world)
                        if issue not in state.seen and not reported(issue, world)]
        state.seen += state.logged
    state.logged = [issue for issue in state.logged if issue not in live]
    for issue in live:
        conductor = world.conductor_identity(issue)
        if conductor is not None:
            state.conductors[issue] = conductor


def _regroup_watched_runs(state, live):
    """Take the live runs out of the missing, absent and pending ones, and watch all three groups."""
    for issue in live:
        state.missing.pop(issue, None)
    state.absent = [issue for issue in state.absent if issue not in live]
    state.pending = [issue for issue in state.pending if issue not in live and issue not in state.absent]
    state.seen = live + state.absent + state.pending


def step(state, world):
    """One poll: (state, exit code), the code None while dispatch keeps watching. Each line is printed through
    world.say or world.complain as it is decided, so a later failure in the same poll never swallows it. A poll
    first releases the parks whose blockers have all closed, when its interval is due (_release_ready_parks)."""
    _release_ready_parks(state, world)
    live = world.live_runs()
    _note_live_runs(state, world, live)
    code = _merge_failed(state, world)
    if code is None:
        code = exits(state, world, live)
    if code is None and state.follows_role_state:
        code = _role_state_target(state, world)
    if code is None:
        _budget_and_auto_target(state, world, live)
        code = _stalled(state, world)
    if code is not None:
        return state, code
    _regroup_watched_runs(state, live)
    code = _launch_into_a_free_slot(state, world, live)
    if code is None:
        _queueing(state, world)
        stretched(state, world, live)
        lowered(state, world)
    return state, code


def _validated_target(argv, world):
    """The target <argv> asks for, 0 with no argument; None, the complaint made, when the role state file, an argument
    or a tunable is bad."""
    if not argv:
        path = world.unreadable_role_state()
        if path is not None:
            world.complain(f"dispatch.sh: cannot read {path}\n")
            return None
    target = parse_args(argv) if argv else 0
    if target is None:
        world.complain(USAGE + "\n")
        return None
    return target if _tunables_accepted(world) else None


def _tunables_accepted(world):
    """Whether each tunable dispatch refuses at launch holds a good value; the first bad one is complained of."""
    whole_seconds = "a whole number of seconds"
    for name, unless_empty, ascii_only, must_be in (
            ("VERI_DISPATCH_RETRY_SLEEP", False, False, whole_seconds),
            ("VERI_QUEUE_POLLS", True, False, "a whole number of at least 2"),
            ("VERI_DISPATCH_TRANSIENT_BOUND", False, False, whole_seconds),
            ("VERI_RELEASE_PARKS_INTERVAL", True, True, whole_seconds),
            ("VERI_CONDUCTOR_TEST_WORKERS", False, False, "a whole number of at least 1")):
        value = tunables.get(name, unless_empty=unless_empty)
        if not ((value.isascii() or not ascii_only) and tunables.parses(name, value)):
            world.complain(f"dispatch.sh: {name} must be {must_be}\n")
            return False
    return True


def main(argv, world=None):
    """dispatch.sh: watch, decide and launch until a closing line or exit code; None when <world> says stop."""
    world = World() if world is None else world
    target = _validated_target(argv, world)
    if target is None:
        return 2
    state = State(target, follows_role_state=not argv)
    state.started_at = world.clock()
    _reads.clear()
    while True:
        state, code = step(state, world)
        if code is not None:
            return code
        if not world.wait():
            return None

if __name__ == "__main__":
    import entry
    entry.run(main, sys.argv[1:])
