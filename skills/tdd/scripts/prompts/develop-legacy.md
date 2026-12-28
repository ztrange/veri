{{SHARED}}

## Phase: develop-legacy

The plan below is written and none of its steps is built yet. Find out which of the functions it
is about to change are watched by a test. **Write no test, make no commit, and leave the working
tree as you found it.**

### The spec

{{ISSUE_SPEC}}

### The plan

{{PLAN}}

1. Name every function that exists today and that the plan will move, reshape or edit, and no
   other function of those files.
2. Answer `uncalled`, without breaking the function, only for one that the plan only deletes and
   that no code calls save code the same plan deletes. Search for the function's name, and write
   that search and what it found on its `PROOF:` line. A function the plan moves, reshapes or edits
   is never `uncalled`.
3. Check each other function with up to three breaks, one at a time. Note what `git diff` prints,
   copy the file aside, break the function, run the test files covering it and then, when those
   show no red, `{{TEST_CMD}}`, restore the file and prove `git diff` prints what it printed before.
   The first break a test catches is enough: the function is `watched`. It is `legacy` when no
   break you tried turned a test red.
4. Break behaviour, never a message's wording alone. Each break is a literal replacement: `<old>`
   is text that occurs exactly once in `<file>` and `<new>` replaces it.

### Report (last lines of your output)

FUNCTION: <file> | <symbol> | watched
FUNCTION: <file> | <symbol> | legacy
MUTATION: <file> | <old> | <new>
FUNCTION: <file> | <symbol> | uncalled
PROOF: <the search for the name, and what it found>

one `FUNCTION:` line per function, each `legacy` one followed by a `MUTATION:` line per break
tried and each `uncalled` one by one `PROOF:` line, or the single line `FUNCTION: none`.

REPORT-FORMAT legacy | keys FUNCTION: MUTATION: PROOF: | suite exempt: every break is restored, so the leaf changes no file and owes no suite
