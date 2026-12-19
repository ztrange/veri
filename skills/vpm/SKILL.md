---
name: vpm
description: >-
  Keep dev sessions running: start cloud dev sessions, each running `/vdev 1`, up to a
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

A dev session is a cloud session in the repository's cloud environment whose prompt is `/vdev 1`.

Start one through the host's start-a-session tool. With no such tool, print the prompt
`/vdev 1` once per missing session, for the human to start.

## Each turn

1. Re-read the host's session list and run `$S/solvable-issues.sh`; trust neither from an earlier turn.
2. Count the live dev sessions, and the unclaimed issues the script lists.
3. Start dev sessions until the live ones number the smaller of the max and the count of unclaimed issues listed. Start none when that number is already met, so no session starts with nothing to take.
