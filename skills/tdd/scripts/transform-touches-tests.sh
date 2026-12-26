#!/bin/sh
# transform-touches-tests.sh — reject a refactor-kind transform whose commits change a test
# file: a shim over veri/transform_touches_tests.py.
#
# The range read is <base-sha>..HEAD, every commit in it. A test file is one by
# case_reader.is_test_path's rule: a path under a directory named `test`, `tests`, `__tests__`
# or `e2e`, or whose name ends in `_tests`, `*.test.*`, JS/TS `*.spec.*`, Go `*_test.go`, and
# Python `test_*.py` or `*_test.py`, save in veri's own tree a path starting
# `skills/tdd/scripts/tests/leg/` or `skills/tdd/scripts/veri/`.
#
# usage: transform-touches-tests.sh <base-sha> [<bound>] [--touched <list>] [--candidate <candidate>]
#
# <bound> is a comma-separated file list; given one, a range that changed no test file is
# checked next for files it changed outside the bound.
#
# --candidate <candidate> is the candidate's text. When it names the Large Module smell, the range
# may also add a non-test file outside <bound>, in the directory and with the extension of a file
# the candidate names that exists at <base-sha>. Still exit 1: an added test file, an added file
# in another directory or with another extension, an existing file outside <bound>, and, for a
# candidate naming another smell or no --candidate, any added file outside <bound>.
#
# Exit: 1 naming each test file the range changed, else each file it changed outside
# <bound>, save the files --candidate allows; 0 when it changed neither; 2 when
# <base-sha> is missing or resolves to no commit, --candidate has no value, or the range cannot
# be read — an unreadable range is no answer.
. "$(dirname "$0")/lib/shim-python.sh"
exec "$py" "$(dirname "$0")/veri/transform_touches_tests.py" "$@"
