#!/bin/sh
# replan.sh — the re-plan budget check of a red revise's `IMPOSSIBLE`: a shim over veri/replan.py.
#
# Usage:   replan.sh left <n>
#          replan.sh phased-base <n> "<STEP>"
# Prints:  phased-base: the sha of the newest commit that changed .tdd/issue-<n>.md while the step carried no `⟂ <phase> done` mark
# Exit:    0 ok; 2 bad arguments (a usage line), or phased-base's step has no `⟦phases: …⟧` mark or is not in the ledger
. "$(dirname "$0")/lib/shim-python.sh"
exec "$py" "$(dirname "$0")/veri/replan.py" "$@"
