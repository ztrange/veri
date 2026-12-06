"""dispatch.sh's exit rules: which seen runs left, and what is printed for each."""


EXITED = "exited "
# The .tdd/dispatch-notified line that bounds the runs read back from dispatch.log: how many of its launched lines
# came before the first call that kept it. Only the launches after the mark are watched, so an upgrade never reports
# (or calls vanished) a run launched, and maybe already reported, before the record of reported exits existed.
LOGGED_LINE = "logged "


def logged_runs(world):
    """The runs dispatch.log names after the mark, each once; with no mark yet, records one at the log's current
    length and answers []."""
    runs = world.launched_runs()
    lines = world.notified()
    marks = [int(word) for line in lines if line.startswith(LOGGED_LINE)
             for word in line.split()[1:2] if word.isdigit()]
    if not marks:
        world.record_notified(lines + [f"{LOGGED_LINE}{len(runs)}"])
        return []
    return list(dict.fromkeys(runs[marks[0]:]))


def reported(issue, world, conductor=None):
    """True when <issue>'s exit is already printed by the same conductor: its `exited <n> <k> [<conductor>]` line,
    <k> the log's launched-line count when the exit was printed, with no launch of it in dispatch.log since and, when
    <conductor> (the identity this call saw the run live under) is given, that line naming the same conductor. A
    relaunch or a new conductor (a hand resume, which logs no launch) supersedes it."""
    runs = world.launched_runs()
    return any(issue not in runs[int(words[2]):] and (conductor is None or words[3:] == [conductor])
               for words in map(str.split, world.notified())
               if len(words) in (3, 4) and f"{words[0]} " == EXITED and words[1] == issue and words[2].isdigit())


def _without_worktree(state, world, issue):
    """The vanish and absent rules for a seen run no longer live that left no worktree: 2 when it vanished."""
    if world.conductor_alive(issue):
        if issue in state.absent:
            state.absent.remove(issue)
        if issue not in state.pending:
            state.pending.append(issue)
        return None
    state.pending = [p for p in state.pending if p != issue]
    if issue in state.absent:
        world.wait()
        if world.has_worktree(issue):
            state.absent.remove(issue)
            state.pending.append(issue)
            return None
        world.complain(f"run {issue} vanished: no worktree left behind\n")
        return 2
    state.absent.append(issue)
    return None


def exits(state, world, live):
    """The vanish, restart, silent-exit and closing-line rules for each seen run no longer live."""
    state.holding = []
    for issue in state.seen:
        if issue in live:
            continue
        if issue in state.logged and not world.has_worktree(issue):
            continue  # read back from dispatch.log, never seen live by this call: released, cleaned or merged
        if not world.has_worktree(issue):
            if _without_worktree(state, world, issue) == 2:
                return 2
            continue
        if world.restarting(issue):
            if issue not in state.pending:
                state.pending.append(issue)
            continue
        if reported(issue, world, state.conductors.get(issue)):
            continue
        line = world.closing_line(issue)
        if line.startswith("silent-exit") and world.clock() - state.missing.setdefault(issue, world.clock()) < 30:
            if issue not in state.pending:
                state.pending.append(issue)
            state.holding.append(issue)
            continue
        kept = [line for line in world.notified() if not line.startswith(f"{EXITED}{issue} ")]
        conductor = state.conductors.get(issue) or world.conductor_identity(issue)
        world.record_notified(kept + [f"{EXITED}{issue} {len(world.launched_runs())}"
                                      + (f" {conductor}" if conductor else "")])
        world.say(line + "\n")
        return 0
    return None
