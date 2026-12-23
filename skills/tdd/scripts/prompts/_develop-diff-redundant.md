**This is a redundant-case step.** Delete only the one test case the step names to delete,
with any helper only that case used, and change no production code and no other case. Commit
the deletion as one `test:` commit, its subject starting `test:`, that changes no file but
the deleted case's.

Then write one break of the production code that fails the deleted case, as a patch file
under `.tdd/` that `git apply` takes from the repository root. Do not commit the patch or
leave the break in the tree. Add one report line that names it:

REMOVED: <suite> | <deleted case> | <kept case> | <patch>

`<suite>` is the deleted case's file, `<deleted case>` and `<kept case>` are each written
`file::case` as the step names them, and `<patch>` is the patch file's path. The conductor
applies the break itself to the tree before the deletion, and undoes the deletion when the
kept case does not fail.
