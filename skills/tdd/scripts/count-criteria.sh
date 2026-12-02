#!/bin/sh
# count-criteria.sh — print the number of acceptance-criteria checkboxes in a body: a shim over veri/count_criteria.py.
#
# Usage:   count-criteria.sh <body-file>
# Exit:    0 four or fewer; 1 more than four; 2 bad arguments
. "$(dirname "$0")/lib/shim-python.sh"
exec "$py" "$(dirname "$0")/veri/count_criteria.py" "$@"
