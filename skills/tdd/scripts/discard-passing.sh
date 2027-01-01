#!/bin/sh
# discard-passing.sh — a plain step's PASSES test past verify-pin: a shim over veri/discard_passing.py.
#
# Usage:   discard-passing.sh <n>
# Exit:    0 each changed test file is as HEAD holds it and either the open step is ticked retired in a commit of the ledger alone, or,
#          the first time for that step when fails-at-base.sh exited 0, an ⟦early-code⟧ step is committed before it and
#          "early-code step inserted" printed, the step left open; 1 a changed path outside .tdd/ is no test file (each named, nothing
#          changed); 2 verify-pin has not passed or skipped the test, or .tdd/fails-at-base.record does not name the open step
#          (nothing changed either way), bad arguments (a usage line), or git refused; else add-ledger-step.sh's code for the
#          insertion or tick-ledger.sh's for the tick
. "$(dirname "$0")/lib/shim-python.sh"
exec "$py" "$(dirname "$0")/veri/discard_passing.py" "$@"
