# Plan for #4838 — dispatch.sh ends its watch on queue-empty or queue-blocked while a just-ended run is still pending

- [x] An empty queue with a just-ended pending run (no live conductor, exited under 30 s) prints no `queue-empty` and does not exit 3, and a later poll prints that run's `done`, `bail` or `silent-exit` line (a unit case in `tests/py/unit/test_dispatch*.py`, in-process with FakeWorld) ⟦criterion 1⟧
- [x] An empty queue with any other kind of run in `state.pending` (a run still in preflight or restarting, with no live conductor counted) prints no `queue-empty` and does not exit 3 (a unit case in `tests/py/unit/test_dispatch*.py`, in-process with FakeWorld) ⟦criterion 1⟧
- [x] A blocked queue with a pending run and a free slot (target 2, pending `7`, no live run) prints no `queue-blocked` until the pending run's closing line is reported (a unit case in `tests/py/unit/test_dispatch*.py`, in-process with FakeWorld) ⟦criterion 2⟧
- [x] A blocked queue with a pending run and no free slot prints no `queue-blocked` until the pending run's closing line is reported (a unit case in `tests/py/unit/test_dispatch*.py`, in-process with FakeWorld) ⟦criterion 2⟧
