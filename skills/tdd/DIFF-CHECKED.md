## A `⟦diff-checked⟧` step — develop-diff, then verify-diff (blind)

Run `$S/run-step.sh <n>`, again on exit 3, and on 1 or 2 go on by the paragraph its last line names: it
runs `diff-step.sh`, this section in one call. `diff-step` by hand ends `$S/step-tick.sh <n>`.

A `⟦diff-checked⟧` step runs no Red leaf, and no Green or Refactor phase either: its
criterion is a property of the branch's own diff, so there is no failing test to write and
its step adds none. On a fresh run and on a resume alike, the step base sha is the last
commit that changed the ledger — the previous step's tick — never a `HEAD` taken after a
killed `develop-diff` attempt's commit: record it with `git log -1 --format=%H -- .tdd/issue-<n>.md` before the `develop-diff` leaf
runs. On a fresh step, `git rev-parse HEAD` taken before the `develop-diff` leaf runs names
that same commit, since every step ends in a ledger commit; on a resume it may not. That leaf, built by `build-develop-prompt.sh diff <spec-file>
"<STEP>" '<test-cmd>' '<fast-cmd>'`, makes the change the criterion names — or makes no
commit, when the criterion is that something stays unchanged — and keeps the fast tier and
then the test files covering the changed files green before it reports, never running the `affected` tier. Then the
blind `diff` verifier, `run-verdict.sh --step "<STEP>" --fast-cmd '<fast-cmd>' --branch-base <base> diff <spec-file> <step-base-sha>`, runs the fast tier and then the test files covering the changed files, never the `affected`
tier, rejecting the step when either is red, and judges it against the run's recorded branch base `<base>`
(`.tdd/issue-<n>-branch-base` in the main working tree, never a remote-tracking ref, which a leaf can rewrite) and its own diff from the step base sha. Both are launched through the supervisor and waited on as
*Launching a leaf* sets out, the leaf as `develop-diff` and the verifier as `verdict-diff`.
**Switched off:** with `diff` in `.tdd/issue-<n>-skip-verify`, no verifier launches: record
`VERI_ISSUE=<n> VERI_ACTOR=conductor VERI_STEP="$($S/next-unchecked.sh < .tdd/issue-<n>.md)" $S/event.sh verify-diff-skipped reason=switched-off`,
write `skipped` to `.tdd/verdict-diff.exit`, and take the PASS branch below. The leaf, `suite-reported.sh` and `diff-leaf-deviation.sh` still run before it.

