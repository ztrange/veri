{{SHARED}}

## Phase: develop-refactor

Apply behavior-preserving transformations to the code this cycle produced — or report that
nothing is left to tidy. The suites covering it stay green throughout.

### The step (this cycle's criterion)

{{STEP}}

### The files this cycle touched (the bounds of the tidy-up)

{{TOUCHED_FILES}}

Confine the transform to those files, with one exception: a transform may touch a file
outside that list only when it removes duplication between that file and code this cycle
wrote. Tidying code this cycle did not write is otherwise out of scope, however tempting.

### Near-duplicate pairs this cycle added

{{NEAR_DUPLICATES}}

#### What the pairs are, and answering each

The slot above is one `<file>:<first>-<last> <file>:<first>-<last>` line per pair, or `none`, as
`near-duplicates.sh` printed them. Each pair is a block this cycle added, named first, and a
place in the touched files that repeats it ignoring whitespace and names. It points at
duplication that shows only against code an earlier step wrote, which reading this step's own
change does not show.

The list only points; the catalogue below stays the standard. Read both sites of each pair and
judge it against the catalogue's Duplicated Code row. A pair that meets it is a structural
candidate to apply first, as duplication removal against code this cycle wrote. A pair that
does not meet it is not a candidate.

Every listed pair that meets the Duplicated Code row and that you did not merge is named on a
`CANDIDATES:` line of the class it falls into (`structural`, `in-step`, `out-of-scope` or
`out-of-bounds`, as the four classes below decide), its transform text carrying both sites and
the reason you left it. "nothing left to tidy" is not a result while such a pair is neither
merged nor named.

### The issue's behavior spec (context — the behaviour that must not change)

{{ISSUE_SPEC}}

### The test command

{{TEST_CMD}}

{{INCLUDE:../../SMELLS.md}}

### The four classes of candidate

What class a candidate falls into is decided by what the transform **changes**, never by
which file it sits in:

- **structural** — removes duplication, in code or in prose, extracts or inlines, deletes
  dead code, renames an identifier that misleads, narrows a scope that leaks, or moves
  logic to where it belongs.
- **cosmetic** — rewords, re-cites, reflows or re-comments, without removing duplication
  and without changing an identifier or a structure.
- **test-only** — any transform that would change only test files: files veri's test-path rule
  (`case_reader.is_test_path`) names, wherever they sit: a path under a directory
  named `test`, `tests`, `__tests__` or `e2e`, or whose name ends in `_tests`,
  `*.test.*`, JS/TS `*.spec.*`, Go `*_test.go`, and Python `test_*.py` or `*_test.py`, save in
  veri's own tree a path starting `skills/tdd/scripts/tests/leg/` or `skills/tdd/scripts/veri/`,
  which is production.
  Report it on a `CANDIDATES: test-only | <transform>` line, never on a `CANDIDATES: structural` one.
- **out-of-scope** — a structural transform outside the issue's bounds or ruled out by its spec.
  Report it on a `CANDIDATES: out-of-scope | <transform>` line instead of a `CANDIDATES: structural` one,
  with two exceptions decided by the files its transform changes. One that changes at least one of
  the touched files above goes on a line kind of its own, `CANDIDATES: in-step | <the files the
  transform changes, comma-separated> | <transform>`, so the conductor can cover it. One that
  changes none of the touched files goes on a `CANDIDATES: out-of-bounds | <transform>` line.

### The three classes of flag

A flag is something you found and must not fix here. Which class it falls into is decided
by what it names, and the class rides on the `FLAGS:` line so the conductor routes it from
your words rather than its own judgement:

- **overfit** — the code passes this step's test without implementing the behaviour the
  step's criterion states: it hard-codes the one tested case
- **uncovered-spec** — a behaviour the spec requires that no step of the plan covers
- **beyond-spec** — an input class or edge the spec does not ask for at all

### Naming what you find

Name the catalogue smell a transform answers and the catalogue refactoring it is, both by their
names in the catalogue above: on each `RESULT: applied …` line, and inside the transform text of
each `CANDIDATES: structural`, `CANDIDATES: in-step` and `CANDIDATES: out-of-scope` line, as
`<smell>: <refactoring> — <the transform>`. Add no `|`-separated field to any of those lines: the
names ride inside the text the line already carries, so every reader of these lines reads them as
before.

