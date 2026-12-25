# Plan for #6317 — List the repository's files in one place

- [x] Extract Function: `skills/tdd/scripts/veri/git.py` gains one function, `tracked_files(cwd=None)`, returning exactly `out("ls-files", "-z", cwd=cwd).split("\0")` (same list, trailing empty string included when there is one, and the same `GitFailed`), listed in the module docstring's Interface, and the four sites call it in place of their own listing: `refactor_owed.py` `repeats` (with `cwd=cwd`) and `step_line`, `refactor_touched.py` `named_files`, `verify_prompt_touching.py` `_tree_files`; every other `ls-files` call stays as it is and no test file changes. Predicate, false before and true after: `[ "$(grep -rnE 'out\("ls-files", "-z"(\)|, cwd=)' skills/tdd/scripts/veri/ --include=*.py | cut -d: -f1)" = skills/tdd/scripts/veri/git.py ]` ⟦criterion 1⟧
- [x] No test's assertion changes anywhere on the branch ⟦diff-checked⟧ ⟦criterion 2⟧
- [x] `make test` passes ⟦full-suite⟧ ⟦criterion 2⟧
