## skills/vpm/SKILL.md

| ID | Requirement | Why |
|---|---|---|
| VP1 | Says near its top that it obeys `operator/PRINCIPLES.md`, read first. | D1: vpm is an operator skill; P1–P22 apply. |
| VP2 | Invoked as `/vpm [max]`; max defaults to 1 and is recorded with `$S/role-state.sh pm set max <n>`. | D5: the max survives a reset (P2). |
| VP3 | A dev session is a cloud session in the repository's cloud environment whose prompt is `/vdev 1`; vpm starts one through the host's start-a-session tool, and with no such tool prints that prompt once per missing session for the human to start. | D2: one container per dev session; no scheduled trigger starts one. |
| VP4 | On each turn it re-reads the host's session list and `$S/solvable-issues.sh`, and starts dev sessions until the live ones number the smaller of the max and the count of unclaimed issues listed. | D4, P1: no session starts with nothing to take. |
