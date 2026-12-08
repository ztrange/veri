#!/bin/sh
# pin-target.sh — name verify-pin's target, the step's own case, from its red report:
# a shim over veri/pin_target.py.
#
# usage: pin-target.sh <step-red-report>
# Exit:    0 the target printed
#          2 a missing or extra argument, an unreadable report, a report saying AGAINST_UNMODIFIED: FAILS,
#            or a report with no TARGET_TEST: line
. "$(dirname "$0")/lib/shim-python.sh"
exec "$py" "$(dirname "$0")/veri/pin_target.py" "$@"
