## Revising on a REJECT

At a REJECT of red, green, refactor or diff `$S/run-step.sh` has already run `$S/revise.sh <n> <phase>`; by hand (`--hand revise`, or a stop it names) go on by the sub-step its last line names.

A `REJECT` (verify.sh exit **1**) does **not** stop the run. The conductor gets a bounded
**attempt budget** — `REVISE_BUDGET` revise attempts, **default 2** — to satisfy the blind
verifier before bailing the step. The rejection **reason is the carry-forward signal**:
leaves never share context, so each revise leaf is told explicitly what to fix.

A revise of red, green or refactor is built from a prompt that asks for no `SUITE:` line, so its wait
exits 0 straight into its verifier and nothing checks for the line. The `diff` revise does ask for one:
its check is stated in DIFF-CHECKED.md (`Read` `<base directory>/DIFF-CHECKED.md`).

The phases sent to `build-develop-prompt.sh revise <phase>` are red, green, refactor, transform, diff, rebase and the interface phases expand, beside, cover-new, dual-stub, migrate, contract-a, contract-b; a rejected transform is revised as `revise transform`, never mapped to `refactor`; a rebase rejection (the Draft PR step's rebase verifier) is revised as `revise rebase`. A `verify-branch` REJECT is never revised and spends no `REVISE_BUDGET` attempt: it appends one red/green `⟦branch-repair⟧` step, with no `⟦diff-checked⟧`, per `UNPINNED:` line of the reason, or one `⟦diff-checked⟧` `⟦branch-repair⟧` step when the reason holds none, or bails `branch-rejected` past `VERI_BRANCH_REPAIRS` rounds (DRAFT-PR.md, *The `verify-branch` stage*); a `⟦diff-checked⟧` repair step's own REJECT is a `diff` REJECT, revised as `revise diff`, and a red/green repair step's is revised as its phase's.

A revise of green whose leaf reports `WRONG_TEST: <why>` is exempt from the `SUITE:` line (formats `revise-wrong-test` with `SUPERSEDED:`, `revise-wrong-test-contradicts` with `CONTRADICTS:`) and is routed as a
develop-green `WRONG_TEST:` report is, as is one carrying a `SUPERSEDED:` line, with or without `WRONG_TEST:`: `$S/wrong-test-route.sh --spec .tdd/issue-<n>-spec.md .tdd/revise-green-<k>.out '<target-test-id>'` runs
before the attempt is counted; its exit 0 writes no `revise` mark, spends no `REVISE_BUDGET` attempt and launches
the `red-contradicted` red, its exit 3 keeps the attempt's main outcome, a verify-green REJECT, and its exit 2 is
a bail with cause `route-unresolved`, never a `report-missing` bail (`Read` `<base directory>/BAIL.md`).
A `repair <case>` answer launches `red-repair` over the revise-green report instead.
A revise of green whose re-verify REJECTs with only `TEST_TEXT:` findings in `.tdd/verify-green.reason` launches no further green attempt: that reason goes to `$S/wrong-test-route.sh --spec .tdd/issue-<n>-spec.md .tdd/verify-green.reason '<target-test-id>'`, as a verify-green REJECT before any revise does, and its `test-text` answer writes a `reroute` event with `kind=test-text`, copies the reason to `.tdd/verify-red.reason` and revises red on it, spending no further attempt of Green's `REVISE_BUDGET`, since the frozen test text it names is no green developer's to edit. A re-verify REJECT holding `TEST_TEXT:` lines beside production findings is not routed: it goes on to the next green attempt, which is given only the production findings, never the frozen test text.
A mutation-parity REJECT is never routed through `wrong-test-route.sh`: its stderr, saved as `.tdd/verify-red.reason`, is the reason red is revised on, spending `REVISE_BUDGET`. No reason, a verify-green or mutation-parity REJECT's or a revise of green's report, is routed through a `missing` reroute: the route's list has no `missing` answer.
The route runs with `VERI_STEP` set to the current step and its exit 0 writes a `reroute` event with `VERI_STEP` before the launch, carrying `kind=<kind>`. A repeat red, repair, supersede or fixture reroute in the step takes the revise path and spends one `REVISE_BUDGET` attempt, except a `WRONG_TEST` that names no case: it routes `repair` once more after the free reroute, and the next one exits 1 (`repair-exhausted`) and bails with cause `repair-reroutes-exhausted`; it never takes the revise path. A `fixture` route is taken only when the helper is defined in the step's own test file, the one before `::` in a `<file>::<case>` id; an id with no `::` (the Go and JS names) falls back to searching every test file.

**The `prep` answer.** When `wrong-test-route.sh` exits 0 printing `prep <case> <case>…`, the cases are older tests that must hold both before and after the stuck step's change. The answer is also taken when `reroute.sh` stops with the last line `stopped at route prep <case>…`, which it does when the rerouted red of a `red` or `supersede` route reports `AGAINST_UNMODIFIED: PASSES`: act on those cases exactly as on a `prep` answer from `wrong-test-route.sh`, the same discard, insertion, ledger commit and `kind=prep` `reroute` event, and an `add-ledger-step.sh` refusal bails as below. Spend no `REVISE_BUDGET` attempt and write no `revise` mark for the stuck step. Discard the stuck step's uncommitted work the way the exhausted split does:
```
git reset --hard HEAD
git clean -f -- <test-path>
```
Then insert one step before the stuck step with `$S/add-ledger-step.sh .tdd/issue-<n>.md before "<stuck step>" '<text>' 2> .tdd/add-ledger-step.err`, whose text carries the mark `⟦diff-checked⟧` and no `⟦criterion k⟧` tag (`add-ledger-step.sh` refuses, exit 2, a text that holds one, and gives the new step the stuck step's tag itself), names every case `prep` printed, and says they are updated to hold both before and after the stuck step's change, with no production code edited. Commit the ledger in a `plan:` commit, and write `VERI_ISSUE=<n> VERI_ACTOR=conductor VERI_STEP="<stuck step>" $S/event.sh reroute kind=prep case=<cases>` naming the cases. The inserted step runs as any `⟦diff-checked⟧` step does, so the blind `diff` verifier judges the edit (a reported case that is a real regression is not waved through); once it is ticked, the stuck step starts again from Red.

`add-ledger-step.sh` exit 1 **bails** with cause `step-add-declined`, naming the cases; **`add-ledger-step.sh` exit 2**, its stderr kept in `.tdd/add-ledger-step.err`: with `$S/adjudicate.sh left <n>` exit 0, first launch `adjudicate-step-add-refused` through `supervise.sh`, before any `bail` event (`Read` `<base directory>/ADJUDICATE.md`); then, whatever the answer (`retry` included), **bail** with cause `step-add-refused`, calling `add-ledger-step.sh` no more (see `<base directory>/BAIL.md`). When the insertion succeeds, write no bail event.

For attempt `k = 1 … REVISE_BUDGET`:

1. **Same reason?** First, before anything about attempt `k` is posted or logged, save the reason
   attempt `k` answers under the attempt's own number, since the re-verify below (and, before it, the
   red prediction check and the green frozen-tests check) overwrites `.tdd/verify-<phase>.reason`:
   ```
   cp .tdd/verify-<phase>.reason .tdd/verify-<phase>-<k>.reason
   ```
   On attempt 1 there is no previous attempt, so the comparison is skipped. For each attempt after
   the first, run
   `$S/same-reject.sh .tdd/verify-<phase>-<k-1>.reason .tdd/verify-<phase>.reason; echo $?`: on exit 0
   (attempt `k-1` was rejected for the same reason it was revising) go to the `develop-exhausted` leaf
   without posting attempt `k`'s comment, writing its `revise` mark or launching it; on exit 1 or
   exit 2 continue the revise loop as today.
2. **Mirror.** First build the revise prompt with step 3's `build-develop-prompt.sh revise <phase>`
   line. On its **exit 2** post no comment, write no `revise` mark, launch no leaf and **bail** as a
   system failure. Only on exit 0 post a `### ♻️ Revise <phase> — attempt <k>/<REVISE_BUDGET>` comment
   carrying the verifier's **rejection reason verbatim**, and mark the same attempt in the log:
   ```
   VERI_ISSUE=<n> VERI_ACTOR=conductor VERI_STEP="$(cat .tdd/issue-<n>.md | $S/ledger-steps.sh current-or-last-done)" VERI_PHASE=<phase> VERI_ATTEMPT=<k> $S/event.sh revise budget=<REVISE_BUDGET>
   ```
3. **Fresh developer leaf.** The revise prompt, built first in the Mirror step from the `revise` template, names the
   phase being redone and the **reason file** the verifier's stdout went to, then launch
   **through the supervisor** (exit **2 → bail**, system failure, after the stop check in
   *Launching a leaf*). When `<phase>` is red, first run `$S/restore-production.sh <test-path>` (the
   step's test path from the Red report), so the relaunched red leaf inherits a tree with no
   production change beyond `HEAD` — a rejected green's uncommitted production edit is gone — while
   the red's own new or changed test is kept; its exit 2 is a bail, a system failure (`no-verdict`):
   ```
   VERI_ISSUE=<n> $S/build-develop-prompt.sh revise <phase> .tdd/issue-<n>-spec.md "$(cat .tdd/issue-<n>.md | $S/ledger-steps.sh current-or-last-done)" '<test-cmd>' .tdd/verify-<phase>.reason '<fast-cmd>' > .tdd/revise-<phase>-<k>.prompt
   rm -f .tdd/revise-<phase>-<k>.exit .tdd/revise-<phase>-<k>.pid .tdd/red-prediction.md .tdd/red-run-output.txt
   VERI_TEST_CMD='<test-cmd>' VERI_ISSUE=<n> VERI_STEP="$(cat .tdd/issue-<n>.md | $S/ledger-steps.sh current-or-last-done)" $S/detach-leaf.sh $S/supervise.sh revise-<phase>-<k> $S/run-leaf.sh .tdd/revise-<phase>-<k>.prompt --permission-mode bypassPermissions > .tdd/revise-<phase>-<k>.out 2> .tdd/revise-<phase>-<k>.err
   $S/wait-leaf.sh revise-<phase>-<k>   # foreground; on exit 3 call it again
   $S/step-cost.sh "$($S/ledger-steps.sh open < .tdd/issue-<n>.md)"   # the step's cost check — red or green only — see *The step's cost check*
   ```
   The `step-cost.sh` line runs only when `<phase>` is red or green: a refactor-phase revise
   never runs it, because the refactor phase comes after the step's green commit and *The
   step's cost check* runs no check past that commit.
   The reason travels as a **file**, not as prose you paste in — that is why the verify step
   redirected it. The template tells the leaf it is fresh, that the reason is the whole of
   what it has to work from, that the work is on disk, and that it must answer *that
   objection only*. Its report ends with `OUTCOME: REWRITTEN | IMPOSSIBLE` and
   `AGAINST_UNMODIFIED: FAILS | PASSES | HOLDS | N/A` — `HOLDS`, with its `COVERING_TESTS:`
   line, for a redone red that deleted its added test because an existing case already makes
   the check; `N/A` whenever the leaf touched no test. `IMPOSSIBLE` is a legitimate answer,
   not a crash: the leaf says no revision can meet the objection. Spend no further attempt and
   launch no re-verify. A red, green, diff or interface-phase (expand, beside, cover-new, dual-stub, migrate,
   contract-a, contract-b) revise's `IMPOSSIBLE` goes to *Re-planning an
   impossible step* below; a refactor revise's **bails** at once with cause `revise-impossible`, carrying the
   leaf's stated reason. An `IMPOSSIBLE` answer is never sent to `wrong-test-route.sh`.
4. **Check the prediction first (red only).** When `<phase>` is red and the revise leaf's report
   says `AGAINST_UNMODIFIED: FAILS`, the leaf rewrote the failing test and reported its own
   `PREDICTED_FAILURE:` and `PREDICTION:` lines, so run the same gate the Red section runs before
   anything reaches a verifier. A revise of red whose report says `AGAINST_UNMODIFIED: PASSES` is
   still a pin: it runs no `red-divergence.sh`, spends no attempt for a missing prediction file, and
   goes straight to the verify-pin re-verify below.
   ```
   $S/red-divergence.sh .tdd/red-prediction.md .tdd/red-run-output.txt < .tdd/revise-red-<k>.out > .tdd/verify-red.reason; echo $?
   ```
   - **Exit 1 — prediction not written before the run:** the prediction file is missing or newer than the run's output. Narrate "prediction not written before the run", not a divergence, write that line to `.tdd/verify-red.reason`, and spend attempt `k` without re-verifying, exactly as a `REJECT` does.
   - **Exit 3 — matched:** nothing was surprising; carry on to the re-verify below.
   - **Exit 0 or 2 — diverged, or a prediction nobody can read:** the rewritten test failed
     for a reason other than the one it was written to catch (exit 0), or its report carries
     no readable `PREDICTION:` line at all (exit 2), which is handled the same way. The test
     is the suspect, and verify-red is blind by construction, so spend attempt `k` **without
     re-verifying**: skip the re-verification entirely, keep the reason the script wrote to
     `.tdd/verify-red.reason` (on exit 2 write your own one-line reason there instead). When
     the leaf reports `PREDICTION: DIVERGED`, that reason carries the leaf's `FAIL_OUTPUT:` and
     `PREDICTION_NOTE:` values, so attempt `k+1` and the bail comment carry the observed failure. Mark
     it with `$S/event.sh prediction-diverged`, preserve the attempt beside that mark with
     `$S/preserve-attempt.sh <n> "$($S/ledger-steps.sh open < .tdd/issue-<n>.md)" revise-red <k> prediction-diverged` (best-effort:
     note it if it fails and carry on), and treat the attempt exactly as a `REJECT`
     does — if attempts remain, loop to attempt `k+1` with that reason; otherwise fall
     through to the budget-exhausted bail below.
   Every other phase's revise template writes no `PREDICTION:` line, so this sub-step is the
   red phase's alone.

   When `<phase>` is green, run `$S/tests-frozen.sh check --step "$($S/ledger-steps.sh open < .tdd/issue-<n>.md)"` here, before the re-verify.
   Then run `$S/tests-frozen.sh check-earlier` with the step's `--except` cases, as Green's own sub-step does; its exit 1 is handled as a tests-frozen exit 1 above.
   On tests-frozen exit 1 write a reason naming the changed file and saying it was reverted to its frozen
   content to `.tdd/verify-green.reason`, then run
   `$S/tests-frozen.sh restore --step "$($S/ledger-steps.sh open < .tdd/issue-<n>.md)"`, which returns every file the check named to its
   frozen content, so attempt `k+1` and `develop-exhausted` start from the frozen tests: a revise leaf cannot check
   out Red's uncommitted content, and a change left in the tree would refuse every later attempt (#4898). Spend attempt `k`
   as a REJECT that spends REVISE_BUDGET, and launch no verifier for that attempt; a restore exit 2 is a **bail** as a
   system failure. On tests-frozen exit 0 the verifier is launched as before.
   On tests-frozen exit 2 the check could not answer, so **bail** as a system failure, never a REJECT, and launch no verifier.

5. **Re-verify (blind, same phase).** For a phase listed in `.tdd/issue-<n>-skip-verify`, no
   re-verify launches: record `VERI_ISSUE=<n> VERI_ACTOR=conductor VERI_STEP="$(cat .tdd/issue-<n>.md | $S/ledger-steps.sh current-or-last-done)" $S/event.sh verify-pin-skipped reason=switched-off` for `pin` (for `diff` the same command with `verify-diff-skipped`, for `green` with `verify-green-skipped`, for `red` with `verify-red-skipped`, for `refactor` with `verify-refactor-skipped`: each phase records its own event), write `skipped` to
   `.tdd/verdict-<phase>.exit`, and `$S/comment.sh <n> verify-revised <phase>` posts
   `### 🔎 verify-<phase> (revised) — SKIPPED (switched off)`, never `PASS`; then continue as on the PASS
   below, posting no second comment. A revised red whose report says `AGAINST_UNMODIFIED: PASSES`
   re-verifies as `pin`, and a `pin` step whose text names a go-red control still launches it (`PIN.md`).
   When `<phase>` is `rebase`, before `verify-rebase` is launched again, first commit the work the
   `revise-rebase` leaf left in tracked files, then run DRAFT-PR.md's regrade block, so the re-verify judges a
   clean tip that owes no grade; that hand-off is stated in DRAFT-PR.md (`Read` `<base directory>/DRAFT-PR.md`,
   the rebase sub-step). For a phase not switched off:
   ```
   rm -f .tdd/verdict-<phase>.exit .tdd/verdict-<phase>.pid
   VERI_TEST_CMD='<test-cmd>' VERI_ISSUE=<n> VERI_STEP="$(cat .tdd/issue-<n>.md | $S/ledger-steps.sh current-or-last-done)" $S/detach-leaf.sh $S/supervise.sh verdict-<phase> $S/run-verdict.sh --branch-base <base> --step "$(cat .tdd/issue-<n>.md | $S/ledger-steps.sh current-or-last-done)" --fast-cmd '<fast-cmd>' <phase> .tdd/issue-<n>-spec.md <test-path> [target] > .tdd/verify-<phase>.reason 2> .tdd/verify-<phase>.err
   $S/wait-leaf.sh verdict-<phase>      # foreground; on exit 3 call it again
   ```
   — overwriting the reason file, so attempt `k+1` carries the newest objection. The
   `--fast-cmd` rides along whatever the phase: green, refactor, transform, diff, break and the
   interface phases (expand, cover-new, migrate, contract-a, contract-b, beside, dual-stub) refuse to
   build without it (exit 2) and their prompts have the verifier run it, red's prompt has the verifier
   run it once and REJECT a red that fails it for any reason other than the target test's expected
   failure, and the pin, plan and rebase prompts name no fast command, so it changes nothing there.
   For `refactor` alone, add `--step-green "$step_green"` before `<phase>`: `$step_green` is the step's own green
   tick, the one the *Refactor loop* computed for its bounds (`REFACTOR-LOOP.md` under `<base directory>`, sub-step 2; on a resume as
   `RESUME.md` sub-step 2 reads it off the ledger), and a refactor re-verify without it exits 2, as
   does any other phase given it (#4544). Both `rm
   -f`s matter in this loop: every attempt re-verifies the **same** phase, so the previous
   attempt's completion files would otherwise be read as this one's answer.
   - **PASS (exit 0):** the step is recovered. Post `### 🔎 verify-<phase> (revised) — PASS`
     with the reason by running `$S/comment.sh <n> verify-revised <phase>`, and resume the cycle from where that phase's PASS would continue:
     on a cycle step, through that stage's `seam-settle.sh`, then `$S/run-step.sh <n> --from` `green-half` (red),
     `refactor-half` (green) or `step-close` (refactor), never a bare re-call.
     When `<phase>` is red, first run `$S/tests-frozen.sh record --step "$($S/ledger-steps.sh open < .tdd/issue-<n>.md)" --red-case '<red-test-id>' <test-path>` — a revised red's PASS records the step's test files to the step's own record, as the Red section's does; tests-frozen exit 1 (the step's own Red case is gone: it names the deleted case on stdout and writes no record) is a verify-red REJECT that spends `REVISE_BUDGET`, its stdout written to `.tdd/verify-red.reason`; tests-frozen exit 2 is a bail.
     Then run `$S/red-setup.sh record <n> < .tdd/revise-red-<k>.out` once, on the revise leaf's report, whose case is now the step's: exit 0, 2 or 3 alike goes on, the Red not redone.
   - **REJECT (exit 1):** if attempts remain, loop; otherwise fall through to the bail below.
     A REJECT from a verify-pin re-verify (a revised red whose report said `AGAINST_UNMODIFIED: PASSES`
     or `HOLDS`) is no different: no step is retired on it, and the loop continues at attempt `k+1`, the
     budget's exhaustion bailing as a **process** failure. On `PASSES` that re-verify names the step's
     `TARGET_TEST` from `.tdd/develop-red.out`, the case the revise leaf rewrote, and the revise report's
     `TEST_PATH:` and `TARGET_TEST:` lines only when that file names none (a `HOLDS` step's Red wrote no
     test), a missing line there a bail; on `HOLDS` it names the revise report's `COVERING_TESTS:` ids, split
     on ` | ` and each passed as one quoted shell word, and runs only after
     `$S/holds-step.sh <n> <step-start-sha> '<id>'…` over them, passed the same way, `<step-start-sha>` the step's start, the `HEAD`
     its Red leaf launched on as `.tdd/issue-<n>-step-start` records it, never the `HEAD` this revise leaf launched on,
     so a test an earlier attempt committed is a diff the gate refuses: the same empty-diff gate as a first-try `HOLDS`,
     its exit 1 a REJECT spending the attempt and any other exit, or no start recorded for the step, a bail.
   - **Malformed / killed-stuck (exit 2):** **bail** — a verifier killed-stuck after its stuck-retry budget (`.tdd/verify-<phase>.err` carrying `supervise[verify-<phase>]: killed-stuck`, or `supervise[verdict-<phase>]: killed-stuck` when its outer supervisor fired first, its verdict event `cause=verify-timeout` either way), or one that finished with no verdict after its mutation probe outlived its cap (`outlived VERI_MUTATION_PROBE_TIMEOUT` on its stdout; `verify.sh` does not relaunch it and writes `cause=verify-timeout`)
     with cause `verify-timeout`, a **process** failure; any other exit 2 as a system failure (`no-verdict`).

**The `diff` phase.** A REJECT on a `⟦diff-checked⟧` step runs the same loop with `<phase>`
set to `diff`, with two differences: no `step-cost.sh` line and no prediction check, since the
step has no failing test, and a re-verify that is the blind `diff` verifier rather than one
with a test path. The revise leaf is built as:
```
VERI_ISSUE=<n> $S/build-develop-prompt.sh revise diff .tdd/issue-<n>-spec.md "$(cat .tdd/issue-<n>.md | $S/ledger-steps.sh current-or-last-done)" '<test-cmd>' .tdd/verify-diff.reason '<fast-cmd>' > .tdd/revise-diff-<k>.prompt
```
and launched as `revise-diff-<k>` like any revise leaf. The re-verify is `run-verdict.sh
--step "<STEP>" --fast-cmd '<fast-cmd>' --branch-base <base> diff <spec-file> <step-base-sha>`, launched as `verdict-diff`
with its stdout overwriting `.tdd/verify-diff.reason`, and each base is the same base sha
the original verify-diff verdict ran against — `<base>` the run's recorded branch base, and the step base sha
recorded before the step's develop-diff leaf ran, not one recorded before the revise leaf — so
the revised work is judged against the diff the rejection was about. The `diff` revise leaf
commits its change, and the conductor keeps that commit as made — no `git reset --soft`, squash
or re-commit — before the re-verify judges `<step-base-sha>..HEAD`. A
recovered PASS on the `⟦diff-checked⟧` step is ticked exactly as the `⟦diff-checked⟧` PASS
bullet in DIFF-CHECKED.md describes.

A `diff` REJECT whose reason names a pytest, Go or JS case as renamed and changed (#2594) launches no revise
leaf and spends no `REVISE_BUDGET` attempt. The conductor replaces the step with two steps through
`add-ledger-step.sh instead-of` — first amend the case under its old name, then rename it with the
body unchanged — and commits the plan; `add-ledger-step.sh` exit 1 bails with cause `step-add-declined`.

If all `REVISE_BUDGET` attempts are still `REJECT`, the step is **not** bailed on the spot. A
criterion no blind verifier could be satisfied about in that many attempts is usually a
criterion carrying more than one behaviour — the very condition `SPLIT:` exists for — so send
one last leaf and ask it which of the two is true of this step, rather than deciding that
yourself. The reason file the last re-verify overwrote is the whole of what it is told.
A step that has already had its fix attempt (*its exit 0 — a fix* below), in red, green or refactor,
is the one exception: its exhaustion, in any of the three phases, is its second, so it launches no second
`develop-exhausted` leaf and bails `revise-exhausted` at once as a **process** failure,
recording the last rejection reason. Otherwise launch the leaf:

```
$S/build-develop-prompt.sh exhausted .tdd/issue-<n>-spec.md "$(cat .tdd/issue-<n>.md | $S/ledger-steps.sh current-or-last-done)" '<test-cmd>' .tdd/verify-<phase>.reason > .tdd/develop-exhausted.prompt
rm -f .tdd/develop-exhausted.exit .tdd/develop-exhausted.pid
VERI_TEST_CMD='<test-cmd>' VERI_ISSUE=<n> VERI_STEP="$(cat .tdd/issue-<n>.md | $S/ledger-steps.sh current-or-last-done)" $S/detach-leaf.sh $S/supervise.sh develop-exhausted $S/run-leaf.sh .tdd/develop-exhausted.prompt --permission-mode bypassPermissions > .tdd/develop-exhausted.out 2> .tdd/develop-exhausted.err
$S/wait-leaf.sh develop-exhausted   # foreground; on exit 3 call it again
```

That leaf answers in prose around its report lines, so **read its answer with the script, not
by eye** — which outcome it holds is an exit code, never a judgement made per run:

```
$S/exhausted-outcome.sh < .tdd/develop-exhausted.out > .tdd/exhausted-answer.txt; echo $?
```
**exit 0** is the split, **exit 1** the step needs the user and is parked, **exit 3** neither
answer. Each is a branch of its own:

- **exit 0 — split.** `.tdd/exhausted-answer.txt` holds the criteria the leaf named, one per
  line, and they **replace** the step nothing could satisfy rather than queue ahead of it —
  the criterion itself was what was wrong. Replace the step by the replacement split
  `OVER-BUDGET.md` states on its exit 0 (`Read` `<base directory>/OVER-BUDGET.md`), tree restored first because the step's rejected
  work is uncommitted and would otherwise become the first replacement step's inherited
  start. Two values differ from that split: the criteria come from
  `.tdd/exhausted-answer.txt`, and `step-split` carries `at=exhausted`.
  The `at=exhausted` is what tells this split apart from a Green leaf's volunteered
  one: both grow the plan through `add-ledger-step.sh` and both write `step-added` and
  `step-split`, so without it a log reader cannot say whether the plan grew because a leaf
  asked or because the budget ran out — and those are different facts about the run.
  Then loop back to `next-unchecked.sh`, which now hands over the first of them. The ledger is
  committed before the run goes on because the committed ledger is what a resumed run reads:
  uncommitted, the replacement steps are lost and the step that could not be satisfied is
  handed out again. **`add-ledger-step.sh` exit 1 → bail with cause `step-add-declined`**, exactly
  as a Green leaf's declined split does: nothing is inserted and the plan is unchanged (see `<base directory>/BAIL.md`).
  **`add-ledger-step.sh` exit 2**, its stderr kept in `.tdd/add-ledger-step.err` as that split's call writes it: with
  `$S/adjudicate.sh left <n>` exit 0, first launch `adjudicate-step-add-refused` through `supervise.sh`, before any `bail`
  event (`Read` `<base directory>/ADJUDICATE.md`); then, whatever the answer (`retry` included), **bail** with cause
  `step-add-refused`, calling `add-ledger-step.sh` no more — see `<base directory>/BAIL.md`.
- **exit 1 — the step needs the user.** `.tdd/exhausted-answer.txt` holds the leaf's answer:
  the criterion is wrong, contradicts another, or needs a decision this run has no authority
  to make. **Park the step** — stop the run there, carrying that answer and the verifier's
  last rejection reason (`.tdd/verify-<phase>.reason`), and leave the plan as it is so the
  user's decision picks the run back up. Park the issue with `park-issue.sh`, never a comment
  posted with `gh` directly, its cause naming the phase and carrying `.tdd/exhausted-answer.txt`
  verbatim and that rejection reason:
  ```
  $S/park-issue.sh <n> "<phase> needs the user: $(cat .tdd/exhausted-answer.txt) — last rejection: $(cat .tdd/verify-<phase>.reason)" '<unblock: the decision the user must make>'
  ```
  so the issue carries the `parked` label and what the user has to decide about is on the thread
  they already read rather than in a leaf log inside a worktree. This is a deliberate escalation, not a failure to split, so it carries a mark of
  its own rather than the split's or the bail's — it is the one outcome that stops the run
  without bailing it, and a log holding neither reads as a run that stopped saying nothing:
  ```
  step="$(cat .tdd/issue-<n>.md | $S/ledger-steps.sh current-or-last-done)"; VERI_ISSUE=<n> VERI_ACTOR=conductor VERI_STEP="$step" $S/event.sh step-escalated anchor="$step"
  ```
- **exit 3 — neither answer.** The leaf volunteered no split and asked for no decision, so
  read the same output once more for a test-only step ahead:
  ```
  $S/exhausted-outcome.sh --step-ahead '<target-test-id>' < .tdd/develop-exhausted.out > .tdd/exhausted-answer.txt 2> .tdd/exhausted-step-ahead.err; echo $?
  ```
  - **its exit 0 — a step ahead.** `.tdd/exhausted-answer.txt` holds one `prep <file>::<case> …`
    line, its ids bare: a Jest/Vitest id may hold spaces, so paste the text after `prep ` whole into
    the step's `'<text>'`, never split on spaces (it holds no quote). Act on it as *The `prep` answer* paragraph above says — discard the stuck step's
    uncommitted work, insert one `⟦diff-checked⟧ ⟦added⟧` step before the stuck step, commit
    the ledger, and on `add-ledger-step.sh` exit 1 bail `step-add-declined`, on exit 2 judge, then bail, `step-add-refused` —
    writing the `reroute` event with `at=exhausted`:
    ```
    VERI_ISSUE=<n> VERI_ACTOR=conductor VERI_STEP="<stuck step>" $S/event.sh reroute kind=prep case=<cases> at=exhausted
    ```
    Once the inserted step is ticked, the stuck step starts again from Red and its revise loop
    starts again at attempt 1: the spent budget is not carried.
  - **its exit 3 — no step ahead either.** Read the same output once more, for a fix the leaf
    stated — a concrete change the step's own phase may make that would satisfy the rejection:
    ```
    $S/exhausted-outcome.sh --fix < .tdd/develop-exhausted.out > .tdd/exhausted-answer.txt 2> .tdd/exhausted-fix.err; echo $?
    ```
    - **its exit 0 — a fix.** When `<phase>` is red, green or refactor and this step has not had its fix
      attempt yet, append each line of `.tdd/exhausted-answer.txt` to `.tdd/verify-<phase>.reason`
      (`.tdd/verify-red.reason`, `.tdd/verify-green.reason` or `.tdd/verify-refactor.reason`) as
      `FIX (stated by the develop-exhausted leaf): <statement>`, then run exactly one more
      `revise-<phase>` attempt (`revise-red`, `revise-green` or `revise-refactor`), `k = REVISE_BUDGET + 1`: save its
      reason as step 1 says but skip the comparison, and go on from step 2 (Mirror) through
      step 5 (Re-verify), so its prompt carries the fix. After a `revise-refactor` fix attempt, before
      verify-refactor is launched again, commit the changes the leaf left outside `.tdd/`, new files
      included, as one `refactor:` commit naming the step:
      ```
      git add -A && git reset -q -- .tdd
      git diff --cached --quiet || git commit -m "refactor: <step> (#<n>)"
      ```
      The fix attempt is the step's only one
      past the budget, once per step across red, green and refactor together, never one per
      phase: its `PASS` continues the step as any revise's does, and its `REJECT`, in whichever of
      the three phases, is the step's second exhaustion, which launches no
      second `develop-exhausted` leaf and bails `revise-exhausted` as the exit 3 below does,
      recording that attempt's rejection reason. A step that spent its fix attempt in one of the
      three phases has spent it for the other two: a later exhaustion of that step in any of the
      three launches no second `develop-exhausted` leaf either and bails
      `revise-exhausted` the same way, recording that phase's last rejection reason. For any
      other `<phase>`, bail as the exit 3 below does, with the statement beside the last
      rejection reason in the bail comment.
    - **its exit 3 — no fix either.** There is nothing new to act on: **bail the step**
      with cause `revise-exhausted` as a **process** failure (the methodology could not satisfy
      the blind verifier within budget), recording the **last rejection reason** — exactly the
      stop this section took before the leaf above existed.
    - **its exit 2 — a fix beside another answer.** Bail `revise-exhausted` the same way, with
      the line `.tdd/exhausted-fix.err` holds in the bail comment beside the last rejection
      reason.
  - **its exit 2 — a step ahead naming nothing real.** Bail `revise-exhausted` the same way,
    with the line `.tdd/exhausted-step-ahead.err` holds in the bail comment beside the last
    rejection reason.

A **supervisor exit 2** on that leaf is a bail like any other developer leaf's
(`killed-stuck`, a system failure): nothing answered, so no outcome was reported.

`REVISE_BUDGET` (verdict axis) is **independent** of the supervisor's `VERI_STUCK_RETRIES`
(liveness axis) and of `VERI_REFACTOR_BUDGET` (cost axis): the first governs a leaf that
finished with a bad verdict, the second a leaf that never produced one, the third how many
transforms one step's tidying is worth. A `REJECT` is veri working as designed — the blind verifier
refusing to rubber-stamp — so the bounded revise is a *correction*, never an excuse to keep
hammering past the budget; the one attempt past it is the single `revise-red`,
`revise-green` or `revise-refactor` a fix the exhausted leaf stated earns, once per step across the three phases.


## Revising a plan on a verify-plan REJECT

A verify-plan REJECT runs no `revise.sh` and launches no revise leaf: the conductor itself rewrites
the ledger from the reason alone, up to `REVISE_BUDGET` times. For each attempt:

1. Save the ledger as the last commit holds it: `git show HEAD:.tdd/issue-<n>.md > <temp file>`.
2. Rewrite `.tdd/issue-<n>.md` from the verifier's reason alone.
3. Run `$S/ledger-growth.sh record-rewrite <temp file> .tdd/issue-<n>.md`, so the steps the rewrite adds
   are recorded by the rewrite route itself.
4. Commit the rewrite:
   ```
   git add .tdd/issue-<n>.md .tdd/issue-<n>-added.md && git commit -m "plan: rewrite #<n> after verify-plan REJECT (#<n>)"
   ```
5. Post the revised plan to the thread, and re-verify with PLAN.md step 2c's verify-plan launch (`Read` `<base directory>/PLAN.md`, step 2c).

If the last re-verification is still REJECT, **bail** as a **process** failure (see `<base directory>/BAIL.md`).


## Re-planning an impossible step

A red, green, diff or interface-phase (expand, beside, cover-new, dual-stub, migrate, contract-a, contract-b) revise's `OUTCOME: IMPOSSIBLE` first runs `$S/replan.sh left <n>`:

- **exit 0** — a re-plan is left: re-plan the step as below.
- **exit 3** — no re-plan left: **bail** at once with cause `revise-impossible`, carrying the leaf's stated reason, as before.
- **exit 2** — **bail** as a system failure (see `<base directory>/BAIL.md`).

Two re-plan budgets, each a budget axis of its own, independent of `REVISE_BUDGET`, of each other and of
every other budget: `VERI_REPLAN_STEP_BUDGET` (re-plans per step, default 2) and `VERI_REPLAN_BUDGET`
(re-plans per run, default 4). A re-plan spends no revise attempt, and a revise attempt spends no re-plan.
`replan.sh left <n>` counts the step's re-plans as the issue's `replanned` events written after its last
`step-done` event, and the run's as every `replanned` event of the issue, a resumed run's included; a
re-plan is left only while both counts are under their budgets.

**Do not re-plan** when the revise leaf's reason says the step cannot be met as the issue's acceptance
criteria are written, or when the re-plan's steps would have to drop, narrow or reword an acceptance
criterion: bail at once with cause `revise-impossible`, for the human.

A re-plan changes only the stuck step and the unchecked steps after it, in one of three forms; a ticked
step is never changed:

1. **Retire** the stuck step, rewriting it as an already-holding step whose text names the existing cases that cover its criterion; only a red step is retired.
2. **Reword** the stuck step.
3. **Insert** one step before the stuck step.

The re-plan:

1. Discards the stuck step's work, by its phase, and removes the stuck stage's rejected record,
   `.tdd/issue-<n>-<stage>-rejected-wait`, `<stage>` being `red-half`, `green-half` or `diff-step`:
   - **red:** as the `prep` answer does, `git reset --hard HEAD`, then `git clean -f -- <test-path>`.
   - **green:** first `$S/restore-production.sh <test-path>`, then the same two commands, so Red's uncommitted test goes too and the step starts again from Red.
   - **diff:** write `git rev-parse HEAD` to `.tdd/rebase-lease`, then `git reset --hard <step-base-sha>`, the step base being `git log -1 --format=%H -- .tdd/issue-<n>.md`, which drops every `develop-diff` and `revise-diff-<k>` commit of the step.
   - **interface phase** (expand, beside, cover-new, dual-stub, migrate, contract-a, contract-b): write `git rev-parse HEAD` to `.tdd/rebase-lease`, then `git reset --hard <phased-base>`, `<phased-base>` being what `$S/replan.sh phased-base <n> "<STEP>"` prints; this drops every phase commit and every phase mark of the step, so a step the re-plan keeps starts again from its first listed phase. An exit 2 from `phased-base` bails as a system failure.
2. Saves `git show HEAD:.tdd/issue-<n>.md > <temp file>`, then rewrites `.tdd/issue-<n>.md` from the issue spec and the revise leaf's `OUTCOME:` reason.
3. Launches PLAN.md step 2c's verify-plan on the rewritten ledger, PLAN.md step 2c's spec refresh included (`Read` `<base directory>/PLAN.md`, step 2c).

The revise leaf's reason reaches the re-plan only. verify-plan's inputs stay the issue spec and the
ledger: pass it no file holding the revise leaf's report or reason, and write the rewritten ledger's
step text to state criteria without quoting that reason.

**verify-plan PASS.** Run `$S/ledger-growth.sh record-rewrite <temp file> .tdd/issue-<n>.md`, then commit:
```
git add .tdd/issue-<n>.md .tdd/issue-<n>-added.md && git commit -m "plan: rewrite #<n> after revise-impossible (#<n>)"
```
Write `VERI_ISSUE=<n> VERI_ACTOR=conductor VERI_STEP="<stuck step>" $S/event.sh replanned verdict=pass`,
post the re-planned ledger to the thread, and continue the cycle loop from the ledger's first unchecked
step. None of this spends a `REVISE_BUDGET` attempt. A green, diff or phased step the re-plan kept (one
inserted before it) starts with its full `REVISE_BUDGET`: `revise.sh` counts no `revise` mark written
before the step's `replanned verdict=pass` event. A step the re-plan retired runs as any
already-holding step does: its Red reports `HOLDS` with the cases the step names, `holds-step.sh` runs
them, and verify-pin judges them before `tick-ledger.sh --already-holds` retires the step (`Read` `<base directory>/PIN.md`).

**verify-plan REJECT.** Restore the ledger with `git checkout HEAD -- .tdd/issue-<n>.md`, write the
`replanned` event with `verdict=reject`, then **bail** with cause `revise-impossible`; the bail comment
carries both the revise leaf's reason and verify-plan's. That REJECT never goes through the section
above's rewrite. A verify-plan exit 2 bails as PLAN.md step 2c's exit 2 does (see `<base directory>/BAIL.md`).
