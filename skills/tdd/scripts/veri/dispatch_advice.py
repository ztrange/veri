"""dispatch.sh's advice rules: the `stretched`, `t-lowered` and `queueing` lines and the N lowering."""
import time

import role_state
import tunables

STRETCHED = "stretched "


def stretched(state, world, live):
    """stretched <issue> <tier> <seconds>s, idle <idle>s for the first `test-stretch` event of a live run whose run and
    tier .tdd/dispatch-notified does not hold yet, which it then holds (PRD 036.10): one warning per run and tier, not
    per test run. Advice only, like _queueing: it runs after the poll's launch decision and changes nothing."""
    lines = world.notified()
    for issue in live:
        for tier, seconds, idle in world.stretches(issue):
            key = f"{STRETCHED}{issue} {tier}"
            if key not in lines:
                world.record_notified(lines + [key])
                world.say(f"{key} {seconds}s, idle {idle}s\n")
                return


# The .tdd/dispatch-notified line the t-lowered rule owns: the time of the last lowering it reported.
LOWERED_LINE = "t-lowered "


def lowered(state, world):
    """t-lowered <old> <new> <cases> when the lowering on record is newer than the last reported (PRD 036.7 LO8),
    recording its time so a restarted dispatch.sh never prints it again. Advice only, like _queueing."""
    lowering = world.lowering()
    if lowering is None:
        return
    at, old, new, cases = lowering
    lines = world.notified()
    reported = [int(word) for line in lines if line.startswith(LOWERED_LINE)
                for word in line.split()[1:2] if word.isdigit()]
    if reported and reported[0] >= at:
        return
    lowered = None
    if old == FLOOR_T and state.follows_role_state and not state.auto:
        try:
            lowered = _lower_n(state, world, cases)
        except role_state.Malformed:
            return  # the next poll's role state read refuses the same line, exit 2: nothing is recorded meanwhile
    world.record_notified([line for line in lines if not line.startswith(LOWERED_LINE)] + [LOWERED_LINE + str(at)])
    world.say(f"t-lowered {old} {new} {cases}\n")
    if lowered is not None:
        world.say(f"n-lowered {lowered[0]} {lowered[1]} {cases}\n")


# T's floor, the leg's own: a lowering from it changes nothing, so dispatch lowers N instead (PRD 036.8 D22).
FLOOR_T = 2


def _lower_n(state, world, cases):
    """Lowers the role state's numeric N by 1, never below 1 (PRD 036.8): writes n=, drops every unexpired timed-n
    line so no earlier one takes over or raises N back, and adds a `veri (load)` message; (old, new), or None when N is
    already at most 1 or the last n= line is auto. Never raised back: only the human raises N."""
    old = state.target
    new = max(1, old - 1)
    if new >= old:
        return None
    lines = world.role_state()
    parsed = role_state.State(lines)
    if parsed.last_n() == role_state.AUTO_N:
        return None  # an unexpired timed-n over n=auto: an n= line would drop the lane's auto for good
    unexpired = [line for line, (_, expiry) in zip(parsed.items("timed-n"), parsed.timed_ns(), strict=True)
               if world.clock() < expiry]
    kept = [line for line in lines if line not in unexpired]
    stamp = time.strftime(role_state.STAMP, time.localtime(world.clock()))
    text = f"veri (load) lowered N from {old} to {new} after {cases} timed out with T at its floor of {FLOOR_T}"
    world.write_role_state(kept + [f"n={new}", role_state.item_line(kept, "message", text, stamp)])
    return old, new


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


def advise(state, world, live):
    """The poll's advice lines, after its launch decision: `queueing`, `stretched`, then `t-lowered`."""
    _queueing(state, world)
    stretched(state, world, live)
    lowered(state, world)
