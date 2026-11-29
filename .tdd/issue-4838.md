# Plan for #4838 — dispatch.sh ends its watch on queue-empty or queue-blocked while a just-ended run is still pending

- [ ] An empty queue with a pending run (no live conductor, exited under 30 s) prints no `queue-empty` and does not exit 3, and a later poll prints that run's `done`, `bail` or `silent-exit` line (a unit case in `tests/py/unit/test_dispatch*.py`, in-process with FakeWorld, no production change beyond `veri/dispatch.py`) ⟦criterion 1⟧
- [ ] A blocked queue with a pending run and no free slot prints no `queue-blocked` until the pending run's closing line is reported (a unit case in `tests/py/unit/test_dispatch*.py`, in-process with FakeWorld) ⟦criterion 2⟧
