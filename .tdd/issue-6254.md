# Plan for #6254 — Runs change tests their issue says to leave alone

- [x] `skills/tdd/scripts/prompts/develop-test-quality.md` carries the new TQP row of the spec's Requirements; change: the prompt tells the leaf to report no finding whose fix an acceptance criterion of the spec forbids, such as a changed assertion or a deleted case that was there before the run when a criterion says no existing test's assertion changes, and that a case the run itself added is still reported ⟦skill-edit⟧ ⟦criterion 1⟧
