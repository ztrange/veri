# Plan for #5214 — park writes the blocked-by list in three formats

- [x] `issue_body.add_blocker` on a body whose `## Blocked by` section holds the bare line `#12`, with new `"34"`, returns the section with `- #34` on the line after `#12` (a unit case in `tests/py/unit/test_issue_body.py`) ⟦criterion 1⟧ ⟂ refactor pending
- [ ] `issue_body.add_blocker` on a body whose `## Blocked by` section holds the line `https://github.com/<owner>/<repo>/issues/12`, with new `"34"`, places `- #34` on the line after the URL (a unit case in `tests/py/unit/test_issue_body.py`) ⟦criterion 2⟧
- [ ] `add_blocker` called twice (new `"34"`, then `"56"`) on a `## Blocked by` section holding `#12`, then read back with `issue_body.blockers(body, "")`, yields `[12, 34, 56]`, each once, in that order (a unit case in `tests/py/unit/test_issue_body.py`) ⟦criterion 3⟧
