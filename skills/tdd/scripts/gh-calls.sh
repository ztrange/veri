#!/bin/sh
# gh-calls.sh — the operator's view of the GitHub calls veri noted: a shim over veri/gh_calls.py.
#
# Usage: gh-calls.sh [--minutes <n>]
# Exit:  0 printed | 2 a bad argument | 3 no call noted in that time
. "$(dirname "$0")/lib/shim-python.sh"
exec "$py" "$(dirname "$0")/veri/gh_calls.py" "$@"
