# veri — working notes for agents

A Claude Code skill suite that solves one GitHub issue under strict TDD: the product is `skills/tdd/`, a procedure (`SKILL.md`) plus the scripts it calls. `CONTEXT.md` is the glossary.
Sections no leaf reads are in [operator/MAINTAINING.md](operator/MAINTAINING.md).

## Commands

veri: fast tests: `make unit`
veri: all tests: `make test`
veri: one test file: `make test TESTS="$1"`
veri: quiet test files: `"${VERI_VENV:-$HOME/.veri-tools/venv}/bin/python3" skills/tdd/scripts/tests/leg/pytest_leg.py --subset -q --no-header -rfE --tb=no`
veri: branch checks: `make test PY_SELECT='-m tree_audit'`
veri: shipped folder: `skills`

| | |
|---|---|
| `make test` | The full suite; must stay green, a red baseline stops the conductor. |
| `make unit` | The fast tier: `tests/py/unit/` without `process` and `tree_audit` cases. |
| `make install-dev` | Once per machine: the hash-checked venv at `$VERI_VENV` (default `~/.veri-tools/venv`). |
| `make profile` | Per-case timings at or above `VERI_PROFILE_THRESHOLD`; nothing gates on it. |
| `make unreachable` | Scripts no declared entry point reaches (`unreachable.sh`). |
| `make report` | The `/vreport` figures (`report.sh`). |
| `make ceiling` | Ramps `make test`'s workers to the highest with no timeout (`test-ceiling.sh`); hours, never in CI. |
| `make watch` | Reruns `make unit` on a tracked-file change. |
| `make run-finished ISSUE=<n>` | Whether run `<n>` is safe to merge (`run-finished.sh`). |
| `make ready-check` | Whether veri can run in this repository (`ready-check.sh`). |

Sessions and their subagents run with `$VERI_VENV/bin` first on PATH; veri needs bash 5+ (`brew install bash` on a Mac).

## Exit codes are the API

Every script speaks these four codes and the conductor branches on them:

| | |
|---|---|
| `0` | success, or `PASS` |
| `1` | a clean negative — the leaf ran and failed, the verifier said `REJECT`. A real answer. |
| `2` | **no answer could be obtained** — killed-stuck, unparseable verdict, bad arguments |
| `3` | nothing to do — no unchecked step, no matching checkbox. Not an error. |

Never collapse 1 and 2: a process failure (the methodology spoke) is not a system failure
(the plumbing broke); `classify-bail.sh` labels bails by it.


## Invariants worth not breaking

Each is stated in full in the file named; `SCRIPTS.md` is `skills/tdd/SCRIPTS.md`.

- One skill snapshot per run, pinned in `.tdd/issue-<n>-skill-commit`: `SCRIPTS.md` (`run-conductor.sh`).
- A run's branch base is the conductor's record, `.tdd/issue-<n>-branch-base`, never recomputed: `SCRIPTS.md` (`preflight.sh`).
- Every leaf is launched through `supervise.sh`, never `run-leaf.sh` or `claude`: `SCRIPTS.md`.
- The verifier is blind; no input may carry the developer's rationale: `SCRIPTS.md` (`build-verify-prompt.sh`).
- The committed ledger is the source of truth for done steps; the issue only mirrors it: `skills/tdd/SKILL.md`.
- Fifteen budgets on fifteen axes, never merged: `skills/tdd/scripts/veri/README.md`, `docs/adr/0020-a-clean-exit-with-no-verdict-is-relaunched.md`.
- The developer's and the verifier's models are separate knobs: `SCRIPTS.md` (`run-leaf.sh`).
- Selection is four bands, one sort key: `SCRIPTS.md` (`solvable-issues.sh`).
- A candidates issue (`Refactor candidates left by #<n>`) is never taken itself; a run's follow-up, the issue `/vgroom --follow-up` makes of it, is launched next in the same lane: `skills/vgroom/SKILL.md`.
- An issue labelled `legacy` pins its region, replaces it by TDD, drops the pins: `skills/tdd/LEGACY.md`.

## Testing idiom

Every suite is pytest under `skills/tdd/scripts/tests/py/`; `make unit` and `make test` each run one invocation (`make test TESTS="<file or node id> …"` runs only those). More: `skills/tdd/scripts/tests/py/README.md`.

- `tests/py/unit/` is the fast tier: about 100 ms per case, no git, network, servers, real waits, nested suites or script run as a subprocess.
- An unmarked case is small. A case that starts a real process carries `@pytest.mark.process("<boundary>")`; one that lists a repo directory outside its `tmp_path` carries `@pytest.mark.tree_audit("<what it sweeps>")`.
- Drive a ported script's CLI in-process with `run_cli(module, argv, stdin="", env=None, cwd=None)`.
- A suite asserts behaviour — outputs, exit codes, files, events; never process counts, fork counts or timings.
- No suite runs another suite.
- A guard or failure path never watched to fail is not tested: break it, see it go red, restore.

## Merging

The owner's standing grant: any Claude Code session in this repository may merge a pull request
into `ztrange/veri` once its checks are green and its review is OK, without the human saying so in
that session. A run's PR is merged through `vmerge`, once `run-finished.sh` exits 0; a spec or plan
PR through `vplan`. Never with `--admin` or past a failing check, and never in another repository.
A hold the human states in a session still wins.

## Force-pushing working branches

The owner's standing grant: any Claude Code session in this repository may force-push a working
branch it or veri created for its own work (a run's `tdd/<n>-<slug>` branch, the session's own
development branch) when the work needs it, without the human saying so in that session. Only with
`--force-with-lease=<branch>:<sha>`, pinned to a sha it read and naming the destination ref; never a bare
`--force` or bare `--force-with-lease`, never `main` or another default branch, never a branch it did
not create, never in another repository. A hold the human states in a session still wins.


## Graded prose

Only the skills' procedure is graded: `skills/tdd/SKILL.md` and its heading units, `skills/tdd/<NAME>.md` (not `SCRIPTS`, `JOURNAL`, `PUBLISHED`, `REQUIREMENTS`), `skills/tdd/scripts/prompts/*.md` and `skills/v*/SKILL.md`.
`GRADED` lines are written by `grade-prose.sh`, never by hand; the format is in `operator/MAINTAINING.md`.
