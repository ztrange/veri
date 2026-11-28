# Plan for #4866 — ci-wait stage events dirty the target's main clone (.tdd/events.jsonl) and preflight then refuses every launch

- [x] wait-ci's `ci-wait` stage run from a main working tree writes its lines to the issue's journal only, never to `<main>/.tdd/events.jsonl` ⟦criterion 1⟧
- [x] release-issue's `release` stage run from a main working tree writes to the journal only ⟦criterion 2⟧
- [ ] queued-merge's `merge` stage writes to the journal only, never to the main clone's `.tdd/events.jsonl` ⟦criterion 3⟧
- [ ] rebase-onto-default's `rebase` stage run from a main working tree writes to the journal only, and still writes a run worktree's events file ⟦criterion 4⟧
- [ ] SCRIPTS.md and REQUIREMENTS.md say where merge-time stage lines go; prose-owed.sh exits 0 ⟦criterion 5⟧
- [ ] make test exits 0 ⟦full-suite⟧ ⟦criterion 5⟧
