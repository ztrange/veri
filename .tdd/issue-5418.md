# Plan for #5418 — /vgroom removes `candidate` in the same step it opts an issue in

- [x] `skills/vgroom/SKILL.md` says that whenever the groom adds the opt-in label to an issue (the sweep's `ready` outcome, a `needs-split` child), it removes `candidate` in the same step ⟦skill-edit⟧ ⟦criterion 1⟧
- [ ] `skills/vgroom/SKILL.md` says that a `parked` or `bailed` issue released by `$S/release-issue.sh` (exit 0), and an already opted-in issue the groom keeps opted in, has `candidate` removed in the same step, `release-issue.sh` itself unchanged ⟦skill-edit⟧ ⟦criterion 2⟧
