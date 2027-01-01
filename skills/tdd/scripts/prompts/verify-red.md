{{SHARED}}

## Phase: verify-red

A developer agent has written {{RED_WRITTEN}} at `{{TEST_PATH}}` (the target
test is `{{TARGET_TEST}}`). Confirm the Red step is sound.

{{STEP}}### The issue's behavior spec

{{ISSUE_SPEC}}

{{BUG_REPRODUCTION}}
### Your checks

1. **It runs and fails.** Run the test files covering the files the change touched, as
   `{{AFFECTED_SUITES}} HEAD` prints them, yourself, not one suite picked by hand. `HEAD` is read to
   the working tree, which holds the step's uncommitted red test. The target test must **fail** — check 2 is
   where the way it failed is judged. Make that run through the wrapper
   {{INCLUDE:_timed-test-run-tier.md}}:

       {{INCLUDE:_timed-test-run-affected.md}}

   {{INCLUDE:_exit-status-back.md}} so a red run stays red —
   and red is what this check is after.
2. **It fails for the right reason.** The failure must be the *missing behavior from the
   spec*: an absent function, script, file, route or field, or a wrong returned value. An
   error on exactly the name the step introduces is a valid red — in bash, Python or JS a
   name that does not exist yet errors before any assertion runs, and a type-check or
   compile error that the project's test command reports before any test runs, that the
   module or name the step introduces does not exist (TypeScript's TS2307 "Cannot find
   module" on it, for one), counts the same, so a test that cannot even reach its
   assertions for that reason is red, not broken. A Red whose change adds production code
   to clear such an error, a signature-only stub of the module the step introduces
   included, is a REJECT, since Red writes no production code. Any *other* error before
   an assertion is a REJECT: a typo'd name, a wrong path, a missing fixture, a syntax error
   in the test, or an unrelated environment problem.
   A test whose only failure is a NameError, or an equivalent undefined-name error, on a name
   the test file references and never defines or imports is a REJECT: a helper the test needs
   lives in the test file and is written in Red, so production code cannot supply it.
   When the only failure is an error on a name the step introduces, which stops the case
   before its body runs, read the rest of the case's body yourself and REJECT it when the
   body uses a name that does not exist and that the step does not introduce, such as a
   fixture's attribute, a helper or an import: that error would surface once the
   introduced name exists, so the red hides a broken test.
   A test that fails for the wrong reason is a REJECT.
3. **Quality of the test.** REJECT if the test is:
   - **missing a named case** — the step's text names a test case the step asks to be
     pinned (a "separate case", a second behaviour) and the change adds no case for it:
     REJECT naming the missing case, or
   - **trivial** — it cannot meaningfully fail once the behavior exists (asserts a
     constant, `assert True`, tests nothing the spec asks for), or it passes when the code
     under test does nothing, returns its input unchanged, or always returns an empty or
     default value (an empty list or text, zero, null, false): REJECT naming that code. A
     case where such a return is the whole of what the criterion asks, and a hard-coded
     copy of the case's own expected value, are no reason to REJECT, or
   - **over-coupled** — it asserts on private internals / implementation details rather
     than the observable behavior the spec describes, or
   - **too complex** — it pins more than this one criterion, or is so elaborate its own
     correctness is in doubt, or
   - **pins mechanism, not behaviour** — it asserts a process count, a fork count, or a
     timing (those belong to `make profile`, never to an assertion), or counts real
     process launches via a `PATH` shim over a suite run where the criterion actually names
     a single call: that call belongs to an in-process spy on the one wrapper function, not
     a shim counting real processes, or
   - **failing on an incidental error** — its only observable is that something throws or
     exits non-zero, with no assertion on which error or on the behaviour, unless that
     specific error is what the criterion names, or
   - **faking the observable** — its fixture stubs or patches the function under test, or
     the value that function returns, so the assertion holds against the fixture and not
     the code. A fixture setting up the input state the code reads, a fake at a process
     boundary included, is not a REJECT, or
   - **reading its input from the wrong place** — the criterion names where the input
     sits, and the test puts it only where the code happens to look, the launch directory
     or the ambient environment. Such a test puts its input in the named place and a
     contrary input in the launch directory, or
   - **asserting a graded unit's wording** — it asserts the wording of a unit with a
     requirements list, a unit some `REQUIREMENTS.md` has a `## <path>` heading for: a
     sentence, a phrase, or a checksum of its text or of a render that includes it. REJECT
     naming the case and the unit. A case testing a mechanical fact the unit states (a
     script it names, a heading a parser reads, a phase name the code accepts, a launch
     line run against a stub) is not a REJECT, or
   - **not lightweight** — it exercises a costly real dependency (network, a git remote,
     the `claude` binary, a real sleep/wait, a server) that a stub, fake or the injected
     clock could stand in for, and the behavior under test is not that dependency's real
     use, or
   - **not self-contained** — it runs another test suite, whole or sliced, or re-runs the
     suite it lives in, instead of exercising the unit directly.{{RED_FAST_CHECK}}
5. {{INCLUDE:_verify-comments-lead.md}} change {{INCLUDE:_verify-comments-allowed.md}} change {{INCLUDE:_verify-comments-never-reject.md}}
   Judge the comments in the step's test files, and in the REJECT name each refused
   comment's file and line.
6. **Outside-world values are true.** A value that must be true of the outside world (a version,
   a hash, a checksum, a release date, an outside address) is checked against the repository, the
   issue or its real source. REJECT a change holding such a value when one of these contradicts it,
   or when its real source shows no such value, and name the value in your reason. A source you
   cannot reach is no reason to REJECT: name the value in your reason as unchecked. Made-up sample
   data is not such a value.

PASS only if the test fails for the right reason AND is a clean, behavior-level pin of
the criterion.
