# Published files

What a program outside veri may read, and what it may rely on when it does. Veri publishes five
records; everything else it writes is private (see the end of this page). The first three stay on the
machine that ran veri: veri commits and pushes none of them. The fourth, the run record, is a ref on
origin, and so is the fifth, the session record.

| File | Path | Written by | When |
|---|---|---|---|
| The journal | `$VERI_HOME/runs/<owner>-<repo>/<issue>.jsonl` | `event.sh` (`veri/event.py`) | As an event is written whose line carries an issue: one line per such event (see which events never do, below) |
| The metrics file | `$VERI_HOME/runs/<owner>-<repo>/<issue>.metrics.json`, beside the issue's journal | `event.sh` (`veri/event.py`) | After an `exit`, `step-done`, `bail`, `done` or `stage-end` event of that issue reaches the journal: the whole file rewritten |
| `report-owed.json` (**optional**) | `.tdd/report-owed.json` in the main working tree, whichever directory `/vreport` runs in | `report.sh --store-owed` (`veri/prd_report.py`) | When `/vreport` stores a PRD's owed answer |
| The run record | origin's `refs/veri/runs/<n>`, `<n>` the issue number | `push-branch.sh` and `event.sh` (through `veri/run_records.py`) | Replaced after each `push-branch.sh` push that exits 0, and after a metrics-rewriting event at most once per `VERI_RUN_RECORDS_INTERVAL` seconds (default 60), a `done` or `bail` always; deleted when the run's branch is merged (see the run record, below) |
| The session record | origin's `refs/veri/sessions/<session-id>`, or from a cloud session the branch `veri-sessions/<session-id>` | `session-cost.sh` (`veri/session_cost.py`, through `veri/run_records.py`) | Replaced each time `session-cost.sh` appends a line; pruned by `owed-ops.sh prune` once older than `VERI_SESSION_RECORD_DAYS` days (default 14) (see the session record, below) |

## The journal

Its path is `$VERI_HOME/runs/<owner>-<repo>/<issue>.jsonl`, `VERI_HOME` defaulting to `~/.veri`.
`<owner>` and `<repo>` are the last two path parts of the `url` of the `origin` remote of the run's
clone, a `.git` suffix dropped (the scp form `git@host:owner/repo.git` names the same path as the
https form), and `<issue>` is the run's issue number. A run with no issue, or whose clone has no
`origin` remote, writes no journal. Every run of an issue appends to the same file, so a resumed
run continues it.

Each line is one JSON object ended by a newline:

