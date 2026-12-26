#!/bin/sh
# copied-code.sh — the region's lines a ⟦replacement⟧ step's uncommitted change copied: a shim over
# veri/copied_code.py.
#
# usage: copied-code.sh <n>
# Exit:    1 each copied run printed, <path>:<first>-<last> then its lines; 2 bad arguments or no answer; 3 no run
. "$(dirname "$0")/lib/shim-python.sh"
exec "$py" "$(dirname "$0")/veri/copied_code.py" "$@"
