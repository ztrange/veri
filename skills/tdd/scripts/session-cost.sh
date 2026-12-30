#!/bin/sh
# session-cost.sh — the Stop hook that records a session's cost: a shim over veri/session_cost.py.
#
# usage: session-cost.sh (the Stop hook payload on stdin)
# Exit:    0 always: one line appended to <veri home, as journal_files.veri_home() resolves it>/sessions/<session_id>.jsonl, none when the cost is unchanged (a null cost: and the turns) or nothing is priced, or none and one stderr line on any failure
. "$(dirname "$0")/lib/shim-python.sh"
exec "$py" "$(dirname "$0")/veri/session_cost.py" "$@"
