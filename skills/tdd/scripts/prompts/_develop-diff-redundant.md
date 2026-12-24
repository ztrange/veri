**This is a redundant-case step.** Delete only the test cases the step names to delete,
with any helper only those cases used, and change no production code and no other case.
Commit all the deletions as one `test:` commit, its subject starting `test:`, that changes
no file but the deleted cases'.

Then, for each deleted case, write one break of the production code that fails it, as a
patch file of its own under `.tdd/` that `git apply` takes from the repository root. Do not
commit a patch or leave a break in the tree. Add one report line per deleted case that
names its patch:

REMOVED: <suite> | <deleted case> | <kept case> | <patch>

`<suite>` is the deleted case's file, `<deleted case>` and `<kept case>` are each written
`file::case` as the step names them, and `<patch>` is that case's patch file's path. The
conductor applies each break itself to the tree before the deletions, and restores a case
whose kept case does not fail; the other cases stay deleted.
