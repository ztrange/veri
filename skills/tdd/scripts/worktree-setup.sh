#!/bin/sh
# worktree-setup.sh — run the target repo's setup command (`setup` in veri.toml, else its `veri: setup: <cmd>` line) once per distinct command in the run worktree (re-run when the line differs from the one the marker records): a shim over veri/worktree_setup.py.
#
# Usage:   worktree-setup.sh <n>   (run from inside the worktree)
# Exit:    0 setup ran; 1 the command failed; 2 bad arguments or an unreadable file; 3 no setup command or this one already done
. "$(dirname "$0")/lib/shim-python.sh"
exec "$py" "$(dirname "$0")/veri/worktree_setup.py" "$@"
