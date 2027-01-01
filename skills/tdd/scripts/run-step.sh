#!/bin/sh
# run-step.sh — a cycle step's stages in one call, stopping at seams (PRD 038.2): a shim over veri/run_step.py.
#
# Usage:   run-step.sh <n> [--from <stage>] [--hand <stage>]…
# Exit:    0 step-close.sh exited 0, its next= line printed last; 1 a stage's 1, or a designed stop (hand,
#          unmodelled, record, kind); 2 bad arguments, a missing input, a stage's 2, a stage's code outside 0-3
#          (named on stderr), or step-close.sh's 0 with no next= line; 3 a stage's 3, call it again (or no open step)
#          A half stopped by its verifier's REJECT (.tdd/verdict-<phase>.exit holding 1) is handed to
#          revise.sh <n> <phase>, the half called again on its 0; its other codes stop on seam=revise (3: call again)
#          green-half.sh exiting 1 with its rejected record's at=copied-code.sh goes to revise.sh <n> green, never reroute.sh
#          A stage's NEEDS_VALUE: stop ends on that stage's seam, never revise.sh or reroute.sh
#          red-half.sh exiting 1 with its rejected record left for the open step is handed to revise.sh <n> red too
#          step-close.sh exiting 1 with a refactor-half rejected record for the step goes to revise.sh <n> refactor,
#          then refactor-half.sh and step-close.sh again
#          A Green route (a WRONG_TEST:/SUPERSEDED: stop, verify-green's REJECT before any revise, or revise.sh green's
#          TEST_TEXT: stop, on .tdd/verify-green.reason) goes to
#          reroute.sh <n> <report> first; its other codes stop on seam=reroute (3: call again)
. "$(dirname "$0")/lib/shim-python.sh"
exec "$py" "$(dirname "$0")/veri/run_step.py" "$@"
