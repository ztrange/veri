#!/bin/sh
# ledger-growth.sh — check a ledger's growth against the plan commit's: a shim over veri/ledger_growth.py.
#
# usage: ledger-growth.sh <plan-ledger-file> <ledger-file> | plan-sha <n> | record-existing <ledger-file>
#        | record-rewrite <pre-rewrite-ledger-file> <ledger-file> | reopen <ledger-file> <needle> <change>
#        plan-sha reads the git log on stdin, one "<sha> <subject>" line per commit.
#
# diff-leaf-deviation.sh is the sibling check on a diff-checked leaf's commits.
# plan-sha <n> prints the newest `plan: scope` or `plan: rewrite` commit naming `#<n>`, the baseline
# whose ledger is <plan-ledger-file>, skipping other issues' plan commits, so a rewrite after a
# verify-plan REJECT replaces the first plan commit.
# Records: every step line the plan did not hold must equal a line add-ledger-step.sh wrote to the
# tracked issue-<n>-added.md beside the ledger, or one of its step-added events in events.jsonl.
# Exit:    0 every new line is recorded and carries ⟦added⟧ (a recorded repair or --planned line
#          need not), however many there are (ADR-0042);
#          1 a new line lacks its record or ⟦added⟧, named on stderr;
#          2 a missing argument, an unreadable ledger or plan file, or
#          (plan-sha) no plan commit naming #<n> in the log
. "$(dirname "$0")/lib/shim-python.sh"
exec "$py" "$(dirname "$0")/veri/ledger_growth.py" "$@"
