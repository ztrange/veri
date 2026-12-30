**This is a retire-pins step.** It deletes the pins, the cases the run's Surround commits added.
You report breaks of the uses moved callers make of the new component, in the lines below. A script
then runs each break against the tests left, and rejects the step when nobody notices one. Keep
one pin that notices such a use, unchanged and in its place, and delete every other pin. Keep no
pin for a behaviour of the component, or for a use another case notices.

For each non-test file the migrate step changed and the run did not add, add at least one report
line:

CALLER_BREAK: <file> | <old> | <new>

It is a literal replacement, `<old>` occurring exactly once in `<file>`, that breaks how that
file uses the new component (another argument, another result). Escape a `|` inside `<old>` or
`<new>` with a backslash: `\|`. For a file that uses no component, the line is:

CALLER_BREAK: <file> | none

Add one report line per kept pin, and none when no pin is kept:

KEPT_PIN: <test file>::<case>
