#!/bin/sh
# role-state.sh — the dev session's own state file: a shim over veri/role_state_cli.py.
#
# Usage:   role-state.sh dev [--lane <lane>] set <n|lane|auto|ended-since-groom> <value>
#                       | add <decision|message|override|timed-n> <text>
#                       | drop <decision|message|override|timed-n> <id> | show | recovered
#          role-state.sh pm set max <n> | pm show     (the pm role: records the max; prints the file)
#          set n also writes the lane's test budget entry (VERI_TEST_BUDGET_DIR, need max(N, live conductors) x
#          VERI_CONDUCTOR_TEST_WORKERS, VERI_TEST_BUDGET_TTL) and prints N, the needs, C and the T it leaves;
#          set n auto writes C as the need and prints the target floor((T - W_other)/d) and its queue cap instead.
#          n takes a whole number or auto (unrelated to the auto field, on/off); timed-n refuses auto
# Exit:    0 written or shown; 2 bad arguments (a role other than dev and pm included)
. "$(dirname "$0")/lib/shim-python.sh"
exec "$py" "$(dirname "$0")/veri/role_state_cli.py" "$@"
