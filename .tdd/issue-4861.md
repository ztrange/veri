# Plan for #4861 — trace-rows allows NOT-CODE for third-party tool behaviour an ADR records

- [x] `skills/tdd/scripts/prompts/trace-rows.md` tells the leaf to answer `NOT-CODE <id> <file>:<line>` for a claim stating the behaviour of a tool outside the repository that an architecture decision record at `HEAD` records, naming that record's line; such a claim no ADR records stays `UNTRACED`, and a claim about code in the repository stays `TRACED` or `UNTRACED` (requirements TRW2 reworded, TRW3 new) ⟦skill-edit⟧ ⟦criterion 1⟧
