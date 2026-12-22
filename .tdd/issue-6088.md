# Plan for #6088 — stack_tag.py: the stack-tag: message prefix is named once

Refactor-kind run: the refactoring step's criterion is the shell predicate it names, false before the step and true after it.

- [ ] Replace Magic Literal in `skills/tdd/scripts/veri/stack_tag.py`: the message prefix `stack-tag: `, written out 11 times, becomes one module constant `PREFIX`, as `issue_worktree.py` and `add_ledger_step.py` have; the eight `entry.refuse` calls pass `prefix=PREFIX` and the three `print` calls build their message from it, every message on stderr and every exit code unchanged. Predicate: `[ "$(grep -c 'stack-tag: ' skills/tdd/scripts/veri/stack_tag.py)" = 1 ]` ⟦criterion 1⟧
- [ ] No test's assertion changes: no file under `skills/tdd/scripts/tests/` is changed anywhere on the branch ⟦diff-checked⟧ ⟦criterion 2⟧
- [ ] `make test` passes ⟦full-suite⟧ ⟦criterion 2⟧
