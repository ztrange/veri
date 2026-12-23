{{SHARED}}

## Phase: develop-structural

{{INCLUDE:_develop-structural-pass.md}} Apply the **one candidate** below and
commit it. Behaviour does not change: every test that was green stays green, and **no test
file is touched**.

### The candidate to apply

{{STEP}}

### Bounds

Change only the files this issue touched, with one exception: for a candidate naming the Large
Module smell you may also add new non-test source files, each in the directory and with the
extension of a file the candidate names. The files this issue touched:

{{TOUCHED_FILES}}

A transform that needs any other file outside that list is not this pass's to apply: leave the
tree as you found it and say so in your report as one `SKIPPED: <why>` line.

{{INCLUDE:../../SMELLS.md}}

{{INCLUDE:_develop-spec-context-only.md}}

1. Apply exactly the candidate above — no other transform, no behaviour change.
2. {{INCLUDE:_develop-run-affected.md}}
3. Commit this one transform as its own commit, as `refactor: <what changed> (#<issue>)`.
   Never modify a test file: a transform commit that touches one is rejected. Name in that
   commit, in its subject or its body, the catalogue refactoring the candidate names, or, for a
   candidate that names none, the catalogue refactoring you apply, by its name in the catalogue
   above.

{{INCLUDE:_develop-transform-suite-report.md}}

If you skipped the candidate for the bound above, report that instead, as one `SKIPPED: <why>` line.

REPORT-FORMAT skipped | keys SKIPPED: | suite exempt: the candidate needs a file outside the list, so nothing ran
