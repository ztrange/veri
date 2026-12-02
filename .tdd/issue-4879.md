# Plan for #4879 — PRD 033.5a.3: with Pull Requests down, step 2.3 opens no draft PR and the run goes on

- [x] criterion 1: repairs the fixture 'publish' in skills/tdd/scripts/tests/py/unit/test_plan_publish.py, reproduced by a case in skills/tdd/scripts/tests/py/unit/test_plan_publish.py ⟦fixture-repair⟧ ⟦added⟧ ⟦criterion 1⟧
- [x] fix the full-suite failure: skills/tdd/scripts/tests/py/unit/test_plan_publish.py ⟦suite-repair⟧ ⟦criterion 1⟧
- [x] fix the full-suite failure: skills/tdd/scripts/tests/py/unit/test_plan_publish.py ⟦suite-repair⟧ ⟦criterion 1⟧
- [x] `plan-publish.sh <n>`, with `.tdd/github-outage` in the main working tree naming Pull Requests, makes no `gh` call on `repos/{owner}/{repo}/pulls` (neither the PR-list read nor the draft-PR POST), calls no `stack-branch.sh`, still posts its comments and launches verify-plan, and settles `pr_url=issue#<n>` ⟦criterion 1⟧ ⟂ retired already holds
- [x] fix the full-suite failure: skills/tdd/scripts/tests/py/unit/test_plan_publish.py ⟦suite-repair⟧ ⟦criterion 1⟧
- [x] `plan-publish.sh <n>`, with `.tdd/github-outage` naming components that do not include Pull Requests (e.g. Issues only), still reads the branch's PR list and opens the draft PR, settling its url as `pr_url` ⟦criterion 1⟧
- [x] `event.sh done pr=issue#<n>` under `VERI_EVENT_STRICT=1` exits 0 and writes the event, `veri/event_table.py` declaring `done`'s `pr` as a url or `issue#<digits>` ⟦criterion 1⟧
- [x] `event.sh done` under `VERI_EVENT_STRICT=1` with `pr=issue#`, `pr=issue#x` or `pr=issue` exits 2 and writes no event ⟦criterion 1⟧
- [x] `pr-finish.sh <n>`, with `.tdd/github-outage` in the main working tree naming Pull Requests, reads no PR list and writes its `done` event with `pr=issue#<n>` ⟦criterion 1⟧ ⟂ refactor pending
- [ ] `skills/tdd/SKILL.md#2. Scope & plan → the ledger` states in step 2.3 that while `.tdd/github-outage` names Pull Requests the step opens no draft PR and the run goes on, the run's `done` event then carrying `pr=issue#<n>` (ON8) ⟦skill-edit⟧ ⟦criterion 1⟧
- [ ] nothing the branch touches names a repository, issue, branch, label or person beyond veri's own placeholders ⟦diff-checked⟧ ⟦criterion 2⟧
