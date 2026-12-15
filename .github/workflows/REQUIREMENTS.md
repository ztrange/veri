## .github/workflows/owed-ops.yml

| ID | Requirement | Why |
|---|---|---|
| RR8 | The `owed-ops` workflow also triggers on a daily `schedule:`, and its one job runs `owed-ops.sh prune` after `drain` on a `schedule` or `workflow_dispatch` event, never on `issue_comment`; a fast-tier test reads the file and fails without either. The CP2 exception list is unchanged. | D8: stale records go without anyone's machine, and the write grant stays one job's. |
