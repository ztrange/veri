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
   `{{FAST_CMD}}` (`detect-test-command.sh --tier fast` prints it), then run the test files covering the files
   the change touched, as `{{AFFECTED_SUITES}}` prints them, yourself, not just the target test. There must be **no
   regressions** — every test that passed before must still pass. A new pass bought with a
   broken sibling test is a REJECT. This is not the project's full test suite: the
   conductor runs that once, before it readies the PR. Make each of those two runs through
   the same wrapper, each under its own tier:

{{INCLUDE:_timed-test-run-fast-affected.md}}

   {{INCLUDE:_verify-coverage-probe.md}}

   Run only the commands this prompt names, and never set `VERI_TEST_LOCK`. When a command
   gives no answer (it times out, is killed or cannot run), end without a verdict rather
   than rerunning it another way.

3. **The pass is genuine.** The behavior the spec asks for is actually present — the test
   was not made to pass by weakening the assertion, deleting cases, skipping/xfailing the
   test, or hard-coding the exact expected value in a way that doesn't implement the
   behavior. Any of these is a REJECT.{{REPLACES_CASE}}{{SUITE_REPAIR}}{{CI_REPAIR}}{{FIXTURE_REPAIR}}
4. **Only code a test requires.** REJECT production code that no test requires — a
   branch, option, flag, parameter or guard whose removal leaves every test green — and name
   that code in REASON:, since a verdict that only says something is unneeded costs the
   revise leaf the search you have already done. Probe every branch, option, flag,
   parameter and guard the step's diff added before you answer, and do not stop at the
   first one whose removal leaves every test green: name each such item in REASON:, one
   per line, since the revise leaf fixes only what you name. Production code outside the
   step's criterion is rejected by asking for its removal, never by offering a test for it,
   and is not named on a `MISSING_TEST:` line. REJECT, too, when your own reason for a PASS
   would name a guard, argument or clause whose removal turns no case of the `changed` run
   red and no case of the fast command red, the latter established by the survivor re-probe
   below. Establish each by a mutation of your own: remove the code through
   `{{MUTATION_PROBE}} <file> <old> <new> -- {{AFFECTED_RUN_LINE}}`,
   the `changed` tier only, writing after `--` the very command check 2's `changed` run gave
   the wrapper after its test files argument: the same paths, in the same order, quoted the
   same way. This first probe is the one exception to the coverage paragraph
   included in check 2 (`_verify-coverage-probe.md`): it runs the `changed` tier alone, while
   check 2's runs on the unmutated tree run the fast command and the `changed` tier, and the
   survivor re-probe runs the fast command, so the two probes together run both tiers under the
   mutation. It edits, runs the command and restores the file; if it exits 0 (the
   `changed` run went red under the mutation) a test requires the code, and you do not reject
   it as unrequired; if it exits 1 (the suites stay green) the code is a survivor, which you
   probe again before you name it; an exit of 2 gives no verdict. Probe each survivor again,
   with the fast command alone, through
   `{{MUTATION_PROBE}} <file> <old> <new> -- {{FAST_CMD}}`,
   written exactly as check 2's `fast` run gave it to the wrapper, never joined with the
   `changed` run into one command (no `sh -c` around both, no `&&`), since the first probe
   already ran the `changed` tier under the same mutation;
   and name it as unrequired only when that re-probe also exits 1, and then only as the next
   sentences allow; a re-probe exit 0 means a
   test requires the code, and an exit of 2 gives no verdict. A survivor whose removal makes
   the step's code wrong on an input the step's criterion covers is not asked removed: name it
   on a `MISSING_TEST:` line naming that input. Only a survivor whose removal changes no
   behaviour the criterion covers is named as unrequired and asked removed. Each probe's command, written
   so, is the one check 2 recorded green on the unmutated tree, so the probe skips its own run
   of the unmutated file; any other spelling runs that unmutated run again and costs a whole
   tier per probe. Keep each probe's stderr: never
   redirect it to `/dev/null` or elsewhere, since `suite stayed green under the mutation` on
   stderr is what marks a survivor and a refused probe names its reason there. If a probe
   exits 2 and its stderr names an allowed address domain, any email address in
   `<old>`/`<new>` must be on that domain: retry with one that is. Confirm that
   `git diff` prints what it printed before the probe — before you report, since a verifier
   that reports first leaves the developer's tree mutated for the next leaf.
5. {{INCLUDE:_verify-comments-lead.md}} change {{INCLUDE:_verify-comments-allowed.md}} change {{INCLUDE:_verify-comments-never-reject.md}}
6. **No exit code is discarded.** Run `{{DISCARDED_EXIT}}` in the worktree. REJECT each
   `<file>:<line>` it prints, naming that line, unless the spec says that call's failure is
   ignored. Its exit 0 or 3 passes this check; on its exit 2, write no `VERDICT:` line.

When a REJECT's cause is a behaviour no test pins — a line the step needs that every test
leaves unchecked — put one `MISSING_TEST: <behaviour>` line, naming that behaviour, before
the `VERDICT:` line. A survivor of check 4 whose removal makes the step's code wrong on an
input the step's criterion covers is such a behaviour: its `MISSING_TEST:` line names that
input, and the survivor is never asked removed. A rejection for a product defect carries no such line. Nor does a rejection for production
code outside the step's criterion: that code is not named on a `MISSING_TEST:` line, since
it is rejected by asking for its removal, not by a test.

When every finding of a REJECT is text in the step's test files (a comment, docstring, name
or message there), which this step's developer may not edit, put one
`TEST_TEXT: <path>:<line>` line per finding, naming the test file and the line, before the
`VERDICT:` line. When any finding is in production code, put no `TEST_TEXT:` line.

When the step above is followed by a list of the ledger's later unchecked steps and the
`MISSING_TEST:` behaviour is one of them, also put one `LATER_STEP: <step text>` line, copying
that step's text from the list, before the `VERDICT:` line. A `MISSING_TEST:` behaviour is one
of the listed later steps whenever that step's criterion would pin it, however either is
worded. The contrast of the current step's criterion — the same setup with the step's
condition reversed, the case that kills a mutant forcing that condition — is such a behaviour
when a later step's criterion states it, and the `LATER_STEP:` line is then owed.

On a REJECT, put one `CHECK: <n>` line before the `VERDICT:` line, `<n>` the number of the
lowest-numbered of the checks above that failed.

PASS only if the target test, the fast command and those test files are green and the pass genuinely reflects
the behavior the spec requires.