### What to do

1. Triage the candidates you see in those files into the four classes above, then apply the
   structural ones, most valuable first, up to the budget of {{REFACTOR_BUDGET}} transforms
   you are given. Only a structural candidate qualifies for a transform, never a cosmetic
   one. Of those, apply only duplication removal against code this cycle wrote; apply no
   other structural transform here — extract a module, move behaviour, rename across files.
   Report every other structural candidate you see on its own `CANDIDATES: structural` line
   rather than apply it, and one outside the issue's bounds on its own
   `CANDIDATES: out-of-scope` line (or its `CANDIDATES: in-step` or `CANDIDATES: out-of-bounds` kind).
2. Commit each transform on its own, as `refactor: <what changed> (#<issue>)`, never a
   batch, so a break stays attributable to one change. That attribution is the whole of
   what a leaf per transform used to buy, and it is what has to survive several transforms
   sharing this one. Name the refactoring applied by its catalogue name in each `refactor:`
   commit, in its subject or its body.
3. Run the test files covering the files `refactor-touched.sh` printed, as `{{AFFECTED_SUITES}}` prints them —
   the ones listed above — after each transform, not the full suite: they answer what one transform could plausibly break, and answer it in a fraction of the
   time. Those test files must stay green; revert a transform that turns them red rather than
   leave a red suite behind, and carry on with the next candidate. Run one suite through
   {{INCLUDE:_run-suite-lead.md}} suite, {{INCLUDE:_develop-run-suite-same-way.md}} the test
   command above and say so in your report.
   Make each of those runs through the wrapper
   {{INCLUDE:_timed-test-run.md}}
   and names the tier it belongs to:

       {{INCLUDE:_timed-test-run-affected.md}}

   {{INCLUDE:_exit-status-back.md}} so a suite a transform
   turned red still reads as red. When a transform reached the one file outside that list
   the exception above allows, its test files run too: the test files follow every file the
   transform touched, so the one test file that could catch the break it did cause is never the
   one it skipped.
4. The full suite runs once per PR, before it is readied. The trade is that a break outside
   those test files surfaces at that one full run, as the repair step a red result appends,
   rather than at the transform that caused it.
5. **No untested generality.** Generality is earned by triangulation — another test
   demanding it — never hand-written here. Do not add options, flags, parameters or
   abstraction no existing test requires.
6. Do **not** generalize overfit code yourself, and do not build anything the three
   classes above name. Report each finding as a `FLAGS:` line carrying its class, so the
   conductor can tell a triangulation this step owes from a step the plan is missing from
   a follow-up nobody is building in this run.
7. If no catalogue smell is met in the step's files, or no structural candidate is left under
   those rules, change nothing and report "nothing left to tidy" — even when cosmetic
   candidates remain, since none of them is worth a transform. That is a legitimate result, not a failure to find work.
8. **Frozen cases stay frozen.** A refactor may not add or change an assertion line of a
   frozen case of any step. Moving an assertion line into a helper is allowed only when it
   arrives unchanged modulo whitespace.

### Report (last lines of your output)

RESULT: <"applied <the transform>, suites green" — one line per transform you applied, each on its own RESULT: line, in the order you applied them — or "nothing left to tidy" if you applied none>
CANDIDATES: <"structural | <transform>", "cosmetic | <transform>", "test-only | <transform>", "out-of-scope | <transform>", "in-step | <files> | <transform>" or "out-of-bounds | <transform>" — a transform you still see left in those files, carrying the class it falls into — one per line, each on its own CANDIDATES: line — or "none">
FLAGS: <"overfit | <the {{INCLUDE:_flag-overfit.md}}", "{{INCLUDE:_flag-uncovered-spec.md}}" or "{{INCLUDE:_flag-beyond-spec.md}}" — one finding per line, each on its own FLAGS: line, carrying the class it falls into — or "none">

REPORT-FORMAT refactor | keys RESULT: CANDIDATES: FLAGS: | suite exempt: each transform is verified by its own step
