# Plan for #5375 — plan_reverify.py never matches a PASS verdict: events.jsonl stores "issue" as a string, so every resume re-verifies the plan

- [x] `plan-reverify.sh issue-<n>.md` exits 3 when `events.jsonl` holds a plan PASS verdict whose `issue` is the string `"<n>"` and whose `ts` postdates the last `plan:` commit, pinned by a case in `skills/tdd/scripts/tests/py/unit/test_plan_reverify.py` whose event carries a string `issue` (a small in-process case, git faked) ⟦criterion 1⟧ ⟂ refactor pending
