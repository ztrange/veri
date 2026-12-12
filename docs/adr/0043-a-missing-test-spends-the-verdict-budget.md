# A missing test spends the verdict budget

`VERI_MISSING_REROUTE_BUDGET` and the bail cause `missing-reroutes-exhausted` are retired (PRD 050
D3). A verify-green REJECT over a behaviour no test pins spends `REVISE_BUDGET`, as any check-4
REJECT does, and the budgets go from fourteen to thirteen (`CLAUDE.md`, the budgets invariant). This
supersedes ADR-0022's paragraph that kept the missing-reroute budget off the verdict axis
(`docs/adr/0022-the-ledger-grows-mid-run.md:51-53` before this record, now marked superseded); the rest
of ADR-0022 stands.

## Context

ADR-0022 gave repeat `missing` reroutes a budget of their own, since "a missing test is not a
rejected product, and charging it to `REVISE_BUDGET` would bail correct code". PRD 050 removes the
route that budget counted: verify-green never rejects a behaviour no test of the step requires
(D2), and whether a behaviour is needed is decided only by the issue's acceptance criteria, once,
by verify-branch (D4), whose `⟦branch-repair⟧` step adds the test first (D6). With no `missing`
reroute left to count, the knob has no reader, and a preflight check on it would stop a run on a
value nothing reads.

## Decision

- **No missing-reroute budget.** The `VERI_MISSING_REROUTE_BUDGET` tunable and its preflight step-5
  check are deleted; a leftover value in the environment is ignored silently.
- **A missing test is a rejection like any other**: it spends `REVISE_BUDGET`.
- **Readers keep the old names (D5).** A run pinned to an older skill snapshot may still record a
  `reroute` event with `kind=missing` and bail with `missing-reroutes-exhausted`, so `event_table.py`
  still accepts the kind and `classify-bail.sh` still classifies the cause as **process** until
  those runs drain.

## Consequences

- One knob fewer for an operator to set and for preflight to check.
- A step whose verifier keeps naming a missing behaviour bails `revise-exhausted`, not
  `missing-reroutes-exhausted`.
- ADR-0037's deviation budget is one of thirteen, not the thirteenth of fourteen.
