**This is an early-code step.** REJECT when the step deleted or changed any behaviour but the named
one, when it added or changed a test, or when it left any code of the named behaviour that could be
deleted with every existing test still green. An empty diff is a PASS when an existing test needs
that code.

That no case goes red is no reason to REJECT: the named behaviour has no test yet, and the next step
writes that test first.
