# Auto mode reads CLAUDE.md, not skills

The owner's standing merge grant (`skills/vdev/SKILL.md`, D1) is written in the project repo's root
`CLAUDE.md`, under `## Merging`, because that is where Claude Code's auto-mode classifier looks for
the human's approval. A skill's text is not read as the human's approval.

## Context

Claude Code's auto mode is the permission mode of every cloud session: bypass permissions is not
offered there, and `defaultMode: "bypassPermissions"` from a settings file is ignored. Auto mode
passes each action through a classifier. By default the classifier soft-blocks merging a pull
request no human has approved, and it clears a soft block only on the person's own intent: their
messages in the session, or the `CLAUDE.md` content loaded at launch (Claude Code docs, *Configure
auto mode*, "Where the classifier reads configuration"). A skill's text is neither, and the
`autoMode` settings block is not read from a project's `.claude/settings.json`.

So the grant D1 records, stated only in `vdev` and `vmerge`, never reached the gate that decides. On
2026-12-14 several cloud sessions stopped before a merge until the human's own "merge at will"
message was attached, and the human had to say it again in every session (#5507).

## Decision

- **The grant stands in the project repo's root `CLAUDE.md`**, in a `## Merging` section stating the
  owner's standing grant and its limits. The section widens nothing D1 does not already grant.
- **A skill never stands in for that section.** A skill may say where the grant must stand, never be
  the grant the classifier reads.
- **`vinstall`'s cloud setup prints the section** for the operator to commit, since a cloud session
  always runs in auto mode.

## Consequences

- A repo whose root `CLAUDE.md` lacks the section still has its merges blocked in auto mode; the
  operator session reports that once, naming the section to add.
- Whether the classifier honours a `CLAUDE.md` grant in every case is not known; the first auto-mode
  merge after #5507 lands is the check. If it does not, the follow-up is a user-scope
  `autoMode.allow` entry (`~/.claude/settings.json`, or the cloud environment's setup script), which
  only the human can write.
