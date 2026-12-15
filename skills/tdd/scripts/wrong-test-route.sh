#!/bin/sh
# wrong-test-route.sh — decide the leaf that follows a green whose report carries WRONG_TEST: a shim over veri/wrong_test_route.py.
#
# usage: wrong-test-route.sh --spec <spec-file> <green-report> <red-test-id> (prints red <case>, fixture <path> <name>, repair <case> <superseded>…, supersede <cases>, supersede-diff <cases>, prep <cases>, test-text <path>:<line>… or revise)
#
# Run from the repository root. Prints `red <case>` (an existing case other than <red-test-id> that a CONTRADICTS: line names; a case named only in WRONG_TEST: is evidence and routes to repair), `fixture <path> <name>` (a helper, fixture or shared setup function defined in a test file that is not a test case), `repair <case> <superseded>…` (the step's own case), `supersede <case> <case>…`, `supersede-diff <case> <case>…`, `prep <case> <case>…`, `test-text <path>:<line>…` (every `TEST_TEXT:` path in the step's frozen record, #4885) or `revise`.
# A fixture route is taken only when the helper is defined in the step's own test file, the one before the double colon in a <file>::<case> id; an id with no double colon (the Go and JS names) falls back to searching every test file.
# Searches Python test files, bash suites and JS/TS test files: *.test.* / *.spec.* over .js .jsx .ts .tsx .mjs .cjs, and files under __tests__/, never .d.ts.
# Reads a WRONG_TEST: name in backticks, double quotes, curly quotes, or as a test_\w+ name. A backticked or quoted
# value counts as a named case only when it is spelled test_…/Test…, is <red-test-id>'s case, resolves to a defined
# test case or to a helper defined in the step's own test file (every test file for an id with no double colon), or is
# seen in title position (the title argument of an it(…)/test(…) call, or inside emit(…))
# in any file outside .git, .tdd, .venv and node_modules, live or not: a .d.ts, config, comment or markdown counts.
# A SUPERSEDED: name that expands to <red-test-id>'s case also counts. Any other value (zq7marker_old, x.y, a b) is
# prose, and a line naming no case, including one whose only resolvable names are helpers or fixtures defined outside
# the step's own test file, routes repair.
# Exit:    0 a route other than `revise` printed; 1 `repair-exhausted <case>` printed; 2 bad arguments (`--spec` is required, and accepted unread), or an unreadable report — nothing on stdout; 3 `revise` printed
. "$(dirname "$0")/lib/shim-python.sh"
exec "$py" "$(dirname "$0")/veri/wrong_test_route.py" "$@"
