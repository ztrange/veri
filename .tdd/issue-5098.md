# Plan for #5098 — rebase-onto-default.sh renumbers a duplicate requirement ID the branch itself created instead of failing, turning (dropped) rows into live IDs

- [x] A rebase whose branch's pre-rebase tip already held a duplicate requirement ID in a `REQUIREMENTS.md` exits 2, naming that ID and the `REQUIREMENTS.md` path, and adds no renumber commit ⟦criterion 1⟧
- [x] An ID `<onto>` took after the branch's base (absent from the base's `REQUIREMENTS.md`, present in `<onto>`'s), which the branch also assigned, is still renumbered on the branch's copy and the rebase exits 0 (the #4922 case) ⟦criterion 2⟧ ⟂ retired already holds
- [x] A row whose Requirement cell is `(dropped)` is never given a new ID by the renumber, even when its ID collides with one `<onto>` took after the branch's base ⟦criterion 3⟧ ⟂ refactor pending
