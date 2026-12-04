# Plan for #5063 — restore-production.sh deletes the stub a red revise added, so the next Red fails the typecheck gate again

- [x] `skills/tdd/scripts/prompts/verify-red.md` check 2 says a type-check or compile error, reported by the project's test command before any test runs, that the module or name the step introduces does not exist (TypeScript's TS2307 "Cannot find module" on it, for one) is a valid red, the same as a runtime error on that name (row VR7) ⟦skill-edit⟧ ⟦criterion 1⟧
- [ ] `skills/tdd/scripts/prompts/verify-red.md` check 2 REJECTs a Red whose change adds production code, a signature-only stub of the module the step introduces included, to clear such an error, since Red writes no production code (the new row after the valid-red sentence) ⟦skill-edit⟧ ⟦criterion 2⟧
