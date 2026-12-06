# Plan for #5215 — A parked issue whose blockers all closed stays parked until a hand release-issue.sh

- [ ] A dispatch pass over a parked issue with one `--blocked-by` issue still open leaves its labels unchanged (no release); pinned in-process in tests/py/unit/test_dispatch.py, faking only the gh boundary ⟦criterion 2⟧
- [ ] A dispatch pass (veri/dispatch.py's step, with no agent step) over a parked issue whose every `--blocked-by` issue is closed releases it as `release-issue.sh` does, removing `parked` and `taken:<lane>`; pinned in-process in tests/py/unit/test_dispatch.py, faking only the gh boundary ⟦criterion 1⟧
- [ ] A dispatch pass over a parked issue with no blocker (a question park, its parked comment carrying no `Blocked by:` line) leaves its labels unchanged (no release); pinned in-process in tests/py/unit/test_dispatch.py, faking only the gh boundary ⟦criterion 3⟧
