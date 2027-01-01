#!/bin/sh
# scope-check.sh — refuse a ledger that names a taken pytest module basename, a step with several ⟦criterion k⟧ tags, a step listing a removed phase, an unticked ⟦full-suite⟧ step with none, or a legacy function with no seam,surround step, or a ⟦skill-edit⟧ unit with no ### heading in the spec's ## Requirements (or a ⟦skill-edit⟧ step with no path-shaped unit): a shim over veri/scope_check.py.
#
# Usage:   scope-check.sh <ledger> <repo-root>
# Exit:    0 every named module is existing or free; 1 a new module's basename exists under tests/py (stderr names both paths), or a step carries more than one ⟦criterion k⟧ tag (stderr names the step), or a ⟦phases: …⟧ step lists expand, beside or cover-new (stderr names the phase and the step), or a function of .tdd/issue-<n>-legacy is the region of no ⟦phases: seam,surround⟧ step (stderr names it), or a seam,surround step's group has more than four ⟦replacement⟧ steps and the issue's spec has neither a ## Region nor a ## Legacy heading (stderr names the region); 2 bad arguments, a ⟦skill-edit⟧ step's unit has no ### heading under ## Requirements (stderr names the unit), or a ⟦skill-edit⟧ step has no path-shaped backticked token (stderr: no path-shaped unit for skill-edit step: <step>)
. "$(dirname "$0")/lib/shim-python.sh"
exec "$py" "$(dirname "$0")/veri/scope_check.py" "$@"
