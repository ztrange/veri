## Already satisfied — the pin

A step whose criterion **earlier work already satisfies** has no failing test to write: the
behaviour exists, and the step is an **outcome**, not a failure. Such an already-holding step
takes one of two forms. Either the Red leaf names the existing tests that cover the criterion
(`AGAINST_UNMODIFIED: HOLDS`, with `COVERING_TESTS: <id> | <id>…`, the ids separated by ` | `) and writes nothing, or no existing
test covers it and the leaf adds one test that passes against the unmodified code
(`AGAINST_UNMODIFIED: PASSES`). On a plain step that added test is discarded once verify-pin has judged it,
never committed. `HOLDS` owes no fail-at-base. A plain step's `PASSES` test reaches
verify-pin after `$S/fails-at-base.sh`, whatever it answered; when the step is retired, its comment says whether the code it tests
was there before the run, was written by this run, or could not be told. Neither form owes a mutation: no production code is
broken to watch the test go red. You reach this section from
Red, which ran `$S/holds-step.sh` on `HOLDS` and then `$S/verify.sh pin …` in place of verify-red, with the
`COVERING_TESTS:` ids on `HOLDS` and the step's `TARGET_TEST` on `PASSES`. The verify-pin verdict replaces the
`### 🔴 Red` / `### 🔎 verify-red` comment pair, the comments `$S/comment.sh <n> red` and
`$S/comment.sh <n> verify-red` would otherwise post.

verify-pin judges only that the named tests pass now and cover the criterion, and their quality: it runs
no probe and applies no mutation, so when a plain step's `PASSES` test is discarded, no test and no other file
but the ledger is committed (with its `-added.md` record, when an early-code step is inserted).

**Switched off:** with `pin` listed in `.tdd/issue-<n>-skip-verify`, no verify-pin launches on any
step — not on Red's `PASSES` or `HOLDS`, not as a
revised red's re-verify. Record `VERI_ISSUE=<n> VERI_ACTOR=conductor VERI_STEP="$($S/next-unchecked.sh < .tdd/issue-<n>.md)" $S/event.sh verify-pin-skipped reason=switched-off`,
write `skipped` to `.tdd/verdict-pin.exit`, and take the PASS branch below as on exit 0: a plain step's
`PASSES` test is discarded there as after a PASS, never committed, and a `⟦replaces-case⟧` step takes the
deletion path. On `HOLDS`, first write `verify-pin SKIPPED (switched off)` to `.tdd/verify-pin.reason`,
the non-empty reason file the tick needs; the tick then rests on `$S/holds-step.sh` exit 0 and on
`$S/tick-ledger.sh --already-holds`, which runs each named case again. A retired
step's mirror comment (`$S/comment.sh <n> retire`) carries `verify-pin — SKIPPED (switched off)` where it would
carry the verifier's reason, as the `### 📌 Already satisfied — <STEP>` mirror comment
(`$S/comment.sh <n> pin`) does.

A `⟦replaces-case⟧` step whose Red reports `AGAINST_UNMODIFIED: PASSES` is verified by the
reduced verify-pin like any other `PASSES` step, then takes a different path after it,
because deleting the named bash cases is still owed.
A `⟦replaces-case⟧` step skips verify-red, so on that verify-pin PASS first run
`$S/tests-frozen.sh record --step "$($S/next-unchecked.sh < .tdd/issue-<n>.md)" <test-path>` to record its replacement
cases before the deletion green checks them; tests-frozen exit 2 is a bail. Then commit nothing yet,
and launch a green leaf exactly as *Green* does, whose only change
is deleting exactly the named cases. By now the unreplaced-cases check from *Red* has
bailed with cause=unreplaced-cases only on a second exit 1 after its one correction leaf, or on exit 2. After the
deletion green, run `$S/replaces-case-survivors.sh "<step text>"` before that verify-green launches;
on exit 1 relaunch the green leaf naming the survivors, as *Green* does, record the relaunch as an
event (`$S/event.sh`), and launch no verifier on that green. Each relaunch spends one `REVISE_BUDGET`
attempt, and when it is spent the run bails with `cause=revise-exhausted`. Judge it by the replaces-case verify-green, whose PASS
is accepted only once `$S/mutation-parity.sh <pairs-table>` on that step's pairs table
exits **0**, as on *Green*'s verify, then commit the pytest cases, the deletion
and the ticked ledger in one tick-and-commit, as *Green*'s PASS does.
That tick carries `--refactor-pending`, so the ` ⟂ refactor pending` mark follows the
deletion green and the Refactor phase runs on the step as after any Green.
Every other step takes the verdict as follows:

