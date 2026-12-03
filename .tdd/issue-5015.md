# Plan for #5015 — unwired.sh reports every new Go file added to an existing package, though its symbols are called from a sibling file

- [x] unwired.sh does not report a Go file the range adds when another non-test `.go` file in the same directory, declaring the same `package`, calls a function the added file declares, though no file names its stem ⟦criterion 1⟧
- [x] unwired.sh still reports that added Go file when the only non-test files calling its function are in another directory, declare a different `package` or are not `.go` files, when the added file declares no `package` clause, and when the added file is not a `.go` file ⟦criterion 2⟧
- [x] unwired.sh does not report a Go file the range adds when another non-test `.go` file of its package calls a method the added file declares on a receiver, though no file names its stem ⟦criterion 1⟧
- [x] unwired.sh does not report a Go file the range adds when another non-test `.go` file of its package references a type, variable or constant the added file declares, though no file names its stem ⟦criterion 1⟧
- [x] unwired.sh still reports a Go file the range adds to an existing package when no other file references any symbol it declares and no file names its stem ⟦criterion 2⟧
- [ ] `skills/tdd/SCRIPTS.md`: the `unwired.sh` entry says a `.go` file is not printed when another non-test `.go` file of its directory and `package` references, as a whole word, a function, method, type, variable or constant it declares (row SC667) ⟦skill-edit⟧ ⟦criterion 1⟧
