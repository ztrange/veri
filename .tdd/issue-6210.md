# Plan for #6210 — Helpers used only by tests are mistaken for product code

- [x] `skills/tdd/scripts/prompts/_develop-shared.md` tells every developer leaf that a new file only test files use (a stand-in, a fixture builder, a shared helper) goes in a directory named tests/, beside the tests that use it, unless the issue names another path for it, because veri reads a helper anywhere else as product code ⟦skill-edit⟧ ⟦criterion 1⟧
