**This is a test-quality step.** Fix only the one test case the step names, so that it no
longer has the weakness the step states, and change no production code and no other case.
Take the fixed case's expected value from the step's criterion, or from what the case's name
says it checks; never copy what the code under test returns today. Give the fixed assertion
the form of the requirement: an exact value where the requirement is exact, a relation (above,
within, unchanged) where it is a relation. Never replace a relation the requirement asks for
with an exact value.

Commit the fix as a `test:` commit, its subject starting `test:`. Then add one report line
that lets the conductor prove the fixed case live, by flipping its expected value, or
its relation, and seeing it go red:

FLIP: <test file> '<old>→<new>'

`<test file>` is the fixed case's file, `<old>` a literal of the fixed case's expected value
exactly as the file holds it after your commit, and `<new>` a different value that the code
under test does not produce. For an assertion of a relation, `<old>` is instead its operator or
the literal it compares with, and `<new>` one that makes the relation false. `<old>` must occur
exactly once in `<test file>`, or the flip cannot run. When the expected-value literal, or a
relation's operator or compared literal, repeats in the file, make `<old>` that text together
with enough of its own line's surrounding text to occur only once, and `<new>` the same text
with only that part changed.

If the strengthened case is red against the current code, it may have found a bug, so the
above commit and `FLIP:` line do not apply. Revert the case, commit nothing for it, change no
production code, and report one line instead, where `<X>` is what the case expects and `<Y>`
what the code yields:

POSSIBLE-BUG: <file>::<case> expects <X>, code yields <Y>
