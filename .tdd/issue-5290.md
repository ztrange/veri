# Plan for #5290 — wait_ci caps the wait at 540/600 s with no way to configure it for slow CI

- [x] With `VERI_CI_CEILING=1800`, `wait-ci.sh <pr-url> 1500 1500 <head-sha>` records a deadline 1500 s past its first call, not 600 s: the knob raises the total cap ⟦criterion 1⟧
- [x] With `VERI_CI_CEILING=1800`, `wait-ci.sh <pr-url> 1500 1500 <head-sha>` keeps polling a pending PR until 1500 s into the call, not 540 s: the knob raises the slice cap too ⟦criterion 1⟧
- [x] With `VERI_CI_CEILING=1800` and no total given, the deadline computed as twice the mean of the last 5 CI runs is capped at 1800 s, not 600 s, so the Draft PR stage's wait on a slow CI is raised too
- [x] A malformed `VERI_CI_CEILING` (not a non-negative whole number) makes `wait-ci.sh` warn on stderr naming the knob and its value, and exit 2, as a malformed `VERI_CI_HEAD_WAIT` does ⟦criterion 2⟧
- [x] With `VERI_CI_CEILING` unset, an explicit slice above 540 is still capped at 540 s and an explicit total above 600 at 600 s (already pinned by existing cases in `skills/tdd/scripts/tests/py/unit/test_wait_ci.py`) ⟦criterion 2⟧ ⟂ retired already holds
