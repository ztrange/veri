## 2. Scope & plan → the ledger

With the ledger and a PR title file written, run `$S/plan-publish.sh <n> <title-file>` for 2–4, 2b
and 2c to its PASS, again on exit 3; on 0 its last lines hold `plan_sha`, `steps`, `pr_url`, `pr_number`,
`verify_plan`, else go on from the sub-step it names.

Decompose the issue into a **plan**: a checklist of small steps, each one cycle's worth and
aligned to an acceptance criterion. Note a step that looks too big for one cycle, but do
**not** gate on it.

**The plan is stage `plan`**: first `VERI_ISSUE=<n> $S/event.sh stage-start stage=plan; date +%s > .tdd/stage-plan.t`; it ends once:
`plan-publish.sh`'s plan commit ends it, else what does (own 2.2 commit, park, stop, bail): `VERI_ISSUE=<n> $S/event.sh stage-end stage=plan status=<exit code>
secs=$(($(date +%s)-$(cat .tdd/stage-plan.t)))`: 0 at a commit, 1 a park, 3 a stop, else the ending call's code.

**An issue holding more than one deliverable is parked, not planned.** Before the plan is
committed, when the issue asks for more than one deliverable, run
`$S/park-issue.sh <n> '<cause naming the deliverables>' '<unblock asking for the split>'` and
run no step. Step count alone never triggers this.

**Plan from the whole issue, not only its criteria.** `## Acceptance criteria` is the
primary alignment; read `## What to build` (and any notes) as a second source for gaps: a
behaviour the prose asks for that no criterion covers still gets a step, phrased as a testable
criterion of your own and added to the ledger (so to the plan comment), never dropped silently.

**When an issue adds code its user or caller reaches through a program's entry point (a command, a route, a scheduled job, a registered handler, a `*-main.ts` file, an npm script), one step's test drives the new behaviour through that entry.** One such step is enough for the issue. A library's public function, and wiring the issue says is done elsewhere, need none.

