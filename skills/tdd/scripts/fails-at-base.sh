#!/bin/sh
# fails-at-base.sh — whether a case fails with the production files at the run's recorded branch base: a shim over
# veri/fails_at_base.py.
#
# Usage:   fails-at-base.sh <n> '<case-id>'
#          The setup and one-test-file commands come from `[commands]` of veri.toml, else the CLAUDE.md `veri: setup:`
#          and `veri: one test file:` lines, both files read as the run's recorded branch base holds them.
#          The one-test-file command gets as $1 a pytest case id (its file ends `.py`) whole, else the file's
#          path alone.
# Writes:  .tdd/fails-at-base.record of the worktree: the open step's text, the case id and the exit code, a line each.
# Exit:    0 the case fails at the base; 1 it passes there; 2 no answer.
#          Non-pytest case id: the case's own result line decides (failed 0, passed 1), whatever the run's exit code
#          from 0 to 125, except that a run exiting 0 that shows it only as failed is 2.
#          Pytest id: a run exiting 0 is 1; one exiting 1 to 125 is 0 when its output holds the case's name.
#          2 also: the result is not shown, or shown both ways; bad arguments; no usable .tdd/issue-<n>-branch-base;
#          a failed setup command; a run that exited 126 or above or was killed by a signal.
. "$(dirname "$0")/lib/shim-python.sh"
exec "$py" "$(dirname "$0")/veri/fails_at_base.py" "$@"
