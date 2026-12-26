"""dispatch.sh's release of ready parks: when a poll asks for it and what it keeps of the answer."""
import tunables


def release_due_parks(state, world):
    """Releases the parks whose blockers have all closed, so none waits on an agent step: at the first poll, then at
    most once per VERI_RELEASE_PARKS_INTERVAL seconds, since a look costs gh calls (1 + about 3 per park, each a
    conditional read, so one whose answers are unchanged since this process's last look is not counted) and dispatch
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
