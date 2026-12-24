# A run finishes its own owed refactors

Amends **ADR-0034** ("a run files one candidates issue for what it leaves", which every `/vgroom`
decides on). The candidates issue stays, and is still never opted in itself; what changes is what
happens before it is filed and right after the run merges. Built by PRD 061; until its issues land,
ADR-0034 stands as written.

## Context

43 of the 196 runs merged from 2026-12-19 to 2026-12-24 left about 115 distinct refactors. The structural
pass may touch no test file and no file outside its bound, so splits and changed signatures fail there and
then land in a run of their own, after a groom and an opt-in. Of 23 refactor runs, 3 left anything.

## Decision

- After the structural pass, a run adds up to 3 leftovers to its ledger as `⟦owed-refactor⟧` steps, once.
  A step that fails is undone, with no revise and no bail.
- What does not fit becomes one groomed refactor issue, the run's follow-up, launched next in the same lane
  ahead of the queue and without the owner's opt-in.
- A run of an issue labelled `refactor` does neither, so a follow-up never causes another. What it leaves,
  and every step that failed, waits for a normal groom.

## Rejected alternatives

- **Keep adding leftovers until none is left.** Nothing bounds the run, and a finished fix would wait on it.
- **Always a separate run.** About one hour and $8 to $13 for each run that left something, when most left
  one or two.
- **A later run that touches the file pays the refactor** (PRD 060 D5). It still leaves the refactor for
  later, and with the decision above it has little left to pay.

## Consequences

A run with leftovers takes longer to merge, an estimated 15 minutes for each one it finishes.
