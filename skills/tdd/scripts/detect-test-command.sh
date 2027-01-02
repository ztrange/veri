#!/bin/sh
# detect-test-command.sh — print the command of the tier asked for (default: the full suite) of a repo: a shim over veri/detect_test_command.py.
#
# Precedence is first-match-wins: for --tier all (the default) only (never for --tier fast, "one test file", "quiet test files", lint or "branch checks"), the issue's `Test command:` line (never for
# --tier fast; dropped when it equals the fast tier's command or is the all command (veri.toml's `all`, else CLAUDE.md's
# `veri: all tests:` line) plus a ` TESTS=` selector); then `[commands]` of the repo's veri.toml (`fast`, `all`, `one_file`, `quiet`, `lint`, `branch_checks`); then the tier markers in the repo's CLAUDE.md (`veri: <tier> tests:`, which
# /vinstall records; `veri: one test file:`, `veri: lint:`, `veri: branch checks:` and
# `veri: quiet test files:`; nothing is inferred for the first three of these), then inference from the repo's files (for "quiet test files" only a pytest
# configuration, giving `pytest -q --no-header -rf`, or a jest package.json test script, giving `npx jest --silent`).
# A call with no --tier takes neither file's command: the issue's line, else inference.
#
# A run reads veri.toml and CLAUDE.md at its recorded branch base: with no --at, in a run's worktree whose base is
# recorded, both are read as that commit holds them.
#
# With --at <commit>, every repo file is read as <commit> holds it (veri.toml, CLAUDE.md and each file inference reads), never from
# repo-root's working tree: what preflight reads the fast command at, the branch base (#4263).
#
# usage:   detect-test-command.sh [--tier fast|all|"one test file"|"quiet test files"|lint|"branch checks"] [--issue <body-file>] [--at <commit>] [repo-root]
#          (repo-root defaults to the current directory)
# Exit:    0 a command printed on stdout; 2 --tier, --issue or --at with no value, an --at or a recorded branch base naming no commit git resolves in repo-root, or a veri.toml that is not TOML; 3 cannot decide, nothing printed (for "one test file", lint or "branch checks": neither veri.toml nor CLAUDE.md gives it; for "quiet test files": neither does and no runner is recognised)
. "$(dirname "$0")/lib/shim-python.sh"
exec "$py" "$(dirname "$0")/veri/detect_test_command.py" "$@"
