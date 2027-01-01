#!/bin/sh
# pr-body.sh — write a PR body, keeping every section the run did not author: a shim over veri/pr_body.py.
#
# Usage:   pr-body.sh <pr-number> <body-file>
# Exit:    0 written; 2 bad arguments, or no answer
#
# `.tdd/issue-<n>-file-length` beside a <body-file> saying `Closes #<n>` adds `### File length`,
# one bullet a line, ahead of the sections below.
# `.tdd/issue-<n>-moved-gaps.md` beside a <body-file> saying `Closes #<n>` ends the run's part
# of the body with `## Untested code this run only moved`. After it, each `UNCHECKED:` line of the
# `verify-branch.reason` beside <body-file> is a bullet of `## Behaviours the last review could not check`;
# `UNCHECKED: none` is none, and with none there is no such section.
# Last, the `## Extra code this run removed` section of the ledger `issue-<n>.md` beside <body-file>.
. "$(dirname "$0")/lib/shim-python.sh"
exec "$py" "$(dirname "$0")/veri/pr_body.py" "$@"
