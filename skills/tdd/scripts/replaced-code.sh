#!/bin/sh
# replaced-code.sh — print the pull request's `## Replaced code` section: a shim over veri/replaced_code.py.
#
# usage: replaced-code.sh <n>
#
# exit:    0 the section printed · 3 no seam,surround step in the ledger, nothing printed · 2 no answer: bad arguments (a usage line), an unreadable ledger,
#          a VERI_REPLACED_CODE_TIMEOUT not a whole number >= 1 (checked only with such a step) or a git that cannot
#          be started; a git that starts but fails leaves what it reads `unknown`, exit 0
. "$(dirname "$0")/lib/shim-python.sh"
exec "$py" "$(dirname "$0")/veri/replaced_code.py" "$@"
