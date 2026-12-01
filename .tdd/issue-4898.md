# Plan for #4898 — A refused revise-green attempt leaves its frozen-file change in the tree, so every later attempt is refused too

- [x] `tests-frozen.sh restore --step` returns a recorded test file changed since the record to its kept content, leaves a changed production file as it is, and `check --step` then exits 0 ⟦criterion 1⟧
- [x] `tests-frozen.sh restore --step` removes an untracked test file outside the record, and exits 0 when nothing differs ⟦criterion 1⟧
- [x] On a revise-green attempt `tests-frozen.sh check --step` refuses, `revise.py` runs `tests-frozen.sh restore --step` after writing the reason, and the reason says the change was reverted ⟦criterion 2⟧
- [x] A `tests-frozen.sh restore --step` exit 2 after a refused revise-green attempt stops `revise.py` with exit 2 ⟦criterion 2⟧
- [x] `REVISE.md` sub-step 4, `SCRIPTS.md`'s `tests-frozen.sh` entry and their `REQUIREMENTS.md` rows state the restore ⟦criterion 3⟧