- `ts` (epoch seconds) and `awake` (the awake clock's reading) are JSON numbers;
- every other value is a JSON string, empty when unset;
- the common keys `issue`, `actor`, `phase`, `step`, `event`, `attempt` and `skill_commit` follow
  `ts` and `awake`, in that order; then come the event's own keys, in the order its emitter gives
  them.

Each key has a format, stated in [`JOURNAL.md`](JOURNAL.md) after the key's name, that says how to
read its value (a whole number, a URL, a sha, one of a list of values, …) and whether it may be
empty.

The events and their keys are those `JOURNAL.md` lists, but the journal holds only the
lines whose writer gave them an issue: a line is appended to the journal of the issue in its own
`issue` key, and a line with an empty `issue` goes only to the worktree's private event log,
`.tdd/events.jsonl`. A writer that runs inside a run takes the issue from `VERI_ISSUE`, so its lines
reach the journal when that is set.

### The conductor's cost

To sum what a run's conductor cost, from its lines with the actor `conductor`, add the `total_cost_usd`
of every `usage` line and, for each `session`, of its last `conductor-turn` line when no `usage` line of
that session follows it. Every other `conductor-turn` line adds nothing: each is a running total of its
session, which a later `conductor-turn` line or the session's closing `usage` line supersedes.

### Events that never reach the journal

These writers give their lines no issue (or write the line themselves), so today these events are
only ever in the worktree's event log, never in the journal:

- `comment` (`comment.sh`)
- `comment-held` (`comment.sh`)
- `comment-queued` (`comment.sh`)
- `diff-leaf-deviation` (`diff-leaf-deviation.sh`)
- `grading` (`grade-prose.sh`)
- `prose-owed-waived` (`prose-owed.sh`)
- `rebase-refresh-retry` (`queued-merge.sh`)
- `suite-flake` (`rerun-alone.sh` and `suite-red-resume.sh flake`)
- `step-added` as `add-ledger-step.sh` writes it, one line per inserted step; the conductor's own
  `step-added` mark, written through `event.sh` with `VERI_ISSUE` set, does reach the journal.

## The metrics file

Its path is `<issue>.metrics.json` beside the issue's journal,
`$VERI_HOME/runs/<owner>-<repo>/<issue>.metrics.json`, resolved as the journal's path is: a run that
writes no journal (no issue, or no `origin` remote) writes no metrics file either.

It holds the object `metrics.sh <issue> --json` builds, folded from the whole journal, so it covers
every run of the issue, a resumed one and one made in another worktree included. `event.sh` rewrites
the whole file at once (a temporary file in the same directory renamed over it, so a reader never sees
half of it), and only after an `exit`, `step-done`, `bail`, `done` or `stage-end` event of that issue reaches the
journal; every other event leaves it as it is. It may therefore be one phase behind the journal. A
missing file means no such event of the issue has been written yet. A failure to compute or write it
is one line on `event.sh`'s stderr and never stops a run: the event is written and the run goes on.

Every figure in it is a count or a sum, and none is a rate: rates over many issues are the reader's,
since counts add up across files and rates do not. `null` means not known, and is never zero: a reader
that sums skips it rather than adding nothing. Its keys are those below; keys are only ever added,
never removed or renamed, and the file carries no version key. A reader ignores a key it does not know.

A `REJECT` verdict's outcome is read off the journal's later lines, pairing it with the first later
`PASS` verdict of the same step and phase, across resumes and restarts; a `malformed` verdict is
neither. It has exactly one of six outcomes:

- **caught**: a later PASS of the same step and phase judged a different tree, so the work changed
  before it passed.
- **flipped**: that PASS judged the same tree, so the verifier changed its mind and nothing was fixed.
- **overturned**: a `revise-impossible` bail of that step came first, before any such PASS.
- **unresolved**: no later PASS, and a bail after it.
- **pending**: no later PASS and no bail: the run may still be going.
- **untracked**: the PASS or the REJECT carries no tree, as every line written before the tree was
  recorded does, so a catch cannot be told from a flip.

| Key | Type | May be `null` |
|---|---|---|
| `run` | object: the run as a whole | no |
| `run.issue` | string, the issue number | no |
| `run.outcome` | string: `running`, `landed`, `stopped`, `bailed`, `usage-limit`, `killed` or `unknown` | yes, when how the run ended cannot be told |
| `run.wall_seconds` | whole number, the issue's wall time as the `done` mark states it: seconds summed over the run's launches, the time between them left out. A launch starts at a `conductor-start` line or the journal's first line (a `skill-repin` line directly before a `conductor-start` belongs to the launch that line starts), and ends at the first `done`, `bail`, `stop` or `preflight-refused` line after it, or, with none, at the last line before the next `conductor-start` and any `skill-repin` directly before it; in a journal with no `conductor-start` after such an ending, a `resume` line starts the next launch. Each launch counts the smaller of its wall-clock and awake-clock spans, or its wall-clock span when its awake clock can't be read. A launch whose awake clock reads lower at its end than at its start counts its wall-clock span and has no awake span. | yes, until the run writes `done` |
| `run.awake_seconds` | whole number, the awake-clock spans summed over the run's launches, the time between them left out. A launch starts at a `conductor-start` line or the journal's first line (a `skill-repin` line directly before a `conductor-start` belongs to the launch that line starts), and ends at the first `done`, `bail`, `stop` or `preflight-refused` line after it, or, with none, at the last line before the next `conductor-start` and any `skill-repin` directly before it; in a journal with no `conductor-start` after such an ending, a `resume` line starts the next launch. It is absent when one launch's awake-clock span can't be read. A launch whose awake clock reads lower at its end than at its start counts its wall-clock span and has no awake span. | yes, until the run writes `done`, and when one launch's awake-clock span can't be read |
| `run.github_calls` | whole number, the `gh` calls noted for the issue on the machine that built the object | yes, when none is noted there |
| `run.caused_by` | string, the number of the earlier issue the journal's last `caused-by` event names. The markdown metrics file states it as the line `Caused by: #<n>`, from the same event. A figure counted from it is a minimum, since the cause is left out when it is not known. | yes, when the journal has no `caused-by` event |
| `run.bails` | list of objects, one per `bail` event, in journal order | no |
| `run.bails[].cause` | string, the bail's cause | yes, when the event lacks it |
| `run.bails[].classification` | string, `process` or `system` | yes, when the event lacks it |
| `run.bails[].phase` | string, empty when the bail named no phase | yes, when the event lacks it |
| `run.bails[].step` | string, the ledger step's text, empty when none | yes, when the event lacks it |
| `runs` | list of objects, one per run of the issue, in journal order. A run ends at a `done`, `bail` or `stop` line and the next line opens the next run, so a conductor restart with no ending line before it continues the run it is in | no |
| `runs[].index` | whole number, the run's place in the list, from 1 | no |
| `runs[].ended` | string, the event of the line that ended the run: `done`, `bail` or `stop` | yes, while the run is open (no ending line yet) |
| `runs[].cause` | string, the `bail`'s cause | yes, unless a `bail` ended the run and names a cause |
| `runs[].wall_seconds` | whole number, from the run's first line to its ending line | yes, while the run is open |
| `runs[].awake_seconds` | whole number, the awake clock's reading at the ending line less the first line's | yes, while the run is open, or when either line lacks the reading |
| `runs[].sessions` | whole number, the run's `conductor-start` lines | no |
| `runs[].leaves` | whole number, the run's `launch` lines that name a phase; summed over `runs` it equals `attempts` summed over `leaves` | no |
| `runs[].cost_usd` | number, dollars: the run's `usage` lines that name a phase, summed; summed over `runs` it equals `cost_usd` summed over `leaves`. The conductor's own spend is not split per run | no |
| `stages` | object keyed by stage name, one entry per stage (a non-leaf phase of a run, such as `preflight` or `baseline`) the journal marks with `stage-start` or `stage-end` lines; `{}` when it marks none. A stage absent from it was not recorded (veri did not mark it then), never a stage that ran zero times | no |
| `stages.<stage>` | object, one stage's figures | no |
| `stages.<stage>.runs` | whole number, the stage's `stage-start` lines | no |
| `stages.<stage>.ok` | whole number, its `stage-end` lines with `status` 0 (passed) | no |
| `stages.<stage>.failed` | whole number, its `stage-end` lines with `status` 1 (failed: a clean negative) | no |
| `stages.<stage>.no_answer` | whole number, its `stage-end` lines with `status` 2 (no answer could be obtained), or with any status outside 0 to 3 | no |
| `stages.<stage>.nothing` | whole number, its `stage-end` lines with `status` 3 (nothing to do, or still waiting) | no |
| `stages.<stage>.unended` | whole number, its starts with no `stage-end` of that stage before its next start or the journal's end: a stage killed before it could end, never counted as passed | no |
| `stages.<stage>.wall_seconds` | whole number, its `stage-end` lines' `secs` summed | no |
| `phases` | object keyed by phase name, one entry per phase a leaf was launched for | no |
| `phases.<phase>` | object, one phase's figures | no |
| `phases.<phase>.attempts` | whole number, leaves launched | no |
| `phases.<phase>.pass` | whole number, `PASS` verdicts | no |
| `phases.<phase>.reject` | whole number, `REJECT` verdicts | no |
| `phases.<phase>.kills` | whole number, leaves that exited 2 | no |
| `phases.<phase>.wall_seconds` | whole number, the leaves' seconds summed | no |
| `phases.<phase>.api_seconds` | whole number, the leaves' API seconds summed | no |
| `phases.<phase>.turns` | whole number | no |
| `phases.<phase>.input_tokens` | whole number | no |
| `phases.<phase>.output_tokens` | whole number | no |
| `phases.<phase>.cache_read_input_tokens` | whole number | no |
| `phases.<phase>.cache_creation_input_tokens` | whole number | no |
| `phases.<phase>.cost_usd` | number, dollars | no |
| `phases.<phase>.verified_steps` | whole number, the steps with a `PASS` or `REJECT` verdict of the phase, `0` when none | no |
| `phases.<phase>.first_try_pass` | whole number, those steps whose first such verdict was `PASS`, `0` when none | no |
| `phases.<phase>.revise_cycles` | whole number, the phase's `revise` events, `0` when none; on a journal written before `revise` was recorded, `0` is the event's absence, not a run that needed no revise | no |
| `phases.<phase>.rejects` | object, what the phase's `REJECT` verdicts led to: one count per outcome below, each a number and never `null`, `0` when none, the six summing to the entry's `reject` | no |
| `phases.<phase>.rejects.caught` | whole number, the phase's REJECTs that were caught | no |
| `phases.<phase>.rejects.flipped` | whole number, the phase's REJECTs that were flipped | no |
| `phases.<phase>.rejects.overturned` | whole number, the phase's REJECTs that were overturned | no |
| `phases.<phase>.rejects.unresolved` | whole number, the phase's REJECTs that were unresolved | no |
| `phases.<phase>.rejects.pending` | whole number, the phase's REJECTs that were pending | no |
| `phases.<phase>.rejects.untracked` | whole number, the phase's REJECTs that were untracked | no |
| `leaves` | object keyed by leaf kind: the name a leaf was launched under less a trailing `-<digits>` (`revise-green-2` is `revise-green`), or `unnamed`; the figures of a `phases` entry less `verified_steps`, `first_try_pass` and `revise_cycles` (those three are counted per phase only), split by leaf instead of by phase, so each figure summed over `leaves` equals its sum over `phases` | no |
| `leaves.<kind>` | object, one leaf kind's figures. A line naming its leaf counts under that name's kind; a line written before leaves were named counts under the kind of the `launch` with its step, phase, attempt and actor, and under `unnamed` when no `launch` has them | no |
| `leaves.<kind>.attempts` | whole number, leaves launched | no |
| `leaves.<kind>.pass` | whole number, `PASS` verdicts | no |
| `leaves.<kind>.reject` | whole number, `REJECT` verdicts | no |
| `leaves.<kind>.kills` | whole number, leaves that exited 2 | no |
| `leaves.<kind>.wall_seconds` | whole number, the leaves' seconds summed | no |
| `leaves.<kind>.api_seconds` | whole number, the leaves' API seconds summed | no |
| `leaves.<kind>.turns` | whole number | no |
| `leaves.<kind>.input_tokens` | whole number | no |
| `leaves.<kind>.output_tokens` | whole number | no |
| `leaves.<kind>.cache_read_input_tokens` | whole number | no |
| `leaves.<kind>.cache_creation_input_tokens` | whole number | no |
| `leaves.<kind>.cost_usd` | number, dollars | no |
| `steps` | list of objects, one per ledger step a leaf ran for, in the order `metrics.sh`'s By step table lists them | no |
| `steps[].text` | string, the step's latest ledger text: a step a plan rewrite reworded (`step-reworded` lines, followed through chained rewordings) is one entry, every line naming any of its texts counted in it; two steps reworded to one text are one entry from then on, holding both steps' lines; a step reworded outside the ledger rewrite (a hand edit of the ledger) writes no such line and shows as a new step | no |
| `steps[].former` | list of strings, the step's earlier texts in the order it carried them (for two steps reworded to one text, the first's then the second's), `[]` when it was never reworded | no |
| `steps[].attempts` | whole number | no |
| `steps[].pass` | whole number | no |
| `steps[].reject` | whole number | no |
| `steps[].kills` | whole number | no |
| `steps[].retries` | whole number, leaves the supervisor relaunched | no |
| `steps[].no_verdict` | whole number, verifiers relaunched for giving no verdict | no |
| `steps[].wall_seconds` | whole number, from the step's `step-start` to its `step-done` | yes, until the step has both |
| `steps[].api_seconds` | whole number | no |
| `steps[].turns` | whole number | no |
| `steps[].input_tokens` | whole number | no |
| `steps[].output_tokens` | whole number | no |
| `steps[].cache_read_input_tokens` | whole number | no |
| `steps[].cache_creation_input_tokens` | whole number | no |
| `steps[].cost_usd` | number, dollars | no |
| `steps[].rejects` | object, the same six counts as a phase entry's `rejects`, over the step's `REJECT` verdicts, summing to the step's `reject` | no |
| `steps[].rejects.caught` | whole number, the step's REJECTs that were caught | no |
| `steps[].rejects.flipped` | whole number, the step's REJECTs that were flipped | no |
| `steps[].rejects.overturned` | whole number, the step's REJECTs that were overturned | no |
| `steps[].rejects.unresolved` | whole number, the step's REJECTs that were unresolved | no |
| `steps[].rejects.pending` | whole number, the step's REJECTs that were pending | no |
| `steps[].rejects.untracked` | whole number, the step's REJECTs that were untracked | no |
| `conductor` | object: the conductor's own spending. A session with no closing record is read from the conductor's log when the log shows it, else from its last `conductor-turn` line | no |
| `conductor.cost_usd` | number, dollars over its priced sessions | yes, when no session was read or none carries a price |
| `conductor.turns` | whole number, each session's turns summed: for a session its closing record ends, the more of the turns that record counts and the turns the log shows; for one with no closing record (killed before it, or still going), the turns the log shows, or else the `num_turns` of its last `conductor-turn` line | yes, when no session was read |
| `conductor.sessions` | whole number, the sessions read: a session ends at its closing record, or at the next session's start when it has none | no |
| `conductor.model` | string, the conductor's model | yes, when none was recorded |
| `conductor.estimated` | boolean, `true` when a session has no closing record (killed before it, or still going), its cost then priced from its own turns' usage in the log, or else the `total_cost_usd` of its last `conductor-turn` line | no |
| `conductor.priced` | `true` when every session carries a price, `false` when none does, the string `"partial"` otherwise | no |
| `conductor.by_phase` | object keyed by window: a leaf kind (a leaf's `launch` to its `exit`), a stage (its `stage-start` to its `stage-end`), `between` (a timed turn no such window holds) or `untimed` (a turn whose record carries no time, or that the session's closing record counts and no record shows); each turn of the conductor's stream log counted once, under the innermost leaf or stage window holding its time, so its `turns` sum to `conductor.turns` less those of any session read from a `conductor-turn` line. A window with no end holds no turn | yes, when no conductor log was read |
| `conductor.by_phase.<window>` | object, the conductor's turns in that window | no |
| `conductor.by_phase.<window>.turns` | whole number | no |
| `conductor.by_phase.<window>.output_tokens` | whole number, the turns' output tokens: a closed session's output split evenly over its turns | no |
| `conductor.by_phase.<window>.cost_usd` | number, dollars: an estimate from each turn's own usage and a share of its session's cost, not a billed amount | yes, when a turn of the window belongs to a session that carries no price |
| `conductor.by_kind` | object keyed by kind of turn, holding only the kinds that have a turn: each turn of the conductor's stream log counted once by its message id, under the first of `wait`, `next`, `read` and `other` that fits, or under `unseen`, so its `turns` sum to those of `conductor.by_phase`. `wait`: every tool call repeats a command that has just exited 3. `next`: every tool call is a Bash command running only scripts taken for veri's own (`cd`, `echo` and assignments may stand beside them) and the tool results just before it all exited 0. A script is taken for veri's own by its path alone, a `.sh` file directly under `$S` or a `veri-snapshot-*/scripts` directory, so a project's own `./scripts/deploy.sh` does not count. A session's first turn, before any tool result, is never `next`. `read`: every tool call only reads files or prints them, such as after a restart. `other`: anything else, a turn with no tool call included; it is the most that judgment can account for, not a count of judgment, since some of it is routine too. `unseen`: a turn the session's closing record counts and no record shows. An echoed `$?` is read as the call's exit code from the number ending its output, when the `$?` ends the command (a closing `"` aside); where it cannot be read so, the call counts as neither exited 0 nor exited 3 | yes, when no conductor log was read |
| `conductor.by_kind.<kind>` | object, the conductor's turns of that kind | no |
| `conductor.by_kind.<kind>.turns` | whole number | no |
| `conductor.by_kind.<kind>.output_tokens` | whole number, the turns' output tokens, shared as in `by_phase` | no |
| `conductor.by_kind.<kind>.cost_usd` | number, dollars: an estimate, as in `by_phase` | yes, when a turn of the kind belongs to a session that carries no price |
| `rework` | object: the dollars the run spent on rework, not rounded. The markdown metrics file shows the same figures on its `Rework:` line, below | yes, for a run with no leaf, which has no `Rework:` line either |
| `rework.rejected` | number, dollars: the attempts judged `REJECT` that are in neither `repairs` nor `lost`, those that name no step, such as a plan's or a branch review's, included | no |
| `rework.repairs` | number, dollars: every attempt of a repair step. A repair step is one the run added to mend its own work: its ledger line is marked `⟦test-quality⟧`, `⟦redundant-case⟧` or with a mark ending in `-repair`, where `⟦fixture-repair⟧` counts only beside `⟦added⟧` | no |
| `rework.lost` | number, dollars: the attempts of other steps whose work was thrown away: those of `red` (or a `red-…` phase), `pin` or `green` that a launch of the conductor ended, by a `bail`, a `stop` or dying, with the step's `green` or `pin` verification neither passed nor skipped since | no |
| `rework.conductor` | number, dollars, an estimate: the conductor's cost times the share of all the leaves' cost that `rejected`, `repairs` and `lost` make up together | yes, when the conductor's cost is not known or is unpriced (no session was read, or one carries no price) |
| `rework.total` | number, dollars: the cost of the whole run, its leaves and its conductor | yes, when the conductor's cost is not known or is unpriced |
| `total` | object: the run's whole spend | no |
| `total.turns` | whole number | no |
| `total.input_tokens` | whole number | no |
| `total.output_tokens` | whole number | no |
| `total.cache_read_input_tokens` | whole number | no |
| `total.cache_creation_input_tokens` | whole number | no |
| `total.cost_usd` | number, dollars | no |
| `total.includes_conductor` | boolean, `true` when the conductor's spend is in the total's figures | no |
| `codebase_health` | object: the figures of the journal's last `codebase-health` event, the state of the code the run measured, in the order of the rows below. A figure that could not be had is absent from it, never `null` or zero | yes, when the journal has no `codebase-health` event |
| `codebase_health.commit` | string, the sha of the commit measured. Absent when it could not be had | no |
| `codebase_health.cores` | whole number, the processors the measuring process could use. Absent when it could not be had | no |
| `codebase_health.unit_tests` | whole number, the tests the fast command ran. Absent when it could not be had | no |
| `codebase_health.total_tests` | whole number, the tests the repository has, the fast ones included. Absent when it could not be had | no |
| `codebase_health.unit_seconds` | whole number, the wall time of that one fast run, in seconds. Absent when it could not be had | no |
| `codebase_health.functions` | whole number, the functions and methods in the measured language's code files. Absent when it could not be had | no |
| `codebase_health.functions_tested` | whole number, those of `functions` that have a unit test: some statement of the function's body ran in the fast tests. Absent when it could not be had | no |
| `codebase_health.code_files` | whole number, the tracked code files. Absent when it could not be had | no |
| `codebase_health.code_lines` | whole number, their lines. Absent when it could not be had | no |
| `codebase_health.test_files` | whole number, the tracked test files. Absent when it could not be had | no |
| `codebase_health.test_lines` | whole number, their lines. Absent when it could not be had | no |
| `codebase_health.code_files_over` | whole number, the code files longer than 400 lines. Absent when it could not be had | no |
| `codebase_health.test_files_over` | whole number, the test files longer than 1,000 lines. Absent when it could not be had | no |
| `codebase_health.build_bytes` | whole number, the size of the build folder in bytes. Absent when it could not be had | no |
| `codebase_health.dependencies` | whole number, the pinned packages. Absent when it could not be had | no |
| `codebase_health.dependencies_direct` | whole number, those of `dependencies` the repository names itself. Absent when it could not be had | no |
| `codebase_health.full_seconds` | whole number, the seconds a run of all the tests took, from where `full_source` says. Absent when it could not be had | no |
| `codebase_health.full_source` | string: `run`, the run's last full-tier test run that was not reused, or `ci`, the all-tests step of the default branch's last green CI run. Absent when `full_seconds` could not be had | no |

A leaf's dollars count once in `rework`: in a repair step as `repairs`, else as `lost`, else as `rejected`.

The markdown metrics file of a run with a leaf has the line `Rework:`, followed by ` <key>=<value>` for
`rejected`, `repairs`, `lost`, `conductor` and `total`, in that order, each in dollars with two decimals.
It comes after the `Lane:` line and any `Bail:` or `Switch to vish:` line. When the conductor's cost is
not known or is unpriced, the line leaves out `conductor` and `total`. A run with no leaf has no such line.

The markdown metrics file of a journal with a `codebase-health` event has the line `Codebase health:`,
followed by ` <key>=<value>` for each figure of the last such event, in the order of the
`codebase_health` rows above, a figure that could not be had left out. It comes directly after the
`Lane:` line, before any `Bail:`, `Switch to vish:` or `Rework:` line. A journal with no such event has
no such line.

## `report-owed.json` (optional)

Its path is `.tdd/report-owed.json` in the main working tree, whichever directory or linked worktree
`/vreport` runs in. Only `report.sh --store-owed`, run by `/vreport`, writes it, and it replaces the
whole file at once (a temporary file renamed over it), so a reader never sees half of it.

It is one JSON object keyed by PRD number; each entry holds `updatedAt`, the PRD issue's `updatedAt`
when its answer was computed, `answer`, the owed work found for that PRD (`count`, a whole number of
0 or more, and `sections`, a list of strings), and `computedAt`, the UTC time the answer was computed
and stored. An entry written before `computedAt` existed lacks it.

```json
{
  "014": {
    "updatedAt": "2026-11-02T10:00:00Z",
    "answer": {"count": 2, "sections": ["Alpha section", "Beta section"]},
    "computedAt": "2026-11-07T10:00:00Z"
  }
}
```

It is written only when someone runs `/vreport`, so a reader must expect it to be absent or old. A
missing file means no answer is stored yet. An entry is current only while its `updatedAt` equals the
PRD issue's `updatedAt` on GitHub; otherwise it is stale: the PRD changed after its answer was
computed.

## The run record

Its path is origin's ref `refs/veri/runs/<n>`, `<n>` the issue number. It is a commit on no branch,
replaced whole by a force push, and never on the run's branch (rebase-merge would carry it into the
default branch's history). Its tree holds these files:

- `.tdd/events.jsonl`: the issue's lines and those naming no issue, redacted, in the journal's line shape;
- `.tdd/issue-<n>-skill-commit`, `.tdd/issue-<n>-timeout` and `.tdd/issue-<n>-branch-base`, where the
  run has them;
- `.tdd/metrics.json`: the metrics file's object.

It is replaced after each `push-branch.sh` push that exits 0, and after an event that rewrites the
metrics file, at most once per `VERI_RUN_RECORDS_INTERVAL` seconds (default 60); a `done` or `bail`
always replaces it. It may therefore be up to that long behind the journal. A `conductor-turn` event also replaces it, under the same `VERI_RUN_RECORDS_INTERVAL` limit. A `run-alive` event also replaces it, so while the run's conductor lives the record's newest `ts` is at most `VERI_RUN_ALIVE_INTERVAL` plus `VERI_RUN_RECORDS_INTERVAL` seconds old. It is deleted when the
run's branch is merged. A default clone or fetch does not fetch it, so a reader on another machine fetches it with the
refspec `+refs/veri/runs/*:refs/veri/runs/*`. Its files are only ever added, never renamed or removed:
this is veri's promise to a reader, as the append-only rule below is.

## The session record

A `/vdev` session's cost, kept where a reader on another machine can fetch it. It has two locations:
origin's ref `refs/veri/sessions/<session-id>`, and, from a cloud session (`CLAUDE_CODE_REMOTE=true`),
the branch `veri-sessions/<session-id>`. It is a parentless commit, replaced whole by a force push
each time `session-cost.sh` appends a line to the session's file. Its tree holds one file,
`sessions/<session-id>.jsonl`, the session's `session-cost` lines, redacted as the run record is. Each
line is one JSON object with the keys `event` (always `session-cost`), `ts`, `session`, `command`,
`turns`, `cost_usd`, `issues` (comma-separated issue numbers), `repo` and `checkpoint`. `cost_usd` is `null`,
never a zero or a partial sum, when a turn that used tokens could not be priced. A failed push
leaves the local file as it is. `owed-ops.sh prune` deletes a ref or branch whose commit is older than
`VERI_SESSION_RECORD_DAYS` days (default 14). A default clone or fetch does not fetch the ref; a
reader fetches it with the refspec `+refs/veri/sessions/*:refs/veri/sessions/*`.

## Rules

- **Append-only.** Events and keys are only ever added; none is ever removed or renamed. A key whose
  format is a list of values may gain values the same way.
- **No schema version.** No line carries one; the append-only rule stands in for it.
- **A reader tolerates.** It ignores an event or a key it does not know, and treats a value it does
  not know (one its key's list does not hold yet) as it treats a key it does not know. It survives
  a line that is not valid JSON (a line cut short, bytes that are not UTF-8): it skips that line and
  reads on.

## Private

Everything else veri writes is private and may change, move or vanish without notice:

- `report-cache.json` (`.tdd/report-cache.json`), the PRD report's cache;
- `.tdd/status-last`;
- `conductor.pid`;
- the run worktree's own copy of the events, `.tdd/events.jsonl`, and its path;
- every other file under `.tdd/`;
- every other ref under `refs/veri/`: only `refs/veri/runs/<n>` and `refs/veri/sessions/<session-id>` are published.
