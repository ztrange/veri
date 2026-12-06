# Plan for #5162 — PRD 049.4: a runs directory says which repository it is, in identity.json

- [ ] An event written from a clone's main working tree into `runs/<slug>/` leaves `runs/<slug>/identity.json` holding `repo` as `<owner>/<repo>` (from the same `origin` URL the slug came from) and `clones` as a list holding that main working tree's absolute path, the file written whole with no temporary file left beside it (IY1) ⟦criterion 1⟧
- [ ] An event written from a linked worktree of a clone (such as `.tdd/wt/<n>`) records the clone's main working tree path (the parent of git's common directory) in `identity.json`'s `clones`, never the worktree's own path (IY1) ⟦criterion 1⟧
- [ ] Events written from two clones of one repository, the first clone writing again after the second, leave both main-working-tree paths in `identity.json`'s `clones`, each once, in the order first written (IY2) ⟦criterion 1⟧
- [ ] When `runs/<slug>/identity.json` names a `repo` other than the writing clone's (two repositories whose slugs collide), the event path leaves the file byte-for-byte unchanged, still writes the event to the journal as today, and names the collision in exactly one stderr line (IY3) ⟦criterion 2⟧
- [ ] An `identity.json` that cannot be read or parsed (not valid JSON) leaves the event written to the journal and `event.sh`'s exit code unchanged (IY4) ⟦criterion 3⟧
- [ ] An `identity.json` that cannot be written (its `runs/<slug>/` directory refuses the new file) leaves the event written to the journal and `event.sh`'s exit code unchanged (IY4) ⟦criterion 3⟧
- [ ] `skills/tdd/JOURNAL.md` states the identity file's path `runs/<slug>/identity.json`, its two keys `repo` and `clones`, and when it is written, regraded PASS against the issue's `## Requirements` row JO<next> ⟦skill-edit⟧ ⟦criterion 3⟧
- [ ] `make test` passes ⟦full-suite⟧ ⟦criterion 4⟧
