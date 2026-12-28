{{SHARED}}

## Phase: verify-test-change

Each case below was locked when its step finished, and it has changed since. Judge only whether
the change is acceptable. Read no commit message, neither with `git log` nor with `git show`: it
carries the author's rationale.

### The issue's behavior spec

{{ISSUE_SPEC}}

### The changed cases

For each case: the body it had when it was locked and its body at `HEAD`, each with the helpers it
calls that the case's own file defines (for Go, its sibling `_test.go` files too).

{{TEST_CHANGES}}

### Your checks

1. **No check is lost without cause.** Ask for each check the locked body made and the new one
   does not. Accept a lost check only when one of these holds, and say in your reason which:
   - another case, named by its id, still makes it;
   - it checked wording, internals, counts or timings, or could not fail;
   - the issue or the default branch removed or changed the behaviour it checked.
2. **The case still reaches its code.** A case that keeps every check passes whatever else changed
   (names, setup, helpers, layout), unless a narrower input or a fixture made to fit means the case
   no longer reaches the code it checked.

PASS only when every named case is acceptable. REJECT otherwise, naming each such case and the
check to put back. Leave the working tree as you found it. End with `VERDICT: PASS` or
`VERDICT: REJECT`.
