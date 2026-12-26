---
name: vbail
description: >-
  Handle a run that exited without finishing: `/vbail <issue>`. Use when vdev sees any exit that is not ✅ Done.
---

# vbail — decide what a failed run gets

Obeys `operator/PRINCIPLES.md` under the veri clone root (`git -C <base dir> rev-parse --show-toplevel`); read it first.

`$S` is `skills/tdd/scripts/`, reached from this skill's base directory as `../tdd/scripts/`.
Every command runs from the target repository's main working tree, except the save and restore and
the `tests-frozen.sh rerecord-approved` call, which run in the run's worktree `.tdd/wt/<n>`.

## Invocation

Invoked as `/vbail <issue>`. `vdev` calls it on every exit that is not ✅ Done.

## Classify first

Classify from facts before acting, never from the wording of the bail comment. Name one source
per class. First run `$S/stop-reason.sh <issue>` from the target repository's main working
tree and read its first line:

- `running`: the run is live; take no action.
- `done <pr>`: not a bail; take no action.
- `stopped <mode>`: a requested stop, not a bail; report the mode and take no action.
- `usage-limit [<reset text>]`: a usage limit (see below).
- `outage [<text>]`: an API outage (see the usage limit, sleep or API outage section below).
- `bailed <phase> <classification>`: classify by the bail event, next.
- `killed [<text>]` or `unknown [<text>]`: a sleep (see below) when a `gap <ts> <ts>` line
  follows (two consecutive events more than `VERI_SLEEP_GAP` seconds apart); otherwise ask
  the human.

Exit 2 is no answer: classify nothing, take no action, and report stop-reason's stderr.

On `bailed …`, read the `cause` of the last `bail` event in `.tdd/wt/<n>/.tdd/events.jsonl`
and label it with `$S/classify-bail.sh <cause>`; check its answer against the ledger,
`$S/status.sh`, the logs and git:

- `killed-stuck`: killed-stuck;
- `no-verdict`: the no-verdict budget;
- `verify-timeout`: a verifier killed-stuck after its stuck-retry budget, or one that finished with no verdict after
  its mutation probe outlived its cap (#5352), a `process` bail, never
  `transient`: its commands do not finish in the time the verifier is given, so a resume repeats the kill;
- `revise-exhausted`: revise-exhausted (`REVISE_BUDGET`, or a ⟦skill-edit⟧ step's budget);
- `needs-user` with `classification` `process`: a question. Quote it from that run's
  `### ⛔ Bailed — <phase> (process failure)` comment and take it to `vjudge` (see A second bail:
  park), save one whose only unblock is another issue landing, which is parked at once with
  `--blocked-by` (see A second bail: park);
- `needs-user` with no `classification` field: the conductor stopped unmarked (a red baseline
  or any other preflight stop, with the issue comment `needs-user: the conductor stopped
  without a verdict.`). No source tells these apart, so one subagent reads the run's conductor log
  and says which, and the run is then treated as a bail of that cause;
- `needs-user` over a locked test that changed (a `rerecord-refactored` skip, the `skipped: <file>
  <case>` lines, or a `rerecord-rebased` refusal): take it to `vjudge` at once with the diff of each
  named case. Re-record each case it accepts with
  `$S/tests-frozen.sh rerecord-approved .tdd/issue-<n>.md --approval "<the Decided: line>" <case>...`
  (for a question the judge surfaced, the approval is the owner's answer), never by hand through the
  Python record functions; it runs in the run's worktree `.tdd/wt/<n>` (so the ledger path is
  `.tdd/issue-<n>.md` there), since the script reads the repository from the current directory. A
  case it does not accept gets a ledger step that puts the lost check back. Then resume the run (see
  A second bail: park);
- `unwired`: a file nothing names. Take to `vjudge` at once the question whether each listed file
  is wired by a new ledger step, removed by one, or accepted as it stands. On accept,
  `$S/release-issue.sh <n>` accepts the files and the run is resumed; otherwise add the step (see
  Budgets and ledger) and resume the run (see A second bail: park). Never resume it without one of
  these, since it would bail `unwired` again;
- `uncovered`: the run's region lacks the coverage a coverage issue is to supply. It is neither
  resumed, parked (`release-covered.sh` releases only a `bailed` issue, so it stays `bailed`) nor
  handed to a vish fallback. Report the coverage issue its `## Blocked by` lists, and say that the
  coverage run's `release-covered.sh <coverage issue>` (or, by hand once that issue has landed,
  `$S/release-covered.sh <coverage issue>`) re-queues it;
- `criterion-already-met`: the run's red test passed at the branch base too. It is neither resumed
  as it is nor handed to a vish fallback on a bail that asks a new question: it passes `vjudge` at
  once (see A second bail: park), the question being whether the run may pin the case its reason
  names, which passed at the branch base too, as an already-holding step. On a `Decided:` yes, append the step's ledger
  text, as the bail's reason names it, to `.tdd/wt/<n>/.tdd/issue-<n>-already-met-accepted` and
  resume the run once, as one of its four resumes (see A first real bail, or a later one, for the
  command and the slot). A question the judge surfaces instead (the run needs
  attention: the case may pin a criterion the run was to build) is parked with `$S/park-issue.sh`,
  with `--question-file` naming the judge's question file, as a decision park is. A bail after that
  resume that repeats an earlier one takes the route of A second bail: park;
- any other cause: a real bail of that cause and its classify-bail category.

## A `system` bail: diagnose it

A bail `classify-bail.sh` labels `system` is diagnosed before it takes a route; a `process` bail
is not diagnosed and keeps its route. Brief one subagent on the cheapest model (`haiku`), in at
most 10 lines: the bail's cause, its phase, and the paths of the run's conductor log, leaf logs
and `.tdd/wt/<n>/.tdd/events.jsonl`. It returns exactly one of:

- `transient`: a cause outside veri's code that a rerun of the same tree can pass, such as a
  network or API error or a CI infrastructure failure;
- `veri-bug`: veri's scripts, prompts or skills misbehaved; it names the file and the evidence;
- `needs-user`: take it to `vdev` or the human, a decision passing `vjudge` first (see A second bail:
  park).

**`transient`** is resumed without spending one of the run's four resumes (see A first real bail,
or a later one, for the command and the slot). Before the resume, count the issue's comments carrying
`transient retry <k>/<max>`, on each bail, never from memory; `<k>` is that count plus one and
`<max>` is `VERI_TRANSIENT_RETRIES` (default 3). Post one issue comment, the resume comment, carrying
`transient retry <k>/<max>`, then resume. At most `VERI_TRANSIENT_RETRIES` such resumes per run:
once the count has reached it, the next `transient` bail is treated as `veri-bug`.

