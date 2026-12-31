**This is an extra-code step.** REJECT when code of a named behaviour is still there, unless the
leaf's line says why nothing could be deleted. REJECT, too, when the step deleted or changed any
other behaviour, or added a test. A call left with its exit code discarded is no reason to REJECT
when the behaviour has a `NEEDED:` line, and is one when it has not.

A deletion no case notices is no reason to REJECT: a deleted `NEEDED:` behaviour is meant to be
missing until its own step puts it back. Neither is the smallest change that stops a `NEEDED:`
behaviour which has no code of its own a reason to REJECT; any other added code is.

Check each `NOT_NEEDED:` behaviour against the issue's goal, its criteria and the spec rows it
names, and REJECT, naming the behaviour, when one of them asks for it, or when it is the opposite of
a behaviour this prompt lists as already removed by this run.

A `NEEDED:` line for a behaviour the step does not name is right only when the branch base has that
behaviour and the code of the named one could not go without added code: REJECT when either is
false. When both hold, the code of that named behaviour, still there, is no reason to REJECT.
Neither is a document that still describes a `NEEDED:` behaviour a reason to REJECT.
