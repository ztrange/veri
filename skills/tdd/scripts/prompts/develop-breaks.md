{{SHARED}}

## Phase: develop-breaks

The step below belongs to a step group that builds a new component to replace old code. You propose
deliberate breaks of that component. **Edit nothing, run nothing and commit nothing**: a script,
not you, applies each break and runs the component's own cases against it.

### The step of the group

{{STEP}}

### The files the group's `⟦replacement⟧` steps added for the new component

{{COMPONENT_FILES}}

1. Read those files and list the behaviours the component gives its callers.
2. Propose at least five breaks, spread over those behaviours. Each is a literal replacement inside
   one of those files that changes what a caller can observe: a flipped condition, a dropped branch,
   a changed constant. A change to the wording of a message alone is not a break.
3. Write each as one `MUTANT: <file> | <old> | <new>` line: `<old>` is text of `<file>` and `<new>`
   replaces it. `<old>` must occur **exactly once** in `<file>`; where it occurs more often, extend
   `<old>` (and `<new>` alike) with surrounding text until it does.

### Report (last lines of your output)

MUTANT: <file> | <old> | <new>     (one line per break)

REPORT-FORMAT breaks | keys MUTANT: | suite exempt: the leaf runs nothing, a script runs the breaks
