# Plan for #6282 — Name the baseline's temporary-folder setting once

- [ ] Replace Magic Literal: in `skills/tdd/scripts/veri/preflight.py` the setting's name `"VERI_BASELINE_TMPDIR"`, written out at two sites in `run`, becomes `conductor_launch.BASELINE_TMPDIR`, the constant `conductor_launch.py` already defines, which is listed under `## conductor_launch` in `skills/tdd/scripts/veri/README.md`; behaviour unchanged, no test file edited — predicate, false before and true after: `[ "$(grep -rl 'VERI_BASELINE_TMPDIR' skills/tdd/scripts/veri/ --include=*.py)" = skills/tdd/scripts/veri/conductor_launch.py ] && [ "$(grep -rn 'VERI_BASELINE_TMPDIR' skills/tdd/scripts/veri/ --include=*.py | wc -l)" -eq 1 ]` ⟦criterion 1⟧
- [ ] No test's assertion changes: the branch's diff edits no file under `skills/tdd/scripts/tests/` ⟦diff-checked⟧ ⟦criterion 2⟧
- [ ] `make test` passes ⟦full-suite⟧ ⟦criterion 2⟧
