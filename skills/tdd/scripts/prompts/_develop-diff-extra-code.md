**This is an extra-code step.** Delete the code of each behaviour the step names, and only that
code: every other behaviour stays. Add no test. The fast command and the test files covering the
files you changed stay green.

In your report, add exactly one line per named behaviour:

NEEDED: <behaviour> | <why>
NOT_NEEDED: <behaviour> | <why>

It is `NEEDED:` when the issue's goal, one of its criteria, a spec row it names or a written rule
of the repository asks for the behaviour, and `<why>` names which. Otherwise it is `NOT_NEEDED:`.
"Useful" or "safer" alone is no such reason.

A behaviour the issue asks for that has no code yet, or works wrongly, gets a `NEEDED:` line, and
you delete nothing for it. Handling of a failed call is deleted like any other code. When removing
it leaves the call's exit code discarded, its line is `NEEDED:`, and its own step puts the
handling back, test first.
