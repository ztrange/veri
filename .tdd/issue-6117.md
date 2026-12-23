# Plan for #6117 — rerun-alone.sh never reruns a red Playwright .spec.ts, and answers 0 (a flake) once the green .test.ts files pass

- [x] For a red output listing green `✓ src/a.test.ts` and `✓ src/b.test.ts` lines and a Playwright failure `  1) [chromium] › e2e/settings.spec.ts:10:5 › two tabs`, `rerun-alone.sh` runs `e2e/settings.spec.ts` alone and no other file, exiting 1 while it stays red and 0 when it passes ⟦criterion 1⟧
- [x] A red output with both a `FAIL src/a.test.ts` line and a Playwright failure printed with no project name, `  1) e2e/login.test.ts:3:1 › signs in`, reruns both `src/a.test.ts` and `e2e/login.test.ts`, each alone ⟦criterion 3⟧
- [x] A red output with a pytest `FAILED tests/test_x.py::test_y - boom` line, a `FAIL src/a.test.ts` line and a Playwright failure reruns all three targets, no kind of failure line hiding another
- [x] A file the output shows only as passed is never a target: a red output holding `✓ src/a.test.ts` lines and `1 failed` but naming no failed test runs nothing, exits 1 and writes no `suite-flake` event ⟦criterion 2⟧
- [x] A red output that shows a file only as passed with a `PASS src/b.test.ts` line and names no failed test runs nothing, exits 1 and writes no `suite-flake` event ⟦added⟧ ⟦criterion 2⟧ ⟂ refactor pending
- [ ] A Vitest failure line naming a spec file, `FAIL src/a.spec.ts > S > c`, reruns `src/a.spec.ts` alone
- [ ] The `rerun-alone.sh` entry of `skills/tdd/SCRIPTS.md` states the target rules the code now follows: the pytest, `FAIL ` and Playwright failure lines are read together, a file named only elsewhere in the output is no target, and an output naming no failed test exits 1 ⟦diff-checked⟧
