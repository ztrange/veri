#!/bin/sh
# wait-ci.sh — wait a bounded slice for a PR's checks to finish, and be called again: a shim over veri/wait_ci.py.
#
# usage: wait-ci.sh <pr-url> [slice-seconds] [total-seconds] [head-sha]
#        wait-ci.sh --fresh-window <head-sha>   (forget that sha's deadline, queued and no-run marks; exit 0)
#
# Status: 0 every check completed SUCCESS, NEUTRAL or SKIPPED, not all SKIPPED · 1 a completed check
# concluded anything else · 2 no answer (bad arguments, a <head-sha> that is not a full 40-hex sha (one stderr line), a read of the checks still failing at the deadline (a rate limit is waited out to its reset when that falls before the deadline, else exit 2 at once; any refused read (PR head, check runs or commit status) whose reset falls past this call's slice end sleeps only to the slice end and exits 3), a 4xx other than
# 403/429 at once, a workflow lookup that fails: no workflow or several trigger on pull_request, or `gh run list` cannot find it), a
# check still pending past the deadline an earlier call recorded for the same head commit, or
# checks never started: still queued VERI_CI_QUEUE_WAIT secs after the first call that saw them
# queued, or a ready, mergeable PR's head with no check run and no commit status for
# VERI_CI_NO_RUN_WAIT secs, counted across calls from the first no-run sighting of the head, while
# a pull_request workflow exists, once the head has been re-readied REREADY_BOUND times (stderr: no CI run for <sha>)
# · 3 a check is still pending, none has appeared yet, every one was SKIPPED, or the PR
# still reports a head other than <head-sha>, when this call's <slice-seconds> run out.
#
# The deadline does not run only while every pending check is queued (or the PR reports a
# head other than <head-sha>). It is recorded in .tdd/ci-deadline-<sha> by the first call
# where that is not so (a check in progress, no check yet, or only a commit status pending),
# <total-seconds> after it: default twice the mean of the last 5 runs of the workflow triggered on pull_request (found under .github/workflows by its trigger, named by its `name:` or its file name), capped at VERI_CI_CEILING when set, else uncapped; 540
# when fewer than 5 exist or gh cannot answer; the slice length when reading them fails
# otherwise. The first queued sighting is recorded in .tdd/ci-queued-<sha>;
# the first no-run sighting in .tdd/ci-none-<sha>, inherited by later calls for the same sha and
# restarting for a new head.
#
# Re-ready (#4992): on a ready, mergeable PR, a head whose checks have all been SKIPPED for
# SKIPPED_GRACE (60) secs since the first such sighting (.tdd/ci-skipped-<sha>), or whose no-run
# grace ran out, re-readies the PR (draft, then ready, so ready_for_review fires with a ready payload)
# up to REREADY_BOUND (2, veri/wait_ci.py) times per head, counted in .tdd/ci-reready-<sha>; each
# re-ready records a fresh deadline and restarts the no-run grace. A draft PR is never re-readied.
#
# A failed read is retried, doubling the sleep from VERI_POLL (default 10), at most 60 s each.
#
# Tunables (env): VERI_CI_POLL seconds between two reads of the checks (default 60; unset or empty, a set
# VERI_POLL is used; a value that is not a non-negative number is exit 2 before any read; a sleep between
# two reads is cut at the slice end); VERI_POLL (default 10) where the retries after an unreadable read
# start; VERI_CI_RETRY_BACKOFF 1 (default)
# doubles the retry sleep, 0 keeps it VERI_POLL; VERI_CI_QUEUE_WAIT secs checks may
# stay queued before exit 2 (default 3600); VERI_CI_NO_RUN_WAIT secs, counted across calls from the
# first no-run sighting (.tdd/ci-none-<sha>), a head may have no check run and no status before exit 2 (default 600, a non-negative whole number; anything else exit 2).
. "$(dirname "$0")/lib/shim-python.sh"
exec "$py" "$(dirname "$0")/veri/wait_ci.py" "$@"
