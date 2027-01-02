   A **refactor-kind** run — the spec carries the `## Refactor` section `capture-spec.sh`
   writes for the `refactor` label — changes no behaviour, so it has no failing test to plan
   around. The plan may hold a replacement group as `<base directory>/LEGACY.md` sets out (`Read`
   it). Plan each step that is neither `⟦diff-checked⟧` nor a pin step nor part of a
   replacement group as one named
   refactoring whose criterion is a shell predicate, false before the step and true after it:
   the smell being present is the step's Red. The plan verifier REJECTs such a step not
   written that way; a test-only step is REJECTed only when it is planned as anything but
   `⟦diff-checked⟧` or a pin step. A refactor-kind plan may mix refactoring steps with
   `⟦diff-checked⟧` or pin steps for its test-only criteria. A criterion saying that the
   characterization test files a coverage issue added are deleted (the one `release-covered.sh`
   appended to a refactor released by an issue titled `Cover the behaviour #<n> refactors`) is planned as one `⟦diff-checked⟧` step, placed after every refactoring step of the
   plan, that deletes those files and nothing else. A transform never moves or reshapes a
   function `.tdd/issue-<n>-legacy` records, a Move included: plan that function's replacement
   group in place of that refactoring step, and the issue's predicate must hold once the group
   is done. In a
   refactor-kind plan, fold a deletion into the step that makes the code dead: never leave a
   no-op in place for a later step to delete, whose Cover would run on code nothing reaches.
   A refactoring whose changed interface has a caller in a test file (by
   `transform-touches-tests.sh`'s rule) is planned as the Red/Green steps for the new interface
   and the one `⟦phases: …⟧` step that `<base directory>/PLAN-MARKS.md` sets out (`Read` it), a
   Move included. The `⟦phases: …⟧` step still names its one refactoring with a shell-predicate
   criterion, runs `SKILL.md`'s `⟦phases: …⟧` path and never Cover or Transform.
   A step not listing `⟦phases: …⟧` whose named refactoring is Move runs its transform first, launched as Transform below,
   with no cover leaf before it. After `transform-touches-tests.sh` and before the transform
   verifier, the conductor runs
   `git -c color.diff.old=red -c color.diff.new=green -c color.diff.oldMoved=blue -c color.diff.newMoved=blue -c color.diff.oldMovedAlternative=blue -c color.diff.newMovedAlternative=blue diff --color=always --color-moved <base-sha>..HEAD`,
   git's own move detection over the transform's diff: the step counts as a Move only when every
   changed line of a production file it prints is a moved line, coloured blue, save blank lines,
   import lines and references to the moved name at its call sites. A Move then runs Transform → Verify and
   never Cover. Otherwise the conductor resets the transform with `git reset --hard <base-sha>`
   and the step runs Cover → Transform → Verify as every other refactoring step does.
   Each refactoring step but a Move, or a `⟦phases: …⟧` step, opens with a cover leaf, launched as below, which mutates the code the step will move, runs the suite,
   expects red, restores and reports `COVERED:` and `CAUGHT_BY:`. Save the issue body first, with
   `gh api repos/{owner}/{repo}/issues/<n> -q .body > .tdd/issue-<n>-body`. The all-tier command is
   the one `$S/detect-test-command.sh --tier all --issue .tdd/issue-<n>-body` prints, so the
   issue's `Test command:` line comes first. The cover leaf's `<test-cmd>` and the command
   `mutation-probe.sh` runs below are both that one command:

   ```
   $S/build-develop-prompt.sh cover .tdd/issue-<n>-spec.md "$($S/next-unchecked.sh < .tdd/issue-<n>.md)" '<test-cmd>' > .tdd/develop-cover.prompt
   VERI_TEST_CMD='<test-cmd>' VERI_ISSUE=<n> VERI_STEP="$(cat .tdd/issue-<n>.md | $S/next-unchecked.sh)" $S/detach-leaf.sh $S/supervise.sh develop-cover $S/run-leaf.sh .tdd/develop-cover.prompt --permission-mode bypassPermissions > .tdd/develop-cover.out 2> .tdd/develop-cover.err
   ```

   If
   `git status --porcelain` prints anything once it exits, refuse to continue — stop the
   run: the transform would otherwise commit the leftover mutation as a refactoring.
   Read its report through `$S/cover-outcome.sh`: exit 2 bails as a **system** failure
   (`no-verdict`) (`Read` `<base directory>/BAIL.md`). Exit 3 — `COVERED: unreachable` or `type-only` with its `PROOF:` — goes
   on to Transform without bailing or running `coverage-blocker.sh`, posting the proof it
   prints in the step's Cover comment, and for a `type-only` step saves to
   `.tdd/issue-<n>-proof` the text `cover-outcome.sh` printed after `type-only: ` — the
   proof command the transform is checked against. On exit 1, `COVERED: no`, first run
   `$S/mutation-probe.sh <file> <old> <new> -- sh -c '<the all-tier command>'` on each break the report's
   `MUTATION:` lines name, stopping at the first kill. Probe exit 0 (the mutant was killed)
   counts as `COVERED: yes`: go on to Transform and file no coverage issue. When no probe exits 0,
   refuse the step:
   **bail with cause `uncovered`**, narrating the remedy — the untested code is replaced first,
   by an issue of its own — and run `$S/coverage-blocker.sh <n>`, which files the issue
   `Replace the untested code #<n> changes` and blocks this one on it, so the queue cannot
   retake this one only to refuse again (`Read` `<base directory>/BAIL.md`). The filed issue
   has `## Problem`, listing the report's `MUTATION:` lines; `## Region`, holding the refactor
   step's ledger line; `## Acceptance criteria`, with one criterion, that the region is replaced
   by a component built with TDD and deleted and its pins are gone; `## Blocked by` `None.`; and
   a last line `Test command: <the all-tier command>`. It carries the opt-in label
   (`VERI_LABEL`, default `ready-for-agent`) and `filed-by:<lane>`, but only `filed-by:<lane>`
   when a Cover report exists and holds no `MUTATION:` line. An oversize region's issue, filed
   before any Cover report (`<base directory>/LEGACY.md`), lists no `MUTATION:` lines and
   carries the opt-in label.
   A refactor-kind step therefore runs **Cover → Transform → Verify**, not Red → Green →
   Refactor, unless it is `⟦diff-checked⟧`, which runs develop-diff then verify-diff and never
   Cover or Transform, or `⟦ci-repair⟧`, which takes `SKILL.md`'s `⟦ci-repair⟧` path — Red →
   Green judged on the CI log, then the post-push `wait-ci.sh` wait — and never Cover or
   Transform, or a `⟦branch-repair⟧` step not marked `⟦diff-checked⟧`, the one an `UNPINNED:`
   reason appends (`<base directory>/DRAFT-PR.md`), which runs Red → Green → Refactor, since the
   test it owes would trip the transform's test freeze, and never Cover or Transform, or a Move,
   which runs Transform → Verify, as above, and never Cover, or a `⟦phases: …⟧` step, which runs `SKILL.md`'s `⟦phases: …⟧` path and never
   Cover or Transform, or a `⟦replacement⟧` step, which runs Red → Green → Refactor and never
   Cover or Transform. After Cover, or first for a Move, a transform leaf, launched as below, applies the step's one named refactoring and
   commits it:

   ```
   $S/build-develop-prompt.sh transform .tdd/issue-<n>-spec.md "$($S/next-unchecked.sh < .tdd/issue-<n>.md)" '<test-cmd>' > .tdd/develop-transform.prompt
   VERI_TEST_CMD='<test-cmd>' VERI_ISSUE=<n> VERI_STEP="$(cat .tdd/issue-<n>.md | $S/next-unchecked.sh)" $S/detach-leaf.sh $S/supervise.sh develop-transform $S/run-leaf.sh .tdd/develop-transform.prompt --permission-mode bypassPermissions > .tdd/develop-transform.out 2> .tdd/develop-transform.err
   ```

   After its wait exits 0 and before the transform verifier is launched, run
   `$S/suite-reported.sh develop-transform 2> .tdd/suite-reported.err`: exit 2 means the report carries no `SUITE:` line,
   so launch no transform verifier; if `$S/adjudicate.sh left <n>` exits 0, launch `adjudicate-report-missing` through `supervise.sh` with `.tdd/suite-reported.err` as the stderr file, its prompt built by `$S/build-adjudicate-prompt.sh <n> report-missing 2 .tdd/suite-reported.err suite-reported.sh develop-transform` (`Read` `<base directory>/ADJUDICATE.md`); on that `left` call's exit 3, or on any answer, `retry` included, **bail** as a system failure with cause `report-missing`, with no verifier, no second `suite-reported.sh` call and no relaunch, the bail event written by `BAIL.md`'s step 3 command with that cause, never a line guarded by a shell variable (`Read` `<base directory>/BAIL.md`). Then
   `$S/transform-touches-tests.sh <base-sha>` reads every commit since the
   step's base sha, and exit 1 rejects the transform — a refactoring that edits a test file
   has moved the goalposts — while exit 2 is no answer. After the transform commits, the
   conductor itself — not a leaf — reruns a `type-only` step's saved proof command in
   `.tdd/issue-<n>-proof`: a non-zero exit rejects the transform as
   `transform-touches-tests.sh` exit 1 does. The blind `transform` verifier reads
   the diff from the same base sha and is launched with `--fast-cmd '<fast-cmd>'`, so it runs
   the fast tier and then the `changed` run. An abandoned refactor-kind step has no untracked test to
   clean — its transform commits are the work — so it is abandoned by resetting to its base
   sha, `git reset --hard <base-sha>`.
