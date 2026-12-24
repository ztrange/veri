#!/bin/sh
# refactor-candidates.sh — file the one issue listing what a run's structural pass left: a shim over veri/refactor_candidates.py.
#
# usage:   refactor-candidates.sh <issue> <owed-file>
#          refactor-candidates.sh --follow-up <issue>
# A row of an idea the owed file records applied or `step-failed` is left out, the `step-failed` row itself filed, by the rule `refactor-owed.sh taken` uses.
# A row whose catalogue smell and file another open refactor-owed issue holds is left out, named on stderr with that issue.
# Exit:    0 the issue's url printed; 2 a bad argument, or --follow-up got no answer from GitHub; 3 no row to file, or every row left out (no issue filed; this run's open one gets a body listing no row), or --follow-up found no open issue of the title, or no row but step-failed ones in it, or <issue> labelled refactor
. "$(dirname "$0")/lib/shim-python.sh"
exec "$py" "$(dirname "$0")/veri/refactor_candidates.py" "$@"
