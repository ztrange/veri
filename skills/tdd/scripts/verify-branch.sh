#!/bin/sh
# verify-branch.sh — the Draft PR step's whole-branch verifier stage, run after pr-checks.sh: a shim over veri/verify_branch.py.
#
# Usage:   verify-branch.sh <n>
# Exit:    0 PASS or skipped; 1 REJECT; 2 bad arguments, or no answer (GitHub giving
#          none while the moved gaps are filed: call again, the reviewer is not relaunched);
#          3 call again
#
# `UNPINNED: <behaviour>` blocks; `MOVED_GAP: <file> | <symbol> | <behaviour>` and
# `UNCHECKED: <behaviour>` do not, and neither adds a repair step. A PASS with an `UNPINNED:`
# line, or a REJECT with only `MOVED_GAP:` and `UNCHECKED:` lines, is no verdict.
# A PASS with `MOVED_GAP:` lines writes `.tdd/issue-<n>-moved-gaps.md` and files or updates the
# issue `Replace the untested code #<n> moved` (`legacy`, `candidate`, `filed-by:<lane>`),
# queued instead on a secondary rate limit.
. "$(dirname "$0")/lib/shim-python.sh"
exec "$py" "$(dirname "$0")/veri/verify_branch.py" "$@"
