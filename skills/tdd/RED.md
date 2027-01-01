## Red — one failing test (developer leaf), then verify-red (blind)

Red by hand ends `$S/seam-settle.sh <n> red-half test_path=<path> target_test=<id>`.
After `run-step.sh` or `red-half.sh` stops on `stopped at 1 tree-check` or `stopped at 3 tree-check`, never run sub-step 1 by hand on that tree:
it holds a stray production change, and a test written against it passes, so verify-red rejects it until `REVISE_BUDGET` is spent.
The stop line names no path: read `git status --porcelain --untracked-files=all` and take each path that is neither a test file
(by `transform-touches-tests.sh`'s rule) nor under `.tdd/`. Restore only those: `git checkout HEAD -- <path>` for a tracked one,
`git clean -f -- <path>` for an untracked one, never the step's red test or `.tdd/`, which a `3 tree-check` stop still holds uncommitted.
Then re-call `$S/run-step.sh <n>`. A flagged path that will not restore **bails** with cause `needs-user`, naming the path (`Read` `<base directory>/BAIL.md`).

1. **Develop.** Before the prompt is built, run `$S/refresh-spec.sh <n> .tdd/issue-<n>-spec.md`.
   Exits 0, 2, 3 go on; the step's `### 🔴 Red` comment names a 0 as a refreshed spec,
   a 2 as the capture kept, either note through `comment.sh red --note-file`.
   Exit 1 (the live criteria count differs from the capture's) **bails** with cause
   `needs-user`, naming both counts in the bail comment, before any leaf of the step
   launches (`Read` `<base directory>/BAIL.md`).
   Then build the prompt from the `red` template — it instructs the leaf either to name the
   existing tests already covering the criterion (`HOLDS`, writing nothing), or to write
   **exactly one** test pinning it to **observable external behavior**, with **no production
   code**, and to run **the suite holding that case**, not the full suite, against the
   unmodified code: the only question Red asks of a new case is whether it fails — and launch
   the leaf **through the supervisor**:
   ```
   $S/build-develop-prompt.sh red .tdd/issue-<n>-spec.md "$($S/next-unchecked.sh < .tdd/issue-<n>.md)" '<test-cmd>' > .tdd/develop-red.prompt
   rm -f .tdd/develop-red.exit .tdd/develop-red.pid .tdd/red-prediction.md .tdd/red-run-output.txt
   VERI_TEST_CMD='<test-cmd>' VERI_ISSUE=<n> VERI_STEP="$(cat .tdd/issue-<n>.md | $S/next-unchecked.sh)" $S/detach-leaf.sh $S/supervise.sh develop-red $S/run-leaf.sh .tdd/develop-red.prompt --permission-mode bypassPermissions > .tdd/develop-red.out 2> .tdd/develop-red.err
   $S/wait-leaf.sh develop-red  # foreground; again on exit 3
   $S/step-cost.sh "$($S/next-unchecked.sh < .tdd/issue-<n>.md)"   # see *The step's cost check*
   ```
   The template also states what a valid test is: behavior, not mechanism (no process, fork
   or call count and no timing across a suite run — those are `make profile`'s job — except
   a call count the criterion itself names, pinned with an in-process spy on the one wrapper
   called, never a `PATH` shim counting real processes); lightweight (~100ms, costly
   dependencies replaced unless the behavior under test IS the dependency); and
   self-contained (never runs another suite, whole or sliced, and never re-runs its own). A
   criterion that cannot be pinned within those rules is not weakened into one that can —
   the leaf reports it untestable instead (below).
   The leaf's report is in `.tdd/develop-red.out`, and ends with the lines you branch on — `TEST_PATH:`, `TARGET_TEST:`,
   `AGAINST_UNMODIFIED: FAILS | PASSES | HOLDS | UNTESTABLE`, `COVERING_TESTS:` (on `HOLDS`), `WHY:`, `FAIL_OUTPUT:`;
   the `AGAINST_UNMODIFIED` value decides the next sub-step.
   If the wait exits **2 (killed-stuck)**, the leaf hung or ran away — **bail**
   cleanly, after the stop check in *Launching a leaf*; do not retry (see `<base directory>/BAIL.md`).
2. **Verify (blind).** First, a report carrying a `NEEDS_VALUE:` line launches no verifier and spends no `REVISE_BUDGET`
   attempt, whatever else it says: **bail** with cause `needs-user`, the bail's question asking for the value the line names
   (`Read` `<base directory>/BAIL.md`). Otherwise branch on the leaf's `AGAINST_UNMODIFIED` line.
   On **`UNTESTABLE`** (no test on disk to judge) skip verify-red and verify-pin and **bail** at once with cause
   `untestable-criterion`, the leaf's `WHY:` as the reason (see `<base directory>/BAIL.md`): a **process**
   failure (the criterion cannot be tested as behavior), not broken plumbing.
   On **`FAILS`**, check the prediction before any verifier: run `red-divergence.sh` on the
   leaf's report and branch on **its** exit code:
   ```
   $S/red-divergence.sh .tdd/red-prediction.md .tdd/red-run-output.txt < .tdd/develop-red.out > .tdd/verify-red.reason; echo $?
   ```
   - **Exit 1 — prediction not written before the run:** the prediction file is missing or newer than the run's output. Narrate "prediction not written before the run" in the `### 🔴 Red` comment, passed to `comment.sh red` through `--note-file`, not a divergence, and write that line to `.tdd/verify-red.reason`. It still spends the attempt like a `REJECT`: skip verify-red and verify-pin and enter the revise loop for red (when a verifier answers `REJECT`, `Read` `<base directory>/REVISE.md`).
   - **Exit 3 — `PREDICTION: MATCHED`:** nothing was surprising. The script printed
     nothing; carry on with the verifier below.
   - **Exit 0 or 2 — diverged, or unreadable:** the test failed for a reason other than the one
     it was written to catch (exit 0), or the report has no readable `PREDICTION:` line (exit 2):
     an unreadable prediction is not a matched one. **Skip verify-red and verify-pin**, keep the script's
     reason in `.tdd/verify-red.reason` (on exit 2 write your own one-line reason there), mark
     `$S/event.sh prediction-diverged`, and beside it run
     `$S/preserve-attempt.sh <n> "$($S/next-unchecked.sh < .tdd/issue-<n>.md)" develop-red 1 prediction-diverged` so the
     surprising test's tree survives the next leaf (best-effort: note a failure and carry on); then enter the
     **revise loop** for red exactly as a verify-red `REJECT` does — the revise leaf answers `.tdd/verify-red.reason`, the attempt spending
     `REVISE_BUDGET` like any other (when a verifier answers `REJECT`, `Read` `<base directory>/REVISE.md`).

   Run `$S/unreplaced-cases.sh "<step line>" .tdd/develop-red.out 2> .tdd/unreplaced-cases.err` on a `⟦replaces-case⟧` step once the
   Red report is written, against the current attempt's report (`.tdd/revise-red-<k>.out` after a red
   revise), before verify-red launches. Exit 1 prints each named case with no `REPLACES:` line:
   give the Red one chance to correct its report. Launch one `develop-replaces-report` leaf, spending no `REVISE_BUDGET`
   attempt and writing no `revise` mark, then run `$S/unreplaced-cases.sh` again as `$S/unreplaced-cases.sh "<step line>" .tdd/develop-red.out .tdd/develop-replaces-report.out` (`.tdd/revise-red-<k>.out` in place of `.tdd/develop-red.out` after a red revise), so a case the Red report already replaced still counts and a correction naming exactly the missing cases does not bail, before verify-red launches.
   Exit 1 again: **bail with cause=unreplaced-cases**, naming each case it printed, and launch no second correction leaf and no verifier — verify-green
   never runs on a step whose named cases lack a replacement (`Read` `<base directory>/BAIL.md`). A first-check exit 2 — no answer could be obtained (no
   readable report, bad arguments) — with `$S/adjudicate.sh left <n>` exit 0 first launches `adjudicate-unreplaced-cases` through `supervise.sh` (`Read` `<base directory>/ADJUDICATE.md`): `route replaces-report` takes the exit-1 path; any other answer (`retry` too) or a spent budget bails with cause=unreplaced-cases, with no second check, correction leaf or verifier (`Read` `<base directory>/BAIL.md`). A second-check exit 2 bails so at once, unadjudicated, with no second correction leaf or verifier (`Read` `<base directory>/BAIL.md`).
   The correction leaf: save the printed cases to `.tdd/replaces-missing.txt` (and read `.tdd/revise-red-<k>.out` in place of `.tdd/develop-red.out` after a red revise), then
   `$S/build-develop-prompt.sh replaces-report .tdd/issue-<n>-spec.md "$($S/next-unchecked.sh < .tdd/issue-<n>.md)" '<test-cmd>' .tdd/develop-red.out .tdd/replaces-missing.txt > .tdd/develop-replaces-report.prompt`,
   `rm -f .tdd/develop-replaces-report.exit .tdd/develop-replaces-report.pid`, then
   `VERI_TEST_CMD='<test-cmd>' VERI_ISSUE=<n> VERI_STEP="$(cat .tdd/issue-<n>.md | $S/next-unchecked.sh)" $S/detach-leaf.sh $S/supervise.sh develop-replaces-report $S/run-leaf.sh .tdd/develop-replaces-report.prompt --permission-mode bypassPermissions > .tdd/develop-replaces-report.out 2> .tdd/develop-replaces-report.err`
   and `$S/wait-leaf.sh develop-replaces-report` in the foreground (on exit 3 call it again).
   Then run `$S/step-cost.sh "$($S/next-unchecked.sh < .tdd/issue-<n>.md)"` like after every other leaf. If that wait exits 1 or 2 (a killed-stuck correction leaf included), launch no verify-red and **bail with cause=replaces-report-failed**; exit 1 is never adjudicated, but on exit 2 with `$S/adjudicate.sh left <n>` exit 0 first launch `adjudicate-replaces-report-failed` through `supervise.sh`, `.tdd/develop-replaces-report.err` its stderr file (`Read` `<base directory>/ADJUDICATE.md`), then bail whatever the answer (`retry` too), never relaunching the leaf (`Read` `<base directory>/BAIL.md`).

   **Before each verify-red launch** (and before each verify-green, below), also check every earlier step's frozen record:
   `$S/tests-frozen.sh check-earlier .tdd/issue-<n>.md --step "$($S/next-unchecked.sh < .tdd/issue-<n>.md)" [--except <case>]…`,
   with one `--except` for each case the current step's route names (`red-contradicted`, `red-supersede`, `repair`,
   `⟦replaces-case⟧`, `⟦fixture-repair⟧`). Exit 1 prints each changed or deleted case of an earlier step, with its step (a pytest, Go or JS case renamed with its text otherwise unchanged is neither changed nor deleted):
   write that to `.tdd/verify-red.reason`, treat the attempt as a verify-red REJECT that spends REVISE_BUDGET, and launch
   no verifier for it. Exit 0 launches the verifier as before; exit 2 is a system failure: **bail** (`Read` `<base directory>/BAIL.md`).

   **Switched off:** with `red` in `.tdd/issue-<n>-skip-verify`, a matched prediction launches no verify-red:
   record `VERI_ISSUE=<n> VERI_ACTOR=conductor VERI_STEP="$($S/next-unchecked.sh < .tdd/issue-<n>.md)" $S/event.sh verify-red-skipped reason=switched-off`,
   write `skipped` to `.tdd/verdict-red.exit`, take the frozen record below (`tests-frozen.sh record --step … --red-case`),
   post 3's `### 🔴 Red` and `$S/comment.sh <n> verify-red` (SKIPPED), then Green. The prediction check,
   `unreplaced-cases.sh` and `tests-frozen.sh check-earlier` still run first. Otherwise, on a matched prediction, run
   the red verifier against the on-disk test and spec, **redirecting its stdout (the
   reason) to a file** — the revise step takes the reason as a *path*:
   ```
   rm -f .tdd/verdict-red.exit .tdd/verdict-red.pid
   VERI_TEST_CMD='<test-cmd>' VERI_ISSUE=<n> VERI_STEP="$(cat .tdd/issue-<n>.md | $S/next-unchecked.sh)" $S/detach-leaf.sh $S/supervise.sh verdict-red $S/run-verdict.sh --branch-base <base> --step "$(cat .tdd/issue-<n>.md | $S/next-unchecked.sh)" --fast-cmd '<fast-cmd>' red .tdd/issue-<n>-spec.md <test-path> <target-test-id> > .tdd/verify-red.reason 2> .tdd/verify-red.err
   $S/wait-leaf.sh verdict-red  # foreground; again on exit 3
   $S/step-cost.sh "$($S/next-unchecked.sh < .tdd/issue-<n>.md)"   # see *The step's cost check*
   ```
   Once verify-red PASSes, record the test files before comment or leaf (`<red-test-id>` is `<test-path>::<case>`):
   ```
   $S/tests-frozen.sh record --step "$($S/next-unchecked.sh < .tdd/issue-<n>.md)" --red-case '<red-test-id>' <test-path>… > .tdd/verify-red.reason; rc=$?
   [ "$rc" = 0 ] || exit "$rc"
   ```
   Exit 1 (Red case gone) is a verify-red REJECT spending `REVISE_BUDGET` (`REVISE.md`); exit 2, a bail (`<base directory>/BAIL.md`).
   Then `$S/red-setup.sh record <n> < .tdd/develop-red.out` once: exit 0, 2 or 3 alike goes on to Green, no Red redone.
   `--step "<step text>"`'s record file is what `$S/tests-frozen.sh path "<step text>"` prints,
   `.tdd/tests-frozen-<k>.record`, `<k>` the first 16 hex digits of the step text's SHA-256, never the text (too long, or holding `/`).
   On **`PASSES`** or **`HOLDS`** the criterion is **already satisfied**: neither goes to verify-red, whose verdict on a
   passing test can only be `REJECT`; both continue at the pin (`Read` `<base directory>/PIN.md`).
   Except on a `⟦replacement⟧` step: there `PASSES`, and `HOLDS` naming a case no earlier `⟦replacement⟧` step of the run added,
   are a rejected Red, revised on `REVISE_BUDGET` with no verify-pin (`Read` `<base directory>/REVISE.md`).
   A red/green `⟦branch-repair⟧` step's `PASSES` is a rejected Red too, revised the same way.
   On `PASSES` of a step carrying none of `⟦replaces-case⟧`, `⟦ci-repair⟧`, `⟦replacement⟧` and `⟦branch-repair⟧`, first run
   `$S/fails-at-base.sh <n> '<target-test-id>'`, then verify-pin below, whatever it answered: exit 0 (the case fails at the branch base),
   exit 1 (it passes there too) or exit 2 (no answer). None of the three bails. A verify-pin PASS discards the test
   (`<base directory>/PIN.md`), and the step's comment then says which of the three answers `fails-at-base.sh` gave.
   The one exception: a revised Red after a rejected rerouted one goes on from that PASS to Green and keeps the test.
   On `HOLDS` first run `$S/holds-step.sh <n> <step-start-sha> <id>…` over the report's `COVERING_TESTS:` ids (split
   on ` | `, each one quoted shell word), the `HEAD` the Red leaf launched on as `<step-start-sha>`: exit 1 (a named case fails) starts the revise loop for red
   (`Read` `<base directory>/REVISE.md`), exit 2 bails (`Read` `<base directory>/BAIL.md`). On its exit 0, or on `PASSES` after the check above,
   run verify-pin, `<id>…` being the `COVERING_TESTS:` ids on `HOLDS` (quoted as above), the `<target-test-id>` on `PASSES`:
   ```
   rm -f .tdd/verdict-pin.exit .tdd/verdict-pin.pid
   VERI_TEST_CMD='<test-cmd>' VERI_ISSUE=<n> VERI_STEP="$(cat .tdd/issue-<n>.md | $S/next-unchecked.sh)" $S/detach-leaf.sh $S/supervise.sh verdict-pin $S/run-verdict.sh --branch-base <base> --step "$(cat .tdd/issue-<n>.md | $S/next-unchecked.sh)" pin .tdd/issue-<n>-spec.md <id>… > .tdd/verify-pin.reason 2> .tdd/verify-pin.err
   $S/wait-leaf.sh verdict-pin  # foreground; again on exit 3
   ```
   On `HOLDS` a PASS ticks with `$S/tick-ledger.sh --already-holds .tdd/verify-pin.reason --case <id> .tdd/issue-<n>.md "$($S/next-unchecked.sh < .tdd/issue-<n>.md)"`,
   one `--case` per id (` ⟂ retired already holds`), posts `$S/comment.sh <n> retire`, and runs no Green and no Refactor:
   the `HOLDS` path never runs `develop-green`. A REJECT starts the revise loop on `REVISE_BUDGET` (`Read` `<base directory>/REVISE.md`).
   A `⟦ci-repair⟧` step is the one exception to `PASSES` and `HOLDS`: its test failed on CI and may pass
   here, so on `AGAINST_UNMODIFIED: PASSES` or `HOLDS` it goes on to Green with the failing CI job's log
   (test id and assertion diff) as its red evidence, never to verify-pin and never to the
   `test: pin` tick-and-commit.
   A step marked `⟦suite-repair⟧` or `⟦ci-repair⟧` is never frozen: for it `record --step` writes nothing and
   `check --step` exits 0, because its fix is often an edit to the very test file the full run or CI left red.
   A step whose trailing marker is `⟦fixture-repair⟧` is frozen like any other, except for the one fixture file its
   text names (`repairs the fixture '<name>' in <path>,`): `check --step` exits 1 naming any other changed test file.
   Either way, note the **wait's exit code** (the verdict) and narrate the reason from
   `.tdd/verify-<phase>.reason`, named for the **verifier** that wrote it (`red`, `pin`, `green`,
   `refactor`) and overwritten by each verification of that phase.
