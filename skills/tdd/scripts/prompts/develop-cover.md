{{SHARED}}

## Phase: develop-cover

This is a **refactor** run: the issue's subject is structure, not behaviour, so the step
below names one refactoring to apply later, in the transform phase. Before anything moves,
establish whether the behaviour of the code that step will move is **covered** — whether
some existing test goes red when that behaviour breaks. Write **NO** production code and
**NO** test.

### The step to cover

{{STEP}}

{{INCLUDE:_develop-spec-context-only.md}}

1. Read the step and find the code it will move or reshape.
2. Copy the file first — `cp <file> <file>.orig` — then **break its behaviour by hand**
   with a minimal edit to that production code — remove a
   guard, invert a condition, drop a branch.
3. Run the test files that cover that code, as `{{AFFECTED_SUITES}}` prints them, through the wrapper
   {{INCLUDE:_timed-test-run.md}}:

       {{INCLUDE:_timed-test-run-affected.md}}

   When those files show no red, also run the test command under "The test command" above,
   `{{TEST_CMD}}`.

   Expect red. Note the test that caught the mutation.
4. **Restore** the file exactly — `mv <file>.orig <file>` — and prove the edit is gone: `git diff`
   must print what it printed before the mutation. The working tree must be exactly as you found it.
5. When a break turns no test red, restore the file and try another, different break of the
   code the step will move — in another function or branch of it when it has more than one —
   up to three in all. The first break a test catches is enough for `COVERED: yes`, whatever
   survived before it. Only when three different breaks (or every different break the code
   allows, when it allows fewer) turned no test red is the code not covered: report
   `COVERED: no`. Do not write a test to cover it — that is not this phase's work.
6. Answer `COVERED: unreachable` only for a step that only deletes code no caller reaches,
   with a `PROOF:` naming every caller and why none reaches the code: none exists,
   every caller passes a no-op, or the value is never read.
7. Answer `COVERED: type-only` only for a step that changes only types, with a `PROOF:`
   that is the type-check command you ran green: `npx tsc --noEmit`, `mypy`, or the
   repository's own.
8. A step that moves or reshapes runtime code is never `unreachable` or `type-only`;
   reachable code no test watches is `COVERED: no`.

REPORT-FORMAT cover | keys MUTATION: COVERED: CAUGHT_BY: PROOF: | suite exempt: the leaf mutates and reverts, it runs no suite to report

### Report (last lines of your output)

MUTATION: <file, old text and new text of one break, in one line; one such line per break tried>
COVERED: yes | no | unreachable | type-only
CAUGHT_BY: <the test that went red under the mutation, or NONE on no>
PROOF: <the callers and why none reaches the code, or the type-check command you ran green; NONE otherwise>
