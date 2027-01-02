# veri — working notes for agents

A Claude Code skill suite that solves one GitHub issue under strict TDD: the product is `skills/tdd/`, a procedure
(`SKILL.md`) plus the scripts it calls, described in `skills/tdd/SCRIPTS.md`. `CONTEXT.md` is the glossary.
Before changing how a run behaves, read *Invariants* in [operator/MAINTAINING.md](operator/MAINTAINING.md).

## Commands

veri: fast tests: `make unit`
veri: all tests: `make test`
veri: one test file: `make test TESTS="$1"`
veri: quiet test files: `"${VERI_VENV:-$HOME/.veri-tools/venv}/bin/python3" skills/tdd/scripts/tests/leg/pytest_leg.py --subset -q --no-header -rfE --tb=no`
veri: branch checks: `make test PY_SELECT='-m tree_audit'`
veri: shipped folder: `skills`

`make unit` is the fast tier. `make test` is the full suite and must stay green: a red baseline stops every run.
The other targets are in `SCRIPTS.md`, *Make targets*. Put `$VERI_VENV/bin` (default `~/.veri-tools/venv`, built
once by `make install-dev`) first on PATH; veri needs bash 5+.

## Exit codes are the API

| | |
|---|---|
| `0` | success, or `PASS` |
| `1` | a clean negative: the leaf ran and failed, the verifier said `REJECT` |
| `2` | **no answer could be obtained**: killed-stuck, unparseable verdict, bad arguments |
| `3` | nothing to do; not an error |

Never collapse 1 and 2: the conductor branches on them. A script prints a few short lines on success; on a failure,
the first finding and the path of the full output.

## Testing idiom

Suites are pytest under `skills/tdd/scripts/tests/py/`. More: its `README.md`.

- `unit/` is the fast tier: about 100 ms a case, no git, network, servers, real waits or script run as a subprocess.
- A case that starts a real process carries `@pytest.mark.process("<boundary>")`; one that lists a repo directory
  outside its `tmp_path`, `@pytest.mark.tree_audit("<what it sweeps>")`.
- Drive a script's CLI in-process with `run_cli(module, argv, stdin="", env=None, cwd=None)`.
- Assert behaviour (outputs, exit codes, files, events), never process counts or timings. No suite runs another.
- Break each guard or failure path, see its test go red, restore it.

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

Graded: `skills/tdd/SKILL.md`, `skills/tdd/<NAME>.md` (not `SCRIPTS`, `JOURNAL`, `PUBLISHED`, `REQUIREMENTS`),
`skills/tdd/scripts/prompts/*.md` and `skills/v*/SKILL.md`. Only `grade-prose.sh` writes `GRADED` lines.
