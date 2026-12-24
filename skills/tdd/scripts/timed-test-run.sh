#!/bin/sh
# timed-test-run.sh — run a test command and record what it cost in one test-run event: a shim over veri/timed_test_run.py.
#
# usage: timed-test-run.sh <tier> <suites> <cmd> [args …]
# Output:  the command's whole output, stdout and stderr merged, goes to .tdd/test-runs/<started>-<tier>-<pid>.log under
#          the worktree's top level; stdout gets one of three reports. The CLAUDE.md-declared `veri: quiet test files:`
#          command (run as sh -c <script> sh <paths>, the argv run_line.quiet_prefix builds): its
#          output unchanged, and on its exit 2 the line
#          "timed-test-run.sh: the quiet test command broke the run (exit 2): no test answer". Outside veri's own tree,
#          any other changed-tier run: one line with the tier, exit status and seconds, at most the output's last 20
#          lines, and "full output: <path>". Else a bounded report: one line with the tier, exit status, seconds and
#          the passed/failed/error counts of pytest's summary line ("counts not found" when none), at most 10 of
#          pytest's FAILED/ERROR short-summary lines (each its case and first failure line, cut to 300 characters),
#          "… <k> more failing cases cut" past 10, and the saved file's path. Never the traceback.
# Exit:    the command's own status, unmapped; 2 a missing or empty <tier> or <cmd>, or a log directory it cannot create.
#          The changed tier exits 2 before running anything when its command is `make test` with no TESTS= argument;
#          when affected-suites.sh exits other than 0 or 3; or when <suites>, split on spaces, lacks a path
#          affected-suites.sh prints against HEAD, each such path named (#4928).
# Record:  a green run is recorded under the main tree's .tdd/test-records/; a record that cannot be written costs one
#          stderr line, never the exit status. In a cloud-root run the folder and file are given to uid 1000, gid 1000.
. "$(dirname "$0")/lib/shim-python.sh"
exec "$py" "$(dirname "$0")/veri/timed_test_run.py" "$@"
