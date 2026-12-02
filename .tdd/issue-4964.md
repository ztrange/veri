# Plan for #4964 — dispatch.sh prints queue-empty while a conductor restart is in flight

- [ ] With an empty (unreadable-empty) queue, no live conductor, `state.seen` and `state.pending` empty, and one run worktree for which the world fake's `restarting(issue)` is true, `dispatch.step` prints no `queue-empty` and returns code `None` (keeps watching); pinned by a new small case in `skills/tdd/scripts/tests/py/unit/test_dispatch_step.py` that fails on the current code ⟦criterion 1⟧
- [ ] With an empty (unreadable-empty) queue, no live conductor and no restarting run, `dispatch.step` still prints `queue-empty` and returns 3; pinned by a small case in `skills/tdd/scripts/tests/py/unit/test_dispatch_step.py` ⟦criterion 2⟧
