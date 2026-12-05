#!/bin/sh
# session-cost.sh — the Stop hook that records a session's cost: a shim over veri/session_cost.py.
#
# usage: session-cost.sh (the Stop hook payload on stdin)
# Exit:    0 one line appended to <VERI_HOME|~/.veri>/sessions/<session_id>.jsonl; 2 no answer
. "$(dirname "$0")/lib/shim-python.sh"
exec "$py" "$(dirname "$0")/veri/session_cost.py" "$@"