- **PASS (exit 0) — on a `⟦replaces-case⟧` step, take the deletion path above instead.**
  **On `HOLDS`** retire the step, with no commit of a test: tick it with
  `$S/tick-ledger.sh --already-holds .tdd/verify-pin.reason --case '<id>' .tdd/issue-<n>.md "$($S/next-unchecked.sh < .tdd/issue-<n>.md)"`,
  one `--case` per `COVERING_TESTS:` id, each id one quoted shell word so its spaces stay in it, which marks it ` ⟂ retired already holds`, and commit that
  ticked ledger alone.
  **On a plain step's `PASSES`** `$S/discard-passing.sh <n>` removes the added test from the tree, then takes one of two
  branches. `$S/red-half.sh` has already run it when it stops on its `verify-pin PASS:` or
  `verify-pin PASS, early-code step inserted:` line; run it yourself only after a Red by hand. On a nonzero exit
  from your own run, bail as a system failure (`<base directory>/BAIL.md`).
  - **Early-code step inserted:** when `$S/fails-at-base.sh` exited 0 and the ledger holds no `⟦early-code⟧` step for
    this step yet, it inserts one `⟦early-code⟧ ⟦diff-checked⟧` step before the open step, in one `plan:` commit, and
    retires nothing. The open step stays unticked. Post no retire comment, tick no criterion and record no `step-done`
    event; only the stop check below runs. Then loop back to the top of **step 3** for the inserted step, after which
    the open step runs its Red again.
  - **Otherwise** it ticks the step ` ⟂ retired already holds` in a commit of the ledger alone.

  Then **mirror** a retired step, from either form, before any stop is asked for: post
  `$S/comment.sh <n> retire`, which on `PASSES` names the discarded test, ask whether the step's criterion is finished
  (`$S/criterion-finished.sh <k> < .tdd/issue-<n>.md`) and on exit **0** tick it in the
  **issue body** (`$S/tick-issue-criterion.sh <n> "$(gh api repos/{owner}/{repo}/issues/<n> -q .body | $S/ledger-steps.sh criterion <k>)"`) — on exit **3** tick
  nothing — and mark the step finished:
  `VERI_ISSUE=<n> VERI_ACTOR=conductor VERI_STEP="$($S/ledger-steps.sh last-done < .tdd/issue-<n>.md)" $S/event.sh step-done`.
  **Stop check: once a retired step is mirrored and marked in the log, or an early-code step is inserted, run
  `$S/stop-requested.sh`**: the retire commit and the `plan:` commit are ledger commits like Green's, so handle its
  exit 0 and exit 2 as the stop check in `GREEN.md`'s *Green* does after its push (on a stop, `Read`
  `<base directory>/STOPPING.md`); on exit 3 carry on.
  A retired step is **done** — **no Green and no Refactor**, since there is no new production
  code to write or to tidy. Loop back to the top of **step 3** for the next unchecked
  ledger step.
- **REJECT (exit 1):** enter the revise loop for the **red** phase on `REVISE_BUDGET`
  (`Read` `<base directory>/REVISE.md`), straight from the verdict, building the prompt as
  `revise red … .tdd/verify-pin.reason`; no script routes the REJECT and no step is retired on it. The phase argument
  is the *developer* phase being redone, while the reason file is named for the *verifier*
  that rejected, here `pin`. The rejection reason is the carry-forward signal that tells the
  fresh leaf which way to go: the tests do not cover the criterion, the added test is weak
  (trivial or over-coupled), or a genuinely failing test exists after all. When the reason names an
  existing case that already makes the added test's check, the revise leaf deletes the added test and
  reports `HOLDS` with that case, and the step retires as any `HOLDS` step does. Re-verify with the phase the
  revise leaf's own `AGAINST_UNMODIFIED` line selects — `pin` on `PASSES` or `HOLDS`, `red` on `FAILS`;
  on `HOLDS` only after `$S/holds-step.sh` over the step's start (the `HEAD` its Red leaf launched on) passes, the
  first-try gate.
  On a recovered `PASS` from `pin`, do the PASS bullet's tick above, or the deletion path
  on a `⟦replaces-case⟧` step; from `red`,
  continue to Green. On budget-exhausted, **bail** as a **process** failure.
- **Malformed / killed-stuck (exit 2):** **bail** — a verifier killed-stuck after its stuck-retry budget (`.tdd/verify-<phase>.err` carrying `supervise[verify-<phase>]: killed-stuck`, or `supervise[verdict-<phase>]: killed-stuck` when its outer supervisor fired first, its verdict event `cause=verify-timeout` either way), or one that finished with no verdict after its mutation probe outlived its cap (`outlived VERI_MUTATION_PROBE_TIMEOUT` on its stdout; `verify.sh` does not relaunch it and writes `cause=verify-timeout`)
  with cause `verify-timeout`, a **process** failure; any other exit 2 as a **system** failure (`no-verdict`) —
  see `<base directory>/BAIL.md`.
