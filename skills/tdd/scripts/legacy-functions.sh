#!/bin/sh
# legacy-functions.sh — record the unwatched functions of the report in .tdd/develop-legacy.out: a shim over veri/legacy_functions.py.
#
# usage: legacy-functions.sh <n>
#
# exit:    0 a legacy function is recorded · 3 none is · 2 no answer: the report cannot be read, a break gets no answer, there is no all-tier command, the working tree is changed, or bad arguments (a usage line)
. "$(dirname "$0")/lib/shim-python.sh"
exec "$py" "$(dirname "$0")/veri/legacy_functions.py" "$@"
