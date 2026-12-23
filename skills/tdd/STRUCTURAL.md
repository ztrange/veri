   Then run the issue's **one structural pass**, once, before the PR is readied: the
   structural candidates the steps recorded rather than applied, each taken up by one
   `structural` transform leaf, bounded to every file the issue touched plus the files the
   candidate names, and counted against the issue's budget, not a step's. The conductor runs the pass whenever
   `refactor-owed.sh list` prints a candidate, and never skips or shortens it for cost: the
   way to spend less is to set a lower `VERI_ISSUE_REFACTOR_BUDGET` before launch. A run does
   a refactor now, or drops it: the pass files no issue per candidate (partly reversing
   ADR-0031's "never files"). What it does not apply is listed in the run's one candidates
   issue, which the Draft PR step files (ADR-0034). Every candidate it does not apply is
   recorded with `refactor-owed.sh not-done` and its reason, and `render` shows it under
   `### Not done` in the PR body:
   ```
   git merge-base HEAD origin/<default>                 # → <issue-base>
   $S/refactor-owed.sh list .tdd/issue-<n>-refactor-owed.md   # one candidate per line; exit 3 ⇒ no pass
   ```
   The pass is stage `structural`. Before its first candidate:
   ```
   VERI_ISSUE=<n> VERI_ACTOR=conductor $S/event.sh stage-start stage=structural; date +%s > .tdd/stage-structural.t
   ```
   It ends once, with the `stage-end` line below: after its `structural-pass` mark with status 0,
   at a stop with 3, or at a bail with the code of the call that ended it.
   A candidate recorded test-only is never listed, so it launches no predicate or
   transform leaf; `render` still shows it under `### Test-only` in the PR body.
   An out-of-scope candidate is listed like any other.
   For each candidate, in the order `refactor-owed.sh list` prints them — most valuable first —
   `<count>` being the transforms the pass has already landed:
   ```
   $S/refactor-budget.sh --issue <count>   # exit 0 ⇒ launch; exit 3 ⇒ the pass is over
   ```
   Then, before the candidate's predicate leaf, record it as taken and commit the owed file. This
   comes before `<base-sha>`, so a `REJECT` reset keeps the row:
   ```
   $S/refactor-owed.sh taken .tdd/issue-<n>-refactor-owed.md '<candidate>'   # exit 0 ⇒ commit; exit 1 ⇒ no-progress
   git add .tdd/issue-<n>-refactor-owed.md
   git commit -m "chore: record the structural pass's taken candidate (#<n>)"
   ```
   Exit 1 means the candidate was already taken in this run: there is nothing to commit for it, so
   launch no predicate, cover or transform leaf, record it `no-progress` (committed as below) and go
   on to the next candidate:
   ```
   $S/refactor-owed.sh not-done .tdd/issue-<n>-refactor-owed.md '<candidate>' no-progress
   ```
   After the taken row is committed:
   ```
   git rev-parse HEAD                      # → <base-sha>
   $S/refactor-touched.sh --issue <issue-base> --candidate '<candidate>'   # → <bound>
   ```
   Then run the same command with `--check`; exit 1 means the candidate names only files the
   issue's commits never touched, so launch no predicate, cover or transform leaf and record it
   `out-of-bounds` (committed as below):
   ```
   $S/refactor-touched.sh --issue <issue-base> --candidate '<candidate>' --check   # exit 1 ⇒ out-of-bounds
   $S/refactor-owed.sh not-done .tdd/issue-<n>-refactor-owed.md '<candidate>' out-of-bounds
   ```
   A candidate the budget stops is recorded, with every candidate after it:
   ```
   $S/refactor-owed.sh not-done .tdd/issue-<n>-refactor-owed.md '<candidate>' budget-spent
   ```
   First, for each candidate, a predicate leaf, prompted by `build-develop-prompt.sh predicate` with the spec, the
   candidate, the test command and `<bound>`, and launched through the supervisor as `develop-predicate`, reports one
   `PREDICATE:` line, which the conductor checks and records:
   ```
   $S/structural-predicate.sh .tdd/issue-<n>-predicate < <leaf-report>   # exit 0 ⇒ recorded; 1 ⇒ already applied; 3 ⇒ skip
   ```
   That record is the test path the transform verifier runs, in place of the prose
   candidate. A candidate with no predicate is skipped — only exit 3, for
   `PREDICATE: NONE`, is recorded with `refactor-owed.sh not-done` and `no-predicate`
   rather than handed to a cover or transform leaf; exit 1, a command already
   true, means the candidate is already applied, and it is recorded as applied below
   without a cover or transform leaf; exit 2 is no answer and **bails** as a **system** failure (`no-verdict`, see `<base directory>/BAIL.md`).
   Only after a predicate exit 0, and before its transform leaf, a `develop-cover` leaf, prompted by `build-develop-prompt.sh cover`
   with the spec, the candidate and the test command, mutates the code the candidate will move, runs the suites,
   expects red and restores. Read its report through `$S/cover-outcome.sh`: exit 2 bails as a
   **system** failure (`no-verdict`) (`Read` `<base directory>/BAIL.md`). Exit 0 — `COVERED: yes` —
   and exit 3 — `COVERED: unreachable` or `type-only` — launch the candidate's transform leaf;
   exit 1, `COVERED: no`, launches no transform: the candidate is recorded `uncovered`, and the
   run neither bails nor files anything:
   ```
   $S/refactor-owed.sh not-done .tdd/issue-<n>-refactor-owed.md '<candidate>' uncovered
   ```
   Each transform leaf's prompt is `build-develop-prompt.sh structural`'s, handed the spec, the candidate as
   `list` printed it, the test command and `<bound>`, written to
   `.tdd/develop-structural.prompt`; the leaf is launched through the supervisor as
   `develop-structural`. After its wait exits 0 and before its commits are checked, run
   `$S/suite-reported.sh develop-structural 2> .tdd/suite-reported.err`: exit 2 means the report carries no `SUITE:` line,
   so launch no transform verifier; if `$S/adjudicate.sh left <n>` exits 0, launch `adjudicate-report-missing` through `supervise.sh` with `.tdd/suite-reported.err` as the stderr file, its prompt built by `$S/build-adjudicate-prompt.sh <n> report-missing 2 .tdd/suite-reported.err suite-reported.sh develop-structural` (`Read` `<base directory>/ADJUDICATE.md`); on that `left` call's exit 3, or on any answer, `retry` included, **bail** as a system failure with cause `report-missing`, with no verifier, no second `suite-reported.sh` call and no relaunch, the bail event written by `BAIL.md`'s step 3 command with that cause, never a line guarded by a shell variable (`Read` `<base directory>/BAIL.md`).
   An out-of-bounds skip — the leaf left the tree as it found it and said so — is exempt and unadjudicated: it
   keeps its main outcome, a transform `REJECT` and the next candidate (a process outcome),
   never a `report-missing` bail. Its commits are checked with
   `$S/transform-touches-tests.sh <base-sha> <bound> --touched "$($S/refactor-touched.sh --issue <issue-base>)" --candidate '<candidate>'` — exit 1 rejects the transform (a test file,
   a range changing no issue-touched file, or a file outside `<bound>`, save a new non-test file that a
   candidate naming the Large Module smell adds in the directory and with the extension of a file it names), exit 2 is no
   answer — then judged by the long
   refactor's blind `transform` verifier against `<base-sha>`, one commit per transform —
   both before the next candidate's leaf is launched. The verifier is launched with `--fast-cmd '<fast-cmd>'`, so it
   runs the fast tier and then the `changed` run. A `REJECT`, or a transform `transform-touches-tests.sh` rejected, resets to `<base-sha>`, records the
   candidate `transform-rejected` with `refactor-owed.sh not-done`, and moves on to the next candidate.
   ```
   rm -f .tdd/verdict-transform.exit .tdd/verdict-transform.pid
   VERI_TEST_CMD='<test-cmd>' VERI_ISSUE=<n> VERI_STEP="$(cat .tdd/issue-<n>.md | $S/ledger-steps.sh current-or-last-done)" $S/detach-leaf.sh $S/supervise.sh verdict-transform $S/run-verdict.sh --branch-base <base> --step "$(cat .tdd/issue-<n>.md | $S/ledger-steps.sh current-or-last-done)" --fast-cmd '<fast-cmd>' transform .tdd/issue-<n>-spec.md .tdd/issue-<n>-predicate <base-sha> > .tdd/verify-transform.reason 2> .tdd/verify-transform.err
   $S/wait-leaf.sh verdict-transform   # foreground; on exit 3 call it again
   ```
   A `PASS` records the candidate as applied, with the commit that applied it, so `render`
   lists it as applied rather than owed; a candidate `structural-predicate.sh` exited 1 for
   launches no transform leaf and is recorded the same way, at the current HEAD; the fourth argument is the applying commit's subject, which `render` prints beside the sha:
   ```
   $S/refactor-owed.sh applied .tdd/issue-<n>-refactor-owed.md '<candidate>' "$(git rev-parse HEAD)" "$(git log -1 --format=%s)"
   git add .tdd/issue-<n>-refactor-owed.md
   git commit -m "chore: record the structural pass's applied candidate (#<n>)"
   ```
   Every `refactor-owed.sh not-done` call above (`budget-spent`, `uncovered`, `no-predicate`,
   `no-progress`, `transform-rejected`, `out-of-bounds`) is followed at once, before the next candidate's leaf is launched, by
   staging and committing the owed file, so a later candidate's `REJECT` reset to its `<base-sha>`
   keeps the row:
   ```
   git add .tdd/issue-<n>-refactor-owed.md
   git commit -m "chore: record the structural pass's not-done candidate (#<n>)"
   ```
   Once the pass ends — the candidates run out, or the budget is spent — mark it once, with
   the transforms it landed, its budget and why it stopped. `stopped=` takes only
   `candidates-done`, `budget-spent` or `nothing-structural`, and `budget-spent` is marked
   only when `refactor-budget.sh --issue` exited 3, i.e. `transforms` equals the budget:
   ```
   VERI_ISSUE=<n> VERI_ACTOR=conductor $S/event.sh structural-pass transforms=<count> budget=<VERI_ISSUE_REFACTOR_BUDGET> stopped=<reason>
   VERI_ISSUE=<n> VERI_ACTOR=conductor $S/event.sh stage-end stage=structural status=<exit code> secs=$(($(date +%s)-$(cat .tdd/stage-structural.t)))
   ```
