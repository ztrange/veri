## Green — minimum implementation (developer leaf), then verify-green (blind)

Green is taken by hand at `run-step.sh`'s `seam=green-half` stop, from the sub-step it names, else 1; a route's, one of the answers `reroute.sh` runs, at `seam=reroute` (`--hand reroute`).
Green by hand ends `$S/seam-settle.sh <n> green-half test_path=<path>`.

1. **Develop.** Build the prompt from the `green` template — the **minimum** production
   code, no generality the test does not demand, the **test itself untouched**, the
   fast command and the changed files' tests green — and launch **through the supervisor** (exit **2** → **bail**, after the stop
   check in *Launching a leaf*; see `<base directory>/BAIL.md`):
   ```
   $S/build-develop-prompt.sh green .tdd/issue-<n>-spec.md "$($S/next-unchecked.sh < .tdd/issue-<n>.md)" '<test-cmd>' <test-path> '<target-test-id>' '<fast-cmd>' '<owed-cases>' > .tdd/develop-green.prompt
   rm -f .tdd/develop-green.exit .tdd/develop-green.pid
   VERI_TEST_CMD='<test-cmd>' VERI_ISSUE=<n> VERI_STEP="$(cat .tdd/issue-<n>.md | $S/next-unchecked.sh)" $S/detach-leaf.sh $S/supervise.sh develop-green $S/run-leaf.sh .tdd/develop-green.prompt --permission-mode bypassPermissions > .tdd/develop-green.out 2> .tdd/develop-green.err
   $S/wait-leaf.sh develop-green  # foreground; again on exit 3
   $S/step-cost.sh "$($S/next-unchecked.sh < .tdd/issue-<n>.md)"   # see *The step's cost check*
   ```
   Red's report gives the test path and target test id. The leaf's report, `.tdd/develop-green.out`,
   ends with `IMPL_PATH:` (the production files it created or changed) and `SUITE: GREEN | RED`
   plus the suite's final summary line; both go into the narration.

   After the wait exits 0, first: a report carrying a `NEEDS_VALUE:` line launches no verifier and spends no `REVISE_BUDGET`
   attempt, whatever else it says: **bail** with cause `needs-user`, the bail's question asking for the value the line names
   (`Read` `<base directory>/BAIL.md`).

   Otherwise, before verify-green, run `$S/suite-reported.sh develop-green 2> .tdd/suite-reported.err`:
   exit 2 (no `SUITE:` line) launches no verifier: on `$S/adjudicate.sh left <n>` exit 0, launch `adjudicate-report-missing` through `supervise.sh`,
   `.tdd/suite-reported.err` its stderr file (`Read` `<base directory>/ADJUDICATE.md`); on exit 3 or any answer, `retry` included, **bail** as a system failure with cause
   `report-missing`, with no second `suite-reported.sh` call or relaunch (`Read` `<base directory>/BAIL.md`). A green that stops because the test looks wrong is exempt, unadjudicated: it
   keeps its verify-green REJECT (a process outcome), never a `report-missing` bail.

   **A green report carrying `WRONG_TEST:` or a `SUPERSEDED:` line** gets `$S/wrong-test-route.sh --spec .tdd/issue-<n>-spec.md .tdd/develop-green.out '<target-test-id>'` before any revise:
   - exit 0 prints `red <case>`, a case other than the step's own that the report's `CONTRADICTS:` line names (a case cited only in the `WRONG_TEST:` text is evidence and routes to `repair`; a report of `WRONG_TEST:` with `CONTRADICTS:` is exempt from the `SUITE:` line as the `green-wrong-test-contradicts` format). Run it with `VERI_STEP` the current step; on exit 0 write a `reroute` event before the launch: `VERI_ISSUE=<n> VERI_ACTOR=conductor VERI_STEP="$($S/next-unchecked.sh < .tdd/issue-<n>.md)" $S/event.sh reroute case=<case> kind=red`, `kind` being the route's first word, so a repeat reroute of one kind is told apart from a repeat of any other. The `red`, `repair`, `supersede` and `fixture` routes share the step's one free reroute, free only as the step's first reroute of any kind but `test-text`: a later `WRONG_TEST:` in the same step, once that reroute is used, answers `revise` (exit 3) and spends one `REVISE_BUDGET` attempt, except a `WRONG_TEST` that names no case, which is bounded on its own (see `repair` below). Write no `revise` mark and spend no `REVISE_BUDGET` attempt for the free one. Restore production to `HEAD` with `$S/restore-production.sh <test-path> <case's file>` (on `repair` each named case's file) before its leaf; exit 2: **bail** (`Read` `<base directory>/BAIL.md`). Launch the `red-contradicted` red over that case through `supervise.sh` (`build-develop-prompt.sh red-contradicted`), verify it with verify-red like any red, re-record the frozen tests (below) over both test paths, and retry green.
   - exit 0 may print `repair <case> <superseded>…`, a case the step's own Red wrote (its `<red-test-id>` or one in its red record), with any older cases the report's `SUPERSEDED:` lines list. It shares the step's one free reroute with `red`, `supersede` and `fixture`, except a `WRONG_TEST` that names no case (a `WRONG_TEST:` line whose body is not `none`, or a `WRONG_TEST` claim in prose that is neither negated nor quoted), and writes the same `reroute` event with `kind=repair` before the launch, with no `revise` mark and no `REVISE_BUDGET` attempt. A `WRONG_TEST` naming no case gets `repair <the step's own case>` even once the free reroute is spent, and once more after it, never `revise`, spending no `REVISE_BUDGET` attempt: when the step's `reroute` events after its first already hold a `kind=repair` one, `wrong-test-route.sh` exits 1 printing `repair-exhausted <case>`: **bail** with cause `repair-reroutes-exhausted`, a process failure (`Read` `<base directory>/BAIL.md`). A `WRONG_TEST:` line whose body is `none`, and a report that mentions WRONG_TEST only negated or quoted, still answer `revise`. Launch the `red-repair` red through `supervise.sh` (`build-develop-prompt.sh red-repair <case> .tdd/develop-green.out <superseded>…`: the case, the green report, which says why it is wrong, and the superseded cases), verify it with verify-red like any red, re-record the frozen tests (below) over both test paths, and retry green.
   - exit 0 may print `supersede <case> <case>…`, two or more older cases the green report's `SUPERSEDED:` lines name because the step's change supersedes what they assert. It writes the same `reroute` event with `kind=supersede` before the launch, `case=` naming every case the route names, with no `revise` mark or `REVISE_BUDGET` attempt. Launch the `red-supersede` red through `supervise.sh` (`build-develop-prompt.sh red-supersede .tdd/develop-green.out <case>…`, every named case), verify each edited case with verify-red like any red, re-record the frozen tests (below) over every test path, and retry green.
   - exit 0 may print `supersede-diff <case> <case>…`, older cases the green report's `SUPERSEDED:` lines name that assert behaviour the step does not change, the step's own Red case already recorded and verified. It shares the step's one free reroute with `red`, `repair`, `supersede` and `fixture`, and writes the same `reroute` event with `kind=supersede-diff` before the launch, `case=` naming every case the route names, with no `revise` mark or `REVISE_BUDGET` attempt. Before the `red-supersede` leaf runs, record `<pre-reroute-sha>` as the output of `git stash create` (a snapshot of the working tree holding the step's uncommitted implementation and its own Red case, which leaves the tree untouched), or `git rev-parse HEAD` when it prints nothing; launch the `red-supersede` red through `supervise.sh` (`build-develop-prompt.sh red-supersede .tdd/develop-green.out <case>…`, every named case), and have the blind `diff` verifier judge the edit as a test-only change, never verify-red and never verify-pin: `run-verdict.sh --step "<STEP>" --fast-cmd '<fast-cmd>' --supersede-base <pre-reroute-sha> --branch-base <base> diff .tdd/issue-<n>-spec.md <step-base-sha>`, launched and waited on as *Launching a leaf* sets out (`verdict-diff`), so it judges only `git diff <pre-reroute-sha>`: the `red-supersede` edits to the named cases, never the step's own implementation or Red case, which verify-green judges on the retried green. A diff touching a production file or removing an assertion is a REJECT spending `REVISE_BUDGET` (`Read` `<base directory>/REVISE.md`). On PASS re-record the frozen tests (below) over every test path and retry green. With `diff` in `.tdd/issue-<n>-skip-verify`, no `diff` verifier judges the edit: record `VERI_ISSUE=<n> VERI_ACTOR=conductor VERI_STEP="$($S/next-unchecked.sh < .tdd/issue-<n>.md)" $S/event.sh verify-diff-skipped reason=switched-off`, write `skipped` to `.tdd/verdict-diff.exit`, and take that PASS branch.
   - exit 0 may print `prep <case> <case>…`, older cases the step's change must keep passing, given once the step's free reroute is spent. `Read` `<base directory>/REVISE.md` for what to do on it.
   - exit 3 (`revise`) runs the existing revise path unchanged: the verify-green REJECT.
   - exit 0 may print `test-text <path>:<line>…`, when all of a verify-green REJECT's `TEST_TEXT:` lines name test files in the step's frozen record: text the step's developer may not edit. Spend no `REVISE_BUDGET` attempt of Green and take no free reroute: write the `reroute` event with `kind=test-text`, copy the reason to `.tdd/verify-red.reason` and revise red on it (`Read` `<base directory>/REVISE.md`). A revise of green whose re-verify REJECT holds only `TEST_TEXT:` findings routes the same way, on `.tdd/verify-green.reason`; one that also holds production findings is not routed: it revises green on those production findings, its `TEST_TEXT:` lines passed marked as frozen test text that is not the leaf's to fix.
   - The list has no `missing` answer. The conductor's `mutation-parity.sh` REJECT is never routed through `wrong-test-route.sh`: save its stderr as `.tdd/verify-red.reason` and revise red on it, spending `REVISE_BUDGET` (`Read` `<base directory>/REVISE.md`).
   - exit 0 may print `fixture <path> <name>`: `<name>` is a function defined in the test file `<path>` that is not a test case (a helper, fixture or shared setup). It spends no `REVISE_BUDGET` attempt. Insert before the current step with `add-ledger-step.sh … before` the step `<the current step's criterion>: repairs the fixture '<name>' in <path>, reproduced by a case in <path> ⟦fixture-repair⟧`, commit the ledger, write the same `reroute` event with `kind=fixture`, and run that step's cycle; the current step then resumes at develop-green with its red case and frozen record kept. `add-ledger-step.sh` exit 1 **bails** with cause `fixture-owed`, a process failure; exit 2 (stderr in `.tdd/add-ledger-step.err`) is judged and bailed as the `SPLIT:` exit 2 below (see `<base directory>/BAIL.md`). A `fixture` route is taken only when the helper is defined in the step's own test file, the one before `::` in a `<file>::<case>` id; an id with no `::` (the Go and JS names) falls back to searching every test file. A helper the `WRONG_TEST` text cites as the correct pattern to follow (`… is the correct fake to build it on`, `… as <name> does`) is not the defective fixture: that report gets `repair <the step's own case>`. So does a report that names a helper and also the step's own case, on a `CONTRADICTS:` line or in the `WRONG_TEST` text: the defect is in that case, not in a shared fixture. A `⟦fixture-repair⟧` step's own `WRONG_TEST` never gets a `fixture` answer.
   - exit 2: read stderr's reason, **bail** `route-unresolved`, no `REVISE_BUDGET` used (`<base directory>/BAIL.md`).
   - With `green` in `.tdd/issue-<n>-skip-verify`, the routes read from the green report (`red`, `repair`, `supersede`, `supersede-diff`, `fixture`) still fire; only a verify-green reason is never routed.
   - With `red` in `.tdd/issue-<n>-skip-verify`, no reroute launches verify-red: record the event and `skipped` as Red's **Switched off** does, then go on as on that reroute's PASS (re-record the frozen tests, retry green).

   After a reroute's red leaf, re-record the step's frozen tests with this one command, which captures `$?` and stops on a non-zero status rather than echoing it; its `--red-case '<red-test-id>'` checks the step's own Red case still exists in its test file:
   ```
   $S/tests-frozen.sh record --step "$($S/next-unchecked.sh < .tdd/issue-<n>.md)" --red-case '<red-test-id>' <test-path>… > .tdd/verify-red.reason; rc=$?
   [ "$rc" = 0 ] || exit "$rc"
   ```
   Exit 1 is a verify-red REJECT spending `REVISE_BUDGET` (`Read` `<base directory>/REVISE.md`): a reroute deleted the case, nothing is re-recorded, and the deleted case, named on stdout, is left in `.tdd/verify-red.reason` as the reason. Exit 2 is a **bail** as a system failure (`Read` `<base directory>/BAIL.md`).

   After that and before verify-green is launched, run `$S/tests-frozen.sh check --step "$($S/next-unchecked.sh < .tdd/issue-<n>.md)" > .tdd/tests-frozen-check.err 2>&1`.
   On tests-frozen exit 1 a test file changed since verify-red. At the step's first such refusal, when `$S/adjudicate.sh left <n>` and
   `$S/adjudicate.sh deviation-left <n>` both exit 0, run the adjudicator for the cause `tests-frozen-refused` as
   `<base directory>/ADJUDICATE.md`'s *Procedure* says (`Read` it; the `<stderr-file>` is `.tdd/tests-frozen-check.err`, holding the changed files the check named,
   the `<command…>` `tests-frozen.sh check --step <STEP>`). On `deviate`, run the blind `diff` verifier on the step's test-only edit: `<frozen-edit>` is the output of
   `$S/tests-frozen.sh snapshot --step "$($S/next-unchecked.sh < .tdd/issue-<n>.md)"`, a commit whose parent holds each named file at its
   frozen content and which holds it as on disk, so `git diff <frozen-edit>~1 <frozen-edit>` is exactly what `tests-frozen.sh diff --step` prints; then run
   `run-verdict.sh --step "<STEP>" --fast-cmd '<fast-cmd>' --frozen-edit <frozen-edit> --branch-base <base> diff .tdd/issue-<n>-spec.md <step-base-sha>`,
   whose verifier passes only an edit that keeps or strengthens what verify-red judged, as for
   `supersede-diff` (`verdict-diff`; with `diff` in `.tdd/issue-<n>-skip-verify`, take the PASS branch, recording `verify-diff-skipped` as that route does). A `snapshot` exit 2 is a **bail** as a system failure (`Read` `<base directory>/BAIL.md`). On PASS, re-record the frozen tests with the command above
   (`tests-frozen.sh record --step … --red-case '<red-test-id>' <test-path>…`, a non-zero exit stopping as there), emit
   `VERI_ISSUE=<n> VERI_ACTOR=conductor $S/event.sh deviated rule=tests-frozen step=<k> reason="<reason>"`, then insert the
   ledger line `deviated from tests-frozen at step <k>: <action> — <reason> ⟦human-owed⟧ ⟦deviation tests-frozen⟧` after the step,
   its text carrying no `⟦criterion k⟧` (the line inherits the step's criterion and gains `⟦added⟧`), the mark first, since it reads the step's title (#437):
   ```
   step="$($S/next-unchecked.sh < .tdd/issue-<n>.md)"; VERI_ISSUE=<n> VERI_ACTOR=conductor VERI_STEP="$step" $S/event.sh step-added anchor="$step" added=1
   $S/add-ledger-step.sh .tdd/issue-<n>.md after "$($S/next-unchecked.sh < .tdd/issue-<n>.md)" '<the deviation line>' 2> .tdd/add-ledger-step.err
   ```
   Then commit the ledger with `.tdd/issue-<n>-added.md` (`git add .tdd/issue-<n>.md .tdd/issue-<n>-added.md`) once the ledger-growth check passes, and launch verify-green.
   **`add-ledger-step.sh` exit 1 → bail with cause `step-add-declined`**; **exit 2**: with `$S/adjudicate.sh left <n>` exit 0, first launch `adjudicate-step-add-refused` through `supervise.sh` (`Read` `<base directory>/ADJUDICATE.md`); then, on any answer (`retry` too), **bail** with cause `step-add-refused`, calling `add-ledger-step.sh` no more — see `<base directory>/BAIL.md`.
   A `diff` REJECT is a verify-green REJECT spending `REVISE_BUDGET`; no deviation is recorded or spent.
   Otherwise, or on any answer but `deviate`, write a reason naming the changed file to
   `.tdd/verify-green.reason`: a verify-green REJECT spending REVISE_BUDGET, with no verifier launched
   for that attempt. Run the earlier-steps check there too, as before verify-red: its exit 1 is a verify-green
   REJECT naming the case and its step, spending REVISE_BUDGET, with no verifier launched; exit 2 bails (see `<base directory>/BAIL.md`). On tests-frozen exit 0 (and
   earlier-steps exit 0) launch the verifier as before.
   On tests-frozen exit 2 the check could not answer: **bail** as a system failure, never a REJECT, launching no verifier (`Read` `<base directory>/BAIL.md`).

   **`SPLIT:` lines in place of those two** — the step needed more than one new behaviour at
   once, so the leaf implemented nothing and named one to three smaller criteria instead.
   With nothing to judge, launch no verify-green. Restore the
   tree to `HEAD` first — Red's test is uncommitted, and left on disk it becomes the first
   split step's inherited red — then put the criteria into the plan ahead of this step, in
   **one** call, and commit the grown ledger:
   ```
   git reset --hard HEAD
   git clean -f -- <test-path>   # a test file Red created is untracked, so the reset leaves it; one git already tracked the reset restored
   step="$($S/next-unchecked.sh < .tdd/issue-<n>.md)"; VERI_ISSUE=<n> VERI_ACTOR=conductor VERI_STEP="$step" $S/event.sh step-added anchor="$step" added=<count>
   step="$($S/next-unchecked.sh < .tdd/issue-<n>.md)"; VERI_ISSUE=<n> VERI_ACTOR=conductor VERI_STEP="$step" $S/event.sh step-split anchor="$step" added=<count>
   $S/add-ledger-step.sh .tdd/issue-<n>.md before "$($S/next-unchecked.sh < .tdd/issue-<n>.md)" '<SPLIT: value>' … 2> .tdd/add-ledger-step.err   # every SPLIT: value in ONE call
   git add -A && git commit -m "plan: split <STEP summary> into <count> smaller steps (#<n>)"
   ```
   The two marks go first: they read the step's title, which the insertion moves (#437). No
   `--criterion`: a split keeps its anchor's criterion, being the same behaviour broken smaller.
   Then loop back to `next-unchecked.sh`, which hands over the first split step; **STEP** itself
   starts again from Red once the steps ahead of it are done.

   **`add-ledger-step.sh` exit 1 → bail with cause `step-add-declined`** — see `<base directory>/BAIL.md`. Nothing
   was inserted (an unreadable `⟦replaces-case⟧` text or a second one-per-run repair step): the step's own red is
   discarded and the smaller steps it needs are not in the plan.
   **`add-ledger-step.sh` exit 2**: with `$S/adjudicate.sh left <n>` exit 0, first launch `adjudicate-step-add-refused` through `supervise.sh` (`Read` `<base directory>/ADJUDICATE.md`); then, on any answer (`retry` too), **bail** with cause `step-add-refused`, calling `add-ledger-step.sh` no more — see `<base directory>/BAIL.md`.

   **A `TIDY_FIRST:` line in place of `SPLIT:` lines:** `Read` `<base directory>/TIDY-FIRST.md`.
2. **Verify (blind)** — the verifier shape; its wait's code is the verdict.
   Neither verify-green nor the develop leaf runs more than the fast tier and the changed files' tests, never the `affected` tier or a broader one: a
   break outside them surfaces at the one full-suite run in *4. Draft PR*.
   The `⟦replaces-case⟧` unreplaced-cases check already ran in *Red*, before verify-red; not rerun.
   A ⟦replaces-case⟧ step only: run `$S/replaces-case-survivors.sh "<step text>"` before launch.
   **Switched off:** with `green` in `.tdd/issue-<n>-skip-verify`, launch no verify-green: record
   `VERI_ISSUE=<n> VERI_ACTOR=conductor VERI_STEP="$($S/next-unchecked.sh < .tdd/issue-<n>.md)" $S/event.sh verify-green-skipped reason=switched-off`,
   write `skipped` to `.tdd/verdict-green.exit`; the checks before launch and `mutation-parity.sh` still run first,
   then post 3's two comments (`verify-green` says SKIPPED) and take its PASS branch. Otherwise:
   ```
   rm -f .tdd/verdict-green.exit .tdd/verdict-green.pid
   VERI_TEST_CMD='<test-cmd>' VERI_ISSUE=<n> VERI_STEP="$(cat .tdd/issue-<n>.md | $S/next-unchecked.sh)" $S/detach-leaf.sh $S/supervise.sh verdict-green $S/run-verdict.sh --branch-base <base> --step "$(cat .tdd/issue-<n>.md | $S/next-unchecked.sh)" --fast-cmd '<fast-cmd>' green .tdd/issue-<n>-spec.md <test-path> <target-test-id> > .tdd/verify-green.reason 2> .tdd/verify-green.err
   $S/wait-leaf.sh verdict-green  # foreground; again on exit 3
   $S/step-cost.sh "$($S/next-unchecked.sh < .tdd/issue-<n>.md)"   # see *The step's cost check*
   ```
   On a `⟦replaces-case⟧` step, a PASS is accepted only once the conductor's own run of
   `$S/mutation-parity.sh <pairs-table>` on that step's pairs table exits 0; exit 1 is a
   REJECT, exit 2 a bail (`<base directory>/BAIL.md`). The PR body's pairs table is that run's report; each row it
   reports owed goes into the PR body under `## Owed by a human`. On the survivors run's exit 1, which prints the
   named cases the suite still holds, the conductor relaunches the green leaf naming them,
   records the relaunch as an event (`$S/event.sh`), and launches no verifier on that green. Each such relaunch spends one `REVISE_BUDGET` attempt, the verdict
   axis, since a surviving named case is a mechanical rejection of the green; when the budget
   is spent the run bails with `cause=revise-exhausted` (`Read` `<base directory>/BAIL.md`).
3. **Narrate + branch.** Post `### 🟢 Green` (the implementation and the green suite output) by
   running `$S/comment.sh <n> green` and `### 🔎 verify-green — PASS|REJECT` (the reason) by running
   `$S/comment.sh <n> verify-green`.
   `comment.sh` holds back the Green text and a PASS or skipped verify-green text; they reach the issue
   as sections of the next comment the run posts. A REJECT is posted at once, with the held texts.
   - **PASS — check off the ledger step and commit atomically.** Tick STEP, then commit the
     code **and** the ticked ledger in **one** commit so git and ledger never diverge.
     `--refactor-pending` appends ` ⟂ refactor pending` to that same line: the refactor loop and
     verify-refactor are still ahead, so an interrupted run resumes into that loop rather than
     reading the tick as *done*.
     **Before the tick, on every step not marked `⟦skill-edit⟧`, run
     `$S/graded-changed.sh <step-base-sha>`** over the step's commits, `<step-base-sha>` being the
     commit the step started from (`git log -1 --format=%H -- .tdd/issue-<n>.md`). Its exit 1
     prints each graded unit the step changed: **bail** with cause `graded-edit-outside-skill-edit`,
     a process failure, naming each unit it printed, and tick nothing (`Read` `<base directory>/BAIL.md`).
     The one exception is a step marked `⟦graded-twin: <unit>⟧`: a printed unit that is its named
     unit does not bail; any other printed unit, on any step, still bails as above, naming each such unit (`Read` `<base directory>/BAIL.md`).
     On that step the conductor grades the named unit before the tick, with
     `$S/grade-prose.sh <requirements-file> <unit>`, and commits the `GRADED` line it writes in the
     step's one tick commit. A grader REJECT (exit 1) ticks and commits nothing and goes round the
     revise loop as a verify-green REJECT of the step (`Read` `<base directory>/REVISE.md`).
     A grader exit 2 **bails** with cause `no-verdict`, ticking nothing (`Read` `<base directory>/BAIL.md`).
     ```
     $S/tick-ledger.sh --refactor-pending .tdd/issue-<n>.md "$($S/next-unchecked.sh < .tdd/issue-<n>.md)"
     git add -A && git commit -m "feat: <STEP summary> (#<n>)"
     $S/push-branch.sh
     $S/pr-body.sh <pr-number> <body-file>
     ```
     The `<body-file>` holds `Closes #<n> — work in progress: <done> of <total> steps done. The ledger .tdd/issue-<n>.md is the source of truth.`
     `pr-body.sh` rewrites only the run's marked part of the PR body, keeping every other part,
     an operator's appended section included; the body is never replaced whole with
     `gh api -X PATCH … -f body=…`.
     Of the records `$S/ledger-steps.sh < .tdd/issue-<n>.md` prints, `<done>` counts those whose
     second field is `done` and `<total>` all of them, after the tick so the step just closed is in the number.
     **On a bug run that subject is `fix:`, not `feat:`** — `fix: <STEP summary> (#<n>)`.
     A bug run is one whose issue carries the `bug` label, the fact step 1 read to give the
     spec its `## Bug` section.
     The first `push-branch.sh` call creates the remote branch, later ones fast-forward, and no
     PR is opened, so nothing asks for review before the run is ready. An unreachable remote is
     **not** a bail — `push-branch.sh` retries it, records a `push-failed` event and exits 0, so the
     tick and commit stand. On exit **1** (the remote rejected a non-fast-forward) launch the
     reconcile leaf: `Read` and run `<base directory>/RECONCILE.md`.
     On exit **2** (its event could not be written) **bail** (`Read` `<base directory>/BAIL.md`).
     **Then run `$S/stop-requested.sh`**, immediately after that push: this ledger commit is
     the boundary `at-ledger` was waiting for, and `at-leaf` and `now` have nothing left to
     abandon, so on exit 0 any mode it printed goes to *Stopping* here (`Read` `<base directory>/STOPPING.md`). On exit 2 go to
     *Stopping* in mode `at-ledger`, narrating that the request was unreadable. On exit 3
     continue to the Refactor loop.
     A `⟦ci-repair⟧` step's green is judged against a fresh CI run on the pushed fix,
     not only a local `make test`: after the push, *4. Draft PR*'s `wait-ci.sh` line
     is called on the pushed sha and read as that step reads it. A red
     CI there is the second red, and **bails** with cause `ci-red` (see `<base directory>/BAIL.md`).
     Its verify-green is the ci-repair variant, judging only evidence that exists before the push — the failing job's log before the fix, a diff touching what it names, the local suites green — not the local revert-goes-red check, which a CI-only failure can never pass; the green CI run on the pushed fix comes after. It never requires a CI run on the fix: its CI verdict is that post-push `wait-ci.sh` wait, where red bails `ci-red` (see `<base directory>/BAIL.md`).
   - **REJECT (exit 1):** enter the **revise loop** — `Read` `<base directory>/REVISE.md`. On a
     recovered PASS, do the same atomic tick-and-commit and continue; on budget-exhausted,
     **bail** (see `<base directory>/BAIL.md`).
   - **Malformed / killed-stuck (exit 2):** **bail** — a verifier killed-stuck after its stuck-retry budget (`.tdd/verify-green.err` carrying `supervise[verify-green]: killed-stuck`, or `supervise[verdict-green]: killed-stuck` when its outer supervisor fired first, its verdict event `cause=verify-timeout` either way), or one that finished with no verdict after its mutation probe outlived its cap (`outlived VERI_MUTATION_PROBE_TIMEOUT` on its stdout; `verify.sh` does not relaunch it and writes `cause=verify-timeout`)
     with cause `verify-timeout`, a **process** failure; any other exit 2 as a system failure (`no-verdict`);
     see `<base directory>/BAIL.md`.

