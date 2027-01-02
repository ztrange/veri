# Plan for #6896 — Two clock reads make a GitHub check fail now and then

- [x] One poll of `detach-command.sh wait` judges `--total`, the run-alive mark and the call's own limit by one reading of the clock: with a clock whose first reading is before both limits and whose next is past both, that poll answers "keep waiting" and the next one answers 2, never 3; pinned by one small case in `skills/tdd/scripts/tests/py/unit/test_detach_command.py`, with `time.time` faked ⟦criterion 1⟧ ⟂ refactor pending
