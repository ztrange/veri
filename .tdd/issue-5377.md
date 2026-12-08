# Plan for #5377 — forget_lowering() crashes when called outside ceiling.py main: bare import load_timeouts

- [ ] `ceiling.forget_lowering()`, called in-process after `import ceiling` with `ceiling.LEG` absent from `sys.path` (not through `ceiling.main`), removes the file `VERI_TEST_LOAD_FILE` names, getting `load_timeouts` through `leg_budget.load_timeouts_module()`; pinned by a small in-process case in `skills/tdd/scripts/tests/py/unit/test_ceiling.py` ⟦criterion 1⟧
- [ ] `ceiling.forget_lowering()`, called the same way (in-process, `ceiling.LEG` absent from `sys.path`) when no file exists at `VERI_TEST_LOAD_FILE`, returns without writing to stdout or stderr and without raising; pinned by a small in-process case in `skills/tdd/scripts/tests/py/unit/test_ceiling.py` ⟦criterion 2⟧
