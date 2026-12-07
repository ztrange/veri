# Plan for #5351 — wait-ci.sh counts a comment mentioning pull_request as a trigger, refuses, and the merge loses its lock

- [x] wait-ci.sh's pull_request workflow lookup, on a repo with a.yml triggered `on: pull_request:` and b.yml whose `on:` block holds only `workflow_run:` plus a full-line `#` comment mentioning pull_request, finds a.yml as the one workflow instead of refusing with exit 2 ⟦criterion 1⟧ ⟂ refactor pending
- [ ] a workflow whose `on:` block mentions pull_request only in text after `#` on a key's line (e.g. `workflow_run: # not a pull_request trigger`) is not counted as a pull_request trigger ⟦criterion 1⟧
- [ ] a queued merge whose wait-ci.sh gate exits 2 because the pull_request workflow lookup refused (WorkflowNotFound) leaves the merge lock held and its token file in place ⟦criterion 2⟧
- [ ] a queued merge whose wait-ci.sh gate exits 1 (red CI) still releases the merge lock and removes its token file ⟦criterion 2⟧
