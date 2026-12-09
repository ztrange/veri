#!/bin/sh
# dispatch.sh — run the dev session's launch-and-wait loop: a shim over veri/dispatch.py.
#
# Usage:   dispatch.sh [--target <N>]   (N a whole number >= 0; --target 0 holds dispatch: keeps watching and reporting exits, launches nothing)
#
# No --target: N and the launch order come from .tdd/role-dev.state in the main working tree (.tdd/role-dev-<lane>.state
# under a VERI_LABEL of ready-for-agent:<lane>): its last n= line (a whole number, or auto: floor((T - W_other)/d), at
# least 1, at most live + the launchable queue), overridden by an unexpired timed-n line, and each override line pulls the issue it names to the front.
# Each poll writes the lane's test budget entry (VERI_TEST_BUDGET_DIR): need max(N, live conductors) x
# VERI_CONDUCTOR_TEST_WORKERS (C under n=auto), expiring after VERI_TEST_BUDGET_TTL seconds; the pytest leg narrows T to the needs.
# Closing lines (each ends the watch): done, bail, silent-exit, merge-failed, stalled, queue-empty (exit 3), and
# queue-blocked <pr-url>... (exit 0), printed once per set of blocking PRs when every solvable issue is skipped, at least
# one for overlap, and no run is live; it names only overlap PRs, so an all-occupied queue prints none and the watch goes
# on, as it does for a set .tdd/dispatch-notified already holds.
# Skips: skip <n> <path> <pr-url> (overlap), skip <n> occupied by pid <pid> <command>... (another process
# inside .tdd/wt/<n>, the Virtualization framework's VM excepted),
# skip <n> occupancy check failed (lsof gave no clean answer), each once per process.
# Exit:    2 bad arguments, or no --target and that role state file unreadable or an override line has fewer than 4 fields
. "$(dirname "$0")/lib/shim-python.sh"
exec "$py" "$(dirname "$0")/veri/dispatch.py" "$@"
