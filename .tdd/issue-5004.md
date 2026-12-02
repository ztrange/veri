# Plan for #5004 — vgroom releases bailed issues whose cause is unfixed: it counts the bail comment's skill-drift #N as the fix

- [ ] `skills/vgroom/SKILL.md`'s *Fix landed* bullet reads the fix only from a `### ⏸ Parked` comment's `Blocked by:` line naming at least one closed issue or merged PR, never from any other `#N` in the comment (drift list, metrics, cause prose), so a `### ⛔ Bailed` comment never reads as landed and its issue stays bailed, reported with its cause (GR25 reworded) ⟦skill-edit⟧ ⟦criterion 1⟧
