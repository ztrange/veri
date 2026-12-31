#!/bin/sh
# measure-health.sh — the codebase-health stage of the Draft PR step: a shim over veri/measure_health.py.
#
# Usage:   measure-health.sh <n>
# Exit:    0 measured or nothing to record, 2 bad arguments, 3 still measuring: call again
. "$(dirname "$0")/lib/shim-python.sh"
exec "$py" "$(dirname "$0")/veri/measure_health.py" "$@"
