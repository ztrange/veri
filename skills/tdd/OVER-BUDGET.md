## The step's cost check — on a crossing

Read when `step-cost.sh` printed a figure over the step budget, at SKILL.md's *The step's cost
check*. A crossing is not a failure: every verdict may still be a PASS, and no exit code changes
meaning. The check fires at most once per step, so this branch runs at most once per step.

Send one leaf the `over-budget` prompt, built with the two figures `<spent> <step-budget>` so the
leaf is told both, and launch it through the supervisor the way the `exhausted` leaf is launched,
waiting on it in the foreground. Record the crossing first, once, before the leaf starts and so
before any of the split, park or carry-on branches below: the crossing and the leaf's answer are
two facts, and a mark written only after the answer would record nothing for a crossing whose
leaf never came back:

```
VERI_ISSUE=<n> VERI_ACTOR=conductor VERI_STEP="$($S/next-unchecked.sh < .tdd/issue-<n>.md)" $S/event.sh step-over-budget spent=<spent> budget=<step-budget>
$S/build-develop-prompt.sh over-budget .tdd/issue-<n>-spec.md "$($S/next-unchecked.sh < .tdd/issue-<n>.md)" '<test-cmd>' <spent> <step-budget> > .tdd/develop-over-budget.prompt
rm -f .tdd/develop-over-budget.exit .tdd/develop-over-budget.pid
VERI_TEST_CMD='<test-cmd>' VERI_ISSUE=<n> VERI_STEP="$(cat .tdd/issue-<n>.md | $S/next-unchecked.sh)" $S/detach-leaf.sh $S/supervise.sh develop-over-budget $S/run-leaf.sh .tdd/develop-over-budget.prompt --permission-mode bypassPermissions > .tdd/develop-over-budget.out 2> .tdd/develop-over-budget.err
$S/wait-leaf.sh develop-over-budget   # foreground; on exit 3 call it again
```

That leaf answers in prose around its report lines, so read its answer with the script, never
by eye — which outcome it holds is an exit code, not a judgement made per run:

```
$S/exhausted-outcome.sh < .tdd/develop-over-budget.out > .tdd/over-budget-answer.txt; echo $?
```

- **exit 0 — split.** The step is replaced by smaller ones. This bullet states the replacement
  split in full, a copy of no other path's split: `.tdd/over-budget-answer.txt` holds the
  criteria, one per line, and they replace the step. Restore the tree first, so the step's
  uncommitted work cannot become the first replacement step's inherited start, then write the
  two marks, then insert the parts with `add-ledger-step.sh` in **one** call, then commit the
  plan before the run goes on, because the committed ledger is what a resumed run reads:
  ```
  git reset --hard HEAD
  git clean -f -- <test-path>   # a test file Red created is untracked, so the reset leaves it
  step="$($S/next-unchecked.sh < .tdd/issue-<n>.md)"; VERI_ISSUE=<n> VERI_ACTOR=conductor VERI_STEP="$step" $S/event.sh step-added anchor="$step" added=<count>
  step="$($S/next-unchecked.sh < .tdd/issue-<n>.md)"; VERI_ISSUE=<n> VERI_ACTOR=conductor VERI_STEP="$step" $S/event.sh step-split at=over-budget anchor="$step" added=<count>
  $S/add-ledger-step.sh .tdd/issue-<n>.md instead-of "$($S/next-unchecked.sh < .tdd/issue-<n>.md)" '<criterion>' … 2> .tdd/add-ledger-step.err   # every line of the answer in ONE call
  git add -A && git commit -m "plan: replace <STEP summary> with <count> smaller steps (#<n>)"
  ```
  The `step-added` and `step-split at=over-budget` marks are written before `add-ledger-step.sh`
  because they read the step's title from the ledger, which the insertion rewrites. The
  `at=over-budget` tells this split apart from one a Green leaf volunteered (no `at=`) and from
  a spent revise budget's (`at=exhausted`). The call passes no `--criterion`: a split keeps its
  anchor's criterion. After the commit, loop back to `next-unchecked.sh`, which now hands over
  the first replacement step.
  **`add-ledger-step.sh` exit 1 → bail with cause `step-add-declined`** (`Read`
  `<base directory>/BAIL.md`). **`add-ledger-step.sh` exit 2**, its stderr kept in
  `.tdd/add-ledger-step.err`: with `$S/adjudicate.sh left <n>` exit 0, first launch
  `adjudicate-step-add-refused` through `supervise.sh`, before any `bail` event (`Read`
  `<base directory>/ADJUDICATE.md`); then, on every answer, `retry` included, **bail** with cause
  `step-add-refused`, calling `add-ledger-step.sh` no more (`Read` `<base directory>/BAIL.md`).
- **exit 1 — a decision for the user.** `.tdd/over-budget-answer.txt` holds the leaf's answer.
  **Park the step** — the same park the revise-exhausted path takes: stop the run there,
  carrying that answer and the two figures, what the step has spent and the step budget, and
  leave the plan as it is, so the user's decision picks the run back up:
  ```
  step="$($S/next-unchecked.sh < .tdd/issue-<n>.md)"; VERI_ISSUE=<n> VERI_ACTOR=conductor VERI_STEP="$step" $S/event.sh step-escalated at=over-budget anchor="$step"
  ```
  The `at=over-budget` tells this park apart from the revise-exhausted one: a verifier that
  could not be satisfied and a step that got expensive are different facts about the run.
- **exit 3 — neither answer: carry on with the step.** This is **not a bail**, and it is where
  this path parts from the revise-exhausted one, whose exit 3, with no step ahead and no fix,
  bails `revise-exhausted` because a verifier refusing the work leaves nothing to go on (`Read`
  `<base directory>/BAIL.md`). Here nothing has failed, and bailing a converging step because it
  is expensive is exactly what the check exists not to do. The `step-over-budget` mark written
  before the launch already records the crossing, so this branch writes no mark of its own:
  leave the check disarmed, and let the step finish normally.

A **supervisor exit 2** on the `over-budget` leaf — `wait-leaf.sh` exits 2 — is a
**`killed-stuck` bail** like any other developer leaf's (`Read` `<base directory>/BAIL.md`), and
the step's budget stays crossed: the check has fired for this step, and nothing re-arms it.
