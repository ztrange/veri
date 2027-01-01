# A planned passes-at-base step is pinned without a bail

Replaced by [ADR 0049](0049-a-test-that-passes-at-once-is-discarded.md).

PRD 050 D13 says a plain step whose `PASSES` case also passes at the branch base bails
`criterion-already-met` to `vjudge`, which decides whether the run continues. D14 **amends** that:
a step the plan marks `⟦passes-at-base⟧` is pinned through verify-pin with no bail and no
`vjudge` round. An unmarked step that passes at the base still bails as D13 says.

## Context

Measured at `92bb075`: since the fails-at-base bail landed (PR #5769), 5 `criterion-already-met`
bails in 4 runs (#5785 twice, #5845, #5872, #5280). Every bailed step was a counter-case or a
regression guard that the plan wrote knowing its case passes at the base, and `vjudge` let each one
continue. Each cost a bail, a `vjudge` round and a resume. verify-plan's predicate rule (VL82)
requires the counter-case step that then bails.

## Decision

- A Red/Green step whose new case passes at the branch base by design (a predicate step's
  counter-case whose outcome the code already gives, or a regression guard on behaviour the issue
  says must stay) carries `⟦passes-at-base⟧`.
- On `fails-at-base.sh` exit 1 the conductor runs verify-pin for a marked step; for an unmarked step
  it still bails `criterion-already-met` unless the `.tdd/issue-<n>-already-met-accepted` record
  lists it.
- verify-plan REJECTs the mark on a step whose criterion the run is to build or change, or that is
  neither a counter-case nor a regression guard, so the case is seen before it is pinned.

## Consequences

- The five bails measured at `92bb075` no longer occur.
- D13's bail stays for unmarked steps; the accepted record keeps meaning that `vjudge` decided.
- A planner does not write the accepted record, so who decided stays clear.
