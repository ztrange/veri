#!/bin/sh
# delete-run-records.sh — delete a merged run's records from origin: a shim over veri/delete_run_records.py.
#
# usage: delete-run-records.sh <worktree> <branch>
# Exit:    2 a missing argument
. "$(dirname "$0")/lib/shim-python.sh"
exec "$py" "$(dirname "$0")/veri/delete_run_records.py" "$@"
