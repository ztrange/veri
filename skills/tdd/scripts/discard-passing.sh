#!/bin/sh
# discard-passing.sh — a plain step's PASSES test past verify-pin: a shim over veri/discard_passing.py.
#
# Usage:   discard-passing.sh <n>
# Exit:    0 nothing done yet; 2 bad arguments (a usage line)
. "$(dirname "$0")/lib/shim-python.sh"
exec "$py" "$(dirname "$0")/veri/discard_passing.py" "$@"
