#!/bin/sh
# release-covered.sh — put back on the queue the refactor issue a done legacy coverage issue blocked. A shim over veri/release_covered.py.
#
# When issue <n>'s title is `Replace the untested code #<m> changes` (the title coverage-blocker.sh files) or the old
# `Cover the behaviour #<m> refactors`, and #<m> is open and labelled `bailed`, releases #<m> as release-issue.sh <m> does and
# prints `released #<m>`. For the new title it amends nothing: #<m>'s body is not edited.
# For the `Cover` title only, it first appends
# ` && { test ! -f <file> || sh -c '<one-file command>' _ <file>; }` to #<m>'s last `Test command:` line for each test
# file the coverage issue's merged PR added that the line does not name (a run that passes once <file> is deleted), and
# prints `amended #<m> test command: <files>`. It also appends to #<m>'s `## Acceptance criteria` one unchecked criterion
# to delete the added files, and one per other test file it added cases to, to delete those cases, unless already there.
# With no `veri: one test file:` command declared for a file the line lacks, it releases nothing and exits 2
# naming the files.
#
# Usage: release-covered.sh <issue-number>
# Exit:  0 released | 2 bad arguments, no answer from gh, no one-file command for added test files, or release-issue.sh exit 2 | 3 another title shape, #<m> closed or not bailed
. "$(dirname "$0")/lib/shim-python.sh"
exec "$py" "$(dirname "$0")/veri/release_covered.py" "$@"
