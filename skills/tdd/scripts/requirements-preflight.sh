#!/bin/sh
# requirements-preflight.sh — checks an issue's requirements rows: a shim over veri/requirements_preflight.py.
#
# usage: requirements-preflight.sh <issue-body-file> [<ledger>]
# Exit:    0 every check passes; 2 a row clash, a malformed row, a skill-edit unit with no ### heading, a `Measured:` line whose command prints another value, a taken file number, a criterion naming a graded unit the body's ## Requirements has no ### heading for, a new row the contradiction grader finds contradicting a held row (or no answer from that grader), or bad arguments
. "$(dirname "$0")/lib/shim-python.sh"
exec "$py" "$(dirname "$0")/veri/requirements_preflight.py" "$@"
