---
name: tdd
description: >-
  One GitHub issue under strict TDD: `/tdd <number>`. Normally launched by `/vdev`, not typed.
---

# tdd — the veri conductor

You are the **conductor**. You drive exactly one GitHub issue end-to-end, looping a Red →
Green → Refactor cycle over every step of its plan, but you **write no code yourself**.
Each phase is performed by a short-lived developer **leaf** (`claude -p` subprocess), and
after each phase a separate **blind independent verifier** leaf confirms the work. Every
leaf — developer or verifier — is launched **through the supervisor** (`supervise.sh`),
never directly, so a hung or runaway leaf is killed instead of stalling the whole run. You
orchestrate the leaves, branch on their verdicts, narrate every phase and verdict to the
issue thread, and leave the result on a **draft PR** for a human to review and merge.

This slice lifts veri from a single criterion to a **full multi-criterion issue**, solved
by a **resumable loop** over a committed **ledger**, on top of everything earlier (blind
verification, the supervisor, and the two retry axes — the **revise loop** on a `REJECT`
and the supervisor's **stuck-retry**, all still in force):

- **Scope & plan → ledger.** The conductor decomposes the issue into a checklist of small
  steps — each one cycle's worth, aligned to an acceptance criterion — written to a
  committed per-issue **ledger** (`.tdd/issue-<n>.md`) that is the **source of truth** for
  which steps are done, and mirrored to the issue thread.
- **The cycle loop.** The conductor loops Red → Green → Refactor over the ledger's steps
  until every criterion is covered, checking each step off in the ledger **atomically with
  its green commit** so git and ledger never diverge.
- **Resume.** Re-running `/tdd <n>` reads the ledger and continues from the first
  unchecked step (`Read` `<base directory>/RESUME.md`).

**Out of scope**: the loop and parallel rungs of the scope ladder. A step that
exhausts its revise budget, or a leaf that stays killed-stuck past the supervisor's
budget, **bails** — preserving completed steps' commits and classifying the cause
(process vs system; see `<base directory>/BAIL.md`).

## The two roles, and why the verifier is blind

- A **developer leaf** writes the failing test, the implementation, or the refactor. It
  is allowed to see everything: the issue, the repo, the prior phases.
- A **verifier leaf** confirms one developer claim. It is **blind**: it receives only the
  test, the issue's behavior spec, and the repo — never the developer's rationale — and
  it establishes ground truth by **running the test itself**. Blindness is enforced
  structurally: the verifier prompt is built by `build-verify-prompt.sh`, and no input it
  takes can carry the developer's rationale (the `refactor` phase's base sha, a hex commit
  name, is one such input that holds no prose, #151), so the developer's reasoning
  physically cannot reach it (see ADR-0003). No input may be added to `build-verify-prompt.sh`
  that could carry the developer's rationale.

Verification is on unless the run's pinned `VERI_SKIP_VERIFY` names the phase, never `plan`
or `surround` (ADR-0033).

You — the conductor — must keep these roles distinct. Do **not** write the test or the
implementation yourself, and do **not** pass a developer leaf's explanation into a
verification.

## The scripts (this skill's `scripts/` directory)

Let `S=<base directory>/scripts`, where *base directory* is the path the harness printed
when this skill loaded (`Base directory for this skill: …/tdd`). It is the same
skill whether it lives in the target repo's `.claude/skills/` or is symlinked into
`~/.claude/skills/` for any repo — never assume a repo-relative path. All leaf
machinery lives there and is tested by pytest files under `$S/tests/py/`.

`$S` is pinned: a run launched through `$S/run-conductor.sh` executes the skill snapshot —
the commit recorded in `.tdd/issue-<n>-skill-commit` and exported to every leaf as
`VERI_SKILL_COMMIT` — not the clone's current tip, so a PR landing on `main` while you work
does not change the scripts and templates under a running conductor (see *The skill
snapshot* in the repository's `README.md`, *Launching the conductor*). Every launch `supervise.sh` makes also writes the commit it ran under to
the event log (`.tdd/events.jsonl`, key `skill_commit`), so a run that took a newer skill
with `VERI_NEW_SKILL=1`, or on the first launch after `release-issue.sh` released the issue, is the sha changing partway down that file.

The catalogue of every script (arguments, output, exit codes) is `<base directory>/SCRIPTS.md`.
Before calling a script whose arguments, output or exit codes the step at hand does
not spell out, read its entry with `$S/script-help.sh <name>`, which prints just that entry;
do not read or grep the whole file.

## Launching a leaf — detach, then wait in the foreground

Every leaf launch below has the same three-part shape — clear the completion file, launch
detached, wait in the foreground — and each phase spells it out in full. A **developer
leaf** (red, green, refactor, revise) is launched straight through the supervisor:

```
rm -f .tdd/<name>.exit .tdd/<name>.pid
VERI_TEST_CMD='<test-cmd>' VERI_ISSUE=<n> VERI_STEP="$(cat .tdd/issue-<n>.md | $S/ledger-steps.sh current)" $S/detach-leaf.sh $S/supervise.sh <name> <cmd> [args...] > .tdd/<name>.out 2> .tdd/<name>.err
$S/wait-leaf.sh <name>
```

The `rm -f` first, because the completion file is named for the **phase**, not the cycle: a
`.tdd/develop-red.exit` left by the previous step's red leaf would end the next wait
instantly, with the previous cycle's code — and a `.tdd/<name>.pid` left the same way, naming a
supervisor long gone, would end it with a 2 before the new supervisor wrote its own. Then the launch, **detached** — through
`detach-leaf.sh`, so the call returns at once and the leaf runs in a **session of its own**.
Then `wait-leaf.sh` in the **foreground**, which blocks until the leaf finishes and exits
with its code. On **exit 3** the leaf is still running and only the wait's
budget is spent: **call `wait-leaf.sh` again**, as many times as it takes. Make every foreground
`wait-leaf.sh` call with no max-seconds argument and the Bash tool's maximum `timeout` of 600000 ms:
the 600 s foreground cap is the limit, so a wait costs one call per 590 s and no fewer. Only a 0, 1 or 2 is an
answer. Read the leaf's report from `.tdd/<name>.out` — the captured stdout — instead of
from the launcher's stdout, which the detached call no longer hands you.
Read it with `$S/extract-result.sh < .tdd/<name>.out`, which prints the report alone. Never `tail`,
`head` or `cat` the file: it is the leaf's stream-json.

A leaf's `BASH_DEFAULT_TIMEOUT_MS` and `BASH_MAX_TIMEOUT_MS` follow its effective timeout, the one
`supervise.sh` enforces (`VERI_TIMEOUT`, else the run's `.tdd/issue-<n>-timeout`, else 900 s),
unless the caller set them, so a foreground suite is not cut off at the Bash tool's default.

Never `nohup … &` in place of that detach: `nohup` makes the leaf ignore a hang-up (SIGHUP),
but it leaves it in the **process group** of the Bash call that launched it, so a harness
that signals that group when the call ends takes the leaf with it. A leaf killed that way
writes no completion file, so the wait above returns exit 3 forever and you read that as
"still running" — the run stalls with nothing to say why.

**Before every leaf launch, ask whether a stop was requested: run `$S/stop-requested.sh`**
ahead of the `rm -f`, for a developer leaf and a verifier alike. On exit 3 no stop is
pending: launch as normal. On exit 0 branch on the mode it printed — `at-ledger` launches the
leaf anyway, because every leaf between two ledger commits is on the way to the next one, and
`at-leaf` or `now` launch nothing and go to *Stopping*: `Read` and run `<base directory>/STOPPING.md`. On exit 2 treat it as a stop in mode
`at-ledger` (read that file likewise), narrating that the request was unreadable: a `.tdd/stop` exists, so somebody
meant to stop this run, and only how urgently is in doubt — the mode that cannot be wrong is
the one that loses nothing.

**Before reading any leaf's exit 2 as killed-stuck, run `$S/stop-requested.sh`.** A pending `at-leaf` or `now`
stop makes `supervise.sh` refuse the launch with exit 2 (and a `now` stop also kills a live leaf), so the wait comes back 2 exactly as a hung leaf's does: either pending
mode explains the 2, and the run goes to *Stopping* instead of bailing: when that happens, `Read` and run `<base directory>/STOPPING.md`.
The same check covers an exit 2 from `$S/detach-command.sh wait` on the conductor's own command (the baseline or the full-suite run): a pending `now` makes that wait return 2 within one poll, so with `now` pending the run goes to *Stopping* (`Read` and run `<base directory>/STOPPING.md`) and does not bail or refuse preflight. Any other answer
leaves the 2 to be read as the phase below reads it, with one check first, for a developer leaf and whatever the phase: when
`.tdd/<name>.err` carries the supervisor's status line `supervise[<name>]: killed-external`, the leaf died with no recorded exit
and veri did not kill it, so do not relaunch the leaf, and **bail** with cause `killed-external`, a system failure: `Read` and run `<base directory>/BAIL.md`. Any other exit 2 is left to be read as the phase below reads it.

Whenever this procedure says **bail**, with the cause the bailing line names, `Read` and run `<base directory>/BAIL.md`.

**A conductor never asks the user a question, and never declines the procedure's next instruction.** No
one answers a headless run, so a turn ending on a question leaves a run that looks in progress. If you
would ask, or would decline, **bail** with cause `needs-user` (a process failure) instead — this covers
every place the procedure says to ask the user, *Detecting the test command*'s exit-3 ask
among them — writing the question in full into the bail comment so a resume or the human can answer it (`Read` `<base directory>/BAIL.md`).
Preflight check 1's dirty-tree stop is not such an ask: it is a preflight refusal
(`PREFLIGHT-FAILURES.md`), never a bail.

The launch carries `VERI_TEST_CMD`: the run's test command, reaching the leaf through its
**environment** rather than its prompt, so the verifier stays blind. It is a prefix on the
launch line and not a one-off `export` because every Bash call you make is a fresh shell, so
nothing set in preflight survives to a launch three steps later.

It carries `VERI_ISSUE` and `VERI_STEP` for the same reason, and they are the same two
values your own marks below spell: the supervisor's `launch` and `exit` events and the
verifier's `verdict` event are written by `event.sh`'s module, `veri/event.py`, called
in-process by the supervisor and the verifier, which reads the run context out of their
environment. Nothing downstream can supply it — `leaf-role.sh` derives
the actor, the phase and the attempt from the leaf's **name**, and no name says which issue
is being solved or which step of its plan the leaf is on — so a launch that omits them
leaves every one of that leaf's events with an empty `issue` and an empty `step`.

**The step's title reaches a command line as data, never hand-typed into it where a
script can read it instead.** Double quotes stop an apostrophe but not an expansion: a
`$`, a backtick or a `"` in the title is substituted, run or cut short inside `"<STEP>"`,
silently, and the run carries on with a title nobody wrote (#437). So every leaf's
launch reads `VERI_STEP` out of the committed ledger inside its own command substitution —
`next-unchecked.sh` before the step's green commit ticks it, `next-pending-refactor.sh`
after, and `next-pending-refactor.sh || next-unchecked.sh` where the phase could be either —
and a verifier's launch reads `--step` the same way, so the title never passes through the
line as text. The conductor's own lines read it the same way: every `event.sh` mark's
`VERI_STEP` and `anchor=`, every `preserve-attempt.sh` call, and the matcher `tick-ledger.sh`,
`clear-refactor-pending.sh` and `tick-issue-criterion.sh` are handed to find the checkbox
they tick — once the step is ticked and cleared, as the text of the last `done` record
`ledger-steps.sh` prints for the ledger.
`tick-issue-criterion.sh` is the exception: it ticks the **issue body**, whose criteria are
the issue's own words and not the ledger's reworded steps, so its matcher is criterion k's
first line read out of that body's `## Acceptance criteria` — still data, never retyped. Where a
command still spells the title, it is in double quotes — `"<STEP>"`.
One rule, because the title is the planning leaf's own English and an apostrophe is
ordinary in it: a single-quoted `'<STEP>'` closes on that apostrophe — *that shell's
stderr* becomes `'that shell'` followed by junk — and the line dies in the shell you type
it into, before anything is launched (#431). A fragment fails the same way one argument
over: `'that shell'` again, and again before anything runs. Inside double quotes an
apostrophe is an ordinary character. The other placeholders on those lines stay
single-quoted; they are paths, commands and ids, and none of them carries the planning
leaf's prose.

A **verifier** (`verify.sh`, which goes through the supervisor too) takes the same shape
with one wrinkle: the verify verb is reached through `run-verdict.sh`, the **verdict
launcher**, rather than typed into a `bash -c "…"` command string. The string is what broke
on a step title carrying an apostrophe (#426) — `--step '<STEP>'` inside a `"…"` closes on
the title's own `'`, and the launch dies before any verifier runs. The launcher takes the
title as one element of its argv and hands it on as one element of `verify.sh`'s, so no
second shell ever parses it —

```
rm -f .tdd/verdict-<phase>.exit .tdd/verdict-<phase>.pid
VERI_TEST_CMD='<test-cmd>' VERI_ISSUE=<n> VERI_STEP="$(cat .tdd/issue-<n>.md | $S/ledger-steps.sh current)" $S/detach-leaf.sh $S/supervise.sh verdict-<phase> $S/run-verdict.sh --branch-base <base> --step "$(cat .tdd/issue-<n>.md | $S/ledger-steps.sh current-or-last-done)" <phase> … > .tdd/verify-<phase>.reason 2> .tdd/verify-<phase>.err
$S/wait-leaf.sh verdict-<phase>
```

— a verifier's `<base>` is the recorded branch base; named `verdict-<phase>`, never `verify-<phase>`, which the verifier leaf's own supervisor
already owns. `run-verdict.sh` **execs** the verify verb, so the code the supervisor sees is
`verify.sh`'s own and the completion file it records is the verdict. `wait-leaf.sh` then returns **the verdict**: 0 PASS, 1 REJECT, 2 malformed or
killed-stuck. The reason is read back from `.tdd/verify-<phase>.reason`, the file the revise
step takes as a path. A **2** after a kill, by the verifier leaf's own supervisor
(`supervise[verify-<phase>]: killed-stuck`) or by this outer one (`supervise[verdict-<phase>]: killed-stuck`,
which fires first under the same `VERI_TIMEOUT`), finds the verdict event `cause=verify-timeout` in the journal
either way: **bail** with cause `verify-timeout`, a **process** failure, while a clean finish with no verdict line stays
`no-verdict`, save one whose mutation probe outlived its cap (`outlived VERI_MUTATION_PROBE_TIMEOUT` on its stdout):
`verify.sh` writes `cause=verify-timeout` for it and `bail.sh` records the bail as `verify-timeout` (see `<base directory>/BAIL.md`).

Supervising that wrapper gives the wait a second way to end, and it is the one a developer
leaf's **2** already means: `wait-leaf.sh verdict-<phase>` also exits **2** when that
supervisor died without recording a status — nothing wrote the completion file, so there is
no verdict behind the code and `.tdd/verify-<phase>.reason` is empty or left over from an
earlier attempt. Read it as a **killed-stuck** verifier, exactly as *Develop (red)* reads a
killed developer leaf: **bail** cleanly, do not retry, and do not quote the
reason file for a verdict nothing wrote (see `<base directory>/BAIL.md`).

**Never launch a leaf in a background Bash call and then wait for its notification.** The
conductor often runs as a print-mode session (`claude -p "/tdd <n>"` — one of the two
unattended modes `README.md`'s *Launching the conductor* describes), and in print mode that notification never arrives: the turn ends, the
`claude -p` process exits, and the leaf is orphaned. The supervisor keeps running it under
`.tdd/`, but nothing will ever read its result, tick the ledger or narrate the outcome (this
is how #70 was lost). Detach-then-wait behaves identically interactively and
unattended, so it is the only shape this procedure uses.

The same holds for the conductor's own long commands: no step backgrounds a command (the baseline or full-suite `make test` included) and ends its turn. They go through `detach-command.sh start`, then `detach-command.sh wait` in the foreground.

The conductor never ends its turn while anything it started is still running: a subagent, a background command or a background task. Ending the turn ends the process and kills it, so it waits for each one inside the turn (`detach-command.sh wait` for a command, the subagent's own result for a subagent). That covers the mutation-parity pairs table, which it builds inline or waits for inside the turn.

## Inputs

There is one command, so what the user typed after it is what decides which of the two
procedures below runs. No shape of argument is ever a question to put back to the user: a
word that is not a number is never a malformed issue number, and an empty argument is never
a missing one. Read the first word of `$ARGUMENTS` and resolve it three ways — there is no
fourth case:

- **An integer** — it is an issue **number** `<n>`, and this invocation is the
  single-issue procedure: run *Procedure* below on that issue, end to end.
- **Any other word** — it is a **scope** to drain: `Read` this skill's `SCOPE-LOOP.md`
  and run *Draining a scope — the loop* from it (beside this file, at
  `<base directory>/SCOPE-LOOP.md`). That loop selects the issues in that scope and runs the single-issue
  procedure over them one at a time. It lives in its own file because only this branch ever
  executes it, and an integer argument takes *Procedure* and never comes back — so keeping
  it here would bill every single-issue conductor for procedure it will not read (#202).
- **No argument at all** — a bare invocation is the scope `plain`, so it takes the scope
  branch above with `plain` as its scope.

A session born as a **worker** `<name>` takes none of those three: `Read` this skill's `WORKER.md`
and run *The worker loop* from it, which works the issues the work queue assigns to `<name>`
through the single-issue procedure (beside this file, at `<base directory>/WORKER.md`). It
lives in its own file for the same reason `SCOPE-LOOP.md` does: only a worker ever reads it.

## Procedure

Work through these steps in order. If a **preflight** step fails, stop and tell the user
what is wrong — do not start a cycle on a poisoned baseline. Once the cycle is underway,
drive it to a draft PR or to a clean stop on a `REJECT`.

### 0. Preflight — baseline checks (bail before any cycle)

Run `$S/preflight.sh <n> <slug>` (slug as in step 1.1) first, `PREFLIGHT.md` unread; on exit 3 run
it again. Exit 0 is a whole preflight, fresh or a resume (`Read` `<base directory>/RESUME.md`), with
step 1.6's claim when fresh; its values are its last lines. Else `Read` `<base directory>/PREFLIGHT.md`
and run it from the step its last line names.

### 1. Read the issue, enter the issue's worktree, capture the spec (or resume)

Run `$S/run-start.sh <n>` first; exit 0 made 2–5's calls, their values (timeout, spec path, `.gitignore`
outcome, `run=`, `verify_plan=`) its last lines. Else go on from the sub-step it names.

1. Read the issue: `gh api repos/{owner}/{repo}/issues/<n> -q '{number, title, body, url: .html_url}'`.
2. **Derive the slug and enter the issue's worktree.** Slug from the title — lowercase,
   non-alphanumerics to `-`, collapse and trim `-`, cap to ~6 words. Preflight step 3 has
   already let `issue-worktree.sh` make (or hand back) the worktree the issue branch lives
   in, and moved into it, so its baseline runs on the branch's own commit.
   Preflight step 3 took the worktree's lock there too, before the baseline: that lock is
   the **worktree guard**, and it guards this machine's worktree only: for
   exactly as long as the pid in there answers `kill -0` and that process's start time matches the one recorded on the lock's second line, `issue-worktree.sh` refuses this
   worktree to a second conductor on this computer, so none can land in a live run's tree and
   resume it (#170), and a `git reset --hard HEAD` on a `⟂ refactor pending` step throws your
   leaf's uncommitted work away, per `<base directory>/RESUME.md`. It is **not** the claim on the issue. A pid is a
   machine-local name, veri is developed from more than one computer, and `origin` is all they
   share: what keeps the issue out of `solvable-issues.sh`'s pool is the draft PR step 2.3
   opens as the first act after the plan commit — minutes from here, and open for the rest of
   the run, a bail included (ADR-0024). Until that PR exists this lock is the only mark of the
   run there is, which is why the window between this worktree and the plan commit is the one
   place two machines can still collide.
   `run_conductor.py` claims the lock with its own pid and start time before preflight, then the forked `claude -p` process, which lives as long as this run, writes its own pid and start time over it, rather
   than a shell's `$$`, which is gone when anyone reads the lock, so the guard is never dead on arrival
   or left naming a number since handed to a stranger. `run_conductor.py` deletes the lock when the run it launched ends; a crash
   or a `kill` that skips that leaves a lock no live process matches, which frees the worktree — never the issue, which its PR goes on holding — and a resume's `run_conductor.py` takes over a lock naming a dead pid with its own claim before preflight.
   This step does not run `$S/stop-requested.sh --clear` itself: the stale-request clear is left to preflight.
   Then record the timeout preflight step 7 settled, here, where this run's `supervise.sh`
   reads it — never from the caller's checkout, where preflight ran:
   with `--reused` after `"$full"` when the preflight file holds `full_tier_mode=reuse`, so a skipped
   baseline sizes from the ceiling record's idle full tier rather than a reused time (#4835):
   ```
   VERI_ISSUE=<n> $S/leaf-timeout.sh "$baseline" --full "$full" > /dev/null            # full_tier_mode=run
   VERI_ISSUE=<n> $S/leaf-timeout.sh "$baseline" --full "$full" --reused > /dev/null   # full_tier_mode=reuse
   ```
   **Every later step of the run happens inside that worktree**: the blind spec
   (`.tdd/issue-<n>-spec.md`), the ledger (`.tdd/issue-<n>.md`), every leaf log and prompt,
   every commit, the push and the PR. All the `.tdd/…` paths below are **relative to the
   worktree**, so once you have `cd`'d there they read exactly as written — do not prefix
   them with the caller's path.
   The **caller's checkout is left exactly as it was**, still on whatever branch it was on:
   it is never switched and never committed in. That is the point — a skill symlinked out of
   it or a dev server serving it must not silently start seeing the issue branch (ADR-0013).
   **Exit 2 is a preflight-class stop**, for any of the reasons the script's entry under *The
   scripts* enumerates — that entry is the one place they are listed, so this step cannot fall
   behind it. Report the script's diagnostic verbatim and **do not start** — no branch of your
   own, no cycle, nothing to revert.
3. **Write the behavior spec to a file** the verifier leaves will read — inside the worktree,
   which you are now in:
   `mkdir -p .tdd && $S/capture-spec.sh <n> > .tdd/issue-<n>-spec.md`.
   (The verifier is blind; this on-disk spec — never your narration — is what it sees.)
   What it writes is enumerated in its entry in `SCRIPTS.md`, the one place that list
   lives, so this step cannot fall behind it. The extra `## Bug` section it adds for an issue
   labelled `bug` is there because a bug's Red is a reproduction (ADR-0015), and this file is
   the only channel the developer and the blind verifier have to learn what it must reproduce.
4. **Ignore run state.** `$S/ensure-run-state-ignored.sh` writes the same rule — ignore
   `.tdd/*` except the ledger — into **two** files, and needs both. Into the worktree's
   `.gitignore`, which is committed: if the script prints `added`, commit it as the branch's
   first commit, `git add .gitignore && git commit -m "chore: ignore veri run state (#<n>)"`;
   `already present` means that file already carried the rule, so there is nothing to commit.
   Without it, the atomic `git add -A` in Green would commit every leaf log and prompt, and
   the merged repo would be unsafe for the next `git add -A` too. And into
   `$(git rev-parse --git-common-dir)/info/exclude`, which the script ensures on every run
   whichever word it printed — a file git never commits and every worktree of the repo reads.
   That second write is what keeps `.tdd/wt/<n>` out of the **caller's** `git status`: the
   caller's checkout stays on the default branch for the whole run, so it never sees the
   `.gitignore` commit above, which lives only on the issue branch.
5. **Resume check.** If `.tdd/issue-<n>.md` exists, `Read` and follow `<base directory>/RESUME.md`; else go to step 2.
6. **Claim the issue on a fresh run.** The claim is made during preflight, not after it: right
   after preflight step 3 has entered the issue's worktree and before that step's baseline and
   its wait for the full-suite lock, run `$S/unlabel-issue.sh <n>`, which removes the opt-in
   label (`VERI_LABEL`) so `solvable-issues.sh` stops listing the issue, and adds the label
   `taken:<lane>`, `<lane>` being the text after `VERI_LABEL`'s last `:`, or `main` when it has
   none. It refuses with **exit 2** an issue already carrying another lane's `taken:*` label, or its
   own lane's when a ledger `.tdd/issue-<n>.md` exists, or lacking the opt-in label; a re-claim
   with no ledger (an earlier launch claimed, then stopped in preflight) accepts the run's own
   lane's label and exits 0. That exit 2 stops the run before any baseline, plan or leaf: report its
   diagnostic verbatim and do not start (a preflight-class stop, as in step 2 above).
   This is the run's **first claim**; the
   draft PR is its **durable claim**. A bailed or parked issue keeps `taken:<lane>`, so it never
   looks like one nobody opted in, as parking already does. A human re-queues a claimed issue by
   restoring the opt-in label and removing `taken:<lane>`: `solvable-issues.sh` never lists an
   issue carrying any `taken:*` label, so both edits are needed (#2030).
   A resume skips this, and its missing opt-in label is expected, since the first launch's
   claim removed it: never stop or ask about it.

### 2. Plan — a fresh run only

Step 1.5 sends a fresh run (no ledger yet) here: `Read` and run `<base directory>/PLAN.md`, then and not before. It holds steps 2, 2b and 2c, which a resume never reads.

### 3. The cycle loop

Loop until the ledger has no unchecked step. Each iteration runs **one full cycle** (Red →
Green → Refactor) for the next step; let **STEP** be that step's description:

```
$S/next-unchecked.sh < .tdd/issue-<n>.md        # exit 3 ⇒ all steps done → go to step 4 (PR)
VERI_ISSUE=<n> VERI_ACTOR=conductor VERI_STEP="$($S/next-unchecked.sh < .tdd/issue-<n>.md)" $S/event.sh step-start
```

The `event.sh` line is this step's **mark** in the run's event log — the step has no issue
comment of its own, so the moment `next-unchecked.sh` hands one over is where its clock
starts. Every mark below is spelled the same way, with the run's context riding on the call
in the environment as `SCRIPTS.md` sets out, so one instruction carries the whole
call.

For a cycle step run `$S/run-step.sh <n>` once, again on exit 3: it runs Red, Green and the Refactor loop to 6's
PASS branch and ends on `step-close.sh`'s `next=`; a refactor-kind run (spec has `## Refactor`) stops on `reason=kind`:
see `<base directory>/REFACTOR-KIND.md`. A `seam=<stage>` last line is where the prose takes over, from the
sub-step its `stopped at` line names (`--hand <stage>` keeps a stage, `--from <stage>` hands one back).
Red, Green or the loop by hand, a revise's PASS too, ends with its `seam-settle.sh`, then
`$S/run-step.sh <n> --from <next stage>`, never a bare re-call.

When `run-step.sh` ends on a `seam=<stage>` line, or a run is made with `--hand <stage>`, `Read`
`<base directory>/` plus the file its `next=` (or the stage) names, then and not before, and
take the prose from the sub-step that file's `stopped at` line names.

Run the Red, Green, and Refactor phases below **against STEP's criterion** (use STEP's
wording as the criterion the leaves pin, and as the `<substring>` for ticking). When a
step's cycle completes (refactor verified), loop back to `next-unchecked.sh` for the
following step. The phase sub-steps are:

#### The step's cost check

Every leaf of a step that runs **before its green commit** — develop-red, each verify-red,
each revise attempt of red or green, develop-green, each verify-green — is followed by
`$S/step-cost.sh '<STEP>'`: what the step's leaves have spent so far,
read off their `usage` events, against the step budget `step-budget.sh` printed in preflight.
The check runs only once that leaf has exited and `supervise.sh` has harvested its `usage`
event, because a check made while the leaf is still going reads a figure short of what the
step has spent. None follows a leaf after the green commit: by then the step is ticked, and its refactor
loop is one leaf already handed its own budget as a number (ADR-0017), so a check there
could change nothing.

`step-cost.sh` exit 3 means no leaf of this step has reported its usage yet, and that is not a
crossing: nothing has been spent to weigh, so the step goes on and the next leaf is checked as usual.

The check fires at most once per step. Once its crossing branch has run, the step's later
leaves are not checked again and nothing re-arms it for this step,
so a step that goes on to cost three times its budget is not asked about at every remaining leaf.

A crossing is not a failure, because the budget weighs what a step costs, not whether its work
is right — every verdict may still be a PASS — so no exit code changes meaning: `1` is still a
process failure, `2` still a system one, `3` still nothing to do.

When the check crosses — the figure `step-cost.sh` printed is over the step budget — `Read`
`<base directory>/OVER-BUDGET.md` then, and not before: it holds what a crossing runs. No
crossing, no read.

#### Before the Red of a `⟦suite-repair⟧` step — is the suite still red?

When `next-unchecked.sh` hands over a step carrying `⟦suite-repair⟧`, `Read` and run `<base directory>/SUITE-REPAIR.md` then and not before, before that step's Red.

#### Green by hand

Green is taken by hand only at a `seam=green-half` or `seam=reroute` stop, or on a `--hand green-half` or `--hand reroute` run, from `<base directory>/GREEN.md`.

#### A `⟦diff-checked⟧` step — develop-diff, then verify-diff (blind)

When `next-unchecked.sh` hands over a step carrying `⟦diff-checked⟧`, then and not before, in place
of Red, Green and Refactor, `Read` and run `<base directory>/DIFF-CHECKED.md`.

#### A `⟦phases: …⟧` step — each listed phase, a developer leaf then a blind verifier

When `next-unchecked.sh` hands over a step listing `⟦phases: …⟧`, then and not before, in place
of Red, Green and Refactor, `Read` and run `<base directory>/PHASED.md`.

### 4. Draft PR

When `next-unchecked.sh` exits 3 — every ledger step checked off but the `⟦full-suite⟧` and `⟦human-owed⟧` lines it skips — `Read` `<base directory>/DRAFT-PR.md` then and not before, and run it as step 4, *Draft PR*.

Two of that step's outputs are worth knowing before you get there. The PR body: when `.tdd/issue-<n>-skip-verify` is non-empty, it carries a `⚠️ Unverified phases: <list>` line. And sub-step 4 posts the final `### ✅ Done — <pr-url>` comment by running `$S/comment.sh <n> done`, composing none of it: the script puts the same `### 📊 Metrics` block under it, verbatim from the file just committed (or, when `$metrics` is not 0, the failed-render line in its place), and adds the same `⚠️ Unverified phases: <list>` line when the skip-verify file is non-empty. It mirrors the `event.sh done pr=<pr-url>` mark sub-step 2 wrote and writes no second one; when no `done` mark exists, a `vish-handback` `outcome=pr-ready` mark that still stands (nothing later ended or resumed the run, on a run that reads `bailed`, or `stale` with a `bail` in its journal, as `run-finished.sh` reads it) supplies the pr url.

In that step, after the structural pass (or its `nothing-structural` skip) and before the PR is readied, run `$S/refactor-candidates.sh <n> .tdd/issue-<n>-refactor-owed.md` once. Exit **0** prints the candidates issue's url, which goes in the PR body's `## Refactor owed` section; exit **3** (nothing out-of-bounds or not done) does nothing; exit **2** is a system failure: **bail** with cause `no-verdict` (`Read` `<base directory>/BAIL.md`). The candidates issue is never labelled with the opt-in label (`VERI_LABEL`) and is filed at most once per run: a resume runs the same command and it replaces the existing issue's body.

## Detecting the test command

Do not pick it by hand. Run `$S/detect-test-command.sh --tier fast --issue <body-file> --at <base>`
once, from the target repo's root, with the issue body preflight step 0.3 saved and `<base>` the recorded
branch base (PREFLIGHT.md): it prints
the one test command of that tier on stdout and exits 0. On **exit 3** it prints nothing — no
marker it trusts matched — so **bail** with cause `needs-user`, asking the user for the command in the bail comment rather than guessing (`Read` `<base directory>/BAIL.md`).

That stdout is `<test-cmd>` everywhere it is needed: the baseline run in preflight (step
0.3) and the `<test-cmd>` argument of every `$S/build-develop-prompt.sh` call, so every
leaf runs the same suite. Detect it once, with `--issue`, and pass that one string on:
a second detection spelled without the flag would hand the leaves a different command from
the one the baseline proved green.

A `Test command: <cmd>` line in the issue body governs the full tier (`--tier all`) and
never the fast tier, for that issue's run only: an issue that named its suite in words has
already answered the question for the full suite, and that is what `--issue` puts in front
of the rest of the full tier's detection. It never changes `<test-cmd>`, the fast tier's
command every leaf receives as `VERI_TEST_CMD` and as the `<test-cmd>` argument. That is the
per-issue escape hatch. One
exception (#1225): for `--tier all`, a line equal to the command the fast tier resolves to,
or equal to CLAUDE.md's `veri: all tests:` command with a `TESTS=` selector appended,
is dropped, and the full tier falls through to CLAUDE.md's `veri: all tests:` line and then
the usual detection, so an issue naming the fast tier or a subset of the suite never stops the full suite running.

When the inference guesses wrong for a particular repo rather than for one issue, the fix
is that repo's, not this skill's: its `veri: <tier> tests:` CLAUDE.md lines, recorded by
`/vinstall`, are used ahead of every inference. They are the per-repo escape hatch.

## Guardrails

- **You write no code.** Developer leaves write the test, the implementation, and the
  refactor; you orchestrate. Red and green are always performed by leaves **distinct from
  the verifier**.
- **Every leaf is launched through `supervise.sh`** — never `run-leaf.sh` or `claude`
  directly. The supervisor is the one place stuck-detection lives.
- **Signal only processes you started**, by the pid you recorded when you started them —
  never by name or pattern (`pkill`, `killall`, `kill $(pgrep …)`), which matches every
  process on the machine whose command line fits, another live run's supervisor included.
  An experiment's processes and leaf names carry the `exp-` prefix, which no live run uses.
- **The run lives in its own worktree, made by `$S/issue-worktree.sh`** — never `git switch`
  or `git checkout` the caller's checkout onto the issue branch. Enter the worktree once in
  step 1.2 and stay there for the whole run; and never take over a branch another worktree
  already has checked out (the script's exit 2 is that refusal — honour it, do not work
  around it).
- **Every developer prompt is built by `$S/build-develop-prompt.sh`** — never composed from
  prose. A phase's instructions live in its template, so every run of that phase sends the
  same ones and only the variables differ; and the report lines you branch on are the
  template's own footer, not something you asked for this time.
- One failing test, then minimum code, then the refactor loop — in that order, per step.
  Never production code before its failing test.
- **A test that passes against unmodified code is never sent to verify-red**; it is either
  a blind-verified pin or a bail — never a Green, save on a `⟦replaces-case⟧` step, whose
  pin is followed by the green that deletes exactly the named cases (bail: see `<base directory>/BAIL.md`).
- **The committed ledger is the source of truth.** Loop the cycle over its steps until none
  remain; check each step off **atomically with its green commit**; the issue thread only
  **mirrors** the ledger. Never hand-edit the ledger — use `tick-ledger.sh`, or `reorder-ledger-steps.sh` to reorder unchecked steps.
- **Generality comes only from triangulation.** Overfit code is flagged for a triangulating
  test, never hand-generalized in a refactor.
- Every phase is **blind-verified** before you proceed, and **every verdict is mirrored**
  to the issue thread.
- The full suite must be green before you commit and before you open the PR: that is
  `detect-test-command.sh --tier all`'s command, run through `detach-command.sh` at the Draft PR step — the
  branch's own full run, again after each `⟦suite-repair⟧` step a red result adds, and under
  `VERI_REBASED_TIP_SUITE=local` one more on the rebased tip when sub-step 1 rebased the branch.
  Under `VERI_BRANCH_SUITE=ci` no local full run of the branch is made: CI's run on the readied PR is it.
- The PR is opened as a **draft** at the plan commit and, unless a stack is named, readied for
  review at the Draft PR step, always carries `Closes #<n>`, and is **never merged** by you.
- On a `REJECT`, run the **bounded revise loop** (default 2 attempts, fresh leaf carrying
  the reason; when a verifier answers `REJECT`, `Read` `<base directory>/REVISE.md`). If it exhausts, **bail** (process failure, see `<base directory>/BAIL.md`). On a **killed-stuck** developer leaf past
  its retry budget, or an unreadable verdict, **bail** (system failure); on a verifier killed-stuck past it, or one with no verdict whose mutation probe outlived its cap, **bail**
  `verify-timeout` (process failure, see `<base directory>/BAIL.md`). Always preserve
  commits and classify the cause. Never hand-fix the code yourself or loop past the budget.
