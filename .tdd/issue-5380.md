# Plan for #5380 — `covering_tests.ids` checks only an id's path; the pin check also checks that its case exists

- [ ] The existing unit cases that hand `covering_tests.ids` (directly, or through red-half's or revise's `COVERING_TESTS:` line) a `<path>::<case>` id whose file is not on disk are updated so the named file exists and defines the named case, written where the call reads it (the worktree for red-half and revise, the working directory for a direct `covering_tests.ids` call), each case keeping what it asserts; test-only, no production change ⟦diff-checked⟧ ⟦criterion 1⟧
- [ ] `covering_tests.ids` raises `ValueError` for `a_test.py::nope` when tracked `a_test.py` does not define `nope`, the case refused by the same rule `verify_prompt_pins.pin_ids_refusal` refuses that id with (a small case, no git) ⟦criterion 1⟧
- [ ] `covering_tests.ids` still returns, unrefused, an id whose case its tracked file defines and a bare tracked path (a small case, no git) ⟦criterion 1⟧
