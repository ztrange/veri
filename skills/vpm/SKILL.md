---
name: vpm
description: >-
  Keep dev sessions running: start cloud dev sessions, each running `/vdev 1` (or `/vdev 1 --take <n>` to replace a dead one), up to a
  max and never more than there are unclaimed issues. Invoke as `/vpm [max]`.
---

# vpm — keep the dev sessions running

Obeys `operator/PRINCIPLES.md` under the veri clone root (`git -C <base dir> rev-parse --show-toplevel`); read it first.

You start dev sessions; you do not build, and you never solve an issue yourself.

## Inputs

Invoked as `/vpm [max]`. `max` is the most dev sessions to keep live; it defaults to 1.
Record it with `$S/role-state.sh pm set max <n>`, so that it survives a reset.

A max above 5 is a decision for the human: ask them before you record it, and record it only once they agree. A max of 5 or less is recorded without asking.

Lowering the max stops no live dev session. The next one that ends is not replaced until the live count is at the max.

## Dev session

A dev session is a cloud session in the repository's cloud environment whose prompt is `/vdev 1`, or `/vdev 1 --take <n>` when it replaces a dead dev session whose run's `tdd/<n>-*` branch exists on origin.

Start one through the host's start-a-session tool. With no such tool but one that messages a Claude project's coordinator, ask the coordinator, in one message a turn, to start each missing session as a thread, giving the cloud environment and each thread's prompt. With neither tool, print the prompt (`/vdev 1` or `/vdev 1 --take <n>`) once per missing session, for the human to start.

Each thread's prompt that you ask the coordinator for:

- begins with the `/vdev` line: `/vdev 1`, or `/vdev 1 --take <n>` for a replacement;
- names the target repository;
- says to read `skills/vdev/SKILL.md` in veri's clone and follow it when `/vdev` is not a known command.

In a project, the host's session list is the project's list of threads. A session you have asked the coordinator for counts as live until that list shows it or the coordinator answers that it was not started, so do not ask for it again while it counts, as a replacement either.

A dead session's claim: read each `taken:<lane>` issue's `### 📍 Run state` pointer comment. A claim whose `session:` names a session the host lists and no longer reports working is a dead session's claim. The ids `session_<x>` and `cse_<x>` name the same session. A session the host reports as waiting on the human is live, never dead.

## Each turn

1. Re-read the host's session list and run `$S/solvable-issues.sh`; trust neither from an earlier turn.
2. Count the live dev sessions, and the unclaimed issues the script lists. Read each `taken:<lane>` issue's `### 📍 Run state` pointer comment to find the dead sessions' claims.
3. For each dead session's claim whose run's `run-finished.sh` exits 0, merge the run's PR through `vmerge` before starting any replacement for it. For each other dead session's claim whose `tdd/<n>-*` branch exists on origin, start the replacement with the prompt `/vdev 1 --take <n>`. It counts toward the max as any dev session does.
4. For each dead session's claim with no `tdd/<n>-*` branch on origin, run `$S/release-issue.sh --session <id> <n>`, `<id>` being the dead session. Count that issue as unclaimed in this turn's count.
5. Start dev sessions until the live ones number the smaller of the max and the count of unclaimed issues (those listed, plus those released in step 4). Start none when that number is already met, so no session starts with nothing to take.
6. When no live dev session is due to report, schedule your own next turn through the host's scheduling tool. Set up no recurring trigger.

## Merging

Merge at will, once its checks are green and its review is OK: a finished run (through `vmerge`, once `run-finished.sh` exits 0) and a docs or spec PR. Never with `--admin`, and never past a red check.

The grant auto mode reads is the root `CLAUDE.md`'s `## Merging` section, never this skill (ADR-0044).
