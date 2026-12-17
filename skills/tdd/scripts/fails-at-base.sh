#!/bin/sh
# fails-at-base.sh — whether a case fails with the production files at the run's recorded branch base: a shim over
# veri/fails_at_base.py.
#
# Usage:   fails-at-base.sh <n> '<case-id>'
# Exit:    0 the case fails at the base (its run exited 1 to 125); 1 it passes there; 2 no answer (bad arguments, no
#          usable .tdd/issue-<n>-branch-base, or a run that exited 126 or above or was killed by a signal)
. "$(dirname "$0")/lib/shim-python.sh"
exec "$py" "$(dirname "$0")/veri/fails_at_base.py" "$@"
