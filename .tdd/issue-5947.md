# Plan for #5947 — replan.py: one git returncode guard in phased_base, not one per call

- [x] Extract Function: `phased_base`'s two git calls in `skills/tdd/scripts/veri/replan.py` (`git log` and `git show`) run through one helper holding the single returncode guard that makes `phased_base` return 2, so `test "$(grep -c 'returncode' skills/tdd/scripts/veri/replan.py)" -le 1` holds (it is false before, at 2); `replan.sh phased-base <n> <STEP>` keeps its arguments, exit codes (0 / 2 / refuse) and sha output, and no other file changes ⟦criterion 1⟧
- [ ] Behaviour unchanged: `make test TESTS="$(grep -rl replan skills/tdd/scripts/tests/py | tr '\n' ' ')"` passes ⟦full-suite⟧ ⟦criterion 2⟧
