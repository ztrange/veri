**This is an early-code step.** REJECT when the step deleted or changed any behaviour but the named
one, added or changed a test, or left code of the named behaviour that could go with every existing
test green. An empty diff is a PASS when an existing test needs the code.

No case going red is no reason to REJECT: the behaviour has no test yet, and the next step writes it
first.

