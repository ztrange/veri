# Plan for #5161 — PRD 049.3: a park is an event in the issue's journal

- [ ] `event_table.py` declares the event `park` with `cause` text, `blocked_by` text or empty, and `question` one of yes, no, so `event.sh park cause=… blocked_by=… question=yes` under `VERI_EVENT_STRICT=1` accepts such a line; `skills/tdd/JOURNAL.md`'s table gains its row, stating that a park ends at the first `stage-end` with `stage` `release` and `status` 0 that follows the `park` event in the issue's journal, so the case keeping that table equal to `event_table.py` stays green ⟦criterion 2⟧
- [ ] `event.sh park` under `VERI_EVENT_STRICT=1` refuses, with exit 2, a `park` line whose `question` is neither `yes` nor `no` ⟦criterion 2⟧
- [ ] A successful `park-issue.sh <n> <cause> <unblock> --blocked-by <a>,<b> --question-file <path>` appends, after posting its `### ⏸ Parked` comment, exactly one `park` line to issue `<n>`'s journal carrying `cause` (the cause argument), `blocked_by` `<a>,<b>` and `question` `yes`, and appends nothing to the main working tree's `.tdd/events.jsonl` ⟦criterion 1⟧
- [ ] A successful `park-issue.sh <n> <cause> <unblock>` given neither `--blocked-by` nor `--question-file` appends one `park` line to issue `<n>`'s journal whose `blocked_by` is empty and whose `question` is `no` ⟦criterion 1⟧
- [ ] A `park-issue.sh` call that exits 2 (a bad argument, or no answer from `gh`) appends no `park` line to the issue's journal ⟦criterion 1⟧
- [ ] When the `park` line cannot be written, `park-issue.sh` still exits 0 after parking and writes exactly one stderr line naming the failure ⟦criterion 2⟧
- [ ] `skills/tdd/SCRIPTS.md`'s `park-issue.sh` entry states that a successful park appends a `park` event to the issue's journal, with its keys `cause`, `blocked_by` and `question`, regraded PASS against the issue's `## Requirements` rows (spec SC679) ⟦skill-edit⟧ ⟦criterion 3⟧
- [ ] `make test` passes ⟦full-suite⟧ ⟦criterion 4⟧
