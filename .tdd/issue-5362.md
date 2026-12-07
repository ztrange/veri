# Plan for #5362 — ready-check.sh and preflight read a trailing # comment on an on: line as a trigger

- [x] `trigger_lines("on:\n  push: # pull_request later\n")` in `skills/tdd/scripts/veri/ci_on_pr.py` yields no line containing `pull_request` (the YAML before a `#` only), so `ready_check.triggers_on("pull_request")` is False on a default branch holding that workflow, pinned in `skills/tdd/scripts/tests/py/unit/test_ready_check.py` ⟦criterion 1⟧
- [x] `ready_check.triggers_on("push")` stays True on a default branch holding the workflow whose `on:` is `push: # pull_request later`, pinned in `skills/tdd/scripts/tests/py/unit/test_ready_check.py` ⟦criterion 1⟧ ⟂ retired already holds
- [x] `preflight_baseline.push_workflow_name` returns None for a lone workflow whose `on:` is `pull_request: # also push later`, pinned in `skills/tdd/scripts/tests/py/unit/test_preflight_baseline.py` ⟦criterion 2⟧
- [ ] `preflight_baseline.push_workflow_name` still names a lone workflow whose `on:` is `push: # main only`, pinned in `skills/tdd/scripts/tests/py/unit/test_preflight_baseline.py` ⟦criterion 2⟧
