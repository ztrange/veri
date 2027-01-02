# A new interface is written test first

This **replaces** the `expand` phase of [ADR 0030](0030-tests-change-by-parallel-change-and-mutation-parity.md)
and its `cover-new` amendment of 2026-10-21 (PRD 070 D2, C7).

## Context

Under ADR 0030, `expand` wrote the new interface and `cover-new` wrote its tests afterwards.
`beside`, the form of `expand` with no proxy, for a change that superseded frozen cases, put the
code before the test in the same way. The owner's rule is the other order: first the test that uses
the new interface, then the new interface. Red and Green already work in that order.

## Decision

- A new interface is written by Red/Green steps whose tests call it, one per behaviour its callers
  need. They leave the old interface's behaviour as it is.
- After them comes the one `⟦phases: …⟧` step that moves the callers and removes the old interface.
  It starts at `migrate`, or at `dual-stub` when frozen cases stub the old transport.
- `expand`, `cover-new` and `beside` are no phases any more. A step listing one is refused.
- Making the old interface call the new one is at most a refactoring of those Red/Green steps.

A legacy region's `⟦phases: seam,surround⟧` and `⟦phases: migrate, contract-b⟧` steps are unchanged.

## Rejected

- **Keep `expand`, `beside` and `cover-new` next to Red/Green.** They are a second way to do what
  Red and Green already do, and one that tests late.

## Consequences

- The rest of ADR 0030, mutation parity included, stands.
- A run already started finishes on the skill it is pinned to, so no old ledger is migrated.
