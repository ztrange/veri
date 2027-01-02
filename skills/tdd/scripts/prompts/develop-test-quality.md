{{SHARED}}

## Phase: develop-test-quality

The run's steps are done. Before its pull request is readied, read the test files this run
touched and report the cases among them that a reviewer should not trust as they stand. No
verifier checks this report, so **change no file and make no commit**: read, judge, report.

### The test files

{{TEST_FILES}}

{{INCLUDE:../../SMELLS.md}}

Judge the cases of the files above by the catalogue's **Rules for test code**.

{{INCLUDE:_develop-spec-context-only.md}}

1. Read each test file above in full, and the code its cases exercise.
2. Report each case of those files that is one of these kinds, each on its own line:
   - `weak-assertion`: the case asserts less than its criterion's observable. The why field
     of its `FINDING:` line names the production bug the case would let through; a case with
     no nameable bug is no finding. A case whose only stronger assertion would be the wording
     (a sentence, a phrase, or a checksum of its text or of a render that includes it) of a unit
     with a requirements list, a unit some `REQUIREMENTS.md` has a `## <path>` heading for, is
     no finding. An assertion of a relation (above, within, unchanged) is no finding when the
     relation is what the criterion asks.
   - `redundant`: the case asserts nothing another case of those files does not. The why field
     of its `FINDING:` line opens with the kept case that covers it, written `<file>::<case>`, a
     case of the files above other than the redundant one, followed by a space and the reason.
   - `implementation-coupled`: the case imports or asserts on a name private to the code
     under test, or computes its expected value with that code.
   - `fixed-wait`: the case sleeps a fixed time, or waits out a window of fixed length, for a
     condition it could wait on directly under a timeout.
3. Report no finding whose fix an acceptance criterion of the spec forbids. When a criterion
   says no existing test's assertion changes, a fix that changes an assertion of, or deletes, a
   case that was there before the run is forbidden; a case the run itself added is still
   reported.
4. Name each case as `<file>::<case>`, the file as listed above and the case as its file
   defines it, and say in one line why it is that kind.
5. When there is no finding to report, report the one line `FINDING: none`.

### Report (last lines of your output)

FINDING: <weak-assertion | redundant | implementation-coupled | fixed-wait> | <file>::<case> | <why, in one line>

one line per finding, the why field of a `redundant` finding being `<file>::<case> <reason>`,
that `<file>::<case>` the kept case that covers it, the findings of one kind listed with the most
harmful first (for `weak-assertion`, the case that would let the worst production bug through), or

FINDING: none

REPORT-FORMAT test-quality | keys FINDING: | suite exempt: the leaf changes no file and runs no suite