A supervisor exit 2 on the `develop-diff` leaf is a `killed-stuck` bail, as for any developer
leaf (see `<base directory>/BAIL.md`), and the next `diff-step.sh <n>` call judges the commit the killed leaf left: when
`git diff --name-only <step-base-sha>..HEAD` names a file other than the ledger, it relaunches no `develop-diff` and
runs no `suite-reported.sh`, going straight to `diff-leaf-deviation.sh` and the verifier; only with no such file does
it launch a new `develop-diff`. After its wait exits 0, first: a `develop-diff` report carrying a `NEEDS_VALUE:` line launches no verifier and spends no `REVISE_BUDGET` attempt, whatever else it says: **bail** with cause `needs-user`, the bail's question asking for the value the line names (`Read` `<base directory>/BAIL.md`). Otherwise, before the verifier is launched, run `$S/suite-reported.sh develop-diff 2> .tdd/suite-reported.err`:
exit 2 means the leaf left neither a `SUITE:` line nor a report its prompt declares suite-exempt (a `POSSIBLE-BUG:` report is one, see *A possible bug*), so launch no verifier; if `$S/adjudicate.sh left <n>` exits 0, launch `adjudicate-report-missing` through `supervise.sh` with `.tdd/suite-reported.err` as the stderr file, its prompt built by `$S/build-adjudicate-prompt.sh <n> report-missing 2 .tdd/suite-reported.err suite-reported.sh develop-diff` (`Read` `<base directory>/ADJUDICATE.md`); on that `left` call's exit 3, or on any answer, `retry` included, **bail** as a system failure with cause `report-missing`, with no verifier, no second `suite-reported.sh` call and no relaunch, the bail event written by `BAIL.md`'s step 3 command with that cause, never a line guarded by a shell variable (`Read` `<base directory>/BAIL.md`). The `diff` revise leaf asks for the line too, so after its wait
exits 0 the same check, `$S/suite-reported.sh revise-diff-<k> 2> .tdd/suite-reported.err` for the `revise-diff-<k>` leaf, runs
before the re-verify with the same exit 2 outcome, its adjudication included, `revise-diff-<k>` in place of `develop-diff` as the prompt's command. After the `develop-diff` leaf's wait exits 0, and after each
`revise-diff-<k>`, before its verifier, run `$S/diff-leaf-deviation.sh <leaf> <step-base-sha> .tdd/issue-<n>.md`.
Exit 0 means a deviation was found and recorded as a `diff-leaf-deviation` event; exit 3 means the one-commit
flow, or no commit for an unchanged criterion. Both go on to the verifier, on a removal step by way of its proof (**The removal step** below), save on an owed-refactor or `⟦file-length⟧` step whose leaf committed nothing, an owed-refactor step whose commits changed, added or removed an assertion or a case, and a `⟦file-length⟧` step whose commits changed a test case, each of which is undone with no verifier (**The owed-refactor step** and **The file-length step** below). No verifier launches either where `diff` is switched off, a `⟦test-quality⟧` step reports a possible bug, a `⟦branch-repair⟧` step leaves only prose to regrade, or the conductor rejects a `⟦retire-pins⟧` or extra-code step on its leaf's report. Exit 2 **bails** the run. Never
reset, squash or repair the leaf's commits, save the re-plan's drop below, a failed owed-refactor or `⟦file-length⟧` step's drop and, on a removal step, its drop or its restores.

The `develop-diff` leaf's commit, and each `revise-diff-<k>` leaf's, are the step's work: leave
each as made, and run no `git reset --soft`, squash or re-commit on it. Only four things drop them, whole, with `git reset --hard <step-base-sha>`: a re-plan of an impossible diff step (`Read` `<base directory>/REVISE.md`), a removal step with no proven deletion or a rejected one, a failed owed-refactor step, and a failed `⟦file-length⟧` step. A removal step with some deletions proven keeps the leaf's commits and restores the unproven cases on top of them. After a PASS the
ledger tick is committed as its own commit on top of the leaf's commit, so a step that
changed something leaves the leaf's commit and then the tick commit, in that order.

**The removal step.** A step marked `⟦redundant-case⟧` deletes the redundant test cases it names,
one or several. It runs `develop-diff` and the checks after its wait, `diff-leaf-deviation.sh`
included, as any `⟦diff-checked⟧` step does. The leaf makes all the deletions in one commit and
reports one `REMOVED: <suite> | <deleted case> | <kept case> | <patch>` line per deleted case.
`diff-step.sh` then proves the deletions, provided no commit since the step base changes any file
but the deleted cases': it puts those files as the step base holds them and runs
`$S/mutation-parity.sh` on each row alone, so each proof is made on the tree before the deletions.
A case is proven when its row, naming it and its kept case, exits 0; any other exit, or no such row,
leaves it unproven. With at least one proven, the proven cases stay deleted, each unproven case is
restored in a `test:` commit of its own, and the step goes on to the blind `diff` verifier, its
proven deletions owing no tick by a human. In a file with an unproven case, parametrized instances
whose value cannot be singled out in the source count as unproven and come back with the first case
restored there. With none proven, with a commit that changed another file, or on the verifier's
REJECT, the tree is reset to the step base and the step is ticked with nothing deleted: no revise
and no bail.

