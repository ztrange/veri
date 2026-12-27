#!/bin/sh
# legacy-functions.sh — read the develop-legacy leaf's report in .tdd/develop-legacy.out: a shim over veri/legacy_functions.py.
#
# usage: legacy-functions.sh <n>
#
# exit:    0 the report was read · 3 it names no legacy function · 2 no answer: the report cannot be read, or bad arguments (a usage line)
. "$(dirname "$0")/lib/shim-python.sh"
exec "$py" "$(dirname "$0")/veri/legacy_functions.py" "$@"
