#!/bin/sh
# add-ledger-step.sh — grow the plan while a run is under way: a shim over veri/add_ledger_step.py.
#
# Inserts each <text> as an unchecked step `- [ ] <text> ⟦added⟧ ⟦criterion k⟧` on the lines
# after the step containing <anchor-substring>, or on the lines before it, in the order
# given. `instead-of` puts them where that step was and drops the step itself, with every
# .tdd/issue-<n>-<stage>-rejected-wait record naming it and, when it was the open step, every
# .tdd/verdict-<phase>.exit, so a same-text replacement does not inherit its verdict (#4547).
# Nothing bounds how many steps a plan gains (ADR-0042), and the script never writes `## Owed steps`.
# A <text> carrying ⟦ci-repair⟧ or ⟦suite-repair⟧ is inserted without ⟦added⟧. The added step inherits
# the anchor's criterion, unless a leading --criterion <k> overrides it with criterion k.
# --planned inserts the steps without ⟦added⟧, as steps the spec already lists.
# When another process's conductor is live in the ledger's worktree, the script commits the grown
# ledger and its .tdd/issue-<n>-added.md record in a commit of their own, so a later bail's revert
# keeps the step. Stderr states whether the added step is durable (committed, naming the commit)
# or not durable (uncommitted).
#
# usage: add-ledger-step.sh [--planned] [--criterion <k>] <ledger-file> after|before|instead-of <anchor-substring> <text> [<text> …]
# Exit:    0 inserted; 1 nothing inserted: an unreadable ⟦replaces-case⟧ text, or a second one-per-run repair step;
#          2 a missing argument, an unknown position, an anchor matching no single step,
#            --planned without --criterion, --planned for a criterion a ledger step already serves,
#            --planned with no readable spec file beside the ledger (issue-<n>-spec.md),
#            --planned for a k not unticked in the issue body the run read, or a <text> already carrying ⟦criterion k⟧,
#            a skill-edit step (text starting with ⟦skill-edit⟧ or carrying it in its trailing tag run; a mere
#            prose mention does not count) naming no backticked unit, a unit file that does not exist, or a
#            unit whose list the issue's Requirements restate no differing row of,
#            or a ⟦diff-checked⟧ text with no criterion tag, unless it is also marked ⟦suite-repair⟧,
#            ⟦branch-repair⟧, ⟦quality-repair⟧ or ⟦early-code⟧, or its anchor is an unticked step marked ⟦ci-repair⟧, ⟦suite-repair⟧ or
#            ⟦branch-repair⟧: either is inserted with no criterion tag when there is none to give or inherit,
#            or a review not yet ended, to be run again when it has: a .tdd/verdict-<phase>.pid of the worktree records a
#            running process with no .tdd/verdict-<phase>.exit recorded, whatever conductor is live, or a
#            .tdd/verify-<phase>.pid records one, whatever .exit is recorded, and a conductor that is
#            not an ancestor of the call is live
. "$(dirname "$0")/lib/shim-python.sh"
exec "$py" "$(dirname "$0")/veri/add_ledger_step.py" "$@"
