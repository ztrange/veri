A step listing `⟦phases: …⟧` runs no Red, Green or Refactor phase: it runs the phases it
lists, in order, one at a time. `$S/ledger-steps.sh next-phase < .tdd/issue-<n>.md` names the
next one, <phase>; record `git rev-parse HEAD` as that phase's base sha. Its developer leaf,
built by `build-develop-prompt.sh <phase> <spec-file> "<STEP>" '<test-cmd>'`, makes that
phase's change and commits it, which the phase's freeze check below must accept; then the blind verifier, `run-verdict.sh --branch-base <base> --step "<STEP>"
--fast-cmd '<fast-cmd>' <phase> <spec-file> <test-path> <base-sha>`, judges the diff from
that base sha. Both are launched through the supervisor and waited on as *Launching a leaf*
sets out, the leaf as `develop-<phase>` and the verifier as `verdict-<phase>`. On PASS, mark
the phase with `tick-ledger.sh --phase <phase> .tdd/issue-<n>.md "<STEP>"` and commit the
ledger with that phase's commit, then push, and go back to `next-phase` for the step's next
phase. On REJECT, revise under `REVISE_BUDGET` as `REVISE.md` sets out (when a verifier answers `REJECT`, `Read` `<base directory>/REVISE.md`). On exit 2,
**bail**: a verifier killed-stuck after its stuck-retry budget (`.tdd/verify-<phase>.err` carrying `supervise[verify-<phase>]: killed-stuck`, or `supervise[verdict-<phase>]: killed-stuck` when its outer supervisor fired first, its verdict event `cause=verify-timeout` either way), or one that finished with no verdict after its mutation probe outlived its cap (`outlived VERI_MUTATION_PROBE_TIMEOUT` on its stdout; `verify.sh` does not relaunch it and writes `cause=verify-timeout`) with cause `verify-timeout`, a
**process** failure; any other exit 2 as a system failure (`no-verdict`, see `<base directory>/BAIL.md`). Once `next-phase` exits 3 every listed phase is
marked, the step reads as done, and the loop goes back to `next-unchecked.sh`.

After a phase leaf's wait exits 0, `$S/suite-reported.sh develop-<phase> 2> .tdd/suite-reported.err` runs before its verifier is
launched: exit 2 means no `SUITE:` line, so launch no verifier; if `$S/adjudicate.sh left <n>` exits 0, launch `adjudicate-report-missing` through `supervise.sh` with `.tdd/suite-reported.err` as the stderr file, its prompt built by `$S/build-adjudicate-prompt.sh <n> report-missing 2 .tdd/suite-reported.err suite-reported.sh develop-<phase>` (`Read` `<base directory>/ADJUDICATE.md`); on that `left` call's exit 3, or on any answer, `retry` included, **bail** as a system failure with cause `report-missing`, with no verifier, no second `suite-reported.sh` call and no relaunch, the bail event written by `BAIL.md`'s step 3 command with that cause, never a line guarded by a shell variable (`Read` `<base directory>/BAIL.md`).

The whole step spends one refactor of the budget, not one per phase: wherever
`refactor-budget.sh <count>` counts the transforms already landed, a phased step adds one to
`<count>` once its last phase is marked, however many phases it listed.

The freeze check runs on the developer leaf's commit, before the verifier. An expand, beside, migrate
or contract-b commit runs `$S/transform-touches-tests.sh <base-sha>`: exit 1 rejects it, tests
being frozen there. A cover-new, dual-stub or contract-a commit runs `$S/production-frozen.sh <base-sha>`:
exit 1 rejects it, production being frozen there. Either rejection is revised as a REJECT is;
exit 2 **bails** as a system failure (see `<base directory>/BAIL.md`).

A cover-new phase adds cases that call the new interface directly, and its PASS is accepted
only once those cases pass against the expand commit and go red under a mutation of the new
interface's behaviour. A beside phase adds the new interface and leaves the old one's behaviour unchanged, with no
proxy. A dual-stub phase makes the cases that pin the old transport stub the new one too, and
they stay green against unmoved production code. A migrate phase does not start until the
step's cover-new phase has passed, nor until a listed dual-stub phase has passed: `next-phase`
never hands over migrate while a listed cover-new or dual-stub is unmarked.

A contract-a phase deletes the old interface's cases, each deletion proved by mutation parity
against a kept case; its PASS is accepted only by the mutation-parity gate `SKILL.md`'s *Green*
states for a `⟦replaces-case⟧` verify, run on that phase's pairs table.

Contract-b starts only once `$S/no-product-caller.sh <old-interface>` on the old
interface exits 0. Before it launches contract-b, the phase that deletes the interface, run it:
exit 1 names each product file still calling the old interface, so contract-b does not start and
the step **bails** as a process failure, the migrate phase having left a caller behind; exit 2
**bails** as a system failure (see `<base directory>/BAIL.md`). Contract-a starts on the migrate phase's PASS without the scan:
it removes the tests' routing to the old interface, not the interface, and a shim kept on
purpose is never scanned.

A contract phase that exhausts `REVISE_BUDGET` does not abandon the step: reset the contract
to its own base sha with `git reset --hard <base-sha>`, so the expand and migrate commits are
kept, and file the contract under the ledger's `## Owed steps`: append it as a plain bullet
under that trailing heading, adding the heading when the ledger has none, and mark the
contract phase owed with `tick-ledger.sh --phase-owed <phase> .tdd/issue-<n>.md "<STEP>"`, so
`next-phase` never hands it back; then commit the ledger and go back to `next-unchecked.sh`.
