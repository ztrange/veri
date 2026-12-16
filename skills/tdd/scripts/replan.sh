#!/bin/sh
# replan.sh — the re-plan budget check of a red revise's `IMPOSSIBLE`: a shim over veri/replan.py.
#
# Usage:   replan.sh left <n>
# Exit:    2 bad arguments (a usage line)
. "$(dirname "$0")/lib/shim-python.sh"
exec "$py" "$(dirname "$0")/veri/replan.py" "$@"
