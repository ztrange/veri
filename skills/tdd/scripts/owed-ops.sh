#!/bin/sh
# owed-ops.sh — replay, from a machine with full push rights, the operations a cloud session recorded owed. A shim over
# veri/owed_ops.py.
#
# A cloud session's GitHub proxy refuses ref deletes, so a refused one is recorded on its issue as a
# `veri-owed: <operation>` comment under the `veri-owed` label; drain replays each one no later
# `veri-owed-done: <operation>` comment answers. prune deletes origin's refs/veri/runs/* and refs/veri/attempts/*
# refs whose issue is closed.
#
# Usage: owed-ops.sh drain | prune | record <issue> <operation> [<message-file>]
# Exit:  0 all drained, or one or more refs pruned | 1 a replay failed | 2 bad arguments, no answer from gh, a
#        refused delete, or a cloud session | 3 prune found nothing to prune
. "$(dirname "$0")/lib/shim-python.sh"
exec "$py" "$(dirname "$0")/veri/owed_ops.py" "$@"
