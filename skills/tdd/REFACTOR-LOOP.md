## Refactor loop — one leaf applies the step's transforms, then verify-refactor (blind, once)

The loop, and 6's PASS branch, are taken by hand at `run-step.sh`'s `seam=refactor-half` and `seam=step-close` stops,
from the sub-step it names, else 1 and that branch.
The loop by hand ends `$S/seam-settle.sh <n> refactor-half`, with the keys `$S/script-help.sh seam-settle.sh` lists.

The loop is stage `refactor-loop`, one end per start: entering it, unless `refactor-half.sh` got past its exit-2 refusals or 3 resumes it (it stays open through a triangulation), `VERI_ISSUE=<n> $S/event.sh stage-start stage=refactor-loop; date +%s > .tdd/stage-rl.t`,
and when it ends `VERI_ISSUE=<n> $S/event.sh stage-end stage=refactor-loop status=<exit code> secs=$(($(date +%s)-$(cat .tdd/stage-rl.t)))`:
0 once 6's `chore: refactor verified` push exits 0 unless `step-close.sh` pushed it (it ends the stage), or its reconcile succeeds, before its stop check; 3 at a stop before
that push; else the ending call's code (a bail's too).

1. **One refactor leaf for the step.** Ask the budget first, with a count of **0**: that call decides whether the leaf runs at all (`VERI_REFACTOR_BUDGET=0` switches refactoring off). Then build the prompt from the `refactor` template, which carries the budget to the leaf as the number of transforms it may apply, and launch **through the supervisor** (exit **2** → **bail**, after the stop check in *Launching a leaf*; see `<base directory>/BAIL.md`):
   ```
   $S/refactor-budget.sh 0   # exit 0 ⇒ launch the leaf below; exit 3 ⇒ the budget is 0, go to 5
   touched="$($S/refactor-touched.sh "$step_green")"
   $S/near-duplicates.sh "$step_green" > .tdd/develop-refactor.pairs
   $S/build-develop-prompt.sh refactor .tdd/issue-<n>-spec.md "$($S/next-pending-refactor.sh < .tdd/issue-<n>.md)" '<test-cmd>' "$touched" .tdd/develop-refactor.pairs > .tdd/develop-refactor.prompt
   rm -f .tdd/develop-refactor.exit .tdd/develop-refactor.pid
   VERI_TEST_CMD='<test-cmd>' VERI_ISSUE=<n> VERI_STEP="$(cat .tdd/issue-<n>.md | $S/next-pending-refactor.sh)" $S/detach-leaf.sh $S/supervise.sh develop-refactor $S/run-leaf.sh .tdd/develop-refactor.prompt --permission-mode bypassPermissions > .tdd/develop-refactor.out 2> .tdd/develop-refactor.err
   $S/wait-leaf.sh develop-refactor  # foreground; again on exit 3
   ```
   **One leaf for the whole step**, not one per transform. `<touched-files>` is the **bounds of the tidy-up**: the files this cycle produced, as one comma-separated line. Compute it once with `$S/refactor-touched.sh "$step_green"`, which prints that commit's files (`$step_green`, the step's own green tick, got as `RESUME.md` sub-step 2 says); if an interrupted run left work on disk, add what is still uncommitted (`git diff --name-only HEAD`) yourself. `near-duplicates.sh` exit 3 is no pair: the leaf still launches; exit 2 is a **bail** with cause `near-duplicates-failed`, a system failure (`<base directory>/BAIL.md`). The template owns the rules: the leaf triages what it sees in those files into **structural** and **cosmetic** candidates and applies the structural ones, most valuable first, up to its budget; it runs only the touched files' tests after every transform and **reverts** one that turns them red rather than leave a red suite; it takes **no untested generality** (that comes only from **triangulation**) and **flags overfit** code as needing a triangulating test instead of hand-generalizing it. It also **commits its own transforms**, one commit each: `git commit -m "refactor: <what> (#<n>)"`. The atomic tick-and-commit stays on green (ADR-0007); only the refactor commit moved to the leaf. The report `.tdd/develop-refactor.out` ends with `RESULT:` (one line per transform applied, or `nothing left to tidy`), `CANDIDATES:` (one line per leftover it still sees, each carrying its class, or `none`) and `FLAGS:` (one finding per line, each carrying its class, `overfit`, `uncovered-spec` or `beyond-spec`, or `none`; 3 and 4 route them).
