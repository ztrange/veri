# Plan for #5015 — unwired.sh reports every new Go file added to an existing package, though its symbols are called from a sibling file

- [ ] unwired.sh does not report a Go file the range adds to an existing package (a directory whose other `.go` files of the same `package` exist at the branch base) when another non-test `.go` file of that package references a symbol the added file declares, though no file names its stem ⟦criterion 1⟧
- [ ] unwired.sh still reports a Go file the range adds to an existing package when no other file references any symbol it declares and no file names its stem ⟦criterion 2⟧
