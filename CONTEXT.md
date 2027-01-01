# veri

A Claude Code skill suite that solves GitHub issues by strict TDD/XP discipline.
A conductor drives one issue at a time through Red → Green → Refactor cycles,
spawning supervised `claude -p` leaf subprocesses, with independent agents
verifying that each test genuinely fails and genuinely passes. The name comes from
that blind independent verification — the core that sets veri apart from the
reference suite it grew out of.

## Language

**Conductor**:
The orchestrator that drives one GitHub issue end-to-end — sizing it, planning it,
and running its TDD cycles by launching leaves. One conductor per issue.
_Avoid_: orchestrator (ok as a gloss), driver, runner

**Leaf**:
A single `claude -p` subprocess that performs exactly one step (e.g. write the failing
test, implement, refactor) and then returns. Leaves never persist across steps.
_Avoid_: subtask, worker, job

**Supervisor**:
The helper script every leaf is launched through. It watches the leaf's heartbeat
(progress-log activity) and a hard timeout, and kills + retries/escalates a leaf that
hangs or goes silent. No leaf is ever launched directly.
_Avoid_: monitor, watchdog (watchdog ok as a gloss)

**Independent Verifier**:
A leaf whose sole job is to confirm a claim made by a *different* leaf — that a test
genuinely fails for the right reason, or genuinely passes — without having authored the
test or the code. It is **blind** (given only the test, the issue spec, and the repo —
never the author's rationale) and establishes ground truth itself by **running the test**.
_Avoid_: checker, reviewer, validator

**Verdict**:
A verifier's structured output: `PASS` or `REJECT` plus a reason. The conductor branches
on the verdict; a `REJECT` carries the reason that feeds the revision.
_Avoid_: result, status

**Heartbeat**:
The signal the supervisor uses to tell "slow but working" from "hung" — activity on the
leaf's progress log within a window.
_Avoid_: ping, pulse

**Issue thread**:
The GitHub issue's comment stream, used as the framework's observability channel — the
conductor posts the plan, per-cycle outcomes, and the final result/bail there. It is the
canonical human-facing record of a run.
_Avoid_: log, comments (as the canonical record)

**Attempt budget**:
The capped number of revise attempts the conductor will make against a `REJECT` verdict
(default 2) before bailing the issue and escalating. Distinct from the supervisor's
stuck-retry budget.
_Avoid_: retries (unqualified)

**Plan**:
The conductor's decomposition of an issue into a checklist of small steps, each a single
TDD cycle's worth and aligned to an acceptance criterion. It is looped to completion.
Sizing is surfaced here, not enforced as a gate.
_Avoid_: TODO list, backlog

**Ledger**:
The local, committed file (one per issue) that holds the plan as a checkbox list and is
the **source of truth** for which steps are done. Committed atomically with each cycle's
code; the issue thread mirrors it. A step's green commit ticks it and marks it
`⟂ refactor pending` in the same write, and that mark comes off only when the step's
verify-refactor passes — so a tick alone says green, not tidied. Resume reads the ledger
for the next unchecked step.
_Avoid_: TODO.md (it generalizes that), state file

**Acceptance criterion**:
A condition from the issue that must hold for the issue to be considered done. The plan's
steps map to criteria; the conductor loops until all are covered.
_Avoid_: requirement, spec (unqualified)

**Issue branch**:
The per-issue git branch (`tdd/<issue>-slug`) all of an issue's commits land on. It lives in
its own **worktree** at `.tdd/wt/<issue>`, made by `issue-worktree.sh` and cut from the
default branch, and the whole run happens in there — so the **caller's checkout** is never
switched onto it and two conductors never collide. On completion the branch is pushed and a
draft PR (`Closes #<n>`) is opened for human review.
_Avoid_: feature branch (ok as a gloss)

**Worktree**:
A linked git working directory — a second checkout sharing the one `.git` object store —
that an issue branch lives in, at `.tdd/wt/<issue>` inside the target repo. One per issue,
created (or, idempotently, handed back) by `issue-worktree.sh` and removed by its
`--remove <n>` once the PR merges; removal refuses a worktree with uncommitted changes. A
branch already checked out in another worktree is never taken over — another conductor owns
that run.
_Avoid_: workspace, sandbox, clone (it is not one — the object store is shared)

**Caller's checkout**:
The working directory `/tdd` was invoked from. The conductor reads the issue and the
default branch there and then moves into the issue's worktree; it is never switched, never
committed in, and never left changed by a run. Anything reading that directory — a skill
symlinked out of it, a dev server serving it — therefore keeps seeing what it saw before.
_Avoid_: primary clone (ok as a gloss — it usually is that, but need not be), host repo

**Cycle**:
One Red→Green→Refactor pass over a single plan step. Structure: red (developer writes one
failing test) → verify-red (blind) → green (developer writes minimum impl) → verify-green
(blind) → green commit → refactor (one refactor leaf for the whole step: it applies the
touched files' structural candidates up to `VERI_REFACTOR_BUDGET`, suite-gated, and commits
each transform itself, after which the conductor checks what it left) → verify-refactor
(blind, once). ADR-0017 records that shape; it supersedes ADR-0010.
_Avoid_: iteration, round

**Triangulation**:
Forcing a general implementation by adding successive failing tests for further cases,
rather than hand-writing generality. The only sanctioned route to general code here.
_Avoid_: parameterization (unqualified)

**Bail**:
The conductor's terminal stop on an issue it cannot complete. It preserves completed
commits, pushes the branch, posts a diagnostic comment that classifies the cause as a
**system failure** (plumbing broke) or a **process failure** (methodology spoke), and
opens no PR. Re-running resumes from the ledger.
_Avoid_: abort, fail (unqualified)

**Deviation**:
A whitelisted rule's refusal the adjudicator waived for one step, instead of the **bail** it
would have caused. It is recorded as a `deviated` event and an unticked ⟦human-owed⟧ ledger
line, and `/vmerge` reviews it before the merge.
_Avoid_: exception, override, waiver (unqualified)

**Pin**:
A step whose criterion already holds: earlier work already satisfies it. It is ticked when a
blind verifier, **verify-pin**, judges that named existing tests cover the criterion (the
developer leaf reports `HOLDS`, writes no file, and the step is ticked ` ⟂ retired already holds`),
or the leaf writes one new test that passes at once against the unmodified code (`PASSES`), which
verify-pin judges only for coverage of the criterion, that it passes now and its quality, never for
failing first. On a plain step (a `⟦replaces-case⟧`, `⟦ci-repair⟧`, `⟦replacement⟧` or
`⟦branch-repair⟧` step is not one) that test is discarded once verify-pin has judged it, never
committed, and the step is retired: ticked ` ⟂ retired already holds`, the PASS standing as the
proof that the criterion holds. The one exception: the first time a step's discarded test
failed at the branch base, the step stays open behind an `⟦early-code⟧` step, which deletes the
**early code**, if there is any. No mutation is applied and no failure at the base is demanded; Green and
Refactor are skipped. An added test that is redundant, an existing case already making its check,
is rejected: the step names that case and adds no test.
_Avoid_: skip, no-op step

**Early code**:
Code a run wrote ahead of its test: the test passes at once, yet fails at the branch base, and
every other existing test stays green without the code. Code another test needs is not early. The
first time a plain step's discarded test failed at the branch base, whether or not another test
needs the code, one `⟦early-code⟧ ⟦diff-checked⟧` step is inserted before that step, which stays
open. The inserted step deletes the early code and adds no test, or commits nothing when there is
none; then the open step runs its Red again, so deleted code is written test first. A step gets at
most one: a test that passes again is discarded and its step retired.
_Avoid_: dead code, extra code (that is code no test pins, which `verify-branch` rejects)

**Dependency marker**:
A reference to another issue under a GitHub issue's `## Blocked by` heading, declaring
that it depends on that issue. An issue is unblocked once every issue named there is
closed; a section reading `None.` names none. The dependency graph is the **ordering**
signal for automated issue selection — what may go next — while the `ready-for-agent`
label is the **eligibility** signal, the human's explicit opt-in.
_Avoid_: blocker (ok as a gloss), prerequisite

**Solvable**:
The property that makes an issue veri's to take right now: it is open, carries the opt-in
label, every issue under its `## Blocked by` heading is closed, and nobody has claimed it.
All four hold at once or the issue is not solvable. The claim is an open pull request saying
`Closes #<n>` — the one mark of a run every machine can see, since veri is developed from more
than one computer and `origin` is all they share. The conductor opens that draft PR as the
first act after its plan commit, so it stands for the whole run rather than for its last
minutes, and a bailed run leaves it open: the issue stays claimed until the bail is settled, by
a resume or a park. `release-issue.sh` hands a parked or bailed issue back, restoring the opt-in
label: from then its own draft PR, on `tdd/<n>-…`, claims nothing, and the resume continues it,
re-claiming the issue; once readied, not a draft, that PR claims it again (ADR-0036). The lock `.tdd/wt/<n>/.tdd/conductor.pid` is not a second claim but the
worktree **guard**, and only on the one machine that wrote it: while the pid in there still
answers `kill -0`, no second conductor there may enter that live worktree and `git reset
--hard` the running leaf's uncommitted work away (#170). A pid is meaningless on any other
computer, so a lock nobody answers for frees the *worktree* and never the *issue*. ADR-0024
records the division of labour and the three claims rejected for it. Solvable is
therefore relative to *one* label: `VERI_LABEL` names it and `ready-for-agent` is only the
default, so the same issue can be solvable for one loop and invisible to another. That is
the intended use — **one label per loop** when more than one loop runs against a repository,
partitioning the backlog into disjoint pools rather than having both take the lowest number
off one list. The print order — `priority` bugs, then `priority`, then `bug`, then the rest — runs over the set the
four conditions leave and never enlarges it: a `priority` or `bug` issue, or a blocker of one, that is blocked,
claimed or not carrying the opt-in label is still not printed, because a band says *sooner*
and only `VERI_LABEL` says *at all*.
_Avoid_: eligible, ready, available, unblocked (that is only one of the four)

**Selection layer**:
The part of veri that decides *which* issue is next, and the only part that changes per
rung of the scope ladder. Everything below it — conductor, leaves, supervisor, blind
verification, ledger — is identical at every rung. At rung 2 it is `solvable-issues.sh`,
which prints the solvable numbers of one scope in four bands — the `bug`s labelled
`priority` first, then the other issues labelled `priority`, then the `bug`s, then the rest, each band ascending by number (exit 3 when
there are none). A bug labelled `low-risk` counts as the rest, and `priority` outranks
`low-risk`. An issue that blocks a `priority` issue inherits that issue's band,
transitively, and takes the better of its own band and the inherited one. `VERI_PRIORITY_LABEL` names the `priority` label.
_Avoid_: scheduler, picker, queue

**In flight**:
A conductor one `parallel-conductors.sh` invocation launched and has not yet seen finish.
The set is local to one invocation: it lives in the launcher's own memory, is subtracted
from what `solvable-issues.sh` prints before each launch, and nothing outside the invocation
can read it. Two launchers on one label still collide — each sees only its own — which is
why the answer stays one label per launcher; across machines the claim is the draft PR
(ADR-0024), not this set. ADR-0025 records why it is not written anywhere.
_Avoid_: running (a leaf runs too), claimed (a claim is the PR)

**Scope**:
The pool one `/tdd <scope>` invocation drains: the issues carrying that scope's opt-in
label. `plain` is the default scope and is the bare `ready-for-agent` label; any other
scope is `ready-for-agent:<scope>`. One scope per loop — two loops on one scope collide.
_Avoid_: pool, queue, label (as the user-facing name)

**Worker**:
A named, long-lived session that drains its own items of the work queue one at a time —
`next`, `start`, run the conductor, then `done` or `park` — until `next` finds nothing
launchable. It keeps the judgement calls (merging, reading a bail); the queue's state
changes are `workqueue.sh`'s. The loop it follows is `skills/tdd/WORKER.md`.
_Avoid_: thread (ok as a gloss), leaf, actor

**Work queue**:
The file `.tdd/workqueue` in the main working tree, written only by `workqueue.sh`, that
assigns issues to workers in order and records what became of each: one line per item,
`<worker>	<issue>	<state>	<detail>`, with `state` one of `queued`, `running`, `merged`,
`parked`, `skipped`. Lines are never deleted, so it is also the record of what each worker
did, and no issue is `queued` or `running` for two workers at once. Local to one machine,
like the conductor's pid lock; it does not decide what is assigned — that is the selection
layer's job.
_Avoid_: handoff, backlog, scope (a scope is a label's pool, not an assignment)

**Bug**:
A kind of issue, marked by the `bug` label, reporting behaviour the code has and should
not: what happened, what was expected, and how to get there. A scope's bugs are taken
before any of its other issues, and a bug's Red is a **reproduction**.
_Avoid_: defect, hotfix, regression (for the issue — that is the test's word)

**Reproduction**:
The Red of a bug: one test that encodes the expected behaviour and fails on the current
code **for the reported reason** — not for a missing symbol or a typo, which the blind
verifier rejects. Once Green it stays as the bug's regression test.
_Avoid_: repro (ok as a gloss), failing test (unqualified)

**Actor**:
One of the three things that act in a run: the conductor, a developer leaf, a verifier
leaf. The scripts the conductor runs are not actors; what they do is recorded as the
conductor's events.
_Avoid_: agent (ok as a gloss), worker, process

**Event log**:
The per-run, append-only record of what each actor did and when: every leaf launch, exit
and verdict with its wall time, turns, tokens and cost, and the conductor's step, pin, bail
and completion marks. It is what every viewer and every metric reads. It is not the human
record — that stays the issue thread.
_Avoid_: trace, telemetry, audit log

**Attempt**:
One leaf launch in service of a phase. A step's attempts are its first leaf plus every
revise after a `REJECT` and every stuck retry.
_Avoid_: try, iteration, retry (unqualified — that is the supervisor's word)

**Rework**:
The time and cost of the attempts judged `REJECT` that were not lost, whether or not the
journal has the step's `step-done` line, counted per phase. An attempt number used again by a
later launch of the conductor is another attempt.
_Avoid_: waste, retries

**Waste**:
The time and cost of the lost attempts, whether or not the step was finished later. An attempt
of `red` (or a `red-…` phase), `pin` or `green` is lost when a launch of the conductor ends, by
a `bail`, by a `stop` or by dying, and its step has had no `green` or `pin` `PASS`, nor a
`verify-green-skipped` or `verify-pin-skipped` line, since that attempt. No other phase's
attempt is ever lost.
_Avoid_: rework, loss, cost (unqualified)

**Metrics**:
The per-issue summary computed from the event log: attempts, verdicts, kills, rework and
waste per phase and per step; wall time, tokens and cost per step and in total; steps done
of planned. Committed beside the ledger and posted with the run's final comment. A scope's
metrics are the sum over its issues' and are never committed.
_Avoid_: stats, telemetry, report

**Entry point**:
A place veri is invoked from by name: a script invocation in `SKILL.md`, a Makefile target,
or a git hook. Its command-line contract is fixed, so a refactor keeps it byte-identical and
moves what is behind it. Functionality reachable from no entry point is dead. ADR-0026.
_Avoid_: main, public API

**Contract case**:
A test case that drives a script only through its command-line contract — arguments,
stdin, environment, stdout, stderr, exit code, files written. It survives a port to
another language unchanged, and proves the port. ADR-0027.
_Avoid_: integration test (unqualified)

**Implementation case**:
A bash test case, in any suite, that sources a script or a `lib/` file it uses, stubs a
function inside one, or asserts on the script's source text or on which bash library it
sources — so it is bound to that script's bash implementation and cannot survive its port; it
is the bash port's term. It is defined by what it asserts about, not by the suite it lives in.
ADR-0027 replaced each, during the bash port, with a pytest case asserting the same behaviour,
in its own commit before the port, planned as a **replaces-case step**.
_Avoid_: unit test (unqualified)

**Replaces-case step**:
A ledger step marked `⟦replaces-case⟧`, whose text names a test file's path, a pytest file
included, and the case or cases it replaces by exact name; the named case need not be an
**implementation case**. It licenses deleting exactly those cases, and only together with a
pytest case asserting the same behaviour; its Red is that pytest case failing against the code
before the change. ADR-0027.
_Avoid_: deletion step

**Test-case reader**:
The one module, `case_reader.py`, that decides whether a path is a test file (a path under a
directory named `test`, `tests`, `__tests__` or `e2e`, or whose name ends in `_tests`; and
`test_*.py`, `*_test.py`, `*_test.go`, JS `.test`/`.spec` files, wherever they sit) and cuts a
test source into its cases. No other veri module holds either answer; one that needs it asks this one.
In veri's own tree (one holding `skills/tdd/scripts/tests/py`), a path starting `skills/tdd/scripts/tests/leg/`, the
pytest leg `make test` runs to decide a suite passed, or `skills/tdd/scripts/veri/`, the scripts' Python package (#4846), is production, not a test file; any other repository's
`test`, `tests`, `__tests__`, `e2e` and `*_tests` directories stay test files (#4262).
PRD 017.1.
_Avoid_: test parser, case finder

**Region**:
Code a legacy step names, as a file and a symbol or line range, which no test covers and which
is treated as opaque: it is surrounded with tests, then replaced in the same run by a
**replacement component**, and deleted; the `⟦retire-pins⟧` step then deletes its **pins**, a
hand-filed `legacy` issue's included, since a pin is a test written after its code. A use a caller
makes of the component that nobody else notices is built again test first. PRDs 031 and 063.
_Avoid_: legacy code (unqualified), hotspot

**Seam**:
A command or callable a test can drive from outside a **region** without editing it: an
entry-point CLI, an exported function, an HTTP handler. The plan step names it; veri detects
none per language. The **pins** drive the region through it until the region is replaced, in the
same run, and the `⟦retire-pins⟧` step deletes every one, a hand-filed `legacy` issue's included,
since a pin is a test written after its code. PRDs 031 and 063.
_Avoid_: hook, entry point (unqualified)

**Characterization test**:
A black-box case a legacy step writes around a **region**, driving it only through its **seam**
and pinning what the unmodified code does; these cases are the region's **pins**. It is in the
slow tier and judged by verify-surround. A pin is temporary, a hand-filed `legacy` issue's
included: the region is replaced in the same run, and the `⟦retire-pins⟧` step of its
**replacement group** deletes every pin, since a pin is a test written after its code. A use a moved
caller makes of the **replacement component** that nobody notices once the pins are gone is run once
more against the test files naming the caller that were not run yet; each one still unnoticed adds two
steps, which break it and build it again test first. PRDs 031 and 063.
_Avoid_: scaffolding test

**Replacement group**:
The steps a plan writes for one **region**, in this order: a `⟦phases: seam,surround⟧` step, one
or more `⟦replacement⟧` Red/Green steps, a `⟦phases: migrate, contract-b⟧` step that moves the
callers and deletes the region, and a `⟦retire-pins⟧ ⟦diff-checked⟧` step that deletes the
**pins**, every one, since a pin is a test written after its code. That step also breaks each use a
moved caller makes of the component. A break nobody notices is run once more against the test files
naming the caller that were not run yet, and each one still unnoticed adds two steps to the plan: a
`⟦diff-checked⟧` step that applies the break and a `⟦replacement⟧` step that builds the old behaviour
again. `skills/tdd/LEGACY.md`, PRD 063.
_Avoid_: legacy plan

**Legacy function**:
An existing function the plan will move, reshape or edit that no test was seen to watch: none of the
breaks tried on it, up to three, turned a test red. `legacy-functions.sh` records it before the
first cycle, and the plan must give it a **replacement group** with the function as its **region**.
PRD 063.
_Avoid_: legacy code (unqualified), untested function

**Replacement component**:
The new code, created using TDD beside a **region**, that takes the region's place in the same
run: every case of it is seen failing before the code that passes it exists, and it keeps the old
code's behaviour, odd behaviour included. PRD 063.
_Avoid_: rewrite, port

**Rebuild pair**:
Two steps that build one behaviour of a **replacement component** again: a `⟦diff-checked⟧` step
that removes its code, then a `⟦replacement⟧` step that builds it, so no case is added for code
as it stands. `replacement-proof.sh` appends one per surviving break, in a single round per
**replacement group**. PRD 063.
_Avoid_: repair pair

**Extra-code step**:
The one `⟦diff-checked⟧ ⟦branch-repair⟧` step `verify-branch` appends for a REJECT with
`UNPINNED:` lines, naming every such behaviour. Its leaf deletes the code of each and answers one
`NEEDED: <behaviour> | <why>` or `NOT_NEEDED: <behaviour> | <why>` line apiece. Where taking one
out would need added code to put back what the branch base did, the leaf leaves that code and adds
one more `NEEDED:` line, for that behaviour of the branch base, which the step does not name. Each
`NEEDED:` behaviour, that one included, becomes a red/green `⟦branch-repair⟧` step, whose case may
not pass before its code is written; each `NOT_NEEDED:` one is listed in the pull request under
`## Extra code this run removed`. The developer's and the verifier's prompt of the step list the
behaviours the run has already removed, without their reasons.
_Avoid_: pin step

## Scope ladder

The framework grows in three rungs, each wrapping the previous — never a rewrite. Issue
selection changes per rung; everything below the selection layer stays the same:

1. **Single issue** — the human names the one issue to solve (`/tdd <number>`). XP:
   point it at exactly one, no automated selection yet.
2. **Loop** — `/tdd [<scope>]` runs the single-issue conductor across the *solvable* issues
   of one scope,
   one after another, recomputing the solvable set after every issue rather than walking a
   list captured once. The first bail stops the loop unless told otherwise. It adds no
   failure mode of its own: every outcome is one of rung 1's.
3. **Parallel** — run several issue-conductors at once over the solvable set, respecting
   the dependency graph, solving issues concurrently. `parallel-conductors.sh` is its
   selection layer, and `/tdd <scope>` runs it when `VERI_PARALLEL` is above 1: rung 2's
   loop, keeping up to that many supervised print-mode conductors **in flight** and
   re-selecting after each one finishes. ADR-0025 records the design.