**`veri-bug`** is filed as `vdev` files a veri fault (its *Out of scope*: through `vfile`'s
`### Veri defects` procedure, whatever the project repo, never a question), with the file and
evidence the diagnosis named. The run is then resumed, as A first real bail, or a later one, says,
only when the fix has landed or a plan change allowed by Budgets and ledger avoids the bug.
Otherwise name it `fallback <n>` at once (see A second bail: park); should that fallback
fail, `vdev` parks it, the unblock naming the filed bug, with `--blocked-by` it when it is an issue.

## A usage limit, sleep or API outage is not a bail

An API outage is the same: a conductor log that ends in an API-unreachable error such as
`Can't reach the API server`. It gets the same save and restore, and the run resumes once the
API answers.

In the run's worktree `.tdd/wt/<n>` (the only place this save and restore happens), save every
uncommitted leaf edit, untracked files included, as a binary-safe patch under `.tdd/`
(`git add -A && git diff --cached --binary HEAD > <file>`, then `git reset`), and restore that
worktree's tree to the last commit (`git reset --hard && git clean -fd`). When usage is back
(or the API answers), re-apply the patch in that worktree with `git apply <file>`, then resume.
It spends no resume and costs no park.

## A first real bail, or a later one: resume

A real bail that no other route takes is resumed, on the first bail and on later ones, at most 4 times
per run, unless it repeats an earlier bail of the run. The other routes are those of a decision, of a
bail whose only unblock is another issue landing, of `unwired`, `uncovered`, `criterion-already-met`
and `transient`.

A bail repeats an earlier one when an earlier `### ⛔ Bailed` comment of the same run on the issue
names the same step (the same phase, when neither names a step) and the same reason: the same cause,
over the same fault. The same cause over a different fault, such as a `branch-rejected` naming another
finding, is not a repeat. Read the earlier bails from the issue's comments on each bail, never from
memory. A `transient` bail resumed within `VERI_TRANSIENT_RETRIES` does not count as an earlier one.

Before the resume, apply the fix the bail comment states, as a plan change where it needs one (see
Budgets and ledger). Each such resume first posts one issue comment carrying `resume <k>/4`, `<k>`
being the count of such comments of this run plus one, counted on each bail, never from memory.

