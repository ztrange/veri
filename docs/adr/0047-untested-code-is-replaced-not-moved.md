# Untested code is replaced, not moved

Amends PRD 031's D3 and D6, which made the work two issues: one that surrounds a region with
characterization tests, and the refactor it unblocks. Built by PRD 063; until its issues land, the two
issues stand as written.

## Context

The refactor reshaped the same code and then deleted the tests, so the region ended untested again. The
owner calls that an incomplete legacy refactor: once the behaviour is pinned, a new replacement component
is created using TDD, and it replaces the old code.

## Decision

- A function a run would move, reshape or edit, and that no test watches, is replaced in that run, whatever
  the kind of issue: pin, build the component test-first beside it, move the callers, delete the old code,
  delete the pins.
- Every pin is deleted, since a pin is a test written after its code. Before the deletion passes, a script breaks
  each use a moved caller makes of the component and runs the tests left. A break nobody notices is run once more
  against the test files that name the caller and were not run yet, slow ones included. Each one still unnoticed
  adds two steps to the run: one applies the break to the caller, the next builds the old behaviour again test
  first. So the use is tested by a case seen failing before its code, and the component's own cases, which call the
  component alone, are not left as its only check.
- Each case of the component is seen failing before its code exists. A gap found later is closed by removing
  the code and building it again, never by a case written after it.
- A region that needs more than four behaviours is an issue of its own, taken first.
- Code a test watches is split or moved as before.

## Rejected alternatives

- **Pin and move.** It ends with the old code in a new place, and slow tests or none.
- **Keep the characterization tests.** They drive the region from outside and are slower than the
  component's own cases, which cover the same behaviour. They do not cover a caller's use of the component: a use
  nobody else notices is built again test first, as above.
- **Ask for unit tests of the moved code.** They would be tests written after the code.

## Consequences

A run that touches untested code takes more steps, and saves the second issue, its pull request and the
bail between them. Every run that edits existing functions pays one more leaf, about $0.20.
