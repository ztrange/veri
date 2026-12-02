#!/bin/sh
# deny-ask-user.sh — the PreToolUse hook that denies AskUserQuestion: a shim over veri/deny_ask_user.py.
#
# usage: deny-ask-user.sh < <PreToolUse hook payload>
# Exit:    2 the call is denied, the reason on stderr
. "$(dirname "$0")/lib/shim-python.sh"
exec "$py" "$(dirname "$0")/veri/deny_ask_user.py" "$@"
