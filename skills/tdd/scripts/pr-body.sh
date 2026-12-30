#!/bin/sh
# pr-body.sh — write a PR body, keeping every section the run did not author: a shim over veri/pr_body.py.
#
# Usage:   pr-body.sh <pr-number> <body-file>
# Exit:    0 written; 2 bad arguments, or no answer
#
# `.tdd/issue-<n>-moved-gaps.md` beside a <body-file> saying `Closes #<n>` ends the run's part
# of the body with `## Untested code this run only moved`.
. "$(dirname "$0")/lib/shim-python.sh"
exec "$py" "$(dirname "$0")/veri/pr_body.py" "$@"
