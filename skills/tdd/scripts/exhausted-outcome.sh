#!/bin/sh
# exhausted-outcome.sh — say which of the three outcomes an exhausted step's last leaf reported: a shim over veri/exhausted_outcome.py.
#
# When a step's revise budget runs out, the conductor sends one more leaf and asks it which of
# two things is true of the criterion nothing could satisfy: that it carries more
# than one behaviour, reported as `SPLIT:` lines the way Green already accepts them, or that it
# needs a decision the run has no authority to make, reported as `NEEDS_USER:`. Answering
# neither is the third outcome, and it is not an error: the conductor bails the step exactly as
# it does today.
#
# This pure transform reads the leaf's full raw output on stdin — free-form reasoning and all —
# and resolves it to one of those three, the way parse-verdict.sh resolves a verifier's.
#
# usage: exhausted-outcome.sh [--step-ahead <red-test-id> | --fix] < leaf-output.txt
#
# The plain read (no argument):
# stdout:  the split criteria, one bare text per line (what add-ledger-step.sh takes as
#          positional arguments) · or the needs-user answer verbatim (what the user reads on
#          the issue) · or nothing.
# exit:    0 split · 1 needs the user · 3 neither. Never 2 on a report: a leaf that volunteered
#          neither answer gave an answer, not a plumbing failure, so this is veri's "nothing to do".
#
# --step-ahead <red-test-id>, run only after the plain read exits 3: reads the leaf's `STEP_AHEAD: <file>::<case>` lines,
# the older cases a test-only step ahead of this one would update.
# stdout:  one line `prep <file>::<case> …` naming each once, rebuilt from its checked parts (a
#          [param] is checked against the grammar only), printed bare, never quoted, skipping
#          <red-test-id>'s case · or nothing.
# exit:    0 printed · 3 no line remains · 2 a value with no `::`, not of the form
#          <path>::<name>[::<name>…][[param]] (each name [A-Za-z_]\w*; for a *.test|spec.[jt]sx? file
#          [\w ,-]+, spaces allowed, no param, describe chain not checked), naming a path outside the working tree, naming no
#          existing file, or naming a case its file
#          (or, for a class id, its class chain) does not define (stdout empty, stderr naming the line).
#
# --fix, run only after --step-ahead exits 3: reads the leaf's `FIX: <statement>` lines, a concrete change the
# step's phase may make that would satisfy the rejection.
# stdout:  each statement, one per line.
# exit:    0 printed · 3 no `FIX:` line (stdout empty) · 2 a `FIX:` line beside a `SPLIT:`, `NEEDS_USER:` or
#          `STEP_AHEAD:` line, two answers (stdout empty; stderr names the first such line).
. "$(dirname "$0")/lib/shim-python.sh"
exec "$py" "$(dirname "$0")/veri/exhausted_outcome.py" "$@"
