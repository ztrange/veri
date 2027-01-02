## skills/vpm/SKILL.md

| ID | Requirement | Why |
|---|---|---|
| VP1 | Says near its top that it obeys `operator/PRINCIPLES.md`, read first. | D1: vpm is an operator skill; P1–P22 apply. |
| VP2 | Invoked as `/vpm [max]`; max defaults to 1 and is recorded with `$S/role-state.sh pm set max <n>`. | D5: the max survives a reset (P2). |
| VP3 | A dev session is a cloud session in the repository's cloud environment whose prompt is `/vdev 1`, or `/vdev 1 --take <n>` when it replaces a dead dev session whose run's `tdd/<n>-*` branch exists on origin; vpm starts one through the host's start-a-session tool, and with no such tool prints that prompt once per missing session for the human to start. | D2: one container per dev session; no scheduled trigger starts one. D8: a replacement resumes the dead session's run. |
| VP4 | On each turn it re-reads the host's session list and `$S/solvable-issues.sh`, and starts dev sessions until the live ones number the smaller of the max and the count of unclaimed issues listed. | D4, P1: no session starts with nothing to take. |
| VP5 | A max above 5 is asked of the human as a decision before `role-state.sh pm set max` records it; up to 5 is recorded without asking. | D5; vjudge's *Always surface* lists a conductor count above 5. |
| VP6 | Lowering the max stops no live dev session; the next that ends is not replaced until the live count is at the max. | P8. |
| VP7 | On each turn vpm reads each `taken:<lane>` issue's `### 📍 Run state` pointer comment; a claim whose `session:` names a session the host lists and no longer reports working is a dead session's claim. The ids `session_<x>` and `cse_<x>` name the same session. A session the host reports as waiting on the human is live, never dead. | PRD 057 D4, D7. The host writes one id under two prefixes, and replacing a session that waits for an answer would put two sessions on one run. |
| VP8 | For a dead session's claim whose `tdd/<n>-*` branch exists on origin, vpm starts the replacement dev session with the prompt `/vdev 1 --take <n>`; it counts toward the max as any dev session does. | PRD 057 D4, D8. |
| VP9 | For a dead session's claim with no `tdd/<n>-*` branch on origin, vpm runs `$S/release-issue.sh --session <id> <n>`, `<id>` the dead session, and counts the issue as unclaimed in that turn's count. | PRD 057 D4, D9. |
| VP10 | When no live dev session is due to report, vpm schedules its own next turn through the host's scheduling tool; it sets up no recurring trigger. | PRD 057 D2, D4: a scheduled job is spend the judge must surface. |
| VP11 | A *Merging* section states D6's rule: merge at will a finished run (through `vmerge`, once `run-finished.sh` exits 0) and a docs or spec PR, once its checks are green and its review is OK; never `--admin`, never past a red check; the grant auto mode reads is the root `CLAUDE.md`'s `## Merging` section, never this skill (ADR-0044). | PRD 057 D6. |
| VP12 | On each turn, for a dead session's claim (VP rows of 057.3) whose run's `run-finished.sh` exits 0, vpm merges it through `vmerge` before starting any replacement for it. | PRD 057 D6: a finished run a dead session left otherwise waits for a person. |