**The owed-refactor step.** A step marked `⟦owed-refactor⟧` applies one refactoring the structural
pass left. It runs `develop-diff` and the blind `diff` verifier as any `⟦diff-checked⟧` step does,
except that the verifier's `--step` text gives the candidate as
`$S/refactor-owed.sh step '<candidate>'` prints it: the refactoring's name and files, and none of
the candidate's remarks. Such a step may change a test file only to follow a name its refactoring
moved or changed, as the step's own text tells its leaf and its verifier. `diff-step.sh` re-records
the frozen cases it changed when their assertion lines are unchanged. A changed, added or removed
assertion or case fails the step, before its verifier is launched. A PASS records the candidate applied (`refactor-owed.sh applied`, with the
leaf's last commit) before the step is ticked. On a REJECT, a leaf that commits nothing, or commits
that change, add or remove an assertion or a case, the
step has failed: reset the tree to the step base, record the candidate `step-failed`
(`refactor-owed.sh not-done`) and tick the step, with no revise and no bail.

**The file-length step.** A step marked `⟦file-length⟧` splits one file that is too long. It runs
`develop-diff` and the blind `diff` verifier as any `⟦diff-checked⟧` step does. Before the verifier
is launched, `diff-step.sh` checks that the files the step changed hold the same test cases, by name
and by body, as at the step base. At the step's tick, after the verdict, it re-records a case that
moved unchanged. On a case lost, added or changed, a leaf that commits nothing, or the verifier's
REJECT, the step has failed: reset the tree to the step base and tick the step, with no revise and
no bail.

**The early-code step.** A step marked `⟦early-code⟧` deletes the code that gives the next step's
behaviour and that no existing test needs. It adds no test, and commits nothing when there is no
such code. Otherwise it runs as any `⟦diff-checked⟧` step does.

**A possible bug.** A `⟦test-quality⟧` step whose strengthened case goes red stays test-only: its
leaf reverts the case, commits nothing for it, changes no production code and reports
`POSSIBLE-BUG: <file>::<case> expects <X>, code yields <Y>`. Such a report owes no `SUITE:` line,
since the leaf reverted its case and ran nothing, so `suite-reported.sh` passes it and the line
reaches the route, never a `report-missing` bail. The `suite-reported.sh` and
`diff-leaf-deviation.sh` checks and the commit check since the step base still run, but no `verify-diff` and no flip judge that step:
`diff-step.sh` first reads `git diff --name-only <step base>..HEAD`: a leaf that reports the line
yet committed since the step base stops it with exit 2, nothing ticked, since the claim that it
committed nothing is checked, never trusted. With nothing committed it routes the line as
`<base directory>/DRAFT-PR.md`, *A possible bug*, sets out, then ticks the step. The `⟦quality-repair⟧` step it causes, within `VERI_QUALITY_REPAIRS`, runs as any
`⟦diff-checked⟧` step does: `develop-diff`, then the blind `verify-diff`.

**Prose a repair left owing.** On a `⟦branch-repair⟧` step, after those two checks, `diff-step.sh`
runs `prose-owed.sh .`. When it exits 1 listing only units whose files
`git diff --name-only <step base>..HEAD` names, and the fast tier, run through
`timed-test-run.sh fast`, fails on nothing else (exit 0, or exit 1 or 2 with cases passed and none
failed or in error), no `verify-diff` judges the step: it appends after it one
``regrade `<unit>` ⟦skill-edit⟧`` step per listed unit through `add-ledger-step.sh`, commits the
ledger as a `plan:` commit and ticks the repair step. Each regrade step, run as
`<base directory>/SKILL-EDIT.md` sets out, signs the prose the repair edited, which no leaf may do.
Every other case goes to `verify-diff` as before.

The verifier's verdict closes the `⟦diff-checked⟧` step:

- **The flip of a `⟦test-quality⟧` step.** Such a step fixes one test case (`<base directory>/DRAFT-PR.md`),
  and the conductor, not the verifier, proves the fix live. After its verify-diff PASS (or
  `skipped`) and before anything below, read the last `FLIP: <test file> '<old>→<new>'` line of the
  report of the leaf that made the step's last commit (`.tdd/develop-diff.out`, or the last
  `revise-diff-<k>` leaf's). Before any probe, `diff-step.sh` counts `<old>` in `<test file>`: when it
  occurs other than exactly once, that is a verify-diff REJECT the same way, with no probe run, written
  to `.tdd/verify-diff.reason` as ``REJECT: the FLIP: line's <old> `<old>` occurs <k> times in <test file>, not once``
  (naming `<old>`, the count and the test file, plus one sentence telling the leaf to widen `<old>` with
  text from its own line until it occurs once). Otherwise run
  `$S/mutation-probe.sh <test file> '<old>' '<new>' -- <command…>`, `<command…>` the repo's
  `veri: one test file:` command run on that test file,
  `alone="$($S/detect-test-command.sh --tier "one test file")"` then `sh -c "$alone" sh <test file>`,
  or, when the repo declares none (that call exits 3), its all-tier command,
  `all="$($S/detect-test-command.sh --tier all)"` then `sh -c "$all"`. Exit **0** (the flipped case
  went red) goes on to the PASS branch below. The probe writes no file: the flip proves the fix once, and
  nothing replays it. Exit **1** (it stayed green) is a verify-diff REJECT naming the
  test file, spending `REVISE_BUDGET`: write `REJECT: flipping <old>→<new> in <test file> left <test file> green`
  to `.tdd/verify-diff.reason` (`Read` `<base directory>/REVISE.md`); a report with no `FLIP:` line, or one not of that form, is a
  REJECT the same way, its reason saying the line is missing. Exit **2**, or a `detect-test-command.sh` exit 2, bails `no-verdict`, a
  system failure (`Read` `<base directory>/BAIL.md`).
- **PASS (exit 0):** tick the `⟦diff-checked⟧` step with `tick-ledger.sh` — without
  `--refactor-pending`, since no refactor loop follows — commit the ledger as `chore: diff-checked — <step summary> (#<n>)` and push it as
  Green does, post `### ✅ Step done` by running `$S/comment.sh <n> step-done`, composing none of it, then tick its criterion in the issue body with `tick-issue-criterion.sh` on
  `criterion-finished.sh` exit 0, ticking nothing on exit 3, exactly as a Refactor loop's
  PASS does.
- **REJECT (exit 1):** save on a removal step, an owed-refactor step or a `⟦file-length⟧` step, each of which is undone instead (**The removal step**, **The owed-refactor step** and **The file-length step** above), a revise of the `⟦diff-checked⟧` step's `develop-diff` work under
  `REVISE_BUDGET` — when a verifier answers `REJECT`, `Read` `<base directory>/REVISE.md`. On a recovered PASS tick as above, on
  budget-exhausted **bail** (`Read` `<base directory>/BAIL.md`).
- **Malformed / killed-stuck (exit 2):** no verdict on the `⟦diff-checked⟧` step could be
  obtained, so **bail**: a verifier killed-stuck after its stuck-retry budget (`.tdd/verify-diff.err` carrying `supervise[verify-diff]: killed-stuck`, or `supervise[verdict-diff]: killed-stuck` when its outer supervisor fired first, its verdict event `cause=verify-timeout` either way), or one that finished with no verdict after its mutation probe outlived its cap (`outlived VERI_MUTATION_PROBE_TIMEOUT` on its stdout; `verify.sh` does not relaunch it and writes `cause=verify-timeout`) with cause
  `verify-timeout`, a **process** failure; any other exit 2 as a system failure (`no-verdict`) — see
  `<base directory>/BAIL.md`.

A `⟦fixture-repair⟧` step's verify-green PASS closes it the same way: ticked with
`tick-ledger.sh` without `--refactor-pending`, committed with a `test:` subject, no Refactor
loop run, and its criterion ticked with `tick-issue-criterion.sh` on `criterion-finished.sh`
exit 0, ticking nothing on exit 3, as a `⟦diff-checked⟧` PASS does.

A `⟦lint-repair⟧` step, the one `DRAFT-PR.md` appends on a red lint, runs as any
`⟦diff-checked⟧` step does. Its verify-diff prompt carries the repo's declared lint command
(the `veri: lint:` line of its CLAUDE.md), which the verifier runs, rejecting while it exits
non-zero.
