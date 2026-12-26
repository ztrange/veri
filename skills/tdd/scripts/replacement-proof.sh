#!/bin/sh
# replacement-proof.sh — prove that a replacement group's own cases notice its breaks: a shim over veri/replacement_proof.py.
#
# A group is ready to prove when its ⟦replacement⟧ steps are all done and its ⟦phases: migrate, contract-b⟧ step is the open one.
#
# usage: replacement-proof.sh <n>
#
# exit:    0 every MUTANT: row of .tdd/develop-breaks.out was probed and none survived ·
#          1 a row survived, each named on its stdout line ending `survived` · 2 no group is ready to prove, or bad arguments (a usage line)
. "$(dirname "$0")/lib/shim-python.sh"
exec "$py" "$(dirname "$0")/veri/replacement_proof.py" "$@"
