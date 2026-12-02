# Issue size is a filing rule

An issue's size is bounded when it is filed and never gated in a run. `/vfile` files no issue
holding more than four acceptance criteria: it counts the drafted body with `count-criteria.sh`
before the filing call and re-slices a draft over the cap into a chain of issues, the first the
thinnest end-to-end path, each later one naming the one before it under `## Blocked by`. A run
never refuses, splits or parks an issue for its criteria count, and an issue filed before the cap
is left as it is (PRD 047, 047.1). This extends ADR-0006 and overturns none of it.

## Context

ADR-0006 settled that a run has **no hard "too big" bail**: bigness is handled by splitting into
more steps, all worked within the one run, and size is informational. It left open "a future safety
valve (escalate or suggest splitting into separate dependency-marked issues)". Nothing bounded an
issue's criteria at filing, so that valve was never built.

Measured from the run journals of the 40 runs #4752–#4919, merged 2026-11-25 to 2026-12-01, `main`
at `b55f0afb4a` (`specs/prd-047.md`, *The goal*):

| Criteria | Runs | Plan steps median/max | Mean revise cycles | Check-4 REJECTs |
|---|---|---|---|---|
| 1–4 | 31 | 1 to 4 / 8 | 0 to 0.73 | 2 |
| 5+ | 9 | 14/46 | 2.0 | 15 |

The cliff is at five criteria: 15 of the 17 green REJECTs on `verify-green.md`'s check 4 "Only code
a test requires" came from issues holding five or more. The cost of a large issue is paid in the
run, but it is decided where the issue is written.

## Decision

- **D1, the cap:** an issue holds at most four acceptance criteria.
- **D2, where it applies:** at filing only (`/vfile`, and `/vplan` through it). A run never refuses,
  splits or parks an issue for its criteria count; ADR-0006's no-bail rule stands for every issue,
  capped or filed before the cap.
- **D3, the first issue of a chain** is the thinnest end-to-end path through the behaviour (a
  walking skeleton); the filer chooses its criteria, and no counter-case or edge is prescribed.
- **D4, `legacy` issues are exempt:** their criteria are characterization tests, one per mutant,
  that write no production code, and the cap bounds production code per run.
- **D5, a draft over the cap** is filed as a `## Blocked by` chain, skeleton first, in that order.
- **D6, no escape hatch:** a skeleton that needs more than four criteria names components, not
  outside behaviours, and is re-sliced, never filed over the cap.
- **D8, the check is mechanical:** `skills/tdd/scripts/count-criteria.sh <body-file>` counts the
  drafted body's criteria as `refresh-spec.sh` counts them (`issue_body.criteria`) and exits 1 over
  four; nothing is filed until it exits 0.

## Considered options

- **A run gate: park or bail an issue over the cap** (D2): rejected. It is the hard "too big" bail
  ADR-0006 refused, and it would strand issues already filed.
- **The model's own reading of its draft** (D8): rejected. A mechanical count shared with
  `refresh-spec.sh` cannot drift from the count a run's spec refresh compares.
- **An exemption for a skeleton that cannot be cut below five** (D6): rejected. An exemption would
  become the default path.
- **A prescribed first criterion, such as one refusal case** (D3): rejected. The filer picks the
  thinnest path; edges come in the later issues.

## Consequences

- ADR-0006's safety valve exists, upstream of the run: splitting into dependency-marked issues is
  done by the filer, and a run still splits only into steps.
- An issue filed before the cap, or by hand outside `/vfile`, still runs whatever its size.
- A behaviour larger than four criteria lands as several PRs, each blocked by the one before; the
  first lands something usable early.
- The target, p90 plan steps at or below 6 and the check-4 share of green REJECTs below 30% over the
  first 40 runs filed under the cap, is watched in prose and forced by no criterion (D7).
