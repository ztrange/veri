#!/bin/sh
# break-check.sh — apply a file of breaks, run a command against them, restore the files: a shim over veri/break_check.py.
#
# Usage:   break-check.sh <breaks-file> [<test file>…] -- <command…>
# Prints:  `<name>: caught|unpinned|no-answer|unchecked` per row, as soon as known, so not in row order.
# Runs:    each row's `case` (with no break, at most once a call); then <command…> once for each group of the
#          rows unanswered, no two rows of a group changing the same text: green, all `unpinned`, a single red
#          row `caught`; then the rows of the groups not green against the files other rows' `case` names and
#          the given <test file>s green with no break, quickest first, in such groups too, one row at a time
#          only for a group not green there (skipped when there is no such file or no command to run one);
#          then what is left of each group in halves, a set known red not run whole again.
# Budget:  whole seconds a call. VERI_LEAF_DEADLINE is what supervise.sh gives each attempt's leaf: the second
#          on its awake clock at which the attempt's hard timeout ends it. With it a whole number, the derived
#          budget is half the seconds left until it, rounded down, >= 1 and <= 1800. With it unset or not a whole
#          number, derived from the whole limit: a usable one is that of the leaf this runs in (VERI_TIMEOUT, else
#          the pin of the run VERI_ISSUE names), a whole number >= 1; half, rounded down, >= 1 and <= 1800.
#          With a derived budget: a set VERI_BREAK_CHECK_BUDGET at or below it is used as it is; a higher one
#          is cut to it, one stderr line naming both; unset, the derived one. With none: a set budget whatever
#          its size, else 1800. Spent, rows unanswered are `unchecked`.
# Exit:    0 every row caught, 1 rows unpinned, 2 a row `no-answer` or `unchecked`, bad arguments, a budget
#          not a whole number >= 1, or the command red or over the time bound with no break applied
. "$(dirname "$0")/lib/shim-python.sh"
exec "$py" "$(dirname "$0")/veri/break_check.py" "$@"
