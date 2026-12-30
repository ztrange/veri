#!/bin/sh
# supervise.sh — launch one leaf under a heartbeat + hard-timeout watchdog: a shim over veri/supervise.py.
#
# This is the one choke point where stuck-detection policy lives (ADR-0002): every leaf is
# launched through here, never directly. The supervisor spawns the leaf in the background
# and watches it two ways:
#   * heartbeat — activity on the leaf's progress log within a window tells "slow but
#     working" from "hung". A leaf silent past the window is killed.
#   * hard timeout — a leaf that exceeds the time cap is killed even if still noisy.
# Both windows count only time the machine spent awake. The clock is Python's
# clock_gettime(CLOCK_UPTIME_RAW), else the monotonic clock (CLOCK_MONOTONIC): on macOS that is mach_absolute_time(), which does not advance while the
# Mac is asleep, and on Linux it is CLOCK_MONOTONIC, which does not advance while the machine
# is suspended. The wall clock (`time.time()`) keeps running through a suspend, so an hour with
# the lid closed would read as an hour of silence and kill a leaf that never hung — the
# heartbeat slides by whatever the wall clock moved across one poll beyond this clock, and the
# hard timeout is measured on this clock alone.
# The heartbeat is the leaf's; a `verdict-<phase>` supervision is the wrapper around a
# verifier leaf that is already supervised under its own name, so it keeps only the hard
# timeout and never kills for a silence that is the wrapper's rather than the verifier's
# (the reasoning is where `watched` is set in veri/launch_gates.py).
# A killed leaf is retried up to VERI_STUCK_RETRIES times (default 1) on a fresh attempt; if
# it still can't recover it is reported as `killed-stuck`, which the conductor turns into a
# clean bail — unless its log already holds the leaf's closing result record, in which case the
# kill landed on a finished process and the leaf's own outcome is reported instead.
# A `verdict-*` or `verify-*` launch killed at the hard timeout is retried with twice the original
# limit, exported to the retry as VERI_TIMEOUT and never more than twice. A first attempt, a
# developer leaf and a retry after a silence or idle kill keep the original limit.
# A kill and a rendered verdict can coexist because the watchdog's only sensor for
# "the leaf is done" is its `sh -c` wrapper's rc file, and the leaf's stream finishes before the
# wrapper writes `.tdd/<name>.rc` — so between the last line of output and that file
# landing there is a window in which a finished leaf is indistinguishable from a silent
# one, and a kill is not proof that no answer was obtained.
#
# usage: supervise.sh <name> <cmd> [args...]
#
# Each attempt's leaf is given VERI_LEAF_DEADLINE, the second on the awake clock at which that attempt's
# hard timeout ends it as reckoned at its start (a wait for the full-run lock moves the kill later, never
# the time given), or the earlier time this script was itself started with.
#
# A refused launch exits 2, writes one `launch-refused` event (name=, reason=) naming the leaf and
# starts no leaf. Causes: a run-leaf.sh launch whose prompt file is missing or empty, a run-leaf.sh
# launch with no prompt argument, VERI_STEP set but empty, an empty --step value, and a pending
# .tdd/stop of at-leaf or now.
#
# The leaf's combined stdout+stderr is captured to `.tdd/<name>.log` (the progress log the
# heartbeat watches) and echoed to this script's stdout on completion, so a verifier leaf
# can be piped straight into parse-verdict.sh.
#
# Status: exit 0 success · 1 leaf-failure · 2 killed-stuck, or a leaf that exited 2 itself.
# A one-line status (with the kill cause) is written to stderr, and the same code is recorded
# in the completion file `.tdd/<name>.exit` on every path — so a leaf launched detached can
# be waited on by polling that file instead of by reading this script's stdout. The one
# exception is a leaf that recorded a code in that file itself, as the verifier's launch
# wrapper does with `verify.sh`'s verdict code: the leaf's own record is the answer and is
# left alone.
#
# A kill while the last `tool_use` in the leaf's stream log has no `tool_result` appends that
# call to the kill cause (#4627): `; in-flight tool call <tool>: <command's first line, cut to
# 120 characters> (<secs>s)`, the seconds from the call's last `tool_progress` heartbeat (0
# with none), so a hung test run is named in the retry, the exit event and the bail.
#
# Three kinds of event are appended to the run's event log, `.tdd/events.jsonl` (ADR-0014):
# one `launch` — the leaf's name, the command behind it, the model it runs on
# (empty when the run chose none) and the attempt its name encodes — one `retry` per
# relaunch, carrying the cause the watchdog killed the previous attempt for, and one `exit`
# — the 0/1/2 status above, the kill cause when there is one, and how many wall seconds the
# last attempt took. `launch` and `exit` are written once per supervision, not once per
# attempt: a second one would read as a second leaf, and the relaunch is `retry`'s to
# report. A name leaf-role.sh cannot read leaves no line at all, rather than one whose actor
# and attempt were invented.
#
# Tunables (env): VERI_HEARTBEAT silence window secs (default 180) · VERI_TIMEOUT hard cap
# secs (default 900) · VERI_POLL poll interval secs (default 1) · VERI_STUCK_RETRIES extra
# attempts after the first when a leaf is killed-stuck (default 1) · VERI_KILL_POLL the grace
# loop's poll interval secs when a kill is sent, before escalating to KILL (default 0.1, an
# internal knob like VERI_POLL rather than one SKILL.md documents) · VERI_MODEL /
# VERI_MODEL_DEVELOPER / VERI_MODEL_VERIFIER / VERI_MODEL_REVISE / VERI_MODEL_REVISE_GREEN
# (revise-green only) the model this leaf's role
# runs on, resolved through leaf-model.sh and exported to the leaf as VERI_LEAF_MODEL (all
# unset by default: a first-try developer and every verifier run on sonnet, a redo leaf on
# opus).
. "$(dirname "$0")/lib/shim-python.sh"
exec "$py" "$(dirname "$0")/veri/supervise.py" "$@"
