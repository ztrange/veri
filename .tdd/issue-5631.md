# Plan for #5631 — wrong-test-route.sh cannot resolve a SUPERSEDED: line given as a describe > it path

- [x] wrong-test-route.sh resolves a `SUPERSEDED: <Describe> > <Nested> > <title>` line, for a vitest `it('<title>')` defined once inside nested describes in a `.test.ts` file, to that case instead of exiting 2 "defined in no test file or in several"; one small in-process case in `skills/tdd/scripts/tests/py/unit/` driven through `run_cli` (no subprocess) ⟦criterion 1⟧ ⟂ refactor pending
- [ ] wrong-test-route.sh still exits 2 for a `SUPERSEDED: <Describe> > <title>` path whose `it` title is defined in two test files; one small in-process case in `skills/tdd/scripts/tests/py/unit/` driven through `run_cli` (no subprocess) ⟦criterion 2⟧
