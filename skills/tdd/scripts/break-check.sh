#!/bin/sh
# break-check.sh — apply a file of breaks, run a command against them, restore the files: a shim over veri/break_check.py.
#
# Usage:   break-check.sh <breaks-file> [<test file>…] -- <command…>
# Prints:  `<name>: caught|unpinned|no-answer|unchecked` per row, as soon as known, so not in row order.
# Runs:    each row's `case` (with no break, at most once a call); then, for rows unanswered, the files other
#          rows' `case` names, then the given <test file>s green with no break, quickest first (skipped when
#          there is no such file or no command to run one); then <command…>.
# Budget:  VERI_BREAK_CHECK_BUDGET whole seconds a call, default 1800; spent, rows unanswered are `unchecked`.
# Exit:    0 every row caught, 1 rows unpinned, 2 a row `no-answer` or `unchecked`, bad arguments, a budget
#          not a whole number >= 1, or the command red or over the time bound with no break applied
. "$(dirname "$0")/lib/shim-python.sh"
exec "$py" "$(dirname "$0")/veri/break_check.py" "$@"
