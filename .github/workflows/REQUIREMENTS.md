## .github/workflows/owed-ops.yml

| ID | Requirement | Why |
|---|---|---|
| RR8 | The `owed-ops` workflow also triggers on a daily `schedule:`, and its one job runs `owed-ops.sh prune` after `drain` on a `schedule` or `workflow_dispatch` event, never on `issue_comment`; a fast-tier test reads the file and fails without either. The CP2 exception list is unchanged. | D8: stale records go without anyone's machine, and the write grant stays one job's. |
| RR9 | The workflow carries one `concurrency:` group per repository with `cancel-in-progress: false`, so a run that starts while another drains queues behind it and is never cancelled; a fast-tier test reads the file and fails without either key. | Several `veri-owed:` comments on one issue start one run each, and two drains over the same owed lines answer each operation twice. |
