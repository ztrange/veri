   **Untested code** ends up replaced, not just pinned, in a run of any kind: a **legacy** run (the
   spec carries the `## Legacy` section `capture-spec.sh` writes for the `legacy` label, an issue
   never also labelled `refactor`) or another whose plan holds a `⟦phases: seam,surround⟧` step.
   Once a region's behaviour is pinned, a new replacement component is created using TDD beside it,
   the callers move to it, the old code is deleted, and the pins are deleted, but for one kept for
   a caller's use that no other case notices.

   **Planning.** Each region gets a replacement group of steps, in this order:
   1. A step that names one **region**, a file and a symbol or line range, and one **seam**, a
      command or callable outside the region that drives it (an entry-point CLI, an exported
      function, an HTTP handler), and lists `⟦phases: seam,surround⟧`. Its phases run in order
      **Seam → Surround → Verify**: confirm that the seam drives the region, surround the region
      with black-box tests (the **pins**) driven through that seam, then verify them.
   2. One or more `⟦replacement⟧` Red/Green steps, one per behaviour of the component.
   3. A `⟦phases: migrate, contract-b⟧` step that moves the callers and deletes the region.
   4. A `⟦retire-pins⟧ ⟦diff-checked⟧` step, which deletes the pins but for one
      kept for a caller's use that no other case notices.

   The plan verifier rejects a step naming no region, no seam, or a seam inside its own region. The
   steps written at plan time are what a resume reads.

   **A large region goes first.** A region that needs more than four `⟦replacement⟧` steps is
   replaced by an issue of its own, ahead of this one: `scope-check.sh` exits 1 with
   `region needs more than four replacement steps: <region>`. Before any cycle, the run files that
   issue with `$S/coverage-blocker.sh <n>` and **bails with cause `uncovered`** (`Read`
   `<base directory>/BAIL.md`). A run whose issue has a `## Region` section or the `legacy` label
   has no such limit.

   **The component is test-first.** Every case of the replacement component is seen failing before
   the code that passes it exists, and no step adds a case for code that is already written. On a
   `⟦replacement⟧` step, a Red reporting `PASSES`, or `HOLDS` naming a case no earlier
   `⟦replacement⟧` step of the run added, is rejected and revised, and never pinned.

   **No copied code.** On every `⟦replacement⟧` step, `$S/copied-code.sh <n>` runs before its Green
   and its Refactor are verified, a revise of either included. Five or more consecutive lines taken
   over from the region are a REJECT (the script's exit 1) on `REVISE_BUDGET`: the lines it prints
   are the reason, and no verifier is launched on them. Its exit 3, no such run of lines, goes on;
   exit 2 is no answer and stops the step. `green-half.sh`, `refactor-half.sh` and `revise.sh` make
   this call themselves.

   **Behaviour stays.** The pins stay unchanged and green from Surround until the `⟦retire-pins⟧`
   step, which deletes them but for those it keeps for a caller. A step that changes behaviour comes
   after its region's whole group. Odd
   behaviour of the old code is kept in the component and listed in the pull request's body.

   **Who runs a `⟦phases: seam,surround⟧` step.** This file runs it, not `PHASED.md`, although the
   step lists `⟦phases: …⟧`. Such a step is never run through a fused call of PRD 027
   (#4026–#4029): each of its leaves is launched by the conductor through `supervise.sh` and waited
   on as *Launching a leaf* sets out.

   **Seam.** For each step whose next phase (`$S/ledger-steps.sh next-phase < .tdd/issue-<n>.md`)
   is `seam`, launch one `develop-seam` leaf through `supervise.sh`, its prompt built by
   `$S/build-develop-prompt.sh seam <spec-file> "<STEP>" '<test-cmd>' > .tdd/develop-seam.prompt`
   and the leaf launched as follows; `<k>` is the position, among the ledger's step lines, of the step whose Seam phase is run.
   ```
   VERI_TEST_CMD='<test-cmd>' VERI_ISSUE=<n> VERI_STEP="$($S/ledger-steps.sh < .tdd/issue-<n>.md | sed -n '<k>p' | cut -f7-)" $S/detach-leaf.sh $S/supervise.sh develop-seam $S/run-leaf.sh .tdd/develop-seam.prompt --permission-mode bypassPermissions > .tdd/develop-seam.out 2> .tdd/develop-seam.err
   ```
   The leaf writes no test and
   edits no file. If `git status --porcelain` prints anything once it exits, refuse to continue —
   stop the run, as after a cover leaf. Read its report through
   `$S/seam-outcome.sh < .tdd/develop-seam.out`:
   - exit 0, `REACHES: yes`: record it with
     `$S/tick-ledger.sh --phase seam .tdd/issue-<n>.md "<STEP>"` and commit the ledger, so a
     resumed run does not confirm the seam twice;
   - exit 1, `REACHES: no`: the first time for this region, do not bail: run **Break** below,
     keeping the reason `seam-outcome.sh` printed. After a `verify-break` PASS, launch
     `develop-seam` again; a second `REACHES: no` **bails with cause `no-seam`**, a process
     failure, its note carrying both leaves' reasons, the first seam leaf's and the second's
     (`Read` `<base directory>/BAIL.md`);
   - exit 2, no readable answer: **bail** as a system failure (`no-verdict`) (`Read`
     `<base directory>/BAIL.md`).

   **Break.** A region whose seam does not reach it gets **at most one** dependency-breaking edit,
   and only one from this catalogue; no other edit is allowed:
   - **`sprout`**: the region's code moved unchanged into a new function or class that the old
     code now calls and a test can call directly;
   - **`extract and override`**: a dependency call extracted into a method a test may override.
   Record `git rev-parse HEAD` as the break's base sha and launch one `develop-break` leaf for the
   region through `supervise.sh`, its prompt built by
   `$S/build-develop-prompt.sh break <spec-file> "<STEP>" '<test-cmd>' > .tdd/develop-break.prompt`
   and the leaf launched as follows; `<k>` is the position, among the ledger's step lines, of the step whose Break phase is run.
   ```
   VERI_TEST_CMD='<test-cmd>' VERI_ISSUE=<n> VERI_STEP="$($S/ledger-steps.sh < .tdd/issue-<n>.md | sed -n '<k>p' | cut -f7-)" $S/detach-leaf.sh $S/supervise.sh develop-break $S/run-leaf.sh .tdd/develop-break.prompt --permission-mode bypassPermissions > .tdd/develop-break.out 2> .tdd/develop-break.err
   ```
   The leaf applies one catalogued
   edit, names it on a `BREAK:` line, commits it and reports the seam it made. After its wait exits
   0, `$S/suite-reported.sh develop-break` runs as `PHASED.md` sets out for a phase leaf. No test
   exists to move, so `$S/transform-touches-tests.sh <base-sha>` exit 1 on the break commit
   rejects it before any verifier is launched, and exit 2 is no answer; the existing suite is the only net, so the fast tier and
   the test files covering the files the break changed must stay green. Then launch one `verify-break` leaf through
   `supervise.sh`, named `verdict-break` as *Launching a leaf* sets out:
   `run-verdict.sh --branch-base <base> --step "<STEP>" --fast-cmd '<fast-cmd>' break .tdd/issue-<n>-spec.md <region-file> <base-sha>`.
   The blind verifier reads `git diff <base-sha>..HEAD`, never the developer's report.
   - PASS: launch `develop-seam` again, as **Seam** says.
   - REJECT, or `transform-touches-tests.sh` exit 1: revise under `REVISE_BUDGET` like any other
     reject, `break` being the phase revised (`Read` `<base directory>/REVISE.md`).
   - `transform-touches-tests.sh` exit 2, or no verdict once `verify.sh` has relaunched the leaf
     `VERI_NO_VERDICT_RETRIES` times: **bail** as a system failure (`no-verdict`) (`Read`
     `<base directory>/BAIL.md`); but a verifier killed-stuck after its stuck-retry budget (`.tdd/verify-break.err` carrying `supervise[verify-break]: killed-stuck`, or `supervise[verdict-break]: killed-stuck` when its outer supervisor fired first, its verdict event `cause=verify-timeout` either way), or one that finished with no verdict after its mutation probe outlived its cap (`outlived VERI_MUTATION_PROBE_TIMEOUT` on its stdout; `verify.sh` does not relaunch it and writes `cause=verify-timeout`)
     bails with cause `verify-timeout`, a **process** failure.

   **Surround.** Once a `⟦phases: seam,surround⟧` step's seam is confirmed, the run goes on to its
   Surround: each group's Surround follows its own seam. For each step whose next phase is
   `surround`, record `git rev-parse HEAD` as its base sha and launch one
   `develop-surround` leaf through `supervise.sh`, its prompt built by
   `$S/build-develop-prompt.sh surround <spec-file> "<STEP>" '<test-cmd>' > .tdd/develop-surround.prompt`
   and the leaf launched as follows; `<k>` is the position, among the ledger's step lines, of the step whose Surround phase is run.
   ```
   VERI_TEST_CMD='<test-cmd>' VERI_ISSUE=<n> VERI_STEP="$($S/ledger-steps.sh < .tdd/issue-<n>.md | sed -n '<k>p' | cut -f7-)" $S/detach-leaf.sh $S/supervise.sh develop-surround $S/run-leaf.sh .tdd/develop-surround.prompt --permission-mode bypassPermissions > .tdd/develop-surround.out 2> .tdd/develop-surround.err
   ```
   The leaf commits
   characterization tests that drive the region only through the seam, and edits no production
   file. Each `MUTATION:` line of the issue's spec, which `coverage-blocker.sh` lists, is a row
   `develop-surround` owes in its step's mutant table, beside the rows it proposes. After its wait exits 0, `$S/suite-reported.sh develop-surround` runs as `PHASED.md` sets
   out for a phase leaf. Then launch one `verify-surround` leaf through `supervise.sh`, named
   `verdict-surround` as *Launching a leaf* sets out:
   `run-verdict.sh --branch-base <base> --step "<STEP>" surround .tdd/issue-<n>-spec.md <test-path>`, `<test-path>` being
   the leaf's `TEST_PATH:`. The blind verifier takes the `pin` phase's inputs and never the
   developer's report. `VERI_SKIP_VERIFY` never skips `surround`: a run naming it exits 2 at
   launch.
   - PASS: the region is not yet surrounded. Run
     `$S/surround-mutants.sh <develop-report> .tdd/verify-surround.reason -- <command>`, where
     `<develop-report>` is the step's `develop-surround` report (a revise keeps its table: the
     mutants target production code, which no revise edits), and `<command>` runs
     each test file the step's Surround commit added (`git diff --name-only --diff-filter=A
     <base-sha> HEAD`) through the repo's `veri: one test file:` command
     (`$S/detect-test-command.sh --tier "one test file"`, `"$1"` being the file), or once through
     the all tier when the repo declares none. Route its exit:
     - 0, every mutant red: record it with
       `$S/tick-ledger.sh --phase surround .tdd/issue-<n>.md "<STEP>"` and commit the ledger;
       `next-phase` then exits 3, so the step reads as done.
     - 1 with a `survived` row: revise it as a REJECT, the script's output as the reason,
       spending `REVISE_BUDGET`.
     - 1 ending `short <k> of <N>`: run
       `$S/tick-ledger.sh --surround-short .tdd/issue-<n>.md "<STEP>"`, which records the step's one
       free relaunch on its ledger line. On exit 0 commit the ledger, then relaunch
       `develop-surround` once to add rows, spending no `REVISE_BUDGET`, then verify-surround and
       this run again. On exit 1 the relaunch was already spent, by this run or by the run a resume
       carries on: **bail with cause `surround-short`**, a process failure (`Read`
       `<base directory>/BAIL.md`); on exit 2, **bail** as a system failure (`no-verdict`)
       (`Read` `<base directory>/BAIL.md`).
     - 2: **bail** as a system failure (`no-verdict`) (`Read` `<base directory>/BAIL.md`).
   - REJECT: revise under `REVISE_BUDGET` like any other reject, `surround` being the phase
     revised (when a verifier answers `REJECT`, `Read` `<base directory>/REVISE.md`).
   - No verdict: `verify.sh` relaunches the leaf up to `VERI_NO_VERDICT_RETRIES` times; once
     spent, **bail** as a system failure (`no-verdict`) (`Read` `<base directory>/BAIL.md`).
     A verifier killed-stuck after its stuck-retry budget (`.tdd/verify-surround.err` carrying `supervise[verify-surround]: killed-stuck`, or `supervise[verdict-surround]: killed-stuck` when its outer supervisor fired first, its verdict event `cause=verify-timeout` either way), or one that finished with no verdict after its mutation probe outlived its cap (`outlived VERI_MUTATION_PROBE_TIMEOUT` on its stdout; `verify.sh` does not relaunch it and writes `cause=verify-timeout`)
     bails with cause `verify-timeout` instead, a **process** failure.
   verify-surround adds no budget of its own; the rows a mutant table owes are
   `VERI_SURROUND_MUTANTS`, a budget on an axis of its own, never folded into `REVISE_BUDGET`.

   **Replacement proof.** After a group's last `⟦replacement⟧` step and before its migrate step,
   when the next phase is `migrate` and that step's ledger line does not end `⟂ proof done`, launch
   one `develop-breaks` leaf through `supervise.sh`, its prompt built by
   `$S/build-develop-prompt.sh breaks <spec-file> "<STEP>" '<test-cmd>' "$($S/replacement-proof.sh <n> --files)" > .tdd/develop-breaks.prompt`
   and the leaf launched as follows; `<STEP>` is the migrate step and `<k>` its position among the ledger's step lines.
   ```
   VERI_TEST_CMD='<test-cmd>' VERI_ISSUE=<n> VERI_STEP="$($S/ledger-steps.sh < .tdd/issue-<n>.md | sed -n '<k>p' | cut -f7-)" $S/detach-leaf.sh $S/supervise.sh develop-breaks $S/run-leaf.sh .tdd/develop-breaks.prompt --permission-mode bypassPermissions > .tdd/develop-breaks.out 2> .tdd/develop-breaks.err
   ```
   The leaf only proposes breaks of the component. Once it exits, run
   `$S/replacement-proof.sh <n>`: it applies each `MUTANT:` row of the report and runs the
   component's own cases against it, without the pins. Route its exit:
   - 0, every applied row red and enough of them: it has recorded the proof and committed the
     ledger; go on to migrate.
   - 1 with a `survived` row, the first time for this group: it has appended and committed, before
     the migrate step, a rebuild pair per surviving row: a `⟦diff-checked⟧` step removing the code
     behind it and a `⟦replacement⟧` step building that behaviour. Run those steps, then this proof
     again, with a new `develop-breaks` leaf.
   - 1 with a `survived` row after that one rebuild round: the script has itself run `bail.sh` with
     cause `replacement-unproven`, a process failure, and its output carries the `bail.sh` line:
     stop the run. If that `bail.sh` failed, the script exits 2.
   - 1 ending `short <k> of <N>`, too few rows applied: the table gave no proof either way.
     **Bail** as a system failure (`no-verdict`), with no relaunch (`Read`
     `<base directory>/BAIL.md`).
   - 2: **bail** as a system failure (`no-verdict`) (`Read` `<base directory>/BAIL.md`).

   **Retiring the pins.** On the `⟦retire-pins⟧` step the leaf reports a break of each use a moved
   caller makes of the new component, as `CALLER_BREAK:` lines. A script runs those breaks against
   the tests left and rejects the step when nobody notices one. The step then keeps, unchanged, one
   pin that notices it, named on a `KEPT_PIN:` line. No pin is kept for a behaviour of the component
   or for a use another case notices.

   **After the run is done.** Once `DRAFT-PR.md` sub-step 4 has made the ✅ Done comment (or
   `run-done.sh` has, where it makes that comment), run `$S/release-covered.sh <n>`: when this
   issue is the coverage issue a refusing refactor filed, it releases the bailed refactor issue
   it blocks, so that issue is taken again once this one closes. Exit 0 (released) and exit 3
   (nothing to release) go on; exit 2 is reported in the run's final report and is not a bail,
   since the run is already done.
