#!/bin/sh
# codebase-health.sh — measure the state of a repository: a shim over veri/codebase_health.py.
#
# usage: codebase-health.sh
# Exit:    0 one JSON object printed, 2 bad arguments, 3 no tracked .py file or root go.mod
. "$(dirname "$0")/lib/shim-python.sh"
exec "$py" "$(dirname "$0")/veri/codebase_health.py" "$@"