2. **Check what the leaf left.** Verify-refactor judges the **settled tree** and sees neither fault below, so the conductor **checks** it, asking git, not the report:
   ```
   git status --porcelain # any output ⇒ refuse to go on, see below
   git log --format=%s <green-sha>..HEAD # every one must be a refactor:, or refuse to go on
   git rev-list --count <green-sha>..HEAD # the transforms that landed, narrated against the budget
   ```
   `<green-sha>` is this step's atomic green commit, the one carrying the ledger tick, so the range holds exactly what the step's refactor produced.
   - **A dirty tree** is a transform a killed leaf left half-applied, seen by no suite run or verifier. Do **not** take it to verify-refactor: `git reset --hard HEAD` drops it, leaving the last committed transform, which the leaf's own suite run found green; narrate that it was dropped.
   - **A commit in that range whose subject is not `refactor:`** is production code in a behaviour-preserving phase, where no test earned it. Do **not** continue either: `git reset --hard <green-sha>` drops every commit the leaf made for this step, the well-formed ones too (a leaf that committed production code here cannot have its other commits trusted), and the step goes to verify-refactor on its green state, the narration naming what was dropped.
3. **An `overfit` flag is answered inside this step.** A `FLAGS:` line whose class is **overfit** names code passing this step's test without implementing its criterion, and the case that would force the general implementation. **One whose case is a later unchecked step's criterion** (as `refactor-half.sh` matches it) **gets no triangulating red**, narrated in the `### 🛠️ Refactor` comment at 6 as owed by that step, and the loop goes on to 5. For any other, stop the refactor loop there (its stage stays open). **When the loop has landed commits since `<green-sha>`, first run 2's checks and verify-refactor (5) over them**, before the triangulating red, and launch the red only after that PASS. On that PASS run `$S/tests-frozen.sh rerecord-refactored .tdd/issue-<n>.md <green-sha>` for them; the ` ⟂ refactor pending` mark stays and **no ledger tick is committed** (both wait for the final verify-refactor PASS), so the red's `check-earlier` needs no `--except` for those cases. Treat `rerecord-refactored`'s exits 1 and 2 as at the final verify-refactor PASS below: exit 2 is a bail with cause `rerecord-failed`, a system failure (`Read` `<base directory>/BAIL.md`), and launches no triangulating red; exit 1 goes to verify-test-change, and the triangulating red is launched only once its PASS has re-recorded the cases. Its REJECT goes the revise path (`Read` `<base directory>/REVISE.md`), spends `REVISE_BUDGET`, and launches no triangulation until it passes. With no commit landed, no early verify-refactor runs. Then run, for that case, one triangulating **red → verify-red → green → verify-green** inside this same step, exactly as the **Red** and **Green** phases above run them. An overfit flag grows **no ledger step**, makes **no plan amendment** and posts **no second step-done comment**: a step is mirrored done once, at the end of its own cycle; here it is interrupted, not finished. The triangulation's own green commit is this step's `<green-sha>` from here on, the state the tidying now starts from, so 2 still reads exactly what the step's refactor produced. Then **resume this step's refactor loop** at 1 with the **budget it had left**, asking `$S/refactor-budget.sh <count>` with the transforms already landed as `<count>`, so an overfit flag costs the step a triangulation and never a second budget. The step's final verify-refactor then judges only what the resumed loop landed. **A step's triangulation runs at most once:** a flag raised inside a triangulation's own refactor loop about the same code is **narrated** in the `### 🛠️ Refactor` comment at 6 as a follow-up, not triangulated again.
4. **An `uncovered-spec` flag is the one class that grows the plan.** A `FLAGS:` line of class **uncovered-spec** names a behaviour the spec requires that **no ledger step covers**, the **only** flag class a plan amendment is made from: its behaviour goes, verbatim as a criterion, into the `add-ledger-step.sh --criterion <k> … after "<STEP>"` call for the criterion it serves at 6's PASS branch, one call per criterion, beside the verdict's own `uncovered-spec` flags, so the missing step is planned and built like any other. No other class amends the plan: **overfit** is answered inside the step at 3, and the plan never grows for what the spec did not ask.
   - **A `beyond-spec` flag is narrated as a follow-up in the `### 🛠️ Refactor` comment at 6 and in the PR body, and is not planned and not built in this run.** It names an input class or an edge the issue's spec never asked for, which the blind verifier, given the spec, could not judge.
