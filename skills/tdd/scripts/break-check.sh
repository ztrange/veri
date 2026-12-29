#!/bin/sh
# break-check.sh — apply a file of breaks, run a command against them, restore the files: a shim over veri/break_check.py.
#
# Usage:   break-check.sh <breaks-file> [<test file>…] -- <command…>
# Exit:    0 every row caught, 1 rows unpinned, 2 a row with no answer, bad arguments, or the command red with no break applied
. "$(dirname "$0")/lib/shim-python.sh"
exec "$py" "$(dirname "$0")/veri/break_check.py" "$@"
