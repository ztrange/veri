#!/bin/sh
# owed-ops.sh — replay, from a machine with full push rights, the operations a cloud session recorded owed. A shim over
# veri/owed_ops.py.
#
# A cloud session's GitHub proxy refuses ref deletes, so a refused one is recorded on its issue as a
# `veri-owed: <operation>` comment under the `veri-owed` label; drain replays each one no later
# `veri-owed-done: <operation>` comment answers.
#
# Usage: owed-ops.sh drain
# Exit:  0 all drained | 1 a replay failed | 2 bad arguments, no answer from gh, or a cloud session
. "$(dirname "$0")/lib/shim-python.sh"
exec "$py" "$(dirname "$0")/veri/owed_ops.py" "$@"