5. **Verify (blind, once) on the settled result — unless nothing landed.** After 2's checks, when `git rev-list --count <green-sha>..HEAD` is 0 and `git status --porcelain` prints nothing (no transform landed, or the budget was 0 and no leaf ran), launch **no** verify-refactor. Record `VERI_ISSUE=<n> VERI_ACTOR=conductor VERI_STEP="$($S/next-pending-refactor.sh < .tdd/issue-<n>.md)" $S/event.sh verify-refactor-skipped reason=nothing-landed`, write `skipped` to `.tdd/verdict-refactor.exit`, post `### 🔎 verify-refactor — SKIPPED (nothing landed)` with `$S/comment.sh <n> verify-refactor --skipped`, and treat the step as on a verify-refactor PASS whose verdict carries no flags: 6's PASS branch runs with the leaf's flags only. **Switched off:** when `refactor` is listed in `.tdd/issue-<n>-skip-verify` and a refactor landed, launch **no** verify-refactor either. Record the same event (same `VERI_STEP`) as `verify-refactor-skipped reason=switched-off`, write `skipped` to `.tdd/verdict-refactor.exit`, then post `### 🔎 verify-refactor — SKIPPED (switched off)` once, by running `$S/comment.sh <n> verify-refactor` (6 posts it no second time), and take 6's PASS branch, the pending-mark clear included. Otherwise:
   ```
   rm -f .tdd/verdict-refactor.exit .tdd/verdict-refactor.pid
   VERI_TEST_CMD='<test-cmd>' VERI_ISSUE=<n> VERI_STEP="$(cat .tdd/issue-<n>.md | $S/ledger-steps.sh current)" $S/detach-leaf.sh $S/supervise.sh verdict-refactor $S/run-verdict.sh --branch-base <base> --step-green "$step_green" --step "$(cat .tdd/issue-<n>.md | $S/ledger-steps.sh current)" --fast-cmd '<fast-cmd>' refactor .tdd/issue-<n>-spec.md <test-path> <green-sha> > .tdd/verify-refactor.reason 2> .tdd/verify-refactor.err
   $S/wait-leaf.sh verdict-refactor  # foreground; again on exit 3
   ```
   — one verdict on the final state: the **fast tier** plus only the touched files' tests still green (neither it nor the leaf runs the `affected` tier or a broader one), no catalogue smell met, no smuggled generality.
