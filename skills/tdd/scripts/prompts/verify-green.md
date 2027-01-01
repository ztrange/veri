{{SHARED}}

## Phase: verify-green

A developer agent has written the implementation intended to make the target test
`{{TARGET_TEST}}` at `{{TEST_PATH}}` pass. Confirm the Green step is a genuine pass.

{{STEP}}### The issue's behavior spec

{{ISSUE_SPEC}}

### Your checks

1. **The target test passes.** Run `{{TARGET_TEST}}` yourself; it must pass. Make that run
   through the wrapper {{INCLUDE:_timed-test-run.md}} and names the
   tier it belongs to:

       {{TIMED_TEST_RUN}} target '{{TEST_PATH}}' <the command that runs the target test>

   {{INCLUDE:_exit-status-back.md}} so a red run stays red.
2. **The fast command and the test files covering the change are green.** Run the fast command,
   `{{FAST_CMD}}` (`detect-test-command.sh --tier fast` prints it), then run the test files covering
   the files the change touched, as `{{AFFECTED_SUITES}} HEAD` prints them, yourself, not just the
   target test. `HEAD` is read to the working tree, which holds the step's uncommitted change: the
   same range the conductor's pre-run used. There must be **no regressions** — every test that
   passed before must still pass. A new pass bought with a broken sibling test is a REJECT. This is
   not the project's full test suite: the conductor runs that once, before it readies the PR. Make
   each of those two runs through the same wrapper, each under its own tier:

{{INCLUDE:_timed-test-run-fast-affected.md}}

   {{INCLUDE:_verify-coverage-probe.md}}

   Run only the commands this prompt names, and never set `VERI_TEST_LOCK`. When a command
   gives no answer (it times out, is killed or cannot run), end without a verdict rather
   than rerunning it another way.

3. **The pass is genuine.** The behavior the spec asks for is actually present as far as the
   step's tests exercise it — the test was not made to pass by weakening the assertion,
   deleting cases, skipping/xfailing the test, or hard-coding the exact expected value in a
   way that doesn't implement the behavior. Any of these is a REJECT.
   When a section headed Earlier frozen cases this step changed appears further down, judge its
   diffs here: each is the full diff of a test case an earlier step froze, setup and fixtures
   included, not only its assertion lines. REJECT, naming the case, if a change weakens what the
   case checks: a narrower input, a removed or loosened setup step, a fixture made to fit, or a
   case that no longer reaches the code it pinned.{{REPLACES_CASE}}{{SUITE_REPAIR}}{{CI_REPAIR}}{{FIXTURE_REPAIR}}
5. {{INCLUDE:_verify-comments-lead.md}} change {{INCLUDE:_verify-comments-allowed.md}} change {{INCLUDE:_verify-comments-never-reject.md}}
6. **No exit code is discarded.** Run `{{DISCARDED_EXIT}}` in the worktree. REJECT each
   `<file>:<line>` it prints, naming that line, unless the spec says that call's failure is
   ignored. Its exit 0 or 3 passes this check; on its exit 2, write no `VERDICT:` line.
7. **Outside-world values are true.** A value that must be true of the outside world (a version,
   a hash, a checksum, a release date, an outside address) is checked against the repository, the
   issue or its real source. REJECT a change holding such a value when one of these contradicts it,
   or when its real source shows no such value, and name the value in your reason. A source you
   cannot reach is no reason to REJECT: name the value in your reason as unchecked. Made-up sample
   data is not such a value.

For every finding of a REJECT that is text in the step's test files (a comment, docstring,
name or message there), which this step's developer may not edit, put one
`TEST_TEXT: <path>:<line>` line, naming the test file and the line, before the
`VERDICT:` line, whatever the REJECT's other findings are, production code findings
included. Put no `TEST_TEXT:` line for a finding in production code.

On a REJECT, put one `CHECK: <n>` line before the `VERDICT:` line, `<n>` the number of the
lowest-numbered of the checks above that failed.

PASS only if the target test, the fast command and those test files are green and the pass genuinely reflects
the behavior the step's tests pin.
