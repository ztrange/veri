# Plan for #4913 — skill-edit-step.sh --added: zero trace claims launch the verify-trace-rows leaf and bail no-verdict

- [x] `skill-edit-step.sh --added` on a unit whose changed rows differ from the held ones only by ID, with no changed sentence, launches no `verify-trace-rows` leaf and goes on to the grade (pinned by a case whose leaf stub fails the test if launched) ⟦criterion 1⟧
- [x] `skill-edit-step.sh --added` on the same unit with one row's text changed still launches the `verify-trace-rows` leaf with that row as a `CLAIM` line ⟦criterion 2⟧ ⟂ retired already holds
