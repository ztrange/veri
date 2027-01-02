#!/bin/sh
# replacement-proof.sh — prove that a replacement group's own cases notice its breaks: a shim over veri/replacement_proof.py.
#
# A group is ready to prove when its ⟦replacement⟧ steps are all done and its ⟦phases: migrate, contract-b⟧ step is the open one.
#
# usage: replacement-proof.sh <n> [--files]
#
# --files prints, one per line, the non-test files still at HEAD that the group's ⟦replacement⟧ commits added, or changed after an earlier group's added them, and probes nothing.
#
# exit:    0 --files listed them, or every MUTANT: row of .tdd/develop-breaks.out was probed, none survived and at least VERI_SURROUND_MUTANTS applied ·
#          1 a row survived, each named on its stdout line ending `survived` and given a committed rebuild pair before the migrate step (a group that already holds one is bailed replacement-unproven instead), or too few applied, the last line then `short <k> of <N>` · 2 no answer: the report cannot be read, no row can be applied, a probe answered 2, a rebuild pair cannot be appended, bail.sh failed, no group is ready, a JS or Go file of the group's cases also holds a pin, or bad arguments (a usage line)
. "$(dirname "$0")/lib/shim-python.sh"
exec "$py" "$(dirname "$0")/veri/replacement_proof.py" "$@"
