#!/bin/sh
# coverage-blocker.sh — what a refactor-kind run does when Cover answers `COVERED: no`: a shim over veri/coverage_blocker.py.
#
# Files the issue `Replace the untested code #<n> changes` and names it under the refactor issue's
# `## Blocked by` heading, in place of a `None` line or after the blockers already listed. Its body
# has `## Problem`, listing the `MUTATION:` lines of the Cover report `.tdd/develop-cover.out` when
# it says `COVERED: no`, then `## Region`, `## Acceptance criteria` (one criterion: the region is
# replaced by a component built with TDD and deleted, and its pins are gone), `## Blocked by` with
# `None.`, and a last line `Test command: <the all-tier command>` when one resolves. Labels:
# `filed-by:<lane>`, and the opt-in label (`VERI_LABEL`, default `ready-for-agent`) when a
# `MUTATION:` line is listed; no `legacy` label. With no Cover report and a region of more than
# four replacement steps it is filed all the same: `## Region` is that region's seam step, no break
# is listed and the opt-in label is carried. An open issue with that title, or the old
# `Cover the behaviour #<n> refactors`, is reused.
#
# usage: coverage-blocker.sh <refactor-issue-number>
#   GH_REPO=owner/name coverage-blocker.sh <refactor-issue-number>
#
# Prints the issue's URL. Exit: 0 filed or reused and #<n> blocked on it | 2 bad arguments, an
# unreadable Cover report (absent without such a region included), an unreadable ledger or no step
# in it, no answer from gh, or #<n> could not be blocked. Requires an authenticated `gh`, which
# reads GH_REPO from the environment itself.
. "$(dirname "$0")/lib/shim-python.sh"
exec "$py" "$(dirname "$0")/veri/coverage_blocker.py" "$@"
