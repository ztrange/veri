# Plan for #5027 — dispatch.sh relaunches a bailed issue while a hand-run lane works in its .tdd/wt/<n>

- [x] Given a free slot and a solvable queue whose first issue `<n>` has no live conductor but a process (a pid other than dispatch's own) with its working directory inside `.tdd/wt/<n>`, dispatch does not launch `<n>`, prints a skip line naming `<n>` and that pid, and launches the next solvable issue ⟦criterion 1⟧
- [x] Given a free slot and a solvable queue whose first issue `<n>` has no live conductor and whose only process inside `.tdd/wt/<n>` is dispatch's own pid, dispatch launches `<n>` and prints no skip line for it ⟦criterion 1⟧
- [x] deviated from tests-frozen at step 1: test-only edit passed the blind diff verifier — the shared FakeWorld needed a do-nothing occupants method once production calls it; the red test's assertions are unchanged ⟦human-owed⟧ ⟦deviation tests-frozen⟧ ⟦criterion 1⟧