6. **Narrate + branch.** Post `### 🛠️ Refactor` by running `$S/comment.sh <n> refactor` (the transforms applied, or "no refactor warranted", plus any triangulation flagged) and `### 🔎 verify-refactor — PASS|REJECT|SKIPPED` by running `$S/comment.sh <n> verify-refactor`.
   `comment.sh` holds back the Refactor text and a PASS or skipped verify-refactor text; they reach the issue as sections of the next comment the run posts, the step's Step done as a rule. A REJECT is posted at once, with the held texts.
   Say **how many transforms landed**, the `git rev-list --count` figure, never the leaf's own account, against the budget, in `refactor-budget.sh`'s own shape (`refactor 2/5`). A count **above** the budget is narrated as an **overrun** (`refactor 7/5 — overrun`), never clamped: the leaf ignored the number it was given. Say too **why the tidying stopped**: the leaf reported **nothing left to tidy**, it spent the **budget** it was given, or `$S/refactor-triage.sh < .tdd/develop-refactor.out` says so — exit **2**, a malformed report, is **narrated** as that rather than bailed on; exit **3**, nothing structural is left, so the tidying **stops** owing nothing; exit **0**, structural candidates remain and a follow-up owes them. Then **list what the step did not do**, taken verbatim from the leaf's `CANDIDATES:` lines and filed in **two separate lists** — the **structural** leftovers, which a follow-up owes, and the **cosmetic** ones, which nobody owes. A **test-only** candidate, and an **out-of-scope** one the rule below leaves to the structural pass, is in neither list: it is recorded through `refactor-owed.sh`, below and at the Draft PR, and is not narrated as a backlog. Each list says **how many candidates** it holds and then **lists** them, one per line.

   An **out-of-scope** candidate is routed by whether its transform changes a file in `<touched-files>`. One that changes **at least one** is done in the step, and the refactor leaf reports it as a `CANDIDATES: in-step | <files> | <transform>` line: a cover leaf (`build-develop-prompt.sh cover`, launched through the supervisor and read through `$S/cover-outcome.sh`, as the structural pass does) first mutates the code the candidate will move; on `COVERED: no` it is recorded with `refactor-owed.sh` as for a test-only one (RF20) and not transformed. Its `<bound>` is `<touched-files>` plus the `<files>` that line names. When covered, its transform is bounded to `<touched-files>` plus the files the candidate names, is checked with `$S/transform-touches-tests.sh <green-sha> <bound> --touched <touched-files> --candidate '<candidate>'` before verify-refactor runs (its exit 1 rejects the transform), and counts against the step's budget. One that changes **no** file in `<touched-files>`, reported as a `CANDIDATES: out-of-bounds | <candidate>` line, is never done in the step: it is recorded with `refactor-owed.sh` as `out-of-bounds`, apart from the candidates left to the structural pass at the Draft PR.

   Mark the same three figures in the log — the observed count, unclamped, the budget, and why it stopped (`nothing-left`, `budget`, `malformed`, `nothing-structural` for triage exit **3** or `structural-owed` for triage exit **0**) — and which pass of the step's refactor this is, `pass`: `1` for the step's first pass, and one more each time the triangulation path at 3 resumes the refactor loop and reaches this sub-step again:
   ```
   VERI_ISSUE=<n> VERI_ACTOR=conductor VERI_STEP="$($S/next-pending-refactor.sh < .tdd/issue-<n>.md)" VERI_PHASE=refactor $S/event.sh refactor transforms=<count> budget=<VERI_REFACTOR_BUDGET> stopped=<reason> pass="$pass"
   ```
   Then **record the leftovers themselves**, not in that mark: the narration is a comment and the
   next step's leaf overwrites `.tdd/develop-refactor.out`, so **`append` makes the structural
   leftovers outlast the step**, copying them, never the cosmetic ones, into the run's owed file
   under this step's name, where the Draft PR renders every step's:
   ```
   $S/refactor-owed.sh append .tdd/issue-<n>-refactor-owed.md "<STEP>" "$touched" < .tdd/develop-refactor.out
   ```
   Each in-step candidate is appended on its own, right after its cover leaf exits and before
   the next is launched, since every cover leaf overwrites the same `.tdd/develop-cover.out`:
   ```
   { printf '%s\n' '<its CANDIDATES: in-step line>'; cat .tdd/develop-cover.out; } | $S/refactor-owed.sh append .tdd/issue-<n>-refactor-owed.md "<STEP>" "$touched"
   ```
   Its stdin is `.tdd/develop-refactor.out` once and, per in-step candidate, its `CANDIDATES: in-step`
   line then its own cover leaf's report; `append` records an in-step candidate exactly when its
   own cover leaf answered `COVERED: no`.
   `$touched` is the step's bounds: when all are test files, a structural candidate is
   recorded test-only — "test file" being `transform-touches-tests.sh`'s rule, which is
   `case_reader.is_test_path`'s, so no transform could land it.
   - **PASS:** after a hand loop's `seam-settle.sh`, run `$S/run-step.sh <n> --from step-close`; only at its `seam=step-close` stop go on here. The step's cycle is complete, tidied and not merely green, so **grow the plan with the behaviours of the leaf's `uncovered-spec` flags (4 above) and of
     the passing verify-refactor verdict's own `uncovered-spec` flags, then clear the refactor-pending mark and commit the grown, cleared
     ledger first**, before anything outside the repository says the step is done. The verifier's are the `FLAGS:` lines before the final `VERDICT:`/`REASON:` pair in
     `.tdd/verify-refactor.log`, edge cases it reports rather than REJECTs for, in the leaf's three classes. Only its `uncovered-spec` lines go
     into the call, by 4's rule; its `overfit` and `beyond-spec` lines are narrated as follow-ups in the `### 🛠️ Refactor` comment and the PR body, since the step's refactor
     loop has already closed and no triangulation reopens it. **Before the clear**, run `$S/graded-changed.sh <green-sha>` over the refactor leaf's commits: its exit 1 prints each
     graded unit they changed, and the run **bails** with cause `graded-edit-outside-skill-edit`, a process failure, naming each unit, with the refactor-pending mark left in place (`Read`
     `<base directory>/BAIL.md`).
     **Only after that PASS, and before the step's ledger commit**, re-record the frozen cases the refactor changed, an earlier step's included, with
     `$S/tests-frozen.sh rerecord-refactored .tdd/issue-<n>.md <green-sha>`: a case is re-recorded only when it kept its title and its assertion lines modulo whitespace, and its
     record matched its body at `<green-sha>`, or at `<green-sha>^` when `<green-sha>` is one of the own commits of a ticked `⟦suite-repair⟧` step;
     one that did not is left as recorded, so `check-earlier` still refuses it. A case a `⟦replaces-case⟧` step of the ledger names, in the suite it names, is neither re-recorded nor refused. Exit 1 or 2 restores every frozen record byte-identical. Its exit 2 is a **bail** with cause `rerecord-failed`, a system failure (`Read` `<base directory>/BAIL.md`). Its exit 1 launches
     verify-test-change over the cases its `skipped:` lines name: with `VERI_ISSUE` and `VERI_STEP` as at 5, and `.tdd/verdict-test-change.exit` and `.pid` removed first, run `$S/detach-leaf.sh $S/supervise.sh verdict-test-change $S/run-verdict.sh --branch-base <base> test-change .tdd/issue-<n>-spec.md '<file>::<case>' …`, its stdout to `.tdd/verify-test-change.reason` and its stderr to `.tdd/verify-test-change.err`, then `$S/wait-leaf.sh verdict-test-change` (again on exit 3).
     On its PASS (exit 0), run `$S/tests-frozen.sh rerecord-approved .tdd/issue-<n>.md --approval "$(cat .tdd/verify-test-change.reason)" '<file>::<case>' …`, the verdict's reason being the approval, then `$S/comment.sh <n> test-change '<file>::<case>' …`, and go on with the block below, whose `rerecord-refactored` runs again.
     Its REJECT (exit 1) goes the revise path as a verify-refactor REJECT does: write its reason, then one `TEST_CHANGE: <file>::<case>` line per case, to `.tdd/verify-refactor.reason`, and `Read` `<base directory>/REVISE.md`.
     Its exit 2 is a **bail** as a verify-refactor exit 2 is (`Read` `<base directory>/BAIL.md`). Neither `clear-refactor-pending.sh` nor the step's ledger commit follows a bail or a REJECT here:
     ```
     $S/tests-frozen.sh rerecord-refactored .tdd/issue-<n>.md <green-sha>
     step="$($S/next-pending-refactor.sh < .tdd/issue-<n>.md)"; VERI_ISSUE=<n> VERI_ACTOR=conductor VERI_STEP="$step" $S/event.sh step-added anchor="$step" added=<count>
     $S/add-ledger-step.sh --criterion <k> .tdd/issue-<n>.md after "$($S/next-pending-refactor.sh < .tdd/issue-<n>.md)" '<leaf or verdict uncovered-spec behaviour>' … 2> .tdd/add-ledger-step.err   # one call per criterion
     $S/clear-refactor-pending.sh .tdd/issue-<n>.md "$($S/next-pending-refactor.sh < .tdd/issue-<n>.md)"
     git add -A && git commit -m "chore: refactor verified for <STEP summary> (#<n>)"
     $S/push-branch.sh
     ```
     `git add -A` carries `.tdd/issue-<n>-refactor-owed.md`, untracked since `append`, into that commit. `<k>` is the number of the issue's numbered acceptance criterion the behaviour serves,
     read from the issue's `## Acceptance criteria`, not inherited from the anchor. The uncovered-spec behaviours, the leaf's and the verifier's, serving one criterion go in
     **one** call, under the script's own one-call rule — one call per criterion when they serve different ones — anchored `after "<STEP>"` so the triangulating step lands next to
     the code it triangulates. Each per-criterion call emits its own step-added event, the
     line above run once per call, anchored on the step and carrying `added=<that call's count>`. **`add-ledger-step.sh` exit 2** here means the call itself was
     malformed — a `<k>` that is not a whole number ≥ 1: with `$S/adjudicate.sh left <n>` exit 0, first launch `adjudicate-step-add-refused` through `supervise.sh` (`Read` `<base directory>/ADJUDICATE.md`); then, on any answer (`retry` too), **bail** with cause `step-add-refused`, calling `add-ledger-step.sh` no more — see `<base directory>/BAIL.md`. A criterion no
     ledger step serves yet is no obstacle: the script tags the new step `⟦criterion k⟧` all the same. Neither reporting one — no `uncovered-spec` flag
     from the leaf and none in the verdict — is no call and no mark at all. **exit 1** declines that one insertion (an unreadable `⟦replaces-case⟧` text or a second one-per-run repair step), so nothing is planned.
     Narrate the declined insertion and carry on to the clear below — the step verified PASS. That grown ledger rides the same commit as the clear.
     The push copies the step's finished state to the remote on the same terms as Green's above: exit **1** launches
     the reconcile leaf (`Read` and run `<base directory>/RECONCILE.md`). Exit **2** is a **bail** (`Read` `<base directory>/BAIL.md`).
     Right after that push, before any stop is asked for, **mirror to the issue**:
     post the `### ✅ Step done` comment by running `$S/comment.sh <n> step-done`, then ask whether the step's criterion is finished
     (`$S/criterion-finished.sh <k> < .tdd/issue-<n>.md 2> .tdd/criterion-finished.err`, k from the step's `⟦criterion k⟧`):
     on exit **0** tick it in the **issue body** (`$S/tick-issue-criterion.sh <n>
     "$(gh api repos/{owner}/{repo}/issues/<n> -q .body | $S/ledger-steps.sh criterion <k>)"`); on exit **3** tick nothing, since a step serving it is
     still open or pending; on exit **2** the criterion could not be read, never exit 3: with `$S/adjudicate.sh left <n>` exit 0 first launch
     `adjudicate-criterion-unreadable` through `supervise.sh` (`Read` `<base directory>/ADJUDICATE.md`); then, on any answer (`retry` too),
     **bail** with cause `criterion-unreadable` (a system failure), calling `criterion-finished.sh` no more (see `<base directory>/BAIL.md`). Mark the same moment in the log —
     `VERI_ISSUE=<n> VERI_ACTOR=conductor VERI_STEP="$($S/ledger-steps.sh last-done < .tdd/issue-<n>.md)" $S/event.sh step-done`.
     **Once the step is mirrored and marked `step-done`, run `$S/stop-requested.sh`**, and handle its exit as Green's stop check after its own push does (exit 0 and exit 2 as it sets them out); on
     exit 3 carry on.
     **Then ask whether the run can still afford to finish**, first knowable at this step boundary. When `next-unchecked.sh` exits 3 there is no next
     step and nothing to ask; otherwise pass it the count of steps it has still to hand
     over — the ledger's unchecked boxes under the same grammar, leaving out the
     `⟦full-suite⟧` and `⟦human-owed⟧` lines it skips, since no cycle closes those and
     counting them would overstate what is left and park a run about to finish:
     ```
     $S/next-unchecked.sh < .tdd/issue-<n>.md > /dev/null && $S/run-affordable.sh "$($S/ledger-steps.sh < .tdd/issue-<n>.md | awk -F'\t' '$2 == "open" && $3 == "step" {c++} END {print c+0}')"
     ```
     On exit **0** — or exit **3**, when no full step has completed yet and so there is no
     median to project with — loop back to the top of **step 3** for the next unchecked
     ledger step.
     On exit **1** the projection is over the ceiling: **park the run** here, while parking
     is cheap (the ledger is committed, so a resume loses nothing spent), by running
     `$S/park-issue.sh <n> '<cause>' '<unblock>'`, never a `gh` comment: the cause carries the
     spent, steps remaining, median and projection figures `run-affordable.sh` printed and the
     ceiling (`VERI_RUN_BUDGET`, `step-budget.sh`'s second line), the unblock the two answers,
     in order: split the issue, or raise `VERI_RUN_BUDGET` and resume (no leaf may decide).
     This park is **not a bail**: nothing failed, and the ledger is at a state a resume
     already handles — so `classify-bail.sh` is not called on it.
     On exit **2** no answer could be obtained — a missing event log, a bad
     `VERI_RUN_BUDGET`, a count that is not a whole number — a system failure, not a
     projection: **bail** (`Read` `<base directory>/BAIL.md`).
   - **REJECT (exit 1):** enter the **revise loop** — when a verifier answers `REJECT`, `Read` `<base directory>/REVISE.md`. On recovered PASS, mirror and loop; on
     budget-exhausted, **bail** (`Read` `<base directory>/BAIL.md`).
   - **Malformed / killed-stuck (exit 2):** **bail** — a verifier killed-stuck after its stuck-retry budget (`.tdd/verify-refactor.err` carrying `supervise[verify-refactor]: killed-stuck`, or `supervise[verdict-refactor]: killed-stuck` when its outer supervisor fired first, its verdict event `cause=verify-timeout` either way), or one that finished with no verdict after its mutation probe outlived its cap (`outlived VERI_MUTATION_PROBE_TIMEOUT` on its stdout; `verify.sh` does not relaunch it and writes `cause=verify-timeout`)
     with cause `verify-timeout`, a **process** failure; any other exit 2 as a system failure (`no-verdict`)
     (`Read` `<base directory>/BAIL.md`).

   Each bail of this sub-step preserves the earlier steps' commits.

Neither the refactor leaf nor verify-refactor runs the full suite: a break in a suite none of
the step's transforms touched surfaces at the one full-suite run in *4. Draft PR*, where a red
result appends a repair step.

