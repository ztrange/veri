# Plan for #5160 — PRD 049.2: a /vdev session's cost recorded by a Stop hook through session-cost.sh

- [x] `session-cost.sh` (a new `/bin/sh` shim over `skills/tdd/scripts/veri/session_cost.py`, its usage line naming no `<…>` placeholder since it takes no argument), given on stdin a payload holding `session_id`, `transcript_path` and a `cwd` whose clone has no `origin` remote, prices the whole transcript through the same function `metrics.session_spend` prices with (one shared function both call, not a copy; each assistant message `id` counted once) and appends one JSON line to `$VERI_HOME/sessions/<session_id>.jsonl` holding `event` `session-cost`, `ts` (epoch seconds), `session`, cumulative `turns` and `cost_usd`, `issues` empty, `repo` empty and `checkpoint` `stop`; in-process unit cases, no git ⟦criterion 1⟧
- [x] `session-cost.sh` with `VERI_HOME` unset appends its line to `~/.veri/sessions/<session_id>.jsonl` under `HOME` (a temporary `HOME` under `tmp_path`) ⟦criterion 1⟧
- [x] `session-cost.sh`'s line carries in `command` the leading slash command of the transcript's first user message (`/vdev`) ⟦criterion 1⟧ ⟂ refactor pending
- [ ] `session-cost.sh`'s line carries in `repo` the `owner/repo` of the payload's `cwd` clone, read from its `origin` remote in the git config the way `event.py`'s `journal_path` derives a slug (a fake clone's `.git/config` under `tmp_path`, no git process) ⟦criterion 1⟧
- [ ] `session-cost.sh`'s line carries in `issues` the issue numbers of every `run-conductor.sh <n>` the transcript's tool calls ran, comma-joined ascending, each number once ⟦criterion 1⟧
- [ ] `session-cost.sh` with `checkpoint` `stop` appends nothing when the transcript's `cost_usd` equals the `cost_usd` of the last line already in `$VERI_HOME/sessions/<session_id>.jsonl` ⟦criterion 1⟧
- [ ] `session-cost.sh` appends a second line when the file's last line's `cost_usd` differs from the transcript's ⟦criterion 1⟧
- [ ] `session-cost.sh` appends nothing, and creates no file, when the transcript holds no priced usage (no assistant record with `usage`) ⟦criterion 1⟧
- [ ] `session-cost.sh` exits 0 on an unreadable (non-JSON) stdin payload, writing at most one line to stderr and no file ⟦criterion 2⟧
- [ ] `session-cost.sh` exits 0 when the payload's `transcript_path` names a missing file, writing at most one line to stderr and no file ⟦criterion 2⟧
- [ ] `session-cost.sh` exits 0 when `$VERI_HOME/sessions` cannot be written (e.g. `$VERI_HOME` is a regular file), writing at most one line to stderr ⟦criterion 2⟧
- [ ] `skills/vdev/SKILL.md`'s frontmatter declares a `hooks:` `Stop` hook running `${CLAUDE_SKILL_DIR}/../tdd/scripts/session-cost.sh` beside D161's `PreToolUse` hook, with no procedure step writing a checkpoint, under the issue's D<next> row; regrade PASS ⟦skill-edit⟧ ⟦criterion 3⟧
- [ ] `skills/tdd/SCRIPTS.md` has an entry for `session-cost.sh` stating its stdin payload, the file it appends to, each key of a line, the append-only-when-changed rule for `checkpoint` `stop`, and that it always exits 0, under the issue's SC<next> row; regrade PASS ⟦skill-edit⟧ ⟦criterion 3⟧
- [ ] `make test` passes ⟦full-suite⟧ ⟦criterion 4⟧
