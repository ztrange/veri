#!/bin/sh
# pin-target.sh — name verify-pin's target: the step's own case, unless its red report says
# AGAINST_UNMODIFIED: FAILS: then the last red-missing report's case saying PASSES (#5042):
# a shim over veri/pin_target.py.
#
# usage: pin-target.sh <step-red-report> [<red-missing-report>…]
# Exit:    0 the target printed
#          2 a missing argument, an unreadable report, a failing step with no red-missing report
#            saying PASSES, or a chosen report with no TARGET_TEST: line
. "$(dirname "$0")/lib/shim-python.sh"
exec "$py" "$(dirname "$0")/veri/pin_target.py" "$@"
