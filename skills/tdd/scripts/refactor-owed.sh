#!/bin/sh
# refactor-owed.sh — carry a step's structural leftovers out of its refactor loop: a shim over veri/refactor_owed.py.
#
# `append` reads a finished refactor leaf's report on stdin and appends the transform of every
# `CANDIDATES: structural | …` and `CANDIDATES: test-only | …` line to <file> under the named step;
# `applied` and `not-done` record a candidate the pass applied or left undone; `taken` records a candidate as taken up in this run; `clear` drops the one `coupling` row; `render` prints <file> as the `## Refactor owed` section; `list` prints each structural transform once;
# `step` prints a candidate's head and its backtick-quoted paths as one line.
#
# usage:   refactor-owed.sh append <file> '<STEP>' [<bounds>] < leaf-report.txt
#          refactor-owed.sh applied <file> '<transform>' <sha> '<subject>'
#          refactor-owed.sh not-done <file> '<candidate>' <reason>
#          refactor-owed.sh taken <file> '<candidate>'
#          refactor-owed.sh clear <file> <reason>
#          refactor-owed.sh render <file>
#          refactor-owed.sh list <file>
#          refactor-owed.sh step '<candidate>'
# Exit:    0 done; 1 the append's, applied's or not-done's write failed; 2 a missing argument, an unknown verb,
#          or an append report line naming an unknown candidate class;
#          taken: 0 recorded; 1 already taken, or the same smell, non-test files and backticked names (or none on one
#                 side) as a candidate not-done for transform-rejected, no-predicate or uncovered; 2 the row cannot be written;
#          step: 0 printed; 2 no candidate;
#          3 render or list found <file> absent or empty, or list found no structural transform
. "$(dirname "$0")/lib/shim-python.sh"
exec "$py" "$(dirname "$0")/veri/refactor_owed.py" "$@"