3. **Narrate + branch (the `FAILS` path).** Post a `### 🔴 Red` comment, by running `$S/comment.sh <n> red --note-file <path>`, with the test, the
   failing output, the leaf's `PREDICTED_FAILURE:` and whether the prediction **matched or
   diverged** — with its `PREDICTION_NOTE:` when it diverged. Both halves, always: a thread carrying only one of
   them cannot be read for divergence. Follow it with the `### 🔎 verify-red — PASS|REJECT` text, by running
   `$S/comment.sh <n> verify-red`, carrying the verifier's reason.
   `comment.sh` holds back the Red text and a PASS or skipped verify-red text; they reach the issue as sections
   of the next comment the run posts. A REJECT is posted at once, with the held texts.
   - **PASS (exit 0):** continue to Green.
   - **REJECT (exit 1) whose reason file `.tdd/verify-red.reason` begins with a `GATE:` line:**
     the Red goes back to the Red phase, not the revise loop: launch the `red-repair` red over the step's own target test through `supervise.sh`
     (`$S/build-develop-prompt.sh red-repair .tdd/issue-<n>-spec.md "$($S/next-unchecked.sh < .tdd/issue-<n>.md)" '<test-cmd>' <target-test-id> .tdd/verify-red.reason`, the
     reason file its brief), writing no `revise` mark and spending no `REVISE_BUDGET`
     attempt, then run verify-red again. Taken **once per step**: a later
     `GATE:` REJECT in the step is an ordinary verify-red REJECT, below.
   - **REJECT (exit 1):** enter the **revise loop** — when a verifier answers `REJECT`, `Read` `<base directory>/REVISE.md`. It
     returns either PASS (continue to Green) or budget-exhausted (**bail**, process failure) (`Read` `<base directory>/BAIL.md`).
   - **Malformed / killed-stuck (exit 2):** no verdict: a verifier killed-stuck after its stuck-retry budget (`.tdd/verify-red.err` carrying `supervise[verify-red]: killed-stuck`, or `supervise[verdict-red]: killed-stuck` when its outer supervisor fired first, its verdict event `cause=verify-timeout` either way)
     **bails** with cause `verify-timeout`, a **process** failure; any other exit 2 (an unparseable answer)
     **bails** as a system failure (`no-verdict`), not a clean process stop (see `<base directory>/BAIL.md`). `verify.sh`
     already relaunched a verifier that exited cleanly with no verdict, up to `VERI_NO_VERDICT_RETRIES` times
     (default 1, ADR-0020), so exit 2 arrives only once that budget is spent, save a verifier whose mutation probe
     outlived its cap, which `verify.sh` does not relaunch (a rerun repeats the timeout; `cause=verify-timeout`):
     never relaunch it from the conductor.

