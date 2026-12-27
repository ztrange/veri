#!/bin/sh
# coverage-blocker.sh — what a refactor-kind run does when Cover answers `COVERED: no`: a shim over veri/coverage_blocker.py.
#
# Files a runnable coverage issue for the refactor issue and names that new issue under the
# refactor issue's `## Blocked by` heading, in place of a `None` line or after the blockers
# already listed, so solvable-issues.sh stops listing the refactor issue until the coverage
# exists and it cannot be retaken only to refuse again. The filed body has `## Problem`, listing
# the `MUTATION:` lines of the Cover report `.tdd/develop-cover.out`, then `## Region`,
# `## Acceptance criteria` (one criterion: the region is replaced by a component built with TDD
# and deleted), `## Blocked by` with `None.`, and a last line `Test command: <the all-tier
# command>`. With no Cover report and a region of
# more than four replacement steps, `## Region` is that region's seam step, no break is listed and
# the opt-in label is carried. Labels: `filed-by:<lane>`, and the run's opt-in label (`VERI_LABEL`, default
# `ready-for-agent`) otherwise only when the report has a `MUTATION:` line.
#
# usage: coverage-blocker.sh <refactor-issue-number>
#   GH_REPO=owner/name coverage-blocker.sh <refactor-issue-number>
#
# Prints the new issue's URL. Exit: 0 on success, 2 on bad arguments. Requires an
# authenticated `gh`, which reads GH_REPO from the environment itself.
. "$(dirname "$0")/lib/shim-python.sh"
exec "$py" "$(dirname "$0")/veri/coverage_blocker.py" "$@"
