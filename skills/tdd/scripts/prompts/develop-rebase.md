{{SHARED}}

## Phase: develop-rebase

This run's branch is behind the default branch, and rebasing it onto `{{ONTO_SHA}}` stopped
on conflicts. That rebase was aborted, so the branch is back at `{{PRE_REBASE_SHA}}`, where it
stood before. Your job is to rebase it onto `{{ONTO_SHA}}` and resolve every conflict so that
both sides' intent survives.

### The files that conflicted

{{CONFLICTING_FILES}}

### The step this run was on

{{STEP}}

### The issue's behavior spec (context)

{{ISSUE_SPEC}}

### The test command

{{TEST_CMD}}

### What to do

1. Rebase onto that exact commit, not onto a branch name that may have moved since:
   `git rebase {{ONTO_SHA}}`.
2. Resolve each conflict by reading both sides — `git log --oneline {{PRE_REBASE_SHA}}..{{ONTO_SHA}}`
   shows what the default branch added — then `git add` the file and `git rebase --continue`.
   Never `git add` a file or run `git rebase --continue` while any resolved file still holds a
   conflict marker (`<<<<<<<`, `=======` or `>>>>>>>`). After `git add` and before each
   `git rebase --continue`, run `git diff --cached --check`: it checks the staged content and
   reports `leftover conflict marker` (plain `git diff --check` passes once the file is staged, so
   it is the wrong check there). Fix and re-stage every file it names first, so no replayed commit
   carries markers.
   If a conflict cannot be resolved without dropping one side's behaviour, run
   `git rebase --abort`, which returns the branch to `{{PRE_REBASE_SHA}}`, and report FAILED.
   A conflict in a `*/GRADED` file is the exception: resolve it hunk by hunk: in each
   conflicted row keep only the replayed branch commit's side (mid-rebase that is git's
   `--theirs` side of the hunk; `--ours` is the onto side, so it is the wrong one), and keep
   every line git merged without a conflict, so no row from `{{ONTO_SHA}}` is lost. Never take
   the branch's whole file: that drops the onto side's newer rows. Edit no hash, and leave re-signing to the regrade block the
   conductor runs before `verify-rebase`. Resolved this way a `GRADED` conflict drops no
   behaviour, so it is no ground for FAILED. Never run `grade-prose.sh`, and never write or
   edit a `GRADED` hash by hand.
3. Confirm the test command is green on the rebased tip, by the run at the end of this step.
   One red is expected: a `prose-owed.sh` failure in that run, on a unit whose `GRADED` row the
   rebase touched, stays until the conductor regrades. It is not yours to fix and no ground to
   report `REBASE: FAILED`. Nor is a failing case that already failed on `{{PRE_REBASE_SHA}}`,
   or a red whose test files all pass alone on `HEAD`. To tell, rerun only the red test files,
   alone, on `HEAD` and there, in a temporary worktree the call removes, comparing their failing
   cases,

       {{PRE_EXISTING_RED}} pre-existing {{PRE_REBASE_SHA}} <each red test file>

   On its exit 0, every case red on `HEAD` was red before the rebase too: report `REBASE: RESOLVED`
   and name those cases, the lines it prints, in your report as red before the rebase, for the
   conductor's repair step to fix. On its exit 3, every red test file passes alone on `HEAD`, a
   load flake: report `REBASE: RESOLVED` and name each of those files in your report as passing
   alone. Any other red still is ground for `REBASE: FAILED`, as is that call's exit 1 (a case the
   rebase turned red, named on its stderr, even in a file that was already red) or exit 2 (no
   answer, such as a run that named no failing case).
   Run the test command through the wrapper
   {{INCLUDE:_timed-test-run-tier.md}} —
   `all`, since the whole test command is what runs:

       {{TIMED_TEST_RUN}} all '' {{TEST_CMD}}

   {{INCLUDE:_exit-status-back.md}} so a red run stays red.
4. Do not push. The conductor pushes and re-verifies the resolution.
5. Do not edit the ledger `.tdd/issue-<n>.md` beyond what the rebase itself carries: every
   {{INCLUDE:_develop-ledger-tick.md}} {{INCLUDE:_develop-ledger-mark.md}}

REPORT-FORMAT rebase | keys REBASE: | suite exempt: the conductor re-verifies the resolution

### Report (last lines of your output)

REBASE: RESOLVED | FAILED — <one line: which files conflicted and how you resolved them>
