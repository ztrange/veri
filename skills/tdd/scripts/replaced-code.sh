#!/bin/sh
# replaced-code.sh — print the pull request's `## Replaced code` section: a shim over veri/replaced_code.py.
#
# usage: replaced-code.sh <n>
#
# exit:    0 the section printed · 3 no seam,surround step in the ledger, nothing printed · 2 no answer: the ledger or git cannot be read, or bad arguments (a usage line)
. "$(dirname "$0")/lib/shim-python.sh"
exec "$py" "$(dirname "$0")/veri/replaced_code.py" "$@"
