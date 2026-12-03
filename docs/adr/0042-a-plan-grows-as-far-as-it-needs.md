# A plan grows as far as it needs

Nothing bounds how many steps a run's plan gains. `add-ledger-step.sh` inserts every step the
methodology asks for, never parks one under `## Owed steps` and never bails a run for growth;
`VERI_STEP_GROWTH_PERCENT` is deleted with no replacement knob (PRD 047, 047.3). This supersedes
ADR-0022's plan-growth bound only: the rest of ADR-0022 (who adds steps, where they go, the
`⟦added⟧` mark, `add-ledger-step.sh` as the only writer, no human in the loop) stands.

## Context

ADR-0022 capped growth, first at an absolute count (`VERI_STEP_GROWTH`), then at a percent of the
verified plan (`VERI_STEP_GROWTH_PERCENT`, PRD 013.9). A batch over the cap was filed under
`## Owed steps`, and a split, prep or TIDY_FIRST step over it bailed the run as `step-too-big`,
`prep-owed` or `tidy-first-owed`. Each such bail was resumed by hand-moving the owed steps into the
plan, so the cap cost a human turn without changing what got built.

ADR-0041 moved the size bound to filing: an issue holds at most four acceptance criteria. With the
issue bounded where it is written, a second bound inside the run only stops work the issue already
asks for.

## Decision

- **No growth bound.** `add-ledger-step.sh` has no cap; `ledger-growth.sh` keeps its integrity
  checks (every step the verified plan did not hold is recorded and marked `⟦added⟧`) and its
  `plan-sha`, `record-existing`, `record-rewrite` and `reopen` subcommands, and loses `split`.
- **Three causes retired, one added.** `step-too-big`, `prep-owed` and `tidy-first-owed` had the
  cap as their only source and are gone. `add-ledger-step.sh` still exits 1 on an unreadable
  `⟦replaces-case⟧` text or a second one-per-run repair step; at the split, prep, TIDY_FIRST and
  diff-rename sites that exit bails as `step-add-declined`, a process failure.
- **Preflight checks no growth knob.** A value of either retired knob left set is ignored.

## Consequences

- Nothing bounds repeated prep reroutes or repeated splits. The owner accepted that (2026-12-01),
  to be judged over the runs PRD 047 measures.
- The budgets table loses its plan-growth row: one axis fewer, and none merged (ADR-0020).
