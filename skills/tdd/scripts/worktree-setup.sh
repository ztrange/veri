#!/bin/sh
# worktree-setup.sh — run the target repo's setup command (`setup` of `[commands]` in veri.toml, else the CLAUDE.md `veri: setup: <cmd>` line, both read at the run's recorded branch base) once per distinct command in the run worktree (re-run when the command differs from the one the marker records): a shim over veri/worktree_setup.py.
#
# Usage:   worktree-setup.sh <n>   (run from inside the worktree)
# Exit:    0 setup ran; 1 the command failed; 2 bad arguments or an unreadable file; 3 no setup command or this one already done
. "$(dirname "$0")/lib/shim-python.sh"
exec "$py" "$(dirname "$0")/veri/worktree_setup.py" "$@"