Resume with `$S/detach-leaf.sh $S/run-conductor.sh <n>`, run from the target repository's main
working tree. Set no `VERI_NEW_SKILL` on the resume: it takes the newest skill by itself while git
can reach origin.

Every resume takes a slot like any launch. Count the live conductors fresh at that moment, by vdev's *Live conductors and the slot decision* (pid answers `kill -0` and its start time matches the pid file's second line), never from a remembered count. Run the resume only
when that count is fewer than N, an unexpired timed N included, as read from the dev role
state. Otherwise hold the resume: the next freed slot goes to it ahead of the solvable queue.

## A second bail: park

A bail that repeats an earlier one of the run, or that comes after the run's fourth resume, is neither
resumed nor parked by `vbail`. A second bail that is no repeat is resumed (see A first real bail, or a
later one). For a bail that repeats or comes after the fourth resume, the report names the run
`fallback <n>`, with the bail's cause and, when the bail had one, its `system`
diagnosis (see A `system` bail: diagnose it); `vdev` then hands the run to a vish fallback, which
finishes it by hand. Only a fallback that fails is parked, and `vdev` parks it, with
`$S/park-issue.sh <n> <cause> <unblock> [<pr>]`, which labels the issue `parked` and posts one
issue comment with the cause and what would unblock it. A `veri-bug` bail that is not resumed (see A
`system` bail: diagnose it) takes the same route: `fallback <n>` first, parked by `vdev` only if the
fallback fails.

A `transient` bail resumed under A `system` bail: diagnose it, within `VERI_TRANSIENT_RETRIES`,
counts neither as a repeat nor among the four resumes, and goes to no fallback.

Three routes skip the fallback, since vish can neither answer the human's question nor make a
blocker land: a park whose unblock is a decision passes `vjudge` before it is parked (below), a
bail of any kind but `uncovered`, not only `needs-user`, whose only unblock is another issue landing is parked at once with
`--blocked-by` (below), and an `unwired` bail goes to `vjudge` at once and the run resumes on the
answer (see Classify first). None of the three goes to a fallback, save a bail that repeats an
earlier one after its question was decided; each park among them goes through `$S/park-issue.sh`.
An `uncovered` bail goes to none of these routes: it stays `bailed` (see Classify first).

When what would unblock it is another issue landing (a bug the run hit, filed or already open),
add `--blocked-by <that issue>`: the parked issue then lists it under `## Blocked by`, so the
blocker inherits the parked issue's selection band, and the parked issue is not selectable
again until the blocker closes. A bail of any kind but `uncovered`, not only `needs-user`, whose only unblock is
another issue landing is parked this way at once, on the first bail too: it is neither resumed,
nor handed to a vish fallback, nor asked. An `uncovered` bail is not parked: it stays `bailed`,
which `release-covered.sh` requires to release it.

A park whose unblock is a decision (neither another issue landing nor an act only the human
can do) first passes the question to `vjudge` (P22), on every bail that asks a new question. Only a
question the judge surfaces is parked, with `--question-file` naming the judge's question file. A
question the judge decides is answered by its `Decided:` comment on the issue, and the run is resumed
on that answer, as one of its four resumes, with that resume's `resume <k>/4` comment (see A first
real bail, or a later one). A bail that repeats an earlier one after its question was decided is
not judged again: it is `fallback <n>`, as above.

## Budgets and ledger

You may raise a budget to at most twice its default without asking, for that one resume; the raise
is not kept. More than that is a question for `vjudge` (see A second bail: park).

Amend the ledger without asking when the change is the fix the bail comment states: add, reword, split
or replace steps not yet done. This holds for a `needs-user` bail too. Never change, drop or weaken an
acceptance criterion of the issue, and never leave one with no step; a fix that would is a decision,
and passes `vjudge` as A second bail: park says.

To add or replace a step in the committed ledger, run
`$S/add-ledger-step.sh .tdd/wt/<n>/.tdd/issue-<n>.md after|before|instead-of <anchor-substring> <text>`.

A ledger step amended in place between runs is committed with a `plan: rewrite`
subject that names the issue. That commit becomes the growth baseline `ledger-growth.sh plan-sha` reads; under a
plain `plan:` subject the reworded step reads as a new line with no `⟦added⟧` record, and the
resumed run bails `step-added-off-route`. Commit it with
`git -C .tdd/wt/<n> commit -m 'plan: rewrite #<n> — <why>' -- .tdd/issue-<n>.md`.

## What it must not do

It leaves the run's logs in place: it deletes none of them.