**A step that brings in code (a port, a new module) comes after the steps whose tests pin its branches, or brings in only those its own test requires;** verify-green rejects a branch no test of the step requires (#760). A branch the code cannot be written without (a loop's fall-through return, a required `else`) is pinned by an earlier step or merged into the step needing it (#775, #2607).

**A Red/Green step whose criterion makes an outcome depend on a condition (when, if, only, unless, a threshold) is followed at once by the step pinning the outcome when the condition does not hold,** unless an earlier step is that step or a committed case already pins it; verify-plan rejects the plan otherwise.

**A step that makes code produce a new outcome an existing caller does not yet handle is ordered after the step that adds that caller's handling.** A new rejection, error or empty result reaching a caller that cannot yet take it turns that caller's existing cases red the moment the producer starts producing it, and Green may not edit a test to put them right (#946, #2607).

**The step that adds a script owes its contract in that same step.** A step that adds a script under `skills/tdd/scripts/` also gives it a no-argument usage line and exit 2, and a declared caller, in that same step, so the step can go green against the repo-wide audits (the `run_cli` no-argument case in `tests/py/unit/test_missing_argument_cli.py`, unreachable); left to a later step, they leave the first step red whatever its green does, as #1621's did.

**A step that changes what older cases pin is preceded by the step that updates them.** When a criterion changes what existing cases outside the step's own Red pin (a script's output: a usage string, a constant, text compared verbatim or by checksum; their input, now refused; what their fakes must return; the calls or their order a fake records), the plan holds a step ahead of the changing one that updates those older cases (not a `⟦skill-edit⟧` step's sentence, below: it carries its own pin updates); Green may not edit a test, so without it they turn red with no leaf allowed to fix them.

**A `⟦skill-edit⟧` step follows the steps building what its rows state;** a later-built row goes on a later one. No other check moves it ahead of the code: when one wants a key or name declared before code reads it (`test_report_reader_keys.py`), the code steps list the `(reader, key)` in that file's `OWED` map in their own Red, and the skill-edit step declares the key, removes the `OWED` entry and names that test file as a pin file.

**A step names exactly one observable outcome.** A behaviour and each distinct refusal, exit code or fail-closed branch its criterion names are planned as separate steps, one outcome per step: Red allows a step one new case ("One criterion, one case") and verify-green rejects a guard no case pins, so a step naming two outcomes cannot go green. The rule is keyed on the count of named outcomes, never on the mere presence of a guard: a step naming one outcome alone, a behaviour or one guard, is not split (#2553).

**Before the ledger is written, each candidate step is checked against the before-state.** A step planned as a Red/Green behaviour change whose test would already pass there is never written as its own Red/Green step: it is dropped when the behaviour already holds before the run, or folded into the earlier step that makes it hold (below). This does not cover a deliberate already-holding step (below) or a `⟦replaces-case⟧` step, whose new case passes on the before-state by design.

**Each candidate step is checked against the earlier steps' tests too.** A step whose behaviour an earlier step's test already covers is folded into that earlier step, never kept as a separate step.

**One step never both renames a pytest, Go or JS case and changes its body.** Work that does both is planned as two steps: the body amended under the old name first, then the rename with the body otherwise unchanged (#2594).

1. Write the plan as a checkbox list to the **ledger** `.tdd/issue-<n>.md`, e.g.:
   ```
   # Plan for #<n> — <issue title>

   - [ ] <step 1: a behaviour-level criterion, one cycle's worth> ⟦criterion 1⟧
   - [ ] <step 2: a gap step no criterion covers>
   ```
   Each step's text is a distinctive, behaviour-level description: it doubles as the substring
   passed to `tick-ledger.sh`. Prefer the issue's criteria wording where it maps to one cycle.
   End each step's line with ` ⟦criterion k⟧`, k the 1-based position of the acceptance
   criterion it serves, and leave a gap step without one: `criterion-finished.sh` reads it to
   decide when the issue's criterion may be ticked.

   A criterion whose only observable is that the repository's test command passes — "the
   suites are green" — is not planned as a Red/Green step: it has no failing test to write,
   so a Red leaf could only answer `UNTESTABLE`. Write it as one line,
   `- [ ] <criterion> ⟦full-suite⟧ ⟦criterion k⟧`, recorded as covered by the full-suite run.

   A criterion whose deliverable is the record of a manual check that only a person can make
   is not planned as a Red/Green step and is never handed to a developer leaf: write it as one
   line, `- [ ] <criterion> ⟦human-owed⟧ ⟦criterion k⟧`.

   A go-red guard (a guard broken, its case watched going red, the code restored) is no such
   check: one line, ``- [ ] <criterion>, probe `<file>` `<old>` → `<new>` on `<case>` ⟦go-red⟧
   ⟦criterion k⟧``, never `⟦human-owed⟧`. `run-step.sh` runs it by `go-red-step.sh`, never the Red
   leaf: `mutation-probe.sh` on that case, the step ticked on the `.tdd/go-red-probed` receipt
   that probe left.

   A criterion that is a property of the branch's own diff — something removed, something
   left unchanged, a change confined to named lines — is not planned as a Red/Green step: a
   test could check it only by reading source text or history, pinning text, not behaviour. Write it as one line, `- [ ] <criterion> ⟦diff-checked⟧ ⟦criterion
   k⟧`, judged against the diff by a blind verifier; its step adds no test. A criterion
   stating a rule future changes must keep is still a Red/Green step, since it constrains
   every later diff, not only this branch's.

   A criterion that changes a unit with a requirements list is that unit's `⟦skill-edit⟧` step (below), save a test-pinned line a `⟦graded-twin: <unit>⟧` Red/Green step carries (below); a criterion that changes prompt or skill text no requirements list claims is planned as a `⟦diff-checked⟧` step, never as Red/Green, judged blind against the diff.

   For each unit with a requirements list that the issue changes (a unit a criterion changes, or one its `## Requirements` section names), the plan holds exactly one `⟦skill-edit⟧` step naming the unit, carrying every criterion that changes the unit and every `## Requirements` row of that unit under its `### <unit>` heading, so the step's scope covers everything the grader judges the unit against. A plan never holds two `⟦skill-edit⟧` steps naming one unit, one per criterion included; a change that is only a test-pinned line a `⟦graded-twin: <unit>⟧` step carries needs none. A change to a unit with a requirements list is planned as its `⟦skill-edit⟧` step whatever kind of step the change would otherwise be, `⟦diff-checked⟧` included; no other step kind (Red, Green, Refactor, `⟦diff-checked⟧`, pin or phased) edits such a unit, save the `⟦graded-twin: <unit>⟧` Red/Green step stated below. A `⟦skill-edit⟧` step whose unit's prose must change says what changes as `; change: <text>`, ahead of its trailing marks. A run signs a requirements list only inside a `⟦skill-edit⟧` step: the conductor never runs `grade-prose.sh` and commits a `GRADED` line on its own, except a `⟦graded-twin: <unit>⟧` step's Green tick, which signs its named unit with `grade-prose.sh`, and the Draft PR step's regrade of a unit the run already signed. When a `⟦skill-edit⟧` step changes a sentence that cases outside the unit pin by checksum or verbatim, the plan names those test files on the step, and that step updates the pins and commits them in its one commit with the unit, its list and `GRADED`; the separate pin-update step above is not planned for that sentence.

   **A Red/Green step whose test pins a line of a graded unit equal to the step's code carries that line's change itself.** Such a line is, for example, the `bail` row of `skills/tdd/JOURNAL.md`, pinned equal to `veri/event_table.py`'s cause list by `unit/test_event_table.py`. The step is marked `⟦graded-twin: <unit>⟧`, names one unit and the pinning test, and changes only the pinned line(s); the plan holds no `⟦skill-edit⟧` step for that change, and that step's Green tick regrades and signs the unit.

   **A criterion that changes a unit with a requirements list plans no Red/Green, pin or `⟦diff-checked⟧` step whose test asserts that unit's wording** — a sentence, a phrase, or a checksum of its text or of a render that includes it — even when the criterion asks for a case: the unit's `⟦skill-edit⟧` step carries the criterion. A step may still test a mechanical fact the unit states: a script it names exists, a heading a parser reads, a phase name the code accepts, a line listing the values the code declares (the parity test a `⟦graded-twin: <unit>⟧` step names).

   On a `⟦skill-edit⟧` step, in place of Red, Green and Refactor, `Read` and run `<base directory>/SKILL-EDIT.md`.

   A criterion that needs `⟦replaces-case⟧`, `⟦guard-subject: <path>⟧`, a `⟦phases: …⟧` shape or `⟦fixture-repair⟧`: `Read` `<base directory>/PLAN-MARKS.md` and plan by it.

   Each step's text carries every constraint the issue attaches to the cases that step covers,
   since leaves work from the step text, not the issue: the case size it must
   keep (a medium case, with a real process), "no production change", and any end-to-end path
   through real processes that must stay covered. A step that can be satisfied only by editing
   a test is planned as a test-only step, never as Red/Green, since Green may not edit a test.
   A step whose criterion already holds is an already-holding step, never `⟦diff-checked⟧`: that
   mark is reserved for steps that leave no test behind. It names the existing cases that cover its
   criterion (its Red reports `HOLDS`) and carries no mark. No step is planned to add a case for
   behaviour the code already gives before the run.

   An issue whose work changes only tests (extracting a repeated helper, sharing a fixture,
   production untouched) is planned as `⟦diff-checked⟧` steps, whatever its label, refactor-kind or not.

   When you plan, not before, `Read` and run `<base directory>/LEGACY.md` for a `## Legacy` spec
   or a `⟦phases: seam,surround⟧` step in the ledger, or, for the `## Refactor` section
   `capture-spec.sh` writes, `<base directory>/REFACTOR-KIND.md`.
2. **Commit the ledger** as the run's starting point. Before committing, run
   `$S/scope-check.sh .tdd/issue-<n>.md .`. It exits 1 when a step names a new `test_<x>.py` under
   `skills/tdd/scripts/tests/py/` whose basename exists under it, stderr naming both paths:
   rename the step's module with a `_process` or `_cli` suffix. It exits 1 when a step
   carries more than one `⟦criterion k⟧` tag, naming the line: rewrite the plan so each such step
   serves one criterion, splitting it where needed. It exits 1, naming the step and the unit, when a
   `⟦diff-checked⟧` step precedes unit U's `⟦skill-edit⟧` step and names U's file not yet in the
   repo, or, while U's `GRADED` file signs U, a row ID (a whole word) under `## U` in the
   `REQUIREMENTS.md` beside U's file: its suite would be red until U is signed; fold the change into
   U's `⟦skill-edit⟧` step. Other steps naming them pass, a Red/Green step building U's rows
   among them. Rerun it after an exit 1. It exits 2, naming the unit, when a `⟦skill-edit⟧` step's unit (its first path-shaped backticked
   token) has no `### <unit>` or `### <unit> (new)` heading in the spec's `## Requirements`, or the spec
   has no `## Requirements` at all, or the step has no such token (stderr
   `no path-shaped unit for skill-edit step: <step>`). Exit 1 or 2 writes no `plan` event and commits nothing; exit 0 commits:
   `git add .tdd/issue-<n>.md && git commit -m "plan: scope #<n> into <k> steps (#<n>)"`.

   **Every ledger commit after this plan commit is checked for growth.** Before it is made, run
   `$S/ledger-growth.sh <plan-ledger-file> .tdd/issue-<n>.md`, the plan-ledger being the ledger as the
   plan commit holds it (`git show <plan-sha>:.tdd/issue-<n>.md` into a temp file). `<plan-sha>` is the
   newest plan commit naming the issue, as `git log --format='%H %s' | $S/ledger-growth.sh plan-sha <n>`
   prints it: after a verify-plan REJECT, the `plan: rewrite` commit is that baseline, never another
   issue's plan commit merged in. A plan step the conductor rewords after the plan commit and before
   verify-plan is committed as `plan: rewrite #<n> …` (the form step 2c gives), never under
   another subject: `plan-sha <n>` takes only `plan: scope` and `plan: rewrite` commits naming `#<n>` as a baseline, so it
   becomes the baseline. Such a rewrite saves the ledger as the last commit holds it
   to a temp file first (`git show HEAD:.tdd/issue-<n>.md`), runs
   `$S/ledger-growth.sh record-rewrite <that file> .tdd/issue-<n>.md` after the rewrite, and stages
   `.tdd/issue-<n>-added.md` with the ledger in that same `plan: rewrite` commit
   (`git add .tdd/issue-<n>.md .tdd/issue-<n>-added.md`), so the steps it adds are recorded by the
   rewrite route itself and never need a hand-written record (a passed `⟦skill-edit⟧` step a post-review change must redo is
   unticked by `$S/ledger-growth.sh reopen .tdd/issue-<n>.md <needle> <change>`, which writes its own record). Each step line the plan commit did not hold must have a matching
   record written by `add-ledger-step.sh` itself, never one the conductor wrote by hand with
   `event.sh`. The records the check reads are the ones `ledger-growth.sh` reads: the tracked
   `.tdd/issue-<n>-added.md` that `add-ledger-step.sh` writes, and the run's `step-added` events
   it wrote. So every commit that inserts a ledger step stages that file with the ledger
   (`git add .tdd/issue-<n>.md .tdd/issue-<n>-added.md`, or `git add -A`), the `⟦suite-repair⟧` and
   `⟦ci-repair⟧` plan commits and the resume's `--planned` commit included. Each such line must
   carry `⟦added⟧` unless that record shows it was inserted as a `⟦suite-repair⟧` or
   `⟦ci-repair⟧` step or with `--planned`. A line that fails either check — exit 1, the
   line named on stderr — is **a bail with cause `step-added-off-route`** (a process failure): the plan
   grew by a route other than `add-ledger-step.sh`, and no commit is made over it (see `<base directory>/BAIL.md`). `ledger-growth.sh` exit 2 — no answer could be obtained (an unreadable
   ledger, plan file or record, no plan commit for `plan-sha`) — is **a bail
   with cause `no-verdict`** (a system failure), never `step-added-off-route`, and no commit is
   made over it (see `<base directory>/BAIL.md`).
   The growth check and the ledger commit are never one chained command. Run the check and keep its
   exit status, then commit only when that status is 0:
   ```
   $S/ledger-growth.sh <plan-ledger-file> .tdd/issue-<n>.md; rc=$?
   [ "$rc" != 0 ] || { git add … && git commit …; }
   ```
3. **Push the branch and open the draft PR** — the run's claim, made as the first act after
   the plan commit, from inside the worktree; while `.tdd/github-outage` names Pull Requests, no
   draft PR is opened, the run goes on, and its `done` event carries `pr=issue#<n>`.
   ```
   $S/push-branch.sh
   VERI_ISSUE=<n> $S/event.sh stage-start stage=draft-pr; t=$(date +%s)
   gh api repos/{owner}/{repo}/pulls -F draft=true -f base=<base> -f head="$(git branch --show-current)" \
     -f title="WIP: <type>: <criterion summary> (#<n>)" \
     -f body="<!-- veri:run-body -->
Closes #<n> — work in progress: <k> steps planned. The ledger .tdd/issue-<n>.md is the source of truth.
<!-- /veri:run-body -->" \
     -q .html_url; rc=$?  # → <pr-url>; <pr-number> is its last path segment
   VERI_ISSUE=<n> $S/event.sh stage-end stage=draft-pr status=$rc secs=$(($(date +%s)-t))
   ```
   `<base>` is what `$S/stack-branch.sh` prints (exit 0), else the default branch (exit 3); where a
   stack is named, every mention of the default branch as the run's base, rebase target or diff
   base in the procedure's files means the stack. The body's first line starts `Closes #<n>`, inside the markers that set it apart as the run's own
   part, the part `$S/pr-body.sh` rewrites; whatever else a body holds is not the run's.
   An open PR saying `Closes #<n>` is the claim other machines see. The title says **WIP**: a
   draft reading as finished is misread; step 4 retitles it and, unless a stack is named,
   readies it.
4. **Mirror the plan** to the issue thread: post a `### 🗺️ Plan` comment, by running `$S/comment.sh <n> plan`, listing the steps,
   naming the test command preflight detected and every leaf will run, and noting that the
   ledger is the source of truth and each step will be blind-verified. The test command is
   there so a wrong one shows on the thread before the first leaf starts, not after a cycle paid for it. The comment also states the hard timeout
   preflight step 7 settled on and where it came from, **naming the tier the measurement was
   of** — `timeout 1200 s (6 × a 200 s full-tier baseline)`, or `timeout 900 s (floor; 40 s
   full-tier baseline)`, or `timeout 900 s (VERI_TIMEOUT set by hand)` — so a reader sees
   which number every leaf is under, why, and that it was timed against a leaf's work, not the
   fast tier no leaf runs (#71). It also names the **skill commit** this run started on,
   `git -C "$S" rev-parse HEAD`: a human reads a run back on the thread, and without the
   version a `### 🛠️ Refactor` comment describing work the run never did looks like a true one.
   When `VERI_SKILL_UNPINNED=1` is set the launch found no commit to pin, and the comment
   says `unpinned` in its place.

## 2b. Start comment

Post a short comment announcing veri has started, naming the branch (and the worktree it is
running in) and the number of plan steps, and noting each phase will be blind-verified:
`gh api repos/{owner}/{repo}/issues/<n>/comments -f body="..."`.

## 2c. Verify the plan (blind)

The plan is the run's definition of done — `criterion-finished.sh` ticks the issue's
criterion from the ledger's own paraphrase of it — so it is verified once, here: after the
ledger is committed (before that there is no plan on disk to read) and before the first step
(a plan caught wrong after step 3 has already been paid for). The `plan` phase is blind like
the other four: its inputs are the issue spec and the proposed ledger, and nothing else. It
runs no tests, so it is the cheapest verification in the run. The same launch also verifies a
mid-run re-plan of an impossible step (`Read` `<base directory>/REVISE.md`, *Re-planning an
impossible step*).

Right before verify-plan launches, refresh the captured spec from the live issue:
`$S/refresh-spec.sh <n> .tdd/issue-<n>-spec.md`. Exit 0 (refreshed) and exit 3 (nothing to
refresh) go on. Exit 2 (no answer) goes on with the capture as it stands. Exit 1 means the
live criteria count differs from the capture's: **bail** with cause `needs-user`, naming both
counts in the bail comment, before the verifier launches (`Read` `<base directory>/BAIL.md`).

**Between the plan commit and verify-plan, look for untested code.** `$S/plan-publish.sh`, or the
conductor where it goes on by hand, launches one `develop-legacy` leaf through `supervise.sh` and
runs `$S/legacy-functions.sh <n>`, unless every step is `⟦diff-checked⟧`, `⟦skill-edit⟧` or
`⟦go-red⟧`. A resume whose record `.tdd/issue-<n>-legacy` exists does not look again. By hand,
after the stop check in *Launching a leaf*, `<full-cmd>` being the all-tier test command:
```
$S/build-develop-prompt.sh legacy .tdd/issue-<n>-spec.md '<full-cmd>' .tdd/issue-<n>.md > .tdd/develop-legacy.prompt
rm -f .tdd/develop-legacy.exit .tdd/develop-legacy.pid
VERI_ISSUE=<n> $S/detach-leaf.sh $S/supervise.sh develop-legacy $S/run-leaf.sh .tdd/develop-legacy.prompt > .tdd/develop-legacy.out
$S/wait-leaf.sh develop-legacy     # foreground; on exit 3 call it again
$S/detach-command.sh start legacy-functions $S/legacy-functions.sh <n>
$S/detach-command.sh wait legacy-functions     # on exit 3 call it again
```
`detach-command.sh wait` exits 0 when `legacy-functions.sh` did; on its exit 1 the code it prints
is that of `legacy-functions.sh`. Route the latter:

- **exit 3** (no function recorded): go on to verify-plan.
- **exit 0** (functions recorded): `plan-publish.sh` stops at this sub-step. `Read`
  `<base directory>/LEGACY.md` and rewrite the plan so that each function recorded has a replacement
  group, ahead of the step that needs it, then call `plan-publish.sh` again.
- **exit 2** (no answer), or a wait that obtains none: **bail** as a system failure (`no-verdict`)
  (`Read` `<base directory>/BAIL.md`).

```
rm -f .tdd/verdict-plan.exit .tdd/verdict-plan.pid
VERI_TEST_CMD='<test-cmd>' VERI_ISSUE=<n> $S/detach-leaf.sh $S/supervise.sh verdict-plan $S/run-verdict.sh --branch-base <branch-base> plan .tdd/issue-<n>-spec.md .tdd/issue-<n>.md > .tdd/verify-plan.reason 2> .tdd/verify-plan.err
$S/wait-leaf.sh verdict-plan     # foreground; on exit 3 call it again
```

The third positional is the **ledger**, where the other phases pass a test path, and there
is no `--step`: the plan has no step under judgement yet. Note the wait's exit code — the
verdict — and read the reason back out of `.tdd/verify-plan.reason` to narrate it. Post a
`### 🗺️ verify-plan — PASS|REJECT` comment, by running `$S/comment.sh <n> verify-plan`, carrying that reason; it names any step the
verifier judged too big for one cycle whichever way the verdict went, so that observation
reaches the thread even on a PASS.

- **PASS (exit 0):** continue to the cycle loop.
- **REJECT (exit 1):** the plan is wrong, not the run — `Read` `<base directory>/REVISE.md` and follow its verify-plan REJECT section.
- **Malformed / killed-stuck (exit 2):** no verdict could be obtained — **bail**, after the stop check in
  *Launching a leaf*: a verifier killed-stuck after its stuck-retry budget (`.tdd/verify-plan.err` carrying `supervise[verify-plan]: killed-stuck`, or `supervise[verdict-plan]: killed-stuck` when its outer supervisor fired first, its verdict event `cause=verify-timeout` either way), or one that finished with no verdict after its mutation probe outlived its cap (`outlived VERI_MUTATION_PROBE_TIMEOUT` on its stdout; `verify.sh` does not relaunch it and writes `cause=verify-timeout`) with cause
  `verify-timeout`, a **process** failure; any other exit 2 as a system failure (`no-verdict`) (see
  `<base directory>/BAIL.md`). A plan nobody looked at is never a PASS.

