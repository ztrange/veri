# Plan for #5740 — PRD 052.3: prune test_github.py's rename-coupled cases

- [ ] In `skills/tdd/scripts/tests/py/unit/test_github.py`, the case `test_a_failed_graphql_gh_call_carries_gh_stderr_in_the_no_answer_detail_only_when_the_call_asked_for_it_piped_3651` drives `github.gh_list` under `VERI_GH_DRIVER=graphql` instead of naming `github.GraphQLAdapter`, keeping its assertion that the `NoAnswer` detail is gh's piped stderr; with `GraphQLAdapter` renamed in `skills/tdd/scripts/veri/github.py` only, the file passes; test-only, no production change, the case stays small ⟦diff-checked⟧ ⟦criterion 1⟧
- [ ] Outside `skills/tdd/scripts/tests/` the branch's diff adds no line save import lines: no production file is changed by this run ⟦diff-checked⟧ ⟦criterion 2⟧
- [ ] No top-level name or module under `skills/tdd/scripts/veri/` is deleted by the run, so none is left named by code ⟦diff-checked⟧ ⟦criterion 3⟧
- [ ] No case is deleted from `skills/tdd/scripts/tests/py/unit/test_github.py` (the one rename-coupled case is rewritten in place), so no deleted case is owed a PR-body entry ⟦diff-checked⟧ ⟦criterion 4⟧
