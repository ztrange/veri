# Plan for #6088 — stack_tag.py: the stack-tag: message prefix is named once

Refactor-kind run: the refactoring step's criterion is the shell predicate it names, false before the step and true after it.

- [x] Replace Magic Literal in `skills/tdd/scripts/veri/stack_tag.py`: the message prefix `stack-tag: `, written out 11 times, becomes one module constant `PREFIX`, as `issue_worktree.py` and `add_ledger_step.py` have; the eight `entry.refuse` calls pass `prefix=PREFIX` and the three `print` calls build their message from it, every message on stderr and every exit code unchanged. Predicate: `[ "$(grep -c 'stack-tag: ' skills/tdd/scripts/veri/stack_tag.py)" = 1 ]` ⟦criterion 1⟧
- [x] No test's assertion changes: no file under `skills/tdd/scripts/tests/` is changed anywhere on the branch ⟦diff-checked⟧ ⟦criterion 2⟧
- [x] The characterization cases #6097 added to `skills/tdd/scripts/tests/py/unit/test_stack_tag.py` are deleted, now that every refactoring step is done, and nothing else is changed: `test_an_already_tagged_issues_skip_report_starts_with_the_stack_tag_prefix`, `test_a_failed_tag_fetch_refusal_starts_with_the_stack_tag_prefix`, `test_a_no_version_tag_refusal_starts_with_the_stack_tag_prefix` ⟦diff-checked⟧ ⟦criterion 3⟧
- [ ] `make test` passes ⟦full-suite⟧ ⟦criterion 2⟧
